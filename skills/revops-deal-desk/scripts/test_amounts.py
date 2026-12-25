#!/usr/bin/env python3
"""Amount parsing is the same in every skill that reads money, and never guesses. Run: python3 -m unittest test_amounts.py
The table below is identical in revops-icp-scoring, revops-deal-desk and revops-pipeline-forecast."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_check as m  # noqa: E402

READ = [
    ("1,234.50", 1234.5), ("$1,234", 1234.0), ("USD 900", 900.0), ("900 USD", 900.0), ("€1000", 1000.0),
    ("-1200", -1200.0), ("-$500", -500.0), ("(1,200)", -1200.0), ("($1,200.50)", -1200.5), ("−50", -50.0),
    ("12%", 12.0), ("1e3", 1000.0), ("1.2E+06", 1200000.0), (" 42 ", 42.0), ("0", 0.0), ("1_000", 1000.0),
    ("1.125", 1.125), (".5", 0.5), ("£ 75", 75.0), (1500, 1500.0), (2.5, 2.5), ("1.200", 1.2),
    ("€0.005", 0.005), ("eur 12", 12.0), ("(0)", 0.0),
]
NOT_READ = [
    "", "   ", None, "n/a", "TBD", "1.234,50", "€1.200,50", "1,20", "1,2", "1 234", "1.200.000", "€1.200",
    "1.200 EUR", "1.5k", "2M", "--5", "(-5)", "1e999", "nan", "inf", True, "$", "(", "12,34,567",
    "£1.200", "CHF 1.200", "GBP 1.200", "€1.125", "981.54\n(approved by VP)", "Net 30", "Dec-25", "Jan 2026",
    "Qty 5",
]


class AmountParsing(unittest.TestCase):
    def test_reads_unambiguous_amounts(self):
        for text, want in READ:
            self.assertEqual(m.plain_number(text), want, repr(text))

    def test_ambiguous_or_broken_amounts_are_not_read(self):
        # '1.234,50' used to come back as 1.2345 and '1,2' as 12: a silent factor of 1,000 or 10.
        for text in NOT_READ:
            self.assertIsNone(m.plain_number(text), repr(text))

    def test_an_accounting_zero_is_not_negative(self):
        self.assertEqual(str(m.plain_number("(0)")), "0.0")


class UnreadAmountsAreReported(unittest.TestCase):
    def test_european_price_is_counted_not_misread(self):
        book = [{"product": "Seat", "list_price": "1000"}]
        line = {"deal_id": "D1", "product": "Seat", "quantity": "10", "list_price": "1000", "net_price": "1.234,50",
                "status": "won", "close_date": "2026-03-01", "contract_start": "2026-03-01", "term_months": "12",
                "payment_terms": "annual_upfront"}
        notes = {"parse_failures": {}, "date_orders": {}}
        d = m.build_deals([line], book, m.DEFAULT_POLICY, notes)["D1"]
        self.assertEqual(notes["parse_failures"].get("deals.net_price"), 1)
        # before the fix the net price read as 1.2345, a 99.9% discount that never happened
        self.assertLess(d["discount"], 50)

    def test_unread_invoice_amount_and_list_price_are_reported(self):
        """An invoice amount of '14.916,82' used to bill nothing and show up as possible leakage, and a
        '€1.200' list price made the product look absent from the price book, with no note either way.
        The amount columns now go through convert_money: '14.916,82' is read by its own separators and the
        column is named as mixed, and '€1.200' (thousands or decimals?) is left out and named."""
        import csv
        import subprocess
        import tempfile
        sample = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "sample-data")
        with tempfile.TemporaryDirectory() as tmp:
            def copy(name, edit):
                with open(os.path.join(sample, name), newline="") as fh:
                    rows = list(csv.DictReader(fh))
                edit(rows)
                with open(os.path.join(tmp, name), "w", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                    w.writeheader()
                    w.writerows(rows)
                return os.path.join(tmp, name)
            inv = copy("invoices.csv", lambda rows: rows[0].update(amount="14.916,82"))
            book = copy("price_book.csv", lambda rows: rows[0].update(list_price="€1.200"))
            p = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "deal_check.py"),
                                "--deals", os.path.join(sample, "deals.csv"), "--price-book", book, "--invoices", inv,
                                "--as-of", "2026-11-30", "--out", os.path.join(tmp, "out")], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(tmp, "out", "report.md")) as fh:
                report = fh.read()
            self.assertRegex(report, r"Columns using both 1,234\.56 and 1\.234,56: [^\n]*invoices\.amount")
            self.assertRegex(report, r"separator could be thousands or decimals[^\n]*book\.list_price 1")

class AnyCurrencyCode(unittest.TestCase):
    """Codes outside the listed set are read when written in capitals; capitalised non-currency words are not."""

    def test_unlisted_codes_in_capitals_are_read(self):
        for text, want in (("THB 1,200", 1200.0), ("1200 IDR", 1200.0), ("VND 50,000", 50000.0), ("usd 5", 5.0)):
            self.assertEqual(m.plain_number(text), want, repr(text))

    def test_words_that_are_not_currencies_are_not_read(self):
        for text in ("NET 30", "Net 30", "DUE 15", "thb 1,200", "ARR 1,200"):
            self.assertIsNone(m.plain_number(text), repr(text))


class LongQuantities(unittest.TestCase):
    def test_a_comma_decimal_quantity_keeps_every_digit(self):
        """1.234.567 units was rewritten as 1.23457e+06 and read back as 1,234,570."""
        rows = [{"quantity": q, "net_price": "1.100,25", "discount_pct": "12,5"} for q in ("1.234.567", "2.345.678,5", "12,5")]
        m.convert_decimals(rows, "deals", {})
        self.assertEqual([m.num(r["quantity"]) for r in rows], [1234567, 2345678.5, 12.5])
        self.assertEqual(rows[0]["discount_pct"], "12.5")


if __name__ == "__main__":
    unittest.main()
