#!/usr/bin/env python3
"""Run the sibling RevOps skills and turn their findings into audit evidence.

Used by run_audit.py (--evidence, --run-skills). Three steps, all driven by
references/skill-registry.json:

  plan_skills()   which registry skills apply to the audit scope, where each one lives under the
                  skills root, which of its input files the data folder holds, and why a skill
                  can't run (missing skill, missing required file, runtime, not unattended).
  run_skills()    invoke the runnable ones (subprocess, list arguments, no shell, timeout,
                  stdin closed, no bytecode written into the skills root). Each writes only into
                  <out>/skill-runs/<skill>/.
  collect()       read each skill's output folder, apply the crosswalk locates, and return hits
                  (skill, output file, row, check) mapped to wiki failure modes, metrics and
                  audit question IDs.

answers_from_evidence() turns the hits into audit answers: a question is answered from data when
a check mapped to it found something (the matching failure modes are marked heard), or when
every failure mode the question listens for was covered by a check that positively ran and
found nothing. Everything else stays in the interview.

Deterministic: no clock, no network; evidence cites relative paths and row numbers only.
Standard library only, Python 3.9+.
"""

import csv
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.normpath(os.path.join(HERE, ".."))
DEFAULT_REGISTRY = os.path.join(SKILL_ROOT, "references", "skill-registry.json")
SKILLS_ROOT_ENV = "REVOPS_SKILLS_ROOT"
RUNS_DIR = "skill-runs"
DEFAULT_TIMEOUT = 300
MAX_CITED_ROWS = 5
PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")
FILTER_PART_RE = re.compile(r"^([^[\]]+)\[([^=\]]+)=([^\]]+)\]$")


def load_registry(path=DEFAULT_REGISTRY):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def fm_slug(path):
    return os.path.basename(path)[:-3] if path.endswith(".md") else path


# ---------------------------------------------------------------- locate the skill

def resolve_skill_dir(root, skill):
    """Return (dir or None, note). Looks for <root>/<name> first; falls back to the unique folder
    under root that holds the skill's entrypoint, so a root that still uses earlier folder names
    works too."""
    if not root or not os.path.isdir(root):
        return None, "skills root not found"
    entry = skill.get("entrypoint")
    direct = os.path.join(root, skill["name"])
    if os.path.isdir(direct) and (not entry or os.path.isfile(os.path.join(direct, entry))):
        return direct, ""
    if entry:
        hits = sorted(os.path.dirname(os.path.dirname(p)) if os.path.dirname(entry) else os.path.dirname(p)
                      for p in glob.glob(os.path.join(root, "*", entry)))
        if len(hits) == 1:
            return hits[0], "found by its entrypoint %s in folder %s" % (entry, os.path.basename(hits[0]))
        if len(hits) > 1:
            return None, "entrypoint %s found in %d folders; can't tell which is %s" % (
                entry, len(hits), skill["name"])
    return None, "%s is not installed under the skills root" % skill["name"]


# ---------------------------------------------------------------- inputs

def find_inputs(data_dir, skill):
    """Map input key -> path for files present. Looks in <data>/<skill>/ first, then <data>/
    (unless the input is marked skill_folder_only, as config files are)."""
    found = {}
    if not data_dir:
        return found
    for inp in skill.get("inputs", []):
        dirs = [os.path.join(data_dir, skill["name"])]
        if not inp.get("skill_folder_only"):
            dirs.append(data_dir)
        for d in dirs:
            hit = next((os.path.join(d, f.rstrip("/")) for f in inp.get("files", [])
                        if os.path.exists(os.path.join(d, f.rstrip("/")))), None)
            if hit:
                found[inp["key"]] = hit
                break
    return found


