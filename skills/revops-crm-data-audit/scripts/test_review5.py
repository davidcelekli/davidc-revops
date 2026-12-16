#!/usr/bin/env python3
"""Third review: a file whose dates can't tell day first from month first follows the run's other files; a small file
with a clear majority goes on; what is assumed is counted and said. Run: python3 -m unittest test_review5 (from this folder)."""

import unittest

from test_data_audit import m, opp, rows, run


def audit(opps, contacts=(), **cfg):
    more = {"contact": rows("contact", *[{"contact_id": f"C{i}", "email": f"c{i}@example.com", "created_date": v}
                                         for i, v in enumerate(contacts)])} if contacts else {}
    return run([opp(i, close_date=v) for i, v in enumerate(opps)], {**m.load_config(None), **cfg}, **more)


class Dates(unittest.TestCase):
    def test_deals_follow_the_contacts(self):
        a = audit(["03/08/2026", "04/08/2026"], ["25/01/2026", "26/01/2026"])
        self.assertEqual([r["close_date"] for r in a.opps], ["2026-08-03", "2026-08-04"])
        self.assertIn("were read day first, as in contact", a.notes[0])

    def test_with_nothing_to_go_by_the_guess_is_the_first_note(self):
        a = audit(["03/08/2026", "04/08/2026"])
        self.assertEqual(a.opps[0]["close_date"], "2026-03-08")
        self.assertIn("2 dates with two readings (such as 03/04/2026), in 2 of 2 rows, were assumed to be month first", a.notes[0])

    def test_a_set_order_that_does_not_fit_is_not_used(self):
        a = audit(["25/08/2026", "26/08/2026", "03/08/2026"], date_order="mdy")
        self.assertIn("doesn't fit the order set in the config", a.not_assessed["past_close_date"])
        self.assertIn("2 dates are impossible in that order", a.notes[0])
        a = audit(["08/26/2026"] * 19 + ["25/08/2026"], date_order="mdy")
        self.assertNotIn("past_close_date", a.not_assessed)

    def test_two_to_one_is_a_majority(self):
        a = audit(["25/08/2026", "26/08/2026", "08/27/2026", "03/08/2026"])
        self.assertEqual(a.opps[3]["close_date"], "2026-08-03")
        self.assertNotIn("past_close_date", a.not_assessed)

    def test_undecided_dates_are_not_used(self):
        a = audit(["25/08/2026", "08/26/2026", "03/08/2026"])
        self.assertIn("past_close_date", a.not_assessed)
        self.assertIn("what rests on them is not assessed", a.notes[0])

    def test_undecided_dates_that_another_file_settles_are(self):
        a = audit(["25/08/2026", "08/26/2026", "03/08/2026"], ["25/01/2026", "26/01/2026"])
        self.assertEqual([r["close_date"] for r in a.opps], ["2026-08-25", "2026-08-26", "2026-08-03"])


if __name__ == "__main__":
    unittest.main()
