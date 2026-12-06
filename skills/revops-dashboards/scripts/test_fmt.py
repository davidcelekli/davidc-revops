#!/usr/bin/env python3
"""Tests for the numeral-style format-string subset. Run: python3 -m unittest test_fmt (from this folder)."""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fmt  # noqa: E402

with open(os.path.join(HERE, "fixtures", "format_cases.json"), encoding="utf-8") as fh:
    CASES = json.load(fh)


class FormatCases(unittest.TestCase):
    def test_case_table(self):
        for pattern, value, expected in CASES["cases"]:
            with self.subTest(pattern=pattern, value=value):
                self.assertEqual(fmt.format_value(value, pattern), expected)

    def test_invalid_patterns_are_rejected(self):
        for pattern in CASES["invalid"]:
            with self.subTest(pattern=pattern):
                self.assertIsNotNone(fmt.check_format(pattern), pattern)
                with self.assertRaises(ValueError):
                    fmt.format_value(1, pattern)

    def test_valid_patterns_pass_the_check(self):
        for pattern, _, _ in CASES["cases"]:
            self.assertIsNone(fmt.check_format(pattern), pattern)

    def test_strip_pack_extension_for_export(self):
        # the trailing "x" is a pack extension; the export drops it
        self.assertEqual(fmt.portable(" 0.0x".strip()), "0.0")
        self.assertEqual(fmt.portable("$0.0a"), "$0.0a")

    def test_axis_compacts_large_values(self):
        def tick(pattern, max_abs, v):
            return fmt.format_value(v, fmt.axis_format(pattern, max_abs))
        self.assertEqual(tick("$0,0", 25000, 20000), "$20k")
        self.assertEqual(tick("$0,0", 8000, 6000), "$6,000")
        self.assertEqual(tick("0.0%", 80, 60), "60%")
        self.assertEqual(tick("0.00x", 3, 1.5), "1.5x")
        self.assertEqual(tick("0.00x", 3, 2), "2x")

    def test_axis_labels_stay_distinct(self):
        # $0..$2.5m in steps of $500k: "0a" alone would print $2m twice
        ticks = [0, 500000, 1000000, 1500000, 2000000, 2500000]
        p = fmt.axis_format("$0,0", 2500000, ticks)
        labels = [fmt.format_value(t, p) for t in ticks]
        self.assertEqual(labels, ["$0", "$500k", "$1m", "$1.5m", "$2m", "$2.5m"])
        ticks = [0, 0.25, 0.5, 0.75, 1]
        labels = [fmt.format_value(t, fmt.axis_format("0.0x", 1, ticks)) for t in ticks]
        self.assertEqual(labels, ["0x", "0.25x", "0.50x", "0.75x", "1x"])
        self.assertEqual(fmt.axis_format("$0,0", 25000, [0, 10000, 20000]), "$0a")


if __name__ == "__main__":
    unittest.main()
