#!/usr/bin/env python3
"""Which page of the RevOps wiki does the bench test, by what, and how much?

Reads bench/wiki_map.json (how each page is tested), the wiki's graph.json (the list of pages) and the answer keys (the counts: nothing
is counted that a key does not hold). A page is one of:
  tested           checks grade a skill's output against the page's definition, from data
  audit_interview  only the complete audit can settle it, from what the team answers
  not_testable     no check, with the reason why
Short (exit 1): a page with no entry or no reason, an entry for a page the wiki lost, a test named in the map with no check in the keys,
and a page with no data check counted though a data check's note cites it or a lane's WIKI_COVERED claims it (count it, or say under
"considered" why it does not check the page's definition).
The status says what is planned and the counts say what exists, so a map that names a test nobody built fails here.

A complete-audit or shared finding type counts for a page only when the check's note names the page ("cited" in the map). The roster's
wiki tags say which simulated companies act a page out; wiki.json lists how many, and they are not a test.

Usage: python3 bench/wiki_coverage.py [--keys DIR ...] [--map FILE] [--graph FILE] [--roster FILE] [--out DIR]
Writes <out>/WIKI.md and wiki.json (default bench/reports/wiki). Exit 0 when no page is short, 1 naming each, 2 on a usage error.
"""
import argparse
import importlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

BENCH = Path(__file__).resolve().parent
GRAPH = BENCH.parent / "skills/revops-complete-audit/references/wiki/graph.json"
AUDIT = "complete-audit"
STATUSES = ("tested", "audit_interview", "not_testable")
LABEL = {"tested": "Tested from data", "audit_interview": "Audit interview only", "not_testable": "Not testable"}
PAGE = re.compile(r"(?<![\w-])(?:[a-z-]+/)?[a-z0-9-]+\.md")
TAGS = {"segments": "wiki_segments", "cases": "wiki_cases", "failure-modes": "wiki_failure_modes"}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def count(key_dirs):
    """{(skill, finding type, page or None): [checks, companies]}. A check that is in two folders counts once."""
    seen = defaultdict(dict)
    for folder in key_dirs:
        for f in sorted(Path(folder).glob("*.json")):
            key = read(f)
            for c in key.get("checks", []):
                seen[key.get("slug", f.stem)][c["id"]] = c
    n = defaultdict(lambda: [0, set()])
    for slug, checks in seen.items():
        for c in checks.values():
            for page in {None, *PAGE.findall(c.get("note") or "")}:
                cell = n[c["skill"], c["finding_type"], page]
                cell[0] += 1
                cell[1].add(slug)
    return n, len(seen)


def lane_claims():
    """{page: finding types} from the WIKI_COVERED dict of every cohort-3 module that has one."""
    out = defaultdict(set)
    sys.path.insert(0, str(BENCH / "gen"))
    try:
        for name in importlib.import_module("ext").MODULES:
            for page, kinds in (getattr(importlib.import_module(f"ext.{name}"), "WIKI_COVERED", None) or {}).items():
                out[page] |= set(kinds)
    except Exception as e:  # a lane that does not load is its own tests' business
        print(f"wiki_coverage: lane claims not read ({e!r})", file=sys.stderr)
    finally:
        sys.path.remove(str(BENCH / "gen"))
    return out


def entry_of(page, plan):
    return plan["pages"].get(page) or plan.get("folders", {}).get(page.split("/")[0] if "/" in page else None)


def matrix(pages, plan, counts, roster=(), claims=None):
    """(rows, short): one row per wiki page, and what is wrong."""
    rows, short = [], []
    audit = {k for s, k, _ in counts if s == AUDIT} - {k for s, k, _ in counts if s != AUDIT}
    cited = defaultdict(set)
    for s, kind, page in counts:
        if page and s != AUDIT:
            cited[page].add(kind)
    for page in sorted(pages):
        e = entry_of(page, plan)
        if not e:
            short.append(f"{page}: no entry in the map")
            continue
        row = {"page": page, "status": e.get("status"), "grades": e.get("grades"), "reason": e.get("reason"), "gap": e.get("gap"),
               "skill_gap": bool(e.get("skill_gap")), "checks": 0, "companies": 0, "tests": []}
        if row["status"] not in STATUSES:
            short.append(f"{page}: unknown status {row['status']!r}")
        if row["status"] != "tested" and not (e.get("reason") or "").strip():
            short.append(f"{page}: {row['status']} without a reason")
        if row["status"] == "not_testable" and e.get("tests"):
            short.append(f"{page}: called not testable, yet names tests")
        if row["status"] != "not_testable" and not e.get("tests"):
            short.append(f"{page}: {row['status']} but names no test")
        if row["status"] == "tested" and all(t["skill"] == AUDIT for t in e.get("tests", [])):
            short.append(f"{page}: called tested, yet only the audit interview covers it")
        if e.get("grades") == "part" and not e.get("gap"):
            short.append(f"{page}: tested in part, without saying what is missing")
        who = set()
        for t in e.get("tests", []):
            for kind in t["types"]:
                checks, slugs = counts.get((t["skill"], kind, page if t.get("cited") else None), (0, set()))
                row["tests"].append({"skill": t["skill"], "type": kind, "checks": checks, "companies": len(slugs)})
                row["checks"] += checks
                who |= slugs
                if not checks:
                    short.append(f"{page}: {t['skill']} {kind} has no check in the keys")
        row["companies"] = len(who)
        if all(t["skill"] == AUDIT for t in row["tests"]):
            known = {t["type"] for t in row["tests"]} | set(e.get("considered", {}))
            for kind in sorted((cited[page] | (set((claims or {}).get(page, ())) - audit)) - known):
                short.append(f"{page}: {row['status']}, yet {kind} cites or claims it; count it or say why not")
        row["considered"] = e.get("considered")
        tag = TAGS.get(page.split("/")[0])
        row["acted_out_by"] = sum(Path(page).stem in (c.get(tag) or []) for c in roster) if tag else None
        rows.append(row)
    for page in sorted(set(plan["pages"]) - set(pages)):
        short.append(f"{page}: in the map, not in the wiki")
    return rows, short


