#!/usr/bin/env python3
"""Inputs the skill must refuse without a traceback (found by tools/skill_robustness.py fuzz)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_check as m  # noqa: E402


class RobustnessFixes(unittest.TestCase):
    def test_a_utf16_price_book_is_refused_with_a_message(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "price_book.csv")
            with open(p, "wb") as fh:
                fh.write("sku,list_price\nA,100\n".encode("utf-16"))
            with self.assertRaisesRegex(m.InputError, "UTF-16"):
                m.read_table(p, "book")


if __name__ == "__main__":
    unittest.main()
