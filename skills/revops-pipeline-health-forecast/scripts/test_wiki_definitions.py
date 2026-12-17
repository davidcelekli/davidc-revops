#!/usr/bin/env python3
"""Definitions taken from the RevOps wiki: required coverage (metrics/pipeline-coverage.md), the sales cycle's start
(metrics/sales-cycle-length.md), the close-date push rate (metrics/close-date-push-rate.md), changes after a
forecast-call cutoff (failure-modes/forecast-call-on-stale-data.md), and the day/month order of a file.
Run: python3 -m unittest test_wiki_definitions (from this folder)."""

import csv
import json
import os
import tempfile
import unittest

from test_pipeline_forecast import HIST40, m, opp, run_case


def snap(day, oid, amount, close, **kw):
    return {"snapshot_date": day, "opportunity_id": oid, "amount": amount, "stage": "Demo", "close_date": close,
            "forecast_category": "Commit", "status": "open", **kw}


def won(oid, amount, created, close, **kw):
    return opp(oid, amount, "Closed Won", created, close, status="won", **kw)


class RequiredCoverage(unittest.TestCase):
    DEALS = [won("A", 250, "2026-05-01", "2026-09-10", segment="SMB"),
             opp("B", 750, "Closed Lost", "2026-05-01", "2026-09-12", status="lost", segment="SMB"),
             won("LATE", 400, "2026-08-10", "2026-09-20", segment="SMB"),       # created after the snapshot
             won("PULLED", 100, "2026-05-01", "2026-09-25", segment="SMB"),     # open, but due next quarter at week 3
             won("EARLY", 50, "2026-05-01", "2026-07-05", segment="SMB"),       # won before the snapshot
             opp("O", 300, "Demo", "2026-10-02", "2026-12-20", status="open", segment="SMB")]
    SNAPS = [snap("2026-07-17", "A", 200, "2026-09-10"), snap("2026-07-17", "B", 800, "2026-09-12"),
             snap("2026-07-17", "PULLED", 100, "2026-10-15")]

    def case(self, *args):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, self.DEALS, extra={"--snapshots": self.SNAPS},
                                          args=("--as-of", "2026-11-30", *args))
        self.assertEqual(rc, 0, out)
        return s, report

    def test_only_the_week3_pipeline_counts(self):
        s, report = self.case()
        cov = s["coverage"]
        self.assertAlmostEqual(cov["conversion"], 0.2)          # 200 of 1,000 at the snapshot's amounts
        self.assertAlmostEqual(cov["target_coverage"], 5.0)
        row = cov["week3"][0]
        self.assertEqual((row["won_from_pipeline"], row["won_created_later"], row["won_pulled_in"],
                          row["won_before_snapshot"]), (200, 400, 100, 50))
        self.assertIn("Won, created later", report)

    def test_the_other_bar_is_called_lower_only_when_it_is(self):
        _, report = self.case()
        self.assertRegex(report, r"would give 1\.[23]x: a lower bar")
        with tempfile.TemporaryDirectory() as tmp:       # only A wins, from the week-3 pipeline: both ways give 5.0x
            rc, _, report, out = run_case(tmp, [dict(d, amount=200) if d["opportunity_id"] == "A" else d for d in self.DEALS
                                                if d["opportunity_id"] in "ABO"], extra={"--snapshots": self.SNAPS[:2]})
        self.assertEqual(rc, 0, out)
        self.assertIn("would give 5.0x: the same", report)
        self.assertNotIn("a lower bar", report)

    def test_the_old_figure_keeps_its_own_name(self):
        s, _ = self.case()
        cov = s["coverage"]
        self.assertEqual(cov["week3"][0]["won"], 800)           # all bookings of the quarter, as before
        self.assertAlmostEqual(cov["bookings_to_pipeline"], 0.8)
        self.assertAlmostEqual(cov["all_bookings_coverage"], 1.25)

    def test_the_stated_rule_uses_the_same_share_per_segment(self):
        deals = self.DEALS + [won(f"S{i}", 10, "2026-01-01", "2026-03-10", segment="SMB") for i in range(8)]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, _, out = run_case(tmp, deals, extra={"--snapshots": self.SNAPS},
                                     args=("--as-of", "2026-11-30", "--coverage-target", "5"))
        self.assertEqual(rc, 0, out)
        self.assertEqual({r["scope"]: r["implied"] for r in s["coverage_rule"]["rows"]}, {"all": 5.0, "SMB": 5.0})
        self.assertEqual(s["coverage_rule"]["differs"], [])

    def test_a_deal_won_after_the_quarter_is_not_a_conversion_of_it(self):
        deals = [dict(d, close_date="2026-10-05") if d["opportunity_id"] == "A" else d for d in self.DEALS]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, _, out = run_case(tmp, deals, extra={"--snapshots": self.SNAPS})
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["coverage"]["conversion"], 0)
        self.assertIsNone(s["coverage"]["target_coverage"])


