#!/usr/bin/env python3
"""gradia --agent for the revops bench: grade one key check against one run's output files.
Credit: Gradia (https://www.gradiahq.com), an independent AI research lab; its evaluation harness is called by path, no code copied.

    python3 gradia-main/gradia/agent_eval.py --cases <shard>.json --agent bench/adapter.py:grade ...

grade(input) receives a pointer only: {"run_dir": "<out>/<run_id>" (repo-relative or absolute),
"slug": "...", "check_id": "..."}. It reads <run_dir>/manifest.json (written by run_skills.py) for the
keys folder, the check from <keys>/<slug>.json (or <keys>/key.json with that slug), the run folder
<run_dir>/<slug>/<skill>/<run>/ and its run.json, and returns

    {"hit": bool, "value": number|null, "ran": bool}            (+ "rel_err" for numeric expects)

Semantics are bench/schema/key.v1.json's: ran = the run's exit status matched (0 unless locate.kind is
exit_code), output_file exists (not for exit_code) and `requires` hits. When ran is false, hit is false and
value null, and the case's rubric (make_cases.py) fails on /ran, so a crashed decoy can never pass.
Every expect form folds into hit: {"hit"} as located; {"value","rel_tol"} -> relative error within rel_tol;
{"at_least"} -> located number >= at_least. grade() never raises. Stdlib only, Python 3.10+.
"""
import csv
import hashlib
import io
import json
import math
import os
import re

BENCH = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BENCH)
MAX_SAFE = 9_007_199_254_740_991
REL_ERR_CAP = 1e9

# Wording aliases: (skill, column/key) -> {value the key names: [other spellings a skill version may emit]}.
# Start empty; add an entry only with the skill release that changed the wording, never to make a case pass.
ALIASES = {}
# Round 3 release: every skill labels a fiscal quarter FY2026-Q4 when the year doesn't start in January (some wrote
# 2026-Q4). The keys name the bare label and either spelling is the same quarter; a different quarter never matches.
BARE_QUARTER = re.compile(r"20\d\d-Q[1-4]")

_MISSING = object()


# ------------------------------------------------------------------ paths and files

def resolve(path):
    return path if os.path.isabs(path) else os.path.join(REPO, path)


def load_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def find_key(keys_dir, slug):
    p = os.path.join(keys_dir, f"{slug}.json")
    if os.path.isfile(p):
        return p
    p = os.path.join(keys_dir, "key.json")
    if os.path.isfile(p) and load_json(p).get("slug") == slug:
        return p
    return None


def load_key(path, expected_sha=None):
    with open(path, "rb") as fh:
        raw = fh.read()
    if expected_sha and hashlib.sha256(raw).hexdigest() != expected_sha:
        raise LookupError("key bytes changed since the run")
    return json.loads(raw.decode("utf-8-sig"))


def bucket_path(run_root, slug, check_id):
    """Where make_cases.py leaves this check, split small: a grade reads one check, not a 2 MB key and the manifest."""
    return os.path.join(run_root, "check_index", slug, hashlib.sha256(check_id.encode("utf-8")).hexdigest()[:2] + ".json")


def load_check(run_root, slug, check_id):
    bucket = bucket_path(run_root, slug, check_id)
    if os.path.isfile(bucket):  # written only from a key whose bytes matched the run's
        check = load_json(bucket).get(check_id)
        if check is None:
            raise LookupError("check not in key")
        return check
    manifest = load_json(os.path.join(run_root, "manifest.json"))
    kp = find_key(resolve(manifest.get("keys_dir", "bench/keys")), slug)
    if kp is None:
        raise LookupError("key not found")
    key = load_key(kp, manifest.get("companies", {}).get(slug, {}).get("key_sha256"))
    for c in key.get("checks", []):
        if c.get("id") == check_id:
            return c
    raise LookupError("check not in key")


