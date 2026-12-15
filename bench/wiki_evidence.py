"""Inventory benchmark vintages and source notes for a wiki evidence review."""

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

from wiki_questions import WIKI

sys.path.insert(0, str(WIKI.parent.parent / "scripts"))
import wiki_graph

SOURCE_REF = re.compile(r"\[\^([\w-]+)\]")
YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")


def benchmark_rows(body):
    """Yield date text and row content from a metric's Benchmarks section."""
    in_benchmarks = False
    date_col = None
    for line in body.splitlines():
        if line.startswith("## "):
            in_benchmarks = line.strip() == "## Benchmarks"
            date_col = None
        if not in_benchmarks or not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        headings = [i for i, cell in enumerate(cells) if cell.lower().startswith(("date", "period", "vintage"))]
        if headings and date_col is None:
            date_col = headings[0]
            continue
        if date_col is not None and date_col < len(cells) and not re.fullmatch(r"[: -]+", cells[date_col]):
            yield cells[0], cells[date_col], line.strip()


def review(root, as_of, years):
    pages, errors = wiki_graph.load(str(root))
    if errors:
        raise ValueError(f"wiki could not be loaded: {errors[0]}")
    cutoff = as_of.year - years
    status = {"review_vintage": 0, "date_missing": 0, "future_vintage": 0, "within_window": 0}
    rows = []
    for path, page in sorted(pages.items()):
        if page["header"].get("type") != "Metric":
            continue
        sources = {source.get("id"): source for source in wiki_graph.as_list(page["header"].get("sources"))
                   if isinstance(source, dict)}
        previous, previous_fiscal = None, False
        for cohort, date, text in benchmark_rows(page["body"]):
            vintages = [int(year) for year in YEAR.findall(date)]
            same = date.lower() == "same"
            vintage = max(vintages) if vintages else previous if same else None
            fiscal = previous_fiscal if same else bool(re.search(r"\bfiscal\b|\bfy\s*\d", date, re.I))
            previous, previous_fiscal = vintage, fiscal
            references = []
            for source_id in dict.fromkeys(SOURCE_REF.findall(text)):
                ref = sources.get(source_id) or {}
                resource = ref.get("resource")
                target = wiki_graph.resolve(resource, path) if isinstance(resource, str) and resource.endswith(".md") else None
                note = pages[target]["header"] if target in pages else {}
                references.append({"id": source_id, "source_note": target, "resource": note.get("resource", resource),
                                   "published": note.get("x-revops-published"),
                                   "evidence": note.get("x-revops-evidence", ref.get("x-revops-evidence"))})
            published = [value["published"] for value in references
                         if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value["published"] or "")]
            calendar_year = (int(max(published)[:4])
                             if fiscal and vintage is not None and vintage > as_of.year
                             and published and max(published) <= as_of.isoformat() else vintage)
            if calendar_year is None:
                state = "date_missing"
            elif calendar_year > as_of.year:
                state = "future_vintage"
            elif calendar_year <= cutoff:
                state = "review_vintage"
            else:
                state = "within_window"
            status[state] += 1
            rows.append({"metric": path.lstrip("/"), "cohort": cohort, "date": date, "vintage": vintage,
                         "calendar_year_for_review": calendar_year, "status": state, "row": text, "sources": references})
    return {"as_of": as_of.isoformat(), "review_at_or_before_year": cutoff, "counts": status, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True, type=dt.date.fromisoformat)
    parser.add_argument("--years", default=3, type=int, help="review benchmark vintages this many years back or older")
    args = parser.parse_args()
    if args.years < 1:
        parser.error("--years must be positive")
    print(json.dumps(review(WIKI, args.as_of, args.years), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
