"""The outlier companies: a fast subset runs clean on every change, and the checks behind it can fail."""
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

import c_helpers as h

sys.path.insert(0, os.path.join(h.BENCH, "outliers"))
import run_outliers as ro  # noqa: E402

# the extreme sizes and each CRM layout; the full 25 (bench/README.md) take minutes, mostly the 6,000-deal company
FAST = "pebblefive,goldstreak,drywell,sfdcquirks,hubspotmess,dynamicsint,closeinvert,eurogloba"


class OutlierRun(unittest.TestCase):
    def test_the_fast_companies_pass_every_check(self):
        with tempfile.TemporaryDirectory() as work:
            out = StringIO()
            with redirect_stdout(out):
                code = ro.main(["--work", work, "--slugs", FAST])
            result = json.loads(out.getvalue())
            self.assertEqual((code, result["failures"]), (0, []))
            self.assertEqual(result["total_runs"], 9 * len(FAST.split(",")))


class Checks(unittest.TestCase):
    """Each figure the run compares with the generator's own deals is wrong here once, and is reported."""

    def setUp(self):
        self.truth = {"quirks": ["five_deals_only"], "deals": [
            {"status": "won", "close": "2026-09-30", "currency": "USD", "amount": 500.0},
            {"status": "lost", "close": "2025-10-01", "currency": "USD", "amount": 100.0},
            {"status": "won", "close": "2026-10-01", "currency": "USD", "amount": 900.0},      # after the window
            {"status": "open", "close": "2026-12-31", "currency": "USD", "amount": 300.0},
            {"status": "open", "close": "2027-01-01", "currency": "USD", "amount": 7.0}]}      # next quarter
        self.summary = {"win_rate": {"won": 1, "lost": 0, "no_decision": 1, "used_small_sample": True},
                        "coverage": {"current": {"open_pipeline": 300.0}}}

    def errs(self, skill="pipeline-forecast"):
        return ro.check_against_truth(skill, self.summary, self.truth, 1)

    def test_right_figures_pass(self):
        self.assertEqual(self.errs(), [])

    def test_each_wrong_figure_is_reported(self):
        for path, value, words in ((("win_rate", "won"), 2, "won in the window"),
                                   (("win_rate", "no_decision"), 0, "lost in the window"),
                                   (("win_rate", "used_small_sample"), False, "small sample")):
            with self.subTest(words):
                self.setUp()
                self.summary[path[0]][path[1]] = value
                self.assertEqual(len(self.errs()), 1)
                self.assertIn(words, self.errs()[0])

    def test_an_amount_read_in_cents_is_reported(self):
        self.summary["coverage"]["current"]["open_pipeline"] = 30000.0
        self.assertIn("open pipeline", self.errs()[0])

    def test_stage_conversion_deals_are_counted(self):
        self.summary = {"deals": {"open": 2, "in_scope": 4, "closed_outside_window": 1}}
        self.assertEqual(self.errs("stage-conversion"), [])
        self.summary["deals"]["open"] = 3
        self.assertEqual(len(self.errs("stage-conversion")), 1)


if __name__ == "__main__":
    unittest.main()
