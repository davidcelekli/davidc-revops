#!/usr/bin/env python3
"""How well the wiki's own search finds the pages a practitioner question needs, with a ratchet for CI.

    python3 bench/wiki_search_recall.py report                 # per-question ranks and the totals
    python3 bench/wiki_search_recall.py check                  # exit 1 if a page found in the baseline is lost
    python3 bench/wiki_search_recall.py record                 # write the baseline after an intended change
    python3 bench/wiki_search_recall.py check --holdout        # the same on the held-out questions
    python3 bench/wiki_search_recall.py check --holdout2       # and on the second held-out set

Each question in fixtures/wiki-practitioner-questions.json names the wiki pages an answer needs. This asks
`wiki_query.py search` the question as written and records where each of those pages lands in the first --limit
results. No model is involved, so the result is the same on every run: it measures the search an agent starts from,
not the agent. bench/wiki_questions.py scores an agent's own trace.

`check` fails when a page that the baseline found within the limit is no longer found, or when a question in the
baseline has gone. Questions added after the baseline are reported, not gated, so adding a question never fails a
build; `record` takes them in. The baseline only grows: `record` refuses to drop a found page unless --allow-loss.

--holdout uses fixtures/wiki-search-holdout-questions.json and search_recall_holdout.json instead. A separate agent
wrote those 45 questions without seeing the search code, and the BM25F search was tuned without reading them. Don't
tune the search on their misses: a change that only helps there makes the held-out number meaningless.
--holdout2 does the same with fixtures/wiki-search-holdout2-questions.json (50 questions) and search_recall_holdout2.json:
a second set, written by another fresh agent that saw only a copy of the wiki pages.

`report --rewrites` searches each question together with its rewrites in fixtures/wiki-search-rewrites.json, as an
agent does with `search --also`. The rewrites were written by a model that saw the questions and the wiki's page
titles, nothing else. It is report only: the baselines gate the plain search.
"""
import argparse
import json
import os
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH.parent / "skills" / "revops-complete-audit" / "scripts"))
sys.path.insert(0, str(BENCH))
import wiki_query  # noqa: E402
from wiki_questions import QUESTIONS, WIKI, load_questions  # noqa: E402

BASELINE = BENCH / "search_recall.json"
HOLDOUT = BENCH / "fixtures" / "wiki-search-holdout-questions.json"
HOLDOUT_BASELINE = BENCH / "search_recall_holdout.json"
HOLDOUT2 = BENCH / "fixtures" / "wiki-search-holdout2-questions.json"
HOLDOUT2_BASELINE = BENCH / "search_recall_holdout2.json"
REWRITES = BENCH / "fixtures" / "wiki-search-rewrites.json"
SCHEMA = "revops-bench.search-recall.v1"
LIMIT = 10


def measure(questions, wiki, limit=LIMIT, rewrites=None):
    """{question id: {page: rank or None}} with ranks counted from 1 within the first `limit` results.
    With `rewrites` ({question id: [rewrite]}) each question is searched with them as `search --also`."""
    out = {}
    for q in questions:
        also = (rewrites or {}).get(q["id"])
        found = wiki.search(q["question"], limit=limit, also=also) if also else wiki.search(q["question"], limit=limit)
        hits = [c["path"] for c in found]
        out[q["id"]] = {p: (hits.index(p) + 1 if p in hits else None) for p in q["pages"]}
    return out


def totals(ranks):
    pages = [r for qs in ranks.values() for r in qs.values()]
    found = [r for r in pages if r is not None]
    top5 = [r for r in found if r <= 5]
    complete = sum(1 for qs in ranks.values() if qs and all(r is not None for r in qs.values()))
    first = [min([r for r in qs.values() if r is not None] or [0]) for qs in ranks.values()]
    return {"questions": len(ranks), "pages": len(pages), "pages_found": len(found),
            "page_recall": round(len(found) / len(pages), 3) if pages else 0.0,
            "pages_found_top5": len(top5),
            "page_recall_top5": round(len(top5) / len(pages), 3) if pages else 0.0,
            "questions_complete": complete,
            "mrr": round(sum(1 / r for r in first if r) / len(ranks), 3) if ranks else 0.0}


