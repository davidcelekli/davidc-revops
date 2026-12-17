#!/usr/bin/env python3
"""Third review: a file whose dates can't tell day first from month first follows the run's other files; a small file
with a clear majority goes on; what is assumed is counted and said. Run: python3 -m unittest test_review5 (from this folder)."""

import unittest

from test_review3 import go, snap, won


class Dates(unittest.TestCase):
    DAY_FIRST = [won("W1", 10, "25/05/2026", "26/08/2026"), won("W2", 10, "27/05/2026", "28/08/2026")]

    def test_snapshots_follow_the_opportunities(self):
        rc, s, report, out = go(self.DAY_FIRST, [snap(d, "W1", 10, "04/09/2026") for d in ("06/07/2026", "07/07/2026")])
        self.assertEqual(rc, 0, out)
        self.assertIn("snapshots: no date shows the day/month order. 3 dates with two readings (such as 03/04/2026), in 2 of 2 rows, "
                      "were read day first, as in opportunities", report)

    def test_opportunities_follow_the_snapshots(self):
        deals = [won(f"W{n}", 10, f"0{n + 1}/05/2026", f"0{n + 1}/08/2026") for n in range(1, 4)]
        rc, s, report, out = go(deals, [snap("25/08/2026", "W1", 10, "26/08/2026")])
        self.assertIn("were read day first, as in snapshots", report)

    def test_files_that_disagree_settle_nothing_and_the_guess_is_on_top(self):
        deals = [won(f"W{n}", 10, f"0{n + 1}/05/2026", f"0{n + 1}/08/2026") for n in range(1, 4)]
        rc, s, report, out = go(deals, [snap("25/08/2026", "W1", 10, "26/08/2026")],
                                extra={"--stage-history": [{"opportunity_id": "W1", "stage": "Demo", "entered_date": "08/25/2026"}]})
        self.assertEqual(rc, 0, out)
        top = report.split("## Data readiness")[1].strip().splitlines()[0]
        self.assertIn("opportunities: no date shows the day/month order", top)
        self.assertIn("6 dates with two readings (such as 03/04/2026), in 3 of 3 rows, were assumed to be month first", top)
        self.assertIn("Say which comes first, the day or the month", top)

    def test_one_odd_row_does_not_stop_a_small_file(self):
        us = [won(f"W{n}", 10, f"05/{13 + n}/2026", f"08/{13 + n}/2026") for n in range(3)]
        rc, s, report, out = go(us + [won("O", 10, "28/05/2026", "15/08/2026")])
        self.assertEqual(rc, 0, out)
        self.assertIn("15/08/2026 (close_date, row 5)", report)

    def test_each_column_in_its_own_order(self):
        deals = [won(f"W{n}", 10, f"{n:02d}/05/2026", f"08/{n:02d}/2026") for n in range(1, 29)]
        rc, s, report, out = go(deals)
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["sales_cycle"]["won_median"], 92)         # 1 May to 1 August, 2 May to 2 August, ...
        self.assertIn("read by column: close_date month first, created day first", report)

    def test_a_set_order_that_does_not_fit_the_created_dates(self):
        deals = [won(f"W{n}", 10, f"{n}/05/2026", f"08/{n}/2026") for n in range(1, 29)]
        rc, s, report, out = go(deals, cfg={"date_order": "mdy"})
        self.assertEqual(rc, 0, out)
        self.assertEqual((s["win_rate"]["won"], s["median_won_cycle_days"]), (28, None))
        self.assertTrue(all(q["created"] is None and q["net"] is None for q in s["net_new"]))
        self.assertIn("16 dates are impossible in that order, more than 5% of created, so what rests on it is not assessed", report)
        self.assertIn("The columns may be written in different orders", report)
        self.assertIn("deals created not assessed", report)

    def test_a_set_order_that_does_not_fit_the_close_dates(self):
        rc, s, report, out = go([won(f"W{n}", 10, "2026-05-01", f"{n}/08/2026") for n in range(1, 29)], cfg={"date_order": "mdy"})
        self.assertEqual(rc, 1)         # every total rests on them
        self.assertIn("opportunities: not assessed", str(out))
        self.assertIn("16 dates are impossible in that order", str(out))

    def test_a_set_order_that_misses_one_date_in_twenty(self):
        deals = [won(f"W{n}", 10, "05/13/2026", "08/14/2026") for n in range(19)] + [won("X", 10, "13/05/2026", "08/14/2026")]
        rc, s, report, out = go(deals, cfg={"date_order": "mdy"})
        self.assertEqual((rc, s["median_won_cycle_days"]), (0, 93))
        self.assertIn("13/05/2026 (created, row 21)", report)

    def test_an_optional_date_column_the_order_does_not_fit_is_left_out(self):
        deals = [{**won(f"W{n}", 10, "05/13/2026", "08/14/2026"), "last_activity": f"{n}/08/2026"} for n in range(13, 29)]
        deals += [{**deals[0], "opportunity_id": "O1", "status": "open", "stage": "Demo", "close_date": "12/14/2026"}]
        rc, s, report, out = go(deals, cfg={"date_order": "mdy"})
        self.assertEqual(rc, 0, out)
        self.assertIn("Commit deals with no recent activity: no last activity date column", report)

    def test_an_undecided_actions_log_is_set_aside(self):
        logs = [{"call_date": "2026-11-10", "action": "x", "owner": "Ana", "due_date": d, "status": "open"}
                for d in ("25/11/2026", "11/25/2026", "03/11/2026")]
        rc, s, report, out = go([won("W1", 10, "2026-05-01", "2026-08-20")], extra={"--actions-log": logs})
        self.assertEqual(rc, 0, out)
        self.assertIn("- Not assessed: the dates can't be read. actions_log: 1 date can only be day first", report)
        self.assertIsNone(s["forecast_discipline"]["actions"])


if __name__ == "__main__":
    unittest.main()
