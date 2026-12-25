#!/usr/bin/env python3
"""Check that --profile tailoring picks wiki guidance and worked cases that fit the company.

For each eval company in evals/tailoring/keys/ it runs every skill in the company's eval commands that
takes --profile four times: without a profile, with the company's own profile, with a contrast profile
on the other side of its main axes, and with an all-null profile. It then checks the runs against rules
stated here, not against the tailoring code's own ranking:

  T1 no profile        no "For a company like this" section, no profile_tailoring.json
  T2 null profile      every output file identical to the run without a profile
  T3 section           the section sits under the report's title and names every segment the profile gives
  T4 findings kept     outside the section, report.md and every other output equal the untailored run
  T5 lines fit         every wiki line shown names one of the profile's segments and is printed in report.md
  T6 lines found       when the skill's wiki guidance has any line for the profile's segments, some are shown
  T7 found first       lines for failure modes this run found come before the others
  T8 cases fit         each closest case shares an axis with the profile, and no case left out of the
                       pool shares at least as much on every axis and more on one (weights aside)
  T9 gaps named        every axis the profile leaves out is named in "What was adapted"

T3 to T9 run on the company's profile and on the contrast profile. A skill whose two tailored runs show
the same lines and cases is reported as NOT DISCRIMINATING: neither a pass nor a fail.

The wiki answers get the same rules: `wiki_query.py tailor` on every failure-mode page, for each company
profile and contrast profile (W5 lines fit, W8 cases fit), and how many pages the two profiles answer
differently.

What this cannot check: the agent writes the final adaptation from these pieces (see each SKILL.md), so
this proves selection and ordering, not the quality of the written advice.

    python3 tools/check_tailoring_eval.py [--only quillmesh,tallowfin] [--skills revops-deal-desk]
        [--skip-run] [--no-wiki] [--results evals/tailoring/RESULTS.md]
    python3 tools/check_tailoring_eval.py --mutants      # each planted bug must make a check fail
    python3 tools/check_tailoring_eval.py --check-coverage   # CI: RESULTS.md covers what the eval commands give
"""

import argparse
import filecmp
import glob
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SECTION = "## For a company like this"
OUT_FILE = "profile_tailoring.json"
VARIANTS = ("none", "profile", "contrast", "null")
AXES = ("size", "motion", "model", "offering", "complexity", "data-sensitivity", "market-focus")
AXIS_LABEL = {"size": "size", "motion": "motion", "model": "pricing model", "offering": "offering",
              "complexity": "deal complexity", "data-sensitivity": "data sensitivity", "market-focus": "market focus"}
# A hybrid value neither matches nor differs from the single values it covers.
HYBRID = {"hybrid-motion": None, "hybrid-pricing": {"seat-subscription", "usage-based"}}


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def profile_module(root):
    sys.path.insert(0, os.path.join(root, "skills", "revops-win-loss", "scripts"))
    import revops_profile  # noqa: E402  (read() only: it turns a profile into axes and slugs)
    return revops_profile


# ---------------------------------------------------------------- how a case relates to a profile

def as_set(v):
    return set(v) if isinstance(v, list) else ({v} if v else set())


def relation(client, case_profile, axis):
    """'match', 'differ' or None (the axis is not on both, or a hybrid covers the other)."""
    mine, theirs = set(client.get(axis, [])), as_set((case_profile or {}).get(axis))
    if not mine or not theirs:
        return None
    if mine & theirs:
        return "match"
    for h, covers in HYBRID.items():
        for a, b in ((mine, theirs), (theirs, mine)):
            if h in a and (covers is None or b & covers):
                return None
    return "differ"


RANK = {"match": 2, None: 1, "differ": 0}


def dominates(client, a, b):
    """True when case profile a is at least as close as b on every axis and closer on one."""
    ra = [RANK[relation(client, a, x)] for x in AXES]
    rb = [RANK[relation(client, b, x)] for x in AXES]
    return all(x >= y for x, y in zip(ra, rb)) and any(x > y for x, y in zip(ra, rb))


def cases_fit(client, chosen, pool):
    """Problems with the chosen case paths, given every pool path's profile."""
    bad = []
    for p in chosen:
        if not any(relation(client, pool.get(p), x) == "match" for x in AXES):
            bad.append("%s shares no axis with the profile" % p)
        for q, prof in pool.items():
            if q not in chosen and dominates(client, prof, pool.get(p)):
                bad.append("%s is left out but closer than %s on every axis" % (q, p))
    if len(chosen) == 2 and dominates(client, pool.get(chosen[1]), pool.get(chosen[0])):
        bad.append("%s is listed second but closer than %s" % (chosen[1], chosen[0]))
    return bad


