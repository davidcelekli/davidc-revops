#!/usr/bin/env python3
"""Second review: one day/month rule for charts, and quarter labels that carry FY when the year doesn't start in January.
Run: python3 -m unittest test_review3 (from this folder)."""

import datetime as dt
import json
import os
import tempfile
import unittest

import build_dashboard as bd
import presets
import revenue_types as rt
import tables


def page(rows, widget, **top):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "x.csv"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(",".join(r) for r in rows))
        with open(os.path.join(d, "dashboard.json"), "w", encoding="utf-8") as fh:
            json.dump({"title": "T", **top, "widgets": [{"title": "W", "data": "x.csv", **widget}]}, fh)
        out = bd.prepare_page(bd.load_json(os.path.join(d, "dashboard.json")), d, 8)
        return out["widgets"][0]


LINE = {"type": "line", "x": "day", "y": "v"}


def days(*vals):
    return [["day", "v"]] + [[v, "5"] for v in vals]


class Order(unittest.TestCase):
    def tearDown(self):
        tables.DATE_ORDER = "auto"

    def test_rule(self):
        self.assertIsNone(tables.day_first(["25/12/2026", "12/26/2026", "03/04/2026"]))
        self.assertTrue(tables.day_first(["25/12/2026", "26/12/2026", "27/12/2026", "12/28/2026"]))
        self.assertIsNone(tables.to_date("03/04/2026", None))
        self.assertEqual(tables.to_date("25/12/2026", None), dt.date(2026, 12, 25))

    def test_an_undecided_axis_keeps_the_labels_and_says_so(self):
        w = page(days("25/01/2026", "01/26/2026", "03/04/2026"), LINE)
        self.assertIn("Say which comes first, the day or the month", " ".join(w["notes"]))
        self.assertIn("03/04/2026", json.dumps(w["data"]))

    def test_the_setting_settles_it(self):
        w = page(days("25/01/2026", "26/01/2026", "03/04/2026"), LINE)
        self.assertEqual(w["notes"], [])
        w = page(days("05/01/2026", "06/01/2026", "03/04/2026"), LINE, date_order="dmy")
        self.assertIn("2026-04-03", json.dumps(w["data"]))

    def test_pacing_reads_day_first_bookings(self):
        rows = [["close", "won"]] + [[f"{d:02d}/{m:02d}/2026", "10"] for m in range(1, 7) for d in (3, 14, 25)]
        w = page(rows, {"type": "pacing", "x": "close", "y": "won"}, as_of="2026-05-20")
        self.assertIn("2026-Q2", json.dumps(w["opts"]))
        self.assertAlmostEqual(rt.tables.to_num("10"), 10)
        with self.assertRaises(bd.SpecError):
            page([["close", "won"], ["25/01/2026", "5"], ["01/26/2026", "5"], ["03/04/2026", "5"]],
                 {"type": "pacing", "x": "close", "y": "won"})


class DateColumns(unittest.TestCase):
    def table(self, **cols):
        n = len(next(iter(cols.values())))
        return {"columns": list(cols), "rows": [{c: v[i] for c, v in cols.items()} for i in range(n)]}

    def test_codes_and_versions_are_left_as_written(self):
        t = self.table(close=["25/03/2026", "26/03/2026", "03/04/2026"], code=["12-34-56", "01-02-03", "99-88-77"],
                       version=["1.2.10", "3.4.11", "2.13.20"], note=["see 1", "12/26/2026", "x"])
        got = rt._one_order(t, "x.csv")
        self.assertEqual([r["close"] for r in got["rows"]], ["2026-03-25", "2026-03-26", "2026-04-03"])
        for c in ("code", "version", "note"):
            self.assertEqual([r[c] for r in got["rows"]], t["rows"] and [r[c] for r in t["rows"]], c)

    def test_they_do_not_refuse_a_chart(self):
        t = self.table(day=["2026-03-25", "2026-03-26"], version=["1.13.10", "13.1.10"])
        self.assertEqual(rt._one_order(t, "x.csv"), t)

    def test_german_short_dates_under_a_date_header(self):
        t = self.table(close_date=["25.03.26", "03.04.26"])
        self.assertEqual([r["close_date"] for r in rt._one_order(t, "x.csv")["rows"]], ["2026-03-25", "2026-04-03"])


class FiscalLabels(unittest.TestCase):
    def test_fy_only_when_the_year_starts_in_another_month(self):
        self.assertEqual(rt.quarter_label(dt.date(2026, 11, 3), 2), "FY2027-Q4")
        self.assertEqual(rt.quarter_label(dt.date(2026, 11, 3)), "2026-Q4")

    def test_both_spellings_are_the_same_quarter(self):
        self.assertTrue(rt.same_period("FY2027-Q4", "2027-Q4"))
        self.assertFalse(rt.same_period("FY2027-Q4", "2027-Q3"))
        self.assertEqual(presets.quarter_elapsed("FY2027-Q4", "2026-11-15", 2), presets.quarter_elapsed("2027-Q4", "2026-11-15", 2))
        self.assertIsNotNone(presets.quarter_elapsed("FY2027-Q4", "2026-11-15", 2))


if __name__ == "__main__":
    unittest.main()
