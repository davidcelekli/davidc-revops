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

    def test_boundary_stays_in_the_lower_tier(self):
        # exactly 20% is "up to 20%": the 10-20% approver (the shared rule with revops-cpq)
        self.assertEqual(deal(net_price="800", discount_pct="20", approver_role="VP Sales",
                              discount_reason="volume")["required_approver"], "Manager")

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
        rows = m.find_bunching(self.won(29, 29, 29, 29, 29, 30.5, 31), POLICY)
        self.assertFalse(next(r for r in rows if r["boundary"] == 30)["flagged"])
        rows = m.find_bunching(self.won(29, 29, 29, 29, 29, 29, 30, 31), POLICY)
        self.assertTrue(next(r for r in rows if r["boundary"] == 30)["flagged"])

    def test_window_edges(self):
        # 28 and 30 are inside [28, 30] (a discount at the line stays under it); 32 is inside (30, 32]
        row = next(r for r in m.find_bunching(self.won(27.9, 28, 30, 31.9, 32, 32.1), POLICY) if r["boundary"] == 30)
        self.assertEqual((row["under"], row["over"]), (2, 2))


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
        rows += [won_deal(100 + i, "Startups") for i in range(20)]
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


BOOK_FEE = [{"product": "Seat", "unit": "seat/year", "list_price": "1000"},
            {"product": "Implementation", "unit": "project", "list_price": "5000"}]


