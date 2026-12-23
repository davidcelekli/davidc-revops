#!/usr/bin/env python3
"""Before/after check for revops-outbound-compliance on its sample data.

The question: which planned touches should not go out as planned? The sample data plants the action each touch should
get (sample-data/planted.json, written by tools/make_outbound_compliance_data.py). Five answers are scored against it:

  accept-all        the "before": send everything on the list
  refuse-all        block everything (the cautious control)
  suppression-only  what a sequencing tool does on its own: skip exact addresses on the unsubscribe list
  skill             the skill's action per touch
  oracle            the planted truth (the ceiling)

Two scores per answer. "Stop" is binary: should the touch go out as planned (send) or not (anything else)?
Precision and recall are for "not as planned". "Action" is the share of touches given exactly the planted action
(send, review, re-route, hold or suppress).

The planted truth and the skill come from the same author, so a perfect skill score shows the rules are applied as
written, not that the rules are right. The controls show how much the checks add over a plain list.

    python3 bench/outbound_compliance_ab.py

Standard library only. Writes nothing outside a temporary folder.
"""

import csv
import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import outbound_compliance as oc  # noqa: E402

SAMPLE = os.path.join(SKILL, "sample-data")
FILES = ["contacts", "suppression", "send_log", "templates", "accounts", "sender_profile"]


def run_skill():
    out = tempfile.mkdtemp()
    argv = []
    for f in FILES:
        argv += ["--" + f.replace("_", "-"), os.path.join(SAMPLE, f + ".csv")]
    argv += ["--config", os.path.join(SAMPLE, "config.json"), "--as-of", "2026-12-22", "--out", out]
    with redirect_stdout(io.StringIO()):
        oc.main(argv)
    with open(os.path.join(out, "sends.csv"), encoding="utf-8") as fh:
        got = {r["row"]: r["action"] for r in csv.DictReader(fh)}
    shutil.rmtree(out, ignore_errors=True)
    return got


def suppression_only(rows):
    with open(os.path.join(SAMPLE, "suppression.csv"), encoding="utf-8") as fh:
        opted = {r["email"].strip().lower() for r in csv.DictReader(fh) if "@" in r["email"]}
    return {k: ("suppress" if email in opted else "send") for k, email in rows.items()}


def score(answer, truth):
    keys = sorted(truth)
    tp = sum(1 for k in keys if answer[k] != "send" and truth[k] != "send")
    fp = sum(1 for k in keys if answer[k] != "send" and truth[k] == "send")
    fn = sum(1 for k in keys if answer[k] == "send" and truth[k] != "send")
    tn = len(keys) - tp - fp - fn
    exact = sum(1 for k in keys if answer[k] == truth[k])
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    return {"stop_accuracy": (tp + tn) / len(keys), "precision": prec, "recall": rec, "fp": fp, "fn": fn,
            "action_accuracy": exact / len(keys)}


def pct(v):
    return "n/a" if v is None else f"{100 * v:.0f}%"


def main():
    with open(os.path.join(SAMPLE, "planted.json"), encoding="utf-8") as fh:
        truth = {k: v["action"] for k, v in json.load(fh)["rows"].items()}
    with open(os.path.join(SAMPLE, "contacts.csv"), encoding="utf-8") as fh:
        rows, seen = {}, {}
        for r in csv.DictReader(fh):
            cid = r["contact_id"]
            seen[cid] = seen.get(cid, 0) + 1
            rows[cid if seen[cid] == 1 else f"{cid}#{seen[cid]}"] = r["email"].strip().lower()
    answers = {
        "accept-all": {k: "send" for k in truth},
        "refuse-all": {k: "hold" for k in truth},
        "suppression-only": suppression_only(rows),
        "skill": run_skill(),
        "oracle": dict(truth),
    }
    n_stop = sum(1 for v in truth.values() if v != "send")
    print(f"{len(truth)} planned touches; {n_stop} should not go out as planned.\n")
    print("| Answer | Stop accuracy | Precision | Recall | False stops | Missed | Exact action |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for name, ans in answers.items():
        s = score(ans, truth)
        print(f"| {name} | {pct(s['stop_accuracy'])} | {pct(s['precision'])} | {pct(s['recall'])} | {s['fp']} | {s['fn']} | "
              f"{pct(s['action_accuracy'])} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
