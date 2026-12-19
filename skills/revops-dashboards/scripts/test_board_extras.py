#!/usr/bin/env python3
"""Board metrics added from the RevOps wiki (connective/reporting-dashboards.md; metrics runway,
arr-per-employee, customer-lifetime-value, ltv-to-cac-ratio, logo-churn-rate). They appear in the
board_metrics table only when the finance file carries one of their inputs; a missing input says
"not assessed", and LTV is never shown without a stated churn basis.
Run: python3 -m unittest test_board_extras.py (from this folder)."""

import os
import unittest

import test_revenue_types as trt
from test_revenue_types import Base, write_csv

NEW = ["Runway", "ARR per employee", "Logo churn rate", "Customer lifetime value", "LTV:CAC"]


class BoardExtras(Base):
    files = trt.BoardMetrics.files
    by_metric = trt.BoardMetrics.by_metric

    def fin(self, extra_head, extra_q4, extra_q3=None):
        write_csv(os.path.join(self.dir, "fin.csv"), [
            ["quarter", "sm_expense", "net_burn", "gross_margin_pct", "revenue", "free_cash_flow"] + extra_head,
            ["2026-Q1", "100", "200", "75", "260", "-200"] + [""] * len(extra_head),
            ["2026-Q2", "110", "210", "75", "280", "-210"] + [""] * len(extra_head),
            ["2026-Q3", "120", "250", "80", "300", "-250"] + (extra_q3 or [""] * len(extra_head)),
            ["2026-Q4", "130", "1200", "80", "320", "-1200"] + extra_q4])

    def test_without_new_inputs_the_table_is_unchanged(self):
        r = self.by_metric(self.model(self.files()))
        self.assertEqual(list(r), ["Net new ARR", "SaaS quick ratio", "Magic number",
                                   "CAC payback (net new ARR)", "Burn multiple", "Rule of 40"])

    def test_runway_from_cash_and_quarterly_burn(self):
        w = self.files()
        # net burn 1,200 in the quarter = 400 a month; cash 8,000 -> 20 months (the wiki's $8M / $400K example)
        self.fin(["cash"], ["8000"])
        r = self.by_metric(self.model(w, as_of="2027-01-15"))
        self.assertEqual(r["Runway"]["value"], "20.0 months")
        self.assertIn("cash", r["Runway"]["formula"])
        self.assertIn("monthly", r["Runway"]["formula"])
        for name in NEW[1:]:
            self.assertTrue(r[name]["value"].startswith("not assessed"), (name, r[name]))
        self.assertIn("headcount", r["ARR per employee"]["inputs"])

    def test_runway_in_a_running_quarter_uses_the_months_the_data_covers(self):
        w = self.files()
        # the finance row says it runs to 2026-11-30: Q4 has 61 of 92 days of burn -> 1,200 over 1.99 months
        # = 603 a month -> 13.3 months, not 20
        self.fin(["cash", "through_date"], ["8000", "2026-11-30"])
        r = self.by_metric(self.model(w, as_of="2026-11-30"))
        self.assertEqual(r["Runway"]["value"], "13.3 months")
        self.assertIn("61 of 92 days", r["Runway"]["inputs"])
        # five days in, the same burn is five days' worth: never divided by a whole month (which would overstate)
        self.fin(["cash", "through_date"], ["8000", "2026-10-05"])
        r = self.by_metric(self.model(w, as_of="2026-10-05"))
        self.assertEqual(r["Runway"]["value"], "1.1 months")

    def test_as_of_inside_the_quarter_alone_does_not_prorate_a_full_row(self):
        # The sample's case: as_of 2026-11-30 falls inside 2026-Q4, but the finance row holds the whole quarter's
        # burn (no through_date says otherwise). Scaling it by 61/92 understated runway by a third (77.1 -> 51.1).
        w = self.files()
        self.fin(["cash"], ["8000"])
        r = self.by_metric(self.model(w, as_of="2026-11-30"))
        self.assertEqual(r["Runway"]["value"], "20.0 months")
        self.assertNotIn("of 92 days", r["Runway"]["inputs"])
        self.assertIn("full quarter", r["Runway"]["window"])
        self.assertIn("through_date", r["Runway"]["window"])
        # a through date at or after the quarter's end is a complete quarter, whatever as_of says
        self.fin(["cash", "through_date"], ["8000", "2026-12-31"])
        r = self.by_metric(self.model(w, as_of="2026-11-30"))
        self.assertEqual(r["Runway"]["value"], "20.0 months")
        self.assertNotIn("through_date", r["Runway"]["window"])

    def test_every_board_row_reads_the_same_coverage_of_the_period(self):
        w = self.files()
        self.fin(["cash", "through_date"], ["8000", "2026-11-30"])
        r = self.by_metric(self.model(w, as_of="2026-11-30"))
        for name in ("SaaS quick ratio", "Rule of 40", "Runway", "Net new ARR", "Burn multiple"):
            self.assertIn("2026-Q4 to 2026-11-30 only", r[name]["window"], name)
        self.fin(["cash"], ["8000"])
        r = self.by_metric(self.model(w, as_of="2027-01-15"))
        for name in ("SaaS quick ratio", "Rule of 40", "Runway"):
            self.assertNotIn("only", r[name]["window"], name)
            self.assertNotIn("full quarter", r[name]["window"], name)

    def test_a_through_date_that_cannot_be_used_is_said(self):
        w = self.files()
        for bad, why in (("soon", "is not a date"), ("2026-09-15", "before the quarter starts")):
            self.fin(["cash", "through_date"], ["8000", bad])
            r = self.by_metric(self.model(w, as_of="2026-11-30"))
            self.assertEqual(r["Runway"]["value"], "20.0 months", bad)
            self.assertIn(why, r["Runway"]["window"], bad)

    def test_bridge_only_table_does_not_blame_a_missing_finance_file_column(self):
        w = self.files()
        del w["finance"]
        r = self.by_metric(self.model(w, as_of="2026-11-30"))
        self.assertIn("read as a full quarter", r["Net new ARR"]["window"])
        self.assertNotIn("finance file", r["Net new ARR"]["window"])

    def test_runway_respects_fiscal_year_start_month(self):
        w = self.files()
        # With fiscal_year_start_month=2 (Feb-Jan FY), FY2026-Q4 runs 2025-11-01 to 2026-01-31 (92 days).
        # Data through 2025-12-31 (day 61 of 92): burn must be prorated to 13.3 months, NOT left at 20.0 months.
        self.fin(["cash", "through_date"], ["8000", "2025-12-31"])
        r = self.by_metric(self.model(w, as_of="2025-12-31", fiscal_year_start_month=2))
        self.assertEqual(r["Runway"]["value"], "13.3 months")
        self.assertIn("61 of 92 days", r["Runway"]["inputs"])
        # Data through the quarter's last day (2026-01-31): full quarter burn applies -> 20.0 months.
        self.fin(["cash", "through_date"], ["8000", "2026-01-31"])
        r_done = self.by_metric(self.model(w, as_of="2026-02-15", fiscal_year_start_month=2))
        self.assertEqual(r_done["Runway"]["value"], "20.0 months")

    def test_runway_not_burning(self):
        w = self.files()
        self.fin(["cash"], ["8000"])
        write_csv(os.path.join(self.dir, "fin.csv"), [
            ["quarter", "net_burn", "cash"], ["2026-Q3", "10", "9000"], ["2026-Q4", "-50", "8000"]])
        r = self.by_metric(self.model(w))
        self.assertTrue(r["Runway"]["value"].startswith("not burning"), r["Runway"])

    def test_arr_per_employee(self):
        w = self.files()
        self.fin(["headcount"], ["10"])
        r = self.by_metric(self.model(w))
        self.assertEqual(r["ARR per employee"]["value"], "$134")      # ending ARR 1,340 / 10
        self.assertTrue(r["Runway"]["value"].startswith("not assessed"))

    def test_logo_churn_rate(self):
        w = self.files()
        self.fin(["customers_start", "customers_churned"], ["200", "6"])
        r = self.by_metric(self.model(w))
        self.assertEqual(r["Logo churn rate"]["value"], "3.0%")
        self.assertIn("2026-Q4", r["Logo churn rate"]["window"])
        self.assertIn("monthly", r["Logo churn rate"]["formula"])   # caveat: not comparable with a monthly rate

    def test_ltv_needs_a_stated_churn_basis(self):
        w = self.files()
        self.fin(["ltv", "cac"], ["9000", "3000"])
        r = self.by_metric(self.model(w))
        self.assertTrue(r["Customer lifetime value"]["value"].startswith("not assessed"))
        self.assertTrue(r["LTV:CAC"]["value"].startswith("not assessed"))
        self.assertIn("churn basis", r["LTV:CAC"]["inputs"])
        self.fin(["ltv", "cac", "churn_basis"], ["9000", "3000", "logo churn 1.5% a month, trailing 12 months"])
        page = self.model(w)
        r = self.by_metric(page)
        self.assertEqual(r["Customer lifetime value"]["value"], "$9,000")
        self.assertEqual(r["LTV:CAC"]["value"], "3.0x")
        self.assertIn("logo churn 1.5%", r["LTV:CAC"]["inputs"])
        self.assertIn("LTV:CAC 3.0x", page["so_what"])
        self.assertNotIn("not assessed", page["so_what"])


if __name__ == "__main__":
    unittest.main()
