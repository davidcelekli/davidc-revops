#!/usr/bin/env python3
"""Your own names in the data audit: config "columns" and "stage_values", and --prep.
Run: python3 -m unittest test_labels.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
SCRIPT = os.path.join(HERE, "data_audit.py")
STAGES = {"Closed Won": "Signed", "Closed Lost": "Dead - No Decision"}


def sh(*args):
    p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class TeamWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        with open(os.path.join(SAMPLE, "crm_opportunities.csv"), newline="", encoding="utf-8") as fh:
            data = list(csv.DictReader(fh))
        keep = [h for h in data[0] if h not in ("is_closed", "is_won")]   # only the stage says it is closed
        for name, ren, head in (("std.csv", {}, {}), ("mine.csv", STAGES, {"stage": "Opp Stage"})):
            with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow([head.get(h, h) for h in keep])
                w.writerows([[ren.get(r[h], r[h]) if h == "stage" else r[h] for h in keep] for r in data])
        acc = ["--accounts", os.path.join(SAMPLE, "crm_accounts.csv")]
        cls.prep = sh("--prep", "--opportunities", os.path.join(d, "mine.csv"), *acc, "--out", os.path.join(d, "prep"))
        with open(os.path.join(d, "prep", "config.proposed.json")) as fh:
            cls.proposal = json.load(fh)
        cls.std = sh("--opportunities", os.path.join(d, "std.csv"), *acc, "--as-of", "2026-11-30",
                     "--out", os.path.join(d, "std"))
        cls.mine = sh("--opportunities", os.path.join(d, "mine.csv"), *acc, "--as-of", "2026-11-30", "--config",
                      os.path.join(d, "prep", "config.proposed.json"), "--out", os.path.join(d, "mine"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, run, name):
        with open(os.path.join(self.d, run, name), encoding="utf-8") as fh:
            return fh.read()

    def test_prep_proposes_the_column_and_what_each_stage_means(self):
        self.assertEqual(self.prep[0], 0)
        self.assertEqual(self.proposal, {"columns": {"Opp Stage": "stage"},
                                         "stage_values": {"Dead - No Decision": "lost", "Signed": "won"}})

    def test_same_audit_under_your_words(self):
        self.assertEqual((self.std[0], self.mine[0]), (0, 0))
        for f in ("issues.csv", "fix_plan.csv", "report.md"):
            mine = self.read("mine", f)
            for std, yours in STAGES.items():
                mine = mine.replace(yours, std)
            self.assertEqual(mine, self.read("std", f), f)

    def test_dictionary_shows_your_header(self):
        with open(os.path.join(self.d, "mine", "data_dictionary_draft.csv"), newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        stage = [r for r in rows if r["object"] == "opportunity" and r["field"] == "stage"]
        self.assertEqual(stage[0]["label"], "Opp Stage")

    def test_bad_stage_values_are_refused(self):
        bad = os.path.join(self.d, "bad.json")
        with open(bad, "w") as fh:
            json.dump({"stage_values": {"Signed": "yes"}}, fh)
        code, out = sh("--opportunities", os.path.join(self.d, "mine.csv"), "--config", bad,
                       "--out", os.path.join(self.d, "x"))
        self.assertEqual(code, 1)
        self.assertIn("won, lost or open", out["error"])


if __name__ == "__main__":
    unittest.main()
