#!/usr/bin/env python3
"""Amount parsing is the same in every skill that reads money, and never guesses. Run: python3 -m unittest test_amounts.py
The table below is identical in revops-icp-scoring, revops-deal-desk and revops-pipeline-forecast."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icp_score as m  # noqa: E402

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


class UnreadAmountsAreCounted(unittest.TestCase):
    def test_deal_size_and_arr_columns_are_checked(self):
        rows = [{"amount": "1.234,50", "potential_arr": "€1.200", "current_arr": "Net 30", "arr": "1000"}]
        fails = m.parse_failures(rows, "prospects")
        self.assertEqual(fails, {"prospects.amount": 1, "prospects.potential_arr": 1, "prospects.current_arr": 1})

class AnyCurrencyCode(unittest.TestCase):
    """Codes outside the listed set are read when written in capitals; capitalised non-currency words are not."""

    def test_unlisted_codes_in_capitals_are_read(self):
        for text, want in (("THB 1,200", 1200.0), ("1200 IDR", 1200.0), ("VND 50,000", 50000.0), ("usd 5", 5.0)):
            self.assertEqual(m.plain_number(text), want, repr(text))

    def test_words_that_are_not_currencies_are_not_read(self):
        for text in ("NET 30", "Net 30", "DUE 15", "thb 1,200", "ARR 1,200"):
            self.assertIsNone(m.plain_number(text), repr(text))


if __name__ == "__main__":
    unittest.main()
