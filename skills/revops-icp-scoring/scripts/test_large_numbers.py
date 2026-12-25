#!/usr/bin/env python3
"""Band labels for extra numeric fields write cutoffs of a million and over in full.
Run: python3 -m unittest test_large_numbers.py"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icp_score as m  # noqa: E402


class BandLabels(unittest.TestCase):
    def setUp(self):
        self._saved = dict(m.EXTRA_BANDS)
        m.EXTRA_BANDS["revenue_x"] = [250000.0, 1000000.0, 2500000.0]

    def tearDown(self):
        m.EXTRA_BANDS.clear()
        m.EXTRA_BANDS.update(self._saved)

    def test_cutoffs_of_a_million_and_over_are_written_in_full(self):
        """The labels read '1e+06 to under 2.5e+06' and '2.5e+06 or more'."""
        self.assertEqual(m.extra_band("revenue_x", "100"), "under 250000")
        self.assertEqual(m.extra_band("revenue_x", "1200000"), "1000000 to under 2500000")
        self.assertEqual(m.extra_band("revenue_x", "3000000"), "2500000 or more")

    def test_small_and_fractional_cutoffs_are_unchanged(self):
        m.EXTRA_BANDS["ratio_x"] = [0.25, 1.5, 12.0]
        self.assertEqual(m.extra_band("ratio_x", "0.1"), "under 0.25")
        self.assertEqual(m.extra_band("ratio_x", "2"), "1.5 to under 12")


if __name__ == "__main__":
    unittest.main()
