#!/usr/bin/env python3
"""What a page tells its reader: a rep is called biased only when the forecast run's own verdict says so, the target
badges are explained once, and no skill name, skill file, flag or setting name is shown on any preset.
Run: python3 -m unittest test_reader_text (from this folder)."""

import csv
import json
import os
import re
import tempfile
import unittest

import build_dashboard as bd
from test_newer_presets import CASES
from test_pipeline_reader_text import page_text
from test_presets import EXAMPLES, FOLDERS, Base, have, load, save

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys

SETTINGS = ["band_pct", "cv_ok", "tier_share_range", "capture_flag", "loss_reason_share", "missing_reason_flag",
            "call_outcomes", "bias_flag", "date_order", "reply_types"]


@unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
class RepBias(Base):
    def page(self, *reps):
        """reps: (owner, bias, quarters, verdict); biased is what the forecast run's two flags say."""
        import shutil
        folder = os.path.join(self.dir, "pf")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["pipeline"]), folder)
        path = os.path.join(folder, "pipeline_summary.json")
        s = load(path)
        s["accuracy"]["reps"] = [{"owner": o, "bias": b, "periods": n, "verdict": v, "over_optimistic": v == "over-optimistic",
                                  "under_calling": v == "under-calling"} for o, b, n, v in reps]
        save(path, s)
        spec, _, html = self.preset("pipeline", folder)
        w = next(x for x in spec["widgets"] if x.get("id") == "rep-bias")
        risk = next(x for x in spec["sections"] if x["id"] == "risk")
        return w, next(t for t in spec["takeaways"] if "actuals" in t or "bias" in t), risk, page_text(html)

    def test_one_quarter_is_not_a_bias(self):
        w, take, risk, text = self.page(("Ada", 0.38, 1, "no clear bias yet"), ("Ben", 0.02, 1, "no clear bias yet"))
        self.assertNotIn("Discount", w["so_what"])
        self.assertIn("No rep has a clear bias yet", w["title"])
        self.assertIn("No rep has a clear bias yet", take)
        self.assertIn("Ada", take)
        self.assertIsNone(w.get("highlight"))
        self.assertNotIn("Ada", risk["claim"])
        self.assertNotIn("face value", w["so_what"])

    def test_the_rep_the_run_calls_biased_is_named_not_the_widest_bar(self):
        w, take, risk, text = self.page(("Ada", 0.38, 1, "no clear bias yet"), ("Cy", -0.2, 4, "under-calling"))
        self.assertTrue(w["title"].startswith("Cy calls -20%"), w["title"])
        self.assertIn("1 of 2 reps has a clear bias", w["title"])
        self.assertEqual(w["highlight"], ["Cy"])
        self.assertIn("Ada (+38%", w["so_what"])          # the longer bar is on the chart: say why it isn't the one named
        self.assertIn("to call it a bias", w["so_what"])
        self.assertIn("Cy", take)
        self.assertNotIn("Discount", w["so_what"])        # he calls under what closes: the fix is to add, not to discount
        self.assertIn("Cy", risk["claim"])

    def test_a_clear_bias_still_says_discount(self):
        w, take, _, _ = self.page(("Ada", 0.38, 4, "over-optimistic"), ("Ben", 0.02, 4, "within the bias limit"))
        self.assertIn("Discount Ada's", w["so_what"])
        self.assertIn("over 4 quarters, outside the ±10% bias band", take)

    def test_everyone_inside_with_enough_quarters(self):
        w, take, _, _ = self.page(("Ada", 0.03, 4, "within the bias limit"), ("Ben", 0.02, 4, "within the bias limit"))
        self.assertIn("All 2 reps call within ±10%", w["title"])
        self.assertIn("face value", w["so_what"])


class ReaderText(Base):
    def test_every_preset(self):
        for kind in FOLDERS:
            if have(kind):
                with self.subTest(kind=kind):
                    self.assertEqual(reader_leaks(page_text(self.preset(kind)[2]), SETTINGS), [])
        for kind, _, folder in CASES:
            if os.path.isdir(folder):
                with self.subTest(kind=kind):
                    self.assertEqual(reader_leaks(page_text(self.preset(kind, folder)[2]), SETTINGS), [])

    @unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
    def test_what_a_run_could_not_assess_is_said_in_plain_words(self):
        import shutil
        folder = os.path.join(self.dir, "pf")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["pipeline"]), folder)
        path = os.path.join(folder, "pipeline_summary.json")
        s = load(path)
        s["not_assessed"] = ["Handoffs: no owner history (--owner-history); run revops-lead-lifecycle first",
                             "Routing: no rules file (set routing_rules in the config, see references/method.md)"]
        save(path, s)
        text = page_text(self.preset("pipeline", folder)[2])
        self.assertIn("Handoffs: no owner history", text)
        self.assertIn("Routing: no rules file", text)
        self.assertEqual(reader_leaks(text), [])

    def test_the_badges_are_explained_once_and_only_when_used(self):
        if not have("pipeline"):
            self.skipTest("no example")
        text = page_text(self.preset("pipeline")[2])
        self.assertEqual(text.count("What the brackets mean"), 1)
        self.assertIn("[pack default] is a starting value", text)
        self.assertNotIn("[your policy] comes", text)

    def plain_page(self, rows, **w):
        with open(os.path.join(self.dir, "d.csv"), "w", newline="") as fh:
            csv.writer(fh).writerows(rows)
        spec = {"title": "Calls", "widgets": [{"type": "line", "title": "Calls", "data": "d.csv", "x": "day", "y": "calls",
                                                "position": {"sizeX": 12, "sizeY": 6}, **w}]}
        save(os.path.join(self.dir, "dashboard.json"), spec)
        bd.build(os.path.join(self.dir, "dashboard.json"), self.dir)
        with open(os.path.join(self.dir, "dashboard.html"), encoding="utf-8") as fh:
            return page_text(fh.read())

    def test_a_page_with_no_badge_and_unclear_dates(self):
        text = self.plain_page([["day", "calls"], ["03/04/2026", 1], ["04/05/2026", 2], ["05/06/2026", 2]])
        self.assertNotIn("What the brackets mean", text)
        self.assertIn("assumed to be month first", text)
        self.assertEqual(reader_leaks(text, SETTINGS), [])


if __name__ == "__main__":
    unittest.main()
