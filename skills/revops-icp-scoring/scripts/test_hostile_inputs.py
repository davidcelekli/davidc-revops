#!/usr/bin/env python3
"""CSV exports that are not UTF-8.

Run: python3 -m unittest test_hostile_inputs (from this folder)
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icp_score as m  # noqa: E402


class Encodings(unittest.TestCase):
    def read(self, data):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "export.csv")
            with open(path, "wb") as fh:
                fh.write(data)
            return m.read_table(path)

    def test_windows_1252_reads_the_same_as_utf8(self):
        text = "company,domain,arr\nCafé — Zürich,a.example,1200\nB,b.example,900\n"
        want = self.read(text.encode("utf-8"))
        self.assertEqual(len(want[0]), 2)
        self.assertIn("Café — Zürich", str(want[0]))
        self.assertEqual(self.read(text.encode("cp1252")), want)

    def test_text_in_neither_encoding_is_a_clean_error(self):
        with self.assertRaises(m.InputError) as e:    # 0x81 is undefined in Windows-1252 and not valid UTF-8
            self.read(b"company,domain\nA\x81,a.example\n")
        self.assertIn("UTF-8", str(e.exception))


if __name__ == "__main__":
    unittest.main()
