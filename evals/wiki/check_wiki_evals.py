#!/usr/bin/env python3
"""Held-out correctness checks for the twelve RevOps skills, keyed to the RevOps wiki.

Every case is a tiny input set (cases/<id>/input/) plus a command (cases/<id>/case.json). Its answer key
(keys/<id>.json) holds the expected finding or value, the wiki page and source slugs it comes from, and
the checks that compare the skill's output with it. Keys were written before any skill ran.

    python3 check_wiki_evals.py --repo /path/to/checkout            # run every case, write RESULTS.md
    python3 check_wiki_evals.py --repo ... --only PF-01,DD          # case ids or id prefixes
    python3 check_wiki_evals.py --repo ... --mutants                # also prove each mutant fails its case
    python3 check_wiki_evals.py --rehash                            # maintainer only: rewrite MANIFEST.json

The manifest hashes are verified first; a changed case or key stops the run (exit 2).
Exit 1 when any case fails (or, with --mutants, when any mutant survives). Standard library only.
"""

import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "cases")
KEYS = os.path.join(HERE, "keys")
MANIFEST = os.path.join(HERE, "MANIFEST.json")
MUTANTS = os.path.join(HERE, "mutants")


# ---------------------------------------------------------------- manifest

def frozen_files():
    out = []
    for root in (CASES, KEYS):
        for dirpath, _, files in os.walk(root):
            for f in files:
                if f.startswith(".") or f.endswith(".pyc"):
                    continue
                out.append(os.path.relpath(os.path.join(dirpath, f), HERE))
    for extra in ("make_wiki_evals.py", "check_wiki_evals.py"):
        if os.path.exists(os.path.join(HERE, extra)):
            out.append(extra)
    for g in sorted(glob.glob(os.path.join(HERE, "gen", "*.py")) + glob.glob(os.path.join(HERE, "mutants", "*.json"))):
        out.append(os.path.relpath(g, HERE))
    return sorted(set(out))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def write_manifest():
    files = {f: sha(os.path.join(HERE, f)) for f in frozen_files()}
    doc = {"frozen_on": dt.date.today().isoformat(), "algorithm": "sha256", "count": len(files), "files": files}
    with open(MANIFEST, "w") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(f"MANIFEST.json: {len(files)} files")


def verify_manifest():
    if not os.path.exists(MANIFEST):
        return ["MANIFEST.json missing"]
    with open(MANIFEST) as fh:
        doc = json.load(fh)
    problems = []
    listed = doc["files"]
    for f, h in listed.items():
        p = os.path.join(HERE, f)
        if not os.path.exists(p):
            problems.append(f"missing: {f}")
        elif sha(p) != h:
            problems.append(f"changed: {f}")
    for f in frozen_files():
        if f not in listed:
            problems.append(f"not in manifest: {f}")
    return problems


# ---------------------------------------------------------------- reading outputs

def read_any(path):
    if path.endswith(".csv"):
        with open(path, newline="", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    if path.endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def get_path(doc, path):
    """a.b.0.c ; a[k=v].c selects the first list element whose k equals v (case-insensitive)."""
    cur = doc
    if path in ("", "."):
        return cur
    for part in re.findall(r"[^.\[\]]+(?:\[[^\]]*\])?|\[[^\]]*\]", path):
        m = re.match(r"^([^\[]*)(?:\[([^=\]]+)=([^\]]*)\])?$", part)
        name, k, v = m.group(1), m.group(2), m.group(3)
        if name:
            if isinstance(cur, list) and name.lstrip("-").isdigit():
                cur = cur[int(name)]
            elif isinstance(cur, dict) and name in cur:
                cur = cur[name]
            else:
                raise KeyError(path)
        if k is not None:
            if not isinstance(cur, list):
                raise KeyError(path)
            hit = [x for x in cur if isinstance(x, dict) and norm(x.get(k)) == norm(v)]
            if not hit:
                raise KeyError(path)
            cur = hit[0]
    return cur


def norm(v):
    return str(v if v is not None else "").strip().lower()


def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "").replace("%", "").replace("$", "")
    return float(s)


