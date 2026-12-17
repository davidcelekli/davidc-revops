#!/usr/bin/env python3
"""Tests for tables.py: reading CSV/XLSX and parsing numbers and dates the way the other skills do."""

import datetime as dt
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tables  # noqa: E402


class Numbers(unittest.TestCase):
    def test_plain_and_currency(self):
        cases = {"1234.5": 1234.5, "1,234.50": 1234.5, "$1,200": 1200.0, "USD 980": 980.0, "€ 45": 45.0,
                 "(1,500)": -1500.0, "-3.5": -3.5, "14.4%": 14.4, "  7 ": 7.0}
        for text, want in cases.items():
            self.assertEqual(tables.to_num(text), want, text)

    def test_ambiguous_is_not_guessed(self):
        for text in ("1.234,50", "1 200", "abc", "--"):
            self.assertIsNone(tables.to_num(text), text)

    def test_words_and_units_are_not_numbers(self):
        # anything outside currency, %, K/M/B, thousands commas and brackets is unreadable, not stripped
        for text in ("1.5 mil", "ABC123", "Feb 12", "12 abc", "10 pts", "12%%", "2 bn", "XYZ 5", "5 kg", "$$5", "1e5"):
            self.assertIsNone(tables.to_num(text), text)

    def test_suffixes_and_currency_codes(self):
        # K/M/B as the territories skill reads them; ISO codes as the data-audit skill strips them
        cases = {"12k": 12000.0, "3 k": 3000.0, "1.5M": 1500000.0, "$2.5m": 2500000.0, "2B": 2e9,
                 "EUR 1,200": 1200.0, "1200 gbp": 1200.0, "(2k)": -2000.0, "-$1,500": -1500.0, "£ 30": 30.0}
        for text, want in cases.items():
            self.assertEqual(tables.to_num(text), want, text)

    def test_prefixed_dollar_amounts(self):
        # A$, C$, US$ ... as non-US CRM exports write them; an unknown prefix stays unreadable
        cases = {"A$339,608.62": 339608.62, "AU$1,200": 1200.0, "C$5": 5.0, "CA$ 5": 5.0, "US$2.5M": 2.5e6,
                 "NZ$10": 10.0, "HK$10": 10.0, "S$10": 10.0, "SG$10": 10.0, "MX$10": 10.0, "R$10": 10.0,
                 "(A$1,500)": -1500.0, "-A$1,500": -1500.0, "A$-1,500": -1500.0, "a$7": 7.0}
        for text, want in cases.items():
            self.assertEqual(tables.to_num(text), want, text)
        for text in ("ZZ$5", "X$5", "A$$5", "5A$"):
            self.assertIsNone(tables.to_num(text), text)
        self.assertTrue(tables.mostly_numeric(["A$1,000", "A$2,500", ""]))

    def test_numeric_share(self):
        self.assertTrue(tables.mostly_numeric(["1", "2", "x", ""]))
        self.assertFalse(tables.mostly_numeric(["A1", "B2", "3", ""]))
        self.assertFalse(tables.mostly_numeric(["", ""]))

    def test_signed_percent_text(self):
        self.assertEqual(tables.to_num("+19%"), 19.0)
        self.assertEqual(tables.to_num("-11%"), -11.0)


class Dates(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(tables.to_date("2026-11-30"), dt.date(2026, 11, 30))
        self.assertEqual(tables.to_date("2026-11-30T10:00:00Z"), dt.date(2026, 11, 30))
        self.assertEqual(tables.to_date("11/30/2026"), dt.date(2026, 11, 30))
        self.assertEqual(tables.to_date("30/11/2026", day_first=True), dt.date(2026, 11, 30))
        self.assertEqual(tables.to_date("Mar 10, 2026"), dt.date(2026, 3, 10))
        self.assertIsNone(tables.to_date("2026-Q4"))

    def test_day_first_decided_per_file(self):
        self.assertTrue(tables.day_first(["05/12/2026", "25/12/2026"]))
        self.assertFalse(tables.day_first(["05/12/2026", "12/25/2026"]))

    def test_one_odd_value_does_not_flip_the_column(self):
        self.assertFalse(tables.day_first(["31/02/2026", "05/12/2026"]))          # impossible both ways: no evidence
        self.assertTrue(tables.day_first(["25/12/2026", "26/12/2026", "12/27/2026"]))
        self.assertFalse(tables.day_first(["25/12/2026", "12/26/2026", "12/27/2026"]))


class Reading(unittest.TestCase):
    def write(self, text, encoding="utf-8"):
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, "w", encoding=encoding, newline="") as fh:
            fh.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_bom_and_header_kept(self):
        path = self.write("﻿Rep,Amount\nR1,\"$1,000\"\n")
        t = tables.read_table(path)
        self.assertEqual(t["columns"], ["Rep", "Amount"])
        self.assertEqual(t["rows"][0]["Amount"], "$1,000")

    def test_cp1252_fallback(self):
        path = self.write("name,value\nCafé,1\n", encoding="cp1252")
        t = tables.read_table(path)
        self.assertEqual(t["rows"][0]["name"], "Café")
        self.assertEqual(t["encoding"], "cp1252")

    def test_find_column_loose(self):
        cols = ["Close Date", "Amount (USD)", "segment"]
        self.assertEqual(tables.find_column(cols, "close_date"), "Close Date")
        self.assertEqual(tables.find_column(cols, "Segment"), "segment")
        self.assertIsNone(tables.find_column(cols, "owner"))

    def test_missing_file_is_input_error(self):
        with self.assertRaises(tables.InputError):
            tables.read_table("/nonexistent/x.csv")

    def test_xlsx_if_available(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        fd, path = tempfile.mkstemp(suffix=".xlsx")
        os.close(fd)
        self.addCleanup(os.remove, path)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["quarter", "amount", "day"])
        ws.append(["2026-Q4", 1200.5, dt.datetime(2026, 11, 30)])
        wb.save(path)
        t = tables.read_table(path)
        self.assertEqual(t["rows"][0]["amount"], "1200.5")
        self.assertEqual(tables.to_date(t["rows"][0]["day"]), dt.date(2026, 11, 30))

    def xlsx(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        fd, path = tempfile.mkstemp(suffix=".xlsx")
        os.close(fd)
        self.addCleanup(os.remove, path)
        return openpyxl, path

    def test_xlsx_reads_the_first_sheet_not_the_active_one(self):
        openpyxl, path = self.xlsx()
        wb = openpyxl.Workbook()
        wb.active.append(["month", "amount"])
        wb.active.append(["2026-01", 5])
        wb.create_sheet("notes")
        wb.active = 1
        wb.save(path)
        self.assertEqual(tables.read_table(path)["columns"], ["month", "amount"])

    def test_xlsx_formula_without_a_saved_value_is_an_error(self):
        openpyxl, path = self.xlsx()
        wb = openpyxl.Workbook()
        wb.active.append(["a", "b"])
        wb.active.append([2, "=A2*2"])  # openpyxl writes no cached result
        wb.save(path)
        with self.assertRaises(tables.InputError) as cm:
            tables.read_table(path)
        self.assertIn("save", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
