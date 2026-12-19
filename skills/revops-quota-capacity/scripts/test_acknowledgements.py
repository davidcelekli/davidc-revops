#!/usr/bin/env python3
"""Signed plan acknowledgement rate, measured from a per-seller file (--acknowledgements), and the list-value-weighted
discount behind QC-PAY-1. Expected values are worked out by hand in the comments.

The acknowledgement world: comp plan "FY2027 plan", effective 2027-01-01, so the recheck is 2027-01-31.
Run: python3 -B -m unittest test_acknowledgements.py (from this folder)."""

import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_quota_capacity as tq  # noqa: E402
from test_replan_law import ROSTER_C, seller  # noqa: E402

# The wiki's machine-readable definition of each metric (generated from its Metric page). The
# behaviour tests below also check the wiki still says what this skill does, so changing either
# side alone fails a test.
_WIKI_METRICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                             "revops-complete-audit", "references", "wiki", "metrics.json")


def wiki_spec(case, slug):
    if not os.path.exists(_WIKI_METRICS):
        case.skipTest("the wiki is not installed next to this skill")
    with open(_WIKI_METRICS, encoding="utf-8") as fh:
        import json as _json
        return next(m["spec"] for m in _json.load(fh)["metrics"] if m["slug"] == slug)


PLAN = {"plan_name": "FY2027 plan", "effective_date": "2027-01-01",
        "roles": {"AE": {"credit": {"new": 1, "expansion": 1}, "clawback_days": 90}},
        "change": {"structure_changed": False, "targets_communicated": "2026-12-01",
                   "signed_share": {"US-CA": 0.8, "US-NY": 1.0}}}
ACK = ["rep", "plan_version", "signed_date", "receipt_date"]

TEAM = [
    seller("CA1", "US", "CA"),                       # signed and receipted before the effective date: counts
    seller("CA2", "US", "CA"),                       # signed only last year's plan: doesn't count
    seller("CA3", "US", "CA"),                       # signed this plan but no receipt: doesn't count in California
    seller("CA-gone", "US", "CA", end="2026-06-30"),  # left before the effective date, no row: not on the plan
    seller("NY1", "US", "NY"),                       # signed on the effective date itself: counts
    seller("NY2", "US", "NY"),                       # version written in another case and spacing: counts
    seller("NY-new", "US", "NY", start="2027-02-15"),  # joins after both checks: counted from the start date
    seller("DE1", "DE"),                             # signed 2027-01-20: late at the effective date, in by +30
    seller("DE2", "DE"),                             # no row at all
    seller("DE3", "DE"),                             # a row with no date: doesn't count
]
ROWS = [
    {"rep": "CA1", "plan_version": "FY2027 plan", "signed_date": "2026-12-15", "receipt_date": "2026-12-16"},
    {"rep": "CA2", "plan_version": "FY2026 plan", "signed_date": "2025-12-10", "receipt_date": "2025-12-11"},
    {"rep": "CA3", "plan_version": "FY2027 plan", "signed_date": "2026-12-18"},
    {"rep": "NY1", "plan_version": "FY2027 plan", "signed_date": "2027-01-01"},
    {"rep": "NY2", "plan_version": "  fy2027 PLAN ", "signed_date": "2026-12-20"},
    {"rep": "NY-new", "plan_version": "FY2027 plan", "signed_date": "2027-02-15"},
    {"rep": "DE1", "plan_version": "FY2027 plan", "signed_date": "2027-01-20"},
    {"rep": "DE3", "plan_version": "FY2027 plan", "signed_date": ""},
    {"rep": "Zed Outsider", "plan_version": "FY2027 plan", "signed_date": "2026-12-01"},
]