class OneTimeFees(unittest.TestCase):
    def won(self, fee="5000", policy=POLICY, book=BOOK_FEE, extra=None, **kw):
        base = {"deal_id": "D1", "status": "won", "contract_start": "2025-01-01", "term_months": "24",
                "discount_pct": "0"}
        base.update(kw)
        lines = [dict(base, product="Seat", quantity="10", list_price="1000", net_price="1000")]
        if fee:
            lines.append(dict(base, product="Implementation", quantity="1", list_price="5000", net_price=fee,
                              **(extra or {})))
        return m.build_deals(lines, book, policy)["D1"]

    def inv(self, *rows):
        return [{"deal_id": "D1", "period_start": p, "amount": str(a)} for p, a in rows]

    def test_project_unit_is_one_time_and_billed_once_is_clean(self):
        d = self.won()
        self.assertEqual((d["recurring_annual"], d["one_time"]), (10000, 5000))
        self.assertEqual(d["net_annual"], 10000)   # round 2: annual recurring value leaves the one-time fee out
        self.assertEqual(d["net_total"], 15000)    # discount figures still see the whole deal
        ex = m.reconcile([d], self.inv(("2025-01-01", 15000), ("2026-01-01", 10000)), POLICY, D(2026, 11, 30))
        self.assertEqual(ex, [])

    def test_monthly_billing_with_the_fee_in_the_first_invoice_is_clean(self):
        d = self.won(contract_start="2026-01-01", term_months="12", payment_terms="monthly", fee="3000")
        months = [f"2026-{mo:02d}-01" for mo in range(1, 12)]
        invs = self.inv(*[(p, round(10000 / 12, 2) + (3000 if i == 0 else 0)) for i, p in enumerate(months)])
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])

    def test_fee_never_billed_is_leakage_naming_the_fee(self):
        d = self.won()
        ex = m.reconcile([d], self.inv(("2025-01-01", 10000), ("2026-01-01", 10000)), POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], round(e["amount_at_stake"])) for e in ex], [("year 1 underbilled", 5000)])
        self.assertIn("one-time", ex[0]["detail"])

    def test_no_invoice_counts_the_fee(self):
        d = self.won(contract_start="2026-01-01", term_months="12")
        ex = m.reconcile([d], [], POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], round(e["amount_at_stake"])) for e in ex], [("no invoice", 15000)])

    def test_services_only_deal_billed_once_is_clean(self):
        d = m.build_deals([{"deal_id": "D1", "status": "won", "contract_start": "2025-01-01", "term_months": "24",
                            "product": "Implementation", "quantity": "1", "net_price": "5000"}], BOOK_FEE, POLICY)["D1"]
        self.assertEqual(m.reconcile([d], self.inv(("2025-01-01", 5000)), POLICY, D(2026, 11, 30)), [])

    def test_one_time_only_deal_billed_by_a_labelled_one_time_invoice_is_clean(self):
        d = m.build_deals([{"deal_id": "D1", "status": "won", "contract_start": "2025-01-01", "term_months": "12",
                            "product": "Implementation", "quantity": "1", "net_price": "5000"}], BOOK_FEE, POLICY)["D1"]
        invs = [{"deal_id": "D1", "period_start": "2025-01-01", "amount": "5000", "charge_type": "one_time"}]
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])
        ex = m.reconcile([d], [], POLICY, D(2026, 11, 30))   # never billed at all is still caught
        self.assertEqual([(e["check"], round(e["amount_at_stake"])) for e in ex], [("no invoice", 5000)])

    def test_charge_type_column_on_the_deal_line(self):
        book = [{"product": "Seat", "list_price": "1000"}, {"product": "Implementation", "list_price": "5000"}]
        # round 2: no unit and no charge type, but a product named only in one-time words is one-time
        self.assertEqual(self.won(book=book)["one_time"], 5000)
        self.assertFalse(m.is_one_time(None, None, POLICY, "Seat"))
        self.assertFalse(m.is_one_time(None, "seat/year", POLICY, "Implementation"))   # a recurring unit wins
        d = self.won(book=book, extra={"charge_type": "One-time"})
        self.assertEqual((d["recurring_annual"], d["one_time"]), (10000, 5000))

    def test_charge_type_column_in_the_price_book(self):
        book = [{"product": "Seat", "list_price": "1000", "charge_type": "recurring"},
                {"product": "Implementation", "list_price": "5000", "charge_type": "non-recurring"}]
        self.assertEqual(self.won(book=book)["one_time"], 5000)

    def test_charge_values_that_say_neither_fall_back_to_the_unit(self):
        self.assertEqual(self.won(extra={"charge_type": "Advance"})["one_time"], 5000)
        self.assertEqual(self.won(extra={"charge_type": "Recurring"})["one_time"], 0)
        self.assertEqual(self.won(extra={"charge_type": "Managed services"})["one_time"], 5000)   # unit decides
        self.assertFalse(m.is_one_time("Professional services", None, POLICY))
        self.assertFalse(m.is_one_time("Managed services", "seat/year", POLICY))
        d = self.won()
        invs = [dict(x, charge_type="Advance") for x in self.inv(("2025-01-01", 15000), ("2026-01-01", 10000))]
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])

    def test_billing_type_header_through_the_cli(self):
        with tempfile.TemporaryDirectory() as d:
            f, b = os.path.join(d, "d.csv"), os.path.join(d, "b.csv")
            write_csv(b, [{"product": "Seat", "list_price": 1000, "Billing Type": "Recurring"},
                          {"product": "Implementation", "list_price": 5000, "Billing Type": "One-time"}])
            write_csv(f, [{"deal_id": "D1", "status": "won", "close_date": "2025-01-01", "product": p,
                           "quantity": q, "net_price": n, "contract_start": "2025-01-01", "term_months": 24}
                          for p, q, n in (("Seat", 10, 1000), ("Implementation", 1, 5000))])
            inv = os.path.join(d, "i.csv")
            write_csv(inv, [{"deal_id": "D1", "period_start": "2025-01-01", "amount": 15000},
                            {"deal_id": "D1", "period_start": "2026-01-01", "amount": 10000}])
            p, out = run(d, f, invoices=inv, book=b)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertEqual(summary(out)["reconciliation"]["exceptions"], 0)

    def test_unit_with_a_period_is_recurring_and_units_are_configurable(self):
        book = [{"product": "Seat", "unit": "seat/year", "list_price": "1000"},
                {"product": "Implementation", "unit": "project/year", "list_price": "5000"}]
        self.assertEqual(self.won(book=book)["one_time"], 0)
        book[1]["unit"] = "kickoff"
        # round 2: a unit that names no period leaves it to the product name, and "Implementation" is one-time
        self.assertEqual(self.won(book=book)["one_time"], 5000)
        self.assertFalse(m.is_one_time(None, "kickoff", POLICY, "Kickoff pack"))
        policy = dict(POLICY, one_time_units=["kickoff"])
        self.assertTrue(m.is_one_time(None, "kickoff", policy, "Kickoff pack"))

    def test_invoice_rows_marked_one_time_are_compared_with_the_fee(self):
        d = self.won()
        invs = self.inv(("2025-01-01", 10000), ("2026-01-01", 10000))
        invs.append({"deal_id": "D1", "period_start": "2025-01-01", "amount": "5000", "charge_type": "one_time"})
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])
        invs[-1]["amount"] = "8000"
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], e["label"], round(e["amount_at_stake"])) for e in ex],
                         [("one-time fee overbilled", "possible overbilling (customer risk)", 3000)])

    def test_report_lists_the_products_read_as_one_time(self):
        with tempfile.TemporaryDirectory() as d:
            f, b = os.path.join(d, "d.csv"), os.path.join(d, "b.csv")
            write_csv(b, BOOK_FEE)
            write_csv(f, [{"deal_id": "D1", "status": "won", "close_date": "2026-01-01", "product": "Seat",
                           "quantity": 10, "net_price": 1000, "contract_start": "2026-01-01"},
                          {"deal_id": "D1", "status": "won", "close_date": "2026-01-01", "product": "Implementation",
                           "quantity": 1, "net_price": 5000, "contract_start": "2026-01-01"}])
            p, out = run(d, f, book=b)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertIn("Implementation (all 1 line)", report(out))