class SalesCycle(unittest.TestCase):
    ORDER = ["Intro", "Scoping", "Proposal"]
    DEALS = [won("A", 100, "2026-05-01", "2026-09-01"), won("B", 100, "2026-05-01", "2026-09-11"),
             won("SKIP", 100, "2026-05-01", "2026-09-21"),    # never in Scoping: accepted when it entered Proposal
             won("NEVER", 100, "2026-01-01", "2026-09-21"),   # never accepted on record: left out and counted
             opp("L", 100, "Closed Lost", "2026-05-01", "2026-08-01", status="lost"),
             opp("O", 300, "Scoping", "2026-10-02", "2026-12-20", status="open")]
    HIST = [{"opportunity_id": o, "stage": s, "entered_date": d} for o, s, d in (
        ("A", "Intro", "2026-05-01"), ("A", "Scoping", "2026-08-02"), ("B", "Intro", "2026-05-01"),
        ("B", "Scoping", "2026-08-02"), ("B", "Proposal", "2026-08-20"), ("SKIP", "Intro", "2026-05-01"),
        ("SKIP", "Proposal", "2026-08-02"), ("NEVER", "Intro", "2026-01-01"), ("L", "Intro", "2026-05-01"),
        ("L", "Scoping", "2026-07-12"), ("O", "Scoping", "2026-10-02"))]

    def case(self, cfg, hist=True):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.json")
            with open(path, "w") as fh:
                json.dump(cfg, fh)
            rc, s, report, out = run_case(tmp, self.DEALS, extra={"--stage-history": self.HIST} if hist else None,
                                          args=("--as-of", "2026-11-30", "--config", path))
        self.assertEqual(rc, 0, out)
        return s, report

    def test_starts_at_acceptance(self):
        s, report = self.case({"stage_order": self.ORDER, "acceptance_stage": "Scoping"})
        self.assertEqual(s["median_won_cycle_days"], 40)      # 30, 40, 50
        c = s["sales_cycle"]
        self.assertEqual((c["won_n"], c["won_without_start"], c["lost_median"]), (3, 1, 20))
        self.assertEqual(c["won_median_from_created"], 138)   # 123, 133, 143, 263
        self.assertIn("entry to Scoping", report)

    def test_without_a_named_stage_the_created_date_starts_it(self):
        s, _ = self.case({"stage_order": self.ORDER})
        self.assertEqual(s["median_won_cycle_days"], 138)
        self.assertEqual(s["sales_cycle"]["start"], "created date")

    def test_no_stage_history_says_so(self):
        s, _ = self.case({"stage_order": self.ORDER, "acceptance_stage": "Scoping"}, hist=False)
        self.assertEqual(s["median_won_cycle_days"], 138)
        self.assertTrue(any("Sales cycle from acceptance" in n for n in s["not_assessed"]))


