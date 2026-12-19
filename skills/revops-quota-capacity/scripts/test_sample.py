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
           "seasonality.csv", "comp_audit.csv", "replan.csv", "comp_one_pager.md", "quota_capacity_summary.json")
IN_YEAR = os.path.join(SAMPLE, "in-year")
IY_PLAIN = ["--roster", os.path.join(IN_YEAR, "roster.csv"), "--bookings", os.path.join(IN_YEAR, "bookings.csv"),
            "--comp-plan", os.path.join(IN_YEAR, "comp_plan.json"), "--config", os.path.join(IN_YEAR, "config.json")]
IY_ARGS = IY_PLAIN + ["--acknowledgements", os.path.join(IN_YEAR, "acknowledgements.csv"), "--as-of", "2027-06-30"]
IY_OUTPUTS = OUTPUTS + ("acknowledgements.csv",)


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

    def test_quarter_end_discount_is_list_value_weighted(self):
        # was the simple mean of per-booking discounts (18.61% vs 9.83%); now weighted by list value as the wiki
        # defines it, with the median beside it. The gap still clears 5 points, so "with deeper discounts" stays
        b = self.s["bunching"]
        self.assertEqual((b["discount_tail"], b["discount_rest"]), (18.4575, 9.9556))
        self.assertEqual((b["discount_tail_median"], b["discount_rest_median"]), (18.0, 10.0))
        self.assertIn("deeper discounts", " ".join(f["finding"] for f in self.s["findings"] if f["id"] == "QC-PAY-1"))
        self.assertNotIn("plan_acknowledgement", self.s)
        self.assertFalse(os.path.exists(os.path.join(self.out, "acknowledgements.csv")))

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
        sub = filecmp.dircmp(IN_YEAR, os.path.join(out, "in-year"))   # dircmp's diff_files is the top level only
        self.assertEqual((sub.left_only, sub.right_only, sub.diff_files), ([], [], []))

    # ----- the new sections stay quiet on a run before the plan year
    def test_before_the_plan_year_the_reforecast_is_not_assessed(self):
        r = self.s["replan"]
        self.assertEqual((r["in_plan_year"], r["triggers"], r["triggers_fired"]), (False, [], None))
        self.assertIn("Not assessed: the plan year has not started.", self.report)
        self.assertEqual(rows(os.path.join(self.out, "replan.csv")), [])
        self.assertNotIn("QC-PLAN-1", self.ids)

    def test_no_country_column_no_law_rows(self):
        self.assertFalse([x for x in rows(os.path.join(self.out, "comp_audit.csv")) if x["check"].startswith("law_")])
        self.assertEqual(self.s["plan_change_law"]["reason"], "not assessed: no country column in the roster")
        self.assertIn("Not assessed: no country column in the roster.", self.report)

    def test_still_seventeen_findings(self):
        self.assertEqual(len(self.ids), 17)


