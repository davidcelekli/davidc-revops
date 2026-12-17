#!/usr/bin/env python3
"""The skill on its sample data: every planted finding is found, every decoy is left alone, and the sample data and
examples/report and examples/prep are what the generator and the script produce today."""

import contextlib
import filecmp
import csv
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
import marketing_performance as mp  # noqa: E402

SKILL = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SKILL, "..", ".."))
DATA = os.path.join(SKILL, "examples", "data")
REPORT = os.path.join(SKILL, "examples", "report")
PREP = os.path.join(SKILL, "examples", "prep")
GENERATOR = os.path.join(ROOT, "tools", "make_marketing_performance_data.py")
FILES = ["--opportunities", "opportunities.csv", "--history", "source_history.csv", "--touches", "touches.csv",
         "--spend", "spend.csv", "--revenue", "revenue.csv", "--leads", "leads.csv", "--signups", "signups.csv"]
ARGS = [os.path.join(DATA, a) if a.endswith(".csv") else a for a in FILES]
OUTPUTS = ("report.md", "marketing_summary.json", "sourced_pipeline.csv", "channels.csv", "attribution.csv",
           "mql_acceptance.csv", "cac_payback.csv", "credit_changes.csv", "plg.csv", "unit_economics.csv")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = mp.main(list(argv))
    return code, json.loads(buf.getvalue().strip().splitlines()[-1])