def read_text(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def read_csv(path):
    return list(csv.DictReader(io.StringIO(read_text(path), newline="")))


# ------------------------------------------------------------------ values

def to_number(v):
    """key.v1 normalisation: strip whitespace, currency symbols/codes, thousands separators, trailing %;
    (x) is negative; '' / None / bool / unparsable -> None."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) and abs(v) <= MAX_SAFE else None
    s = str(v).strip().replace("−", "-")
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    if neg:
        s = s[1:-1].strip()
    s = re.sub(r"[A-Za-z]{0,3}[$€£¥₩₹₣]", "", s)  # $, CA$, US$, EUR sign, ...
    s = re.sub(r"^[A-Z]{3}\s*|\s*[A-Z]{3}$", "", s.strip())                 # USD 100 / 100 CHF
    s = re.sub(r"[,\s'’  ]", "", s)
    if s.endswith("%"):
        s = s[:-1]
    try:
        n = float(s)
    except ValueError:
        return None
    n = -n if neg else n
    return n if math.isfinite(n) and abs(n) <= MAX_SAFE else None


def same(cell, want, skill, column, ci=False):
    """Exact match after trimming (case-insensitive with ci); numbers as numbers; aliases by (skill, column)."""
    if cell is _MISSING:
        return False
    if want is None:
        return cell is None or (isinstance(cell, str) and not cell.strip())
    if isinstance(want, bool):
        if isinstance(cell, bool):
            return cell is want
        return str(cell).strip().lower() == ("true" if want else "false")
    if isinstance(want, (int, float)):
        n = to_number(cell)
        return n is not None and abs(n - float(want)) <= 1e-9 * max(1.0, abs(float(want)))
    got = "" if cell is None else (json.dumps(cell) if isinstance(cell, (dict, list)) else str(cell))
    if isinstance(cell, bool):
        got = "true" if cell else "false"
    options = [want] + list(ALIASES.get((skill, column), {}).get(want, []))
    if BARE_QUARTER.fullmatch(str(want)):
        options.append("FY" + str(want))
    got = got.strip()
    for o in options:
        o = str(o).strip()
        if (got.casefold() == o.casefold()) if ci else (got == o):
            return True
    return False


def pointer_get(doc, pointer):
    if pointer in ("", "/"):
        return doc if pointer == "" else (doc.get("", _MISSING) if isinstance(doc, dict) else _MISSING)
    cur = doc
    for tok in pointer[1:].split("/"):
        tok = tok.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict):
            if tok not in cur and BARE_QUARTER.fullmatch(tok):
                tok = "FY" + tok
            cur = cur.get(tok, _MISSING)
        elif isinstance(cur, list) and re.fullmatch(r"0|[1-9][0-9]*", tok):
            i = int(tok)
            cur = cur[i] if i < len(cur) else _MISSING
        else:
            return _MISSING
        if cur is _MISSING:
            return _MISSING
    return cur


def element_get(el, key):
    if key.startswith("/"):
        return pointer_get(el, key)
    return el.get(key, _MISSING) if isinstance(el, dict) else _MISSING


def conditions_hold(get, loc, skill):
    for col, want in (loc.get("match") or {}).items():
        if not same(get(col), want, skill, col):
            return False
    for col, want in (loc.get("match_ci") or {}).items():
        if not same(get(col), want, skill, col, ci=True):
            return False
    for col, pattern in (loc.get("regex") or {}).items():
        v = get(col)
        if v is _MISSING or v is None or re.search(pattern, v if isinstance(v, str) else json.dumps(v)) is None:
            return False
    return True


# ------------------------------------------------------------------ locate

def md_section(text, heading):
    """The lines under the first heading line matching `heading` (a regex on the whole line), up to the next heading
    of the same or a higher level; None when no heading matches."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(#+)\s", line)
        if m and re.search(heading, line):
            level = len(m.group(1))
            out = []
            for nxt in lines[i + 1:]:
                n = re.match(r"^(#+)\s", nxt)
                if n and len(n.group(1)) <= level:
                    break
                out.append(nxt)
            return "\n".join(out)
    return None


def text_hit(text, loc):
    """kind text: regex found in the file (or in one Markdown section of it); with absent, hit = not found. A
    missing section is never a hit, absent or not."""
    if loc.get("section"):
        text = md_section(text, loc["section"])
        if text is None:
            return False
    found = re.search(loc["regex"], text, re.M) is not None
    return not found if loc.get("absent") else found


