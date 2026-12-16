#!/usr/bin/env python3
"""Second review: IDs that don't join, a true 0% conversion, a first close date that isn't known, acceptance logged at
close, and files whose day/month order can't be decided. Run: python3 -m unittest test_review3 (from this folder)."""

import json
import os
import tempfile
import unittest

from test_pipeline_forecast import HIST40, m, opp, run_case
from test_wiki_definitions import snap, won

SF15 = [f"0063h00000Ab{c}dE" for c in "CDFGHJKLMN"]


def sf18(i):
    tail = "".join("ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"[sum(1 << k for k, ch in enumerate(i[a:a + 5]) if ch.isupper())]
                   for a in (0, 5, 10))
    return i + tail


def go(deals, snaps=None, args=("--as-of", "2026-11-30"), extra=None, cfg=None):
    with tempfile.TemporaryDirectory() as tmp:
        ex = dict(extra or {})
        if snaps is not None:
            ex["--snapshots"] = snaps
        if cfg:
            path = os.path.join(tmp, "config.json")
            with open(path, "w") as fh:
                json.dump(cfg, fh)
            args = (*args, "--config", path)
        return run_case(tmp, deals, extra=ex, args=args)


def quarter(ids, snap_ids):
    """Ten deals of 100 open at week 3, the first three won in the quarter."""
    deals = [(won(i, 100, "2026-05-01", "2026-09-10") if n < 3 else
              opp(i, 100, "Closed Lost", "2026-05-01", "2026-09-12", status="lost")) for n, i in enumerate(ids)]
    return deals, [snap("2026-07-17", i, 100, "2026-09-10") for i in snap_ids]


class Joins(unittest.TestCase):
    def test_ids_that_do_not_join_are_not_a_conversion_of_zero(self):
        rc, s, report, out = go(*quarter([f"D{n}" for n in range(10)], [f"CRM-{n}" for n in range(10)]))
        self.assertEqual(rc, 0, out)
        self.assertIsNone(s["coverage"]["conversion"])
        self.assertEqual(s["id_join"]["snapshots"]["matched"], 0)
        self.assertIn("IDs don't join", report)
        self.assertNotIn("no closed history", report)

    def test_a_snapshot_that_joins_in_part_is_not_used(self):
        ids = [f"D{n}" for n in range(10)]
        rc, s, report, out = go(*quarter(ids, ids[:6] + ["X1", "X2", "X3", "X4"]))
        self.assertIsNone(s["coverage"]["conversion"])
        self.assertIn("60%", report)

    def test_one_deal_deleted_since_keeps_the_snapshot(self):
        ids = [f"D{n}" for n in range(10)]
        rc, s, report, out = go(*quarter(ids, ids[:9] + ["GONE"]))
        self.assertAlmostEqual(s["coverage"]["conversion"], 0.3)

    def test_salesforce_15_and_18_character_ids_join(self):
        rc, s, report, out = go(*quarter(SF15, [sf18(i) for i in SF15]))
        self.assertAlmostEqual(s["coverage"]["conversion"], 0.3)

    def test_an_18_character_id_whose_check_fails_is_left_alone(self):
        self.assertEqual(m.id_key("0063h00000AbCdEZZZ"), "0063h00000AbCdEZZZ")
        self.assertEqual(m.id_key(sf18(SF15[0])), SF15[0])


class ZeroConversion(unittest.TestCase):
    def test_zero_is_not_no_history(self):
        deals = [opp("A", 500, "Closed Lost", "2026-05-01", "2026-09-10", status="lost"),
                 won("LATE", 400, "2026-08-10", "2026-09-20")]
        rc, s, report, out = go(deals, [snap("2026-07-17", "A", 500, "2026-09-10")])
        self.assertEqual(s["coverage"]["conversion"], 0)
        self.assertIsNone(s["coverage"]["target_coverage"])
        self.assertIn("no coverage multiple covers the target", report)
        self.assertNotIn("no closed history", report)

    def test_no_history_still_says_so(self):
        rc, s, report, out = go([opp("O", 1, "Demo", "2026-10-01", "2026-12-28", status="open")])
        self.assertIn("no closed history", report)


