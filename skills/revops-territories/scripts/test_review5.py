#!/usr/bin/env python3
"""Third review: a file whose dates can't tell day first from month first follows the run's other files; a small file
with a clear majority goes on; what is assumed is counted and said. Run: python3 -m unittest test_review5 (from this folder)."""

import unittest

import test_review3 as r3
from test_review_round2 import Run


class Dates(Run):
    ACC = r3.EndToEnd.ACC[:31]
    HIST = ["account_id,outcome,amount,close_date"]

    def starts(self, starts, closes=(), **kw):
        files = ["--history", self.write("history.csv", self.HIST + [f"A{i + 1},won,1000,{d}" for i, d in enumerate(closes)])] \
            if closes else []
        self.run_main(self.ACC, ["rep,role,segment,quota,start_date"] + [
            f"R{i + 1},AE,Mid-market,100000,{d}" for i, d in enumerate(starts)], *files, **kw)
        s = self.out("territories_summary.json")
        return next(c for c in s["data"]["date_check"] if c["file"] == "reps"), s, self.out("report.md")

    def test_reps_follow_the_history(self):
        c, s, report = self.starts(["03/04/2024", "04/05/2024"], ["25/03/2026", "26/03/2026"])
        self.assertEqual((c["order"], c["basis"], c["from_files"], c["dates_affected"]), ("dmy", "other files", ["history"], 2))
        self.assertIn("were read day first, as in history", report)

    def test_a_guess_is_said_once_and_counted(self):
        c, s, report = self.starts(["03/04/2024", "04/05/2024"])
        self.assertEqual((c["order"], c["basis"]), ("mdy", "assumed"))
        self.assertEqual(report.count("2 dates with two readings (such as 03/04/2026), in 2 of 2 rows, were assumed to be month first"), 1)

    def test_a_set_order_that_does_not_fit(self):
        c, s, report = self.starts(["25/03/2024", "26/03/2024", "03/04/2024"], cfg={"date_order": "mdy"})
        self.assertEqual((c["withhold"], c["columns_withheld"]), (True, ["start_date"]))
        self.assertIn("start dates doesn't fit the order set in the config", report)
        self.assertIn("2 dates are impossible in that order", report)

    def test_two_to_one_is_a_majority(self):
        c, s, _ = self.starts(["25/03/2024", "26/03/2024", "03/27/2024"])
        self.assertEqual((c["order"], c["basis"], len(c["unread"]), c["withhold"]), ("dmy", "majority", 1, False))


class GroupWithNoStats(Run):
    """A leader who is the only owner in a size group is left out of the peer means: that group has no mean."""
    ACC = ["account_id,account_name,owner,employees,potential,pipeline"] + [
        f"S{i},Shop {i},{'Ana' if i % 3 else 'Bo'},60,1000,0" for i in range(1, 13)] + [
        f"L{i},Large {i},Cleo,9000,50000,0" for i in range(1, 4)]

    def rows(self, cleo):
        self.run_main(self.ACC, ["rep,role,segment,quota,start_date", "Ana,AE,,500000,2020-01-01",
                                 "Bo,AE,,500000,2020-01-01", cleo])
        return {r["rep"]: r for r in self.out("before_after.csv")}, self.out("territories_summary.json")

    def test_the_rep_is_listed_with_no_figure_against_a_mean(self):
        ba, s = self.rows("Cleo,VP Sales,,,2020-01-01")
        self.assertNotIn(ba["Cleo"]["peer_group"], s["balance"]["before"])
        for col in [c for c in ba["Cleo"] if "_vs_mean_" in c]:
            self.assertEqual(ba["Cleo"][col], "")
            self.assertNotEqual(ba["Ana"][col], "")
        self.assertEqual(ba["Cleo"]["companies_before"], "3")

    def test_a_seller_alone_in_the_group_keeps_a_mean(self):
        ba, s = self.rows("Cleo,AE,,900000,2020-01-01")
        self.assertIn(ba["Cleo"]["peer_group"], s["balance"]["before"])
        self.assertEqual([ba["Cleo"][c] for c in ba["Cleo"] if "_vs_mean_" in c], ["+0%", "+0%"])


if __name__ == "__main__":
    unittest.main()
