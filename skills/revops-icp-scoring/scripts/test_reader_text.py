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


def scored(test, drop=(), dates=None):
    """report.md for the sample customers without the dropped columns."""
    d = tempfile.mkdtemp()
    test.addCleanup(__import__("shutil").rmtree, d)
    with open(os.path.join(SAMPLE, "customers.csv"), newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if "nrr_pct" in drop and "arr" in drop:
        for i, r in enumerate(rows):
            r["lifetime_revenue"] = str(1000 * (i + 1))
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
