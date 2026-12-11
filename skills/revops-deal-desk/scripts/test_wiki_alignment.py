#!/usr/bin/env python3
"""Regression tests for the wiki-backed fixes: shared definitions with revops-cpq (a discount at a tier
limit, uplift, non-standard terms and custom lines, usage billing), segment tiers and approval timing.
Run: python3 -m unittest test_wiki_alignment.py (from this folder)."""

import datetime as dt
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deal_check as m  # noqa: E402

POLICY = m.DEFAULT_POLICY
BOOK = [{"product": "Seat", "list_price": "1000"}]
D = dt.date


def deal(policy=POLICY, book=BOOK, **kw):
    line = {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "status": "won",
            "close_date": "2026-03-01", "contract_start": "2026-03-01", "term_months": "12",
            "payment_terms": "annual_upfront"}
    line.update(kw)
    d = m.build_deals([line], book, policy)["D1"]
    m.check_rules(d, policy)
    return d


def codes(d):
    return [i["code"] for i in d["issues"]]


def msgs(d):
    return " | ".join(i["msg"] for i in d["issues"])


def policy_with(**kw):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(kw, fh)
    try:
        return m.load_policy(fh.name)
    finally:
        os.unlink(fh.name)


class AtTheLimit(unittest.TestCase):
    """A discount exactly at a tier's limit stays in that tier (the same rule as revops-cpq)."""

    def test_discount_at_the_limit_needs_only_that_tiers_approver(self):
        d = deal(net_price="800", discount_pct="20", approver_role="Manager", discount_reason="volume")
        self.assertEqual(d["required_approver"], "Manager")
        self.assertNotIn("under_approved", codes(d))

    def test_just_over_the_limit_needs_the_next_tier(self):
        d = deal(net_price="799", discount_pct="20.1", approver_role="Manager", discount_reason="volume")
        self.assertEqual(d["required_approver"], "VP Sales")
        self.assertIn("under_approved", codes(d))

    def test_at_ten_percent_needs_no_approver(self):
        d = deal(net_price="900", discount_pct="10", discount_reason="volume")
        self.assertEqual(d["required_approver"], "none")

    def test_bunching_counts_a_discount_at_the_line_as_under_it(self):
        won = [{"discount": x} for x in (18.5, 19, 19.5, 20, 20, 21)]
        row = next(r for r in m.find_bunching(won, POLICY) if r["boundary"] == 20)
        self.assertEqual((row["under"], row["over"], row["flagged"]), (5, 1, True))


