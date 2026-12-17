#!/usr/bin/env python3
"""Fiscal quarter labels (FY2027-Q1) from the other skills are periods, not numbers without a source.
Run: python3 -m unittest test_fiscal_labels (from this folder)."""

import unittest

import build_pack as bp
import check_claims as cc


class FiscalLabels(unittest.TestCase):
    def test_a_label_is_no_amount(self):
        for text, want in (("Win rate FY2027-Q1 was 27%", ["27%"]), ("FY2026-Q4 to FY2027-Q1: $2.1M", ["$2.1M"]),
                           ("2026-Q4 booked $3M", ["$3M"])):
            self.assertEqual([t["raw"] for t in cc.numbers_in(text)], want, text)

    def test_a_number_next_to_a_label_is_still_an_amount(self):
        self.assertEqual([t["raw"] for t in cc.numbers_in("FY2027-Q1 had 2027 deals")], ["2027"])

    def test_the_pack_knows_its_years(self):
        self.assertEqual(bp.pack_years("| FY2027-Q1 | 2026-Q4 | 1998 deals |"), {"2027", "2026"})


if __name__ == "__main__":
    unittest.main()
