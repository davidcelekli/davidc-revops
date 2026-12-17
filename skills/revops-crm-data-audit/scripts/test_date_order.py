#!/usr/bin/env python3
"""The shared day/month rule. This file is copied with date_order.py; keep the copies identical.
Run: python3 -m unittest test_date_order (from this folder)."""

import datetime as dt
import unittest

import date_order as d


def rows(*values):
    return [{"close": v} for v in values]


def check(*values, **kw):
    return d.check(rows(*values), ["close"], "deals", **kw)


def read(rows_, cols, **kw):
    """(check, the dates as a skill reads them after settle)."""
    c = d.settle(rows_, d.check(rows_, cols, "deals", **kw))
    return c, [[str(d.reading(r[k], c["order"]) or r[k][:10]) for k in cols] for r in rows_]


BESIDE = {"order": "dmy", "files": ["invoices"]}


class Decide(unittest.TestCase):
    def test_two_thirds_of_the_votes(self):
        for day, month, want in ((1, 0, "dmy"), (0, 1, "mdy"), (3, 1, "dmy"), (1, 3, "mdy"), (2, 1, "dmy"), (2, 4, "mdy"),
                                 (2, 7, "mdy"), (2, 6, "mdy"), (3, 11, "mdy"), (1, 1, None), (2, 2, None), (3, 5, None),
                                 (34, 35, None), (0, 0, "")):
            self.assertEqual(d.decide(day, month), want, (day, month))

    def test_what_does_not_vote(self):
        self.assertEqual(d.votes(["2026-03-25", "31/02/2026", "45/13/2026", "03/04/2026", "", None, "soon"]), (0, 0))
        self.assertEqual(d.votes(["25/03/2026", "03/25/26 10:15", "25.03.2026", "25-03-2026"]), (3, 1))


class Majority(unittest.TestCase):
    def test_the_odd_ones_are_listed_and_left_unread(self):
        c = check("01/02/2026", "03/25/2026", "04/26/2026", "05/27/2026", "28/05/2026", others=BESIDE)
        self.assertEqual((c["order"], c["basis"], c["withhold"], len(c["unread"])), ("mdy", "majority", False, 1))
        self.assertIn("28/05/2026 (close, row 6)", c["note"])

    def test_a_stated_order_wins(self):
        c = check("25/03/2026", "26/03/2026", "01/02/2026", stated="mdy", others=BESIDE)
        self.assertEqual((c["order"], c["basis"], len(c["unread"]), c["withhold"]), ("mdy", "stated", 2, True))
        self.assertIn("2 dates are impossible in that order, more than 5% of close, so what rests on it is not assessed", c["note"])
        self.assertIn("The columns may be written in different orders", c["note"])

    def test_a_stated_order_may_miss_one_date_in_twenty(self):
        c = check(*["03/26/2026"] * 19, "25/03/2026", stated="mdy")
        self.assertEqual((c["withhold"], c["columns_withheld"], len(c["unread"])), (False, [], 1))
        self.assertIn("25/03/2026 (close, row 21)", c["note"])
        self.assertTrue(check(*["03/26/2026"] * 18, "25/03/2026", stated="mdy")["withhold"])

    def test_only_the_column_it_does_not_fit_is_taken_out(self):
        r = [{"made": "25/03/2026", "close": "04/26/2026"}, {"made": "2026-03-27", "close": "04/27/2026"}]
        c = d.check(r, ["made", "close"], "deals", stated="mdy", needed=["close"])
        self.assertEqual((c["columns_withheld"], c["withhold"]), (["made"], False))      # no total rests on it
        d.drop(r, c)
        self.assertEqual(r, [{"close": "04/26/2026"}, {"close": "04/27/2026"}])


