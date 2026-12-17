#!/usr/bin/env python3
"""The report is for its reader: a label says the sum its number comes from, and no skill name, skill file, flag or
setting name is printed, in a full run or in the thinnest one (where most "not assessed" lines appear).
Run: python3 -m unittest test_reader_text (from this folder)."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

import pipeline_forecast as m
from test_pipeline_forecast import HIST40, SAMPLE, opp, run_cli, write_csv

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys


def settings():
    return list(m.DEFAULT_CONFIG) + ["coverage_target", "coverage_target_by_segment", "coverage_rule_tolerance", "date_order"]


class ReaderText(unittest.TestCase):
    def report(self, opps, cfg=None, files=None, args=()):
        with tempfile.TemporaryDirectory() as d:
            o, t, out = (os.path.join(d, x) for x in ("o.csv", "t.csv", "out"))
            write_csv(o, opps)
            write_csv(t, [{"period": "2026-Q4", "target": 1000}, {"period": "2027-Q1", "target": 1000}])
            argv = ["--opportunities", o, "--targets", t, "--as-of", "2026-11-30", "--out", out, *args]
            if cfg:
                with open(os.path.join(d, "c.json"), "w") as fh:
                    json.dump(cfg, fh)
                argv += ["--config", os.path.join(d, "c.json")]
            for flag, rows in (files or {}).items():
                write_csv(os.path.join(d, flag + ".csv"), rows)
                argv += ["--" + flag, os.path.join(d, flag + ".csv")]
            p = run_cli(*argv)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                return fh.read()

    def clean(self, text):
        self.assertEqual(reader_leaks(text, settings()), [])

    def test_the_thinnest_run(self):
        text = self.report([opp("A", 100, "Demo", "2026-10-01", "2026-12-01", status="open")])
        self.clean(text)
        self.assertIn("No currency stated", text)

    def test_a_missing_file_is_still_named_in_plain_words(self):
        rows = [opp("A", 100, "Demo", "2026-10-01", "2026-12-01", status="open")]
        text = self.report(rows, files={"call-calendar": [{"call_date": "2026-11-24"}]})
        self.clean(text)
        for words in ("no actions log", "no field history", "needs weekly pipeline snapshots"):
            self.assertIn(words, text)
        text = self.report(rows, {"stage_order": ["Demo", "Proposal"]}, files={"actions-log": [
            {"call_date": "2026-11-24", "action": "Call", "owner": "R1", "due": "2026-11-26", "done": ""}]})
        self.clean(text)
        self.assertIn("no call calendar", text)

    def test_settings_are_named_in_plain_words(self):
        rows = HIST40 + [opp("U1", 100, "Unqualified", "2026-01-01", "2026-05-01", status="lost"),
                         opp("Z1", 100, "Parked", "2026-10-01", "2026-12-01", status=""),
                         opp("B", 100, "Demo", "2026-10-01", "2026-12-01", status="open", currency="EUR")]
        self.clean(self.report(rows, {"coverage_target": 4, "coverage_rule_tolerance": 0.2, "coverage_target_by_segment":
                                      {"Startups": 3, "SMB": 3, "Enterprise": 5}, "acceptance_stage": "Nowhere"}))
        self.clean(self.report(rows, args=("--currency", "USD")))

    def test_date_notes(self):
        rows = [opp(f"D{i}", 100, "Demo", d, "2026-12-01", status="open") for i, d in enumerate(
            ("03/04/2026", "04/05/2026", "25/03/2026", "03/27/2026"))]
        for cfg in (None, {"date_order": "mdy"}, {"date_order": "dmy"}):
            text = self.report(rows[:2] if cfg is None else rows, cfg)
            self.assertIn("**Dates:**", text)
            self.clean(text)

    def test_the_names_a_user_gives_are_not_leaks(self):
        self.assertEqual(reader_leaks("No stage_notes column. Sales skills review for Revops-Os Ltd. See `deal_risks.csv`.", settings()), [])

    @unittest.skipUnless(os.path.isdir(SAMPLE), "sample data not here")
    def test_the_example_and_its_coverage_line(self):
        with open(os.path.join(HERE, "..", "..", "..", "examples", "pipeline-forecast", "report.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.clean(text)
        self.assertNotIn("bookings of those quarters / week-3", text)
        self.assertIn("Week-3 pipeline / all bookings of those quarters would give 2.5x", text)

    @unittest.skipUnless(os.path.isdir(SAMPLE), "sample data not here")
    def test_the_backtest(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, os.path.join(HERE, "backtest.py"), "--opportunities",
                                os.path.join(SAMPLE, "pipeline_opportunities.csv"), "--targets",
                                os.path.join(SAMPLE, "pipeline_targets.csv"), "--as-of", "2026-11-30", "--quarters", "2",
                                "--out", d], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(d, "backtest.md"), encoding="utf-8") as fh:
                self.clean(fh.read())


if __name__ == "__main__":
    unittest.main()
