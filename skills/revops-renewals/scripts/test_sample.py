#!/usr/bin/env python3
"""The skill on the pack's sample data: every planted finding is found, every decoy is left alone, and the sample
data and examples/renewals are what the generator and the script produce today."""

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
import renewals as rn  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SAMPLE = os.path.join(ROOT, "sample-data", "renewals")
EXAMPLES = os.path.join(ROOT, "examples", "renewals")
GENERATOR = os.path.join(ROOT, "tools", "make_renewals_data.py")
ARGS = ["--contracts", os.path.join(SAMPLE, "contracts.csv"), "--doc-extract", os.path.join(SAMPLE, "doc_extract"),
        "--arr-movements", os.path.join(SAMPLE, "arr_movements.csv"),
        "--signals", os.path.join(SAMPLE, "health_signals.csv"), "--contacts", os.path.join(SAMPLE, "contacts.csv"),
        "--usage", os.path.join(SAMPLE, "usage.csv"), "--as-of", "2026-12-01"]
OUTPUTS = ("report.md", "renewal_calendar.csv", "at_risk.csv", "uplift.csv", "retention.csv", "renewals_summary.json",
           "health_matrix.json", "health_matrix.md")
HM = os.path.join(SAMPLE, "health_matrix")
HM_ARGS = ["--contracts", os.path.join(HM, "contracts.csv"), "--arr-movements", os.path.join(HM, "arr_movements.csv"),
           "--signals", os.path.join(HM, "health_signals.csv"), "--signals-long", os.path.join(HM, "signals_long.csv"),
           "--usage", os.path.join(HM, "usage.csv"), "--opportunities", os.path.join(HM, "opportunities.csv"),
           "--profile", os.path.join(HM, "profile.json"), "--as-of", "2026-12-01"]
