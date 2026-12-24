#!/usr/bin/env python3
"""--profile: the same run's output under two company profiles leads with different wiki guidance, and a bad profile stops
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
SCRIPT = os.path.join(HERE, "renewals.py")
ARGS = ['--contracts', 'R/sample-data/renewals/contracts.csv', '--arr-movements',
        'R/sample-data/renewals/arr_movements.csv', '--signals', 'R/sample-data/renewals/health_signals.csv',
        '--contacts', 'R/sample-data/renewals/contacts.csv', '--usage', 'R/sample-data/renewals/usage.csv',
        '--as-of', '2026-12-01']
INPUTS = [a.replace("S/", SKILL + "/", 1).replace("R/", ROOT + "/", 1) if a[:2] in ("S/", "R/") else a for a in ARGS]
BIG = {"company": "Large field-sales company", "segments": {"size": "enterprise", "motion": "field-sales",
       "pricing_model": "seat-subscription", "deal_complexity": "complex-deal", "data_sensitivity": "sensitive-data"}}
SMALL = {"company": "Small product-led company", "segments": {"size": "smb", "motion": "plg",
         "pricing_model": "usage-based", "deal_complexity": "simple-deal", "offering": "api-product"}}
# what a report's reader can't act on: flags, skill names, file paths
LEAK = re.compile(r"(?<![\w-])--[a-z][a-z-]+|\brevops-[a-z-]+|\b[\w-]+/[\w./-]+\.(?:md|json|csv|py)\b|SKILL\.md")
sys.path.insert(0, HERE)
import revops_profile  # noqa: E402
try:   # the skill's own check of what a report's reader sees, when it has one
    from test_reader_words import leaks as own_leaks  # noqa: E402
except ImportError:
    try:
        from test_reader_text import reader_leaks as own_leaks  # noqa: E402
    except ImportError:
        own_leaks = None


@unittest.skipUnless(all(os.path.exists(a) for a in INPUTS if os.sep in a), "sample data not alongside")
class ProfileTailoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One run under the large company's profile; the small company's tailoring of the same run's output is
        worked out in process (the section is added after the run, so the skill's own work is the same)."""
        cls.tmp = tempfile.mkdtemp()
        path = os.path.join(cls.tmp, "big.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(BIG, fh)
        out = os.path.join(cls.tmp, "big")
        p = subprocess.run([sys.executable, SCRIPT, *INPUTS, "--profile", path, "--out", out],
                           capture_output=True, text=True)
        assert p.returncode == 0, p.stdout + p.stderr
        with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
            report = fh.read()
        with open(os.path.join(out, "profile_tailoring.json"), encoding="utf-8") as fh:
            cls.runs = {"big": (report, json.load(fh))}
        with open(revops_profile.guidance_path(SCRIPT), encoding="utf-8") as fh:
            cls.guidance = json.load(fh)
        small = revops_profile.tailor(revops_profile.read(SMALL), cls.guidance, out)
        cls.runs["small"] = ("# Report\n\n" + revops_profile.render(small), json.loads(json.dumps(small)))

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

    def test_lines_come_from_this_skill_s_own_pages(self):
        home = set(self.guidance["home_areas"])
        for name in ("big", "small"):
            for x in self.runs[name][1]["lines"]:
                self.assertTrue(x["page"].startswith("failure-modes/") or x["page"] in home, x["page"])

    def test_the_reader_sees_no_skill_words_even_when_nothing_was_found(self):
        guidance = self.guidance
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty, exist_ok=True)
        texts = [self.section("big")[1], self.section("small")[1],
                 revops_profile.render(revops_profile.tailor(revops_profile.read(BIG), guidance, empty))]
        self.assertNotIn("found in this run", texts[2])
        for text in texts:
            self.assertEqual(LEAK.findall(text), [])
            if own_leaks:
                self.assertEqual(own_leaks(text), [])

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


@unittest.skipUnless(all(os.path.exists(a) for a in INPUTS if os.sep in a), "sample data not alongside")
class TwoShapes(unittest.TestCase):
    """This skill's own profile shape still fits the health matrix and now also names the company's segments; the
    audit's shape tailors report.md only and leaves the health matrix as it is without a profile."""

    def run_with(self, prof):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        args = list(INPUTS)
        if prof is not None:
            path = os.path.join(d, "p.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(prof, fh)
            args += ["--profile", path]
        out = os.path.join(d, "o")
        p = subprocess.run([sys.executable, SCRIPT, *args, "--out", out], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        def read(f):
            if not os.path.exists(os.path.join(out, f)):
                return None
            with open(os.path.join(out, f), encoding="utf-8") as fh:
                return fh.read()
        return read("health_matrix.json"), read("report.md"), read("profile_tailoring.json")

    def test_the_audit_shape_leaves_the_health_matrix_alone(self):
        plain_matrix, plain_report, none = self.run_with(None)
        matrix, report, tailoring = self.run_with(BIG)
        self.assertIsNone(none)
        self.assertEqual(matrix, plain_matrix)
        self.assertIn("## For a company like this", report)
        self.assertTrue(report.endswith(plain_report.split("\n", 2)[2]))

    def test_its_own_shape_is_mapped_and_what_has_no_segment_is_named(self):
        own = {"pricing": "usage", "motion": "sales-led", "segment": "mid-market", "product": "api"}
        matrix, report, tailoring = self.run_with(own)
        t = json.loads(tailoring)
        self.assertEqual(t["profile"]["shape"], "renewals")
        self.assertEqual(t["profile"]["client"], {"size": ["mid-market"], "model": ["usage-based"],
                                                  "offering": ["api-product"]})
        self.assertIn("motion 'sales-led' has no single matching segment", report)
        self.assertIn('"mode": "fitted to your profile"', matrix)

    def test_its_own_shape_without_a_segment_runs_untailored(self):
        matrix, report, tailoring = self.run_with({"weights": "recommended"})
        self.assertIsNone(tailoring)
        self.assertNotIn("## For a company like this", report)


if __name__ == "__main__":
    unittest.main()
