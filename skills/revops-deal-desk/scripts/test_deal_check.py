#!/usr/bin/env python3
"""Tests for deal_check.py. Run: python3 -m unittest test_deal_check.py (from this folder)."""

import csv
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deal_check as m  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
FIX = os.path.join(HERE, "fixtures")
POLICY = m.DEFAULT_POLICY
BOOK = [{"product": "Seat", "list_price": "1000"}]
D = dt.date


def deal(policy=POLICY, **kw):
    line = {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "status": "won",
            "close_date": "2026-03-01", "contract_start": "2026-03-01", "term_months": "12",
            "payment_terms": "annual_upfront"}
    line.update(kw)
    d = m.build_deals([line], BOOK, policy)["D1"]
    m.check_rules(d, policy)
    return d


def msgs(d):
    return " | ".join(i["msg"] for i in d["issues"])


def codes(d):
    return [i["code"] for i in d["issues"]]


def write_csv(path, rows):
    head = []
    for r in rows:
        head += [k for k in r if k not in head]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, head)
        w.writeheader()
        w.writerows(rows)


def run(d, deals, invoices=None, policy=None, as_of="2026-11-30", amendments=None, book=None):
    out = os.path.join(d, "out")
    cmd = [sys.executable, os.path.join(HERE, "deal_check.py"), "--deals", deals,
           "--price-book", book or os.path.join(FIX, "book.csv"), "--out", out]
    for flag, v in (("--invoices", invoices), ("--policy", policy), ("--as-of", as_of), ("--amendments", amendments)):
        if v:
            cmd += [flag, v]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p, out


def summary(out):
    with open(os.path.join(out, "deal_desk_summary.json")) as fh:
        return json.load(fh)


def report(out):
    with open(os.path.join(out, "report.md")) as fh:
        return fh.read()


class Rules(unittest.TestCase):
    def test_under_approved(self):
        d = deal(net_price="750", discount_pct="25", approver_role="Manager", discount_reason="volume")
        self.assertEqual(d["required_approver"], "VP Sales")
        self.assertIn("needed VP Sales, approved by Manager", msgs(d))

    def test_correctly_approved_is_clean(self):
        d = deal(net_price="850", discount_pct="15", approver_role="Manager", discount_reason="volume")
        self.assertEqual(d["issues"], [])

    def test_boundary_goes_to_higher_tier(self):
        # exactly 20% needs the 20-30% approver
        self.assertEqual(deal(net_price="800", discount_pct="20", approver_role="VP Sales",
                              discount_reason="volume")["required_approver"], "VP Sales")

    def test_nonstandard_terms_escalate_one_level(self):
        d = deal(net_price="950", discount_pct="5", nonstandard_terms="opt_out")
        self.assertEqual(d["required_approver"], "Manager")
        self.assertIn("finance/legal review", msgs(d))

    def test_stale_list_price_cannot_hide_discount(self):
        # quote shows list 900 and 0% discount; against the book that is a 10% discount
        d = deal(list_price="900", net_price="900", discount_pct="0")
        self.assertAlmostEqual(d["discount"], 10.0)
        self.assertIn("price book says", msgs(d))

    def test_net_math_mismatch(self):
        d = deal(net_price="700", discount_pct="10", approver_role="Manager", discount_reason="volume")
        self.assertIn("doesn't match list", msgs(d))

    def test_missing_reason_code(self):
        self.assertIn("no reason code", msgs(deal(net_price="850", discount_pct="15", approver_role="Manager")))


