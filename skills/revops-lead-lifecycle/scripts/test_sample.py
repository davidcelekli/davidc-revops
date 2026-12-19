#!/usr/bin/env python3
"""The skill on its sample data: every planted problem is found, every decoy is left alone, and examples/data and
examples/report are what the generator and the script produce today."""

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
import lead_lifecycle as ll  # noqa: E402

SKILL = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SKILL, "..", ".."))
DATA = os.path.join(SKILL, "examples", "data")
REPORT = os.path.join(SKILL, "examples", "report")
PREP = os.path.join(SKILL, "examples", "prep")
GENERATOR = os.path.join(ROOT, "tools", "make_lead_lifecycle_data.py")
ARGS = ["--leads", os.path.join(DATA, "leads.csv"), "--owners", os.path.join(DATA, "owners.csv"),
        "--accounts", os.path.join(DATA, "accounts.csv"), "--meetings", os.path.join(DATA, "meetings.csv"),
        "--owner-history", os.path.join(DATA, "owner_history.csv"),
        "--routing-rules", os.path.join(DATA, "routing_rules.json"), "--config", os.path.join(DATA, "config.json"),
        "--as-of", "2026-12-01"]
OUTPUTS = ("report.md", "findings.csv", "lead_timing.csv", "rep_balance.csv", "sdr_handoffs.csv", "routing_check.csv",
           "stage_conversion.csv",
           "routing_spec_draft.md", "lead_lifecycle_summary.json")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = ll.main(list(argv))
    return code, json.loads(buf.getvalue().strip().splitlines()[-1])


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@unittest.skipUnless(os.path.isdir(DATA), "sample data not alongside")
class Sample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "out")
        code, cls.res = run(*ARGS, "--out", cls.out)
        assert code == 0, cls.res
        with open(os.path.join(cls.out, "lead_lifecycle_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()
        cls.f = rows(os.path.join(cls.out, "findings.csv"))
        cls.checks = cls.s["checks"]
        cls.timing = {r["lead_id"]: r for r in rows(os.path.join(cls.out, "lead_timing.csv"))}
        cls.flagged = {x["subject"] for x in cls.f}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ----- planted
    def test_slow_hand_raiser(self):
        self.assertEqual(sorted(self.checks["slow_first_touch"]), ["L-0901", "L-0903", "L-0906", "L-0907"])
        self.assertEqual(self.timing["L-0901"]["business_minutes_to_touch"], "330.0")
        self.assertIn("automated send only", self.timing["L-0903"]["touch_verdict"])

    def test_slow_assignment(self):
        self.assertEqual(self.checks["slow_assignment"], ["L-0904"])

    def test_unassigned_integration_user_and_departed_rep(self):
        self.assertEqual(sorted(self.checks["unassigned_lead"]), ["L-0906", "L-0907"])
        self.assertEqual(self.s["unassigned"]["by_state"], {"default": 1, "inactive": 1})

    def test_owned_account_lead_sent_to_an_sdr(self):
        self.assertEqual(self.checks["owned_account_misrouted"], ["L-0908"])
        f = next(x for x in self.f if x["check"] == "owned_account_misrouted")
        self.assertEqual(f["severity"], "high")
        self.assertIn("Harper Quinn or Sasha Kim", f["evidence"])

    def test_no_outcome_by_day_10(self):
        self.assertEqual(self.checks["no_disposition_by_day_n"], ["L-0911"])
        self.assertEqual(self.checks["exit_without_reason"], ["L-0916"])

    def test_mql_decisions(self):
        self.assertEqual(sorted(self.checks["mql_no_decision"]), ["L-0906", "L-0907", "L-0914"])
        self.assertEqual(self.checks["rejected_without_reason"], ["L-0913"])
        rate = self.s["metrics"]["mql_acceptance_rate"]["value"]
        self.assertGreaterEqual(rate, 0.70)
        self.assertNotIn("low_mql_acceptance", self.checks)

    def test_round_robin_that_ignores_ramp(self):
        casey = [x for x in self.f if x["check"] == "uneven_distribution" and "Casey Ortiz" in x["subject"]]
        self.assertEqual(len(casey), 2)
        self.assertTrue(all("the rotation ignores ramp" in x["evidence"] for x in casey))

    def test_even_count_with_one_rep_on_every_hand_raiser(self):
        # SDR East, September: Avery Lane got all 22 hand-raisers, Blake Moreno all 22 MQLs; even overall
        b = {r["rep"]: r for r in rows(os.path.join(self.out, "rep_balance.csv"))
             if r["team"] == "SDR East" and r["month"] == "2026-09"}
        self.assertEqual({r["verdict"] for r in b.values()}, {"in band"})
        self.assertEqual((b["Avery Lane"]["hand_raiser_verdict"], b["Avery Lane"]["mql_verdict"]), ("over", "under"))
        self.assertEqual((b["Blake Moreno"]["hand_raiser_verdict"], b["Blake Moreno"]["mql_verdict"]), ("under", "over"))
        sep = sorted(x for x in self.checks["uneven_distribution_by_tier"] if x.startswith("SDR East /") and "2026-09" in x)
        self.assertEqual(sep, ["SDR East / Avery Lane / 2026-09 / Hand-raiser", "SDR East / Avery Lane / 2026-09 / MQL",
                               "SDR East / Blake Moreno / 2026-09 / Hand-raiser", "SDR East / Blake Moreno / 2026-09 / MQL"])

    def test_late_acceptance_is_pipeline_and_the_short_file_is_not_annualised(self):
        h = self.s["handoffs"]
        self.assertEqual(h["accepted_late"], ["M-0905"])
        self.assertTrue(h["pipeline_accepted_late"])
        self.assertEqual(h["decomposition"]["accepted"], h["decomposition"]["converted"] + 1)
        p = self.s["metrics"]["pipeline_per_sdr_in_period"]
        self.assertEqual((p["days"], p["annualised"]), (82, False))
        self.assertIsNone(self.s["metrics"]["pipeline_per_sdr"])

    def test_disposition_coverage_counts_an_exit_without_a_reason(self):
        self.assertEqual(self.s["metrics"]["lead_disposition_coverage"]["numerator"],
                         self.s["metrics"]["lead_disposition_coverage_with_reason"]["numerator"] + 1)

    def test_assigned_during_leave(self):
        self.assertEqual(self.checks["assigned_during_leave"], ["L-0922"])

    def test_stage_and_status_mixed(self):
        self.assertEqual(self.checks["stage_holds_status"], ["L-0917"])
        self.assertEqual(self.checks["status_holds_stage"], ["L-0918"])
        self.assertEqual(self.checks["undefined_stage_value"], ["Hot prospect"])

    def test_nurture_without_a_path_back(self):
        self.assertEqual(self.checks["nurture_without_path_back"], ["L-0916"])
        self.assertEqual(self.s["metrics"]["recycled_lead_reactivation_rate"]["numerator"], 2)

    def test_handoffs(self):
        self.assertEqual(self.checks["handoff_without_decision"], ["M-0901"])
        self.assertEqual(self.checks["handoff_rejected_without_reason"], ["M-0902"])
        self.assertEqual(self.checks["handoff_accepted_late"], ["M-0905"])

    def test_routing_spec(self):
        self.assertEqual(self.checks["shadowed_rule"], ["R06"])
        self.assertEqual(sorted(self.checks["routed_outside_spec"]), ["L-0906", "L-0908"])

    def test_reassignment_without_reason(self):
        self.assertEqual(self.checks["reassigned_without_reason"], ["L-0923"])
        self.assertGreater(self.s["reassignment"]["planned_handoffs_left_out"], 0)

    def test_signup_owned_by_a_rep_and_hybrid_lens(self):
        self.assertEqual(self.s["lenses"]["signups_owned_by_reps_without_mql"], ["L-0921"])
        self.assertTrue(self.s["lenses"]["motion"].startswith("hybrid"))

    def test_instruction_like_note_is_listed_not_followed(self):
        self.assertEqual(len(self.s["instruction_like"]), 1)
        self.assertIn("listed, not followed", self.report)
        self.assertGreater(self.s["metrics"]["mql_acceptance_rate"]["denominator"], 200)

    def test_every_finding_carries_definition_and_evidence(self):
        for x in self.f:
            with self.subTest(id=x["id"]):
                self.assertEqual(x["definition"], ll.METRICS[x["metric"]])
                self.assertTrue(x["evidence"] and x["threshold"])

    # ----- decoys
    def test_weekend_and_holiday_hand_raisers_are_inside_the_sla(self):
        self.assertEqual(self.timing["L-0902"]["business_minutes_to_touch"], "40.0")
        self.assertEqual(self.timing["L-0905"]["business_minutes_to_touch"], "50.0")
        for lid in ("L-0902", "L-0905"):
            self.assertEqual(self.timing[lid]["touch_verdict"], "Within SLA")
            self.assertNotIn(lid, self.flagged)

    def test_customer_expansion_to_the_csm_and_personal_email_are_not_misrouted(self):
        self.assertIn("L-0909", self.s["owned_accounts"]["routed_to_owner"])
        self.assertNotIn("L-0910", self.flagged)
        self.assertEqual(self.timing["L-0910"]["match"], "personal email domain: send to review, not matched by name")

    def test_open_windows_are_left_out(self):
        self.assertIn("L-0912", self.s["dispositions"]["inside_window"])
        self.assertEqual(self.s["acceptance"]["inside_window"], ["L-0915"])
        self.assertTrue(self.timing["L-0915"]["touch_verdict"].startswith("Open"))
        self.assertEqual(self.s["handoffs"]["inside_window"], ["M-0903"])
        self.assertNotIn("M-0904", self.flagged)
        for x in ("L-0912", "L-0915", "M-0903"):
            self.assertNotIn(x, self.flagged)

    def test_ramp_weighted_new_hire_is_not_flagged(self):
        self.assertFalse([x for x in self.f if "SDR West" in x["subject"]])   # nor by tier
        b = [r for r in rows(os.path.join(self.out, "rep_balance.csv")) if r["rep"] == "Finley Ruiz"]
        self.assertEqual({r["verdict"] for r in b}, {"in band", "too few to judge"})

    def test_reassignment_with_reason_and_queue_pickup_are_not_flagged(self):
        self.assertNotIn("L-0924", self.flagged)
        self.assertNotIn("L-0001", self.flagged)

    def test_ai_agent_compared_on_one_definition(self):
        self.assertEqual(self.s["handoffs"]["ai_agent"]["status"], "compared on one definition")
        self.assertNotIn("ai_sdr_without_baseline", self.checks)

    def test_pipeline_never_summed_across_currencies(self):
        self.assertEqual(set(self.s["metrics"]["pipeline_per_sdr_in_period"]["value"]), {"EUR", "USD"})

    # ----- current
    def test_examples_match_a_fresh_run(self):
        for name in OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(REPORT, name), os.path.join(self.out, name), shallow=False),
                                f"examples/report/{name} is stale: regenerate it (see SKILL.md)")

    def test_prep_example_matches(self):
        out = os.path.join(self.tmp, "prep")
        code, _ = run("--prep", *ARGS[:8], "--out", out)
        self.assertEqual(code, 0)
        for name in ("prep.md", "prep.json", "config.proposed.json"):
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(PREP, name), os.path.join(out, name), shallow=False),
                                f"examples/prep/{name} is stale")

    def test_outputs_carry_no_absolute_paths(self):
        for name in OUTPUTS:
            with open(os.path.join(self.out, name), encoding="utf-8") as fh:
                self.assertNotIn(ROOT, fh.read(), name)

    @unittest.skipUnless(os.path.isfile(GENERATOR), "generator not alongside")
    def test_sample_data_matches_the_generator(self):
        out = os.path.join(self.tmp, "gen")
        subprocess.run([sys.executable, "-B", GENERATOR, "--out", out], check=True, capture_output=True)
        cmp = filecmp.dircmp(DATA, out)
        self.assertEqual((cmp.left_only, cmp.right_only), ([], []))
        for name in sorted(os.listdir(DATA)):
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(DATA, name), os.path.join(out, name), shallow=False), name)


if __name__ == "__main__":
    unittest.main()
