#!/usr/bin/env python3
"""Inputs the skill must refuse without a traceback (found by tools/skill_robustness.py fuzz)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_audit as m  # noqa: E402


class RobustnessFixes(unittest.TestCase):
    def test_a_utf16_export_is_refused_with_a_message(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "accounts.csv")
            with open(p, "wb") as fh:
                fh.write("account_id,name\nA1,Acme\n".encode("utf-16"))
            with self.assertRaisesRegex(m.InputError, "UTF-16"):
                m.read_csv_rows(p)


if __name__ == "__main__":
    unittest.main()