HM_OUTPUTS = OUTPUTS + ("usage_burn.csv", "renewal_opportunities.csv", "expansion_ownership.csv")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = rn.main(list(argv))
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
        with open(os.path.join(cls.out, "renewals_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()
        cls.cal = {r["contract_id"]: r for r in rows(os.path.join(cls.out, "renewal_calendar.csv"))}
        cls.up = {r["contract_id"]: r for r in rows(os.path.join(cls.out, "uplift.csv"))}
        cls.risk = {r["account"]: r for r in rows(os.path.join(cls.out, "at_risk.csv"))}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ----- planted
    def test_missed_window(self):
        self.assertEqual(self.s["traps"]["missed_window"], ["R-1001"])

    def test_deadline_close(self):
        self.assertEqual(sorted(self.s["traps"]["deadline_close"]), ["R-1002", "R-1019", "R-1024"])
        # R-1024's three (3) months' notice counts back whole months from 2027-03-31
        self.assertEqual(self.cal["R-1024"]["notice_deadline"], "2026-12-31")

    def test_missing_notice_within_the_horizon_is_counted_by_hand(self):
        self.assertIn("R-1028", self.s["traps"]["count_by_hand"])   # renews in 110 days: past T-90, inside 180

    def test_below_escalator(self):
        self.assertEqual(self.s["uplift"]["below_escalator"], ["R-1024"])
        self.assertEqual(self.up["R-1024"]["short_of_escalator_amount"], "3200.0")
        self.assertIn("ashlowe_order_form.pdf p.2", self.up["R-1024"]["cap_source"])

    def test_usage_commitments(self):
        u = self.s["usage"]
        self.assertEqual((u["early_renewal"], u["slow_burn"], u["pay_as_you_go"]), (["R-1025"], ["R-1026"], ["R-1027"]))
        self.assertIn("## Usage commitments", self.report)

    def test_blank_basis_business_reading_is_at_risk(self):
        # R-1022: no basis stated; R-1003: 30 business days, roughly 42 calendar days back (passed)
        self.assertEqual(sorted(self.s["traps"]["at_risk_if_business_days"]), ["R-1003", "R-1022"])
        self.assertEqual(self.cal["R-1022"]["notice_deadline"], "2027-01-19")
        self.assertIn("earlier if business days", self.cal["R-1022"]["deadline_status"])
        self.assertIn("2026-12-26", self.report)
        self.assertIn("R-1023", self.s["traps"]["count_by_hand"])   # decoy: counted by hand, not at risk
        self.assertNotIn("R-1023", self.s["traps"]["at_risk_if_business_days"])

    def test_business_day_notice_counted_by_hand(self):
        self.assertIn("R-1003", self.s["traps"]["count_by_hand"])
        self.assertEqual(self.cal["R-1003"]["notice_deadline"], "")
        self.assertIn("count with the contract's calendar", self.cal["R-1003"]["deadline_status"])

    def test_uplift_over_cap_and_not_applied(self):
        self.assertEqual(self.s["uplift"]["over_cap"], ["R-1004"])
        self.assertEqual(self.s["uplift"]["not_applied"], ["R-1005"])

    def test_order_form_vs_amendment_conflict(self):
        self.assertEqual([(c["contract_id"], c["field"]) for c in self.s["conflicts"]], [("R-1017", "uplift_cap_pct")])
        self.assertTrue(self.up["R-1017"]["flag"].startswith("not assessed: conflicting"))
        self.assertEqual(self.cal["R-1017"]["notice_deadline"], "2027-03-01")   # from the order form, cited
        self.assertIn("quayside_order_form.pdf p.1", self.cal["R-1017"]["renewal_date_source"])

    def test_weak_document_reading_is_flagged(self):
        self.assertIn("weak reading (rowan_order_form.pdf p.3", self.cal["R-1018"]["checks"])

    def test_champion_left_inactive_and_red(self):
        self.assertIn("champion left", self.risk["Lakemont"]["reasons"])
        self.assertIn("champion inactive", self.risk["Marlow"]["reasons"])
        self.assertEqual(self.risk["Pinecrest"]["band"], "Red")

    def test_backtest_on_own_churn(self):
        bt = self.s["health"]["backtest"]
        self.assertEqual(bt["status"], "tested: separates")
        self.assertEqual((bt["churned_tested"], bt["excluded_unavoidable"]), (11, 1))
        self.assertEqual((bt["lift"]["Red"]["churned"], bt["lift"]["Red"]["accounts"]), (9, 10))
        self.assertEqual((bt["missed_churn"], bt["false_alarms"]), (2, 1))
        self.assertGreaterEqual(bt["auc"], 0.7)
        self.assertIn("Verdict: separates", self.report)
        self.assertNotIn("validated", self.report)

    def test_retention_by_quarter_month_and_cohort(self):
        ret = rows(os.path.join(self.out, "retention.csv"))
        self.assertEqual({r["grain"] for r in ret}, {"month", "quarter", "cohort", "trailing_12m"})
        h = self.s["retention"]["headline"]   # the 12 months to the last whole quarter, not one quarter
        self.assertEqual((h["window"], h["period"]), ("trailing 12 months", "2026-Q3"))
        q = [r for r in ret if r["grain"] == "quarter"]
        self.assertTrue(all(r["status"].startswith("ok") for r in q))
        self.assertTrue(any(int(r["logos_churned"]) > 0 for r in q))

    def test_instruction_like_note_is_flagged(self):
        self.assertEqual(len(self.s["instruction_like"]), 1)
        self.assertIn("contracts.csv row 23", self.report)

    # ----- decoys
    def test_renewed_contracts_are_not_traps(self):
        traps = self.s["traps"]["missed_window"] + self.s["traps"]["deadline_close"]
        for cid in ("R-1008", "R-1011"):
            self.assertNotIn(cid, traps)
            self.assertIn("renewed", self.cal[cid]["status"])

    def test_no_auto_renew_and_window_edge_are_not_traps(self):
        traps = self.s["traps"]["missed_window"] + self.s["traps"]["deadline_close"]
        self.assertNotIn("R-1009", traps)
        self.assertNotIn("R-1010", traps)
        self.assertEqual(self.cal["R-1010"]["days_to_deadline"], "31")

    def test_respected_caps_are_not_flagged(self):
        self.assertEqual(self.up["R-1006"]["flag"], "Within cap")
        self.assertEqual(self.up["R-1007"]["flag"], "Within cap")

    def test_non_champion_departure_and_60_days_are_not_flagged(self):
        flagged = {f["account"] for f in self.s["champion_flags"]}
        self.assertNotIn("Northgate", flagged)
        self.assertNotIn("Oakridge", flagged)
        self.assertEqual(flagged, {"Lakemont", "Marlow"})

    def test_churned_accounts_are_not_listed_at_risk(self):
        self.assertEqual(set(self.risk), {"Lakemont", "Marlow", "Pinecrest"})

    # ----- current
    def test_examples_match_a_fresh_run(self):
        for name in OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, name), os.path.join(self.out, name), shallow=False),
                                f"examples/renewals/{name} is stale: regenerate it (see SKILL.md)")

    def test_prep_example_matches(self):
        out = os.path.join(self.tmp, "prep")
        code, _ = run("--prep", "--contracts", ARGS[1], "--arr-movements", ARGS[5], "--signals", ARGS[7],
                      "--contacts", ARGS[9], "--out", out)
        self.assertEqual(code, 0)
        for name in ("prep.md", "prep.json", "config.proposed.json"):
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, "prep", name), os.path.join(out, name),
                                            shallow=False), f"examples/renewals/prep/{name} is stale")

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
        hm = filecmp.dircmp(HM, os.path.join(out, "health_matrix"))
        self.assertEqual((hm.left_only, hm.right_only, hm.diff_files), ([], [], []))
        sb = filecmp.dircmp(os.path.join(SAMPLE, "health_segments"), os.path.join(out, "health_segments"))
        self.assertEqual((sb.left_only, sb.right_only, sb.diff_files), ([], [], []))
        for sub in sorted(os.listdir(os.path.join(SAMPLE, "doc_extract"))):
            a, b = (os.path.join(x, "doc_extract", sub, "fields.json") for x in (SAMPLE, out))
            self.assertTrue(filecmp.cmp(a, b, shallow=False), sub)


    def test_pack_default_matrix_on_the_old_inputs(self):
        with open(os.path.join(self.out, "health_matrix.json"), encoding="utf-8") as fh:
            hm = json.load(fh)
        self.assertEqual(hm["mode"], "pack default")
        self.assertNotIn("health_matrix", self.s)     # summary and report keep their old shape
        self.assertEqual(hm["profile"]["pricing"]["how"], "detected: commitments and seat columns")
        self.assertEqual(hm["calibration"]["score"]["verdict"], "predicts")


