#!/usr/bin/env python3
"""Second review: one day/month rule, what it can't decide is "not assessed", and "not won" is lost.
Run: python3 -m unittest test_review3 (from this folder)."""

import unittest

import data_audit as m
from test_data_audit import flagged, opp, run


def audit(*close, **cfg):
    c = m.load_config(None)
    c.update(cfg)
    return run([opp(n + 1, close_date=v) for n, v in enumerate(close)], cfg=c)


class DateOrder(unittest.TestCase):
    def test_a_tie_is_not_decided(self):
        a = audit("25/12/2026", "12/26/2026", "03/04/2026", "04/05/2026")
        self.assertIn("close_date", a.opps[0])
        self.assertIn("past_close_date", a.not_assessed)
        self.assertIn("day/month order", a.not_assessed["past_close_date"])
        self.assertIn('"date_order"', a.notes[0])
        self.assertEqual(flagged(a, "past_close_date"), [])
        self.assertEqual(flagged(a, "unreadable_value"), ["opportunity.dates"])     # not one issue for each date
        self.assertEqual(flagged(a, "required_field_blank"), [])

    def test_the_setting_decides(self):
        a = audit("25/12/2026", "12/26/2026", "03/04/2026", "04/05/2026", *["2026-12-05"] * 16, date_order="dmy")
        self.assertEqual(a.opps[2]["close_date"], "2026-04-03")
        self.assertIn("O3", flagged(a, "past_close_date"))
        self.assertIn("O2", flagged(a, "unreadable_value"))

    def test_three_to_one_goes_with_the_majority(self):
        a = audit("25/12/2026", "26/12/2026", "27/12/2026", "12/28/2026", "03/04/2026")
        self.assertEqual(a.opps[4]["close_date"], "2026-04-03")
        self.assertIn("O4", flagged(a, "unreadable_value"))
        self.assertNotIn("past_close_date", a.not_assessed)

    def test_a_few_unread_dates_do_not_withhold_the_check(self):
        a = audit(*["2026-01-05"] * 60, "25/12/2026", "12/26/2026", "03/04/2026")
        self.assertNotIn("past_close_date", a.not_assessed)
        self.assertEqual(len(flagged(a, "past_close_date")), 61)      # 03/04 is assumed to be 4 March, and said so
        self.assertIn("in 1 of 63 rows", a.notes[0])

    def test_iso_files_have_no_date_note(self):
        self.assertFalse([n for n in audit("2026-12-25", "2026-12-26").notes if "date_order" in n])

    def test_a_wrong_setting_is_refused(self):
        import json
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json") as fh:
            json.dump({"date_order": "ymd"}, fh)
            fh.flush()
            with self.assertRaises(ValueError):
                m.load_config(fh.name)


class NotWon(unittest.TestCase):
    def test_negated(self):
        for s in ("Not Won", "Closed - Not Won", "closednotwon", "Unwon", "Closed_Not_Won"):
            self.assertEqual(m.outcome({"stage": s}, {})[0], "lost", s)
            self.assertEqual(m.outcome({"status": s, "stage": "x"}, {})[0], "lost", s)
            self.assertEqual(m.outcome({"stage": s, "is_closed": "true"}, {})[0], "lost", s)

    def test_won(self):
        for s in ("Closed Won", "closedwon", "Won", "Deal won", "Booked", "Rerun won", "Casino won", "closed_won"):
            self.assertEqual(m.outcome({"stage": s}, {})[0], "won", s)


if __name__ == "__main__":
    unittest.main()