class FirstCloseDate(unittest.TestCase):
    def rate(self, created, snaps):
        rc, s, report, out = go(HIST40 + [opp(i, 1, "Demo", created, "2026-12-28", status="open") for i in "PQ"],
                                [snap(d, i, 1, c) for i in "PQ" for d, c in snaps])
        self.assertEqual(rc, 0, out)
        return s["slippage"]["push_rate"]

    def test_a_late_first_snapshot_does_not_show_the_first_date(self):
        p = self.rate("2026-03-01", [("2026-11-25", "2026-12-28")])
        self.assertEqual((p["push_rate"], p["first_date_unknown"]), (None, 2))

    def test_a_snapshot_soon_after_creation_does(self):
        p = self.rate("2026-11-10", [("2026-11-16", "2026-12-28")])
        self.assertEqual((p["push_rate"], p["first_date_unknown"]), (0.0, 0))

    def test_a_move_that_was_seen_counts(self):
        p = self.rate("2026-03-01", [("2026-11-02", "2026-11-28"), ("2026-11-25", "2026-12-28")])
        self.assertEqual((p["push_rate"], p["first_date_unknown"]), (1.0, 0))


class AcceptedAtClose(unittest.TestCase):
    def case(self, same_day):
        deals = [won(f"W{n}", 10, "2026-05-01", "2026-08-20") for n in range(12)]
        hist = []
        for n, d in enumerate(deals):
            hist += [{"opportunity_id": d["opportunity_id"], "stage": "Discovery", "entered_date": "2026-05-01"},
                     {"opportunity_id": d["opportunity_id"], "stage": "Accepted",
                      "entered_date": "2026-08-20" if n < same_day else "2026-06-01"}]
        return go(deals, extra={"--stage-history": hist}, cfg={"acceptance_stage": "Accepted",
                                                              "stage_order": ["Discovery", "Accepted"]})

    def test_a_median_of_zero_is_explained(self):
        rc, s, report, out = self.case(8)
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["sales_cycle"]["won_same_day"], 8)
        self.assertIn("acceptance was logged at close", report)
        self.assertNotIn("| too few |", report)

    def test_a_few_same_day_deals_are_not(self):
        rc, s, report, out = self.case(2)
        self.assertNotIn("acceptance was logged at close", report)


class UndecidedDates(unittest.TestCase):
    def deals(self, *odd):
        us = [won(f"W{n}", 10, f"05/0{n + 1}/2026", f"08/0{n + 1}/2026") for n in range(9)]
        return us + [won(f"O{n}", 10, "2026-05-01", v) for n, v in enumerate(odd)]

    def test_totals_are_withheld_and_the_key_is_named(self):
        rc, s, report, out = go(self.deals("08/25/2026", "25/08/2026"))
        self.assertEqual(rc, 1)
        self.assertIn("date_order", str(out))

    def test_the_config_settles_it(self):
        rc, s, report, out = go(self.deals("08/25/2026", "25/08/2026", *["2026-08-20"] * 9), cfg={"date_order": "mdy"})
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["win_rate"]["won"], 19)
        self.assertIn("25/08/2026 (close_date, row 12)", report)

    def test_one_typo_does_not_stop_the_run(self):
        rc, s, report, out = go(self.deals("08/25/2026", "08/26/2026", "08/27/2026", "25/08/2026"))
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["win_rate"]["won"], 12)

    def test_a_snapshot_file_that_cannot_be_read_is_set_aside(self):
        snaps = [snap(d, "W1", 10, "2026-09-10") for d in ("07/08/2026", "07/17/2026", "17/07/2026")]
        rc, s, report, out = go([won("W1", 10, "2026-05-01", "2026-08-20")], snaps)
        self.assertEqual(rc, 0, out)
        self.assertIn("snapshots: not assessed, the dates can't be read", report)


class NotWonAndLabels(unittest.TestCase):
    def test_not_won_in_one_word(self):
        for s in ("closednotwon", "Unwon", "Closed - Not Won", "not_won", "Closed NotWon"):
            self.assertTrue(m.is_lost_text(s), s)
            self.assertFalse(m.is_won_text(s), s)
        for s in ("closedwon", "Closed Won", "Won"):
            self.assertTrue(m.is_won_text(s), s)
            self.assertFalse(m.is_lost_text(s), s)
        self.assertFalse(m.is_lost_text("Wonder demo"))

    def test_fiscal_quarters_say_fy_unless_the_year_starts_in_january(self):
        import datetime as dt
        self.assertEqual(m.fiscal_quarter(dt.date(2026, 11, 3), 2)[0], "FY2027-Q4")
        self.assertEqual(m.fiscal_quarter(dt.date(2026, 11, 3), 1)[0], "2026-Q4")
        self.assertEqual(m.quarter_from_label("FY2027-Q4", 2), m.quarter_from_label("2027-Q4", 2))


if __name__ == "__main__":
    unittest.main()
