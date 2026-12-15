#!/usr/bin/env python3
"""NaN, infinity and overflowing numbers are unreadable values, never numbers.

Run: python3 -m unittest test_hostile_inputs (from this folder)
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_audit as m  # noqa: E402


class NotFinite(unittest.TestCase):
    def test_not_read_as_numbers(self):
        for v in ("NaN", "nan", "inf", "-inf", "Infinity", "1e309"):
            with self.subTest(v=v):
                self.assertEqual(m.parse_number(v), (None, False))
                self.assertIsNone(m.num(v))
                self.assertIsNone(m.decimal(v))

    def test_real_numbers_still_read(self):
        self.assertEqual(m.parse_number("1200"), (1200.0, False))
        self.assertEqual(m.decimal("0,5"), 0.5)


if __name__ == "__main__":
    unittest.main()
