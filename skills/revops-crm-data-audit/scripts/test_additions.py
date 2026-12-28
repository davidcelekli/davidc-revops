#!/usr/bin/env python3
"""Tests for the checks added after reviewing three external skill sets (2026-12-05): loss reasons,
merge conflicts, possible subsidiaries, survivor and never-lose fields, contact hygiene, stage
probabilities, change since the last run, and the aged-in-stage label. Run: python3 -m unittest -q"""

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_audit as da  # noqa: E402
from test_data_audit import FULL_EMAIL, flagged, opp, rows, run  # noqa: E402

SCRIPT = os.path.join(HERE, "data_audit.py")
REFS = os.path.join(HERE, "..", "references")


def lost(i, reason, **kw):
    return opp(i, stage="Closed Lost", loss_reason=reason, amount=1000 * i, **kw)


def rec_checks(a):
    plan = da.fix_plan(a)
    return [r["check"] for r in da.recommendations(a, plan, da.score(a))]


class LossReason(unittest.TestCase):
    def test_blank_and_placeholder_reasons_are_flagged(self):
        a = run([lost(1, ""), lost(2, "Other"), lost(3, "n/a"), lost(4, "Price"), lost(5, "Timing"),
                 opp(6, loss_reason=""), opp(7, stage="Closed Won", loss_reason="", amount=7000)])
        self.assertEqual(flagged(a, "lost_without_reason"), ["O1", "O2", "O3"])
        self.assertTrue(any("3 of 5 closed-lost deals (60%)" in n for n in a.notes))
        self.assertIn("lost_without_reason", rec_checks(a))

    def test_no_recommendation_at_or_under_the_share(self):
        a = run([lost(1, "-")] + [lost(i, "Price") for i in range(2, 11)])
        self.assertEqual(flagged(a, "lost_without_reason"), ["O1"])
        self.assertNotIn("lost_without_reason", rec_checks(a))

    def test_not_assessed_without_the_column(self):
        a = run([opp(1, stage="Closed Lost")])
        self.assertIn("lost_without_reason", a.not_assessed)

    def test_scored_over_lost_deals(self):
        a = run([lost(1, ""), lost(2, "Price"), opp(3, amount=3000)])
        comp = da.score(a)["dimensions"]["completeness"]
        self.assertEqual((comp["records"], comp["failing"]), (3, 1))   # the open deal plus both lost deals


class MergeConflicts(unittest.TestCase):
    def accs(self, a, b):
        base = {"account_name": "Acme", "website": "acme.com", "country": "US"}
        return rows("account", {**base, "account_id": "A1", **a}, {**base, "account_id": "A2", **b})

    def test_status_clash_goes_to_review(self):
        a = run([opp(1, account_id="A9")], account=self.accs({"type": "Customer"}, {"type": "Prospect"}))
        self.assertEqual(len(a.merges), 1)
        self.assertEqual(a.merges[0]["verdict"], "review")
        self.assertIn("type", " ".join(a.merges[0]["conflicts"]))

    def test_size_clash_goes_to_review(self):
        a = run([opp(1, account_id="A9")], account=self.accs({"employees": "50"}, {"employees": "5000"}))
        self.assertEqual(a.merges[0]["verdict"], "review")
        a = run([opp(1, account_id="A9")], account=self.accs({"size_band": "1-50"}, {"size_band": "1000+"}))
        self.assertEqual(a.merges[0]["verdict"], "review")

    def test_agreeing_records_merge(self):
        a = run([opp(1, account_id="A9")], account=self.accs({"type": "Customer", "employees": "100"},
                                                             {"type": "customer", "employees": "120"}))
        self.assertEqual(a.merges[0]["verdict"], "merge")

    def test_review_verdict_in_proposals_file(self):
        a = run([opp(1, account_id="A9")], account=self.accs({"type": "Customer"}, {"type": "Prospect"}))
        proposals, _ = da.merge_files(a)
        self.assertEqual(proposals[0]["verdict"], "review")
        self.assertIn("don't merge", proposals[0]["status"])