class NoVote(unittest.TestCase):
    def test_the_other_files_settle_it(self):
        c, got = read(rows("05/03/2026", "11/03/2026"), ["close"], others=BESIDE)
        self.assertEqual((c["order"], c["basis"], c["withhold"]), ("dmy", "other files", False))
        self.assertEqual(got, [["2026-03-05"], ["2026-03-11"]])
        self.assertIn("as in invoices", c["note"])

    def test_the_usual_order_is_assumed_counted_and_said(self):
        c = check("01/02/2026", "2026-03-01", "05/05/2026")
        self.assertEqual((c["order"], c["basis"], c["dates_affected"], c["withhold"]), ("mdy", "assumed", 1, False))
        for part in ("1 date with two readings", "in 1 of 3 rows", "assumed to be month first", '"date_order"'):
            self.assertIn(part, c["note"])

    def test_dotted_dates_can_have_their_own_usual_order(self):
        c, got = read(rows("01.02.2026", "01/02/2026"), ["close"], dotted="dmy")
        self.assertEqual(got, [["2026-02-01"], ["2026-01-02"]])
        self.assertIn("day first with . or -", c["note"])

    def test_nothing_to_say(self):
        for vals in (("2026-01-02",), ("05/05/2026",), ("25/03/2026", "01/02/2026"), ()):
            self.assertEqual(check(*vals)["note"], "", vals)


class Undecided(unittest.TestCase):
    TIE = ("01/02/2026", "03/25/2026", "28/05/2026")

    def test_the_other_files_settle_it(self):
        c, got = read(rows(*self.TIE), ["close"], others=BESIDE)
        self.assertEqual((c["basis"], c["withhold"]), ("other files", False))
        self.assertEqual(got, [["2026-02-01"], ["2026-03-25"], ["2026-05-28"]])     # a date with one reading is read

    def test_alone_it_withholds(self):
        c = check(*self.TIE)
        self.assertEqual((c["basis"], c["rows_affected"], c["withhold"]), ("undecided", 1, True))
        self.assertIn('"date_order"', c["note"])

    def test_under_five_percent_goes_on_with_the_usual_order(self):
        c, got = read(rows(*self.TIE, *["2026-01-01"] * 30), ["close"])
        self.assertEqual((c["withhold"], got[0], got[2]), (False, ["2026-01-02"], ["2026-05-28"]))
        self.assertIn("assumed to be month first", c["note"])

    def test_every_date_clear(self):
        c = check("03/25/2026", "28/05/2026")
        self.assertEqual((c["unread"], c["withhold"]), ([], False))
        self.assertIn("all were read", c["note"])

    def test_two_columns_each_in_its_own_order(self):
        data = [{"created": f"{n}/01/2026", "close": f"03/{n}/2026"} for n in (14, 15, 16)] + [{"created": "02/01/2026", "close": "03/04/2026"}]
        c, got = read(data, ["created", "close"])
        self.assertEqual((c["basis"], c["withhold"], c["column_orders"]), ("columns", False, {"created": "dmy", "close": "mdy"}))
        self.assertEqual(got[-1], ["2026-01-02", "2026-03-04"])

    def test_a_single_odd_column_value_is_no_order_of_its_own(self):
        data = [{"created": f"{n}/01/2026", "close": "01/02/2026"} for n in range(13, 21)] + [{"created": "", "close": "03/25/2026"}]
        self.assertEqual(d.check(data, ["created", "close"], "deals")["basis"], "majority")

    def test_a_time_of_day_is_kept(self):
        c, _ = read(rows("28/05/2026 14:30", "03/25/2026", "x"), ["close"])
        data = rows("28/05/2026 14:30", "03/25/2026")
        d.settle(data, d.check(data, ["close"], "deals"))
        self.assertEqual(data[0]["close"], "2026-05-28 14:30")


class OtherFiles(unittest.TestCase):
    def test_agreed(self):
        day, month, none, tie = rows("25/03/2026"), rows("03/25/2026"), rows("01/02/2026"), rows("25/03/2026", "03/25/2026")
        self.assertEqual(d.agreed({"a": day, "b": none, "c": tie, "d": []}), {"order": "dmy", "files": ["a"]})
        self.assertIsNone(d.agreed({"a": day, "b": month}))
        self.assertIsNone(d.agreed({"b": none, "c": None}))

    def test_codes_and_versions_do_not_vote(self):
        data = [{"version": "1.13.10", "code": "12-34-56", "note": "x", "Close Date": "01.02.26"}, {"version": "2.14.11",
                 "code": "13-01-26", "note": "25/03/2026", "Close Date": "03.04.26"}]
        self.assertEqual(d.date_columns(data), ["Close Date"])
        self.assertIsNone(d.agreed({"a": data}))


if __name__ == "__main__":
    unittest.main()
