#!/usr/bin/env python3
"""Rates carry n and an interval (low, high, n on hbar and column), weighted by n when rows merge; line charts
can mark signal against noise (control: true, XmR limits)."""

import csv
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dashboard as bd  # noqa: E402

JS = os.path.join(os.path.dirname(HERE), "assets", "dashboard.js")
NODE = shutil.which("node")


def node(body, payload):
    script = ("const api = require(%s); let buf=''; process.stdin.on('data', d => buf += d);"
              "process.stdin.on('end', () => { const c = JSON.parse(buf); %s });") % (json.dumps(JS), body)
    p = subprocess.run([NODE, "-e", script], input=json.dumps(payload), capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise AssertionError(p.stderr)
    return json.loads(p.stdout)


def wilson(p, n, z=1.959964):
    """Independent recomputation: the Wilson score interval for a proportion p over n trials."""
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


TABLE = """
const out = c.tasks.map(t => { const w = c.widgets[t.w]; const rows = api.applyFilters(w, api.unpack(w.data), t.state);
  return api.tableRows(w, rows).map(r => w.table.map(col => api.cellText(col, r))); });
process.stdout.write(JSON.stringify(out));
"""


class Work(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-unc-")
        self.addCleanup(shutil.rmtree, self.dir)
        with open(os.path.join(self.dir, "r.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["rep", "segment", "rate_pct", "low_pct", "high_pct", "n"])
            w.writerow(["R1", "A", "50", "40", "60", "100"])
            w.writerow(["R1", "B", "10", "2", "40", "10"])
            w.writerow(["R2", "A", "30", "20", "41", "25"])
        with open(os.path.join(self.dir, "t.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["month", "value"])
            vals = [10, 11, 9, 10, 12, 10, 9, 11, 10, 30, 10, 11]
            for k, v in enumerate(vals):
                w.writerow([f"2026-{k + 1:02d}-01", v])

    def spec(self, widgets, filters=None):
        return {"title": "T", "filters": filters or [], "widgets": widgets}

    def errors(self, widget):
        return bd.validate_spec(self.spec([widget]), self.dir)

    def page(self, widgets, filters=None):
        return bd.page_payload(bd.prepare_page(self.spec(widgets, filters), self.dir))["widgets"]


RATE = {"type": "hbar", "title": "Win rate by rep, 2 reps", "data": "r.csv", "x": "rep", "y": "rate_pct",
        "low": "low_pct", "high": "high_pct", "n": "n", "format": "0.0%"}


class Validation(Work):
    def test_rate_fields_are_checked(self):
        cases = [(dict(RATE, high=None), "low and high"),
                 (dict(RATE, agg="sum"), "weighted"),
                 (dict(RATE, n="nope"), "nope"),
                 (dict(RATE, type="line"), "unknown key"),
                 (dict(RATE, type="column", series="segment"), "series")]
        for w, frag in cases:
            w = {k: v for k, v in w.items() if v is not None}
            with self.subTest(frag=frag):
                errs = self.errors(w)
                self.assertTrue(any(frag in e for e in errs), errs)

    def test_valid_rate_spec(self):
        self.assertEqual(self.errors(RATE), [])
        self.assertEqual(self.errors(dict(RATE, type="column", agg="mean")), [])

    def test_control_needs_a_single_series_line(self):
        ok = {"type": "line", "title": "Value by month, 12 months", "data": "t.csv", "x": "month", "y": "value",
              "control": True}
        self.assertEqual(self.errors(ok), [])
        self.assertTrue(any("control" in e for e in self.errors(dict(ok, control="yes"))))
        self.assertTrue(any("unknown key" in e for e in self.errors(dict(ok, type="hbar"))))


@unittest.skipUnless(NODE, "node not installed")
class WeightedRates(Work):
    def test_rates_merge_weighted_by_n_with_a_pooled_interval(self):
        ws = self.page([RATE], [{"column": "segment"}])
        out = node(TABLE, {"widgets": ws, "tasks": [{"w": 0, "state": {}}, {"w": 0, "state": {"f:segment": "B"}}]})
        p = (50 * 100 + 10 * 10) / 110
        lo, hi = wilson(p / 100, 110)
        r1 = {r[0]: r for r in out[0]}["R1"]
        self.assertEqual(r1[1], f"{p:.1f}%")  # weighted: an unweighted mean would say 30.0%, a sum 60.0%
        self.assertEqual(r1[2], f"{lo * 100:.1f}–{hi * 100:.1f}%")
        self.assertEqual(r1[3], "110")
        r1b = out[1][0]
        self.assertEqual(r1b[:4], ["R1", "10.0%", "2.0–40.0%", "10"])
        self.assertEqual(r1b[4], "small sample")
        r2 = {r[0]: r for r in out[0]}["R2"]
        self.assertEqual(r2[2:5], ["20.0–41.0%", "25", "small sample"])

    def test_static_table_matches_node(self):
        ws = self.page([RATE], [{"column": "segment"}])
        out = node(TABLE, {"widgets": ws, "tasks": [{"w": 0, "state": {}}]})
        m = ws[0]
        self.assertEqual([[bd.cell(m, c, r) for c in m["table"]] for r in bd.display_rows(m)], out[0])

    def test_without_n_a_merged_bar_has_no_interval(self):
        w = {k: v for k, v in RATE.items() if k != "n"}
        w["agg"] = "mean"
        ws = self.page([w], [{"column": "segment"}])
        out = node(TABLE, {"widgets": ws, "tasks": [{"w": 0, "state": {}}]})
        rows = {r[0]: r for r in out[0]}
        self.assertEqual(rows["R1"][2], "")      # two rows merged, no n to pool them
        self.assertEqual(rows["R2"][2], "20.0–41.0%")

    def test_tooltip_text(self):
        ws = self.page([RATE])
        got = node("const w = c[0]; const r = api.tableRows(w, api.unpack(w.data));"
                   "process.stdout.write(JSON.stringify(r.map(x => api.rateText(w, x))));", ws)
        self.assertTrue(any("n=110)" in t for t in got), got)  # R1: two rows pooled
        self.assertTrue(any(t.startswith("30.0% (95% CI 20.0–41.0%, n=25, small sample)") for t in got), got)


@unittest.skipUnless(NODE, "node not installed")
class ControlChart(Work):
    def test_xmr_limits_and_signals(self):
        vals = [10, 11, 9, 10, 12, 10, 9, 11, 10, 30, 10, 11]
        got = node("process.stdout.write(JSON.stringify(api.xmr(c)));", vals)
        mean = sum(vals) / len(vals)
        mr = sum(abs(a - b) for a, b in zip(vals[1:], vals)) / (len(vals) - 1)
        self.assertAlmostEqual(got["mean"], mean, places=6)
        self.assertAlmostEqual(got["hi"], mean + 2.66 * mr, places=6)
        self.assertAlmostEqual(got["lo"], mean - 2.66 * mr, places=6)
        self.assertEqual(got["outside"], [9])
        self.assertEqual(got["verdict"], "change")

    def test_run_of_eight_on_one_side(self):
        vals = [5, 6, 5, 6, 5, 6, 5, 6, 9, 9.5, 9, 9.5, 9, 9.5, 9, 9.5]
        got = node("process.stdout.write(JSON.stringify(api.xmr(c)));", vals)
        self.assertEqual(got["outside"], [])
        self.assertEqual(got["run"], list(range(16)))  # 8 below the mean, then 8 above
        self.assertEqual(got["verdict"], "change")

    def test_noise_is_within_normal_variation_and_short_series_say_so(self):
        got = node("process.stdout.write(JSON.stringify([api.xmr(c.a), api.xmr(c.b)]));",
                   {"a": [10, 11, 9, 10, 12, 10, 9, 11, 10, 11], "b": [1, 2, 3]})
        self.assertEqual(got[0]["verdict"], "within normal variation")
        self.assertEqual(got[1]["verdict"], "too few points")

    def test_python_mirror_gives_the_same_answer(self):
        import xmr
        vals = [10, 11, 9, 10, 12, 10, 9, 11, 10, 30, 10, 11]
        js = node("process.stdout.write(JSON.stringify(api.xmr(c)));", vals)
        py = xmr.xmr(vals)
        for k in ("mean", "lo", "hi"):
            self.assertAlmostEqual(py[k], js[k], places=9)
        self.assertEqual((py["outside"], py["run"], py["verdict"]), (js["outside"], js["run"], js["verdict"]))

    def test_control_line_reaches_the_page_with_its_finding(self):
        w = {"type": "line", "title": "Value by month, 12 months", "data": "t.csv", "x": "month", "y": "value",
             "control": True}
        m = self.page([w])[0]
        self.assertTrue(m["opts"]["control"])
        self.assertTrue(any("change" in n.lower() and "xmr" in n.lower() for n in m["notes"]), m["notes"])


if __name__ == "__main__":
    unittest.main()
