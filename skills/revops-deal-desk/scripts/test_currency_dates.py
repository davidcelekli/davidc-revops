#!/usr/bin/env python3
"""Amounts written with currency symbols, codes and either separator convention; date order decided per file.
Run: python3 -m unittest test_currency_dates.py (from this folder)."""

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

D = dt.date


def write_csv(path, rows):
    head = []
    for r in rows:
        head += [k for k in r if k not in head]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, head)
        w.writeheader()
        w.writerows(rows)
    return path


def cli(d, deals, book, invoices=None, policy=None, as_of="2026-11-30", extra=()):
    out = os.path.join(d, "out")
    cmd = [sys.executable, os.path.join(HERE, "deal_check.py"), "--deals", deals, "--price-book", book, "--out", out]
    for flag, v in (("--invoices", invoices), ("--policy", policy), ("--as-of", as_of)):
        if v:
            cmd += [flag, v]
    p = subprocess.run(cmd + list(extra), capture_output=True, text=True)
    return p, out


def load(out, name):
    path = os.path.join(out, name)
    if name.endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh)) if name.endswith(".csv") else fh.read()


def line(did="D1", **kw):
    r = {"deal_id": did, "status": "won", "close_date": "2026-03-01", "product": "Seat", "quantity": "10",
         "list_price": "1000", "net_price": "800", "discount_pct": "20", "term_months": "12",
         "payment_terms": "annual_upfront", "contract_start": "2026-03-01", "approver_role": "Manager",
         "discount_reason": "volume"}
    r.update(kw)
    return r


class MoneyCells(unittest.TestCase):
    def test_symbols_codes_and_signs(self):
        cases = {"CA$ 12,000": (12000, "CAD"), "¥1,200,000": (1200000, "JPY"), "£9,500.00": (9500, "GBP"),
                 "12 000 EUR": (12000, "EUR"), "USD 5,000": (5000, "USD"), "(1,200)": (-1200, None),
                 "-$1,200": (-1200, "USD"), "$1,200.50": (1200.5, "USD"), "CHF 9500": (9500, "CHF"),
                 "1500": (1500, None), "€-250": (-250, "EUR")}
        for cell, (value, cur) in cases.items():
            got = m.convert_money([{"amount": cell}], "invoices", ["amount"], {})[0]
            self.assertEqual((got["amount"], got["_cur"].get("amount")), (value, cur), cell)

    def test_separator_convention_is_decided_per_column(self):
        rows = [{"amount": v} for v in ("€8.400,50", "€1.200", "€950")]
        m.convert_money(rows, "invoices", ["amount"], {})
        self.assertEqual([r["amount"] for r in rows], [8400.5, 1200, 950])
        rows = [{"amount": v} for v in ("1,200", "2,500")]
        m.convert_money(rows, "invoices", ["amount"], {})
        self.assertEqual([r["amount"] for r in rows], [1200, 2500])

    def test_column_with_both_conventions_reads_each_value_by_its_own(self):
        notes = {}
        rows = [{"amount": v} for v in ("1,234.56", "1.234,56", "1,200")]
        m.convert_money(rows, "invoices", ["amount"], notes)
        self.assertEqual([r["amount"] for r in rows], [1234.56, 1234.56, None])
        self.assertEqual(notes["mixed_separators"], ["invoices.amount"])

    def test_three_decimals_that_cannot_be_thousands_are_read(self):
        rows = m.convert_money([{"amount": "0.125"}, {"amount": "12345.678"}, {"amount": "0,125"}], "book",
                               ["amount"], {})
        self.assertEqual([r["amount"] for r in rows], [0.125, 12345.678, 0.125])

    def test_ambiguous_dot_is_flagged_not_guessed(self):
        notes = {}
        rows = m.convert_money([{"amount": "1.200"}, {"amount": "500"}], "invoices", ["amount"], notes)
        self.assertIsNone(rows[0]["amount"])
        self.assertEqual(rows[1]["amount"], 500)
        self.assertEqual(notes["ambiguous_amounts"], {"invoices.amount": 1})


