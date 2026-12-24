#!/usr/bin/env python3
"""Before/after check for revops-deal-inspection on its sample data.

The question: which open commit deals should the forecast call challenge? The sample data plants a truth for each
commit deal (supported by the evidence, or not). Four answers are scored against it:

  accept-all   the "before": trust every stated commit (what a forecast call without inspection does)
  refuse-all   challenge every commit deal (the cautious control)
  skill        the skill's evidenced category, run with a given readings file
  oracle       the planted truth (the ceiling)

A good skill beats both accept-all and refuse-all. Run it with the generator's readings and with readings an
independent model wrote blind; the gap between the two is how much the result depends on the reader.

    python3 bench/inspection_ab.py [--readings path/to/readings.json ...]

Standard library only. Writes nothing outside a temporary folder.
"""

import argparse
import csv
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import deal_inspection as di  # noqa: E402

SAMPLE = os.path.join(SKILL, "sample-data")
# Planted truth: the open commit deals whose evidence does not support commit (see tools/make_deal_inspection_data.py).
UNSUPPORTED = {"OPP-105", "OPP-107", "OPP-108", "OPP-110", "OPP-111"}


def run(readings):
    out = tempfile.mkdtemp()
    argv = ["--opportunities", os.path.join(SAMPLE, "opportunities.csv"), "--evidence", os.path.join(SAMPLE, "evidence.csv"),
            "--config", os.path.join(SAMPLE, "config.json"), "--as-of", "2026-12-15", "--out", out]
    if readings:
        argv += ["--readings", readings]
    with redirect_stdout(io.StringIO()):
        di.main(argv)
    with open(os.path.join(out, "deals.csv"), encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    with open(os.path.join(out, "deal_inspection_summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)
    return rows, summary


def score(flagged, commit):
    tp = len(flagged & UNSUPPORTED)
    fp = len(flagged - UNSUPPORTED)
    fn = len(UNSUPPORTED - flagged)
    tn = len(commit) - tp - fp - fn
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    return {"challenged": len(flagged), "right": tp, "wrong": fp, "missed": fn, "correctly_trusted": tn,
            "precision": None if prec is None else round(prec, 3), "recall": None if rec is None else round(rec, 3),
            "accuracy": round((tp + tn) / len(commit), 3)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--readings", action="append", default=[],
                   help="readings file(s) to score; default: none and the sample's own readings.json")
    a = p.parse_args(argv)
    sets = a.readings or [None, os.path.join(SAMPLE, "readings.json")]
    rows, _ = run(None)
    commit = {r["deal"] for r in rows if r["status"] == "open" and r["category_meaning"] == "commit"}
    table = {"accept-all": score(set(), commit), "refuse-all": score(set(commit), commit),
             "oracle": score(set(UNSUPPORTED), commit)}
    for rset in sets:
        rows, summary = run(rset)
        flagged = {r["deal"] for r in rows if r["status"] == "open" and r["category_meaning"] == "commit"
                   and r["evidenced_category"] != "commit"}
        name = "skill, no readings" if rset is None else f"skill, {os.path.basename(os.path.dirname(rset))}/{os.path.basename(rset)}"
        table[name] = {**score(flagged, commit), "rejected_readings": summary["readings"]["rejected"]}
    print(json.dumps({"commit_deals": len(commit), "unsupported": sorted(UNSUPPORTED), "results": table}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