def build_argv(template, values):
    """Expand a command template. [ ... ] groups are kept only when all their placeholders have
    values; a missing placeholder outside a group raises KeyError."""
    tokens, i, groups = [], 0, []
    # split into top-level groups
    for m in re.finditer(r"\[([^\]]*)\]|(\S+)", template):
        if m.group(1) is not None:
            groups.append(("opt", m.group(1).split()))
        else:
            groups.append(("req", [m.group(2)]))
    for kind, toks in groups:
        names = [n for t in toks for n in PLACEHOLDER_RE.findall(t)]
        if kind == "opt" and any(values.get(n) in (None, "") for n in names):
            continue
        for t in toks:
            missing = [n for n in PLACEHOLDER_RE.findall(t) if values.get(n) in (None, "")]
            if missing:
                raise KeyError(missing[0])
            tokens.append(PLACEHOLDER_RE.sub(lambda m: str(values[m.group(1)]), t))
    return tokens


# ---------------------------------------------------------------- plan

def plan_skills(registry, skills_root, data_dir, scope=None, has_runtime=None, asked=None):
    """One entry per registry skill: status run / skip and why, inputs found and missing.

    asked: optional set of question IDs the profile's plan asks; a skill none of whose crosswalk
    questions is asked is not needed for this profile."""
    has_runtime = has_runtime or (lambda r: r == "python3" or shutil.which(r) is not None)
    out = []
    for s in registry["skills"]:
        e = {"skill": s["name"], "stages": s.get("stages", []), "status": "run", "reasons": [],
             "inputs_found": [], "inputs_missing": [], "optional_missing": [], "location_note": ""}
        if scope and not set(s.get("stages", [])) & set(scope):
            e["status"] = "skip"
            e["reasons"].append("outside the audit scope")
        mapped = {q for c in s.get("crosswalk", []) for q in c.get("questions", [])}
        if asked is not None and mapped and not mapped & set(asked):
            e["status"] = "skip"
            e["reasons"].append("not needed: none of its questions is asked for this profile")
        d, note = resolve_skill_dir(skills_root, s) if skills_root else (None, "no --skills-root given")
        e["location_note"] = note
        if d is None:
            e["status"] = "skip"
            e["reasons"].append("skill missing: %s; its questions go to the interview" % note)
        if not s.get("command"):
            e["status"] = "skip"
            e["reasons"].append("no unattended analysis command (%s)" % (s.get("notes", "")[:160] or "see registry"))
        elif not s.get("auto_run", True):
            e["status"] = "skip"
            e["reasons"].append("not run unattended: %s; pass its output with --evidence" % s.get(
                "auto_run_reason", "needs a person or agent step first"))
        if s.get("command") and not has_runtime(s.get("runtime", "python3")):
            e["status"] = "skip"
            e["reasons"].append("runtime %s not installed" % s.get("runtime"))
        found = find_inputs(data_dir, s)
        for inp in s.get("inputs", []):
            name = "%s (%s)" % (inp["key"], " or ".join(inp.get("files", [])))
            if inp["key"] in found:
                rel = os.path.relpath(found[inp["key"]], data_dir) if data_dir else found[inp["key"]]
                e["inputs_found"].append({"key": inp["key"], "file": rel.replace(os.sep, "/")})
            elif inp.get("required"):
                e["inputs_missing"].append(name)
            else:
                e["optional_missing"].append(name)
        if e["inputs_missing"]:
            e["status"] = "skip"
            e["reasons"].append("required file missing: %s" % ", ".join(e["inputs_missing"]))
        e["_dir"], e["_inputs"] = d, found
        out.append(e)
    return out


def public_plan(plan):
    return [{k: v for k, v in e.items() if not k.startswith("_")} for e in plan]


# ---------------------------------------------------------------- run