class CurrencyRuns(unittest.TestCase):
    def test_european_amounts_in_euro_are_priced(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(list_price="€1.000,00", net_price="€750,00",
                                                               discount_pct="25", approver_role="VP Sales")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "unit": "seat/year", "list_price": "€1.000,00"}])
            p, out = cli(d, deals, book)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            row = load(out, "deal_checks.csv")[0]
            self.assertEqual((float(row["net_annual"]), float(row["discount_pct"])), (7500.0, 25.0))
            self.assertEqual(row["currency"], "EUR")
            self.assertEqual(list(row)[:13], ["deal_id", "account", "rep", "close_date", "list_annual", "net_annual",
                                              "discount_pct", "term_months", "required_approver", "recorded_approver",
                                              "discount_reason", "worst_severity", "issues"])

    def test_comma_decimal_file_reads_discounts_the_same_way(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(list_price="€1.000,00", net_price="€875,00",
                                                               discount_pct="12,5")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "€1.000,00"}])
            p, out = cli(d, deals, book)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            row = load(out, "deal_checks.csv")[0]
            self.assertEqual(float(row["discount_pct"]), 12.5)
            self.assertNotIn("doesn't match", row["issues"])

    def test_single_currency_totals_show_that_currency(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(list_price="€1000", net_price="€1000", discount_pct="0",
                                                               contract_start="2025-01-01", term_months="24")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "€1000"}])
            inv = write_csv(os.path.join(d, "i.csv"), [{"invoice_id": "I1", "deal_id": "D1", "period_start": "2025-01-01",
                                                          "period_end": "2025-12-31", "amount": "€10.000,00"}])
            p, out = cli(d, deals, book, invoices=inv)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            text = load(out, "report.md")
            self.assertIn("Possible leakage: **EUR 10,000**", text)
            self.assertNotIn("$", text.split("## Booked vs billed")[1].split("## Recommendation")[0])

    def test_price_book_in_another_currency_is_not_assessed(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(list_price="£1,000", net_price="£800")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "$1,300"}])
            p, out = cli(d, deals, book)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            row = load(out, "deal_checks.csv")[0]
            self.assertIn("not assessed: currency mismatch", row["issues"])
            self.assertNotIn("price book says", row["issues"])
            self.assertEqual(float(row["discount_pct"]), 20.0)

    def test_invoice_in_another_currency_is_not_reconciled(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(list_price="€1000", net_price="€800", contract_start="2025-01-01")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "€1000"}])
            inv = write_csv(os.path.join(d, "i.csv"), [{"invoice_id": "I1", "deal_id": "D1", "period_start": "2025-01-01",
                                                          "amount": "£7,000"}])
            p, out = cli(d, deals, book, invoices=inv)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(load(out, "reconciliation_exceptions.csv"), [])
            s = load(out, "deal_desk_summary.json")
            self.assertEqual(s["reconciliation"]["not_assessed"], {"currency mismatch": ["D1"]})
            self.assertIn("not assessed: currency mismatch", load(out, "report.md"))

    def test_symbol_invoices_against_plain_deals_reconcile(self):
        # bench repro: invoice amounts like "CA$48,000.00" read as missing, so every year looked unbilled
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(net_price="1000", discount_pct="0", contract_start="2025-01-01",
                                                               term_months="24")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "1000"}])
            inv = write_csv(os.path.join(d, "i.csv"), [
                {"invoice_id": "I1", "deal_id": "D1", "period_start": "2025-01-01", "period_end": "2025-12-31",
                 "amount": "CA$10,000.00"},
                {"invoice_id": "I2", "deal_id": "D1", "period_start": "2026-01-01", "period_end": "2026-12-31",
                 "amount": "CA$10,000.00"}])
            p, out = cli(d, deals, book, invoices=inv)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(load(out, "reconciliation_exceptions.csv"), [])

    def test_unreadable_invoice_amount_is_not_leakage(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(net_price="1000", discount_pct="0", contract_start="2025-01-01")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "1000"}])
            inv = write_csv(os.path.join(d, "i.csv"), [{"invoice_id": "I1", "deal_id": "D1", "period_start": "2025-01-01",
                                                          "amount": "10.000"}])
            p, out = cli(d, deals, book, invoices=inv)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(load(out, "reconciliation_exceptions.csv"), [])
            s = load(out, "deal_desk_summary.json")
            self.assertEqual(s["reconciliation"]["not_assessed"], {"unreadable amount": ["D1"]})
            self.assertEqual(s["data_notes"]["ambiguous_amounts"], {"invoices.amount": 1})

    def billed(self, d, deals, invoices):
        deals = write_csv(os.path.join(d, "d.csv"), deals)
        book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "1000"}])
        inv = write_csv(os.path.join(d, "i.csv"), [
            {"invoice_id": f"I{i}", "deal_id": did, "period_start": ps, "period_end": pe, "amount": amt}
            for i, (did, ps, pe, amt) in enumerate(invoices)])
        p, out = cli(d, deals, book, invoices=inv)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return load(out, "deal_desk_summary.json"), load(out, "reconciliation_exceptions.csv"), load(out, "report.md")

    def test_two_currencies_one_short_still_gives_per_currency_totals(self):
        y1, y2 = ("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-12-31")
        base = dict(net_price="1000", discount_pct="0", contract_start="2025-01-01", term_months="24")
        with tempfile.TemporaryDirectory() as d:
            s, ex, _ = self.billed(d, [line("D1", list_price="€1000", **base), line("D2", list_price="$1,000", **base)],
                                   [("D1", *y1, "€10000"), ("D2", *y1, "$10,000"), ("D2", *y2, "$10,000")])
            r = s["reconciliation"]
            self.assertIsNone(r["possible_leakage"])
            self.assertEqual(r["by_currency"]["possible_leakage"], {"EUR": 10000.0})

    def test_deals_without_a_currency_are_unstated_everywhere_with_no_symbol(self):
        y1 = ("2025-01-01", "2025-12-31")
        base = dict(net_price="1000", discount_pct="0", contract_start="2025-01-01", term_months="24")
        with tempfile.TemporaryDirectory() as d:
            s, ex, text = self.billed(d, [line("D1", list_price="€1000", **base), line("D2", list_price="$1,000", **base),
                                          line("D3", list_price="1000", **base)],
                                      [("D1", *y1, "€10000"), ("D2", *y1, "$10,000"), ("D3", *y1, "10000")])
            r = s["reconciliation"]["by_currency"]["possible_leakage"]
            self.assertEqual(r, {"EUR": 10000.0, "USD": 10000.0, "unstated": 10000.0})
            self.assertIn("unstated", s["realization"]["by_currency"])
            d3 = [e for e in ex if e["deal_id"] == "D3"]
            self.assertEqual([e["currency"] for e in d3], ["unstated"])
            self.assertNotIn("$", d3[0]["detail"])
            self.assertIn("- D3 (): year 2 not invoiced, possible leakage, 10,000.", text)

    def mixed(self, d, policy=None):
        deals = write_csv(os.path.join(d, "d.csv"), [
            line("D1", list_price="€1000", net_price="€800", product="Seat"),
            line("D2", list_price="$2,000", net_price="$1,000", discount_pct="50", product="Pro", approver_role="CFO")])
        book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "€1000"},
                                                    {"product": "Pro", "list_price": "$2,000"}])
        return cli(d, deals, book, policy=policy)

    def test_two_currencies_are_never_added(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = self.mixed(d)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            s = load(out, "deal_desk_summary.json")
            self.assertIsNone(s["discounts"]["weighted_discount"])
            self.assertEqual(s["discounts"]["weighted_discount_by_currency"], {"EUR": 20.0, "USD": 50.0})
            self.assertIsNone(s["realization"]["overall_pct"])
            alls = {r["currency"]: r["realization_pct"] for r in load(out, "realization.csv") if r["dimension"] == "all"}
            self.assertEqual(alls, {"EUR": "80.0", "USD": "50.0"})
            self.assertIn("currency mismatch", load(out, "report.md"))

    def test_fx_rates_convert_and_are_stated(self):
        with tempfile.TemporaryDirectory() as d:
            pol = os.path.join(d, "p.json")
            with open(pol, "w") as fh:
                json.dump({"fx_rates": {"USD": 1, "EUR": 1.5}}, fh)
            p, out = self.mixed(d, pol)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            s = load(out, "deal_desk_summary.json")
            # EUR deal: list 15,000 net 12,000 USD; USD deal: list 20,000 net 10,000 -> 1 - 22/35
            self.assertEqual(s["discounts"]["weighted_discount"], 37.1)
            rows = {r["deal_id"]: r for r in load(out, "deal_checks.csv")}
            self.assertEqual((rows["D1"]["currency"], rows["D1"]["source_currency"]), ("USD", "EUR"))
            self.assertIn("EUR 1.5", load(out, "report.md"))

    def test_fx_rates_missing_a_currency_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            pol = os.path.join(d, "p.json")
            with open(pol, "w") as fh:
                json.dump({"fx_rates": {"USD": 1}}, fh)
            p, _ = self.mixed(d, pol)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn("EUR", json.loads(p.stdout)["error"])


class DateOrderPerFile(unittest.TestCase):
    def test_one_column_shows_the_order_for_the_whole_file(self):
        rows = [{"close_date": "05/03/2026", "contract_start": "25/03/2026"}]
        notes = {"parse_failures": {}, "date_orders": {}}
        m.convert_file_dates(rows, "deals", ["close_date", "contract_start"], notes)
        self.assertEqual(rows[0]["close_date"], D(2026, 3, 5))
        self.assertEqual(notes["date_order"]["deals"], "day first")

    def test_contradictory_columns_are_refused_naming_them(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [
                line(close_date="25/03/2026", contract_start="03/26/2026"), line(deal_id="D2", close_date="03/04/2026")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "1000"}])
            p, _ = cli(d, deals, book)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            err = json.loads(p.stdout)["error"]
            self.assertIn("deals: 1 date can only be day first and 1 only month first", err)
            self.assertIn('"date_order"', err)

    def test_config_and_flag_set_the_order(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(close_date="05/03/2026", contract_start="05/03/2026")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "1000"}])
            pol = os.path.join(d, "p.json")
            with open(pol, "w") as fh:
                json.dump({"date_order": "dmy"}, fh)
            p, out = cli(d, deals, book, policy=pol)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(load(out, "deal_checks.csv")[0]["close_date"], "2026-03-05")
            s = load(out, "deal_desk_summary.json")
            self.assertEqual(s["data_notes"]["date_order"]["deals"], "day first (set by date_order)")
            self.assertIn("Date order", load(out, "report.md"))
            p, out = cli(d, deals, book, policy=pol, extra=["--date-order", "mdy"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(load(out, "deal_checks.csv")[0]["close_date"], "2026-05-03")

    def test_bad_date_order_value_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line()])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "1000"}])
            pol = os.path.join(d, "p.json")
            with open(pol, "w") as fh:
                json.dump({"date_order": "ymd"}, fh)
            p, _ = cli(d, deals, book, policy=pol)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn("dmy, mdy or auto", json.loads(p.stdout)["error"])

    def test_no_evidence_is_reported_as_assumed(self):
        with tempfile.TemporaryDirectory() as d:
            deals = write_csv(os.path.join(d, "d.csv"), [line(close_date="05/03/2026", contract_start="05/03/2026")])
            book = write_csv(os.path.join(d, "b.csv"), [{"product": "Seat", "list_price": "1000"}])
            p, out = cli(d, deals, book)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("assumed", load(out, "deal_desk_summary.json")["data_notes"]["date_order"]["deals"])


if __name__ == "__main__":
    unittest.main()
