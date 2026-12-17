#!/usr/bin/env python3
"""What the report tells its reader: no skill name, skill file, flag or setting name, whatever could not be assessed.
Run: python3 -m unittest test_reader_text (from this folder)."""

import re
import unittest

import territories as T
import test_review_round2 as base

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys

HEAD = ["rep,role,segment,quota,start_date"]


class ReaderText(base.Run):
    ACC = base.HouseRun.ACC

    def clean(self, reps, cfg=None, history=None):
        files = ["--history", self.write("history.csv", ["account_id,outcome,amount,close_date"] + history)] if history else []
        self.run_main(self.ACC, reps, *files, cfg=cfg)
        text = self.out("report.md")
        self.assertEqual(reader_leaks(text, T.DEFAULTS), [])
        return text

    def test_thinnest_input(self):
        self.clean(None)

    def test_no_quota_role(self):
        text = self.clean(HEAD + ["R1,SDR,Mid-market,100000,2024-01-05", "R2,SDR,Mid-market,100000,2024-01-05"])
        self.assertIn("no rep in a quota-carrying role has a quota", text)

    def test_no_attainment_to_go_by(self):
        text = self.clean(HEAD + [f"R{i},AE,Mid-market,100000,2024-01-05" for i in (1, 2, 3)])
        self.assertIn("no expected attainment was given and no dated, rep-level wins", text)
        text = self.clean(HEAD + [f"R{i},AE,Mid-market,100000,2026-10-05" for i in (1, 2, 3)],
                          {"currency": "EUR"}, [f"A{i},won,1000,2026-10-{i + 10}" for i in range(1, 9)])
        self.assertIn("no expected attainment was given", text)

    def test_attainment_given(self):
        text = self.clean(HEAD + [f"R{i},AE,Mid-market,100000,2024-01-05" for i in (1, 2, 3)],
                          {"expected_attainment": 85, "target": 900000, "date_order": "dmy"})
        self.assertIn("your figure of 85 read as 85.0%", text)

    def test_idle_days_given(self):
        self.ACC = [self.ACC[0] + ",last_activity,open_pipeline"] + [r + ",2026-01-05,0" for r in self.ACC[1:]]
        text = self.clean(HEAD + [f"R{i},AE,Mid-market,100000,2024-01-05" for i in (1, 2, 3)], {"idle_days": 45})
        self.assertIn("no activity in 45 days (the number of days you set)", text)

    def test_dates(self):
        for cfg in (None, {"date_order": "mdy"}):
            self.clean(HEAD + ["R1,AE,Mid-market,100000,25/03/2024", "R2,AE,Mid-market,100000,26/03/2024",
                               "R3,AE,Mid-market,100000,03/04/2024"], cfg)
        self.clean(HEAD + ["R1,AE,Mid-market,100000,03/04/2024", "R2,AE,Mid-market,100000,04/05/2024"])


if __name__ == "__main__":
    unittest.main()
