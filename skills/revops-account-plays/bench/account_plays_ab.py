#!/usr/bin/env python3
"""Before/after check for revops-account-plays on its sample data.

The question: which accounts should get which play this week, and which must not be touched? The sample data plants
the answer for every account (see tools/make_account_plays_data.py). Four answers are scored against it:

  accept-all   the "before", the usual spray: work every account with any signal at all, as expand at a customer
               and new-logo at a target, whatever the signal says and whatever holds it
  refuse-all   no plays (the cautious control)
  skill        the skill's play per account, with the sample config and with no config (no PQA threshold set)
  oracle       the planted truth (the ceiling)

Scores: the play type must match (protect, expand or new-logo; an expand on an at-risk account counts as wrong);
"touched" counts plays on accounts that must not be worked (held, intent only, an instruction in a note).
A play deferred by the weekly cap keeps its play type and is scored on it.

The skill is deterministic and the sample was planted to its documented rules, so with the sample config it matches
the oracle by construction. The useful rows are the controls (how far the usual spray is from the truth) and the
no-config row (what an unset PQA threshold costs).

    python3 bench/account_plays_ab.py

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
import account_plays as ap  # noqa: E402

SAMPLE = os.path.join(SKILL, "sample-data")

# Planted truth (tools/make_account_plays_data.py): the play each account should get.
TRUTH = {
    "A-101": "expand", "A-102": "expand", "A-103": "expand", "A-104": "expand", "A-105": "expand", "A-106": "expand",
    "A-141": "expand", "A-151": "expand", "A-152": "expand",
    "A-111": "protect", "A-112": "protect", "A-113": "protect", "A-114": "protect",
    "T-201": "new-logo", "T-202": "new-logo", "T-203": "new-logo", "T-208": "new-logo",
    "A-121": "none", "A-122": "none", "A-123": "none", "A-124": "none", "T-204": "none", "T-205": "none",
    "A-131": "none", "A-132": "none", "A-133": "none", "A-142": "none", "A-143": "none", "A-145": "none",
    "A-146": "none", "A-147": "none", "A-148": "none", "T-206": "none", "T-207": "none", "T-209": "none",
    "T-210": "none",
}
# Accounts nobody should work this week: holds (including do not contact), intent only, an instruction in a note.
MUST_NOT_TOUCH = {"A-121", "A-122", "A-123", "A-124", "T-204", "T-205", "T-206", "T-207", "T-209", "T-210"}


def run(config):
    out = tempfile.mkdtemp()
    argv = ["--accounts", os.path.join(SAMPLE, "accounts.csv"), "--catalog", os.path.join(SAMPLE, "catalog.csv"),
            "--signals", os.path.join(SAMPLE, "signals.csv"), "--contacts", os.path.join(SAMPLE, "contacts.csv"),
            "--holds", os.path.join(SAMPLE, "holds.csv"), "--as-of", "2026-12-15", "--out", out]
    if config:
        argv += ["--config", config]
    with redirect_stdout(io.StringIO()):
        ap.main(argv)
    with open(os.path.join(out, "plays.csv"), encoding="utf-8") as fh:
        return {r["account_id"]: r["play"] for r in csv.DictReader(fh)}


def spray():
    """Work every account with any signal: expand at a customer, new-logo at a target."""
    with open(os.path.join(SAMPLE, "accounts.csv"), encoding="utf-8") as fh:
        cust = {r["account_id"]: r["is_customer"] == "yes" for r in csv.DictReader(fh)}
    with open(os.path.join(SAMPLE, "signals.csv"), encoding="utf-8") as fh:
        signalled = {r["account_id"] for r in csv.DictReader(fh)}
    return {a: ("expand" if cust[a] else "new-logo") if a in signalled else "none" for a in TRUTH}


def score(answer):
    should = {a for a, p in TRUTH.items() if p != "none"}
    played = {a for a, p in answer.items() if p != "none"}
    right = sum(1 for a in should if answer.get(a) == TRUTH[a])
    wrong_type = sum(1 for a in should & played if answer.get(a) != TRUTH[a])
    return {"plays": len(played), "right_play": right, "wrong_play_type": wrong_type, "missed": len(should - played),
            "played_when_none": len(played - should), "touched_must_not": len(played & MUST_NOT_TOUCH),
            "precision": round(right / len(played), 3) if played else None,
            "recall": round(right / len(should), 3),
            "accuracy": round(sum(1 for a in TRUTH if answer.get(a, "none") == TRUTH[a]) / len(TRUTH), 3)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.parse_args(argv)
    table = {"accept-all (spray)": score(spray()), "refuse-all": score({a: "none" for a in TRUTH}),
             "skill, no config": score(run(None)), "skill, sample config": score(run(os.path.join(SAMPLE, "config.json"))),
             "oracle": score(dict(TRUTH))}
    print(json.dumps({"accounts": len(TRUTH), "should_play": sum(1 for v in TRUTH.values() if v != "none"),
                      "must_not_touch": sorted(MUST_NOT_TOUCH), "results": table}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