@unittest.skipUnless(os.path.isdir(IN_YEAR), "in-year sample data not alongside")
class InYear(unittest.TestCase):
    """The in-year scenario, as of 2027-06-30: every trigger and law row planted, with its decoy."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "out")
        code, cls.res = run(*IY_ARGS, "--out", cls.out)
        assert code == 0, cls.res
        with open(os.path.join(cls.out, "quota_capacity_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()
        cls.t = {t["trigger"]: t for t in cls.s["replan"]["triggers"]}
        cls.law = [(x["check"], x["status"]) for x in rows(os.path.join(cls.out, "comp_audit.csv"))
                   if x["check"].startswith("law_")]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_every_trigger_fires(self):
        r = self.s["replan"]
        self.assertEqual((r["in_plan_year"], r["months_elapsed"], r["triggers_fired"]), (True, 6, 4))
        self.assertEqual({k: t["fired"] for k, t in self.t.items()},
                         {"T1_pace": "yes", "T2_seats": "yes", "T3_attrition": "yes", "T4_projection": "yes"})
        self.assertEqual(r["plan_version"], "FY2027 plan of record v1, approved 2026-12-01")

    def test_pace_reads_the_plans_own_split(self):
        # planned-to-date = 11.5M x (22 + 24) / 100; the generator sets cumulative bookings at 80% of it
        self.assertEqual(self.s["replan"]["planned_to_date"], 5290000.0)
        self.assertEqual(self.s["replan"]["bookings_to_date"], 4232000.0)
        self.assertIn("2027-05-31", self.t["T1_pace"]["detail"])

    def test_one_seat_empty_one_filled(self):
        self.assertEqual((self.t["T2_seats"]["measured"], self.t["T2_seats"]["plan_assumption"]), (1, 2))
        self.assertIn("filled by Marta Weber", self.t["T2_seats"]["detail"])

    def test_attrition_and_the_unplanned_backfill(self):
        self.assertEqual(self.t["T3_attrition"]["measured"], 4)
        self.assertLess(self.t["T3_attrition"]["plan_assumption"], 4 / 1.5)
        self.assertIn("unplanned starts (backfills): Lucas Moreau", self.t["T3_attrition"]["detail"])

    def test_projection_under_the_band_is_high(self):
        self.assertLess(self.s["replan"]["projected_coverage"], 0.85)
        f = [f for f in self.s["findings"] if f["id"] == "QC-PLAN-1"]
        self.assertEqual([x["severity"] for x in f], ["high"])
        self.assertIn("new named version", f[0]["finding"])

    def test_the_plan_as_built_looked_fine(self):
        self.assertGreaterEqual(self.s["plan"]["capacity_coverage"], 1)
        self.assertNotIn("QC-CAP-1", [f["id"] for f in self.s["findings"]])

    def test_eur_booking_left_out_and_named(self):
        self.assertIn("Bookings in another currency this year are left out", self.report)
        self.assertIn("52,000", self.report)

    def test_law_rows(self):
        self.assertEqual(sorted(self.law), sorted([
            ("law_DE", "flag"), ("law_DE", "review"), ("law_FR", "flag"), ("law_FR", "review"), ("law_GB", "review"),
            ("law_US-CA", "flag"), ("law_EU", "review"), ("law_scope", "review"), ("law_accounting", "review")]))

    def test_law_decoys_are_recorded_not_flagged(self):
        checks = {c for c, _ in self.law}
        self.assertNotIn("law_NL", checks)        # consent recorded, change clause recorded
        self.assertNotIn("law_US-NY", checks)     # all signed
        self.assertIn("| NL | 3 |", self.report)
        self.assertIn("| US-NY | 2 |", self.report)
        self.assertEqual(self.s["plan_change_law"]["countries"],
                         {"DE": 5, "FR": 3, "GB": 2, "JP": 1, "NL": 3, "US-CA": 2, "US-NY": 2})
        self.assertIn("Not legal advice", self.report)

    def test_acknowledgements_measured(self):
        a = self.s["plan_acknowledgement"]
        self.assertEqual((a["plan_version"], a["effective_date"], a["recheck_date"]),
                         ("FY2027 sales plan (invented)", "2027-01-01", "2027-01-31"))
        by = a["by_country"]
        self.assertEqual(by["US-CA"]["at_effective"], {"signed": 1, "on_plan": 2, "rate": 0.5})   # typed: 80%
        self.assertEqual(by["US-NY"]["at_effective"], {"signed": 2, "on_plan": 2, "rate": 1.0})
        self.assertEqual((by["DE"]["at_effective"]["rate"], by["DE"]["at_30_days"]["rate"]), (0.5, 0.75))
        self.assertEqual(sorted(a["unsigned"]), ["Ethan Brooks", "Jonas Albrecht", "Kenji Mori"])
        self.assertEqual(a["late"], ["Anke Vogel", "Harry Clarke", "Lucas Moreau"])
        ca = [x for x in rows(os.path.join(self.out, "comp_audit.csv")) if x["check"] == "law_US-CA"]
        self.assertIn("1 of 2 (50%)", ca[0]["evidence"])
        self.assertIn("Ethan Brooks (signed another version only)", ca[0]["evidence"])

    def test_acknowledgement_decoys(self):
        st = {x["rep"]: x["status"] for x in rows(os.path.join(self.out, "acknowledgements.csv"))}
        for r in ("Grace Kim", "Owen Walsh", "Maya Torres", "Marta Weber"):
            self.assertEqual(st[r], "signed on time", r)
        self.assertNotIn("Tom Fischer", st)
        self.assertNotIn("Dana Contractor", st)
        self.assertEqual(self.s["plan_acknowledgement"]["not_on_roster"], ["Dana Contractor"])

    def test_without_the_file_the_typed_share_is_labelled_as_stated(self):
        out = os.path.join(self.tmp, "plain")
        code, _ = run(*IY_PLAIN, "--as-of", "2027-06-30", "--out", out)
        self.assertEqual(code, 0)
        ca = [x for x in rows(os.path.join(out, "comp_audit.csv")) if x["check"] == "law_US-CA"]
        self.assertEqual(ca[0]["status"], "flag")
        self.assertIn("80% (as stated in the comp plan, not measured)", ca[0]["evidence"])
        self.assertFalse(os.path.exists(os.path.join(out, "acknowledgements.csv")))

    def test_a_dip_of_one_month_is_not_a_trigger(self):
        out = os.path.join(self.tmp, "march")
        code, _ = run(*IY_ARGS[:-1], "2027-03-31", "--out", out)   # --as-of is last
        self.assertEqual(code, 0)
        with open(os.path.join(out, "quota_capacity_summary.json"), encoding="utf-8") as fh:
            t = {x["trigger"]: x for x in json.load(fh)["replan"]["triggers"]}
        self.assertIn("2027-02-28: $1,433,700 of $1,686,667 (85%)", t["T1_pace"]["detail"])   # below the band once
        self.assertEqual(t["T1_pace"]["fired"], "no")
        self.assertEqual(t["T3_attrition"]["fired"], "no")    # 2 leavers: over 1.5x but not 2 more than expected

    def test_examples_match_a_fresh_run(self):
        for name in IY_OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, "in-year", name), os.path.join(self.out, name),
                                            shallow=False), f"examples/in-year/{name} is stale: regenerate it")

    def test_outputs_carry_no_absolute_paths(self):
        for name in IY_OUTPUTS:
            with open(os.path.join(self.out, name), encoding="utf-8") as fh:
                self.assertNotIn(ROOT, fh.read(), name)


if __name__ == "__main__":
    unittest.main()