# ---------------------------------------------------------------- running the skills

def tailors(src):
    """True when a skill's script tailors its report to --profile: through run_main (most skills) or by calling
    revops_profile.apply itself (revops-renewals, whose own profile also drives its health matrix)."""
    return "run_main(" in src or "revops_profile.apply(" in src


def profiled_skills(root, key):
    """{skill: command} for the skills in the eval commands whose script reads --profile."""
    out = {}
    for skill, cmd in key["commands"].items():
        if ":" in skill or not cmd.startswith("python3 "):
            continue
        script = os.path.join(root, shlex.split(cmd)[1])
        if os.path.isfile(script) and tailors(read_text(script)):
            out[skill] = cmd
    return out


def command_for(cmd, out_dir, profile_path):
    parts = shlex.split(cmd)
    i = parts.index("--out")
    parts[i + 1] = out_dir
    if profile_path:
        parts += ["--profile", profile_path]
    return parts


def run_company(root, slug, tkey, skills, out_root):
    pdir = os.path.join(out_root, slug, "profiles")
    os.makedirs(pdir, exist_ok=True)
    paths = {"none": None}
    for v, k in (("profile", "profile"), ("contrast", "contrast_profile"), ("null", "null_profile")):
        paths[v] = os.path.join(pdir, v + ".json")
        with open(paths[v], "w", encoding="utf-8") as fh:
            json.dump(tkey[k], fh, indent=1)
    exits = {}
    for skill, cmd in skills.items():
        for v in VARIANTS:
            od = os.path.join(out_root, slug, skill, v)
            shutil.rmtree(od, ignore_errors=True)
            r = subprocess.run(command_for(cmd, od, paths[v]), cwd=root, capture_output=True, text=True)
            exits[(skill, v)] = r.returncode
            if r.returncode != 0:
                sys.stderr.write("%s %s %s exit %d: %s\n" % (slug, skill, v, r.returncode, r.stderr[-400:]))
    return exits


# ---------------------------------------------------------------- the per-run checks

def all_files(d):
    return sorted(os.path.relpath(os.path.join(a, f), d) for a, _, fs in os.walk(d) for f in fs)


def report_name(d):
    names = [f for f in all_files(d) if f.endswith(".md") and os.sep not in f]
    return "report.md" if "report.md" in names else (names[0] if names else None)


def strip_section(text):
    """report.md with the tailoring section (from its heading through the "What was adapted" line and the
    blank line after it) taken out."""
    i = text.find(SECTION)
    if i < 0:
        return text
    j = text.find("\nWhat was adapted:", i)
    j = text.find("\n", j + 1) + 1 if j >= 0 else len(text)
    if text.startswith("\n", j):
        j += 1
    return text[:i] + text[j:]


def body_as_placed(text):
    """The untailored report as it reads once a section goes under its title: one blank line after the title."""
    if text.startswith("# ") and "\n" in text:
        head, _, rest = text.partition("\n")
        return head + "\n\n" + rest.lstrip("\n")
    return text


def guidance_items(g):
    """Every wiki line the guidance holds: (failure mode title, segments, text)."""
    out = []
    for f in g.get("failure_modes", []):
        for y in f.get("by_segment", []):
            out.append((f["title"], y["segments"], y["text"]))
        for a in f.get("areas", []):
            for y in a.get("by_segment", []):
                out.append((f["title"], y["segments"], y["text"]))
    return out


