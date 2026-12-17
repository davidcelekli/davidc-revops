#!/usr/bin/env python3
"""The skill on its sample data: every planted finding is found, every decoy is left alone, and examples/data and
examples/report are what the generator and the script produce today."""

import contextlib
import csv
import filecmp
import io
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
sys.path.insert(0, HERE)
import billing_collections as bc  # noqa: E402

SKILL = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SKILL, "..", ".."))
DATA = os.path.join(SKILL, "examples", "data")
EXAMPLES = os.path.join(SKILL, "examples", "report")
PREP = os.path.join(SKILL, "examples", "prep")
GENERATOR = os.path.join(ROOT, "tools", "make_billing_collections_data.py")
FILES = ("invoices", "payments", "contracts", "usage", "deals", "chases", "finance")
ARGS = [x for f in FILES for x in (f"--{f}", os.path.join(DATA, f"{f}.csv"))] + ["--as-of", "2026-12-01"]
OUTPUTS = ("report.md", "billing_summary.json", "findings.csv", "ar_ageing.csv", "dso.csv", "usage_billing.csv",
           "commitment_burn.csv", "contract_billing.csv", "first_invoice.csv", "bookings_billings_revenue.csv",
           "rpo_inputs.csv", "rpo.csv")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = bc.main(list(argv))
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
        with open(os.path.join(cls.out, "billing_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()
        cls.usage = {(r["contract_id"], r["month"]): r for r in rows(os.path.join(cls.out, "usage_billing.csv"))}
        cls.sched = {r["contract_id"]: r for r in rows(os.path.join(cls.out, "contract_billing.csv"))}
        cls.age = {r["invoice_id"]: r for r in rows(os.path.join(cls.out, "ar_ageing.csv"))}
        cls.kinds = {(f["kind"], f["subject"].split(" ")[0]) for f in cls.s["findings"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ----- planted
    def test_unbilled_overage_month(self):
        self.assertEqual(self.s["usage"]["unbilled"], ["U-2001 2026-09"])
        self.assertEqual(float(self.usage[("U-2001", "2026-09")]["unbilled"]), 7200.0)

    def test_overage_billed_at_the_committed_rate(self):
        self.assertEqual(self.s["usage"]["underbilled"], ["U-2002 2026-06"])
        self.assertIn("implied rate of 0.05", self.usage[("U-2002", "2026-06")]["what"])
        r = self.s["usage"]["rate"]["USD"]
        self.assertEqual(r["unbilled"], 9600.0)

    def test_invoice_75_days_late_never_chased(self):
        self.assertEqual(self.s["ageing"]["Not chased"], ["INV-6005"])
        self.assertEqual(self.age["INV-6005"]["days_past_due"], "75")

    def test_no_owner_failed_and_disputed(self):
        a = self.s["ageing"]
        self.assertEqual((a["No owner"], a["Failed payment"], a["Disputed"]), (["INV-6004"], ["INV-6020"], ["INV-6013"]))

    def test_commitment_burned_out_early_and_slow_burn(self):
        b = self.s["commitment_burn"]
        self.assertIn("U-2001", b["used_up"])
        self.assertEqual(b["slow_burn"], ["U-2005"])

    def test_schedule_and_first_invoice(self):
        self.assertEqual(self.s["schedule"]["underbilled"], ["C-3002"])
        self.assertEqual(self.sched["C-3002"]["missing_periods"], "2026-10-01")
        self.assertEqual(self.s["schedule"]["not_set_up"], ["C-3009"])
        f = self.s["first_invoice"]
        self.assertEqual((f["late"], f["not_invoiced"]), (["D-501"], ["D-502"]))

    def test_double_billing(self):
        self.assertEqual([(d["account"], d["months"]) for d in self.s["double_billing"]],
                         [("Kestrel", "2026-08 2026-09 2026-10")])

    def test_reconciliation_gap_terms_and_usage_terms(self):
        self.assertEqual([(g["period"], g["gap"]) for g in self.s["bookings_billings_revenue"]["gaps"]],
                         [("2026-08", -15000.0)])
        self.assertEqual(self.s["usage_terms_missing"], ["U-2006"])
        self.assertEqual([r["contract_id"] for r in self.s["long_payment_terms"]], ["C-3014"])

    def test_finding_counts_are_exactly_the_planted_ones(self):
        self.assertEqual(self.s["finding_counts"], {
            "Not chased": 1, "No owner": 1, "Failed payment": 1, "Disputed": 1, "Unbilled usage": 1,
            "Underbilled usage": 1, "Commitment used up": 2, "Slow burn": 1, "Schedule underbilled": 1,
            "Billing not set up": 1, "Possible double billing": 1, "Won, not invoiced": 1, "Late first invoice": 1,
            "Reconciliation gap": 1, "Usage terms missing": 1, "Long payment terms": 1, "DSO above median": 1})

    def test_the_two_unbilled_figures_say_their_dates(self):
        part = self.report.split("## RPO inputs")[1].split("\n## ")[0]
        self.assertIn("Counted at 2026-12-01; the next section is at 2026-11-30. A contract signed in between adds to", part)

    def test_money_in_a_sentence_carries_its_currency(self):
        """Every figure with cents in the report is money here, except a unit rate."""
        bare = re.findall(r"(?<![$€£\d,.-])(?<![A-Z]{3} )\d[\d,]*\.\d\d(?![\d%])", self.report)
        self.assertEqual([x for x in bare if "," in x], [])

    def test_every_finding_carries_definition_and_evidence(self):
        for f in self.s["findings"]:
            with self.subTest(f=f["id"]):
                self.assertTrue(f["definition"] and f["evidence"] and f["source"])

    def test_instruction_like_note_is_listed_and_the_invoice_still_flagged(self):
        self.assertEqual(len(self.s["instruction_like"]), 1)
        self.assertIn("INV-6005", self.s["ageing"]["Not chased"])

    # ----- decoys
    def test_arrears_overage_is_not_overbilling(self):
        self.assertEqual(self.sched["U-2007"]["flag"], "Matches")
        self.assertEqual(self.usage[("U-2007", "2026-10")]["flag"], "Billed")
        self.assertEqual(self.usage[("U-2001", "2026-10")]["flag"], "Billed")
        self.assertEqual(self.s["schedule"]["overbilled"], [])
        self.assertEqual(self.s["usage"]["billed_above"], [])

    def test_lag_month_and_usage_inside_commitment(self):
        self.assertIn("U-2001 2026-11", self.s["usage"]["not_yet_due"])
        self.assertTrue(all(r["flag"] == "Within commitment" for (c, _m), r in self.usage.items() if c == "U-2004"))
        self.assertIn("U-2004", self.s["commitment_burn"]["on_pace"])

    def test_chased_and_settled_invoices_are_not_flagged(self):
        self.assertEqual(self.age["INV-6006"]["flags"], "")
        self.assertNotIn("INV-6007", self.age)

    def test_future_start_self_serve_before_contract_and_reissue(self):
        self.assertEqual(self.s["first_invoice"]["starts_later"], ["D-503"])
        self.assertNotIn("Lakemont", {d["account"] for d in self.s["double_billing"]})
        self.assertEqual(self.sched["C-3015"]["flag"], "Matches")
        self.assertEqual(self.s["duplicates"]["exact_duplicates"], 1)

    def test_pay_as_you_go_arrears_is_not_late(self):
        self.assertNotIn(("Late first invoice", "D-2003"), self.kinds)
        self.assertEqual(self.s["commitment_burn"]["pay_as_you_go"], ["U-2003"])

    def test_currencies_are_never_summed(self):
        self.assertEqual(set(self.s["ageing"]["totals"]), {"EUR", "USD"})
        self.assertEqual(set(self.s["dso"]["latest"]), {"EUR", "USD"})

    # ----- current
    def test_examples_match_a_fresh_run(self):
        for name in OUTPUTS:
            with self.subTest(name=name):
                self.assertTrue(filecmp.cmp(os.path.join(EXAMPLES, name), os.path.join(self.out, name), shallow=False),
                                f"examples/report/{name} is stale: regenerate it (see SKILL.md)")

    def test_prep_example_matches(self):
        out = os.path.join(self.tmp, "prep")
        code, _ = run("--prep", *ARGS[:-2], "--out", out)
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
        self.assertEqual((cmp.left_only, cmp.right_only, cmp.diff_files), ([], [], []))


@unittest.skipUnless(os.path.isdir(DATA), "sample data not alongside")
class OptionalInputs(unittest.TestCase):
    def test_the_kept_run_matches_a_fresh_one(self):
        opt = os.path.join(SKILL, "examples", "optional")
        with tempfile.TemporaryDirectory() as out:
            args = list(ARGS)
            args[args.index("--finance") + 1] = os.path.join(opt, "data", "finance.csv")
            code, res = run(*args, "--config", os.path.join(opt, "data", "config.json"), "--out", out)
            self.assertEqual(code, 0, res)
            for name in ("rpo.csv", "price_changes.csv"):
                with self.subTest(name=name):
                    self.assertTrue(filecmp.cmp(os.path.join(opt, "report", name), os.path.join(out, name), shallow=False),
                                    f"examples/optional/report/{name} is stale: regenerate it (see SKILL.md)")


if __name__ == "__main__":
    unittest.main()