class Usage(unittest.TestCase):
    """Usage and overage billed in arrears are not recurring overbilling."""

    def won(self, book=BOOK, **kw):
        base = {"deal_id": "D1", "product": "Seat", "quantity": "12", "list_price": "1000", "net_price": "1000",
                "discount_pct": "0", "status": "won", "contract_start": "2026-01-01", "term_months": "12",
                "payment_terms": "monthly"}
        base.update(kw)
        return m.build_deals([base], book, POLICY)["D1"]

    def monthly(self, months=range(1, 12)):
        return [{"deal_id": "D1", "invoice_id": f"I{mo}", "invoice_date": f"2026-{mo:02d}-01",
                 "period_start": f"2026-{mo:02d}-01", "period_end": f"2026-{mo:02d}-{28 if mo == 2 else 30}",
                 "amount": "1000"} for mo in months]

    def overage(self, mo, amount, **kw):
        row = {"deal_id": "D1", "invoice_id": f"U{mo}", "invoice_date": f"2026-{mo + 1:02d}-01",
               "period_start": f"2026-{mo:02d}-01", "period_end": f"2026-{mo:02d}-28", "amount": str(amount)}
        row.update(kw)
        return row

    def test_labelled_overage_invoices_are_not_overbilling(self):
        d = self.won()
        invs = self.monthly() + [self.overage(9, 900, charge_type="Usage overage"),
                                 self.overage(10, 1200, charge_type="usage")]
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        self.assertFalse([e for e in ex if e["label"].startswith("possible")], ex)
        usage = [e for e in ex if e["check"] == "usage billed in arrears"]
        self.assertEqual(len(usage), 1)
        self.assertAlmostEqual(usage[0]["amount_at_stake"], 2100)
        self.assertIn("not assessed", usage[0]["label"])

    def test_unlabelled_arrears_invoice_on_a_billed_period_is_read_as_usage(self):
        d = self.won()
        stats = {}
        invs = self.monthly() + [self.overage(9, 900), self.overage(10, 1200)]
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30), stats=stats)
        self.assertFalse([e for e in ex if e["label"].startswith("possible")], ex)
        self.assertEqual(stats["usage_billing"]["inferred_from_dates"], 2)

    def test_a_late_second_bill_read_as_usage_still_says_what_it_would_be_if_not_usage(self):
        # A seat-only deal billed twice for May, the second late and for a different amount: the dates alone
        # read it as usage, so the row must say it was inferred and show the overbilling it would otherwise be.
        d = self.won()
        invs = self.monthly() + [{"deal_id": "D1", "invoice_id": "X5", "invoice_date": "2026-07-01",
                                  "period_start": "2026-05-01", "period_end": "2026-05-31", "amount": "1100"}]
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        usage = [e for e in ex if e["check"] == "usage billed in arrears"]
        self.assertEqual(len(usage), 1, ex)
        detail = json.dumps(usage[0])
        self.assertIn("inferred from dates", detail)
        self.assertIn("possible overbilling", detail)
        self.assertIn("1,100", detail)

    def test_date_inference_can_be_switched_off(self):
        d = self.won()
        invs = self.monthly() + [{"deal_id": "D1", "invoice_id": "X5", "invoice_date": "2026-07-01",
                                  "period_start": "2026-05-01", "period_end": "2026-05-31", "amount": "1100"}]
        ex = m.reconcile([d], invs, policy_with(infer_usage_from_dates=False), D(2026, 11, 30))
        self.assertFalse([e for e in ex if e["check"] == "usage billed in arrears"], ex)
        self.assertTrue([e for e in ex if e["label"].startswith("possible overbilling")], ex)

    def test_catch_up_invoice_for_a_skipped_month_is_still_recurring(self):
        # billed late for a month nobody invoiced: not usage, and the year is complete
        d = self.won()
        invs = [r for r in self.monthly() if r["invoice_id"] != "I5"]
        invs.append({"deal_id": "D1", "invoice_id": "L5", "invoice_date": "2026-07-01", "period_start": "2026-05-01",
                     "period_end": "2026-05-30", "amount": "1000"})
        stats = {}
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30), stats=stats), [])
        self.assertNotIn("usage_billing", stats)

    def test_committed_usage_is_recurring(self):
        self.assertEqual(m.charge_kind("Committed usage"), "recurring")
        self.assertEqual(m.charge_kind("Prepaid credits (annual)"), "recurring")
        self.assertEqual(m.charge_kind("Overage"), "usage")
        self.assertEqual(m.charge_kind("pay as you go"), "usage")
        self.assertEqual(m.charge_kind("metered"), "usage")

    def test_usage_rows_do_not_label_the_invoices_for_one_time_fees(self):
        # a deal with a setup fee on its first invoice: a labelled usage row must not switch the
        # one-time comparison on and report the fee as unbilled
        book = [{"product": "Seat", "list_price": "1000"},
                {"product": "Implementation", "list_price": "3000", "unit": "project"}]
        base = {"deal_id": "D1", "status": "won", "contract_start": "2026-01-01", "term_months": "12",
                "payment_terms": "monthly", "discount_pct": "0"}
        lines = [dict(base, product="Seat", quantity="12", list_price="1000", net_price="1000"),
                 dict(base, product="Implementation", quantity="1", list_price="3000", net_price="3000")]
        d = m.build_deals(lines, book, POLICY)["D1"]
        invs = self.monthly()
        invs[0]["amount"] = "4000"
        invs.append(self.overage(9, 900, charge_type="usage"))
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        self.assertFalse([e for e in ex if e["label"].startswith("possible")], ex)