class PossibleSubsidiary(unittest.TestCase):
    def test_same_domain_different_names_is_not_merged(self):
        accs = rows("account", {"account_id": "A1", "account_name": "Acme", "website": "acme.com", "country": "US"},
                    {"account_id": "A2", "account_name": "Acme Payments Group", "website": "pay.acme.com",
                     "country": "US"})
        a = run([opp(1, account_id="A9")], account=accs)
        self.assertEqual(a.merges, [])
        details = [i["detail"] for i in a.issues if i["check"] == "account_hierarchy"]
        self.assertEqual(len(details), 2)
        self.assertTrue(all("possible subsidiary" in d for d in details))

    def test_suffix_variants_still_merge(self):
        accs = rows("account", {"account_id": "A1", "account_name": "Acme Inc", "website": "acme.com"},
                    {"account_id": "A2", "account_name": "ACME Ltd.", "website": "acme.com"})
        self.assertEqual(len(run([opp(1, account_id="A9")], account=accs).merges), 1)


class SurvivorAndNeverLose(unittest.TestCase):
    ACCS = [{"account_id": "A1", "account_name": "Acme", "website": "acme.com", "owner": "U1", "industry": "SaaS",
             "created_date": "2020-01-01"},
            {"account_id": "A2", "account_name": "Acme", "website": "acme.com", "created_date": "2024-01-01"}]

    def test_open_pipeline_wins_then_current_order(self):
        a = run([opp(1, account_id="A9")], account=rows("account", *self.ACCS))
        self.assertEqual(a.merges[0]["survivor"]["id"], "A1")
        a = run([opp(1, account_id="A2")], account=rows("account", *self.ACCS))
        self.assertEqual(a.merges[0]["survivor"]["id"], "A2")

    def test_never_lose_fields_listed(self):
        cons = rows("contact", {"contact_id": "K1", "email": "pat@acme.com", "account_id": "A1",
                                "email_opt_out": "false", "do_not_call": ""},
                    {"contact_id": "K2", "email": "PAT@acme.com", "account_id": "A1", "email_opt_out": "true",
                     "do_not_call": "yes"})
        a = run([opp(1)], contact=cons)
        proposals, _ = da.merge_files(a)
        keep = proposals[0]["keep_fields"]
        self.assertIn("email_opt_out", keep)
        self.assertIn("do_not_call", keep)
        self.assertIn("K2", keep)