def run_skills(registry, plan, out_dir, as_of=None, timeout=DEFAULT_TIMEOUT):
    """Run every planned skill into <out_dir>/skill-runs/<skill>/. Returns status per skill."""
    by_name = {s["name"]: s for s in registry["skills"]}
    results = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for e in plan:
        if e["status"] != "run":
            continue
        s = by_name[e["skill"]]
        dest = os.path.join(out_dir, RUNS_DIR, s["name"])
        if os.path.isdir(dest):
            shutil.rmtree(dest)  # never cite files left by an earlier run
        os.makedirs(dest)
        values = dict(e["_inputs"], skill_dir=e["_dir"], out=os.path.abspath(dest), as_of=as_of or "")
        r = {"skill": s["name"], "output_dir": "%s/%s" % (RUNS_DIR, s["name"])}
        try:
            argv = build_argv(s["command"], values)
        except KeyError as k:
            r.update(ok=False, error="command needs %s, which the data folder doesn't hold" % k)
            results.append(r)
            continue
        if argv and argv[0] == "python3":
            argv = [sys.executable, "-B"] + argv[1:]
        try:
            p = subprocess.run(argv, cwd=dest, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
            ok = p.returncode == 0
            r.update(ok=ok, exit_code=p.returncode)
            if not ok:
                tail = (p.stderr or p.stdout).decode("utf-8", "replace").strip().splitlines()[-1:]
                r["error"] = _scrub(tail[0] if tail else "", values)
        except subprocess.TimeoutExpired:
            r.update(ok=False, error="timed out after %d s" % timeout)
        except OSError as ex:
            r.update(ok=False, error="could not start: %s" % ex.strerror)
        results.append(r)
    return results


def _scrub(text, values):
    """Keep machine paths out of the report: replace input, skill and output paths by their names."""
    for v in sorted({str(x) for x in values.values() if x}, key=len, reverse=True):
        if os.sep in v:
            text = text.replace(v, os.path.basename(v.rstrip(os.sep)))
    return re.sub(r"(/[^\s/'\"]+){2,}/([^\s/'\"]+)", r"\2", text)[:300]


# ---------------------------------------------------------------- collect

def _match(value, want):
    value = "" if value is None else str(value)
    wants = want if isinstance(want, list) else [want]
    for w in wants:
        w = str(w)
        if w.endswith("*") and value.startswith(w[:-1]):
            return True
        if value == w:
            return True
    return False


def _json_get(obj, path):
    cur = obj
    for part in path.split(".") if path else []:
        m = FILTER_PART_RE.match(part)
        if m:
            key, fld, want = m.groups()
            if not isinstance(cur, dict) or key not in cur or not isinstance(cur[key], list):
                return None, False
            hit = next((item for item in cur[key]
                        if isinstance(item, dict) and str(item.get(fld)) == want), None)
            if hit is None:
                return None, False
            cur = hit
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and re.fullmatch(r"\d+", part) and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None, False
    return cur, True


def _positive(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v > 0
    if isinstance(v, (list, dict)):
        return len(v) > 0
    return False


def _read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def locate(folder, loc, cache):
    """Return (hits, ran). hits: list of {file, row, ref}. ran: True when the locate's file
    exists and is readable (the caller combines it with the entry's 'ran' signal)."""
    path = os.path.join(folder, loc["file"])
    if not os.path.isfile(path):
        return [], False
    key = (path, loc["kind"] == "csv")
    try:
        if key not in cache:
            cache[key] = _read_csv(path) if loc["kind"] == "csv" else _read_json(path)
    except (OSError, ValueError, csv.Error):
        return [], False
    data = cache[key]
    hits = []
    if loc["kind"] == "csv":
        for i, row in enumerate(data, 1):
            if all(_match(row.get(c), w) for c, w in loc.get("match", {}).items()):
                ref = next((row[c] for c in row if c and re.search(r"(^|_)id$", c) and row[c]), "")
                hits.append({"file": loc["file"], "row": i, "ref": ref})
    elif loc["kind"] == "json":
        v, ok = _json_get(data, loc["path"])
        if ok and (("equals" in loc and v == loc["equals"]) or ("equals" not in loc and _positive(v))):
            n = len(v) if isinstance(v, (list, dict)) else (v if isinstance(v, int) and not isinstance(v, bool) else 1)
            hits.append({"file": loc["file"], "row": "$.%s" % loc["path"], "ref": "", "count": n})
    elif loc["kind"] == "json_list":
        v, ok = _json_get(data, loc["path"])
        for i, item in enumerate(v if ok and isinstance(v, list) else []):
            if isinstance(item, dict) and all(_match(item.get(c), w) for c, w in loc.get("match", {}).items()):
                hits.append({"file": loc["file"], "row": "$.%s[%d]" % (loc["path"], i),
                             "ref": str(item.get("id", ""))})
    return hits, True


def check_ran(folder, entry, cache):
    """True only when the output positively shows the check ran."""
    ran = entry.get("ran")
    if not ran:
        return False
    path = os.path.join(folder, ran["file"])
    if not os.path.isfile(path):
        return False
    if ran["kind"] == "csv":
        # ran = at least one matching row was judged, and none of the matched rows says "not assessed"
        hits, ok = locate(folder, ran, cache)
        rows = cache.get((path, True)) or []
        matched = [rows[h["row"] - 1] for h in hits if isinstance(h.get("row"), int) and 1 <= h["row"] <= len(rows)]
        col = ran.get("column")
        if col:
            partial = any(str(r.get(col, "")).strip().lower().startswith("not assessed") for r in matched)
        else:
            partial = any(str(v).strip().lower().startswith("not assessed") for r in matched for v in r.values())
        return ok and bool(matched) and not partial
    try:
        data = cache.get((path, False))
        if data is None:
            data = cache[(path, False)] = _read_json(path)
    except (OSError, ValueError):
        return False
    v, ok = _json_get(data, ran["path"])
    if not ok or v is None or (isinstance(v, str) and v.strip().lower() in ("not assessed", "n/a", "")):
        return False
    if "equals" in ran:
        return v == ran["equals"]
    return True


def measured(folder, measures, cache):
    """[{metric, file, path, value, found}] for the metrics a skill computes as values (registry 'measures').
    A json value is read at its path; a csv counts as found when it has rows. 'not assessed' strings are not found."""
    out = []
    for m in measures:
        path = os.path.join(folder, m["file"])
        key = (path, m["kind"] == "csv")
        value, found = None, False
        if os.path.isfile(path):
            try:
                if key not in cache:
                    cache[key] = _read_csv(path) if m["kind"] == "csv" else _read_json(path)
                data = cache[key]
                if m["kind"] == "csv":
                    value, found = len(data), bool(data)
                else:
                    value, ok = _json_get(data, m.get("path", ""))
                    status = value.get("status") if isinstance(value, dict) else value
                    found = ok and value is not None and value != [] and value != {} and not (
                        isinstance(status, str) and status.strip().lower().startswith(("not assessed", "n/a")))
            except (OSError, ValueError, csv.Error):
                pass
        out.append({"metric": m["metric"], "file": m["file"], "path": m.get("path"), "value": value if found else None,
                    "found": found})
    return out


def collect(registry, evidence_dir, folder_for=None):
    """Read each skill's output folder under evidence_dir (<evidence>/<skill>/ by default).
    Returns {"skills": [...], "entries": [...]} with hits per crosswalk entry."""
    folder_for = folder_for or (lambda name: os.path.join(evidence_dir, name))
    skills, entries = [], []
    for s in registry["skills"]:
        folder = folder_for(s["name"])
        rel = os.path.relpath(folder, evidence_dir).replace(os.sep, "/")
        present = os.path.isdir(folder)
        cache, total = {}, 0
        for c in s.get("crosswalk", []) if present else []:
            hits, readable = locate(folder, c["locate"], cache)
            ran = bool(hits) or (readable and check_ran(folder, c, cache))
            for h in hits:
                h["file"] = "%s/%s" % (rel, h["file"])
            total += len(hits)
            entries.append({"skill": s["name"], "check": c["check"], "hits": hits, "ran": ran,
                            "failure_modes": c["failure_modes"], "metrics": c.get("metrics", []),
                            "questions": c.get("questions", []),
                            "skip_condition_for": c.get("skip_condition_for", []),
                            "skip_condition_when": c.get("skip_condition_when", "hit")})
        skills.append({"skill": s["name"], "output_dir": rel, "present": present,
                       "findings": total, "measures": measured(folder, s.get("measures", []), cache) if present else []})
    return {"skills": skills, "entries": entries}


# ---------------------------------------------------------------- answers

def answers_from_evidence(kit_questions, collected, asked=None):
    """Return (answers, coverage).

    answers: question ID -> answer dict in run_audit's format plus 'from_data': True, for questions
    the data settles. coverage: question ID -> list of checks that looked at it (for the plan)."""
    by_q = {}
    for e in collected["entries"]:
        for q in e["questions"]:
            if q in kit_questions and (asked is None or q in asked):
                by_q.setdefault(q, []).append(e)
    answers, coverage = {}, {}
    for qid in sorted(by_q):
        q = kit_questions[qid]
        listen = {fm_slug(p): p for p in q["listen_for"]}
        es = by_q[qid]
        coverage[qid] = [{"skill": e["skill"], "check": e["check"], "hits": len(e["hits"]), "ran": e["ran"]}
                         for e in es]
        hit = [e for e in es if e["hits"]]
        if hit:
            heard = []
            for e in hit:
                heard += [listen[f] for f in e["failure_modes"] if f in listen and listen[f] not in heard]
            if not heard:
                continue
            parts = []
            for e in hit:
                cites = ", ".join(_cite(h) for h in e["hits"][:MAX_CITED_ROWS])
                more = len(e["hits"]) - MAX_CITED_ROWS
                parts.append("%s check %s found %d (%s%s)" % (
                    e["skill"], e["check"], len(e["hits"]), cites, ", and %d more" % more if more > 0 else ""))
            checked = {f for e in es if e["hits"] or e["ran"] for f in e["failure_modes"]}
            unchecked = sorted(set(listen) - checked)
            if unchecked:
                parts.append("not checked by the data: %s (confirm in the interview)" % ", ".join(unchecked))
            skip_met = any(qid in e.get("skip_condition_for", []) and e.get("skip_condition_when", "hit") == "hit"
                           for e in hit)
            answers[qid] = {"answer": "From the data: " + "; ".join(parts) + ".",
                            "heard": heard, "skip_condition_met": skip_met,
                            "evidence": "skill output: " + "; ".join(parts), "from_data": True}
            continue
        clean = {f for e in es if e["ran"] for f in e["failure_modes"]}
        if listen and set(listen) <= clean:
            names = sorted({"%s check %s" % (e["skill"], e["check"]) for e in es if e["ran"]})
            skip_met = any(qid in e.get("skip_condition_for", []) and e.get("skip_condition_when", "hit") == "clean"
                           for e in es if e["ran"])
            answers[qid] = {"answer": "From the data: %s ran and found nothing for %s." % (
                "; ".join(names), ", ".join(sorted(listen))), "heard": [], "skip_condition_met": skip_met,
                "evidence": "skill output: " + "; ".join(names), "from_data": True}
    return answers, coverage


def _cite(h):
    s = "%s row %s" % (h["file"], h["row"])
    if h.get("ref"):
        s += " (%s)" % h["ref"]
    return s


def hits_by_failure_mode(collected):
    out = {}
    for e in collected["entries"]:
        for h in e["hits"]:
            for f in e["failure_modes"]:
                out.setdefault(f, []).append({"skill": e["skill"], "check": e["check"], "file": h["file"],
                                              "row": h["row"], "ref": h.get("ref", "")})
    return out
