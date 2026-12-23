"""A widget that names a wiki metric is held to its definition: rates are never added, balances never
added across dates, unknown names refused. A widget without a metric behaves as before."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import build_dashboard as bd
import metric_guard as mg

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build_dashboard.py")


class Guard(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-metric-")
        self.addCleanup(shutil.rmtree, self.dir)
        self.csv("nrr.csv", "quarter,segment,nrr_pct\n2026-03-31,SMB,104\n2026-03-31,Enterprise,112\n"
                            "2026-06-30,SMB,101\n2026-06-30,Enterprise,115\n")
        self.csv("nrr_total.csv", "quarter,nrr_pct\n2026-03-31,108\n2026-06-30,109\n")
        self.csv("rpo.csv", "as_of,contract,rpo\n2026-10-31,A,100\n2026-10-31,B,50\n2026-11-30,A,90\n"
                            "2026-11-30,B,55\n")
        self.csv("bookings.csv", "month,region,amount\n2026-10-01,East,10\n2026-10-01,West,5\n"
                                 "2026-11-01,East,7\n")

    def csv(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8") as fh:
            fh.write(text)

    def spec(self, *widgets, filters=None):
        return {"title": "T", "as_of": "2026-12-01", "source": "test", "filters": filters or [],
                "widgets": [dict(w, title=w.get("title", "A finding, 1"), id=w.get("id", "w-%d" % i))
                            for i, w in enumerate(widgets)]}

    def errors(self, *widgets, filters=None):
        return bd.validate_spec(self.spec(*widgets, filters=filters), self.dir)

    def test_names_resolve_by_slug_id_title_or_synonym(self):
        for name in ("net-revenue-retention", "Net revenue retention", "NRR"):
            rec, err = mg.resolve(name)
            self.assertIsNone(err, name)
            self.assertEqual(rec["slug"], "net-revenue-retention")
        rec, _ = mg.resolve("revops.revops-operating-system.arr_bridge")
        self.assertEqual(rec["slug"], "arr-bridge")

    def test_an_unknown_metric_is_refused_with_the_closest_names(self):
        errs = self.errors({"type": "line", "data": "nrr_total.csv", "x": "quarter", "y": "nrr_pct",
                            "metric": "net-revenue-retension"})
        self.assertTrue(any("not in the wiki's metric list" in e and "net-revenue-retention" in e for e in errs),
                        errs)

    def test_a_rate_with_one_row_per_point_passes(self):
        self.assertEqual(self.errors({"type": "line", "data": "nrr_total.csv", "x": "quarter", "y": "nrr_pct",
                                      "format": "0%", "metric": "NRR"}), [])

    def test_a_rate_split_by_segment_with_one_row_per_point_and_series_passes(self):
        self.assertEqual(self.errors({"type": "line", "data": "nrr.csv", "x": "quarter", "y": "nrr_pct",
                                      "series": "segment", "metric": "NRR"}), [])

    def test_a_rate_that_the_chart_would_add_across_segments_is_refused(self):
        # no series: the two segments' NRR land on one point per quarter and would be added (216%)
        errs = self.errors({"type": "column", "data": "nrr.csv", "x": "quarter", "y": "nrr_pct",
                            "metric": "NRR"})
        self.assertTrue(any("can't be added up" in e and "2 bar(s)" in e for e in errs), errs)

    def test_a_rate_split_only_by_a_filter_column_is_refused(self):
        # the page re-adds rows across the filter's values when the filter is cleared
        errs = self.errors({"type": "line", "data": "nrr.csv", "x": "quarter", "y": "nrr_pct", "metric": "NRR"},
                           filters=[{"column": "segment"}])
        self.assertTrue(any("can't be added up" in e for e in errs), errs)

    def test_explicit_sum_and_stacking_of_a_rate_are_refused(self):
        errs = self.errors({"type": "stacked_column", "data": "nrr.csv", "x": "quarter", "y": "nrr_pct",
                            "series": "segment", "agg": "sum", "metric": "NRR"})
        self.assertTrue(any("agg 'sum' would add it" in e for e in errs), errs)
        self.assertTrue(any("stacks values" in e for e in errs), errs)

    def test_a_rate_tile_over_several_rows_is_refused_and_mean_is_allowed(self):
        tile = {"type": "counter", "data": "nrr.csv", "value": "nrr_pct", "metric": "NRR"}
        self.assertTrue(any("the tile would add several rows" in e for e in self.errors(tile)))
        self.assertEqual(self.errors(dict(tile, agg="mean")), [])

    def test_a_balance_tile_under_a_date_filter_is_refused(self):
        errs = self.errors({"type": "counter", "data": "rpo.csv", "value": "rpo",
                            "metric": "remaining-performance-obligations"},
                           filters=[{"column": "as_of", "type": "date"}])
        self.assertTrue(any("is a balance" in e and "'as_of'" in e for e in errs), errs)

    def test_a_balance_over_its_date_axis_passes(self):
        self.assertEqual(self.errors({"type": "line", "data": "rpo.csv", "x": "as_of", "y": "rpo",
                                      "metric": "remaining-performance-obligations"},
                                     filters=[{"column": "as_of", "type": "date"}]), [])

    def test_an_additive_total_adds_freely(self):
        self.assertEqual(self.errors({"type": "column", "data": "bookings.csv", "x": "month", "y": "amount",
                                      "metric": "bookings-billings-revenue"},
                                     filters=[{"column": "region"}]), [])

    def test_a_text_widget_names_no_metric(self):
        errs = self.errors({"type": "text", "text": "x", "metric": "NRR"})
        self.assertTrue(any("text widget shows no metric" in e for e in errs), errs)

    def test_folding_into_other_follows_the_definition_not_the_format(self):
        nrr, _ = mg.resolve("NRR")
        bookings, _ = mg.resolve("bookings-billings-revenue")
        # a rate formatted as a plain number would be folded by the format rule; the definition says no
        self.assertTrue(bd.additive("sum", "0,0"))
        self.assertFalse(bd.additive("sum", "0,0", nrr))
        self.assertTrue(bd.additive("sum", "$0,0", bookings))

    def test_the_build_names_the_definition_on_the_card_and_in_stdout(self):
        with open(os.path.join(self.dir, "d.json"), "w", encoding="utf-8") as fh:
            json.dump(self.spec({"type": "line", "data": "nrr_total.csv", "x": "quarter", "y": "nrr_pct",
                                 "format": "0%", "metric": "NRR", "id": "nrr-trend"}), fh)
        out = os.path.join(self.dir, "out")
        p = subprocess.run([sys.executable, BUILD, "--spec", os.path.join(self.dir, "d.json"), "--out", out],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(json.loads(p.stdout)["metrics"], {"nrr-trend": "net-revenue-retention"})
        with open(os.path.join(out, "dashboard.html"), encoding="utf-8") as fh:
            self.assertIn("as defined in the RevOps wiki (metric net-revenue-retention)", fh.read())

    def test_every_metric_in_the_extract_has_a_known_additivity(self):
        recs, _ = mg.load()
        self.assertGreater(len(recs), 50)
        self.assertTrue({r["additivity"] for r in recs} <= {"additive", "balance", "non_additive"})


class Shape(unittest.TestCase):
    """Data that doesn't fit its chart gets a note; the chart is still drawn as asked."""

    def test_a_line_over_categories_says_so(self):
        notes = bd.shape_notes("line", "category", ["Prospect", "Demo", "Won"], {"Prospect": 3, "Demo": 2, "Won": 1})
        self.assertTrue(any("aren't dates" in n for n in notes), notes)

    def test_a_line_over_years_or_dates_is_quiet(self):
        self.assertEqual(bd.shape_notes("line", "category", ["2024", "2025"], {"2024": 1, "2025": 2}), [])
        for labels in (["2025-Q1", "2025-Q2"], ["Q1 2026", "Q2 2026"], ["FY25", "FY26"], ["2026-H1", "2026-H2"],
                       ["Jan 2026", "Feb 2026"]):
            self.assertEqual(bd.shape_notes("line", "category", labels, {x: 1 for x in labels}), [], labels)
        self.assertEqual(bd.shape_notes("line", "time", ["2026-01-01", "2026-02-01"],
                                        {"2026-01-01": 1, "2026-02-01": 2}), [])

    def test_one_point_or_one_bar_says_a_tile_reads_better(self):
        self.assertTrue(any("only one point" in n for n in bd.shape_notes("line", "time", ["2026-01-01"],
                                                                           {"2026-01-01": 5})))
        self.assertTrue(any("only one bar" in n for n in bd.shape_notes("hbar", "category", ["East"], {"East": 5})))
        self.assertEqual(bd.shape_notes("hbar", "category", ["East", "West"], {"East": 5, "West": 1}), [])


if __name__ == "__main__":
    unittest.main()