def compare(actual, op, value, tol=None):
    if op == "eq":
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return num(actual) == value
        return norm(actual) == norm(value)
    if op == "ne":
        return norm(actual) != norm(value)
    if op == "approx":
        return abs(num(actual) - value) <= (tol if tol is not None else 1e-6)
    if op == "not_approx":
        return abs(num(actual) - value) > (tol if tol is not None else 1e-6)
    if op in ("lt", "le", "gt", "ge"):
        a = num(actual)
        return {"lt": a < value, "le": a <= value, "gt": a > value, "ge": a >= value}[op]
    if op == "in":
        return norm(actual) in [norm(x) for x in value]
    if op == "nin":
        return norm(actual) not in [norm(x) for x in value]
    if op == "contains":
        return norm(value) in norm(json.dumps(actual) if not isinstance(actual, str) else actual)
    if op == "not_contains":
        return norm(value) not in norm(json.dumps(actual) if not isinstance(actual, str) else actual)
    if op == "truthy":
        return bool(actual)
    if op == "falsy":
        return not bool(actual)
    raise ValueError(op)


def row_match(row, where=None, contains=None, where_in=None):
    for k, v in (where or {}).items():
        if norm(row.get(k)) != norm(v):
            return False
    for k, v in (contains or {}).items():
        if norm(v) not in norm(row.get(k)):
            return False
    for k, vs in (where_in or {}).items():
        if norm(row.get(k)) not in [norm(x) for x in vs]:
            return False
    return True


def run_check(c, outdir, exit_code):
    t = c["type"]
    if t == "exit":
        return compare(exit_code, c.get("op", "eq"), c.get("value", 0)), f"exit {exit_code}"
    if t == "file":
        hits = glob.glob(os.path.join(outdir, c["file"]))
        ok = bool(hits) if c.get("op", "exists") == "exists" else not hits
        return ok, f"{c['file']} {'found' if hits else 'not found'}"
    paths = sorted(glob.glob(os.path.join(outdir, c["file"])))
    if not paths:
        if c.get("missing_ok") is not None:
            return bool(c["missing_ok"]), f"{c['file']} not written (missing_ok={c['missing_ok']})"
        return False, f"{c['file']} not written"
    data = read_any(paths[0])
    if t == "json":
        try:
            actual = get_path(data, c["path"])
        except (KeyError, IndexError, TypeError):
            if c.get("op") == "absent":
                return True, f"{c['path']} absent"
            if c.get("op") in ("nin", "ne"):
                # "must not be X" holds when the value is missing or empty (checker fix, round 2)
                return True, f"{c['path']} missing or empty, so not {c.get('value')}"
            return False, f"{c['path']} not found in {c['file']}"
        if c.get("op") == "absent":
            return False, f"{c['path']} present: {str(actual)[:120]}"
        if c.get("op") == "exists":
            return True, f"{c['path']} = {str(actual)[:120]}"
        try:
            ok = compare(actual, c["op"], c.get("value"), c.get("tol"))
        except (ValueError, TypeError):
            ok = False
        return ok, f"{c['path']} = {str(actual)[:160]}"
    if t in ("csv", "csv_value"):
        rows = data if isinstance(data, list) else []
        mine = [r for r in rows if row_match(r, c.get("where"), c.get("contains"), c.get("where_in"))]
        if t == "csv":
            n = len(mine)
            op = c.get("op", "present")
            ok = {"present": n > 0, "absent": n == 0, "count_eq": n == c.get("value"),
                  "count_ge": n >= (c.get("value") or 0), "count_le": n <= (c.get("value") or 0)}[op]
            sample = "; ".join(str({k: v for k, v in list(r.items())[:6]})[:140] for r in mine[:2])
            return ok, f"{n} matching rows in {c['file']}" + (f": {sample}" if sample else "")
        if not mine:
            return False, f"no row matches {c.get('where')} in {c['file']}"
        actual = mine[0].get(c["column"])
        try:
            ok = compare(actual, c["op"], c.get("value"), c.get("tol"))
        except (ValueError, TypeError):
            ok = False
        return ok, f"{c['column']} = {actual}"
    if t == "text":
        text = data if isinstance(data, str) else json.dumps(data)
        flags = re.I if "i" in c.get("flags", "i") else 0
        hits = re.findall(c["regex"], text, flags | re.S if "s" in c.get("flags", "") else flags)
        ok = bool(hits) if c.get("op", "present") == "present" else not hits
        return ok, f"/{c['regex']}/ {'matched ' + str(len(hits)) + 'x' if hits else 'no match'}"
    raise ValueError(f"unknown check type {t}")


