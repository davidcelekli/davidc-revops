#!/usr/bin/env python3
"""End-to-end tests for --from-skill presets covering the 7 newer RevOps skills:
revops-lead-lifecycle, revops-quota-capacity, revops-billing-collections,
revops-onboarding-support, revops-marketing-performance, revops-win-loss,
and revops-complete-audit.

Run from scripts/: python3 -m unittest test_newer_presets.py
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dashboard as bd  # noqa: E402
import presets  # noqa: E402

SKILLS_ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

CASES = [
    ("lead_lifecycle", "lead_lifecycle_summary.json",
     os.path.join(SKILLS_ROOT, "revops-lead-lifecycle", "examples", "report")),
    ("quota_capacity", "quota_capacity_summary.json",
     os.path.join(SKILLS_ROOT, "revops-quota-capacity", "examples")),
    ("billing_collections", "billing_summary.json",
     os.path.join(SKILLS_ROOT, "revops-billing-collections", "examples", "report")),
    ("onboarding_support", "onboarding_support_summary.json",
     os.path.join(SKILLS_ROOT, "revops-onboarding-support", "examples", "output")),
    ("marketing_performance", "marketing_summary.json",
     os.path.join(SKILLS_ROOT, "revops-marketing-performance", "examples", "report")),
    ("win_loss", "win_loss_summary.json",
     os.path.join(SKILLS_ROOT, "revops-win-loss", "examples")),
    ("complete_audit", "report.json",
     os.path.join(SKILLS_ROOT, "revops-complete-audit", "examples")),
]


class NewerSkillPresets(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="dash-new-presets-")
        self.addCleanup(shutil.rmtree, self.tmp)

    def _build(self, folder, name):
        out = os.path.join(self.tmp, name)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = bd.main(["--from-skill", folder, "--out", out])
        self.assertEqual(code, 0, f"{name}: exit {code}, stdout={buf.getvalue()}")
        spec_path = os.path.join(out, "dashboard.json")
        html_path = os.path.join(out, "dashboard.html")
        self.assertTrue(os.path.isfile(spec_path), f"{name}: dashboard.json missing")
        self.assertTrue(os.path.isfile(html_path), f"{name}: dashboard.html missing")
        with open(spec_path, encoding="utf-8") as fh:
            spec = json.load(fh)
        with open(html_path, encoding="utf-8") as fh:
            html = fh.read()
        self.assertTrue(spec.get("title"), f"{name}: missing title")
        self.assertEqual(len(spec.get("takeaways") or []), 3, f"{name}: expected 3 takeaways")
        self.assertGreaterEqual(len(spec.get("widgets") or []), 5, f"{name}: expected KPIs + charts")
        self.assertIn("<!DOCTYPE html>", html[:100].upper().replace("<!DOCTYPE HTML>", "<!DOCTYPE html>"))
        self.assertIn("<script", html)
        self.assertNotIn("https://cdn.", html)
        self.assertNotIn("/Users/", html)
        self.assertNotIn("/Users/", json.dumps(spec))
        return spec, html

    def test_all_seven_example_outputs_build_valid_dashboards(self):
        for kind, summary_file, folder in CASES:
            with self.subTest(kind=kind):
                self.assertTrue(os.path.isdir(folder), f"example folder missing: {folder}")
                self.assertEqual(presets.detect(folder), (kind, summary_file))
                spec, html = self._build(folder, kind)
                self.assertIn(presets.RUN_NAMES[kind].lower(), spec["source"].lower())
                self.assertGreater(len(html), 5000)

    def test_minimal_summary_only_folders_degrade_gracefully(self):
        for kind, summary_file, folder in CASES:
            with self.subTest(kind=kind):
                mini = os.path.join(self.tmp, f"mini-{kind}")
                os.makedirs(mini)
                shutil.copyfile(os.path.join(folder, summary_file), os.path.join(mini, summary_file))
                spec, _ = self._build(mini, f"out-mini-{kind}")
                self.assertTrue(spec.get("widgets"))

    def test_groups_the_skill_calls_too_small_never_lead_a_chart(self):
        """The marketing example has Podcast at 100% on two deals and the skill does not rank it."""
        spec, _ = self._build(dict((k, f) for k, _, f in CASES)["marketing_performance"], "mkt")
        chart = next(w for w in spec["widgets"] if w.get("id") == "channel-win-rate")
        self.assertNotIn("Podcast", json.dumps(chart))
        self.assertIn("left out: too few closed deals", chart["subtitle"])
        with open(os.path.join(self.tmp, "mkt", chart["data"]), encoding="utf-8") as fh:
            self.assertNotIn("Podcast", fh.read())
        spec, _ = self._build(dict((k, f) for k, _, f in CASES)["win_loss"], "wl")
        chart = next(w for w in spec["widgets"] if w.get("id") == "competitors")
        with open(os.path.join(self.tmp, "wl", chart["data"]), encoding="utf-8") as fh:
            self.assertNotIn("Brightlark", fh.read())    # 12 closed deals, marked small_sample

    def test_unrelated_report_json_is_not_misdetected_as_complete_audit(self):
        bogus = os.path.join(self.tmp, "bogus")
        os.makedirs(bogus)
        with open(os.path.join(bogus, "report.json"), "w", encoding="utf-8") as fh:
            json.dump({"hello": "world"}, fh)
        with self.assertRaises(presets.InputError):
            presets.detect(bogus)


if __name__ == "__main__":
    unittest.main()