@unittest.skipUnless(os.path.isdir(os.path.join(SAMPLE, "health_matrix")), "matrix sample not alongside")
class MatrixSample(unittest.TestCase):
    """The usage-priced API book in sample-data/renewals/health_matrix: its planted findings and decoys."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "out")
        code, cls.res = run(*HM_ARGS, "--out", cls.out)
        assert code == 0, cls.res
        with open(os.path.join(cls.out, "renewals_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "health_matrix.json"), encoding="utf-8") as fh:
            cls.hm = json.load(fh)
        cls.cal = {r["signal"]: r for r in cls.hm["calibration"]["rows"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_burn_and_api_keys_predict_logins_do_not(self):
        self.assertEqual(self.cal["commitment_burn"]["verdict"], "predicts")
        self.assertEqual(self.cal["api_keys_active"]["verdict"], "predicts")
        self.assertEqual(self.cal["usage"]["verdict"], "predicts nothing")

    def test_no_value_signal_and_mismatch_are_flagged(self):
        f = self.s["health_matrix"]["flags"]
        self.assertIn("webinars_attended", f["predicts nothing"])
        self.assertEqual(f["mismatch"], ["seat_utilisation"])
        self.assertEqual(self.s["health_matrix"]["weights"]["seat_utilisation"], 0)

    def test_slow_burn_accounts_are_at_risk_and_the_on_pace_decoy_is_not(self):
        self.assertEqual(self.s["health_matrix"]["weights_used"], "recommended")
        self.assertEqual(self.s["at_risk_action"], ["Halloway", "Marchetti", "Pellow"])
        self.assertNotIn("Quarrel Digital", self.s["at_risk"])

    def test_opportunity_checks(self):
        o = self.s["opportunities"]
        self.assertEqual((o["renewal_missing"], o["renewal_late"], o["renewal_on_time"]),
                         (["HM-2003"], ["HM-2001"], ["HM-2002"]))
        self.assertEqual(o["not_created_at_close"], ["D-9"])
        self.assertEqual((o["expansion_mixed_owner"], o["expansion_no_owner_role"]), (["X-3"], ["X-4"]))

    def test_example_matches_a_fresh_run(self):
        for name in HM_OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, "health_matrix", name),
                                            os.path.join(self.out, name), shallow=False),
                                f"examples/renewals/health_matrix/{name} is stale: regenerate it (see SKILL.md)")
                with open(os.path.join(self.out, name), encoding="utf-8") as fh:
                    self.assertNotIn(ROOT, fh.read(), name)


@unittest.skipUnless(os.path.isdir(os.path.join(EXAMPLES, "health_segments")), "sample data not alongside")
class SegmentsSample(unittest.TestCase):
    def test_examples_match_a_fresh_run(self):
        data, kept = os.path.join(SAMPLE, "health_segments"), os.path.join(EXAMPLES, "health_segments")
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out, True)
        p = lambda n: os.path.join(data, n)  # noqa: E731
        code, _ = run("--contracts", p("contracts.csv"), "--arr-movements", p("arr_movements.csv"), "--signals",
                      p("health_signals.csv"), "--signals-long", p("signals_long.csv"), "--contacts", p("contacts.csv"),
                      "--profile", p("profile.json"), "--as-of", "2026-12-01", "--out", out)
        self.assertEqual(code, 0)
        cmp = filecmp.dircmp(kept, out)
        self.assertEqual((cmp.left_only, cmp.right_only, cmp.diff_files), ([], [], []))


@unittest.skipUnless(os.path.isdir(os.path.join(EXAMPLES, "customer_checks")), "sample data not alongside")
class CustomerChecksSample(unittest.TestCase):
    def test_example_matches_a_fresh_run(self):
        kept = os.path.join(EXAMPLES, "customer_checks")
        data = os.path.join(kept, "data")
        with tempfile.TemporaryDirectory() as out:
            args = [x for f in ("contracts", "adoption", "activity", "opportunities")
                    for x in (f"--{f}", os.path.join(data, f"{f}.csv"))]
            code, res = run(*args, "--as-of", "2026-12-01", "--out", out)
            self.assertEqual(code, 0, res)
            for name in ("report.md", "renewals_summary.json", "adoption_depth.csv", "contact_gaps.csv", "churn_reasons.csv"):
                with self.subTest(name=name):
                    self.assertTrue(filecmp.cmp(os.path.join(kept, name), os.path.join(out, name), shallow=False),
                                    f"examples/renewals/customer_checks/{name} is stale: regenerate it (see SKILL.md)")


if __name__ == "__main__":
    unittest.main()