class Acknowledgements(tq.Base):
    def go_ack(self, rows=ROWS, cols=ACK, plan=PLAN, as_of="2027-03-31", team=TEAM, expect=0):
        args = ["--roster", self.csv("roster.csv", ROSTER_C, team), "--comp-plan", self.js("comp.json", plan),
                "--config", self.js("config.json", {"plan_start": "2027-01-01", "currency": "USD"}),
                "--as-of", as_of, "--out", self.out]
        if rows is not None:
            args += ["--acknowledgements", self.csv("ack.csv", cols, rows)]
        code, res = tq.run(*args)
        self.assertEqual(code, expect, res)
        if expect:
            return res
        with open(os.path.join(self.out, "quota_capacity_summary.json"), encoding="utf-8") as fh:
            self.s = json.load(fh)
        with open(os.path.join(self.out, "report.md"), encoding="utf-8") as fh:
            self.report = fh.read()
        self.law = {r["check"]: r for r in self.rows("comp_audit.csv") if r["check"].startswith("law_US")}
        return self.s

    def test_rate_by_country_at_the_effective_date_and_30_days_later(self):
        spec = wiki_spec(self, "signed-plan-acknowledgement-rate")
        self.assertEqual((spec["grain"], spec["cohort"]), ("seller", "active_at_date"))
        self.assertIn("region", spec["splits"])
        a = self.go_ack()["plan_acknowledgement"]
        self.assertEqual((a["plan_version"], a["effective_date"], a["recheck_date"]),
                         ("FY2027 plan", "2027-01-01", "2027-01-31"))
        by = a["by_country"]
        # California: CA1 of CA1, CA2, CA3 (CA-gone left before the date)
        self.assertEqual(by["US-CA"]["at_effective"], {"signed": 1, "on_plan": 3, "rate": 0.3333})
        # New York: NY1 (on the day) and NY2 (case and spacing); NY-new joins after both checks
        self.assertEqual(by["US-NY"]["at_effective"], {"signed": 2, "on_plan": 2, "rate": 1.0})
        # Germany: nobody by 2027-01-01; DE1 by 2027-01-31
        self.assertEqual(by["DE"]["at_effective"], {"signed": 0, "on_plan": 3, "rate": 0.0})
        self.assertEqual(by["DE"]["at_30_days"], {"signed": 1, "on_plan": 3, "rate": 0.3333})
        self.assertEqual(a["overall"]["at_effective"], {"signed": 3, "on_plan": 8, "rate": 0.375})

    def test_unsigned_sellers_are_listed_with_why(self):
        a = self.go_ack()["plan_acknowledgement"]
        self.assertEqual(sorted(a["unsigned"]), ["CA2", "CA3", "DE2", "DE3"])      # still unsigned at +30
        self.assertEqual(a["late"], ["DE1"])
        st = {r["rep"]: r["status"] for r in self.rows("acknowledgements.csv")}
        self.assertEqual(st["CA2"], "signed another version only")
        self.assertEqual(st["CA3"], "signed, no receipt")
        self.assertEqual(st["DE2"], "not signed")
        self.assertEqual(st["DE3"], "signed, no date")
        self.assertEqual(st["DE1"], "signed late")
        self.assertEqual(st["NY-new"], "signed on time")      # by the start date
        self.assertNotIn("CA-gone", st)
        self.assertTrue(any("Zed Outsider" in n for n in self.s["notes"]))

    def test_law_rows_use_the_measured_rate(self):
        self.go_ack()
        ca = self.law["law_US-CA"]
        self.assertEqual(ca["status"], "flag")
        self.assertIn("1 of 3 (33%)", ca["evidence"])
        self.assertIn("measured", ca["evidence"])
        self.assertIn("typed share, 80%, is not used", ca["evidence"])
        self.assertNotIn("law_US-NY", self.law)          # 2 of 2: recorded
        self.assertIn("| US-NY | 3 |", self.report)
        self.assertIn("2 of 2 (100%)", self.report)
        self.assertIn("## Signed plan acknowledgements", self.report)

    def test_the_recheck_not_yet_due_is_not_a_zero(self):
        a = self.go_ack(as_of="2027-01-15")["plan_acknowledgement"]
        self.assertEqual(a["by_country"]["DE"]["at_30_days"], {"signed": None, "on_plan": None, "rate": None})
        self.assertEqual(a["at_30_days_due"], False)

    def test_without_the_file_the_typed_share_is_labelled_as_stated(self):
        s = self.go_ack(rows=None)
        self.assertNotIn("plan_acknowledgement", s)
        self.assertFalse(os.path.exists(os.path.join(self.out, "acknowledgements.csv")))
        self.assertIn("as stated in the comp plan", self.law["law_US-CA"]["evidence"])
        self.assertIn("80%", self.law["law_US-CA"]["evidence"])
        self.assertNotIn("## Signed plan acknowledgements", self.report)

    def test_no_receipt_column_california_says_the_file_cannot_show_it(self):
        rows = [{k: v for k, v in r.items() if k != "receipt_date"} for r in ROWS]
        a = self.go_ack(rows=rows, cols=ACK[:3])["plan_acknowledgement"]
        # signatures alone: CA1 and CA3 signed this plan; the evidence says receipts can't be shown
        self.assertEqual(a["by_country"]["US-CA"]["at_effective"], {"signed": 2, "on_plan": 3, "rate": 0.6667})
        self.assertEqual(self.law["law_US-CA"]["status"], "flag")
        self.assertIn("no receipt dates", self.law["law_US-CA"]["evidence"])

    def test_before_the_effective_date_all_signed_is_recorded_some_missing_is_review(self):
        ny = [seller("NY1", "US", "NY"), seller("NY2", "US", "NY")]
        both = [{"rep": "NY1", "plan_version": "FY2027 plan", "signed_date": "2026-12-01"},
                {"rep": "NY2", "plan_version": "FY2027 plan", "signed_date": "2026-12-02"}]
        self.go_ack(rows=both, team=ny, as_of="2026-12-15")
        self.assertNotIn("law_US-NY", self.law)
        self.assertIn("2 of 2 (100%)", self.report)
        self.go_ack(rows=both[:1], team=ny, as_of="2026-12-15")
        self.assertEqual(self.law["law_US-NY"]["status"], "review")
        self.assertIn("the plan takes effect 2027-01-01", self.law["law_US-NY"]["evidence"])
        self.assertIn("The plan takes effect 2027-01-01: the counts below are signatures so far.", self.report)

    def test_california_all_signed_without_receipt_dates_is_review(self):
        ca = [seller("CA1", "US", "CA"), seller("CA3", "US", "CA")]
        rows = [{"rep": r, "plan_version": "FY2027 plan", "signed_date": "2026-12-15"} for r in ("CA1", "CA3")]
        self.go_ack(rows=rows, cols=ACK[:3], team=ca)
        self.assertEqual(self.law["law_US-CA"]["status"], "review")
        self.assertIn("2 of 2 (100%)", self.law["law_US-CA"]["evidence"])
        self.assertIn("the signed receipt can't be shown", self.law["law_US-CA"]["evidence"])

    def test_bad_inputs_stop_the_run(self):
        res = self.go_ack(rows=[{"rep": "CA1"}], cols=["rep", "plan_version"], expect=1)
        self.assertIn("signed_date", res["error"])
        res = self.go_ack(plan={k: v for k, v in PLAN.items() if k != "plan_name"}, expect=1)
        self.assertIn("plan_version", res["error"])