class DoubleBilling(unittest.TestCase):
    def won(self, **kw):
        base = {"deal_id": "D1", "product": "Seat", "quantity": "12", "list_price": "1000", "net_price": "1000",
                "discount_pct": "0", "status": "won", "contract_start": "2026-01-20", "term_months": "12",
                "payment_terms": "monthly"}
        base.update(kw)
        return m.build_deals([base], BOOK, POLICY)["D1"]

    def monthly(self):
        invs = []
        for i in range(11):
            ps = m.add_months(D(2026, 1, 20), i)
            invs.append({"invoice_id": f"I{i:02d}", "deal_id": "D1", "period_start": ps.isoformat(),
                         "period_end": (m.add_months(ps, 1) - dt.timedelta(days=1)).isoformat(), "amount": "1000"})
        return invs

    def test_duplicate_monthly_invoice_in_a_year_in_progress(self):
        d = self.won()
        self.assertEqual(m.reconcile([d], self.monthly(), POLICY, D(2026, 11, 30)), [])
        invs = self.monthly()
        invs.insert(1, dict(invs[0], invoice_id="I99", invoice_date="2026-01-23"))
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], e["label"], e["amount_at_stake"]) for e in ex],
                         [("possible double billing", "possible overbilling (customer risk)", 1000)])
        self.assertIn("I00", ex[0]["detail"])
        self.assertIn("I99", ex[0]["detail"])

    def test_duplicate_annual_invoice_is_one_exception_not_two(self):
        d = self.won(contract_start="2025-01-01", term_months="24", payment_terms="annual_upfront", quantity="10")
        invs = [{"deal_id": "D1", "period_start": p, "amount": "10000"} for p in ("2025-01-01", "2025-01-01", "2026-01-01")]
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], e["amount_at_stake"]) for e in ex], [("possible double billing", 10000)])

    def test_overlap_share_is_a_policy_setting(self):
        d = self.won(contract_start="2025-01-01", term_months="24", payment_terms="annual_upfront", quantity="10")
        invs = [{"deal_id": "D1", "period_start": "2025-01-01", "period_end": "2025-12-31", "amount": "10000"},
                {"deal_id": "D1", "period_start": "2025-06-01", "period_end": "2026-05-31", "amount": "10000"},
                {"deal_id": "D1", "period_start": "2026-06-01", "period_end": "2026-12-31", "amount": "5800"}]
        self.assertIn("possible double billing", [e["check"] for e in m.reconcile([d], invs, POLICY, D(2026, 11, 30))])
        strict = dict(POLICY, double_billing_overlap=0.8)
        self.assertNotIn("possible double billing", [e["check"] for e in m.reconcile([d], invs, strict, D(2026, 11, 30))])

    def test_equal_invoices_that_together_make_the_period_are_not_duplicates(self):
        d = self.won(contract_start="2025-01-01", payment_terms="annual_upfront", quantity="10")
        invs = [{"deal_id": "D1", "period_start": "2025-01-01", "amount": "5000"} for _ in range(2)]
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])


