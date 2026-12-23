#!/usr/bin/env python3
"""Before/after check for revops-partner-deals on its sample data.

The question: which registrations, partner credits and private offers should a channel manager or the deal desk
challenge? The sample data plants a truth (tools/make_partner_deals_data.py lists every planted record and every
decoy). Answers are scored against it, over every registration, opportunity and private offer in the export:

  accept-all   the "before": trust every registration and every credit as recorded
  refuse-all   challenge every registration, every deal and every private offer
  skill        the records behind the skill's findings, run with the sample config
  skill, UTC   the same run with the programme's time zone left out, to show what the zone setting changes
  oracle       the planted truth (the ceiling)

A good skill beats both accept-all and refuse-all. The skill row is scored on data built to test it, so it shows the
checks work as written, not how often real exports contain these problems.

    python3 bench/partner_deals_ab.py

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
import partner_deals as pd  # noqa: E402

SAMPLE = os.path.join(SKILL, "sample-data")
# Planted truth: the records a person should challenge (see tools/make_partner_deals_data.py). PD-SEC-1 is not a
# challenge to the partner, so it is left out.
TRUTH = {"OPP-301", "OPP-302", "OPP-305", "OPP-306", "REG-207", "REG-211", "OPP-320", "REG-230", "OPP-340", "OPP-341",
         "OPP-345", "REG-250", "OPP-355", "OPP-357", "OPP-358", "REG-260", "REG-262", "REG-270", "OPP-375", "PO-9001",
         "REG-280", "OPP-385", "OPP-386", "OPP-391", "OPP-396"}


def run(config):
    out = tempfile.mkdtemp()
    argv = ["--registrations", os.path.join(SAMPLE, "registrations.csv"),
            "--opportunities", os.path.join(SAMPLE, "opportunities.csv"),
            "--bookings", os.path.join(SAMPLE, "bookings.csv"), "--config", config, "--as-of", "2026-12-15", "--out", out]
    with redirect_stdout(io.StringIO()):
        pd.main(argv)
    with open(os.path.join(out, "partner_deals_summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)
    return out, summary


def universe(out):
    """Every registration, every opportunity and every private offer in the run."""
    items = set()
    with open(os.path.join(out, "registrations.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            items.add(r["registration_id"])
            if r["private_offer_id"]:
                items.add(r["private_offer_id"])
    with open(os.path.join(out, "credit_checks.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            items.add(r["opportunity_id"])
            for po in filter(None, (x.strip() for x in r["private_offers"].split(","))):
                items.add(po)
    return items


def score(flagged, items):
    tp = len(flagged & TRUTH)
    fp = len(flagged - TRUTH)
    fn = len(TRUTH - flagged)
    tn = len(items) - tp - fp - fn
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    return {"challenged": len(flagged), "right": tp, "wrong": fp, "missed": fn, "correctly_trusted": tn,
            "precision": None if prec is None else round(prec, 3), "recall": None if rec is None else round(rec, 3),
            "accuracy": round((tp + tn) / len(items), 3)}


def flagged_by(summary):
    return {e for f in summary["findings"] if f["id"] != "PD-SEC-1" for e in f["evidence"]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.parse_args(argv)
    cfg = os.path.join(SAMPLE, "config.json")
    out, summary = run(cfg)
    items = universe(out)
    with open(cfg, encoding="utf-8") as fh:
        no_zone = {k: v for k, v in json.load(fh).items() if k != "timezone"}
    tmp = tempfile.mkdtemp()
    utc_cfg = os.path.join(tmp, "config-utc.json")
    with open(utc_cfg, "w", encoding="utf-8") as fh:
        json.dump(no_zone, fh)
    _, utc = run(utc_cfg)
    table = {"accept-all": score(set(), items), "refuse-all": score(set(items), items),
             "skill": score(flagged_by(summary), items), "skill, UTC": score(flagged_by(utc), items),
             "oracle": score(set(TRUTH), items)}
    print(json.dumps({"records": len(items), "to_challenge": len(TRUTH), "results": table}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
