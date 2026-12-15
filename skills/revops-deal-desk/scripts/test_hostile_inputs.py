#!/usr/bin/env python3
"""CSV exports that are not UTF-8.

Run: python3 -m unittest test_hostile_inputs (from this folder)
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_check as m  # noqa: E402


class Encodings(unittest.TestCase):
    def read(self, data):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "export.csv")
            with open(path, "wb") as fh:
                fh.write(data)
            return m.read_table(path, "deals")

    def test_windows_1252_reads_the_same_as_utf8(self):
        text = "deal_id,account,product,list_price\nD1,Café — Zürich,Core,1200\nD2,B,Core,900\n"
        want = self.read(text.encode("utf-8"))
        self.assertEqual(len(want[0]), 2)
        self.assertIn("Café — Zürich", str(want[0]))
        self.assertEqual(self.read(text.encode("cp1252")), want)

    def test_text_in_neither_encoding_is_a_clean_error(self):
        with self.assertRaises(m.InputError) as e:    # 0x81 is undefined in Windows-1252 and not valid UTF-8
            self.read(b"deal_id,account\nD1,A\x81\n")
        self.assertIn("UTF-8", str(e.exception))


if __name__ == "__main__":
    unittest.main()