class InvoiceStatusAndCredits(unittest.TestCase):
    def won(self, **kw):
        base = {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "net_price": "1000",
                "discount_pct": "0", "status": "won", "contract_start": "2025-01-01", "term_months": "12",
                "payment_terms": "annual_upfront"}
        base.update(kw)
        return m.build_deals([base], BOOK, POLICY)["D1"]

    def inv(self, amount, start="2025-01-01", **kw):
        return dict({"deal_id": "D1", "period_start": start, "amount": str(amount)}, **kw)

    def test_void_draft_failed_and_uncollectible_are_not_billed(self):
        d = self.won()
        for st in ("void", "Draft", "failed", "uncollectible"):
            stats = {}
            ex = m.reconcile([d], [self.inv(10000, status="paid"), self.inv(10000, status=st)], POLICY,
                             D(2026, 11, 30), stats=stats)
            self.assertEqual(ex, [], st)
            self.assertEqual(stats["invoices_not_billed"], {st.lower(): 1})

    def test_unknown_status_counts_as_billed_and_is_counted(self):
        stats = {}
        ex = m.reconcile([self.won()], [self.inv(10000, status="reviewed")], POLICY, D(2026, 11, 30), stats=stats)
        self.assertEqual(ex, [])
        self.assertEqual(stats["unknown_invoice_status"], {"reviewed": 1})

    def test_credit_note_nets_against_billed(self):
        d = self.won()
        over = m.reconcile([d], [self.inv(12000)], POLICY, D(2026, 11, 30))
        self.assertEqual([e["check"] for e in over], ["year 1 overbilled"])
        for amt in ("2000", "-2000"):   # positive or already negative, it nets the same way
            ex = m.reconcile([d], [self.inv(12000), self.inv(amt, "2025-03-01", invoice_type="credit_note")], POLICY,
                             D(2026, 11, 30))
            self.assertEqual(ex, [], amt)
        ex = m.reconcile([d], [self.inv(10000), self.inv(3000, "2025-03-01", invoice_type="Refund")], POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], round(e["amount_at_stake"])) for e in ex], [("year 1 underbilled", 3000)])

    def test_credited_duplicate_is_not_double_billing(self):
        d = self.won()
        invs = [self.inv(10000), self.inv(10000), self.inv(10000, "2025-01-10", invoice_type="credit_note")]
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])

    def test_a_credit_note_is_not_a_billing_start(self):
        d = self.won()
        invs = [self.inv(100, "2025-01-05", invoice_type="credit_note"), self.inv(10100, "2025-06-01")]
        self.assertIn("late billing start", [e["check"] for e in m.reconcile([d], invs, POLICY, D(2026, 11, 30))])

    def test_report_counts_left_out_invoices(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            write_csv(f, [{"deal_id": "D1", "status": "won", "close_date": "2025-01-01", "product": "Seat",
                           "quantity": 10, "net_price": 1200, "contract_start": "2025-01-01"}])
            inv = os.path.join(d, "i.csv")
            write_csv(inv, [{"deal_id": "D1", "period_start": "2025-01-01", "amount": 12000, "status": "paid",
                             "type": "invoice"},
                            {"deal_id": "D1", "period_start": "2025-01-01", "amount": 12000, "status": "void",
                             "type": "invoice"},
                            {"deal_id": "D1", "period_start": "2025-02-01", "amount": 100, "status": "paid",
                             "type": "Credit Note"}])
            p, out = run(d, f, invoices=inv)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertIn("1 invoices left out as not billed (void 1)", report(out))
            self.assertIn("1 credit notes or refunds netted against billed", report(out))


class WilsonIntervals(unittest.TestCase):
    def test_wilson_worked_values(self):
        lo, hi = m.wilson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.2775, places=3)
        lo, hi = m.wilson(8, 10)
        self.assertAlmostEqual(lo, 0.490, places=3)
        self.assertAlmostEqual(hi, 0.943, places=3)
        self.assertEqual(m.wilson(0, 0), (None, None))

    def test_win_rates_and_shares_carry_n_and_an_interval(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            rows = [won_deal(i, nonstandard_terms="mfn" if i < 4 else "") for i in range(12)]
            rows += [won_deal(100 + i, status="lost") for i in range(4)]
            write_csv(f, rows)
            p, out = run(d, f)
            self.assertEqual(p.returncode, 0, p.stdout)
            s, text = summary(out), report(out)
            band = s["discounts"]["win_rate_by_band"]["0%"]
            self.assertEqual((band["n"], band["win_rate"]), (16, 0.75))
            self.assertAlmostEqual(band["ci_low"], 0.505, places=3)
            self.assertAlmostEqual(band["ci_high"], 0.898, places=3)
            self.assertTrue(band["small_sample"])
            be = s["discounts"]["break_even"]
            self.assertEqual((be["n"], be["ci_low"], be["small_sample"]), (16, band["ci_low"], True))
            rep = [r for r in s["repeat_exceptions"] if r["term"] == "mfn"][0]
            self.assertEqual((rep["n"], rep["small_sample"]), (12, True))
            self.assertAlmostEqual(rep["ci_low"], m.wilson(4, 12)[0], places=3)
            shares = s["rate_intervals"]
            self.assertEqual(shares["share_discounted"]["n"], 12)
            self.assertEqual(shares["share_discounted"]["ci_high"], round(m.wilson(0, 12)[1], 3))
            self.assertIn("| Discount band | Deals | Win rate | 95% interval |", text)
            self.assertIn("51-90% (small sample)", text)

    def test_small_sample_line_is_configurable(self):
        with tempfile.TemporaryDirectory() as d:
            f, pol = os.path.join(d, "d.csv"), os.path.join(d, "p.json")
            write_csv(f, [won_deal(i) for i in range(12)] + [won_deal(100 + i, status="lost") for i in range(4)])
            with open(pol, "w") as fh:
                json.dump({"small_sample_n": 10}, fh)
            p, out = run(d, f, policy=pol)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertFalse(summary(out)["discounts"]["win_rate_by_band"]["0%"]["small_sample"])


class Realization(unittest.TestCase):
    def test_value_weighted_realization_by_quarter_segment_and_rep(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            write_csv(f, [won_deal(1, rep="Ana", close_date="2026-02-10", quantity=10, net_price=1200),
                          won_deal(2, rep="Ana", close_date="2026-03-10", quantity=1, net_price=600),
                          won_deal(3, rep="Bo", segment="Enterprise", close_date="2026-05-10", quantity=10,
                                   net_price=900)])
            p, out = run(d, f)
            self.assertEqual(p.returncode, 0, p.stdout)
            with open(os.path.join(out, "realization.csv"), newline="") as fh:
                rows = {(r["dimension"], r["group"]): r for r in csv.DictReader(fh)}
            # 12,600 net on 13,200 list: weighted by value, not the 75% average of the two deals
            self.assertEqual(rows[("quarter", "2026-Q1")]["realization_pct"], "95.5")
            self.assertEqual(rows[("quarter", "2026-Q1")]["deals"], "2")
            self.assertEqual(rows[("quarter", "2026-Q2")]["realization_pct"], "75.0")
            self.assertEqual(rows[("rep", "Ana")]["list_value"], "13200.0")
            self.assertEqual(rows[("segment", "Enterprise")]["net_value"], "9000.0")
            s = summary(out)
            overall = rows[("all", "all won deals")]
            self.assertAlmostEqual(float(overall["realization_pct"]), 100 - s["discounts"]["weighted_discount"], places=0)
            self.assertIn("## Price realization", report(out))
            self.assertEqual(s["realization"]["overall_pct"], float(overall["realization_pct"]))

    def test_fiscal_quarter_labels(self):
        self.assertEqual(m.quarter_label(D(2026, 3, 10), 1), "2026-Q1")
        self.assertEqual(m.quarter_label(D(2026, 1, 10), 2), "FY2026-Q4")
        self.assertEqual(m.quarter_label(D(2026, 2, 10), 2), "FY2027-Q1")


class FormulaSafety(unittest.TestCase):
    def test_cell_rule(self):
        self.assertEqual(m.csv_safe('=HYPERLINK("x")'), '\'=HYPERLINK("x")')
        for v in ("+cmd", "-cmd", "@SUM(A1)", "\tx", "\rx"):
            self.assertEqual(m.csv_safe(v), "'" + v)
        for v in (-12.5, 3, "-12.5", "+4", "-1,200.50", "-5%", "Acme", ""):
            self.assertEqual(m.csv_safe(v), v)

    def test_written_csvs_neutralise_formulas_and_keep_negative_numbers(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "d.csv")
            write_csv(f, [won_deal(1, account='=HYPERLINK("x")', rep="@rep", net_price=1320, discount_pct=-10,
                                   contract_start="2026-01-01")])
            inv = os.path.join(d, "i.csv")
            write_csv(inv, [{"deal_id": "D1", "period_start": "2026-01-01", "amount": 30000}])
            p, out = run(d, f, invoices=inv)
            self.assertEqual(p.returncode, 0, p.stdout)

            def rows(name):
                with open(os.path.join(out, name), newline="") as fh:
                    return list(csv.DictReader(fh))
            chk = rows("deal_checks.csv")[0]
            self.assertEqual(chk["account"], '\'=HYPERLINK("x")')
            self.assertEqual(chk["rep"], "'@rep")
            self.assertEqual(chk["discount_pct"], "-10.0")
            self.assertEqual(rows("reconciliation_exceptions.csv")[0]["account"], '\'=HYPERLINK("x")')
            self.assertIn("'@rep", [r["group"] for r in rows("realization.csv")])


class ReviewFixes(unittest.TestCase):
    """Repros from an independent review of the reconciliation additions."""
    def won(self, book=BOOK, **kw):
        base = {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1200", "net_price": "1200",
                "discount_pct": "0", "status": "won", "contract_start": "2026-01-01", "term_months": "12",
                "payment_terms": "monthly"}
        base.update(kw)
        return m.build_deals([base], book, POLICY)["D1"]

    def monthly(self, months=10, amount=1000, prefix="I", start=1, **kw):
        out = []
        for mo in range(start, start + months):
            ps = D(2026, mo, 1)
            out.append(dict({"invoice_id": f"{prefix}{mo:02d}", "deal_id": "D1", "period_start": ps.isoformat(),
                             "period_end": (m.add_months(ps, 1) - dt.timedelta(days=1)).isoformat(),
                             "amount": str(amount)}, **kw))
        return out

    def test_upsell_billed_on_separate_invoices_is_not_double_billing(self):
        d = self.won()
        amend = [{"deal_id": "D1", "effective_date": "2026-07-01", "annual_change": "12000"}]
        invs = self.monthly() + self.monthly(4, prefix="U", start=7)
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 10, 31), amend), [])
        # without the amendment the same invoices are double billing
        self.assertIn("possible double billing", [e["check"] for e in m.reconcile([d], invs, POLICY, D(2026, 10, 31))])

    def test_recurring_words_win_over_one_time_words(self):
        for v in ("Subscription incl. setup", "Recurring (setup fee waived)",
                  "Professional services retainer - monthly", "per month setup"):
            self.assertEqual(m.charge_kind(v), "recurring", v)
        for v in ("Services", "Professional services", "Advance"):
            self.assertIsNone(m.charge_kind(v), v)
        self.assertEqual(m.charge_kind("One-time setup"), "one_time")
        d = self.won(book=[{"product": "Seat", "unit": "site/year", "list_price": "1200"}])
        invs = self.monthly(charge_type="Subscription incl. setup")
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 10, 31)), [])

    def test_unit_with_other_words_is_assumed_recurring(self):
        book = [{"product": "Seat", "unit": "per site (setup included)", "list_price": "1200"}]
        notes = {}
        d = m.build_deals([{"deal_id": "D1", "product": "Seat", "quantity": "10", "net_price": "1200",
                            "status": "won", "contract_start": "2026-01-01", "term_months": "12",
                            "payment_terms": "monthly"}], book, POLICY, notes)["D1"]
        self.assertEqual(d["one_time"], 0)
        self.assertEqual(notes["assumed_recurring"], ["Seat (per site (setup included))"])
        ex = m.reconcile([d], self.monthly(2), POLICY, D(2026, 10, 31))
        self.assertEqual([e["check"] for e in ex], ["year 1 underbilled"])
        for unit in ("project", "setup fee", "one-time", "implementation project"):
            self.assertTrue(m.is_one_time(None, unit, POLICY), unit)

    def test_credit_note_without_a_period_cancels_a_recent_duplicate(self):
        d = self.won()
        invs = self.monthly() + [dict(self.monthly(1)[0], invoice_id="I01R"),
                                 {"invoice_id": "CN1", "deal_id": "D1", "invoice_date": "2026-02-05", "amount": "1000",
                                  "invoice_type": "credit note"}]
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 10, 31)), [])

    def test_credit_and_refund_match_whole_type_values_only(self):
        d = self.won()
        invs = self.monthly()
        invs[2]["invoice_type"] = "Credit card payment"
        invs[3]["invoice_type"] = "Non-refundable deposit"
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 10, 31)), [])
        for v in ("credit_note", "Credit Note", "credit memo", "Refund", "CN"):
            self.assertTrue(m.is_credit(v), v)

    def test_single_annual_amount_without_period_end_is_annual_prepay(self):
        d = self.won()
        invs = [{"invoice_id": "P1", "deal_id": "D1", "period_start": "2026-01-01", "amount": "12000"}]
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 10, 31)), [])


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "deals.csv")), "sample data not generated")
class AmendmentsAndHoles(unittest.TestCase):
    """An amendment billed alongside the base, a skipped period mid-year, a duplicated top-up invoice."""
    def won(self, **kw):
        base = {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "net_price": "1000",
                "discount_pct": "0", "status": "won", "contract_start": "2024-01-01", "term_months": "36"}
        base.update(kw)
        return m.build_deals([base], BOOK, POLICY)["D1"]

    def inv(self, *rows):
        return [{"deal_id": "D1", "invoice_id": f"I{i}", "period_start": p, "period_end": e, "amount": str(a)}
                for i, (p, e, a) in enumerate(rows)]

    def test_missing_uplift_with_amendment_in_the_year(self):
        d = self.won(uplift_pct="5")
        amend = [{"deal_id": "D1", "effective_date": "2025-07-01", "annual_change": "2000"}]
        invs = self.inv(("2024-01-01", "2024-12-31", 10000), ("2025-01-01", "2025-12-31", 10000),
                        ("2025-07-01", "2025-12-31", 1008.22))
        ex = m.reconcile([d], invs, POLICY, D(2026, 1, 15), amend)
        self.assertEqual([e["check"] for e in ex], ["uplift not applied"])
        self.assertAlmostEqual(ex[0]["amount_at_stake"], 500, delta=5)

    def test_missing_uplift_with_amendment_from_year_one(self):
        d = self.won(uplift_pct="5")
        amend = [{"deal_id": "D1", "effective_date": "2024-07-01", "annual_change": "2000"}]
        invs = self.inv(("2024-01-01", "2024-12-31", 10000), ("2024-07-01", "2024-12-31", 1005.48),
                        ("2025-01-01", "2025-12-31", 12000))
        ex = m.reconcile([d], invs, POLICY, D(2026, 1, 15), amend)
        self.assertEqual([e["check"] for e in ex], ["uplift not applied"])

    def test_uplift_applied_with_amendment_is_clean(self):
        d = self.won(uplift_pct="5")
        amend = [{"deal_id": "D1", "effective_date": "2024-07-01", "annual_change": "2000"}]
        invs = self.inv(("2024-01-01", "2024-12-31", 10000), ("2024-07-01", "2024-12-31", 1005.48),
                        ("2025-01-01", "2025-12-31", 12500))
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 1, 15), amend), [])

    def quarters(self, starts, amount=2500):
        rows = []
        for s in starts:
            ps = dt.date.fromisoformat(s)
            rows.append((s, (m.add_months(ps, 3) - dt.timedelta(days=1)).isoformat(), amount))
        return self.inv(*rows)

    def test_skipped_quarter_in_the_year_in_progress(self):
        d = self.won(contract_start="2025-04-01", term_months="24", payment_terms="quarterly")
        invs = self.quarters(["2025-04-01", "2025-07-01", "2025-10-01", "2026-01-01", "2026-04-01", "2026-10-01"])
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30))
        self.assertEqual([(e["check"], e["label"]) for e in ex], [("year 2 underbilled", "possible leakage")])
        self.assertAlmostEqual(ex[0]["amount_at_stake"], 2500, delta=30)
        self.assertIn("2026-07-01", ex[0]["detail"])

    def test_quarters_up_to_date_are_clean(self):
        d = self.won(contract_start="2025-04-01", term_months="24", payment_terms="quarterly")
        invs = self.quarters(["2025-04-01", "2025-07-01", "2025-10-01", "2026-01-01", "2026-04-01", "2026-07-01",
                              "2026-10-01"])
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30)), [])

    def test_duplicated_amendment_top_up_is_double_billing(self):
        d = self.won(contract_start="2025-12-01", term_months="12")
        amend = [{"deal_id": "D1", "effective_date": "2026-08-01", "annual_change": "3000"}]
        invs = self.inv(("2025-12-01", "2026-11-30", 10000), ("2026-08-01", "2026-11-30", 1000),
                        ("2026-08-01", "2026-11-30", 1000))
        ex = m.reconcile([d], invs, POLICY, D(2026, 11, 30), amend)
        self.assertEqual([e["check"] for e in ex], ["possible double billing"])
        self.assertIn("I2", ex[0]["detail"])

    def test_amendment_note_uses_the_deal_currency(self):
        d = self.won(contract_start="2025-01-01", term_months="24")
        amend = [{"deal_id": "D1", "effective_date": "2025-07-01", "annual_change": "3000", "currency": "EUR"}]
        invs = [{"deal_id": "D1", "period_start": "2025-01-01", "period_end": "2025-12-31", "amount": "10000",
                 "currency": "EUR"}]
        ex = m.reconcile([d], invs, POLICY, D(2026, 1, 20), amend, run_currencies=("EUR",))
        self.assertIn("amendment of EUR 3,000", ex[0]["detail"])
        self.assertNotIn("$", ex[0]["detail"])

    def months(self, nums, amount=1000, year=2026):
        rows = []
        for n in nums:
            ps = D(year, n, 1)
            rows.append((ps.isoformat(), (m.add_months(ps, 1) - dt.timedelta(days=1)).isoformat(), amount))
        return self.inv(*rows)

    def test_skipped_thirty_day_month_under_monthly_billing(self):
        d = self.won(contract_start="2026-01-01", term_months="12", quantity="12", payment_terms="monthly")
        invs = self.months([1, 2, 3, 4, 5, 7, 8, 9, 10])
        ex = m.reconcile([d], invs, POLICY, D(2026, 10, 31))
        self.assertEqual([e["check"] for e in ex], ["year 1 underbilled"])
        self.assertIn("2026-06-01 to 2026-06-30", ex[0]["detail"])

    def test_free_months_taken_mid_year_are_clean(self):
        d = self.won(contract_start="2026-01-01", term_months="12", quantity="12", payment_terms="monthly",
                     nonstandard_terms="free_months:2")
        invs = self.months([1, 2, 3, 6, 7, 8, 9, 10])
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 10, 31)), [])

    def test_single_amendment_top_up_is_clean(self):
        d = self.won(contract_start="2025-12-01", term_months="12")
        amend = [{"deal_id": "D1", "effective_date": "2026-08-01", "annual_change": "3000"}]
        invs = self.inv(("2025-12-01", "2026-11-30", 10000), ("2026-08-01", "2026-11-30", 1000))
        self.assertEqual(m.reconcile([d], invs, POLICY, D(2026, 11, 30), amend), [])


