#!/usr/bin/env python3
"""Checks on assets/dashboard.js that need node (skipped when node isn't installed):
syntax, the shared format cases, and filtered numbers against an independent recomputation from the CSV."""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dashboard as bd  # noqa: E402

SKILL = os.path.dirname(HERE)
JS = os.path.join(SKILL, "assets", "dashboard.js")
NODE = shutil.which("node")


def node(script, payload):
    p = subprocess.run([NODE, "-e", script], input=json.dumps(payload), capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise AssertionError(p.stderr)
    return json.loads(p.stdout)


RUN = """
const api = require(%s);
let buf = ""; process.stdin.on("data", d => buf += d); process.stdin.on("end", () => {
  const job = JSON.parse(buf); const out = [];
  for (const t of job.tasks) {
    const w = job.widgets[t.w]; const rows = api.applyFilters(w, api.unpack(w.data), t.state);
    out.push(api.tableRows(w, rows).map(r => w.table.map(c => api.cellText(c, r))));
  }
  process.stdout.write(JSON.stringify(out));
});
""" % json.dumps(JS)


class StaticChecks(unittest.TestCase):
    def test_no_html_string_injection_paths(self):
        with open(JS, encoding="utf-8") as fh:
            src = fh.read()
        for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
            self.assertNotIn(bad, src, bad)
        self.assertIsNone(re.search(r"\b(fetch|XMLHttpRequest|WebSocket|sendBeacon)\b", src), "network call in runtime")


@unittest.skipUnless(NODE, "node not installed")
class NodeChecks(unittest.TestCase):
    def test_syntax(self):
        p = subprocess.run([NODE, "--check", JS], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_journey_milestone_hover_uses_the_prepared_deal_gap(self):
        script = """
const api = require(%s); let buf=""; process.stdin.on("data", d => buf += d);
process.stdin.on("end", () => { const ms = JSON.parse(buf);
  process.stdout.write(JSON.stringify([0, 1, 2].map(i => api.milestoneSince(ms, i)))); });""" % json.dumps(JS)
        ms = [{"kind": "first_touch", "date": "2026-01-02", "label": "First touch"},
              {"kind": "closed_won", "date": "2026-01-14", "label": "Closed won"},
              {"kind": "expansion", "date": "2026-04-14", "label": "Expansion", "deal": "E1",
               "since": "90 days after closed won (N1), a different deal from this one (E1)",
               "deal_gap": "E1 took 31 days from its opening (2026-03-14) to its close"}]
        got = node(script, ms)
        self.assertEqual(got[0], {"since": "the first milestone", "dealGap": None, "deal": None})
        self.assertEqual(got[1], {"since": "12 days after first touch", "dealGap": None, "deal": None})
        self.assertEqual(got[2]["since"], ms[2]["since"])
        self.assertEqual(got[2]["dealGap"], ms[2]["deal_gap"])
        self.assertEqual(got[2]["deal"], "E1")

    def test_format_cases_match_python(self):
        with open(os.path.join(HERE, "fixtures", "format_cases.json"), encoding="utf-8") as fh:
            cases = json.load(fh)
        script = """
const api = require(%s); let buf=""; process.stdin.on("data", d => buf += d);
process.stdin.on("end", () => { const c = JSON.parse(buf);
  const ok = c.cases.map(([p, v]) => api.fmt(v, p));
  const bad = c.invalid.map(p => { try { api.fmt(1, p); return "accepted"; } catch (e) { return "rejected"; } });
  process.stdout.write(JSON.stringify({ok, bad})); });""" % json.dumps(JS)
        res = node(script, cases)
        for (pattern, value, expected), got in zip(cases["cases"], res["ok"]):
            self.assertEqual(got, expected, f"{pattern} {value}")
        self.assertEqual(set(res["bad"]), {"rejected"})

    def test_axis_format_matches_python(self):
        from fmt import axis_format
        cases = [["$0,0", 2500000, [0, 500000, 1000000, 1500000, 2000000, 2500000]],
                 ["0.0x", 1, [0, 0.25, 0.5, 0.75, 1]], ["$0,0", 25000, [0, 10000, 20000]],
                 ["0%", 35, [0, 5, 10, 15, 20, 25, 30, 35]], ["$0.0a", 6000000, [0, 1e6, 2e6, 3e6]],
                 ["0,0", 12.5, [0, 2.5, 5, 7.5, 10, 12.5]], ["0,0", 3, None]]
        script = """
const api = require(%s); let buf=""; process.stdin.on("data", d => buf += d);
process.stdin.on("end", () => { const c = JSON.parse(buf);
  process.stdout.write(JSON.stringify(c.map(([p, m, t]) => api.axisFormat(p, m, t)))); });""" % json.dumps(JS)
        got = node(script, cases)
        self.assertEqual(got, [axis_format(p, m, t) for p, m, t in cases])


    def test_bridge_period_line_keeps_the_window_python_wrote(self):
        script = """
const api = require(%s); let buf=""; process.stdin.on("data", d => buf += d);
process.stdin.on("end", () => { const j = JSON.parse(buf);
  process.stdout.write(JSON.stringify(j.map(x => api.periodSummary(x.mt, x.p, "$0,0")))); });""" % json.dumps(JS)
        text = "2026-Q4: NRR 111.2%, GRR 94.6% (trailing 12 months (2026-Q1 to 2026-Q4))."
        got = node(script, [{"p": "2026-Q4", "mt": {"nrr": 1.025, "grr": 0.97, "start": 1, "end": 2, "text": text}},
                            {"p": "2026-Q4", "mt": {"nrr": 1.025, "grr": 0.97, "start": 1000, "end": 2000}}])
        self.assertEqual(got[0], text)
        self.assertTrue(got[1].endswith("ARR went from $1,000 to $2,000."), got[1])


@unittest.skipUnless(NODE, "node not installed")
class LabelLayout(unittest.TestCase):
    """Category labels wrap to two lines before they truncate; crowded value labels drop out."""

    def run_js(self, body, payload):
        script = ("const api = require(%s); let buf=''; process.stdin.on('data', d => buf += d);"
                  "process.stdin.on('end', () => { const c = JSON.parse(buf); %s });") % (json.dumps(JS), body)
        return node(script, payload)

    def test_wrap_label(self):
        cases = [["Uses Stripe", 200], ["Annual recurring revenue band for the account", 120],
                 ["Supercalifragilistic", 60], ["Annual recurring revenue band for the account and more words", 90]]
        got = self.run_js("process.stdout.write(JSON.stringify(c.map(([t, w]) => api.wrapLabel(t, w, 12))));", cases)
        self.assertEqual(got[0], ["Uses Stripe"])
        self.assertEqual(got[1][0], "Annual recurring")
        self.assertEqual(len(got[1]), 2)
        self.assertEqual(got[2], ["Superca…"])
        self.assertTrue(got[3][1].endswith("…"))
        for (text, width), lines in zip(cases, got):
            self.assertLessEqual(len(lines), 2)
            for ln in lines:
                self.assertLessEqual(len(ln) * 12 * 0.58, width + 0.01, ln)

    def test_keep_labels_drops_collisions(self):
        got = self.run_js("process.stdout.write(JSON.stringify(c.map(s => api.keepLabels(s, 4))));",
                          [[[0, 40], [50, 90], [100, 140]], [[0, 60], [30, 90], [100, 140]], []])
        self.assertEqual(got, [[True, True, True], [True, False, True], []])

    def test_keep_labels_by_priority(self):
        got = self.run_js("process.stdout.write(JSON.stringify(api.keepLabels(c.s, 4, c.p)));",
                          {"s": [[0, 60], [30, 90], [100, 140]], "p": [1, 5, 0]})
        self.assertEqual(got, [False, True, True])

    def test_filtered_series_keeps_its_colour(self):
        # the review's repro: colours {C:1, B:2, A:3}; a filter leaves only B in the chart
        w = {"series": ["C", "B", "A"], "colors": {"C": 1, "B": 2, "A": 3}}
        got = self.run_js("process.stdout.write(JSON.stringify([api.seriesFill(c, 'B'), api.seriesFill({series: []}, '')]));", w)
        self.assertEqual(got, ["var(--s2)", "var(--s1)"])


@unittest.skipUnless(NODE, "node not installed")
class FilteredNumbers(unittest.TestCase):
    """Filter in node, recompute the same answer straight from the CSV in plain Python, compare."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-js-")
        self.addCleanup(shutil.rmtree, self.dir)
        self.rows = [
            # rep, segment, stage, discount (one blank), amount, target, day
            ["R1", "Startups", "Lead", "10", "100", "120", "2026-01-15"],
            ["R1", "Startups", "Qualified", "", "60", "120", "2026-02-10"],
            ["R2", "Startups", "Lead", "20", "200", "150", "2026-02-20"],
            ["R2", "Enterprise", "Qualified", "30", "90", "150", "2026-03-05"],
            ["R3", "Enterprise", "Won", "40", "45", "80", "2026-03-25"],
            ["R3", "Enterprise", "Lead", "5", "300", "80", "2026-04-02"],
        ]
        with open(os.path.join(self.dir, "d.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["rep", "segment", "stage", "discount", "amount", "target", "day"])
            w.writerows(self.rows)
        spec = {"title": "T", "filters": [{"column": "segment"}, {"column": "day", "type": "date"}], "widgets": [
            {"type": "hbar", "title": "Mean discount", "data": "d.csv", "x": "rep", "y": "discount", "agg": "mean", "format": "0.0"},
            {"type": "funnel", "title": "Funnel", "data": "d.csv", "step": "stage", "value": "amount", "format": "0,0"},
            {"type": "counter", "title": "Total", "data": "d.csv", "value": "amount", "format": "0,0"},
            {"type": "column", "title": "Max", "data": "d.csv", "x": "rep", "y": "amount", "agg": "max", "format": "0,0"},
        ]}
        page = bd.prepare_page(spec, self.dir)
        self.widgets = bd.page_payload(page)["widgets"]

    def subset(self, segment=None, frm=None, to=None):
        return [r for r in self.rows if (segment is None or r[1] == segment)
                and (frm is None or r[6] >= frm) and (to is None or r[6] <= to)]

    def run_tasks(self, tasks):
        return node(RUN, {"widgets": self.widgets, "tasks": tasks})

    def test_mean_with_blanks_survives_filtering(self):
        out = self.run_tasks([{"w": 0, "state": {}}, {"w": 0, "state": {"f:segment": "Startups"}}])
        for got, seg in zip(out, (None, "Startups")):
            want = {}
            for rep in sorted({r[0] for r in self.subset(seg)}):
                vals = [float(r[3]) for r in self.subset(seg) if r[0] == rep and r[3] != ""]
                want[rep] = f"{sum(vals) / len(vals):.1f}"
            self.assertEqual({r[0]: r[1] for r in got}, want)

    def test_ranked_by_mean_not_sum(self):
        out = self.run_tasks([{"w": 0, "state": {}}])
        # means: R1 10, R2 25, R3 22.5 -> R2, R3, R1 (sums would give R3 first)
        self.assertEqual([r[0] for r in out[0]], ["R2", "R3", "R1"])

    def test_funnel_percentages_after_date_filter(self):
        out = self.run_tasks([{"w": 1, "state": {"f:day": {"from": "2026-02-01", "to": "2026-03-31"}}}])
        sub = self.subset(frm="2026-02-01", to="2026-03-31")
        order = [s for s in ("Lead", "Qualified", "Won") if any(r[2] == s for r in sub)]
        tot = {s: sum(float(r[4]) for r in sub if r[2] == s) for s in order}
        want, first, prev = [], None, None
        for s in order:
            first = tot[s] if first is None else first
            want.append([s, f"{tot[s]:,.0f}", f"{tot[s] / first * 100:.1f}%", f"{(tot[s] / prev * 100) if prev else 100:.1f}%"])
            prev = tot[s]
        self.assertEqual(out[0], want)

    def test_counter_and_max_under_combined_filters(self):
        st = {"f:segment": "Enterprise", "f:day": {"from": "2026-03-01", "to": None}}
        out = self.run_tasks([{"w": 2, "state": st}, {"w": 3, "state": st}])
        sub = self.subset("Enterprise", "2026-03-01")
        self.assertEqual(out[0][0][0], f"{sum(float(r[4]) for r in sub):,.0f}")
        want = {rep: f"{max(float(r[4]) for r in sub if r[0] == rep):,.0f}" for rep in {r[0] for r in sub}}
        self.assertEqual({r[0]: r[1] for r in out[1]}, want)

    def test_python_static_table_matches_node_unfiltered(self):
        out = self.run_tasks([{"w": k, "state": {}} for k in range(4)])
        page_models = self.widgets
        for k, w in enumerate(page_models):
            model = dict(w)
            py = [[bd.cell(model, c, r) for c in model["table"]] for r in bd.display_rows(model)]
            self.assertEqual(py, out[k], w["title"])


if __name__ == "__main__":
    unittest.main()
