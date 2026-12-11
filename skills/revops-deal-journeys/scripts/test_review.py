#!/usr/bin/env python3
"""Regression tests from an independent break-it review: a path comparison with no lost deals long enough,
stage entries after a deal closed, slash dates read once per file, time of day on same-day stage moves, and
time zones on activity timestamps.
Run: python3 -m unittest test_review.py (from this folder)."""

import csv
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "deal_journeys.py")
sys.path.insert(0, HERE)
import deal_journeys as m  # noqa: E402

ORDER = ["Discovery", "Demo", "Proposal", "Negotiation"]
OHEAD = ["opportunity_id", "account_id", "type", "segment", "owner", "amount", "created_date", "close_date", "stage",
         "status"]


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)
    return path


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def base(n=12):
    """n closed deals: every third won (all four stages), the rest lost along the way."""
    opps, hist = [], []
    for i in range(n):
        won, oid = i % 3 == 0, f"O{i:02d}"
        opps.append([oid, "A" + oid, "New", "SMB", "r", 1000, "2026-01-05", "2026-06-20",
                     "Closed Won" if won else "Closed Lost", "won" if won else "lost"])
        hist += [[oid, "Discovery", "2026-01-05"], [oid, "Demo", "2026-02-01"]]
        if won or i % 2:
            hist.append([oid, "Proposal", "2026-03-01"])
        if won or i == 5:
            hist.append([oid, "Negotiation", "2026-04-01"])
    return opps, hist


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def run_dj(self, opps, hist, acts=None, ohead=OHEAD):
        d = self.d
        args = ["--opportunities", write_csv(os.path.join(d, "o.csv"), ohead, opps),
                "--stage-history", write_csv(os.path.join(d, "h.csv"), ["opportunity_id", "stage", "entered_date"], hist)]
        if acts is not None:
            args += ["--activities", write_csv(os.path.join(d, "a.csv"), ["opportunity_id", "account_id", "date", "type",
                                                                         "direction", "contact_id"], acts)]
        with open(os.path.join(d, "c.json"), "w") as fh:
            json.dump({"stage_order": ORDER, "closed_window": "all"}, fh)
        p = subprocess.run([sys.executable, SCRIPT, *args, "--config", os.path.join(d, "c.json"), "--as-of",
                            "2026-11-15", "--out", os.path.join(d, "out")], capture_output=True, text=True)
        self.assertNotIn("Traceback", p.stderr)
        return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])

    def out(self, name):
        return os.path.join(self.d, "out", name)

    def summary(self):
        with open(self.out("deal_journeys_summary.json"), encoding="utf-8") as fh:
            return json.load(fh)


class PathWithOneSideEmpty(Case):
    def test_no_lost_deal_long_enough_is_not_assessed_not_a_crash(self):
        opps = [["W1", "A", "New", "SMB", "r", 1000, "2026-01-05", "2026-06-20", "Closed Won", "won"],
                ["W2", "B", "New", "SMB", "r", 1000, "2026-01-05", "2026-06-20", "Closed Won", "won"],
                ["L1", "C", "New", "SMB", "r", 1000, "2026-01-05", "2026-06-20", "Closed Lost", "lost"]]
        hist = [[i, s, d] for i in ("W1", "W2") for s, d in zip(ORDER, ["2026-01-05", "2026-02-01", "2026-03-01",
                                                                        "2026-04-01"])]
        hist += [["L1", "Discovery", "2026-01-05"], ["L1", "Demo", "2026-02-01"]]
        code, out = self.run_dj(opps, hist)
        self.assertEqual(code, 0, out)
        with open(self.out("report.md"), encoding="utf-8") as fh:
            self.assertIn("Not assessed: no lost deals with 4+ stage entries", fh.read())
        self.assertEqual({r["difference"] for r in read_csv(self.out("path_diff.csv"))}, {""})


