#!/usr/bin/env python3
"""The segment explorer tells "tested, none separate" apart from "not tested (reason)".

metrics_separating is 0 in both cases, so the explorer also writes separation_status,
measures_tested and separation_note per option (JSON), a trailing `separation` column in
segment_options.csv, and segments.separation.applied for the applied segmentation on all accounts.
Run: python3 -m unittest -q test_separation_status (from this folder)."""

import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import territories as m  # noqa: E402

DATA = os.path.normpath(os.path.join(HERE, "..", "..", "..", "sample-data"))
HAVE_DATA = os.path.isfile(os.path.join(DATA, "territory_accounts.csv"))


def run(out, *extra, history=True, accounts=None):
    args = ["--accounts", accounts or os.path.join(DATA, "territory_accounts.csv"),
            "--reps", os.path.join(DATA, "territory_reps.csv"),
            "--target", "30000000", "--as-of", "2026-11-15", "--out", out, *extra]
    if history:
        args += ["--history", os.path.join(DATA, "territory_history.csv")]
    with contextlib.redirect_stdout(io.StringIO()):
        code = m.main(args)
    with open(os.path.join(out, "territories_summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)
    with open(os.path.join(out, "segment_options.csv"), encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
        report = fh.read()
    return code, summary, rows, report


@unittest.skipUnless(HAVE_DATA, "pack sample-data not found")
class SeparationStatus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.code, cls.s, cls.rows, cls.report = run(os.path.join(cls.tmp.name, "a"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def opt(self, scope, dim):
        return next(o for o in self.s["segments"]["options"] if o["scope"] == scope and o["dimension"] == dim)

    def row(self, scope, dim):
        return next(r for r in self.rows if r["scope"] == scope and r["dimension"] == dim)

    def test_tested_none_separate(self):
        o = self.opt("all accounts", "region")
        self.assertEqual(o["metrics_separating"], 0)
        self.assertEqual(o["separation_status"], "tested_none_separate")
        self.assertEqual(o["measures_tested"], 4)
        self.assertTrue(self.row("all accounts", "region")["separation"].startswith("tested, none separate"))

    def test_not_tested_carries_the_reason(self):
        o = self.opt("size_band = Enterprise", "zip3")
        self.assertEqual(o["metrics_separating"], 0)   # unchanged: still 0
        self.assertEqual(o["separation_status"], "not_tested")
        self.assertIsNone(o["measures_tested"])
        self.assertIn("fewer than 2 groups", o["separation_note"])
        self.assertTrue(self.row("size_band = Enterprise", "zip3")["separation"].startswith("not tested (fewer"))
        # a dimension with no column says so rather than "fewer than 2 groups"
        self.assertEqual(self.opt("all accounts", "metro")["separation_note"], "no metro column")

    def test_separates(self):
        o = self.opt("all accounts", "size_band")
        self.assertEqual(o["separation_status"], "separates")
        self.assertEqual(self.row("all accounts", "size_band")["separation"], "2 of 4 measures separate")

    def test_csv_column_is_last_and_old_columns_unchanged(self):
        cols = list(self.rows[0])
        self.assertEqual(cols[-1], "separation")
        self.assertEqual(self.row("all accounts", "metro")["metrics_separating"], "0")

    def test_applied_segmentation_summary(self):
        ap = self.s["segments"]["separation"]["applied"]
        self.assertEqual(ap["dimension"], "size_band")
        self.assertEqual(ap["status"], "separates")
        self.assertEqual(ap["measures_tested"], 4)

    def test_report_names_both_kinds(self):
        self.assertIn("Tested, none separate:", self.report)
        self.assertIn("Not tested:", self.report)
        self.assertIn("no metro column (metro)", self.report)

    def test_applied_dimension_tested_none_separate(self):
        with tempfile.TemporaryDirectory() as t:
            code, s, _, report = run(t, "--segment-by", "region")
        ap = s["segments"]["separation"]["applied"]
        self.assertEqual((ap["dimension"], ap["status"]), ("region", "tested_none_separate"))
        self.assertEqual(ap["measures_tested"], 4)
        self.assertIn("segmentation (region) was tested on all accounts and no outcome measure separates", report)

    def test_no_history_is_not_tested(self):
        with tempfile.TemporaryDirectory() as t:
            code, s, rows, report = run(t, history=False)
        ap = s["segments"]["separation"]["applied"]
        self.assertEqual(ap["status"], "not_tested")
        self.assertIsNone(ap["measures_tested"])
        self.assertEqual(ap["note"], "no history")
        self.assertTrue(all(r["separation"].startswith("not tested (") for r in rows))
        self.assertEqual(next(r for r in rows if r["dimension"] == "size_band")["separation"], "not tested (no history)")
        self.assertEqual({r["metrics_separating"] for r in rows}, {""})   # unchanged


    def test_fallback_from_low_coverage_is_not_tested(self):
        """Under min_coverage the peer groups fall back to roster segments, so the applied cut was not tested."""
        with open(os.path.join(DATA, "territory_accounts.csv"), encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for i, r in enumerate(rows):
            if i % 2:
                r["employees"] = ""
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "accounts.csv")
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            code, s, _, report = run(os.path.join(t, "out"), accounts=p)
        ap = s["segments"]["separation"]["applied"]
        self.assertEqual((ap["dimension"], ap["status"]), ("size_band", "not_tested"))
        self.assertIsNone(ap["measures_tested"])
        self.assertIn("minimum", ap["note"])
        self.assertNotIn("The applied segmentation (size_band) was tested", report)

    def test_small_file_named_tier_is_not_tested(self):
        with open(os.path.join(DATA, "territory_accounts.csv"), encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))[:15]
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "accounts.csv")
            with open(p, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            code, s, rows_out, _ = run(os.path.join(t, "out"), accounts=p)
        o = next(o for o in s["segments"]["options"] if o["dimension"] == "named_tier")
        self.assertEqual(o["separation_status"], "not_tested")
        self.assertIn("fewer than 20 companies", o["separation_note"])


if __name__ == "__main__":
    unittest.main()