def check_tailored(root, skill, d, none_dir, profile, g, slugs_titles):
    """T3..T9 on one tailored run. Returns [(check, ok, detail)]."""
    res = []
    rep = report_name(none_dir)
    tj = os.path.join(d, OUT_FILE)
    if not rep or not os.path.isfile(tj):
        return [("T3", False, "no %s or no report in the run" % OUT_FILE)]
    text = read_text(os.path.join(d, rep))
    t = load_json(tj)
    client = profile["client"]
    mine = set().union(*map(set, client.values())) if client else set()
    lines = text.split("\n")
    under_title = lines[0].startswith("# ") and SECTION in lines[1:4] or lines[0] == SECTION
    named = [s for s in mine if slugs_titles[s] not in t.get("profile_line", "") or slugs_titles[s] not in text]
    res.append(("T3", under_title and not named,
                "section under the title" if under_title else "section not under the title" +
                ("; profile line misses %s" % ", ".join(sorted(named)) if named else "")))
    same = strip_section(text) == body_as_placed(read_text(os.path.join(none_dir, rep)))
    others = [f for f in all_files(none_dir) if f != rep]
    changed = [f for f in others if not os.path.isfile(os.path.join(d, f))
               or not filecmp.cmp(os.path.join(d, f), os.path.join(none_dir, f), shallow=False)]
    extra = sorted(set(all_files(d)) - set(all_files(none_dir)) - {OUT_FILE})
    res.append(("T4", same and not changed and not extra,
                "findings unchanged" if same and not changed and not extra else
                "changed: %s" % ", ".join((["report body"] if not same else []) + changed + extra)[:300]))
    shown = t.get("lines", [])
    bad = [x["text"][:60] for x in shown if not set(x["segments"]) & mine or x["text"] not in text]
    allowed = {txt for _, segs, txt in guidance_items(g) if set(segs) & mine}
    bad += ["not in the guidance for these segments: " + x["text"][:60] for x in shown if x["text"] not in allowed]
    res.append(("T5", not bad, "%d lines, all fit" % len(shown) if not bad else "; ".join(bad)[:300]))
    res.append(("T6", bool(shown) or not allowed,
                "%d of %d fitting wiki lines shown" % (len(shown), len(allowed))))
    flags = [bool(x.get("found")) for x in shown]
    titles = {f["title"] for f in g.get("failure_modes", [])}
    found_titles = set(t.get("found", []))
    # only 4 lines show, so the order alone can pass with none found: when the wiki has a fitting line for a
    # failure mode this run found, the first line shown must be one of them
    lead_due = any(fm in found_titles and set(segs) & mine for fm, segs, _ in guidance_items(g))
    flag_ok = all(bool(x.get("found")) == (x.get("failure_mode") in found_titles) for x in shown)
    order_ok = (flags == sorted(flags, reverse=True) and found_titles <= titles and flag_ok
                and (not lead_due or (shown and shown[0].get("found"))))
    res.append(("T7", order_ok, "found first" if order_ok else "a line for a failure mode not found comes first"))
    found = [f for f in g.get("failure_modes", []) if f["title"] in t.get("found", [])]
    pool_paths = [p for f in (found or g.get("failure_modes", [])) for p in f.get("cases", [])
                  if p in g.get("cases", {})]
    pool = {p: g["cases"][p].get("profile", {}) for p in pool_paths}
    chosen = [c["path"] for c in t.get("cases", [])]
    bad = cases_fit(client, chosen, pool) + ["%s is not in the pool" % p for p in chosen if p not in pool]
    res.append(("T8", not bad, "%d closest of %d in the pool" % (len(chosen), len(pool)) if not bad
                else "; ".join(bad)[:300]))
    adapted = text[text.find("What was adapted:"):] if "What was adapted:" in text else ""
    gaps = [AXIS_LABEL[a] for a in profile["not_given"] if AXIS_LABEL[a] not in adapted]
    res.append(("T9", not gaps, "every gap named" if not gaps else "not named: " + ", ".join(gaps)))
    return res


def check_skill(root, slug, skill, out_root, exits, profiles, slugs_titles):
    base = os.path.join(out_root, slug, skill)
    dirs = {v: os.path.join(base, v) for v in VARIANTS}
    rows = []
    bad_exit = [v for v in VARIANTS if exits.get((skill, v), 0) != 0]
    if bad_exit:
        return [("run", False, "non-zero exit: " + ", ".join(bad_exit))], None
    nd = dirs["none"]
    rep = report_name(nd)
    has = rep and SECTION in read_text(os.path.join(nd, rep))
    rows.append(("T1", not has and not os.path.exists(os.path.join(nd, OUT_FILE)),
                 "untailored" if not has else "section in a run without a profile"))
    a, b = all_files(nd), all_files(dirs["null"])
    diff = [f for f in sorted(set(a) | set(b)) if f not in a or f not in b
            or not filecmp.cmp(os.path.join(nd, f), os.path.join(dirs["null"], f), shallow=False)]
    rows.append(("T2", not diff, "identical" if not diff else "differs: " + ", ".join(diff)[:200]))
    g = load_json(os.path.join(root, "skills", skill, "references", "profile-guidance.json"))
    for v in ("profile", "contrast"):
        rows += [(c + ("" if v == "profile" else "c"), ok, det)
                 for c, ok, det in check_tailored(root, skill, dirs[v], nd, profiles[v], g, slugs_titles)]
    seen = []
    for v in ("profile", "contrast"):
        p = os.path.join(dirs[v], OUT_FILE)
        t = load_json(p) if os.path.isfile(p) else {}
        seen.append(([x["text"] for x in t.get("lines", [])], [c["path"] for c in t.get("cases", [])]))
    return rows, seen[0] != seen[1]


