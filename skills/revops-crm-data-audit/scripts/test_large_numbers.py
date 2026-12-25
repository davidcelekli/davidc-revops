#!/usr/bin/env python3
"""A duplicate group's size clash writes revenue of a million and over in full.
Run: python3 -m unittest test_large_numbers.py"""

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_audit as m  # noqa: E402


class MergeConflictText(unittest.TestCase):
    def test_revenue_clash_is_written_in_full(self):
        """The reason read 'revenue (1.25e+06 vs 4.8e+07)'."""
        audit = types.SimpleNamespace(cfg={"merge_size_ratio": 3.0})
        out = m.Audit.merge_conflicts(audit, [{"revenue": "1250000", "employees": "40"},
                                              {"revenue": "48000000", "employees": "900"}])
        self.assertEqual(out, ["employees (40 vs 900)", "revenue (1250000 vs 48000000)"])

    def test_fractional_values_keep_their_decimals(self):
        audit = types.SimpleNamespace(cfg={"merge_size_ratio": 3.0})
        out = m.Audit.merge_conflicts(audit, [{"revenue": "1000.5"}, {"revenue": "9000.25"}])
        self.assertEqual(out, ["revenue (1000.5 vs 9000.25)"])


if __name__ == "__main__":
    unittest.main()
