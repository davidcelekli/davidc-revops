#!/usr/bin/env python3
"""Your own names in the deal desk: policy "columns" and "stage_values", approver titles, and --prep.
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
SCRIPT = os.path.join(HERE, "deal_check.py")
STAGES = {"won": "Booked", "lost": "Dead"}
TITLES = {"Manager": "Sales Mgr", "VP Sales": "RVP", "CFO": "CFO", "": ""}


def sh(*args):
    p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class TeamWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        with open(os.path.join(SAMPLE, "deals.csv"), newline="", encoding="utf-8") as fh:
            data = list(csv.reader(fh))
        head = data[0]
        st, ap = head.index("status"), head.index("approver_role")
        for r in data[1:]:
            r[st], r[ap] = STAGES[r[st]], TITLES[r[ap]]
        data[0] = ["Deal Stage" if h == "status" else "Disc %" if h == "discount_pct" else h for h in head]
        with open(os.path.join(d, "deals.csv"), "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(data)
        book = ["--price-book", os.path.join(SAMPLE, "price_book.csv"), "--invoices",
                os.path.join(SAMPLE, "invoices.csv")]
        cls.prep = sh("--prep", "--deals", os.path.join(d, "deals.csv"), *book, "--out", os.path.join(d, "prep"))
        cls.policy = os.path.join(d, "prep", "config.proposed.json")
        with open(cls.policy) as fh:
            cls.proposal = json.load(fh)
        cls.std = sh("--deals", os.path.join(SAMPLE, "deals.csv"), *book, "--as-of", "2026-11-30",
                     "--out", os.path.join(d, "std"))
        cls.mine = sh("--deals", os.path.join(d, "deals.csv"), *book, "--as-of", "2026-11-30", "--policy", cls.policy,
                      "--out", os.path.join(d, "mine"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_prep_proposes_stages_titles_and_columns(self):
        self.assertEqual(self.prep[0], 0)
        p = self.proposal
        self.assertEqual(p["columns"], {"Deal Stage": "status", "Disc %": "discount_pct"})
        self.assertEqual(p["stage_values"], {"Booked": "won", "Dead": "lost"})
        self.assertEqual((p["approver_rank"]["Sales Mgr"], p["approver_rank"]["RVP"]), (1, 2))
        self.assertEqual([t["approver"] for t in p["tiers"]], ["none", "Sales Mgr", "RVP", "CFO"])

    def test_same_findings_under_your_words(self):
        self.assertEqual((self.std[0], self.mine[0]), (0, 0))
        self.assertEqual(self.std[1]["won"], self.mine[1]["won"])
        self.assertEqual(self.std[1]["rule_counts"], self.mine[1]["rule_counts"])
        with open(os.path.join(self.d, "mine", "deal_checks.csv"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("RVP", text)

    def test_outputs_name_the_policy_file_not_its_folder(self):
        with open(os.path.join(self.d, "mine", "report.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("Policy: config.proposed.json.", text)
        self.assertNotIn(self.d, text)

    def test_status_values_is_accepted_too_and_checked(self):
        bad = os.path.join(self.d, "bad.json")
        with open(bad, "w") as fh:
            json.dump({"status_values": {"Booked": "closed"}}, fh)
        code, out = sh("--deals", os.path.join(self.d, "deals.csv"), "--price-book",
                       os.path.join(SAMPLE, "price_book.csv"), "--policy", bad, "--out", os.path.join(self.d, "x"))
        self.assertEqual(code, 1)
        self.assertIn("won, lost or open", out["error"])


if __name__ == "__main__":
    unittest.main()