# ---------------------------------------------------------------- the wiki answers

def check_wiki(root, keys, rp):
    sys.path.insert(0, os.path.join(root, "skills", "revops-complete-audit", "scripts"))
    import wiki_query  # noqa: E402
    w = wiki_query.Wiki(os.path.join(root, "skills", "revops-complete-audit", "references", "wiki"))
    pages = sorted(p for p, n in w.nodes.items() if n["type"] == "Failure Mode")
    out = []
    for slug, tkey in keys.items():
        answers = {}
        for v, k in (("profile", "profile"), ("contrast", "contrast_profile")):
            client = rp.read(tkey[k])["client"]
            mine = set().union(*map(set, client.values()))
            bad5, bad8, answers[v] = [], [], {}
            for p in pages:
                r = w.tailor({a: set(s) for a, s in client.items()}, p)
                for x in r["for_this_profile"]:
                    if not set(x["segments"]) & mine:
                        bad5.append("%s: %s" % (p, x["text"][:50]))
                cs = r["cases"]
                pool = {("/" + c["path"]): w.nodes["/" + c["path"]].get("case_profile", {})
                        for c in cs["closest"] + cs["further_reading"]}
                chosen = ["/" + c["path"] for c in cs["closest"]]
                bad8 += ["%s: %s" % (p, e) for e in cases_fit(client, chosen, pool)]
                answers[v][p] = ([x["text"] for x in r["for_this_profile"]], chosen)
            out.append((slug, v, len(pages), bad5, bad8))
        differ = sum(1 for p in pages if answers["profile"][p] != answers["contrast"][p])
        out.append((slug, "differ", len(pages), differ, None))
    return out


# ---------------------------------------------------------------- main