class PushRate(unittest.TestCase):
    def test_share_of_open_deals_in_a_later_period(self):
        deals = HIST40 + [
            opp("SAME", 1, "Demo", "2026-09-01", "2026-12-28", status="open", owner="R1", original_close_date="2026-12-01"),
            opp("NEXT", 1, "Demo", "2026-09-01", "2026-12-02", status="open", owner="R1", original_close_date="2026-11-29"),
            opp("BACK", 1, "Demo", "2026-09-01", "2026-12-02", status="open", owner="R2", original_close_date="2027-02-01"),
            opp("PAST", 1, "Demo", "2026-09-01", "2026-11-02", status="open", owner="R2", original_close_date="2026-11-02"),
            opp("NONE", 1, "Demo", "2026-09-01", "2026-12-02", status="open", owner="R2")]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals)
            self.assertEqual(rc, 0, out)
            with open(os.path.join(tmp, "out", "close_date_push_rate.csv")) as fh:
                rows = {(r["scope"], r["group"]): r for r in csv.DictReader(fh)}
        p = s["slippage"]["push_rate"]
        # 27 days inside December is not a push; one day into December is; a date brought forward is not
        self.assertEqual((p["open_deals"], p["pushed_later_period"], p["push_rate"]), (5, 1, 0.2))
        self.assertEqual((p["past_due"], p["past_due_rate"], p["first_date_unknown"]), (1, 0.2, 1))
        self.assertEqual(float(rows[("owner", "R1")]["push_rate"]), 0.5)
        self.assertEqual(float(rows[("owner", "R2")]["push_rate"]), 0.0)
        self.assertIn("at least 20%", report)

    def test_no_dates_to_compare_gives_no_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, HIST40 + [opp("O", 1, "Demo", "2026-09-01", "2026-12-28", status="open")])
            self.assertFalse(os.path.exists(os.path.join(tmp, "out", "close_date_push_rate.csv")))
        self.assertEqual(rc, 0, out)
        self.assertIsNone(s["slippage"]["push_rate"]["push_rate"])
        self.assertNotIn("Close-date push rate", report)


class ChangedAfterCutoff(unittest.TestCase):
    def test_a_deal_also_updated_before_the_cutoff_still_counts(self):
        deals = HIST40 + [opp(i, 100, "Demo", "2026-09-01", "2026-12-15", status="open", forecast_category="Commit",
                              owner="R1", next_step="x") for i in ("BOTH", "LATE", "ONTIME")]
        hist = [{"opportunity_id": o, "field": "Amount", "changed_at": d} for o, d in (
            ("BOTH", "2026-11-12"), ("BOTH", "2026-11-17"), ("LATE", "2026-11-17"), ("ONTIME", "2026-11-16"),
            ("ONTIME", "2026-11-18"))]                            # after the call: not under it
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals, extra={
                "--call-calendar": [{"call_date": "2026-11-17", "cutoff": "2026-11-16"}], "--field-history": hist})
        self.assertEqual(rc, 0, out)
        row = s["forecast_discipline"]["cutoff_compliance"]["calls"][0]
        self.assertEqual((row["updated"], row["changed_after_cutoff"], row["changed_only_after_cutoff"]), (2, 2, 1))
        rep = s["forecast_discipline"]["cutoff_compliance"]["by_owner"][0]
        self.assertEqual((rep["changed_after_cutoff"], rep["changed_only_after_cutoff"]), (2, 1))
        self.assertNotIn("changed only after", report)


class DateOrder(unittest.TestCase):
    DAY_FIRST = ["25/03/2026", "13/04/2026", "04/05/2026", "30/06/2026"]

    def test_impossible_dates_do_not_vote(self):
        for bad in ("31/02/2026", "45/13/2026", "13/25/2026", "00/14/2026"):
            self.assertEqual(m.detect_date_order(self.DAY_FIRST + [bad]), (True, False), bad)

    def test_the_majority_decides_and_the_mix_is_reported(self):
        self.assertEqual(m.detect_date_order(self.DAY_FIRST + ["04/25/2026"]), (True, True))
        self.assertEqual(m.detect_date_order(["03/25/2026", "04/13/2026", "25/03/2026"]), (False, True))

    def test_no_evidence_stays_month_first(self):
        self.assertEqual(m.detect_date_order(["03/04/2026", "05/06/2026"]), (False, False))
        self.assertEqual(m.detect_date_order(["25/03/2026", "03/25/2026"]), (None, True))    # a tie can't be decided


if __name__ == "__main__":
    unittest.main()
