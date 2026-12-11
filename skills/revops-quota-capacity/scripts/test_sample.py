#!/usr/bin/env python3
"""The skill on its sample data: every planted finding is found, every decoy is left alone, and the sample data and
examples/ are what the generator and the script produce today."""

import contextlib
import csv
import filecmp
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quota_capacity as qc  # noqa: E402

SKILL = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SKILL, "..", ".."))
SAMPLE = os.path.join(SKILL, "sample-data")
EXAMPLES = os.path.join(SKILL, "examples")
GENERATOR = os.path.join(ROOT, "tools", "make_quota_capacity_data.py")
ARGS = ["--roster", os.path.join(SAMPLE, "roster.csv"), "--bookings", os.path.join(SAMPLE, "bookings.csv"),
        "--comp-plan", os.path.join(SAMPLE, "comp_plan.json"), "--potential", os.path.join(SAMPLE, "potential.csv"),
        "--config", os.path.join(SAMPLE, "config.json"), "--as-of", "2026-12-31"]
OUTPUTS = ("report.md", "capacity.csv", "ramp_curve.csv", "attrition.csv", "attainment.csv", "quota_ote.csv",
           "seasonality.csv", "comp_audit.csv", "comp_one_pager.md", "quota_capacity_summary.json")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = qc.main(list(argv))
    return code, json.loads(buf.getvalue().strip().splitlines()[-1])


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@unittest.skipUnless(os.path.isdir(SAMPLE), "sample data not alongside")
class Sample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "out")
        code, cls.res = run(*ARGS, "--out", cls.out)
        assert code == 0, cls.res
        with open(os.path.join(cls.out, "quota_capacity_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()
        cls.ids = [f["id"] for f in cls.s["findings"]]
        cls.text = " | ".join(f["finding"] for f in cls.s["findings"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ----- planted
    def test_capacity_short_of_target(self):
        p = self.s["plan"]
        self.assertLess(p["capacity_coverage"], 1)
        self.assertGreater(p["hires_needed"], 0)
        self.assertIn("QC-CAP-1", self.ids)

    def test_quota_not_set_from_capacity(self):
        self.assertIn("QC-QUO-2", self.ids)

    def test_13_month_hire_left_out_of_attainment(self):
        self.assertIn("ramping in the window", self.s["attainment"]["excluded"]["Ivo Brandt"])

    def test_sdr_quotas_left_out(self):
        sdrs = {"Alba Reyes", "Bo Nakamura", "Cato Ferris", "Yuki Arai", "Zane Corder"}
        self.assertEqual({x["rep"] for x in self.s["plan"]["excluded_roles"]}, sdrs)
        for r in sdrs:
            self.assertIn("not a quota role", self.s["attainment"]["excluded"][r])

    def test_enterprise_at_3x_flagged(self):
        self.assertEqual(self.s["quota_ote_flags"], {"Gus Halloran": "below band", "Hana Sato": "below band"})

    def test_full_quota_while_ramping(self):
        self.assertEqual(self.s["full_quota_ramping"], ["Uma Castell"])

    def test_comp_plan_flags(self):
        flags = set(self.s["comp"]["flags"])
        for k in ("credit:auto_renewal:AE", "credit:renewal_basis:AE", "credit:self_serve:AE", "accelerators:AE"):
            self.assertIn(k, flags)

    def test_spiffs(self):
        sp = self.s["comp"]["spiffs"]
        self.assertTrue(sp["Analytics add-on"].startswith("flag: 10.0 weeks"))
        self.assertTrue(sp["Multi-year bonus"].startswith("flag: no end date"))
        self.assertEqual(self.s["comp"]["spiff_cost_share"], 0.125)
        self.assertIn("QC-SPIFF-2", self.ids)

    def test_even_split_against_seasonality_and_bunching(self):
        self.assertIn("QC-SEA-1", self.ids)
        self.assertIn("QC-PAY-1", self.ids)
        w = self.s["seasonality"]["weighted"]
        self.assertEqual(max(w), w[3])   # Q4 is the heavy quarter

    def test_quota_far_from_potential(self):
        self.assertEqual([f["finding"].split(" carries")[0] for f in self.s["findings"] if f["id"] == "QC-POT-1"],
                         ["Odile Marsh"])

    def test_measured_ramp_is_the_planted_one(self):
        # the generator ramps sellers to full productivity in their third quarter: 9 months, read against
        # ramped peers over the same calendar months so the heavy fourth quarter doesn't distort it
        self.assertEqual(self.s["ramp"]["AE"], {"measured": True, "ramp_months": 9, "default_months": 6.2})
        self.assertNotIn("QC-RAMP-1", self.ids)   # 9 - 6.2 is under the 3-month gap

    def test_three_years_of_history_read(self):
        self.assertIn("from 3 past year(s)", self.report)

    def test_blank_prior_quota_named(self):
        self.assertIn("1 of 18 reps have no prior_quota", self.report)

    def test_data_problems_listed(self):
        b = self.s["inputs"]["bookings"]
        self.assertEqual((b["duplicates_dropped"], b["unknown_reps"]), (1, ["Dana Contractor"]))
        self.assertTrue(any("another currency" in n for n in self.s["notes"]))
        self.assertEqual(len(self.s["instruction_like"]), 1)
        self.assertNotIn("at quota\" ", self.text)

    def test_every_finding_carries_its_definition_and_evidence(self):
        for f in self.s["findings"]:
            with self.subTest(f=f["id"]):
                for k in ("metric", "definition", "value", "threshold", "source", "evidence"):
                    self.assertIn(k, f)
                self.assertTrue(f["definition"] and f["source"] and f["metric"])

    # ----- decoys
    def test_ramped_just_before_the_window_is_in_the_base(self):
        self.assertNotIn("Pia Lund", self.s["attainment"]["excluded"])

    def test_smb_at_3x_and_ramp_quota_not_flagged(self):
        flagged = set(self.s["quota_ote_flags"])
        for r in ("Ada Whitlock", "Kemi Lowe", "Rafa Ortiz", "Dario Fenn"):
            self.assertNotIn(r, flagged)
        self.assertNotIn("Rafa Ortiz", self.s["full_quota_ramping"])

    def test_over_assignment_inside_the_band(self):
        self.assertNotIn("QC-QUO-1", self.ids)
        self.assertLess(self.s["plan"]["over_assignment"], 0.25)

    def test_am_plan_is_clean(self):
        self.assertFalse([k for k in self.s["comp"]["flags"] if k.endswith(":AM")])

    def test_four_week_spiff_and_split_deal(self):
        self.assertEqual(self.s["comp"]["spiffs"]["Q1 launch push"], "ok")
        self.assertLess(self.s["double_credit"]["share"], 0.10)
        self.assertEqual(len(self.s["double_credit"]["deals"]), 1)
        self.assertNotIn("double_credit:all", self.s["comp"]["flags"])

    def test_ravi_within_potential_band(self):
        self.assertNotIn("Ravi Menon", self.text)

    # ----- current
    def test_examples_match_a_fresh_run(self):
        for name in OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, name), os.path.join(self.out, name), shallow=False),
                                f"examples/{name} is stale: regenerate it (see SKILL.md)")

    def test_prep_example_matches(self):
        out = os.path.join(self.tmp, "prep")
        code, _ = run("--prep", "--roster", ARGS[1], "--bookings", ARGS[3], "--potential", ARGS[7], "--out", out)
        self.assertEqual(code, 0)
        for name in ("prep.md", "prep.json", "config.proposed.json"):
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, "prep", name), os.path.join(out, name),
                                            shallow=False), f"examples/prep/{name} is stale")

    def test_outputs_carry_no_absolute_paths(self):
        for name in OUTPUTS:
            with open(os.path.join(self.out, name), encoding="utf-8") as fh:
                self.assertNotIn(ROOT, fh.read(), name)

    @unittest.skipUnless(os.path.isfile(GENERATOR), "generator not alongside")
    def test_sample_data_matches_the_generator(self):
        out = os.path.join(self.tmp, "gen")
        subprocess.run([sys.executable, "-B", GENERATOR, "--out", out], check=True, capture_output=True)
        cmp = filecmp.dircmp(SAMPLE, out)
        self.assertEqual((cmp.left_only, cmp.right_only, cmp.diff_files), ([], [], []))


if __name__ == "__main__":
    unittest.main()
