#!/usr/bin/env python3
"""What the report tells its reader: the outcome it names is the one it used, and no skill name, skill file, flag or
setting name is shown. Run: python3 -m unittest test_reader_text (from this folder)."""

import csv
import os
import re
import subprocess
import sys
import tempfile
import unittest

import icp_score as m
from test_report_review import HAS_SAMPLE, HERE, SAMPLE, read, run

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys


def scored(test, drop=(), dates=None, few_arr=False):
    """report.md for the sample customers without the dropped columns."""
    d = tempfile.mkdtemp()
    test.addCleanup(__import__("shutil").rmtree, d)
    with open(os.path.join(SAMPLE, "customers.csv"), newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if "nrr_pct" in drop and ("arr" in drop or few_arr):
        for i, r in enumerate(rows):
            r["lifetime_revenue"] = str(1000 * (i + 1))
            r["arr"] = r["arr"] if i % 5 == 0 else ""
    if dates:
        for i, r in enumerate(rows):
            r["first_closed_won_date"] = dates[i % len(dates)]
    path = os.path.join(d, "customers.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, [c for c in rows[0] if c not in drop], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    p = subprocess.run([sys.executable, os.path.join(HERE, "icp_score.py"), "--customers", path, "--prospects",
                        os.path.join(SAMPLE, "prospects.csv"), "--out", os.path.join(d, "o")], capture_output=True, text=True)
    test.assertEqual(p.returncode, 0, p.stdout + p.stderr)
    return read(os.path.join(d, "o"))


@unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
class Outcome(unittest.TestCase):
    def line(self, text):
        return next(x for x in text.splitlines() if x.startswith("- Best customers:"))

    def test_lifetime_revenue(self):
        got = self.line(scored(self, ("nrr_pct", "arr")))
        self.assertIn("by **lifetime revenue**", got)
        self.assertIn("No usable NRR or ARR, so lifetime revenue was used", got)
        self.assertNotIn("so ARR was used", got)
        self.assertNotIn("ties broken by ARR", got)

    def test_the_poor_fit_side_is_named_by_its_reasons(self):
        mix = m.poor_fit_mix({"reason_groups": {"churn:partial_fit": 3, "lost:partial_fit": 17, "lost:unknown": 21, "lost:situational": 51},
                              "active": 55, "best": 22}, m.DEFAULTS)
        self.assertEqual(mix, "counted as poorer: 20 a partial fit (weight 0.5), 21 with no usable reason (weight 0.2), "
                              "33 active but not among the best (weight 0.3)")
        text = scored(self)
        self.assertNotIn("for fit reasons", text)
        self.assertIn("Lost or churned as not a fit |", text)
        self.assertNotIn("they match your best customers on", text)                  # few Tier 1 prospects have every value

    def test_a_won_date_is_only_asked_for_when_there_is_none(self):
        oot = {"days": 90, "verdict": "not assessed", "why": "8 wins in the last 90 days; at least 10 are needed"}
        self.assertNotIn("Add each customer", "\n".join(m.oot_lines(dict(oot, latest_date="2026-11-30"), {})))
        self.assertIn("Add each customer", "\n".join(m.oot_lines(dict(oot, latest_date=None), {})))

    def test_an_arr_column_too_empty_to_rank_on(self):
        got = self.line(scored(self, ("nrr_pct",), few_arr=True))
        self.assertIn("ties broken by ARR", got)
        self.assertIn("too few customers have an ARR to rank on it", got)
        self.assertNotIn("No usable NRR or ARR", got)

    def test_arr(self):
        got = self.line(scored(self, ("nrr_pct",)))
        self.assertIn("by **ARR**", got)
        self.assertIn("No usable NRR, so ARR was used", got)
        self.assertNotIn("ties broken by ARR", got)

    def test_nrr_needs_no_excuse(self):
        got = self.line(scored(self))
        self.assertIn("by **NRR**, ties broken by ARR", got)
        self.assertNotIn("No usable", got)


@unittest.skipUnless(HAS_SAMPLE, "sample data not generated")
class ReaderText(unittest.TestCase):
    def test_sample(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(d).returncode, 0)
            self.assertEqual(reader_leaks(read(d), m.DEFAULTS), [])

    def test_thin_and_undated(self):
        self.assertEqual(reader_leaks(scored(self, ("nrr_pct", "industry", "churn_reason")), m.DEFAULTS), [])
        self.assertEqual(reader_leaks(scored(self, dates=("03/04/2026", "04/05/2026")), m.DEFAULTS), [])

    def test_every_enrichment_source(self):
        self.assertEqual(reader_leaks("\n".join(m.ENRICH_SOURCES.values())), [])


if __name__ == "__main__":
    unittest.main()