@unittest.skipUnless(os.path.isdir(DATA), "sample data not alongside")
class Sample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "report")
        code, cls.res = run(*ARGS, "--config", os.path.join(DATA, "config.json"), "--as-of", "2026-12-01",
                            "--out", cls.out)
        assert code == 0, cls.res
        with open(os.path.join(cls.out, "marketing_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()
        cls.ids = [f["id"] for f in cls.s["findings"]]
        cls.ch = {c["channel"]: c for c in cls.s["channels"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ----- planted
    def test_source_overwritten_on_a_closed_won_deal(self):
        self.assertIn("O-2001", self.s["credit_changed_after_creation"])
        f = next(f for f in self.s["findings"] if f["id"] == "credit-changed-after-creation")
        self.assertEqual(f["severity"], "high")
        self.assertEqual(f["evidence"][0]["opportunity_id"], "O-2001")
        self.assertIn("SDR -> Marketing", f["evidence"][0]["change"])
        self.assertEqual(sorted(self.s["credit_changed_after_creation"]), ["O-2001", "O-2002"])

    def test_source_set_late(self):
        self.assertEqual(self.s["credit_set_late"], ["O-2003"])

    def test_channel_and_import_values_in_the_source_field(self):
        f = next(f for f in self.s["findings"] if f["id"] == "source-field-mixes-channel")
        self.assertEqual(sorted(e["opportunity_id"] for e in f["evidence"]), ["O-2010", "O-2011", "O-2012", "O-2013", "O-2014"])
        blank = next(f for f in self.s["findings"] if f["id"] == "source-blank")
        self.assertTrue({"O-2015", "O-2016"} <= {e["opportunity_id"] for e in blank["evidence"]})

    def test_a_channel_with_fewer_leads_but_a_higher_win_rate_ranks_higher(self):
        ps, pr = self.ch["Paid social"], self.ch["Partner referral"]
        self.assertGreater(ps["leads"], pr["leads"])
        self.assertGreater(pr["win_rate_pct"], ps["win_rate_pct"])
        self.assertLess(pr["rank"], ps["rank"])
        self.assertEqual(ps["rank"], max(c["rank"] for c in self.s["channels"] if c["rank"]))
        self.assertIn("most-leads-lowest-quality", self.ids)

    def test_mql_acceptance_paid_social_and_the_trend(self):
        self.assertIn("mql-acceptance-low:channel:Paid social", self.ids)
        self.assertLess(self.s["mql_acceptance"]["by_channel"]["Paid social"], 50)
        self.assertIn("volume-up-acceptance-down", self.ids)
        runs = self.s["mql_acceptance"]["rejection_trigger_runs"]
        self.assertTrue(runs and runs[0][0] == "2026-07")

    def test_score_bands_do_not_line_up(self):
        self.assertFalse(self.s["score_bands"]["lines_up"])
        self.assertIn("score-bands-dont-separate", self.ids)

    def test_smb_payback_over_target(self):
        seg = self.s["cac_payback"]["segments"]
        self.assertEqual(seg["smb"]["verdict"], "over target")
        self.assertGreater(seg["smb"]["payback_months"], 12)
        self.assertIn("payback-over-target:smb", self.ids)

    def test_each_payback_finding_names_its_segment(self):
        f = next(f for f in self.s["findings"] if f["id"] == "payback-over-target:smb")
        self.assertTrue(f["value"].startswith("smb: "), f["value"])
        self.assertIn(f"** {f['value']} (threshold", self.report)

    def test_new_business_at_a_paying_account_and_quiet_pqas(self):
        self.assertEqual(self.s["product_led"]["new_business_at_paying"], ["O-2050"])
        f = next(f for f in self.s["findings"] if f["id"] == "pqa-not-worked")
        self.assertTrue(all(e["account"].startswith("pqa-quiet-") for e in f["evidence"]))

    def test_instruction_like_note_is_listed_not_followed(self):
        self.assertEqual(len(self.s["instruction_like"]), 1)
        self.assertIn("column notes", self.s["instruction_like"][0]["where"])
        self.assertNotEqual(self.s["sourced_pipeline"]["by_source"]["marketing"]["value_share"], 1.0)

    def test_attribution_models_shown_side_by_side_and_disagree(self):
        tops = self.s["influence"]["top_channel_by_model"]
        self.assertEqual(set(tops), {"first_touch_value", "last_touch_value", "linear_value"})
        self.assertNotEqual(tops["first_touch_value"], tops["last_touch_value"])
        self.assertIn("The models disagree on the top channel", self.report)
        i = self.s["influence"]
        self.assertGreater(i["value"], i["sourced_value"])   # influence is wider than sourcing, never added to it

    def test_every_finding_carries_definition_and_evidence(self):
        for f in self.s["findings"]:
            with self.subTest(f=f["id"]):
                for k in ("metric", "definition", "value", "threshold", "threshold_source", "wiki"):
                    self.assertTrue(f[k], k)
                self.assertTrue(all(w.startswith("https://github.com/davidcelekli/davidc-revops/") for w in f["wiki"]))

    def test_no_unplanned_findings(self):
        self.assertEqual(sorted(self.ids), sorted([
            "credit-changed-after-creation", "payback-over-target:smb", "credit-set-late", "most-leads-lowest-quality",
            "mql-acceptance-low:all:all", "mql-acceptance-low:channel:Paid social", "new-business-at-paying-account",
            "pqa-not-worked", "rejection-trigger", "score-bands-dont-separate", "source-blank",
            "source-field-mixes-channel", "volume-up-acceptance-down", "instruction-like-text"]))

    # ----- decoys
    def test_set_at_creation_case_change_and_channel_change_are_not_flagged(self):
        flagged = set(self.s["credit_changed_after_creation"]) | set(self.s["credit_set_late"])
        for oid in ("O-2004", "O-2005", "O-2006"):
            self.assertNotIn(oid, flagged)

    def test_small_sample_channel_is_not_ranked(self):
        self.assertIsNone(self.ch["Podcast"]["rank"])
        self.assertGreater(self.ch["Podcast"]["index"], self.ch["Partner referral"]["index"])

    def test_enterprise_payback_within_its_target(self):
        e = self.s["cac_payback"]["segments"]["enterprise"]
        self.assertGreater(e["payback_months"], 18)
        self.assertEqual(e["verdict"], "within target")
        self.assertNotIn("payback-over-target:enterprise", self.ids)

    def test_mqls_inside_the_window_are_not_rejected(self):
        self.assertEqual(self.s["mql_acceptance"]["inside_window"], 3)

    def test_expansion_at_a_paying_account_is_not_flagged(self):
        self.assertNotIn("O-2051", self.s["product_led"]["new_business_at_paying"])

    def test_duplicate_counted_once_and_renewals_left_out(self):
        self.assertTrue(any("O-2020 repeats row" in n for n in self.s["data_notes"]))
        self.assertGreater(self.s["sourced_pipeline"]["renewals_left_out"], 0)
        shares = self.s["sourced_pipeline"]["by_source"]
        self.assertAlmostEqual(sum(v["value_share"] for v in shares.values()), 1.0, places=3)

    # ----- current
    def test_examples_match_a_fresh_run(self):
        for name in OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(REPORT, name), os.path.join(self.out, name), shallow=False),
                                f"examples/report/{name} is stale: regenerate it (see SKILL.md)")

    def test_prep_asks_about_a_proposed_channel_column_and_does_not_call_it_missing(self):
        for head, says, never in (("Main Channel", "column 'Main Channel' is proposed as channel", "no channel column"),
                                  ("Colour", "no channel column", "is proposed as channel")):
            with self.subTest(head=head):
                path, out = os.path.join(self.tmp, "deals.csv"), os.path.join(self.tmp, "prep-" + head.split()[0])
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(f"Deal ID,Stage,Amount,Close Date,Created Date,{head}\n1,Closed Won,10,2026-05-01,2026-01-01,Events\n")
                code, _ = run("--prep", "--opportunities", path, "--out", out)
                self.assertEqual(code, 0)
                with open(os.path.join(out, "prep.md"), encoding="utf-8") as fh:
                    text = fh.read()
                self.assertIn(says, text)
                self.assertNotIn(never, text)

    def test_prep_example_matches(self):
        out = os.path.join(self.tmp, "prep")
        code, _ = run("--prep", *ARGS, "--out", out)
        self.assertEqual(code, 0)
        for name in ("prep.md", "prep.json", "config.proposed.json"):
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(PREP, name), os.path.join(out, name), shallow=False),
                                f"examples/prep/{name} is stale")

    def test_outputs_carry_no_absolute_paths(self):
        for name in OUTPUTS:
            with open(os.path.join(self.out, name), encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn(ROOT, text, name)
            self.assertNotIn(self.tmp, text, name)

    def test_sample_data_uses_example_domains_only(self):
        import re
        for name in os.listdir(DATA):
            with open(os.path.join(DATA, name), encoding="utf-8") as fh:
                for addr in re.findall(r"[\w.+-]+@([\w.-]+)", fh.read()):
                    self.assertTrue(addr.endswith(".example"), (name, addr))

    @unittest.skipUnless(os.path.isfile(GENERATOR), "generator not alongside")
    def test_sample_data_matches_the_generator(self):
        out = os.path.join(self.tmp, "gen")
        subprocess.run([sys.executable, "-B", GENERATOR, "--out", out], check=True, capture_output=True)
        cmp = filecmp.dircmp(DATA, out)
        self.assertEqual((cmp.left_only, cmp.right_only, cmp.diff_files), ([], [], []))


@unittest.skipUnless(os.path.isdir(os.path.join(SKILL, "examples", "unit_economics")), "sample data not alongside")
class UnitEconomicsSample(unittest.TestCase):
    def test_the_kept_run_matches_a_fresh_one(self):
        kept = os.path.join(SKILL, "examples", "unit_economics")
        args = [x for f in ("opportunities", "spend", "revenue", "customer_revenue")
                for x in ("--" + f.replace("_", "-"), os.path.join(kept, "data", f + ".csv"))]
        with tempfile.TemporaryDirectory() as out:
            code, res = run(*args, "--as-of", "2026-12-01", "--out", out)
            self.assertEqual(code, 0, res)
            self.assertTrue(filecmp.cmp(os.path.join(kept, "unit_economics.csv"), os.path.join(out, "unit_economics.csv"),
                                        shallow=False), "examples/unit_economics/unit_economics.csv is stale (see SKILL.md)")


if __name__ == "__main__":
    unittest.main()