def folder(page):
    return page.split("/")[0] if "/" in page else "front pages"


def markdown(rows, short, companies, grades, keys):
    table = Counter((folder(r["page"]), r["status"]) for r in rows)
    kinds = sorted({k for k, _ in table}, key=lambda k: (-table[k, "tested"], -table[k, "audit_interview"], k))
    out = ["# What the bench tests of the RevOps wiki", "",
           f"Counted from the answer keys of {companies} companies in {' and '.join(f'`{os.path.relpath(k, os.path.dirname(BENCH))}`' for k in keys)}. " + (f"{len(short)} short." if short else "No page is short."), "",
           "| Pages | " + " | ".join(LABEL[s] for s in STATUSES) + " |", "|---|---:|---:|---:|"]
    out += [f"| {k} | " + " | ".join(str(table[k, s]) for s in STATUSES) + " |" for k in kinds]
    out += ["| **all** | " + " | ".join(f"**{sum(r['status'] == s for r in rows)}**" for s in STATUSES) + " |", ""]
    if short:
        out += ["## Short", ""] + [f"- {x}" for x in short] + [""]
    gaps = [r for r in rows if r["skill_gap"] or r["gap"]]
    out += ["## Skill gaps", "", "Pages no skill answers, or answers in part.", ""]
    out += [f"- `{r['page']}`: {r['gap'] or r['reason']}" for r in gaps] + [""]
    out += ["## Pages", "", "Graded: " + "; ".join(f"{k} = {v}" for k, v in grades.items()) + ".", ""]
    for k in kinds:
        mine = [r for r in rows if folder(r["page"]) == k]
        reasons = {r["reason"] for r in mine}
        if all(r["status"] == "not_testable" for r in mine) and len(reasons) == 1:
            out += [f"### {k} ({len(mine)})", "", f"Not testable: {reasons.pop()}", ""]
            continue
        out += [f"### {k} ({len(mine)})", "", "| Page | Status | Graded | Checks | Companies | By |", "|---|---|---|---:|---:|---|"]
        for r in mine:
            by = defaultdict(list)
            for t in r["tests"]:
                by[t["skill"]].append(f"{t['type']} {t['checks']}")
            out.append(f"| {Path(r['page']).stem} | {LABEL.get(r['status'], r['status'])} | {r['grades'] or ''} | {r['checks']} | {r['companies']} | "
                       + ("; ".join(f"{s}: {', '.join(x)}" for s, x in by.items()) or r["reason"] or "") + " |")
        out.append("")
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--keys", action="append", help="folder of answer keys; repeat to add more (default bench/keys)")
    p.add_argument("--map", default=BENCH / "wiki_map.json")
    p.add_argument("--graph", default=GRAPH)
    p.add_argument("--roster", default=BENCH / "roster.json")
    p.add_argument("--out", default=BENCH / "reports/wiki")
    a = p.parse_args(argv)
    keys = a.keys or [BENCH / "keys"]
    try:
        for d in keys:
            if not Path(d).is_dir():
                raise OSError(f"{d}: not a folder")
        pages = [n["path"].lstrip("/") for n in read(a.graph)["nodes"]]
        plan, roster = read(a.map), read(a.roster)["companies"] if Path(a.roster).is_file() else []
        counts, companies = count(keys)
    except (OSError, ValueError, KeyError) as e:
        print(f"wiki_coverage: {e}", file=sys.stderr)
        return 2
    rows, short = matrix(pages, plan, counts, roster, lane_claims())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    totals = {s: sum(r["status"] == s for r in rows) for s in STATUSES}
    (out / "wiki.json").write_text(json.dumps({"keys": [str(k) for k in keys], "companies": companies, "totals": totals, "short": short, "pages": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "WIKI.md").write_text(markdown(rows, short, companies, plan.get("grades", {}), keys) + "\n", encoding="utf-8")
    for x in short:
        print(f"SHORT {x}")
    print(f"{len(rows)} wiki pages, {companies} companies: {totals['tested']} tested, {totals['audit_interview']} audit interview only, "
          f"{totals['not_testable']} not testable ({sum(folder(r['page']) == 'sources' for r in rows)} of them source notes), {len(short)} short; {out / 'WIKI.md'}")
    return 1 if short else 0


if __name__ == "__main__":
    sys.exit(main())