def run(args, root=ROOT):
    rp = profile_module(root)
    slugs_titles = dict(rp.TITLES)
    kdir = os.path.join(root, "evals", "tailoring", "keys")
    keys = {os.path.basename(p)[:-5]: load_json(p) for p in sorted(glob.glob(os.path.join(kdir, "*.json")))}
    if args.only:
        keys = {k: v for k, v in keys.items() if k in args.only.split(",")}
    out_root = os.path.join(root, "out", "tailoring")
    md = ["# Tailoring eval results", "",
          "Written by `tools/check_tailoring_eval.py` from the keys in `evals/tailoring/keys/`. Checks T1 to T9 are "
          "described in that script and in `evals/tailoring/README.md`; a `c` suffix is the same check on the "
          "contrast profile. Failures are reported as they are; the keys are not edited to match.", ""]
    total = {"PASS": 0, "FAIL": 0, "not discriminating": 0}
    for slug, tkey in keys.items():
        ekey = load_json(os.path.join(root, "evals", slug, "answer_key.json"))
        skills = profiled_skills(root, ekey)
        if args.skills:
            skills = {k: v for k, v in skills.items() if k in args.skills.split(",")}
        exits = {} if args.skip_run else run_company(root, slug, tkey, skills, out_root)
        profiles = {"profile": rp.read(tkey["profile"]), "contrast": rp.read(tkey["contrast_profile"])}
        md += ["## %s (`%s`)" % (ekey["company"], slug), "",
               "Profile: %s. Contrast: %s." % (rp.describe(profiles["profile"]), rp.describe(profiles["contrast"])),
               "", "| Skill | Check | Result | Evidence |", "|---|---|---|---|"]
        for skill in skills:
            rows, discriminates = check_skill(root, slug, skill, out_root, exits, profiles, slugs_titles)
            for c, ok, det in rows:
                total["PASS" if ok else "FAIL"] += 1
                md.append("| %s | %s | %s | %s |" % (skill, c, "PASS" if ok else "FAIL", det.replace("|", "/")))
                print("%-4s %-12s %-34s %-4s %s" % ("PASS" if ok else "FAIL", slug, skill, c, det[:120]))
            if discriminates is False:
                total["not discriminating"] += 1
                md.append("| %s | contrast | NOT DISCRIMINATING | the two profiles got the same lines and cases |" % skill)
                print("NOTE %-12s %-34s the two profiles got the same lines and cases" % (slug, skill))
        md.append("")
    # coverage, not pass or fail: how often the company's own profile gets a worked case called closest
    counts, none = {0: 0, 1: 0, 2: 0}, []
    for p in sorted(glob.glob(os.path.join(out_root, "*", "*", "profile", OUT_FILE))):
        slug, skill = p.split(os.sep)[-4], p.split(os.sep)[-3]
        if slug in keys:
            n = len(load_json(p).get("cases", []))
            counts[min(n, 2)] += 1
            if not n:
                none.append("%s/%s" % (slug, skill.replace("revops-", "")))
    md += ["## Worked cases called closest (coverage, not pass or fail)", "",
           "Runs with the company's own profile: %d with two closest cases, %d with one, %d with none. A case is "
           "called closest only when its shared axes outweigh its differing ones, so none means no case in the "
           "pool fits, not a fault: %s." % (counts[2], counts[1], counts[0], ", ".join(none) or "none"), ""]
    if not args.no_wiki:
        md += ["## Wiki answers (`wiki_query.py tailor`, every failure-mode page)", "",
               "| Company | Profile | Pages | W5 lines fit | W8 cases fit |", "|---|---|---|---|---|"]
        for slug, v, n, a, b in check_wiki(root, keys, rp):
            if v == "differ":
                md.append("| %s | answered differently | %d | %d of %d pages | |" % (slug, n, a, n))
                print("NOTE %-12s wiki: the two profiles answer %d of %d pages differently" % (slug, a, n))
                continue
            for c, bad in (("W5", a), ("W8", b)):
                total["FAIL" if bad else "PASS"] += 1
                print("%-4s %-12s wiki %-9s %s %s" % ("FAIL" if bad else "PASS", slug, v, c, "; ".join(bad)[:160]))
            md.append("| %s | %s | %d | %s | %s |" % (slug, v, n, "PASS" if not a else "FAIL: " + "; ".join(a)[:200],
                                                     "PASS" if not b else "FAIL: " + "; ".join(b)[:200]))
        md.append("")
    md.insert(4, "**%d checks pass, %d fail; %d skill runs not discriminating.**" % (
        total["PASS"], total["FAIL"], total["not discriminating"]))
    md.insert(5, "")
    if args.results:
        with open(args.results, "w", encoding="utf-8") as fh:
            fh.write("\n".join(md).rstrip("\n") + "\n")
    print(json.dumps(total))
    return total


# ---------------------------------------------------------------- mutants

PROFILE_PY = "revops_profile.py"
MUTANTS = {
    # name: (file name patched in every copy, old text, new text, what should catch it)
    "ignores-profile": (PROFILE_PY, 'client = {a: set(v) for a, v in profile["client"].items()}', "client = {}",
                        "T6"),
    "every-segment": (PROFILE_PY, 'client = {a: set(v) for a, v in profile["client"].items()}',
                      "client = {a: {s for s, x in SEG_AXIS.items() if x == a} for a in case_match.AXES}", "T5"),
    "farthest-case": (PROFILE_PY, "closest, _ = case_match.split(client, pool, lead=MAX_CASES)",
                      "closest = [c for c in reversed(case_match.rank(client, pool))][:MAX_CASES]", "T8"),
    "found-last": (PROFILE_PY, "((found, own), (found, area), (rest, own), (rest, area))",
                   "((rest, own), (rest, area), (found, own), (found, area))", "T7"),
    "drops-findings": (PROFILE_PY, 'text = (head + "\\n\\n" + section + rest.lstrip("\\n")) if sep else (section + text)',
                       'text = (head + "\\n\\n" + section) if sep else section', "T4"),
    "null-tailors": (PROFILE_PY, 'if not profile["client"]:\n        return None', "if False:\n        return None",
                     "T2"),
    "wiki-every-segment": ("wiki_query.py", "for x in case_match.for_profile(client, items)]",
                           "for x in case_match.for_profile({'size': set(case_match.SIZE_ORDER)}, items)]", "W5"),
}


