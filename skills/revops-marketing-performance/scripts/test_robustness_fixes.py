#!/usr/bin/env python3
"""Inputs the skill must refuse or handle without a traceback (found by tools/skill_robustness.py fuzz)."""
import datetime as dt
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import marketing_performance as m  # noqa: E402

D = dt.date


class RobustnessFixes(unittest.TestCase):
    def test_a_channel_whose_won_deals_all_lack_an_amount_has_no_average_instead_of_crashing(self):
        pool = [{"ty": "new business", "st": "won", "chan": "Paid", "closed": D(2026, 5, 1), "created": D(2026, 3, 1),
                 "amount_value": None},
                {"ty": "new business", "st": "won", "chan": "Web", "closed": D(2026, 5, 1), "created": D(2026, 2, 1),
                 "amount_value": 5000.0}]
        rows = {r["channel"]: r for r in m.compare_channels(pool, [], D(2026, 1, 1), D(2026, 12, 31), dict(m.DEFAULTS),
                                                            True)[0]}
        self.assertIsNone(rows["Paid"]["avg_won"])
        self.assertEqual(rows["Web"]["avg_won"], 5000.0)

    def test_a_utf16_file_is_refused_with_a_message(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "opportunities.csv")
            with open(p, "wb") as fh:
                fh.write("opportunity_id,amount\nO1,100\n".encode("utf-16"))
            with self.assertRaisesRegex(m.InputError, "UTF-16"):
                m.read_table(p, "opportunities")


if __name__ == "__main__":
    unittest.main()