def found_sets(ranks):
    return {qid: sorted(p for p, r in qs.items() if r is not None) for qid, qs in ranks.items()}


def compare(baseline, ranks):
    """(problems, new_ids). A problem is a baseline question that's gone or a baseline page no longer found."""
    now = found_sets(ranks)
    problems = []
    for qid, pages in sorted(baseline["found"].items()):
        if qid not in now:
            problems.append("%s: question removed (run record if that was intended)" % qid)
            continue
        lost = sorted(set(pages) - set(now[qid]))
        if lost:
            problems.append("%s: no longer finds %s" % (qid, ", ".join(lost)))
    return problems, sorted(set(now) - set(baseline["found"]))


def load_baseline(path=BASELINE):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError("%s: unknown schema %r" % (path, data.get("schema")))
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("mode", choices=["report", "check", "record"])
    ap.add_argument("--questions", type=Path, default=QUESTIONS)
    ap.add_argument("--wiki", default=str(WIKI))
    ap.add_argument("--baseline", type=Path, default=BASELINE)
    ap.add_argument("--limit", type=int, default=None, help="results to look at (default: the baseline's, else %d)" % LIMIT)
    ap.add_argument("--holdout", action="store_true", help="use the held-out questions and their baseline")
    ap.add_argument("--holdout2", action="store_true", help="use the second held-out set and its baseline")
    ap.add_argument("--allow-loss", action="store_true", help="let record drop pages the baseline found")
    ap.add_argument("--rewrites", action="store_true",
                    help="report only: search each question with its rewrites from %s, as `search --also`" % REWRITES.name)
    args = ap.parse_args(argv)
    if args.holdout:
        args.questions, args.baseline = HOLDOUT, HOLDOUT_BASELINE
    if args.holdout2:
        args.questions, args.baseline = HOLDOUT2, HOLDOUT2_BASELINE

    baseline = load_baseline(args.baseline) if args.baseline.exists() else None
    limit = args.limit or (baseline["limit"] if baseline else LIMIT)
    rewrites = None
    if args.rewrites:
        if args.mode != "report":
            ap.error("--rewrites is for report only; the baselines measure the plain search")
        section = "holdout2" if args.holdout2 else "holdout" if args.holdout else "main"
        rewrites = json.loads(REWRITES.read_text(encoding="utf-8"))[section]
    ranks = measure(load_questions(args.questions), wiki_query.Wiki(args.wiki), limit, rewrites)
    summary = totals(ranks)

    if args.mode == "report":
        print(json.dumps({"limit": limit, "totals": summary, "ranks": ranks}, indent=1))
        return 0
    if baseline and baseline["limit"] != limit:
        print("the baseline was recorded with --limit %d; check with the same limit" % baseline["limit"])
        return 2
    if args.mode == "check":
        if baseline is None:
            print("no baseline at %s: run record first" % args.baseline)
            return 2
        problems, new = compare(baseline, ranks)
        print("search recall: %d of %d pages within the first %d results (%.1f%%), %d in the first 5 (%.1f%%), "
              "%d of %d questions complete, MRR %.3f; baseline %d pages" % (
                  summary["pages_found"], summary["pages"], limit, 100 * summary["page_recall"],
                  summary["pages_found_top5"], 100 * summary["page_recall_top5"], summary["questions_complete"],
                  summary["questions"], summary["mrr"], baseline["totals"]["pages_found"]))
        for p in problems:
            print("LOST  " + p)
        if new:
            print("not in the baseline yet (not gated): %s" % ", ".join(new))
        gained = summary["pages_found"] - baseline["totals"]["pages_found"]
        if not problems and gained > 0:
            print("%d more pages found than the baseline: run record to keep the gain" % gained)
        return 1 if problems else 0
    # record
    if baseline and not args.allow_loss:
        problems, _ = compare(baseline, ranks)
        if problems:
            print("refusing to record a baseline that loses pages (use --allow-loss if intended):")
            for p in problems:
                print("LOST  " + p)
            return 1
    data = {"schema": SCHEMA, "limit": limit, "totals": summary, "found": found_sets(ranks)}
    args.baseline.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("recorded %s: %s" % (os.path.relpath(args.baseline), json.dumps(summary)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
