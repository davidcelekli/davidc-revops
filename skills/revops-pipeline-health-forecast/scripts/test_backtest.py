#!/usr/bin/env python3
"""Tests for backtest.py. Run: python3 -m unittest test_backtest.py (from this folder)."""

import csv
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import backtest as bt  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
D = dt.date


def summary(rows, low=None, high=None, point=None, p10=None, p90=None):
    return {"forecast": {"current": {"rows": [{"method": m, "amount": a} for m, a in rows.items()], "low": low,
                                     "high": high, "point": point,
                                     "simulation": {"p10": p10, "p90": p90} if p10 is not None else None}}}


class Checkpoints(unittest.TestCase):
    def test_last_completed_quarters_oldest_first(self):
        got = bt.checkpoints(D(2026, 11, 30), 3, 14, 1)
        self.assertEqual([g[0] for g in got], ["2026-Q1", "2026-Q2", "2026-Q3"])
        self.assertEqual(got[-1][3], D(2026, 7, 15))     # 1 July + 14 days
        self.assertEqual(got[-1][2], D(2026, 9, 30))

    def test_fiscal_year_start(self):
        got = bt.checkpoints(D(2026, 11, 30), 1, 0, 2)     # fiscal year from February: Nov sits in Q4 (Nov-Jan)
        self.assertEqual(got[0][1], D(2026, 8, 1))


class Scoring(unittest.TestCase):
    def test_errors_range_and_band(self):
        s = summary({"rep call": 110.0, "stage-weighted": 80.0, "rep roll-up: commit": 70.0}, low=70, high=95,
                    point=80, p10=75, p90=120)
        rows, q = bt.score_quarter("2026-Q3", D(2026, 7, 15), s, 100.0)
        by = {r["method"]: r for r in rows}
        self.assertEqual(by["rep call"]["pct_error"], 0.1)
        self.assertEqual(by["stage-weighted"]["error"], -20.0)
        self.assertEqual(by["point estimate"]["forecast"], 80)
        self.assertIsNone(by["category-weighted"]["pct_error"])     # a method the run did not produce
        self.assertFalse(q["in_range"])                             # 100 is above the best case of 95
        self.assertTrue(q["in_band"])
        self.assertFalse(q["below_commit"])

    def test_zero_actual_has_no_percent_error(self):
        rows, _ = bt.score_quarter("Q", D(2026, 1, 1), summary({"rep call": 5.0}), 0.0)
        self.assertEqual(rows[2]["error"], 5.0)
        self.assertIsNone(rows[2]["pct_error"])

    def test_summary_and_closest(self):
        rows = []
        for label, actual, call, stage in (("A", 100, 105, 130), ("B", 200, 150, 210), ("C", 100, 101, 140)):
            r, _ = bt.score_quarter(label, D(2026, 1, 1), summary({"rep call": call, "stage-weighted": stage}), actual)
            rows += r
        m = {x["method"]: x for x in bt.summarise(rows, [{"quarter": q} for q in "ABC"])}
        self.assertEqual(m["rep call"]["closest_in"], 2)
        self.assertEqual(m["stage-weighted"]["closest_in"], 1)
        self.assertAlmostEqual(m["stage-weighted"]["bias"], (0.3 + 0.05 + 0.4) / 3, places=4)
        self.assertEqual(m["stage-weighted"]["worst"], 0.4)
        self.assertIsNone(m["point estimate"]["closest_in"])

    def test_band_result_has_an_interval(self):
        res = bt.band_result([{"in_band": True}, {"in_band": False}, {"in_band": None}], "in_band")
        self.assertEqual((res["quarters"], res["hits"], res["rate"]), (2, 1, 0.5))
        self.assertLess(res["low"], 0.5)
        self.assertGreater(res["high"], 0.5)

    def test_few_quarters_name_no_winner(self):
        methods = [{"method": "rep call", "quarters": 2, "mape": 0.05, "bias": 0.01, "worst": 0.06, "closest_in": 2}]
        lines = bt.verdicts(methods, {"quarters": 0}, {"quarters": 0}, 2)
        self.assertIn("at least 3 are needed", lines[0])
        self.assertFalse(any(x.startswith("Closest") for x in lines))

    def test_overconfident_band_is_called_out(self):
        band = {"quarters": 8, "hits": 2, "rate": 0.25, "low": 0.07, "high": 0.59}
        lines = bt.verdicts([], band, {"quarters": 0}, 8)
        self.assertTrue(any("too confident" in x for x in lines))


class EndToEnd(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(HERE, "backtest.py"), *args], capture_output=True, text=True)

    def test_sample_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.run_cli("--opportunities", os.path.join(SAMPLE, "pipeline_opportunities.csv"),
                             "--targets", os.path.join(SAMPLE, "pipeline_targets.csv"),
                             "--snapshots", os.path.join(SAMPLE, "pipeline_snapshots.csv"),
                             "--forecast-calls", os.path.join(SAMPLE, "pipeline_forecast_calls.csv"),
                             "--as-of", "2026-11-30", "--quarters", "2", "--out", tmp)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(tmp, "backtest_summary.json")) as fh:
                s = json.load(fh)
            self.assertEqual(s["quarters_replayed"], 2)
            self.assertEqual([q["quarter"] for q in s["quarters"]], ["2026-Q2", "2026-Q3"])
            for q in s["quarters"]:
                self.assertGreater(q["actual"], 0)
            with open(os.path.join(tmp, "backtest.csv"), newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 2 * len(bt.METHODS))
            with open(os.path.join(tmp, "backtest.md")) as fh:
                report = fh.read()
            self.assertIn("## Accuracy by method", report)
            self.assertIn("at least 3 are needed", report)
            self.assertFalse(os.path.exists(os.path.join(tmp, "runs")))

    def test_actual_matches_the_quarter_end_run(self):
        """The backtest's actual is the forecast's own 'closed won to date' on the quarter's last day."""
        with tempfile.TemporaryDirectory() as tmp:
            args = ["--opportunities", os.path.join(SAMPLE, "pipeline_opportunities.csv"),
                    "--targets", os.path.join(SAMPLE, "pipeline_targets.csv")]
            p = self.run_cli(*args, "--as-of", "2026-11-30", "--quarters", "1", "--keep-runs", "--out", tmp)
            self.assertEqual(p.returncode, 0, p.stdout)
            with open(os.path.join(tmp, "runs", "2026-Q3", "quarter_end", "pipeline_summary.json")) as fh:
                end = json.load(fh)
            with open(os.path.join(tmp, "backtest_summary.json")) as fh:
                s = json.load(fh)
            won = next(r["amount"] for r in end["forecast"]["current"]["rows"] if r["method"] == "closed won to date")
            self.assertEqual(s["quarters"][0]["actual"], won)
            self.assertTrue(any("no snapshots" in n for n in s["replay_notes"]))

    def test_bad_arguments_are_json_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.run_cli("--opportunities", "x.csv", "--targets", "y.csv", "--as-of", "soon", "--out", tmp)
            self.assertEqual(p.returncode, 2)
            self.assertIn("not a date", json.loads(p.stdout)["error"])
            p = self.run_cli("--opportunities", "missing.csv", "--targets", "y.csv", "--as-of", "2026-11-30",
                             "--quarters", "1", "--out", tmp)
            self.assertEqual(p.returncode, 2)
            self.assertIn("no quarter could be replayed", json.loads(p.stdout)["error"])


if __name__ == "__main__":
    unittest.main()
