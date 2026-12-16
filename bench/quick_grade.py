#!/usr/bin/env python3
"""Grade a run in seconds with bench/adapter.py alone, for work in progress. Official scores come from report.py (Gradia).

    python3 bench/quick_grade.py --run-dir bench/out/<run_id> [--skills a,b] [--fails out.json]

Same pass rule as make_cases.py: numeric checks need rel_err within 0.005, the others hit as expected, both with ran true.
`known_gap` checks are counted apart, as report.py does. Exit 1 when a gated check fails.
"""
import argparse
import collections
import json
import os
import sys

import adapter


def passed(check, got):
    if not got.get("ran"):
        return False
    if check["class"] == "numeric":
        return got.get("rel_err") is not None and abs(got["rel_err"]) <= 0.005
    expect = check["expect"]
    return got.get("hit") is (bool(expect["hit"]) if "hit" in expect else True)


def grade(check, root, slug):
    try:
        return adapter.evaluate_check(check, root, slug)
    except Exception as e:  # noqa: BLE001 - same rule as adapter.grade
        return {"hit": False, "value": None, "ran": False, "error": type(e).__name__}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--skills")
    ap.add_argument("--fails", help="write every failing check here")
    a = ap.parse_args()
    root = adapter.resolve(a.run_dir)
    manifest = adapter.load_json(os.path.join(root, "manifest.json"))
    skills = set(a.skills.split(",")) if a.skills else set(manifest["skills"])
    table, fails = collections.defaultdict(lambda: [0, 0, 0, 0]), []
    for slug in sorted(manifest["companies"]):
        path = adapter.find_key(adapter.resolve(manifest["keys_dir"]), slug)
        for c in adapter.load_json(path)["checks"]:
            if c["skill"] not in skills:
                continue
            got = grade(c, root, slug)
            ok, gap = passed(c, got), bool(c.get("known_gap"))
            row = table[c["skill"]]
            row[2 * gap] += ok
            row[2 * gap + 1] += 1
            if not ok:
                fails.append({"slug": slug, "id": c["id"], "skill": c["skill"], "run": c["run"], "class": c["class"], "got": got,
                              "finding_type": c["finding_type"], "stretch": gap, "output_file": c["output_file"],
                              "locate": c["locate"], "expect": c["expect"], "note": c.get("note")})
    if a.fails:
        with open(a.fails, "w", encoding="utf-8") as fh:
            json.dump(fails, fh, indent=1, ensure_ascii=False)
    for skill in sorted(table):
        ok, n, sok, sn = table[skill]
        print(f"{skill:24} {ok}/{n}" + (f"   stretch {sok}/{sn}" if sn else ""))
    gated = [f for f in fails if not f["stretch"]]
    total = sum(r[1] for r in table.values())
    print(f"{'TOTAL':24} {total - len(gated)}/{total}")
    by = collections.Counter((f["skill"], f["finding_type"]) for f in gated)
    for (skill, kind), n in by.most_common(60):
        print(f"  {n:5} {skill} {kind}")
    return 1 if gated else 0


if __name__ == "__main__":
    sys.exit(main())