class WeightedDiscount(tq.Base):
    def test_quarter_end_discount_is_weighted_by_list_value(self):
        # one quarter. Last 14 days: net 90,000 at 10% (list 100,000) and net 10,000 at 50% (list 20,000):
        # weighted 1 - 100,000 / 120,000 = 16.67%; the simple mean of 10 and 50 would be 30%.
        # A 100% credit and a reversal in the same days are left out. Earlier: net 80,000 at 20% (list 100,000).
        books = [tq.bk("A", "2026-03-25", 90000, discount_pct=10), tq.bk("B", "2026-03-26", 10000, discount_pct=50),
                 tq.bk("C", "2026-03-27", 0, discount_pct=100), tq.bk("A", "2026-03-28", -5000, discount_pct=40),
                 tq.bk("B", "2026-02-02", 80000, discount_pct=20)]
        s = self.go(tq.THREE, books)
        b = s["bunching"]
        self.assertEqual((b["discount_tail"], b["discount_rest"]), (16.6667, 20.0))
        self.assertEqual((b["discount_tail_median"], b["discount_rest_median"]), (30.0, 20.0))
        self.assertEqual(b["discount_credits_left_out"], 1)
        self.assertIn("list-value-weighted", b["discount_definition"])
        f = [f for f in s["findings"] if f["id"] == "QC-PAY-1"]
        self.assertEqual(len(f), 1)
        self.assertNotIn("deeper discounts", f[0]["finding"])   # 16.7 vs 20: not deeper (30 vs 20 would have been)
        self.assertIn("list-value-weighted", " ".join(f[0]["evidence"]))


if __name__ == "__main__":
    unittest.main()
