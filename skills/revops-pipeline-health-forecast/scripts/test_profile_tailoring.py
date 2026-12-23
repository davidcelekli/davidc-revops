#!/usr/bin/env python3
"""--profile: the same run under two company profiles leads with different wiki guidance, and a bad profile stops
the run before anything is written. Without --profile the report is unchanged (the sample and example tests)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SKILL, "..", ".."))
SCRIPT = os.path.join(HERE, "pipeline_forecast.py")
ARGS = ['--opportunities', 'R/sample-data/pipeline_opportunities.csv', '--targets',
        'R/sample-data/pipeline_targets.csv', '--stage-history', 'R/sample-data/pipeline_stage_history.csv',
        '--close-date-history', 'R/sample-data/pipeline_close_date_history.csv', '--snapshots',
        'R/sample-data/pipeline_snapshots.csv', '--forecast-calls', 'R/sample-data/pipeline_forecast_calls.csv',
        '--as-of', '2026-12-01']
INPUTS = [a.replace("S/", SKILL + "/", 1).replace("R/", ROOT + "/", 1) if a[:2] in ("S/", "R/") else a for a in ARGS]
BIG = {"company": "Large field-sales company", "segments": {"size": "enterprise", "motion": "field-sales",
       "pricing_model": "seat-subscription", "deal_complexity": "complex-deal", "data_sensitivity": "sensitive-data"}}
SMALL = {"company": "Small product-led company", "segments": {"size": "smb", "motion": "plg",
         "pricing_model": "usage-based", "deal_complexity": "simple-deal", "offering": "api-product"}}
# what a report's reader can't act on: flags, skill names, file paths
LEAK = re.compile(r"(?<![\w-])--[a-z][a-z-]+|\brevops-[a-z-]+|\b[\w-]+/[\w./-]+\.(?:md|json|csv|py)\b|SKILL\.md")


@unittest.skipUnless(all(os.path.exists(a) for a in INPUTS if os.sep in a), "sample data not alongside")
class ProfileTailoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.runs = {}
        for name, prof in (("big", BIG), ("small", SMALL)):
            path = os.path.join(cls.tmp, name + ".json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(prof, fh)
            out = os.path.join(cls.tmp, name)
            p = subprocess.run([sys.executable, SCRIPT, *INPUTS, "--profile", path, "--out", out],
                               capture_output=True, text=True)
            assert p.returncode == 0, p.stdout + p.stderr
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                report = fh.read()
            with open(os.path.join(out, "profile_tailoring.json"), encoding="utf-8") as fh:
                cls.runs[name] = (report, json.load(fh))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def section(self, name):
        report = self.runs[name][0]
        start = report.index("## For a company like this")
        end = report.index("\n## ", start + 1) if "\n## " in report[start + 1:] else len(report)
        return report, report[start:end]

    def test_the_section_sits_under_the_title_and_names_the_profile(self):
        for name, prof in (("big", BIG), ("small", SMALL)):
            report, section = self.section(name)
            self.assertTrue(report.startswith("# "))
            self.assertEqual(report.split("\n")[2], "## For a company like this")
            self.assertIn("Profile: %s:" % prof["company"], section)
            self.assertIn("What was adapted:", section)
            self.assertEqual(LEAK.findall(section), [])

    def test_two_profiles_lead_with_different_guidance(self):
        big, small = self.runs["big"][1], self.runs["small"][1]
        self.assertTrue(big["lines"] or big["cases"])
        self.assertTrue(small["lines"] or small["cases"])
        lead = lambda r: (r["lines"][:1], r["cases"][:1])
        self.assertNotEqual(lead(big), lead(small))
        for x in big["lines"]:
            self.assertTrue(set(x["segments"]) & {"enterprise", "field-sales", "seat-subscription", "complex-deal",
                                                   "sensitive-data"})
        for x in small["lines"]:
            self.assertTrue(set(x["segments"]) & {"smb", "plg", "usage-based", "simple-deal", "api-product"})

    def test_a_bad_profile_stops_before_any_output(self):
        path = os.path.join(self.tmp, "bad.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"segments": {"size": "giant"}}, fh)
        out = os.path.join(self.tmp, "bad")
        p = subprocess.run([sys.executable, SCRIPT, *INPUTS, "--profile", path, "--out", out],
                           capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("giant", p.stdout)
        self.assertFalse(os.path.exists(os.path.join(out, "report.md")))


if __name__ == "__main__":
    unittest.main()
