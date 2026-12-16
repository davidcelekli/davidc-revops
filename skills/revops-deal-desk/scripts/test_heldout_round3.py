#!/usr/bin/env python3
"""Misses on the companies nobody had seen: a prepaid ramp with a prepaid amendment, and a net price without the one-time fee.
Run: python3 -m unittest test_heldout_round3 (from this folder)."""

import unittest

from test_deal_metrics import deal, quote, run

RAMP = [{"deal_id": "D1", "effective_date": d, "annual_change": c} for d, c in
        (("2024-09-01", "1800"), ("2025-02-01", "3600"), ("2026-02-01", "5400"))]


def prepaid(*extra):
    rows = [deal("D1", quantity="15", list_price="480", net_price="360", discount_pct="25%", term_months="36",
                 close_date="2024-01-15", contract_start="2024-02-01", billing_start="2024-02-01")]
    inv = [{"invoice_id": i, "deal_id": "D1", "invoice_date": a, "period_start": a, "period_end": b, "amount": n}
           for i, a, b, n in (("A", "2024-02-01", "2027-01-31", "28800"),) + extra]
    s, f = run(rows, invoices=inv, amendments=RAMP)
    return [(r["check"], r["label"]) for r in f["reconciliation_exceptions.csv"] if r["label"].startswith("possible")]


class PrepaidRampWithAmendment(unittest.TestCase):
    def test_the_amendment_prepaid_to_the_same_end_raises_nothing(self):
        self.assertEqual(prepaid(("B", "2024-09-01", "2027-01-31", "4350")), [])

    def test_an_amendment_billed_short_or_twice_still_shows(self):
        self.assertTrue(prepaid(("B", "2024-09-01", "2027-01-31", "2000")))
        self.assertTrue(prepaid(("B", "2024-09-01", "2027-01-31", "4350"), ("C", "2024-09-01", "2027-01-31", "4350")))


class NetPriceIsNoTotal(unittest.TestCase):
    def check(self, total, term="36", field="net_price"):
        s, f = run([deal("D1", term_months=term)], quotes=[quote("Q1", deal_id="D1", quote_total="504000", primary="yes")],
                   orders=[{"deal_id": "D1", "order_total": total, "source_field": field, "document": "o.md", "page": "1"}])
        return {r["check"]: r["detail"] for r in f["quote_checks.csv"] if r["deal_id"] == "D1"}

    def test_a_setup_fee_outside_the_ramp_total_is_not_a_mismatch(self):
        got = self.check("480000")
        self.assertNotIn("quote-order mismatch", got)
        self.assertIn("24,000.00", got["quote vs order not assessed"])

    def test_the_rest_stays_a_mismatch(self):
        for case in (("480000", "36", "total_contract_value"), ("520000", "36", "net_price"), ("480000", "12", "net_price")):
            with self.subTest(case=case):
                self.assertIn("quote-order mismatch", self.check(*case))


if __name__ == "__main__":
    unittest.main()