class Approval(unittest.TestCase):
    def test_custom_two_tier_policy_catches_manager(self):
        # reviewer repro policy3: tiers [15 none, 100 CFO]; a Manager approving 20% must be flagged
        policy = m.load_policy(os.path.join(FIX, "policy3.json"))
        d = deal(policy, net_price="800", discount_pct="20", approver_role="Manager", discount_reason="x")
        self.assertEqual(d["required_approver"], "CFO")
        self.assertIn("under_approved", codes(d))

    def test_custom_ranks_are_respected(self):
        policy = m.load_policy(os.path.join(FIX, "policy5.json"))
        self.assertNotIn("under_approved", codes(deal(policy, net_price="850", discount_pct="15",
                                                       approver_role="Director", discount_reason="x")))
        self.assertNotIn("under_approved", codes(deal(policy, net_price="600", discount_pct="40",
                                                       approver_role="CFO", discount_reason="x")))
        self.assertIn("under_approved", codes(deal(policy, net_price="850", discount_pct="15",
                                                    approver_role="Manager", discount_reason="x")))

    def test_unrecognised_approver_is_its_own_finding(self):
        d = deal(net_price="800", discount_pct="20", approver_role="Jane Smith", discount_reason="x")
        self.assertEqual(codes(d), ["approver_unrecognised"])
        self.assertIn("approver not recognised: add it to approver_rank", msgs(d))

    def test_job_titles_are_ranked(self):
        for title in ("Chief Financial Officer", "chief revenue officer", "CRO"):
            self.assertEqual(codes(deal(net_price="800", discount_pct="20", approver_role=title, discount_reason="x")),
                             [], title)

    def test_custom_ranks_replace_the_default_titles(self):
        # policy5 ranks CFO 4; a default synonym ranked 3 must not create a false under-approval
        policy = m.load_policy(os.path.join(FIX, "policy5.json"))
        d = deal(policy, net_price="600", discount_pct="40", approver_role="Chief Financial Officer", discount_reason="x")
        self.assertEqual(codes(d), ["approver_unrecognised"])

    def test_approver_text_fixture_through_the_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = run(d, os.path.join(FIX, "approver_text.csv"))
            self.assertEqual(p.returncode, 0, p.stdout)
            s = summary(out)
            self.assertEqual((s["rule_counts"]["under_approved"], s["rule_counts"]["approver_unrecognised"]), (0, 1))

    def test_tier_approver_must_have_a_rank(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.json")
            with open(p, "w") as fh:
                json.dump({"tiers": [{"max_discount": 10, "approver": "none"},
                                     {"max_discount": 100, "approver": "Deal Board"}]}, fh)
            with self.assertRaises(m.InputError):
                m.load_policy(p)

    def test_no_approver_column_is_not_assessed(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            write_csv(f, [{"deal_id": f"D{i}", "status": "won", "close_date": "2026-03-10", "product": "Seat",
                           "quantity": 10, "list_price": 1200, "net_price": 900, "discount_pct": 25,
                           "discount_reason": "competitive"} for i in range(3)])
            p, out = run(d, f)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            s = summary(out)
            self.assertIsNone(s["rule_counts"]["under_approved"])
            self.assertIn("not assessed: no approver column", report(out))

    def test_line_discount_cannot_hide_in_a_big_deal(self):
        # reviewer repro: 40% on 10 seats inside a 100-seat deal at list price
        lines = [{"deal_id": "D1", "product": "Seat", "quantity": "100", "list_price": "1000", "net_price": "1000",
                  "status": "won", "close_date": "2026-03-10"},
                 {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "net_price": "600",
                  "discount_pct": "40", "status": "won"}]
        d = m.build_deals(lines, BOOK, POLICY)["D1"]
        m.check_rules(d, POLICY)
        self.assertIn("line_discount", codes(d))
        # the same line at 20% of deal value sets the approver for the whole deal
        lines[0]["quantity"] = "40"
        d = m.build_deals(lines, BOOK, POLICY)["D1"]
        m.check_rules(d, POLICY)
        self.assertEqual(d["required_approver"], "CFO")
        self.assertIn("under_approved", codes(d))


class Formats(unittest.TestCase):
    def test_status_normalisation(self):
        for s in ("Closed Won", "Closed-Won", "closed_won", "won", "WON", "Won - Expansion"):
            self.assertEqual(m.normalise_status(s), "won", s)
        for s in ("lost", "Closed Lost", "closed-lost", "Closed - Lost"):
            self.assertEqual(m.normalise_status(s), "lost", s)
        for s in ("Negotiation", "Proposal", ""):
            self.assertEqual(m.normalise_status(s), "open", s)

    def test_open_deals_are_excluded_from_win_rate(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            rows = [{"deal_id": f"W{i}", "status": "Closed-Won", "close_date": "2026-03-10", "product": "Seat",
                     "quantity": 10, "list_price": 1200, "net_price": 1200} for i in range(4)]
            rows += [{"deal_id": f"O{i}", "status": "Negotiation", "close_date": "2026-03-10", "product": "Seat",
                      "quantity": 10, "list_price": 1200, "net_price": 1200} for i in range(4)]
            rows += [{"deal_id": "L1", "status": "Closed Lost", "close_date": "2026-03-10", "product": "Seat",
                      "quantity": 10, "list_price": 1200, "net_price": 1200}]
            write_csv(f, rows)
            p, out = run(d, f)
            self.assertEqual(p.returncode, 0, p.stdout)
            s = summary(out)
            self.assertEqual((s["won_deals"], s["lost_deals"], s["open_deals"]), (4, 1, 4))
            self.assertEqual(s["discounts"]["break_even"]["win_rate"], 0.8)

    def test_status_fixture_and_missing_status_column(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = run(d, os.path.join(FIX, "status_variants.csv"))
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertEqual(summary(out)["won_deals"], 2)
            f = os.path.join(d, "nostatus.csv")
            write_csv(f, [{"deal_id": "D1", "product": "Seat", "quantity": 1, "list_price": 1200, "net_price": 1200,
                           "close_date": "2026-01-01"}])
            p, out = run(d, f)
            self.assertEqual(summary(out)["won_deals"], 1)
            self.assertIn("No status column, so every deal is treated as won", report(out))

    def test_term_text(self):
        self.assertEqual(m.parse_term("3 years"), 36)
        self.assertEqual(m.parse_term("36 months"), 36)
        self.assertEqual(m.parse_term("36"), 36)
        self.assertEqual(m.parse_term("1 yr"), 12)
        self.assertIsNone(m.parse_term("evergreen"))

    def test_terms_case_and_spaces(self):
        d = deal(nonstandard_terms="MFN; Free months: 2")
        self.assertEqual(d["free_months"], 2)
        self.assertIn("mfn", d["terms"])
        self.assertIn("terms", codes(d))

    def test_bare_free_months_is_one_month_with_note(self):
        d = deal(nonstandard_terms="free_months")
        self.assertEqual(d["free_months"], 1)
        self.assertIn("assumed 1", msgs(d))

    def test_fraction_discounts(self):
        lines = [{"deal_id": "D1", "product": "Seat", "quantity": "1", "list_price": "1000", "discount_pct": "0.15",
                  "net_price": "850"},
                 {"deal_id": "D2", "product": "Seat", "quantity": "1", "list_price": "1000", "discount_pct": "15%"},
                 {"deal_id": "D3", "product": "Seat", "quantity": "1", "list_price": "1000", "discount_pct": "0.2"}]
        notes = {}
        deals = m.build_deals(lines, BOOK, POLICY, notes)
        self.assertAlmostEqual(deals["D1"]["discount"], 15.0)
        self.assertAlmostEqual(deals["D2"]["discount"], 15.0)
        self.assertAlmostEqual(deals["D3"]["discount"], 20.0)
        self.assertTrue(notes["discount_as_fraction"])
        m.check_rules(deals["D1"], POLICY)
        self.assertNotIn("net_math", codes(deals["D1"]))

    def test_date_formats_and_order_detection(self):
        self.assertEqual(m.detect_date_order(["05/03/2026", "25/03/2026"]), "dmy")
        self.assertEqual(m.detect_date_order(["05/03/2026", "03/25/2026"]), "mdy")
        self.assertEqual(m.parse_date("05/03/2026", "dmy"), D(2026, 3, 5))
        self.assertEqual(m.parse_date("Mar 10, 2026"), D(2026, 3, 10))
        self.assertEqual(m.parse_date("10 March 2026"), D(2026, 3, 10))
        self.assertEqual(m.parse_date("10.03.2026", m.detect_date_order(["10.03.2026"])), D(2026, 3, 10))
        self.assertEqual(m.parse_date("3/10/2026 14:05", "mdy"), D(2026, 3, 10))
        self.assertEqual(m.parse_date("2026-03-10T09:00:00Z"), D(2026, 3, 10))
        self.assertIsNone(m.parse_date("someday"))

    def test_mixed_separators_are_judged_separately(self):
        # reviewer repro: one column holding "10.03.2026", "3/10/2026 14:05" and "05/03/2026"
        rows = [{"close_date": v} for v in ("Mar 10, 2026", "10.03.2026", "3/10/2026 14:05", "05/03/2026")]
        notes = {"parse_failures": {}, "date_orders": {}}
        m.convert_dates(rows, "deals", ["close_date"], notes)
        self.assertEqual([r["close_date"] for r in rows], [D(2026, 3, 10), D(2026, 3, 10), D(2026, 3, 10), D(2026, 5, 3)])
        self.assertEqual(notes["parse_failures"], {})

    def test_date_failures_are_counted(self):
        rows = [{"close_date": "2026-03-10"}, {"close_date": "soon"}, {"close_date": ""}]
        notes = {"parse_failures": {}, "date_orders": {}}
        m.convert_dates(rows, "deals", ["close_date"], notes)
        self.assertEqual(rows[0]["close_date"], D(2026, 3, 10))
        self.assertIsNone(rows[1]["close_date"])
        self.assertEqual(notes["parse_failures"], {"deals.close_date": 1})


class Crashes(unittest.TestCase):
    def one_deal(self, d, **kw):
        f = os.path.join(d, "d.csv")
        row = {"deal_id": "D1", "status": "won", "close_date": "2026-03-10", "product": "Seat", "quantity": 10,
               "list_price": 1200, "net_price": 1200, "contract_start": "2026-03-11"}
        row.update(kw)
        write_csv(f, [row])
        return f

    def assertJsonError(self, p):
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("error", json.loads(p.stdout))
        self.assertNotIn("Traceback", p.stderr)

    def test_zero_won_deals(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertJsonError(run(d, self.one_deal(d, status="lost"))[0])

    def test_bad_as_of(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertJsonError(run(d, self.one_deal(d), as_of="30/11/2026x")[0])

    def test_no_dates_no_as_of(self):
        with tempfile.TemporaryDirectory() as d:
            inv = os.path.join(d, "i.csv")
            write_csv(inv, [{"invoice_id": "I1", "deal_id": "D1", "period_start": "", "amount": 1}])
            p, out = run(d, self.one_deal(d, close_date="", contract_start=""), invoices=inv, as_of=None)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("Not assessed", report(out))

    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            open(f, "w").close()
            self.assertJsonError(run(d, f)[0])

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertJsonError(run(d, os.path.join(d, "nope.csv"))[0])


class Quarters(unittest.TestCase):
    def test_calendar_quarter_end(self):
        self.assertEqual(m.quarter_end(D(2026, 2, 10), 1), D(2026, 3, 31))
        self.assertEqual(m.quarter_end(D(2026, 12, 1), 1), D(2026, 12, 31))

    def test_fiscal_year_starting_february(self):
        # FY starts Feb: Q4 is Nov-Jan, so Dec 15 belongs to a quarter ending Jan 31 next year
        self.assertEqual(m.quarter_end(D(2026, 12, 15), 2), D(2027, 1, 31))
        self.assertEqual(m.quarter_end(D(2026, 2, 1), 2), D(2026, 4, 30))

    def test_week_of_quarter(self):
        self.assertEqual(m.week_of_quarter(D(2026, 1, 1), 1), 1)
        self.assertEqual(m.week_of_quarter(D(2026, 1, 8), 1), 2)
        self.assertEqual(m.week_of_quarter(D(2026, 3, 31), 1), 13)
        self.assertEqual(m.week_of_quarter(D(2026, 2, 1), 2), 1)


class Reconciliation(unittest.TestCase):
    def won(self, **kw):
        base = {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "net_price": "1000",
                "discount_pct": "0", "status": "won", "contract_start": "2024-01-01", "term_months": "36"}
        base.update(kw)
        return m.build_deals([base], BOOK, POLICY)["D1"]

    def inv(self, *rows):
        return [{"deal_id": "D1", "period_start": p, "amount": str(a)} for p, a in rows]

    def test_missing_uplift(self):
        d = self.won(uplift_pct="5")
        ex = m.reconcile([d], self.inv(("2024-01-01", 10000), ("2024-12-31", 10000)), POLICY, D(2025, 6, 1))
        self.assertEqual(ex[0]["check"], "uplift not applied")
        self.assertAlmostEqual(ex[0]["amount_at_stake"], 500, places=0)

    def test_uplift_applied_is_clean(self):
        d = self.won(uplift_pct="5")
        ex = m.reconcile([d], self.inv(("2024-01-01", 10000), ("2024-12-31", 10500)), POLICY, D(2025, 6, 1))
        self.assertEqual(ex, [])

    def test_free_months_billed_as_contracted_is_clean(self):
        d = self.won(nonstandard_terms="free_months:3")
        ex = m.reconcile([d], self.inv(("2024-01-01", 7500)), POLICY, D(2024, 6, 1))
        self.assertEqual(ex, [])

    def test_late_start_and_missing_year(self):
        d = self.won()
        ex = m.reconcile([d], self.inv(("2024-03-01", 10000)), POLICY, D(2025, 6, 1))
        checks = {e["check"] for e in ex}
        self.assertEqual(checks, {"late billing start", "year 2 not invoiced"})

    def test_recent_contract_is_timing_not_leakage(self):
        d = self.won(contract_start="2025-05-01")
        ex = m.reconcile([d], [], POLICY, D(2025, 6, 10))
        self.assertEqual(ex[0]["label"], "possible timing difference")

    def test_overbilling_is_customer_risk(self):
        d = self.won(term_months="12")
        ex = m.reconcile([d], self.inv(("2024-01-01", 12000)), POLICY, D(2024, 6, 1))
        self.assertTrue(ex[0]["label"].startswith("possible overbilling"))

    def test_correct_monthly_contract_is_clean(self):
        # reviewer repro: 24-month contract billed 1,000 a month, 23 invoices to Nov 2026
        lines = m.read_table(os.path.join(FIX, "monthly_deals.csv"), "deals")[0]
        invs = m.read_table(os.path.join(FIX, "monthly_invoices.csv"), "invoices")[0]
        d = m.build_deals(lines, [{"product": "Seat", "list_price": "1200"}], POLICY)["D1"]
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])

    def test_monthly_contract_six_months_in(self):
        d = self.won(contract_start="2026-06-01", term_months="12", payment_terms="monthly", quantity="12")
        months = [f"2026-{mo:02d}-01" for mo in range(6, 12)]
        self.assertEqual(m.reconcile([d], self.inv(*[(p, 1000) for p in months]), POLICY, D(2026, 11, 30)), [])
        ex = m.reconcile([d], self.inv(*[(p, 1000) for p in months[:4]]), POLICY, D(2026, 11, 30))
        self.assertEqual([e["check"] for e in ex], ["year 1 underbilled"])

    def test_final_partial_year_is_prorated(self):
        d = self.won(contract_start="2025-01-01", term_months="18", quantity="12")
        ex = m.reconcile([d], self.inv(("2025-01-01", 12000), ("2026-01-01", 6000)), POLICY, D(2026, 11, 30))
        self.assertEqual(ex, [])
        ex = m.reconcile([d], self.inv(("2025-01-01", 12000)), POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], round(e["amount_at_stake"])) for e in ex], [("year 2 not invoiced", 6000)])

    def test_late_annual_invoice_is_one_late_exception(self):
        # reviewer repro: annual invoice 195 days late, then year 2 on time
        d = self.won(contract_start="2025-01-01", term_months="24", quantity="12", payment_terms="annual_upfront")
        ex = m.reconcile([d], self.inv(("2025-07-15", 12000), ("2026-01-01", 12000)), POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], e["label"]) for e in ex], [("late billing start", "possible leakage")])

    def test_short_late_start_is_a_timing_difference(self):
        d = self.won(contract_start="2025-01-01", term_months="12")
        ex = m.reconcile([d], [{"deal_id": "D1", "period_start": "2025-02-15", "period_end": "2026-02-14",
                                "amount": "10000"}], POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], e["label"]) for e in ex],
                         [("late billing start", "possible timing difference — check the service start date")])

    def test_in_progress_annual_year_billed_in_advance_is_clean(self):
        d = self.won(contract_start="2025-01-01", term_months="24")
        ex = m.reconcile([d], self.inv(("2025-01-01", 10000), ("2026-01-01", 10000)), POLICY, D(2026, 3, 1))
        self.assertEqual(ex, [])

    def test_amendment_adjusts_expected_amount(self):
        d = self.won(contract_start="2025-01-01", term_months="24")
        amend = [{"deal_id": "D1", "effective_date": "2026-01-01", "annual_change": "5000"}]
        ex = m.reconcile([d], self.inv(("2025-01-01", 10000), ("2026-01-01", 10000)), POLICY, D(2026, 3, 1), amend)
        self.assertEqual([(e["check"], round(e["amount_at_stake"])) for e in ex], [("year 2 underbilled", 5000)])
        self.assertIn("amendment", ex[0]["detail"])
        ex = m.reconcile([d], self.inv(("2025-01-01", 10000), ("2026-01-01", 15000)), POLICY, D(2026, 3, 1), amend)
        self.assertEqual(ex, [])

    def test_free_months_taken_as_skipped_monthly_invoices_is_clean(self):
        d = self.won(contract_start="2026-01-01", term_months="12", payment_terms="monthly", quantity="12",
                     nonstandard_terms="free_months:2")
        invs = self.inv(*[(f"2026-{mo:02d}-01", 1000) for mo in range(3, 12)])
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])
        # the same months spread evenly over the year is also clean
        invs = self.inv(*[(f"2026-{mo:02d}-01", round(10000 / 12, 2)) for mo in range(1, 12)])
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])

    def test_annual_invoice_with_free_month_deducted_is_still_late(self):
        # sample D0091: annual invoice already reduced by the free month, 45 days after the start
        d = self.won(contract_start="2025-07-01", term_months="36", nonstandard_terms="free_months:1", quantity="12")
        invs = [{"deal_id": "D1", "period_start": "2025-08-15", "period_end": "2026-08-14", "amount": "11000"},
                {"deal_id": "D1", "period_start": "2026-08-15", "period_end": "2027-08-14", "amount": "12000"}]
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        self.assertEqual([e["check"] for e in ex], ["late billing start"])

    def test_invoices_without_deal_id_are_not_assessed(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            write_csv(f, [{"deal_id": "D1", "status": "won", "close_date": "2026-03-10", "product": "Seat",
                           "quantity": 10, "list_price": 1200, "net_price": 1200, "contract_start": "2026-03-11"}])
            inv = os.path.join(d, "i.csv")
            write_csv(inv, [{"id": "INV-1", "opportunity": "D1", "period_start": "2026-03-11", "amount": 12000}])
            p, out = run(d, f, invoices=inv)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertIsNone(summary(out)["reconciliation"])
            self.assertIn("Not assessed: the invoice file has no deal ID column", report(out))


class Analysis(unittest.TestCase):
    def test_r2_high_when_discount_follows_size(self):
        rows = [{"list_total": 1000 * 2 ** i, "term": 12, "discount": 2.0 * i} for i in range(12)]
        r2, status = m.ols_r2(rows)
        self.assertEqual(status, "ok")
        self.assertGreater(r2, 0.95)

    def test_r2_too_few(self):
        self.assertEqual(m.ols_r2([{"list_total": 1, "term": 12, "discount": 1}] * 5), (None, "too few deals"))

    def test_r2_not_testable_without_variation(self):
        rows = [{"list_total": 1000, "term": 12, "discount": float(i % 3)} for i in range(12)]
        self.assertEqual(m.ols_r2(rows), (None, "not testable"))

    def test_multi_year_compares_with_12_month_median(self):
        won = []
        for i, (term, disc) in enumerate([(12, 10), (12, 10), (12, 12), (36, 25), (36, 35)]):
            d = deal(net_price=str(1000 - disc * 10), discount_pct=str(disc), term_months=str(term),
                     approver_role="CFO", discount_reason="multi-year")
            d["deal_id"] = f"D{i}"
            won.append(d)
        base = m.flag_multi_year(won, POLICY)
        self.assertEqual(base, 10)
        self.assertNotIn("multi_year", codes(won[3]))
        self.assertIn("multi_year", codes(won[4]))
        self.assertIn("25 points more than the 12-month median of 10%", msgs(won[4]))

    def test_breakdowns_and_small_sample(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            write_csv(f, [{"deal_id": f"D{i}", "status": "won", "close_date": f"2026-0{1 + i % 3}-{10 + i:02d}",
                           "product": "Seat", "quantity": 10, "list_price": 1200, "net_price": 1200}
                          for i in range(12)])
            p, out = run(d, f)
            self.assertEqual(p.returncode, 0, p.stdout)
            s, text = summary(out), report(out)
            self.assertIn("Seat", s["discounts"]["by_product"])
            self.assertEqual(sum(v["deals"] for v in s["discounts"]["by_week_of_quarter"].values()), 12)
            self.assertIn("Indicative only", text)
            self.assertIn("not testable", text)
            self.assertNotIn("None%", text)
            self.assertFalse(any("Publish discount bands" in r["what"] for r in s["recommendations"]))


def won_deal(i, segment="Mid-market", **kw):
    row = {"deal_id": f"D{i}", "status": "won", "close_date": "2026-03-10", "product": "Seat", "quantity": 10,
           "list_price": 1200, "net_price": 1200, "segment": segment}
    row.update(kw)
    return row


class EffectiveDiscount(unittest.TestCase):
    def test_free_months_push_the_effective_rate_into_a_higher_tier(self):
        # 8% off for 12 months with 3 free: pays 0.92 x 9/12 of list = 31% effective
        d = deal(net_price="920", discount_pct="8", nonstandard_terms="free_months:3", discount_reason="x")
        self.assertAlmostEqual(d["effective_discount"], 31.0)
        self.assertEqual(d["required_approver"], "CFO")
        self.assertIn("effective_discount", codes(d))
        self.assertIn("effective discount 31% (headline 8%", msgs(d))
        self.assertIn("needed CFO", msgs(d))

    def test_effective_tier_replaces_the_free_months_escalation(self):
        # 5% with 1 free month of 12: 12.9% effective -> Manager, not one more level for the same free month
        d = deal(net_price="950", discount_pct="5", nonstandard_terms="free_months:1", approver_role="Manager")
        self.assertEqual(d["required_approver"], "Manager")
        self.assertNotIn("under_approved", codes(d))

    def test_same_tier_keeps_the_review_term_escalation(self):
        # 15% with 1 free month of 36: 17.4% effective, still the Manager tier -> one level up as before
        d = deal(net_price="850", discount_pct="15", term_months="36", nonstandard_terms="free_months:1",
                 approver_role="Manager", discount_reason="x")
        self.assertNotIn("effective_discount", codes(d))
        self.assertEqual(d["required_approver"], "VP Sales")

    def test_no_readable_term_is_not_assessed(self):
        d = deal(net_price="920", discount_pct="8", nonstandard_terms="free_months:3", term_months="",
                 discount_reason="x")
        self.assertIsNone(d["effective_discount"])
        self.assertNotIn("effective_discount", codes(d))
        self.assertTrue(d["effective_not_assessed"])

    def test_bare_free_months_says_assumed(self):
        d = deal(net_price="950", discount_pct="5", nonstandard_terms="free_months", approver_role="Manager")
        self.assertIn("1 free month (assumed)", msgs(d))

    def test_no_free_months_no_effective_rate(self):
        d = deal(net_price="850", discount_pct="15", approver_role="Manager", discount_reason="x")
        self.assertIsNone(d["effective_discount"])


class Bunching(unittest.TestCase):
    def won(self, *discounts):
        return [{"discount": x} for x in discounts]

    def test_cluster_under_a_line_is_flagged(self):
        rows = m.find_bunching(self.won(28.1, 28.5, 29, 29.5, 29.9, 30.5), POLICY)
        row = next(r for r in rows if r["boundary"] == 30)
        self.assertEqual((row["under"], row["over"], row["flagged"]), (5, 1, True))
        self.assertFalse(next(r for r in rows if r["boundary"] == 20)["flagged"])

    def test_needs_five_under_and_three_times_over(self):
        rows = m.find_bunching(self.won(29, 29, 29, 29), POLICY)
        self.assertFalse(next(r for r in rows if r["boundary"] == 30)["flagged"])
        rows = m.find_bunching(self.won(29, 29, 29, 29, 29, 30, 31), POLICY)
        self.assertFalse(next(r for r in rows if r["boundary"] == 30)["flagged"])
        rows = m.find_bunching(self.won(29, 29, 29, 29, 29, 29, 30, 31), POLICY)
        self.assertTrue(next(r for r in rows if r["boundary"] == 30)["flagged"])

    def test_window_edges(self):
        # 28 is inside [28, 30); 32 is outside [30, 32)
        row = next(r for r in m.find_bunching(self.won(27.9, 28, 30, 31.9, 32), POLICY) if r["boundary"] == 30)
        self.assertEqual((row["under"], row["over"]), (1, 2))


class RepeatExceptions(unittest.TestCase):
    def deals(self, rows):
        ds = m.build_deals(rows, BOOK, POLICY)
        return [ds[k] for k in sorted(ds)]

    def test_term_on_a_fifth_of_won_deals_is_flagged_overall(self):
        won = self.deals([won_deal(i, nonstandard_terms="price_lock" if i < 2 else "") for i in range(10)])
        found = m.repeat_exceptions(won, POLICY, has_segment=True)
        self.assertEqual([(f["term"], f["scope"], f["deals"], f["of"]) for f in found],
                         [("price_lock", "all won deals", 2, 10)])

    def test_segment_level_repeat(self):
        rows = [won_deal(i, "Enterprise", nonstandard_terms="price_lock" if i < 3 else "") for i in range(10)]
        rows += [won_deal(100 + i, "SMB") for i in range(20)]
        found = m.repeat_exceptions(self.deals(rows), POLICY, has_segment=True)
        self.assertEqual([(f["term"], f["scope"], f["deals"], f["of"]) for f in found],
                         [("price_lock", "Enterprise", 3, 10)])

    def test_small_segment_and_unknown_segment_do_not_count(self):
        rows = [won_deal(i, "Enterprise", nonstandard_terms="price_lock") for i in range(5)]
        # 9 of 50 overall (18%); the blank segment holds 4 of 45 and isn't a segment anyway
        rows += [won_deal(100 + i, "", nonstandard_terms="price_lock" if i < 4 else "") for i in range(45)]
        found = m.repeat_exceptions(self.deals(rows), POLICY, has_segment=True)
        self.assertEqual(found, [])

    def test_non_standard_payment_terms_count(self):
        won = self.deals([won_deal(i, payment_terms="net_90" if i < 3 else "annual_upfront") for i in range(10)])
        found = m.repeat_exceptions(won, POLICY, has_segment=False)
        self.assertEqual([(f["term"], f["scope"]) for f in found], [("payment terms: net_90", "all won deals")])


class NotAssessed(unittest.TestCase):
    def test_new_checks_without_their_columns(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            write_csv(f, [won_deal(i, net_price=1000, discount_pct="16.7") for i in range(12)])
            p, out = run(d, f)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            s, text = summary(out), report(out)
            self.assertIsNone(s["rule_counts"]["no_discount_expiry"])
            self.assertIsNone(s["rule_counts"]["effective_discount_tier"])
            self.assertIsNone(s["repeat_exceptions"])
            self.assertIn("Discount expiry: not assessed", text)
            self.assertIn("Effective discount: not assessed", text)
            self.assertIn("Exceptions granted again and again: not assessed", text)
            self.assertNotIn("None", text)

    def test_blank_expiry_on_a_discounted_deal_is_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            rows = [won_deal(1, net_price=1000, discount_pct="16.7", promo_end_date=""),
                    won_deal(2, net_price=1000, discount_pct="16.7", promo_end_date="2027-03-10"),
                    won_deal(3, promo_end_date="")]
            write_csv(f, rows)
            p, out = run(d, f)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(summary(out)["rule_counts"]["no_discount_expiry"], 1)
            with open(os.path.join(out, "deal_checks.csv"), newline="") as fh:
                flagged = [r["deal_id"] for r in csv.DictReader(fh) if "no discount expiry" in r["issues"]]
            self.assertEqual(flagged, ["D1"])


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "deals.csv")), "sample data not generated")
class EndToEnd(unittest.TestCase):
    def test_sample_run_fires_the_new_checks(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = run(d, os.path.join(SAMPLE, "deals.csv"), invoices=os.path.join(SAMPLE, "invoices.csv"),
                         book=os.path.join(SAMPLE, "price_book.csv"))
            self.assertEqual(p.returncode, 0, p.stderr)
            s, text = summary(out), report(out)
            self.assertIn(30, [b["boundary"] for b in s["discounts"]["bunching"] if b["flagged"]])
            self.assertIn("discounts cluster just under the 30% approval line", text)
            self.assertGreater(s["rule_counts"]["effective_discount_tier"], 0)
            self.assertGreater(s["rule_counts"]["no_discount_expiry"], 0)
            self.assertTrue(any(f["scope"] != "all won deals" for f in s["repeat_exceptions"]))
            whats = [r["what"] for r in s["recommendations"] if r.get("decision")]
            self.assertTrue(any("deal-level margin" in w for w in whats))
            self.assertTrue(any("make it a standard option with set rules, or stop granting it" in w for w in whats))
            self.assertNotIn("None", text)

    def test_sample_run_finds_planted_patterns(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = run(d, os.path.join(SAMPLE, "deals.csv"), invoices=os.path.join(SAMPLE, "invoices.csv"),
                         book=os.path.join(SAMPLE, "price_book.csv"))
            self.assertEqual(p.returncode, 0, p.stderr)
            s = summary(out)
            self.assertIn("R07", [r["rep"] for r in s["discounts"]["rep_outliers"]])
            qe = s["discounts"]["quarter_end"]
            self.assertGreater(qe["late_avg"], qe["other_avg"])
            self.assertGreater(s["rule_counts"]["under_approved"], 0)
            with open(os.path.join(out, "reconciliation_exceptions.csv"), newline="") as fh:
                checks = {r["check"] for r in csv.DictReader(fh)}
            self.assertIn("uplift not applied", checks)
            self.assertIn("late billing start", checks)
            text = report(out)
            self.assertIn("Not legal, tax or accounting advice", text)
            for needle in ("[pack default]", "## Data check", "Week of quarter", "By product"):
                self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