class ExpansionsBilledOnParent(unittest.TestCase):
    """An amendment naming the deal that sold it (source_deal_id): that deal is billed on the parent."""
    def deals(self, parent_start="2024-01-01", exp_start="2024-06-20"):
        rows = [{"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "net_price": "1000",
                 "discount_pct": "0", "status": "won", "contract_start": parent_start, "term_months": "36"},
                {"deal_id": "E1", "product": "Seat", "quantity": "6", "list_price": "1000", "net_price": "1000",
                 "discount_pct": "0", "status": "won", "contract_start": exp_start, "term_months": "12"}]
        return list(m.build_deals(rows, BOOK, POLICY).values())

    def inv(self, *rows):
        return [{"deal_id": "D1", "invoice_id": f"I{i}", "period_start": p, "period_end": e, "amount": str(a)}
                for i, (p, e, a) in enumerate(rows)]

    def amend(self, eff="2024-07-01", source="E1"):
        return [{"deal_id": "D1", "effective_date": eff, "annual_change": "6000", "source_deal_id": source}]

    def test_expansion_billed_through_the_parent_is_clean(self):
        invs = self.inv(("2024-01-01", "2024-12-31", 10000), ("2024-07-01", "2024-12-31", 3016.39),
                        ("2025-01-01", "2025-12-31", 16000))
        self.assertEqual(m.reconcile(self.deals(), invs, POLICY, D(2025, 3, 1), self.amend()), [])

    def test_missing_top_up_shows_on_the_expansion(self):
        invs = self.inv(("2024-01-01", "2024-12-31", 10000), ("2025-01-01", "2025-12-31", 16000))
        stats = {}
        ex = m.reconcile(self.deals(), invs, POLICY, D(2025, 3, 1), self.amend(), stats)
        self.assertEqual([(e["deal_id"], e["check"], e["label"]) for e in ex],
                         [("E1", "amendment not invoiced", "possible leakage")])
        self.assertAlmostEqual(ex[0]["amount_at_stake"], 3000, delta=5)   # six months of 6000 a year
        self.assertIn("D1", ex[0]["detail"])
        self.assertEqual(stats["billed_on_parent"], 1)

    def test_missing_top_up_at_the_parent_start(self):
        deals = self.deals(parent_start="2025-01-01", exp_start="2024-12-10")
        invs = self.inv(("2025-01-01", "2025-12-31", 10000))
        ex = m.reconcile(deals, invs, POLICY, D(2025, 6, 1), self.amend(eff="2025-01-01"))
        self.assertEqual([(e["deal_id"], e["check"]) for e in ex], [("E1", "amendment not invoiced")])

    def test_missing_uplift_on_the_parent_is_not_put_on_the_expansion(self):
        deals = self.deals()
        deals[0]["uplift_pct"] = "5"
        invs = self.inv(("2024-01-01", "2024-12-31", 10000), ("2024-07-01", "2024-12-31", 3016.39),
                        ("2025-01-01", "2025-12-31", 16000))
        ex = m.reconcile(deals, invs, POLICY, D(2026, 1, 15), self.amend())
        self.assertEqual([(e["deal_id"], e["check"]) for e in ex], [("D1", "uplift not applied")])

    def test_without_the_column_nothing_changes(self):
        invs = self.inv(("2024-01-01", "2024-12-31", 10000), ("2025-01-01", "2025-12-31", 16000))
        ex = m.reconcile(self.deals(), invs, POLICY, D(2025, 3, 1), self.amend(source=""))
        self.assertEqual(sorted((e["deal_id"], e["check"]) for e in ex),
                         [("D1", "year 1 underbilled"), ("E1", "no invoice")])

    def test_quarters_of_different_length_bill_the_same_rate(self):
        # 90-, 91- and 92-day quarters bill the same; a one-month top-up of 6000 a year is 500
        deals = self.deals(parent_start="2025-01-01", exp_start="2025-02-10")
        invs = self.inv(("2025-01-01", "2025-03-31", 2500), ("2025-03-01", "2025-03-31", 500),
                        ("2025-04-01", "2025-06-30", 4000), ("2025-07-01", "2025-09-30", 4000))
        self.assertEqual(m.reconcile(deals, invs, POLICY, D(2025, 8, 1), self.amend(eff="2025-03-01")), [])
        self.assertAlmostEqual(m.month_span(D(2025, 2, 1), D(2025, 3, 1)), 1.0)
        self.assertAlmostEqual(m.month_span(D(2025, 1, 1), D(2025, 4, 1)), 3.0)
        self.assertAlmostEqual(m.month_span(D(2025, 6, 1), D(2025, 6, 16)), 0.5)

    def test_source_column_aliases(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "a.csv")
            with open(p, "w") as fh:
                fh.write("deal_id,effective_date,annual_change,expansion_deal_id\nD1,2024-07-01,6000,E1\n")
            rows, cols = m.read_table(p, "amendments")
            self.assertEqual(rows[0]["source_deal_id"], "E1")
            self.assertIn("source_deal_id", cols)


