#!/usr/bin/env python3
"""Your own names in ICP scoring: config "columns" and "names", and --prep. Run: python3 -m unittest test_labels.py"""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
SCRIPT = os.path.join(HERE, "icp_score.py")
NAMES = {"Tier 1": "Named Accounts", "Tier 2": "Target Accounts", "Tier 3": "Long tail", "Enrich first": "Research first"}


def sh(*args):
    p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


def rewrite(src, dst, fn):
    """Copy a CSV through fn(header, row) -> (header, row)."""
    with open(src, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    head, body = rows[0], rows[1:]
    out = [fn(head, r) for r in [None] + body]
    with open(dst, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([out[0][0]] + [o[1] for o in out[1:]])


@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class TierNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        # a company type that contains a tier name, to prove data values are left alone
        for f in ("customers", "prospects", "lost_deals"):
            rewrite(os.path.join(SAMPLE, f + ".csv"), os.path.join(d, f + ".csv"),
                    lambda h, r: (h, r and [v.replace("AI-native", "Tier 1 Bank") for v in r]))
        with open(os.path.join(d, "names.json"), "w") as fh:
            json.dump({"names": NAMES}, fh)
        base = ["--customers", os.path.join(d, "customers.csv"), "--prospects", os.path.join(d, "prospects.csv"),
                "--lost", os.path.join(d, "lost_deals.csv")]
        cls.code0, _ = sh(*base, "--out", os.path.join(d, "std"))
        cls.code1, _ = sh(*base, "--config", os.path.join(d, "names.json"), "--out", os.path.join(d, "mine"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, run, name):
        with open(os.path.join(self.d, run, name), encoding="utf-8") as fh:
            return fh.read()

    def test_both_runs_succeed(self):
        self.assertEqual((self.code0, self.code1), (0, 0))

    def test_numbers_do_not_change(self):
        a = json.loads(self.read("std", "icp_model.json"))
        b = json.loads(self.read("mine", "icp_model.json"))
        self.assertEqual(b.pop("labels"), {"names": NAMES})
        self.assertEqual(a, b)

    def test_prospect_list_uses_your_names(self):
        with open(os.path.join(self.d, "mine", "scored_prospects.csv"), newline="", encoding="utf-8") as fh:
            tiers = {r["tier"] for r in csv.DictReader(fh)}
        self.assertTrue({"Named Accounts", "Target Accounts", "Long tail"} <= tiers)
        self.assertFalse(tiers & {"Tier 1", "Tier 2", "Tier 3", "Enrich first"})

    def test_report_uses_your_names_and_keeps_data_values(self):
        text = self.read("mine", "report.md")
        self.assertIn("Named Accounts", text)
        self.assertNotRegex(text, r"\bTier [123]\b(?! Bank)")
        self.assertIn("Tier 1 Bank", text)
        self.assertNotIn("Named Accounts Bank", text)

    def test_a_name_that_is_another_tier_is_refused(self):
        bad = os.path.join(self.d, "bad.json")
        with open(bad, "w") as fh:
            json.dump({"names": {"Tier 2": "Tier 1"}}, fh)
        code, out = sh("--customers", os.path.join(self.d, "customers.csv"), "--prospects",
                       os.path.join(self.d, "prospects.csv"), "--config", bad, "--out", os.path.join(self.d, "x"))
        self.assertEqual(code, 1)
        self.assertIn("standard name of 'Tier 1'", out["error"])


@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class Prep(unittest.TestCase):
    def test_prep_proposes_columns_and_tier_names_from_your_data(self):
        with tempfile.TemporaryDirectory() as d:
            order = ["Named", "Target", "Target", "Long tail", "Long tail", "Long tail"]
            i = iter(range(10 ** 6))
            rewrite(os.path.join(SAMPLE, "prospects.csv"), os.path.join(d, "p.csv"),
                    lambda h, r: (["Emp Count" if c == "employees" else c for c in h] + ["Account Tier"],
                                  r and r + [order[next(i) % 6]]))
            code, out = sh("--prep", "--customers", os.path.join(SAMPLE, "customers.csv"),
                           "--prospects", os.path.join(d, "p.csv"), "--out", os.path.join(d, "prep"))
            self.assertEqual(code, 0)
            with open(os.path.join(d, "prep", "config.proposed.json")) as fh:
                prop = json.load(fh)
            self.assertEqual(prop["columns"], {"Emp Count": "employees"})
            self.assertEqual(prop["names"], {"Tier 1": "Named", "Tier 2": "Target", "Tier 3": "Long tail"})
            self.assertEqual(out["to_confirm"], 2)   # the column, and which value is the best tier
            self.assertFalse(os.path.exists(os.path.join(d, "prep", "scored_prospects.csv")))   # nothing scored


if __name__ == "__main__":
    unittest.main()