class AfterClose(Case):
    def test_a_stage_entered_after_a_deal_closed_is_left_out(self):
        opps, hist = base()
        hist.append(["O01", "Negotiation", "2026-08-01"])   # O01 lost on 2026-06-20
        code, out = self.run_dj(opps, hist)
        self.assertEqual(code, 0, out)
        neg = next(r for r in read_csv(self.out("conversion_by_type.csv"))
                   if r["group_by"] == "overall" and r["stage"] == "Negotiation")
        self.assertEqual(neg["reached"], "5")   # 4 won + O05, not O01
        self.assertEqual(self.summary()["data_checks"]["dropped"]["stage entry after the deal closed"], 1)


class SlashDates(Case):
    def test_one_order_per_file_from_every_date_column(self):
        opps, hist = base(3)
        for r in opps:
            r[6], r[7] = "25/01/2026", "05/06/2026"   # created shows day-first; close alone can't tell
        code, out = self.run_dj(opps, hist)
        self.assertEqual(code, 0, out)
        eng = {r["opportunity_id"]: r for r in read_csv(self.out("deal_engagement.csv"))}
        self.assertEqual(eng["O00"]["close_date"], "2026-06-05")
        self.assertIn("day-first", self.summary()["data_checks"]["date_order"]["opportunities"])

    def test_a_file_with_both_orders_is_refused(self):
        opps, hist = base(3)
        opps[0][6], opps[1][6] = "25/01/2026", "01/25/2026"
        code, out = self.run_dj(opps, hist)
        self.assertEqual(code, 1)
        self.assertIn("opportunities", out["error"])
        self.assertIn("day-first and month-first", out["error"])


class TimeOfDay(Case):
    def test_same_day_moves_keep_their_order_by_time(self):
        opps, hist = base(3)
        opps.append(["OP1", "AX", "New", "SMB", "r", 5000, "2026-09-01", "", "Demo", "open"])
        hist += [["OP1", "Discovery", "2026-09-01T08:00:00"], ["OP1", "Proposal", "2026-10-01T09:00:00"],
                 ["OP1", "Demo", "2026-10-01T15:00:00"]]
        code, out = self.run_dj(opps, hist)
        self.assertEqual(code, 0, out)
        op = next(r for r in read_csv(self.out("deal_engagement.csv")) if r["opportunity_id"] == "OP1")
        self.assertEqual((op["current_stage"], op["moves_back"]), ("Demo", "1"))


class TimeZones(Case):
    def test_the_same_instant_in_two_zones_is_treated_the_same(self):
        self.assertEqual(m.parse_moment("2026-06-20T23:30:00-05:00"), m.parse_moment("2026-06-21T04:30:00Z"))
        self.assertEqual(m.parse_moment("2026-06-20T23:30:00-05:00")[0], dt.date(2026, 6, 21))
        self.assertEqual(m.parse_moment("2026-06-20")[0], dt.date(2026, 6, 20))   # a bare date stays a date
        opps, hist = base(3)
        acts = [["O00", "", "2026-06-20T23:30:00-05:00", "Meeting", "in", "c1"],
                ["O00", "", "2026-06-21T04:30:00Z", "Meeting", "in", "c2"]]
        code, out = self.run_dj(opps, hist, acts)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.summary()["data_checks"]["dropped"]["activity after the deal closed"], 2)



class PrefixedDollarAmounts(unittest.TestCase):
    def test_prefixed_dollars_are_read_and_unknown_prefixes_are_not(self):
        # A$, C$, US$ ... as non-US CRM exports write them; an unknown prefix stays unreadable
        for v, x in (("A$339,608.62", 339608.62), ("AU$1,200", 1200), ("C$5", 5), ("CA$ 5", 5), ("US$1,200.50", 1200.5),
                     ("NZ$10", 10), ("HK$10", 10), ("S$10", 10), ("SG$10", 10), ("MX$10", 10), ("R$10", 10),
                     ("a$7", 7), ("$1,200", 1200), ("\u20a9452045325.72", 452045325.72)):
            self.assertEqual(m.parse_amount(v), x, v)
        for v in ("ZZ$5", "X$5"):
            self.assertIsNone(m.parse_amount(v), v)

if __name__ == "__main__":
    unittest.main()