class ContactHygiene(unittest.TestCase):
    def audit(self):
        accs = rows("account", {"account_id": "A1", "account_name": "Acme", "website": "acme.com"})
        c = [("K1", "Jo", "Lee", "jo.lee@acme.com", "", ""),
             ("K2", "Al", "Ray", "not-an-email", "", ""),
             ("K3", "", "", "info@acme.com", "", ""),
             ("K4", "Test", "User", "t.user@acme.com", "", ""),
             ("K5", "Sam", "Ode", "asdf@acme.com", "", ""),
             ("K6", "Pat", "Kim", "pat.kim@othercorp.com", "", ""),
             ("K7", "Bo", "Fen", "bo.fen@gmail.com", "", ""),
             ("K8", "Cy", "Orb", "cy.orb@acme.com", "Hard bounce", ""),
             ("K9", "Di", "Ash", "di.ash@acme.com", "Soft bounce", ""),
             ("K10", "Ed", "Bel", "ed.bel@acme.com", "", "2025-06-01"),
             ("K11", "Fa", "Cal", "fa.cal@acme.com", "", "2026-01-01"),
             ("K12", "Celeste", "Testa", "celeste.testa@acme.com", "", ""),
             ("K13", "Gi", "Dov", "gi.dov@example.com", "", "")]
        cons = rows("contact", *[{"contact_id": k, "first_name": f, "last_name": l, "email": e, "account_id": "A1",
                                  "email_status": s, "last_activity_date": d} for k, f, l, e, s, d in c])
        return run([opp(1)], account=accs, contact=cons)

    def test_each_check(self):
        a = self.audit()
        self.assertEqual(flagged(a, "invalid_email"), ["K2"])
        self.assertEqual(flagged(a, "role_mailbox"), ["K3"])
        self.assertEqual(flagged(a, "junk_record"), ["K13", "K4", "K5"])
        self.assertEqual(flagged(a, "email_domain_mismatch"), ["K6"])
        self.assertEqual(flagged(a, "bounced_email"), ["K8"])
        self.assertEqual(flagged(a, "inactive_contact"), ["K10"])

    def test_details_are_masked(self):
        for i in self.audit().issues:
            self.assertFalse(FULL_EMAIL.search(i["detail"]), i["check"])

    def test_not_assessed_without_columns(self):
        a = run([opp(1)], contact=rows("contact", {"contact_id": "K1", "email": "jo@acme.com"}))
        for c in ("bounced_email", "inactive_contact", "email_domain_mismatch"):
            self.assertIn(c, a.not_assessed)
        self.assertNotIn("invalid_email", a.not_assessed)

    def test_email_normalised_before_matching(self):
        self.assertEqual(da.canonical_email(" Pat+News@Acme.com "), "pat@acme.com")
        self.assertEqual(da.canonical_email("jo@googlemail.com"), "jo@gmail.com")
        cons = rows("contact", {"contact_id": "K1", "email": "pat+news@acme.com"},
                    {"contact_id": "K2", "email": "Pat@Acme.com"},
                    {"contact_id": "K3", "email": "jo@googlemail.com"}, {"contact_id": "K4", "email": "jo@gmail.com"})
        self.assertEqual(flagged(run([opp(1)], contact=cons), "duplicate_contact"), ["K1", "K2", "K3", "K4"])

    def test_archive_list_written_and_masked(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = os.path.join(d, "o.csv")
        c = os.path.join(d, "c.csv")
        with open(o, "w", newline="") as fh:
            csv.writer(fh).writerows([["opportunity_id", "stage"], ["O1", "Discovery"]])
        with open(c, "w", newline="") as fh:
            csv.writer(fh).writerows([["contact_id", "email", "last_activity_date"],
                                      ["K1", "old.one@acme.com", "2024-01-01"], ["K2", "new@acme.com", "2026-11-01"]])
        out = os.path.join(d, "out")
        subprocess.run([sys.executable, SCRIPT, "--opportunities", o, "--contacts", c, "--as-of", "2026-11-30",
                        "--out", out], check=True, capture_output=True)
        with open(os.path.join(out, "archive_proposals.csv"), newline="") as fh:
            got = list(csv.DictReader(fh))
        self.assertEqual([r["contact_id"] for r in got], ["K1"])
        self.assertEqual(got[0]["email"], "***@acme.com")


class StageProbabilityOrder(unittest.TestCase):
    def test_probability_falls_in_stage_settings(self):
        st = rows("stage", {"stage": "Discovery", "order": 1, "probability": 10},
                  {"stage": "Proposal", "order": 2, "probability": 60},
                  {"stage": "Security", "order": 3, "probability": 40},
                  {"stage": "Negotiation", "order": 4, "probability": 70})
        a = run([opp(1)], stage=st)
        d = [i["detail"] for i in a.issues if i["check"] == "stage_design" and i["record_id"] == "Security"]
        self.assertTrue(any("lower than" in x for x in d), d)
        self.assertFalse([i for i in a.issues if i["record_id"] in ("Negotiation", "Proposal")
                          and "lower than" in i["detail"]])

    def test_config_order_with_deal_probabilities(self):
        cfg = da.load_config(None)
        cfg["stage_order"] = ["Alpha", "Beta", "Gamma"]
        a = run([opp(1, stage="Alpha", probability=50), opp(2, stage="Beta", probability=20, amount=2000),
                 opp(3, stage="Gamma", amount=3000)], cfg=cfg)
        self.assertTrue([i for i in a.issues if i["record_id"] == "Beta" and "lower than" in i["detail"]])


class ChangeSinceLastRun(unittest.TestCase):
    def cli(self, d, name, data, *extra):
        p = os.path.join(d, name + ".csv")
        with open(p, "w", newline="") as fh:
            csv.writer(fh).writerows(data)
        out = os.path.join(d, name + "_out")
        subprocess.run([sys.executable, SCRIPT, "--opportunities", p, "--as-of", "2026-11-30", "--out", out, *extra],
                       check=True, capture_output=True)
        return out

    def test_first_run_then_change(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        head = ["opportunity_id", "stage", "close_date", "amount"]
        first = self.cli(d, "one", [head, ["O1", "Discovery", "2026-10-01", "100"],
                                    ["O2", "Discovery", "2026-12-20", "200"]])
        with open(os.path.join(first, "report.md")) as fh:
            self.assertIn("First run", fh.read())
        second = self.cli(d, "two", [head, ["O1", "Discovery", "2026-12-21", "100"],
                                     ["O2", "Discovery", "2026-12-20", "200"]], "--previous", first)
        with open(os.path.join(second, "report.md")) as fh:
            report = fh.read()
        self.assertIn("## Change since last run", report)
        with open(os.path.join(second, "audit_summary.json")) as fh:
            ch = json.load(fh)["change_since_last_run"]
        self.assertEqual(ch["checks"]["past_close_date"], {"previous": 1, "now": 0, "change": -1})
        self.assertEqual(ch["overall"]["previous"], 0.5)
        self.assertEqual(ch["overall"]["now"], 1.0)

    def test_missing_previous_summary_is_bad_input(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        p = subprocess.run([sys.executable, SCRIPT, "--opportunities", os.path.join(d, "x.csv"), "--out", d,
                            "--previous", os.path.join(d, "nowhere")], capture_output=True)
        self.assertEqual(p.returncode, 1)


class LabelsAndCredits(unittest.TestCase):
    def test_aged_label_matches_forecast_skill(self):
        with open(os.path.join(REFS, "method.md"), encoding="utf-8") as fh:
            row = [ln for ln in fh if ln.startswith("| Stale deal")][0]
        self.assertIn("Aged (flag) at 2x the median: [pack default]", row)
        st = rows("stage", {"stage": "Proposal", "order": 1, "probability": 40})
        o = [opp(i, stage_entered_date="2026-11-20", amount=1000 * i) for i in range(1, 6)]
        o.append(opp(6, stage_entered_date="2026-09-01", amount=60000))
        a = run(o, stage=st)
        d = [i["detail"] for i in a.issues if i["check"] == "stale_deal" and i["record_id"] == "O6"][0]
        self.assertIn("aged", d)
        self.assertIn("2x the stage median", d)

    def test_credit_line(self):
        with open(os.path.join(REFS, "sources.md"), encoding="utf-8") as fh:
            t = fh.read()
        self.assertIn("Check ideas prompted by B2B-revops-skills (MIT, Rutger Katz / Neon Triforce), revopsskills "
                      "(MIT, Stan Rymkiewicz / DefaultHQ) and coreyhaines31/marketingskills; no thresholds adopted.", t)


class LongNumbersInConflicts(unittest.TestCase):
    def test_revenue_clash_is_written_in_full(self):
        """1,234,567 vs 8,400,000 was written 1.23457e+06 vs 8.4e+06."""
        import types
        audit = types.SimpleNamespace(cfg={"merge_size_ratio": 3.0})
        got = da.Audit.merge_conflicts(audit, [{"revenue": "1234567"}, {"revenue": "8400000"}])
        self.assertEqual(got, ["revenue (1234567 vs 8400000)"])


if __name__ == "__main__":
    unittest.main()