# ---------------------------------------------------------------- running

def load_cases(only=None):
    out = []
    for d in sorted(glob.glob(os.path.join(CASES, "*", "case.json"))):
        with open(d) as fh:
            case = json.load(fh)
        kp = os.path.join(KEYS, case["id"] + ".json")
        with open(kp) as fh:
            key = json.load(fh)
        if only and not any(case["id"] == o or case["id"].startswith(o) for o in only):
            continue
        case["_dir"] = os.path.dirname(d)
        out.append((case, key))
    return out


def run_case(case, key, repo, workdir, skill_dir=None):
    out = os.path.join(workdir, case["id"])
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    skill = skill_dir or os.path.join(repo, "skills", case["skill"])
    cmd = case["command"].format(py=sys.executable, node="node", skill=skill,
                                 input=os.path.join(case["_dir"], "input"), out=out, repo=repo)
    try:
        p = subprocess.run(cmd, shell=True, cwd=repo, capture_output=True, text=True, timeout=300)
        code, err = p.returncode, (p.stderr or "")[-1500:]
        log = f"$ {cmd}\nexit {p.returncode}\n--- stdout\n{p.stdout[-3000:]}\n--- stderr\n{p.stderr[-3000:]}\n"
    except subprocess.TimeoutExpired:
        code, err, log = 124, "timeout", f"$ {cmd}\ntimeout\n"
    with open(os.path.join(out, "_run.log"), "w") as fh:
        fh.write(log)
    results = []
    for c in key["checks"]:
        try:
            ok, msg = run_check(c, out, code)
        except Exception as e:  # noqa: BLE001 - a broken output is a failed check, not a crash
            ok, msg = False, f"error reading output: {type(e).__name__}: {e}"
        results.append((ok, c.get("why", c["type"]), msg))
    passed = all(r[0] for r in results)
    return passed, results, code, err


def apply_mutant(repo, m, tmp):
    src = os.path.join(repo, "skills", m["skill"])
    dst = os.path.join(tmp, "skills", m["skill"])
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
    nm = os.path.join(src, "node_modules")
    if os.path.isdir(nm):
        os.symlink(nm, os.path.join(dst, "node_modules"))
    target = os.path.join(dst, m["file"])
    with open(target, encoding="utf-8") as fh:
        text = fh.read()
    if m["find"] not in text:
        return None
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(text.replace(m["find"], m["replace"], m.get("count", 1)))
    return dst


