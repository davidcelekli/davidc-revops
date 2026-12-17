#!/usr/bin/env python3
"""What the report tells its reader: a group is said to look strong only when it does, and no skill name, skill file, flag
or setting name is shown. Run: python3 -m unittest test_reader_text (from this folder)."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

import deal_journeys as dj
from test_conversion import ORDER, fixture, write_csv
from test_sample import DATA, command

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys


def text_of(test, opps, hist, cfg=None, *extra):
    d = tempfile.mkdtemp()
    test.addCleanup(__import__("shutil").rmtree, d)
    o = write_csv(os.path.join(d, "o.csv"), ["opportunity_id", "type", "segment", "owner", "amount", "status", "created_date",
                                             "close_date", "stage"], opps)
    args = [sys.executable, dj.__file__, "--opportunities", o, "--as-of", "2026-11-15", "--out", os.path.join(d, "out"), *extra]
    if hist:
        args += ["--stage-history", write_csv(os.path.join(d, "h.csv"), ["opportunity_id", "stage", "entered_date"], hist)]
    if cfg:
        with open(os.path.join(d, "c.json"), "w") as fh:
            json.dump(cfg, fh)
        args += ["--config", os.path.join(d, "c.json")]
    p = subprocess.run(args, capture_output=True, text=True)
    test.assertEqual(p.returncode, 0, p.stdout + p.stderr)
    with open(os.path.join(d, "out", "report.md"), encoding="utf-8") as fh:
        return fh.read()


class Skippers(unittest.TestCase):
    """Type Add-on skips Demo: those who pass it do so by skipping. Only a rate above the others' can look high."""

    def deals(self, addon_won):
        opps, hist = [], []
        for i in range(40):
            addon = i >= 20
            won = (i - 20) < addon_won if addon else i < 10
            opps.append((f"D{i}", "Add-on" if addon else "New", "SMB", "R1", 1000, "won" if won else "lost", "2026-05-01",
                         "2026-08-01", "Signed" if won else "Demo"))
            hist.append((f"D{i}", "Intro", "2026-05-01"))
            if not addon or not won and i % 2:
                hist.append((f"D{i}", "Demo", "2026-06-01"))
            if won:
                hist.append((f"D{i}", "Signed", "2026-07-01"))
        return text_of(self, opps, hist, {"stage_order": ["Intro", "Demo", "Signed"]})

    def line(self, text):
        hits = [x for x in text.splitlines() if "type Add-on at Demo" in x]
        self.assertEqual(len(hits), 1, text[:3000])
        return hits[0]

    def test_a_high_rate_looks_high(self):
        self.assertIn("looks like high conversion only because", self.line(self.deals(18)))

    def test_a_low_rate_does_not(self):
        got = self.line(self.deals(6))
        self.assertNotIn("high conversion", got)
        self.assertIn("most of those deals skip the stage", got)


class ReaderText(unittest.TestCase):
    def clean(self, text):
        self.assertEqual(reader_leaks(text, dj.DEFAULTS), [])

    @unittest.skipUnless(os.path.isdir(DATA), "needs the repo's sample-data/deal-journeys")
    def test_sample(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(command(d), capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(d, "report.md"), encoding="utf-8") as fh:
                self.clean(fh.read())

    def test_settings_given_statuses_unknown_and_dates_unclear(self):
        with tempfile.TemporaryDirectory() as d:
            opps, hist = fixture(d)
            acts = write_csv(os.path.join(d, "a.csv"), ["opportunity_id", "activity_date", "type", "contact_email"],
                             [("D1", "2026-01-05", "Email", "a@x.com"), ("D1", "2026-01-06", "Zzz", "a@x.com")])
            for cfg in ({"stage_order": ORDER, "silence_days": 12, "acceptance_stage": "Nowhere"}, {"stage_order": ORDER}, {"date_order": "mdy"}):
                with open(os.path.join(d, "c.json"), "w") as fh:
                    json.dump(cfg, fh)
                p = subprocess.run([sys.executable, dj.__file__, "--opportunities", opps, "--stage-history", hist, "--activities",
                                    acts, "--config", os.path.join(d, "c.json"), "--as-of", "2026-11-15", "--out",
                                    os.path.join(d, "o")], capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                with open(os.path.join(d, "o", "report.md"), encoding="utf-8") as fh:
                    self.clean(fh.read())
        rows = [(f"D{i}", "New", "SMB", "R1", 1000, s, "03/04/2026", "05/06/2026", "Demo") for i, s in
                enumerate(("won", "lost", "parked", "unqualified"))]
        self.clean(text_of(self, rows, None, {"date_order": "dmy"}))
        self.clean(text_of(self, [(*r[:6], "2026-03-04", "2026-05-06", "Demo") for r in rows], None))


if __name__ == "__main__":
    unittest.main()