def run_mutants(only, skills):
    """Each mutant is applied to a copy of skills/, tools/ and evals/; the eval must then fail somewhere."""
    results = {}
    for name, (fname, old, new, expect) in MUTANTS.items():
        tmp = tempfile.mkdtemp(prefix="tailor-mutant-")
        try:
            for d in ("skills", "tools", "evals"):
                shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d),
                                ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
            hits = 0
            for p in glob.glob(os.path.join(tmp, "skills", "*", "scripts", fname)):
                src = read_text(p)
                if old in src:
                    with open(p, "w", encoding="utf-8") as fh:
                        fh.write(src.replace(old, new))
                    hits += 1
            if not hits:
                results[name] = (False, "patch did not apply")
                continue
            cmd = [sys.executable, os.path.join(tmp, "tools", "check_tailoring_eval.py"), "--only", only]
            if skills:
                cmd += ["--skills", skills]
            if not expect.startswith("W"):
                cmd.append("--no-wiki")
            r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
            caught = any((" %s " % expect) in ln or (" %sc " % expect) in ln or ln.split()[-1:] == [expect]
                         or (" %s" % expect) in ln for ln in fails)
            results[name] = (caught, "%d failing checks, %s %s" % (len(fails), expect, "among them" if caught else
                                                                   "not among them"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        print("%-7s %-20s %s" % ("CAUGHT" if results[name][0] else "MISSED", name, results[name][1]))
    return results


# ---------------------------------------------------------------- is RESULTS.md stale?

RESULTS = os.path.join("evals", "tailoring", "RESULTS.md")
RERUN = "python3 tools/check_tailoring_eval.py --results evals/tailoring/RESULTS.md"


def covered_pairs(root=ROOT):
    """{(company, skill)} the eval would run now: each tailoring key's company, times the skills in its eval
    commands that take --profile."""
    pairs = set()
    for p in glob.glob(os.path.join(root, "evals", "tailoring", "keys", "*.json")):
        slug = os.path.basename(p)[:-5]
        ak = os.path.join(root, "evals", slug, "answer_key.json")
        if os.path.isfile(ak):
            pairs |= {(slug, s) for s in profiled_skills(root, load_json(ak))}
    return pairs


def recorded_pairs(text):
    """{(company, skill)} that a RESULTS.md shows rows for."""
    pairs, slug = set(), None
    for line in text.splitlines():
        if line.startswith("## ") and line.rstrip().endswith("`)") and "(`" in line:
            slug = line.rsplit("(`", 1)[1][:-2]
        elif line.startswith("## "):
            slug = None
        elif slug and line.startswith("| revops-"):
            pairs.add((slug, line.split("|")[1].strip()))
    return pairs


def check_coverage(root=ROOT):
    """(ok, message): RESULTS.md covers exactly the pairs the eval commands give now. Runs no skill."""
    path = os.path.join(root, RESULTS)
    have = recorded_pairs(read_text(path)) if os.path.isfile(path) else set()
    want = covered_pairs(root)
    missing, extra = sorted(want - have), sorted(have - want)
    if not missing and not extra:
        return True, "%s covers all %d company and skill pairs that take --profile" % (RESULTS, len(want))
    bits = []
    if missing:
        bits.append("not in it yet: " + ", ".join("%s/%s" % p for p in missing))
    if extra:
        bits.append("no longer in the eval commands: " + ", ".join("%s/%s" % p for p in extra))
    return False, "%s is stale (%s). Rerun: %s" % (RESULTS, "; ".join(bits), RERUN)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only")
    ap.add_argument("--skills")
    ap.add_argument("--skip-run", action="store_true")
    ap.add_argument("--no-wiki", action="store_true")
    ap.add_argument("--results")
    ap.add_argument("--mutants", action="store_true")
    ap.add_argument("--check-coverage", action="store_true",
                    help="fail if RESULTS.md misses a company and skill pair the eval commands now give (runs no skill)")
    a = ap.parse_args(argv)
    if a.check_coverage:
        ok, msg = check_coverage()
        print(msg)
        return 0 if ok else 1
    if a.mutants:
        res = run_mutants(a.only or "quillmesh,tallowfin", a.skills)
        return 0 if all(ok for ok, _ in res.values()) else 1
    total = run(a)
    return 1 if total["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