class NonStandardAndCustom(unittest.TestCase):
    """Every non-standard term and every custom (non-catalogue) line needs a recorded approval."""

    def test_non_standard_term_with_no_approver_is_flagged(self):
        d = deal(net_price="950", discount_pct="5", nonstandard_terms="price_lock")
        self.assertIn("nonstandard_unapproved", codes(d))
        self.assertEqual(d["required_approver"], "Manager")

    def test_non_standard_term_approved_is_clean(self):
        d = deal(net_price="950", discount_pct="5", nonstandard_terms="price_lock", approver_role="Manager")
        self.assertNotIn("nonstandard_unapproved", codes(d))
        self.assertNotIn("under_approved", codes(d))

    def test_custom_line_needs_approval_and_feasibility(self):
        d = deal(product="Custom data feed", list_price="5000", net_price="5000", discount_pct="0")
        self.assertIn("custom_line", codes(d))
        self.assertIn("feasibility", msgs(d))
        self.assertEqual(d["required_approver"], "Manager")

    def test_roadmap_and_custom_terms_are_review_terms(self):
        for t in ("roadmap", "custom_product", "custom_delivery"):
            self.assertIn(t, POLICY["review_terms"])


class Uplift(unittest.TestCase):
    """Uplift never absorbs discount; waiving or cutting the standard uplift is itself non-standard."""

    def test_uplift_below_standard_is_a_non_standard_term(self):
        policy = policy_with(standard_uplift_pct=5)
        d = deal(policy, net_price="900", discount_pct="10", uplift_pct="0", term_months="24")
        self.assertIn("uplift_below_standard", codes(d))
        self.assertEqual(d["required_approver"], "Manager")

    def test_standard_uplift_is_clean(self):
        policy = policy_with(standard_uplift_pct=5)
        d = deal(policy, net_price="900", discount_pct="10", uplift_pct="5", term_months="24")
        self.assertNotIn("uplift_below_standard", codes(d))

    def test_no_standard_uplift_set_means_no_check(self):
        d = deal(net_price="900", discount_pct="10", uplift_pct="0", term_months="24")
        self.assertNotIn("uplift_below_standard", codes(d))

    def test_uplift_below_standard_escalates_one_tier(self):
        # 15% alone needs a Manager; a waived uplift on top is a review term and goes one level up
        policy = policy_with(standard_uplift_pct=5)
        d = deal(policy, net_price="850", discount_pct="15", uplift_pct="0", term_months="24")
        self.assertEqual(d["required_approver"], "VP Sales")

    def test_uplift_does_not_lower_the_discount(self):
        d = deal(net_price="800", discount_pct="20", uplift_pct="7", term_months="36", approver_role="Manager",
                 discount_reason="x")
        self.assertEqual(d["discount"], 20.0)


class SegmentTiers(unittest.TestCase):
    def policy(self):
        return policy_with(tiers_by_segment={
            "SMB": [{"max_discount": 5, "approver": "none"}, {"max_discount": 15, "approver": "Manager"},
                    {"max_discount": 100, "approver": "VP Sales"}],
            "Enterprise": [{"max_discount": 20, "approver": "none"}, {"max_discount": 30, "approver": "Manager"},
                           {"max_discount": 100, "approver": "VP Sales"}]})

    def test_same_discount_passes_for_enterprise_and_flags_for_smb(self):
        p = self.policy()
        ent = deal(p, segment="enterprise", net_price="820", discount_pct="18", discount_reason="x")
        smb = deal(p, segment="SMB", net_price="820", discount_pct="18", discount_reason="x")
        self.assertEqual(ent["required_approver"], "none")
        self.assertNotIn("under_approved", codes(ent))
        self.assertEqual(smb["required_approver"], "VP Sales")
        self.assertIn("under_approved", codes(smb))

    def test_other_segments_use_the_global_tiers(self):
        d = deal(self.policy(), segment="Mid-market", net_price="820", discount_pct="18", discount_reason="x")
        self.assertEqual(d["required_approver"], "Manager")

    def test_unranked_segment_approver_stops_the_run(self):
        with self.assertRaises(m.InputError):
            policy_with(tiers_by_segment={"SMB": [{"max_discount": 100, "approver": "Wizard"}]})


