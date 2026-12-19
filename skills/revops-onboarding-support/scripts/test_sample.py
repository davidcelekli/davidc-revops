#!/usr/bin/env python3
"""The skill on its sample data: every planted finding is found, every decoy is left alone, and examples/data and
examples/output are what the generator and the script produce today (a stale example fails).
Run: python3 -m unittest test_sample.py (from this folder)."""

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
import onboarding_support as m  # noqa: E402

SKILL = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SKILL, "..", ".."))
DATA = os.path.join(SKILL, "examples", "data")
OUTPUT = os.path.join(SKILL, "examples", "output")
PREP = os.path.join(SKILL, "examples", "prep")
GENERATOR = os.path.join(ROOT, "tools", "make_onboarding_support_data.py")
ARGS = ["--deals", os.path.join(DATA, "deals.csv"), "--provisioning", os.path.join(DATA, "provisioning.csv"),
        "--onboarding", os.path.join(DATA, "onboarding.csv"), "--handoff", os.path.join(DATA, "handoff.csv"),
        "--tickets", os.path.join(DATA, "tickets.csv"), "--accounts", os.path.join(DATA, "accounts.csv"),
        "--config", os.path.join(DATA, "config.json"), "--as-of", "2026-12-01"]
PREP_ARGS = ["--deals", os.path.join(DATA, "deals.csv"), "--tickets", os.path.join(DATA, "tickets.csv"),
             "--accounts", os.path.join(DATA, "accounts.csv"), "--prep"]


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main(list(argv))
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
        with open(os.path.join(cls.out, "onboarding_support_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        cls.by = cls.s["findings_by_check"]
        cls.prov = {r["deal_id"]: r for r in rows(os.path.join(cls.out, "provisioning.csv"))}
        cls.onb = {r["deal_id"]: r for r in rows(os.path.join(cls.out, "onboarding.csv"))}
        cls.ho = {r["deal_id"]: r for r in rows(os.path.join(cls.out, "handoff.csv"))}
        cls.br = {r["ticket_id"]: r for r in rows(os.path.join(cls.out, "sla_breaches.csv"))}
        cls.tiers = {r["tier"]: r for r in rows(os.path.join(cls.out, "support_tiers.csv"))}
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ----- planted: provisioning
    def test_won_without_provisioning(self):
        self.assertEqual(self.by["won_without_provisioning"], ["D-3101", "D-3102"])
        self.assertIn("status 'failed'", self.prov["D-3102"]["check"])

    def test_provisioned_late_and_kickoff_before_access(self):
        self.assertEqual(self.by["provisioned_late"], ["D-3103", "D-3104"])
        self.assertEqual(self.prov["D-3103"]["time_to_provision_bdays"], "18")
        self.assertEqual(self.prov["D-3104"]["time_to_provision_bdays"], "4")
        self.assertEqual(self.by["kickoff_before_access"], ["D-3103", "D-3104"])

    def test_metering(self):
        self.assertEqual(self.by["metering_not_confirmed"], ["D-3105"])

    # ----- planted: onboarding
    def test_success_criteria(self):
        self.assertEqual(self.by["no_success_criteria"], ["D-3106", "D-3107"])
        self.assertEqual(self.onb["D-3106"]["success_plan"], "missing baseline")

    def test_first_value_and_duration(self):
        self.assertEqual(self.by["first_value_overdue"], ["D-3108", "D-3109"])
        self.assertEqual(self.by["exit_without_first_value"], ["D-3109"])
        self.assertEqual(self.by["onboarding_past_target"], ["D-3108", "D-3111"])
        self.assertEqual(self.by["first_value_is_go_live"], ["D-3110"])
        self.assertEqual(self.by["kickoff_late"], ["D-3115"])

    # ----- planted: handoff
    def test_handoff(self):
        self.assertEqual(self.by["handoff_incomplete"], ["D-3112"])
        self.assertEqual(self.ho["D-3112"]["missing"], "success_criteria, stakeholders")
        self.assertEqual(self.by["no_handoff_record"], ["D-3113"])
        self.assertEqual(self.by["csm_not_before_close"], ["D-3114"])

    # ----- planted: support
    def test_enterprise_breaches(self):
        self.assertEqual(self.by["sla_breach"], ["T-9001", "T-9002", "T-9003", "T-9005", "T-9006"])
        self.assertEqual(self.by["sla_below_goal"], ["Enterprise"])
        self.assertEqual(self.br["T-9006"]["first_human_reply_at"], "none yet")

    def test_auto_reply_breach(self):
        self.assertEqual(self.br["T-9101"]["auto_reply_first"], "yes")
        self.assertEqual(self.br["T-9101"]["hours_late"], "6.0")

    def test_low_tier_flooding_the_queue(self):
        self.assertEqual(self.by["ticket_share_over_revenue"], ["Self-serve"])
        self.assertEqual(self.by["tickets_without_account"], ["all tickets"])

    def test_spam_and_duplicates_left_out_and_counted(self):
        # the wiki's tickets-per-account excludes spam and duplicates; the report says how many
        self.assertEqual(self.s["support"]["excluded_in_window"], {"duplicate row": 2, "spam": 1})

    def test_instruction_cell_listed(self):
        self.assertEqual(len(self.s["instruction_like"]), 1)
        self.assertIn("## Cells that read like instructions", self.report)

    def test_ai_automation_rate_reported_over_all_conversations(self):
        ai = self.s["support"]["ai"]
        self.assertLess(ai["automation_rate"], ai["resolution_rate"])
        self.assertAlmostEqual(ai["automation_rate"], ai["involvement_rate"] * ai["resolution_rate"])

    # ----- decoys
    def test_provisioning_decoys(self):
        self.assertEqual(self.prov["D-3201"]["time_to_provision_bdays"], "0")
        self.assertEqual(self.prov["D-3202"]["status"], "excluded: start date not reached")
        self.assertEqual(self.prov["D-3203"]["status"], "within service level")
        self.assertEqual(self.prov["D-3204"]["status"], "within service level")
        self.assertEqual(self.prov["D-3209"]["status"], "not in scope: renewal")
        self.assertEqual(self.prov["D-3210"]["status"], "excluded: booking reversed")
        self.assertTrue(self.prov["D-3400"]["status"].startswith("excluded: self-serve"))

    def test_onboarding_decoys(self):
        flagged = {f["subject"] for f in self.s["findings"]}
        for d in ("D-3201", "D-3202", "D-3203", "D-3204", "D-3205", "D-3206", "D-3207", "D-3209", "D-3210"):
            self.assertNotIn(d, flagged, d)
        self.assertEqual(self.ho["D-3207"]["missing"], "")

    def test_support_decoys(self):
        for t in ("T-9201", "T-9202", "T-9203"):
            self.assertNotIn(t, self.br)
        self.assertEqual(self.br["T-9004"]["escalate"], "")
        self.assertNotIn("T-9004", self.by["sla_breach"])
        self.assertNotIn("Premium", self.by["sla_below_goal"])
        self.assertNotIn("Standard", self.by["ticket_share_over_revenue"])   # 1.6x revenue, but under 20% of tickets
        self.assertNotIn("top_tier_not_faster", self.by)

    # ----- freshness
    def test_examples_output_is_current(self):
        for name in sorted(os.listdir(self.out)):
            self.assertTrue(filecmp.cmp(os.path.join(self.out, name), os.path.join(OUTPUT, name), shallow=False),
                            f"examples/output/{name} is stale: rerun the command in SKILL.md")
        self.assertEqual(sorted(os.listdir(self.out)), sorted(os.listdir(OUTPUT)))

    def test_examples_prep_is_current(self):
        out = os.path.join(self.tmp, "prep")
        code, res = run(*PREP_ARGS, "--out", out)
        self.assertEqual(code, 0, res)
        for name in sorted(os.listdir(out)):
            self.assertTrue(filecmp.cmp(os.path.join(out, name), os.path.join(PREP, name), shallow=False),
                            f"examples/prep/{name} is stale")

    @unittest.skipUnless(os.path.isfile(GENERATOR), "generator not alongside")
    def test_sample_data_is_what_the_generator_writes(self):
        out = os.path.join(self.tmp, "gen")
        subprocess.run([sys.executable, GENERATOR, "--out", out], check=True, capture_output=True)
        for name in sorted(os.listdir(out)):
            self.assertTrue(filecmp.cmp(os.path.join(out, name), os.path.join(DATA, name), shallow=False),
                            f"examples/data/{name} is stale: rerun tools/make_onboarding_support_data.py")


if __name__ == "__main__":
    unittest.main()
