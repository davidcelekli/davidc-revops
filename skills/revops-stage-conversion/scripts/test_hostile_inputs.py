#!/usr/bin/env python3
"""Values that are not finite numbers, and touchpoints whose order the file cannot show.

Run: python3 -m unittest test_hostile_inputs (from this folder)
"""
import csv
import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_journeys as m  # noqa: E402


SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deal_journeys.py")


class NotFinite(unittest.TestCase):
    def test_not_read_as_amounts(self):
        for v in ("NaN", "inf", "-inf", "Infinity", "1e309"):
            with self.subTest(v=v):
                self.assertIsNone(m.parse_amount(v))
        self.assertEqual(m.parse_amount("$1,200"), 1200)


class SameDayTouches(unittest.TestCase):
    def milestones(self, acts):
        with tempfile.TemporaryDirectory() as d:
            opps, path, out = (os.path.join(d, n) for n in ("opps.csv", "acts.csv", "out"))
            with open(opps, "w", encoding="utf-8") as fh:
                fh.write("opportunity_id,account_id,type,created_date,close_date,stage,status\n"
                         "N1,ACME,New business,2025-02-01,2025-04-01,Closed Won,won\n")
            with open(path, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows([["opportunity_id", "account_id", "date", "type", "direction", "contact_id"]]
                                         + [["", "ACME", *a] for a in acts])
            p = subprocess.run([sys.executable, SCRIPT, "--opportunities", opps, "--activities", path,
                                "--as-of", "2026-06-01", "--out", out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(out, "deal_journeys_summary.json"), encoding="utf-8") as fh:
                reach = json.load(fh)["timelines"]["accounts_reaching"]
            with open(os.path.join(out, "timeline_touchpoints.csv"), encoding="utf-8") as fh:
                return reach, fh.read()

    def test_row_order_never_changes_the_result(self):
        acts = [("2025-01-02", "Email", "inbound", "K1"), ("2025-01-02", "Email", "outbound", "K2"),
                ("2025-01-02", "Email", "outbound", "K1")]
        got = [self.milestones(list(p)) for p in itertools.permutations(acts)]
        self.assertTrue(all(g == got[0] for g in got))
        self.assertEqual(got[0][0].get("first_reply"), 1)   # a same-day inbound counts as the reply

    def test_time_of_day_decides_when_the_export_has_one(self):
        inbound_first = [("2025-01-02 15:00", "Email", "outbound", "K1"), ("2025-01-02 09:00", "Email", "inbound", "K1")]
        self.assertNotIn("first_reply", self.milestones(inbound_first)[0])
        # the call came first, though email sorts before phone
        call_first = [("2025-01-02 15:00", "Email", "inbound", "K1"), ("2025-01-02 09:00", "Call", "outbound", "K1")]
        self.assertEqual(self.milestones(call_first)[0].get("first_reply"), 1)


if __name__ == "__main__":
    unittest.main()