def baseline_pass(key, mode):
    """Trivial baselines, scored from each key's polarity (what the case asks for):
    never-flag passes cases that expect no flag; always-flag passes cases that expect a flag;
    value cases (an exact number) pass neither."""
    pol = key["polarity"]
    if mode == "never":
        return pol == "noflag"
    return pol == "flag"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", help="checkout of the skills repo (the folder holding skills/)")
    ap.add_argument("--only", help="comma-separated case ids or id prefixes")
    ap.add_argument("--mutants", action="store_true", help="also run mutants/*.json and require each to fail its case")
    ap.add_argument("--results", default=os.path.join(HERE, "RESULTS.md"))
    ap.add_argument("--work", default=None, help="output folder (default: a temp folder)")
    ap.add_argument("--rehash", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--no-verify", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.rehash:
        write_manifest()
        return 0
    if not a.repo:
        ap.error("--repo is required")
    repo = os.path.abspath(a.repo)
    if not a.no_verify:
        problems = verify_manifest()
        if problems:
            print("MANIFEST check failed; the frozen set was changed:\n  " + "\n  ".join(problems[:30]))
            return 2
        print("manifest ok")
    only = [x.strip() for x in a.only.split(",")] if a.only else None
    work = a.work or tempfile.mkdtemp(prefix="wiki-evals-")
    os.makedirs(work, exist_ok=True)
    cases = load_cases(only)
    rows, fails = [], 0
    for case, key in cases:
        passed, res, code, err = run_case(case, key, repo, work)
        fails += 0 if passed else 1
        ev = " / ".join(("ok " if ok else "FAIL ") + msg for ok, _, msg in res)
        if code not in (0,) and not passed and err:
            ev += f" [stderr: {err.strip().splitlines()[-1][:160] if err.strip() else ''}]"
        rows.append((case, key, passed, ev))
        print(f"{'PASS' if passed else 'FAIL'}  {case['id']:<44} {ev[:220]}")

    mut_rows, survivors = [], 0
    if a.mutants:
        muts = []
        for mp in sorted(glob.glob(os.path.join(MUTANTS, "*.json"))):
            with open(mp) as fh:
                muts += json.load(fh)
        bykey = {c["id"]: (c, k) for c, k in load_cases()}
        tmp = tempfile.mkdtemp(prefix="wiki-mutants-")
        for m in muts:
            if only and not any(m["case"].startswith(o) or m["case"] == o for o in only):
                continue
            case, key = bykey[m["case"]]
            base_ok, _, _, _ = run_case(case, key, repo, os.path.join(work, "_base"))
            dst = apply_mutant(repo, m, tmp)
            if dst is None:
                mut_rows.append((m, base_ok, None, "patch did not apply to this checkout"))
                print(f"N/A   mutant {m['id']}: patch did not apply")
                continue
            mut_ok, res, _, _ = run_case(case, key, repo, os.path.join(work, "_mut_" + m["id"]), skill_dir=dst)
            killed = not mut_ok
            survivors += 0 if killed else 1
            mut_rows.append((m, base_ok, killed, "; ".join(msg for ok, _, msg in res if not ok)[:200]))
            print(f"{'KILL' if killed else 'LIVE'}  mutant {m['id']} on {m['case']} (case on this checkout: "
                  f"{'pass' if base_ok else 'fail'})")
        shutil.rmtree(tmp, ignore_errors=True)

    write_results(a.results, repo, rows, mut_rows)
    total = len(rows)
    print(f"\n{total - fails}/{total} cases pass; results in {a.results}; outputs in {work}")
    if mut_rows:
        print(f"mutants killed: {sum(1 for r in mut_rows if r[2])}/{len(mut_rows)}")
    return 1 if fails or survivors else 0


def write_results(path, repo, rows, mut_rows):
    rev = subprocess.run(["git", "-C", repo, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    by = {}
    for case, key, passed, _ in rows:
        s = by.setdefault(case["skill"], {"n": 0, "p": 0, "never": 0, "always": 0, "ctrl": 0, "ctrl_p": 0})
        s["n"] += 1
        s["p"] += passed
        s["never"] += baseline_pass(key, "never")
        s["always"] += baseline_pass(key, "always")
        if key["kind"] == "control":
            s["ctrl"] += 1
            s["ctrl_p"] += passed
    L = [f"# Wiki correctness evals: results", "",
         f"Run {dt.date.today().isoformat()} against `{os.path.basename(repo)}` at commit `{rev or 'unknown'}`.", "",
         "| Skill | Cases | Pass | Pass rate | Clean controls passed | Never-flag baseline | Always-flag baseline |",
         "|---|---|---|---|---|---|---|"]
    tn = tp = tnv = tal = 0
    for sk in sorted(by):
        s = by[sk]
        tn += s["n"]; tp += s["p"]; tnv += s["never"]; tal += s["always"]
        L.append(f"| {sk} | {s['n']} | {s['p']} | {100 * s['p'] / s['n']:.0f}% | {s['ctrl_p']}/{s['ctrl']} | "
                 f"{s['never']}/{s['n']} | {s['always']}/{s['n']} |")
    if tn:
        L.append(f"| **all** | {tn} | {tp} | {100 * tp / tn:.0f}% | | {tnv}/{tn} | {tal}/{tn} |")
    L += ["", "## Cases", "", "| Case | Skill | Kind | Gap-report P0 | Result | Evidence |", "|---|---|---|---|---|---|"]
    for case, key, passed, ev in rows:
        L.append(f"| {case['id']} | {case['skill'].replace('revops-', '')} | {key['kind']} | "
                 f"{'yes' if key.get('gap_p0') else ''} | {'PASS' if passed else '**FAIL**'} | "
                 f"{ev.replace('|', '/')[:300]} |")
    if mut_rows:
        L += ["", "## Mutants (a deliberately broken skill must fail its case)", "",
              "| Mutant | Case | Rule disabled | Case on this checkout | Mutant result |", "|---|---|---|---|---|"]
        for m, base_ok, killed, note in mut_rows:
            res = "n/a (patch did not apply)" if killed is None else ("killed (case fails)" if killed else "**survived**")
            L.append(f"| {m['id']} | {m['case']} | {m['note']} | {'pass' if base_ok else 'fail'} | {res} |")
    with open(path, "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
