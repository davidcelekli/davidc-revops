#!/usr/bin/env python3
"""Second review: created dates as CRMs write them, an assumed day/month order that is stated, and customers that left
under another word than churned. Run: python3 -m unittest test_review3 (from this folder)."""

import unittest

import icp_score as m
from test_icp_fields import cols, rows

OLD = [{"domain": f"c{i}.example", "industry": "Retail", "employees": "90", "created_date": f"2024-0{i + 1}-11"} for i in range(5)]


def quarter(vals, **cfg):
    cust, pros = rows(*OLD), rows(*[{"domain": f"p{i}.example", "industry": "Retail", "created_date": v} for i, v in enumerate(vals)])
    dates = {n: m.settle_days(r, n, cfg.get("date_order", "auto")) for n, r in (("customers", cust), ("prospects", pros))}
    res = m.icp_fields([("customers", cust, cols(cust)), ("prospects", pros, cols(pros))], cfg, dates)
    return res["created_last_quarter"], "\n".join(m.date_lines(dates)), dates


class Created(unittest.TestCase):
    def test_every_common_form_gives_the_same_quarter(self):
        iso = ["2026-01-15", "2026-02-20", "2026-03-25", "2026-04-28"]
        want = quarter(iso)[0]
        self.assertEqual((want["from"], want["to"], want["industry"]["accounts"]), ("2026-01-01", "2026-03-31", 3))
        for vals in (["1/15/2026 10:15 AM", "2/20/2026 9:00 PM", "3/25/2026 1:00 PM", "4/28/2026 1:00 PM"],
                     ["1/15/26", "2/20/26", "3/25/26", "4/28/26"], ["15.01.2026", "20.02.2026", "25.03.2026", "28.04.2026"],
                     ["Jan 15, 2026", "20 February 2026", "Mar 25, 2026", "28 Apr 2026"], [v + "T08:00:00Z" for v in iso]):
            self.assertEqual(quarter(vals)[0], want, vals)

    def test_unreadable_dates_are_counted_and_the_quarter_withheld(self):
        got, text, _ = quarter(["2026-01-15", "soon", "later", "2026-04-28"])
        self.assertIn("2 of 4 created dates in the prospects file can't be read", got["not_assessed"])
        self.assertIn("2 of 4 values in created date can't be read", text)

    def test_one_in_a_hundred_is_counted_but_not_withheld(self):
        got, text, _ = quarter(["2026-04-28"] * 99 + ["soon"])
        self.assertEqual(got["from"], "2026-01-01")
        self.assertIn("1 of 100 values", text)

    def test_the_assumed_order_is_month_first_and_stated(self):
        _, text, d = quarter(["01/09/2026", "02/03/2026"])
        self.assertEqual(d["prospects"]["check"]["order"], "mdy")
        self.assertIn("no date shows the day/month order", text)
        self.assertEqual(quarter(["2026-01-09"])[1], "")

    def test_a_tie_is_not_decided_until_the_setting_says(self):
        vals = ["25/01/2026", "01/26/2026", "03/04/2026"]
        self.assertIn('"date_order"', quarter(vals)[1])
        self.assertIn("not_assessed", quarter(vals)[0])
        self.assertEqual(quarter(["03/04/2026"], date_order="dmy")[0]["from"], "2026-01-01")


class Left(unittest.TestCase):
    def test_words_for_a_customer_that_left(self):
        for s in ("Churned", "cancelled", "Canceled", "Lost", "Inactive", "Former customer", "Terminated", "Expired", "Not renewed",
                  "Non-Renewed", "Did not renew", "Lapsed", "ex-customer", "No longer a customer"):
            self.assertTrue(m.has_left(s), s)

    def test_words_for_one_that_stays(self):
        for s in ("", None, "Active", "At risk of churn", "Churn risk", "Pending cancellation", "Renewed", "Not churned", "Customer",
                  "Reactivated", "Onboarding"):
            self.assertFalse(m.has_left(s), s)


if __name__ == "__main__":
    unittest.main()
