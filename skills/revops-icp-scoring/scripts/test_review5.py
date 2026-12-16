#!/usr/bin/env python3
"""Third review: a file whose dates can't tell day first from month first follows the run's other files; a small file
with a clear majority goes on; what is assumed is counted and said. Run: python3 -m unittest test_review5 (from this folder)."""

import unittest

import date_order
import icp_score as m


def settle(files, **kw):
    files = {n: [{"created_date": v} for v in vals] for n, vals in files.items()}
    others = date_order.agreed(files)
    return files, {n: m.settle_days(rows, n, others=others, **kw) for n, rows in files.items()}


class Dates(unittest.TestCase):
    def test_prospects_follow_the_customers(self):
        files, dates = settle({"customers": ["25/01/2026", "26/01/2026"], "prospects": ["03/02/2026", "04/02/2026"]})
        self.assertEqual([r["created_date"] for r in files["prospects"]], ["2026-02-03", "2026-02-04"])
        self.assertIn("were read day first, as in customers", "\n".join(m.date_lines(dates)))

    def test_with_nothing_to_go_by_month_first_is_assumed_and_said(self):
        files, dates = settle({"customers": ["2026-01-25"], "prospects": ["03/02/2026", "04/02/2026"]})
        self.assertEqual(files["prospects"][0]["created_date"], "2026-03-02")
        self.assertIn("2 dates with two readings (such as 03/04/2026), in 2 of 2 rows, were assumed to be month first",
                      m.date_lines(dates)[0])

    def test_an_undecided_file_keeps_its_dates_unread(self):
        files, dates = settle({"prospects": ["25/01/2026", "01/26/2026", "03/02/2026"]})
        self.assertEqual([r["created_date"] for r in files["prospects"]], ["2026-01-25", "2026-01-26", "03/02/2026"])
        self.assertTrue(dates["prospects"]["columns"]["created_date"]["withhold"])

    def test_a_set_order_that_does_not_fit(self):
        _, dates = settle({"customers": ["25/01/2026", "26/01/2026", "03/02/2026"]}, stated="mdy")
        self.assertTrue(dates["customers"]["columns"]["created_date"]["withhold"])
        self.assertIn("2 dates are impossible in that order, more than 5%", "\n".join(m.date_lines(dates)))
        _, dates = settle({"customers": ["01/26/2026"] * 19 + ["25/01/2026"]}, stated="mdy")
        self.assertFalse(dates["customers"]["columns"]["created_date"]["withhold"])

    def test_two_to_one_is_a_majority(self):
        files, dates = settle({"prospects": ["25/01/2026", "26/01/2026", "01/27/2026", "03/02/2026"]})
        self.assertEqual(files["prospects"][3]["created_date"], "2026-02-03")


if __name__ == "__main__":
    unittest.main()