def locate(loc, run_folder, output_file, record, skill):
    """-> (hit, raw value or _MISSING)."""
    kind = loc.get("kind")
    if kind == "exit_code":
        if not record or record.get("skipped") or record.get("exit_code") is None:
            return False, _MISSING
        code = record["exit_code"]
        status_ok = code == 0 if loc.get("code") == 0 else code != 0
        hit = status_ok and not record.get("traceback")
        if hit and loc.get("stdout_regex"):
            logs = ""
            for name in ("run.stdout.txt", "run.stderr.txt"):
                p = os.path.join(run_folder, name)
                if os.path.isfile(p):
                    logs += read_text(p) + "\n"
            hit = re.search(loc["stdout_regex"], logs) is not None
        return hit, code
    if kind in ("any_of", "all_of"):  # combined conditions on one file, e.g. "the right value, or not found, or weak"
        hits = [locate(sub, run_folder, output_file, record, skill)[0] for sub in loc["of"]]
        return bool(hits) and (any(hits) if kind == "any_of" else all(hits)), _MISSING
    path = os.path.join(run_folder, output_file)
    if kind == "file_exists":
        ok = os.path.isfile(path) and os.path.getsize(path) > 0
        return ok, _MISSING
    if not os.path.isfile(path):
        return False, _MISSING
    if kind == "text":
        return text_hit(read_text(path), loc), _MISSING
    if kind == "csv_row":
        rows = [r for r in read_csv(path) if conditions_hold(lambda c, r=r: r.get(c, _MISSING), loc, skill)]
        if not rows or (loc.get("unique") and len(rows) > 1):
            return False, _MISSING
        return True, rows[0].get(loc["field"], _MISSING) if loc.get("field") else _MISSING
    doc = load_json(path)
    target = pointer_get(doc, loc.get("pointer", ""))
    if kind == "json_contains":
        if not isinstance(target, list):
            return False, _MISSING
        want = loc["value"]
        return any(not isinstance(x, (dict, list)) and same(x, want, skill, loc["pointer"]) for x in target), _MISSING
    if kind == "json_find":
        if not isinstance(target, list):
            return False, _MISSING
        for el in target:
            if isinstance(el, dict) and conditions_hold(lambda k, el=el: element_get(el, k), loc, skill):
                return True, pointer_get(el, loc["field"]) if loc.get("field") else _MISSING
        return False, _MISSING
    if kind == "json_value":
        if target is _MISSING:
            return False, _MISSING
        if "equals" in loc and not same(target, loc["equals"], skill, loc["pointer"]):
            return False, target
        if "regex_value" in loc:
            text = target if isinstance(target, str) else json.dumps(target)
            if re.search(loc["regex_value"], text) is None:
                return False, target
        return True, target
    raise ValueError("unknown locate kind")


# ------------------------------------------------------------------ grade

def evaluate_check(check, run_root, slug):
    skill, run = check["skill"], check["run"]
    folder = os.path.join(run_root, slug, skill, run)
    rp = os.path.join(folder, "run.json")
    record = load_json(rp) if os.path.isfile(rp) else None
    loc, expect = check["locate"], check["expect"]
    out_file = check.get("output_file", "")
    finished = bool(record) and not record.get("skipped") and not record.get("timed_out") \
        and record.get("exit_code") is not None
    if loc.get("kind") == "exit_code":
        ran = finished  # a timeout is never a clean refusal
    else:
        ran = finished and record.get("exit_code") == 0 and os.path.isfile(os.path.join(folder, out_file))
    if ran and check.get("requires"):
        ran, _ = locate(check["requires"], folder, out_file, record, skill)
    result = {"hit": False, "value": None, "ran": bool(ran)}
    numeric = "rel_tol" in expect
    if numeric or check.get("class") == "numeric":
        result["rel_err"] = None
    if not ran:
        return result
    hit, raw = locate(loc, folder, out_file, record, skill)
    value = None if raw is _MISSING else to_number(raw)
    result["value"] = value
    if numeric:
        if hit and value is not None:
            want = float(expect["value"])
            err = min(abs(value - want) / max(abs(want), 1e-9), REL_ERR_CAP)
            result["rel_err"] = round(err, 12)
            hit = err <= float(expect["rel_tol"])
        else:
            hit = False
    elif "at_least" in expect:
        hit = bool(hit and value is not None and value >= float(expect["at_least"]))
    result["hit"] = bool(hit)
    if "rel_err" in result and not numeric:  # numeric shard, non-numeric expect: 0 when hit, 1 when not
        result["rel_err"] = 0.0 if hit else 1.0
    return result


def grade(input):
    """gradia agent entry point. Never raises; a harness failure is ran false (fails the case)."""
    try:
        if not isinstance(input, dict):
            raise TypeError("input must be an object")
        run_root = resolve(str(input["run_dir"]))
        check = load_check(run_root, str(input["slug"]), str(input["check_id"]))
        return evaluate_check(check, run_root, str(input["slug"]))
    except Exception as e:  # noqa: BLE001 - the runner records only the output, never a traceback
        return {"hit": False, "value": None, "ran": False, "error": type(e).__name__}


if __name__ == "__main__":
    import sys
    print(json.dumps(grade(json.loads(sys.argv[1])), sort_keys=True))
