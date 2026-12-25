#!/usr/bin/env python3
"""Numbers of a million and over keep every digit. Run: python3 -m unittest test_large_numbers.py"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_check as m  # noqa: E402


class CommaDecimalRewrite(unittest.TestCase):
    def test_large_quantity_keeps_every_digit(self):
        """In a file written 1.234,56, a quantity of 1.234.567 was rewritten as 1.23457e+06, read back as 1,234,570."""
        rows = [{"deal_id": "D1", "amount": "1.250.000,00", "discount_pct": "12,5", "quantity": "1.234.567"},
                {"deal_id": "D2", "amount": "98.000,50", "discount_pct": "7,25", "quantity": "2.500"}]
        notes = {}
        m.convert_decimals(rows, "deals", notes)
        self.assertEqual(notes.get("comma_decimals"), "deals")
        self.assertEqual([r["quantity"] for r in rows], ["1234567", "2500"])
        self.assertEqual([r["discount_pct"] for r in rows], ["12.5", "7.25"])

    def test_long_decimal_keeps_its_digits(self):
        rows = [{"deal_id": "D1", "amount": "1.250.000,00", "discount_pct": "12,34567", "quantity": "1.000,25"}]
        m.convert_decimals(rows, "deals", {})
        self.assertEqual((rows[0]["discount_pct"], rows[0]["quantity"]), ("12.34567", "1000.25"))


if __name__ == "__main__":
    unittest.main()