class OneTimeFeesAreNotAnnualValue(unittest.TestCase):
    """Round 2: a one-time fee (implementation, setup) was still counted in net_annual, the deal's annual recurring
    value. Wiki metrics/bookings-billings-revenue.md and net-revenue-retention.md: one-time fees are not recurring
    revenue; they are kept apart and reported on their own."""

    def run_deal(self, fee_line, book_rows):
        with tempfile.TemporaryDirectory() as d:
            f, b = os.path.join(d, "d.csv"), os.path.join(d, "b.csv")
            write_csv(b, book_rows)
            base = {"deal_id": "D1", "status": "won", "close_date": "2026-03-01", "contract_start": "2026-03-01",
                    "term_months": 12, "payment_terms": "annual_upfront"}
            write_csv(f, [dict(base, product="Seat", quantity=10, list_price=1000, net_price=1000),
                          dict(base, quantity=1, list_price=5000, net_price=5000, **fee_line)])
            p, out = run(d, f, book=b)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(out, "deal_checks.csv"), newline="") as fh:
                row = next(csv.DictReader(fh))
            with open(os.path.join(out, "realization.csv"), newline="") as fh:
                real = next(csv.DictReader(fh))
            return row, real, summary(out), report(out)

    SEAT = {"product": "Seat", "unit": "seat/year", "list_price": 1000}

    def check(self, row, real):
        self.assertEqual(float(row["net_annual"]), 10000.0)       # the seats only
        self.assertEqual(float(row["list_annual"]), 10000.0)
        self.assertEqual(float(row["one_time_fees"]), 5000.0)     # reported on its own
        self.assertEqual((float(real["list_value"]), float(real["net_value"])), (15000.0, 15000.0))   # whole deal

    def test_charge_type_one_time_on_the_line(self):
        row, real, s, rep = self.run_deal({"product": "Implementation", "charge_type": "One-time"},
                                          [self.SEAT, {"product": "Implementation", "list_price": 5000}])
        self.check(row, real)
        self.assertEqual(s["one_time_fees"]["total"], 5000.0)
        self.assertIn("keeps them out of the contract years and the annual recurring value", rep)

    def test_one_time_unit_in_the_price_book(self):
        row, real, _, _ = self.run_deal({"product": "Setup"},
                                        [self.SEAT, {"product": "Setup", "unit": "one-time", "list_price": 5000}])
        self.check(row, real)

    def test_implementation_named_product_with_no_unit_or_charge_type(self):
        row, real, _, _ = self.run_deal({"product": "Implementation"},
                                        [self.SEAT, {"product": "Implementation", "list_price": 5000}])
        self.check(row, real)

    def test_implementation_with_a_unit_that_names_no_period(self):
        for unit in ("flat", "each", "fee"):
            with self.subTest(unit=unit):
                row, real, _, _ = self.run_deal({"product": "Implementation"},
                                                [self.SEAT, {"product": "Implementation", "unit": unit, "list_price": 5000}])
                self.check(row, real)

    def test_unit_on_the_deal_line_and_a_line_missing_from_the_book(self):
        row, _, _, _ = self.run_deal({"product": "Kickoff package", "unit": "one-time"}, [self.SEAT, {"product": "Kickoff package", "list_price": 5000}])
        self.assertEqual((float(row["net_annual"]), float(row["one_time_fees"])), (10000.0, 5000.0))
        row, _, _, _ = self.run_deal({"product": "Data migration", "charge_type": "One-time"}, [self.SEAT])   # custom line
        self.assertEqual((float(row["net_annual"]), float(row["one_time_fees"])), (10000.0, 5000.0))

    def test_charge_type_that_names_implementation(self):
        row, real, _, _ = self.run_deal({"product": "Onboarding package", "charge_type": "Implementation"},
                                        [self.SEAT, {"product": "Onboarding package", "list_price": 5000}])
        self.check(row, real)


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
            self.assertIn("deals, close dates ", text)
            self.assertNotIn("deals, closed 20", text)                # open deals have a planned date, not a closed one
            for needle in ("[pack default]", "## Data check", "Week of quarter", "By product"):
                self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