class ApprovalTiming(unittest.TestCase):
    def test_approved_after_close_is_flagged(self):
        d = deal(net_price="850", discount_pct="15", approver_role="Manager", discount_reason="x",
                 approved_at="2026-03-05")
        self.assertIn("approved_after_close", codes(d))

    def test_approved_before_close_is_clean(self):
        d = deal(net_price="850", discount_pct="15", approver_role="Manager", discount_reason="x",
                 approved_at="2026-02-27")
        self.assertNotIn("approved_after_close", codes(d))


class EndToEnd(unittest.TestCase):
    def test_cli_reports_usage_and_new_counts(self):
        import csv
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            def write(name, rows):
                path = os.path.join(tmp, name)
                head = []
                for r in rows:
                    head += [k for k in r if k not in head]
                with open(path, "w", newline="") as fh:
                    w = csv.DictWriter(fh, head)
                    w.writeheader()
                    w.writerows(rows)
                return path
            deals = write("deals.csv", [
                {"deal_id": "D1", "account": "A", "rep": "R", "status": "won", "close_date": "2026-01-01",
                 "product": "Seat", "quantity": "12", "list_price": "1000", "net_price": "1000", "discount_pct": "0",
                 "term_months": "12", "payment_terms": "monthly", "contract_start": "2026-01-01",
                 "approver_role": "", "approved_at": "", "nonstandard_terms": ""},
                {"deal_id": "D2", "account": "B", "rep": "R", "status": "won", "close_date": "2026-02-01",
                 "product": "Custom feed", "quantity": "1", "list_price": "5000", "net_price": "5000",
                 "discount_pct": "0", "term_months": "12", "payment_terms": "annual_upfront",
                 "contract_start": "2026-02-01", "approver_role": "Manager", "approved_at": "2026-02-03",
                 "nonstandard_terms": ""}])
            book = write("book.csv", [{"product": "Seat", "list_price": "1000"}])
            invs = [{"deal_id": "D1", "invoice_id": f"I{mo}", "invoice_date": f"2026-{mo:02d}-01",
                     "period_start": f"2026-{mo:02d}-01",
                     "period_end": str(D(2026, mo + 1, 1) - dt.timedelta(days=1)), "amount": "1000"}
                    for mo in range(1, 12)]
            invs.append({"deal_id": "D1", "invoice_id": "U9", "invoice_date": "2026-10-01", "period_start": "2026-09-01",
                         "period_end": "2026-09-28", "amount": "700"})
            invs.append({"deal_id": "D2", "invoice_id": "J1", "invoice_date": "2026-02-01", "period_start": "2026-02-01",
                         "period_end": "2027-01-31", "amount": "5000"})
            inv = write("invoices.csv", invs)
            out = os.path.join(tmp, "out")
            p = subprocess.run([sys.executable, os.path.join(HERE, "deal_check.py"), "--deals", deals, "--price-book",
                                book, "--invoices", inv, "--as-of", "2026-11-30", "--out", out],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(out, "deal_desk_summary.json")) as fh:
                s = json.load(fh)
            self.assertEqual(s["reconciliation"]["usage_billing"]["inferred_from_dates"], 1)
            self.assertEqual(s["rule_counts"]["custom_lines"], 1)
            self.assertEqual(s["rule_counts"]["approved_after_close"], 1)
            with open(os.path.join(out, "reconciliation_exceptions.csv")) as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual([r["check"] for r in rows if r["deal_id"] == "D1"], ["usage billed in arrears"])
            with open(os.path.join(out, "report.md")) as fh:
                self.assertIn("bill usage or overage as consumed", fh.read())


if __name__ == "__main__":
    unittest.main()
