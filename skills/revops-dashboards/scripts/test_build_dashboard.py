#!/usr/bin/env python3
"""Tests for build_dashboard.py: spec validation, grid placement, escaping, folding, size, assets."""

import csv
import datetime as dt
import random
import hashlib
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
TEMPLATE = os.path.join(SKILL, "templates", "dashboard.json")
SCRIPT = os.path.join(HERE, "build_dashboard.py")
D3_SHA256 = "f2094bbf6141b359722c4fe454eb6c4b0f0e42cc10cc7af921fc158fceb86539"


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        for r in rows:
            w.writerow(r)


class Workdir(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-test-")
        self.addCleanup(shutil.rmtree, self.dir)
        write_csv(os.path.join(self.dir, "q.csv"), [
            ["quarter", "segment", "amount", "target"],
            ["2026-Q1", "Startups", "100", "120"], ["2026-Q1", "Enterprise", "300", "250"],
            ["2026-Q2", "Startups", "140", "120"], ["2026-Q2", "Enterprise", "280", "250"],
        ])

    def spec(self, widgets, **top):
        s = {"title": "Test dashboard", "as_of": "2026-11-30", "widgets": widgets}
        s.update(top)
        path = os.path.join(self.dir, "dashboard.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(s, fh)
        return path

    def run_cli(self, *args):
        p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr

    def build_ok(self, path, *extra):
        out = os.path.join(self.dir, "out")
        code, stdout, stderr = self.run_cli("--spec", path, "--out", out, *extra)
        self.assertEqual(code, 0, stdout + stderr)
        with open(os.path.join(out, "dashboard.html"), encoding="utf-8") as fh:
            return fh.read(), json.loads(stdout)

    def build_err(self, path):
        code, stdout, stderr = self.run_cli("--spec", path, "--out", os.path.join(self.dir, "out"))
        self.assertEqual(code, 1, stdout)
        self.assertNotIn("Traceback", stderr)
        return json.loads(stdout)


COL = {"type": "column", "title": "Amount by quarter", "data": "q.csv", "x": "quarter", "y": "amount",
       "format": "$0,0"}


class SpecValidation(Workdir):
    def test_review_shapes_are_named_errors(self):
        # each of these used to crash with "unexpected error" or pass silently
        cases = [({"x": ["quarter"]}, "x"), ({"y": 5}, "y"), ({"highlight": "Startups", "type": "hbar"}, "highlight"),
                 ({"band": [1, True], "type": "hbar"}, "band"), ({"totals": "x", "type": "waterfall"}, "totals"),
                 ({"position": {"sizeX": 6, "sizeY": 100000}}, "sizeY"),
                 ({"y": [f"c{i}" for i in range(9)]}, "8")]
        for extra, word in cases:
            w = dict(COL, **extra)
            err = self.build_err(self.spec([w]))
            self.assertIn(word, err["error"], (extra, err))
            self.assertNotIn("unexpected", err["error"])
        t = {"type": "table", "title": "T", "data": "q.csv", "columns": "amount"}
        self.assertIn("columns", self.build_err(self.spec([t]))["error"])

    def test_date_filter_needs_dates(self):
        err = self.build_err(self.spec([COL], filters=[{"column": "segment", "type": "date"}]))
        self.assertIn("date", err["error"])

    def test_data_path_stays_inside_the_spec_folder(self):
        os.makedirs(os.path.join(self.dir, "sub"))
        shutil.copy(os.path.join(self.dir, "q.csv"), os.path.join(self.dir, "outside.csv"))
        path = os.path.join(self.dir, "sub", "dashboard.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"title": "T", "widgets": [dict(COL, data="../outside.csv")]}, fh)
        err = self.build_err(path)
        self.assertIn("inside", err["error"])

    def test_empty_file_says_empty(self):
        open(os.path.join(self.dir, "blank.csv"), "w").close()
        err = self.build_err(self.spec([dict(COL, data="blank.csv")]))
        self.assertIn("is empty", err["error"])
        with open(os.path.join(self.dir, "wide.csv"), "w", encoding="utf-16") as fh:
            fh.write("quarter,amount\n2026-Q1,5\n")
        err = self.build_err(self.spec([dict(COL, data="wide.csv")]))
        self.assertIn("UTF-16", err["error"])

    def test_argument_errors_are_json_exit_1(self):
        code, out, err = self.run_cli("--spec", "x.json")
        self.assertEqual(code, 1, err)
        self.assertIn("error", json.loads(out))

    def test_d3_licence_notice_is_inlined(self):
        html, _ = self.build_ok(self.spec([COL]))
        self.assertIn("Permission to use, copy, modify, and/or distribute this software", html)

    def test_valid_spec_builds(self):
        html, summary = self.build_ok(self.spec([COL]))
        self.assertIn("Amount by quarter", html)
        self.assertEqual(summary["widgets"], 1)

    def test_unknown_top_level_key(self):
        err = self.build_err(self.spec([COL], colour="red"))
        self.assertIn("colour", err["error"])

    def test_unknown_widget_key_names_widget(self):
        err = self.build_err(self.spec([dict(COL, colour="red")]))
        self.assertIn("colour", err["error"])
        self.assertIn("Amount by quarter", err["error"])

    def test_unknown_type(self):
        err = self.build_err(self.spec([dict(COL, type="pie")]))
        self.assertIn("pie", err["error"])

    def test_missing_file(self):
        err = self.build_err(self.spec([dict(COL, data="nope.csv")]))
        self.assertIn("nope.csv", err["error"])

    def test_missing_column_lists_available(self):
        err = self.build_err(self.spec([dict(COL, y="revenue")]))
        self.assertIn("revenue", err["error"])
        self.assertIn("amount", err["error"])

    def test_missing_required_field(self):
        w = dict(COL)
        del w["y"]
        err = self.build_err(self.spec([w]))
        self.assertIn("'y'", err["error"])

    def test_bad_format(self):
        err = self.build_err(self.spec([dict(COL, format="#,##0")]))
        self.assertIn("#,##0", err["error"])

    def test_grid_out_of_bounds(self):
        err = self.build_err(self.spec([dict(COL, position={"col": 8, "row": 0, "sizeX": 6, "sizeY": 8})]))
        self.assertIn("12", err["error"])

    def test_grid_overlap(self):
        a = dict(COL, position={"col": 0, "row": 0, "sizeX": 6, "sizeY": 8})
        b = dict(COL, title="Second", position={"col": 3, "row": 2, "sizeX": 6, "sizeY": 8})
        err = self.build_err(self.spec([a, b]))
        self.assertIn("overlap", err["error"])

    def test_grid_too_small_for_type(self):
        err = self.build_err(self.spec([dict(COL, position={"col": 0, "row": 0, "sizeX": 6, "sizeY": 2})]))
        self.assertIn("sizeY", err["error"])

    def test_all_errors_listed(self):
        err = self.build_err(self.spec([dict(COL, y="nope"), dict(COL, title="B", format="bad")]))
        self.assertGreaterEqual(len(err["errors"]), 2)

    def test_not_json(self):
        path = os.path.join(self.dir, "bad.json")
        with open(path, "w") as fh:
            fh.write("{not json")
        err = self.build_err(path)
        self.assertIn("JSON", err["error"])

    def test_data_path_cannot_escape_with_absolute_path(self):
        err = self.build_err(self.spec([dict(COL, data=os.path.join(self.dir, "q.csv"))]))
        self.assertIn("relative", err["error"])


class GridPlacement(unittest.TestCase):
    def test_redash_defaults_and_auto_placement(self):
        ws = [{"type": "line"}, {"type": "column"}, {"type": "counter"}, {"type": "table"}, {"type": "text"}]
        pos = bd.place_widgets(ws)
        # charts default to 6 x 8, side by side; a counter is 4 x 5 and goes under the first free columns
        self.assertEqual(pos[0], {"col": 0, "row": 0, "sizeX": 6, "sizeY": 8})
        self.assertEqual(pos[1], {"col": 6, "row": 0, "sizeX": 6, "sizeY": 8})
        self.assertEqual(pos[2], {"col": 0, "row": 8, "sizeX": 4, "sizeY": 5})
        self.assertEqual(pos[3]["sizeX"], 6)
        self.assertEqual(pos[3]["row"], 8)
        self.assertEqual(pos[3]["col"], 4)
        # columns 4-9 end at row 22 under the 14-row table, so every 6-wide slot starts at 22
        self.assertEqual(pos[4], {"col": 0, "row": 22, "sizeX": 6, "sizeY": 3})

    def test_explicit_positions_kept_and_others_fill_around(self):
        ws = [{"type": "counter", "position": {"col": 0, "row": 0, "sizeX": 12, "sizeY": 4}}, {"type": "line"}]
        pos = bd.place_widgets(ws)
        self.assertEqual(pos[0], {"col": 0, "row": 0, "sizeX": 12, "sizeY": 4})
        self.assertEqual(pos[1], {"col": 0, "row": 4, "sizeX": 6, "sizeY": 8})

    def test_partial_position_uses_type_defaults(self):
        pos = bd.place_widgets([{"type": "line", "position": {"sizeX": 12}}])
        self.assertEqual(pos[0], {"col": 0, "row": 0, "sizeX": 12, "sizeY": 8})


class Escaping(Workdir):
    EVIL = '</script><script>alert(1)</script><img src=x onerror=alert(2)>&amp;\u2028<!--x'

    def test_data_values_cannot_break_out(self):
        write_csv(os.path.join(self.dir, "evil.csv"), [["name", "amount"], [self.EVIL, "5"], ["ok", "7"]])
        w = {"type": "hbar", "title": "Names " + self.EVIL, "so_what": self.EVIL, "data": "evil.csv",
             "x": "name", "y": "amount"}
        html, _ = self.build_ok(self.spec([w], subtitle=self.EVIL))
        # the only script closers are the real ones
        self.assertEqual(html.count("</script>"), html.count("<script"))
        self.assertNotIn("<script>alert", html)
        self.assertNotIn("<img src=x", html)
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", html)
        # the embedded JSON round-trips to the exact value
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        data = json.loads(m.group(1))
        names = [r[0] for r in data["widgets"][0]["data"]["rows"]]
        self.assertIn(self.EVIL, names)
        self.assertNotIn(" ", m.group(1))

    def test_text_widget_markup_is_escaped(self):
        w = {"type": "text", "title": "Notes", "text": "**Bold** and <b onclick=x>raw</b>\n- item"}
        html, _ = self.build_ok(self.spec([w]))
        self.assertIn("<strong>Bold</strong>", html)
        self.assertIn("&lt;b onclick=x&gt;raw&lt;/b&gt;", html)
        self.assertIn("<li>item</li>", html)


class Labels(Workdir):
    def test_humanize_sentence_case_with_acronyms(self):
        cases = {"cv_before": "CV before", "potential_vs_mean": "Potential vs mean", "arr": "ARR",
                 "naics_3": "NAICS 3", "icp_score": "ICP score", "iv": "IV", "required_approver": "Required approver",
                 "deal_id": "Deal ID", "Close date": "Close date"}
        for raw, want in cases.items():
            self.assertEqual(bd.humanize(raw), want, raw)

    def test_table_headers_are_humanized_unless_labelled(self):
        w = {"type": "table", "title": "T", "data": "q.csv", "columns": ["quarter", {"field": "amount", "label": "Booked"}]}
        html, _ = self.build_ok(self.spec([w]))
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        cols = json.loads(m.group(1))["widgets"][0]["table"]
        self.assertEqual([c["label"] for c in cols], ["Quarter", "Booked"])


class NewOptions(Workdir):
    def payload(self, w):
        html, _ = self.build_ok(self.spec([w]))
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        return json.loads(m.group(1))["widgets"][0]

    def test_counter_elapsed_share_reaches_the_page(self):
        w = {"type": "counter", "title": "Won so far", "data": "q.csv", "value": "amount", "target": "target",
             "elapsed": 0.66}
        self.assertEqual(self.payload(w)["opts"]["elapsed"], 0.66)
        self.assertEqual(self.payload(w)["opts"]["period_label"], "period")
        w["period_label"] = "quarter"
        self.assertEqual(self.payload(w)["opts"]["period_label"], "quarter")

    def test_histogram_markers_reach_the_page_and_widen_the_range(self):
        w = {"type": "histogram", "title": "Spread", "data": "q.csv", "value": "amount",
             "markers": [{"value": 500, "label": "Cutoff"}]}
        o = self.payload(w)["opts"]
        self.assertEqual(o["markers"], [{"value": 500.0, "label": "Cutoff"}])
        self.assertGreaterEqual(o["edges"][-1], 500)  # beyond the data's 300, still drawn

    def test_histogram_markers_are_checked(self):
        for bad in ([{"value": "70", "label": "x"}], [{"value": 70}], {"value": 70, "label": "x"},
                    [{"value": 70, "label": "x", "color": "red"}], [{"value": 1, "label": "a"}] * 5):
            w = {"type": "histogram", "title": "Spread", "data": "q.csv", "value": "amount", "markers": bad}
            self.assertIn("markers", self.build_err(self.spec([w]))["error"])

    def test_counter_elapsed_must_be_a_share(self):
        w = {"type": "counter", "title": "Won", "data": "q.csv", "value": "amount", "elapsed": 1.5}
        self.assertIn("elapsed", self.build_err(self.spec([w]))["error"])

    def test_diverging_labels_and_grouped_band(self):
        h = {"type": "hbar", "title": "Gap", "data": "q.csv", "x": "segment", "y": "amount", "diverging": True,
             "diverging_labels": ["Below mean", "Above mean"]}
        self.assertEqual(self.payload(h)["opts"]["diverging_labels"], ["Below mean", "Above mean"])
        g = {"type": "grouped_bar", "title": "G", "data": "q.csv", "x": "quarter", "y": "amount", "series": "segment",
             "horizontal": True, "band": [-15, 15]}
        self.assertEqual(self.payload(g)["opts"]["band"], [-15, 15])

    def test_diverging_labels_need_two_strings(self):
        h = {"type": "hbar", "title": "Gap", "data": "q.csv", "x": "segment", "y": "amount", "diverging_labels": ["x"]}
        self.assertIn("diverging_labels", self.build_err(self.spec([h]))["error"])

    def test_legend_sits_above_the_plot(self):
        g = {"type": "grouped_bar", "title": "G", "data": "q.csv", "x": "quarter", "y": "amount", "series": "segment"}
        html, _ = self.build_ok(self.spec([g]))
        self.assertLess(html.index('<div class="legend"'), html.index('<div class="plot"'))


class OtherFolding(Workdir):
    def test_more_than_eight_series_fold_into_other(self):
        rows = [["month", "source", "amount"]]
        for i in range(12):
            rows.append(["2026-01", f"S{i:02d}", str(100 - i)])
            rows.append(["2026-02", f"S{i:02d}", str(100 - i)])
        write_csv(os.path.join(self.dir, "src.csv"), rows)
        w = {"type": "stacked_column", "title": "By source", "data": "src.csv", "x": "month", "y": "amount",
             "series": "source"}
        html, _ = self.build_ok(self.spec([w]))
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        wd = json.loads(m.group(1))["widgets"][0]
        self.assertEqual(wd["series"], [f"S{i:02d}" for i in range(7)] + ["Other"])
        self.assertEqual(wd["colors"]["Other"], "other")
        self.assertEqual(wd["colors"]["S00"], 1)
        cols = wd["data"]["cols"]
        other = [r for r in wd["data"]["rows"] if r[cols.index("series")] == "Other" and r[cols.index("x")] == "2026-01"]
        self.assertEqual(other[0][cols.index("y")], sum(100 - i for i in range(7, 12)))
        self.assertTrue(any("Other" in n for n in wd["notes"]))

    def test_scatter_caps_at_three_series(self):
        rows = [["a", "b", "grp"]] + [[str(i), str(i * 2), f"G{i % 5}"] for i in range(50)]
        write_csv(os.path.join(self.dir, "sc.csv"), rows)
        w = {"type": "scatter", "title": "Scatter", "data": "sc.csv", "x": "a", "y": "b", "series": "grp"}
        html, _ = self.build_ok(self.spec([w]))
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        wd = json.loads(m.group(1))["widgets"][0]
        self.assertEqual(len(wd["series"]), 3)
        self.assertEqual(wd["series"][-1], "Other")

    def payload_widget(self, w, name, rows):
        write_csv(os.path.join(self.dir, name), rows)
        html, _ = self.build_ok(self.spec([w]))
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        return json.loads(m.group(1))["widgets"][0]

    def test_bars_from_raw_rows_fold_their_sum_into_other(self):
        rows = [["rep", "amount"]] + [[f"R{i % 25:02d}", "10"] for i in range(50)]
        wd = self.payload_widget({"type": "hbar", "title": "By rep", "data": "raw.csv", "x": "rep", "y": "amount"},
                                 "raw.csv", rows)
        self.assertEqual(wd["opts"]["xOrder"][-1], "Other")
        cols = wd["data"]["cols"]
        other = sum(r[cols.index("y")] for r in wd["data"]["rows"] if r[cols.index("x")] == "Other")
        self.assertEqual(other, 6 * 20)  # 6 reps folded, 2 rows of 10 each

    def test_one_value_per_bar_is_cut_not_summed(self):
        # a score per attribute: summing the tail into "Other" would invent a number
        rows = [["attr", "iv"]] + [[f"A{i:02d}", str(round(1 - i / 30, 3))] for i in range(25)]
        wd = self.payload_widget({"type": "hbar", "title": "IV", "data": "iv.csv", "x": "attr", "y": "iv", "limit": 10},
                                 "iv.csv", rows)
        self.assertNotIn("Other", wd["opts"]["xOrder"])
        self.assertEqual(len(wd["opts"]["xOrder"]), 10)
        self.assertTrue(any("top 10 of 25" in n for n in wd["notes"]))

    def rate_rows(self):
        rows = [["month", "rep", "win_rate_pct"]]
        for m in ("2026-01-01", "2026-02-01"):
            for i in range(10):
                rows.append([m, f"R{i:02d}", str(20 + i)])
        return rows

    def test_rate_series_are_never_added_into_other(self):
        # the review's repro: one win rate per rep and month, default sum, a % format
        for extra in ({}, {"agg": "mean"}):
            w = dict({"type": "line", "title": "Win rate", "data": "rates.csv", "x": "month", "y": "win_rate_pct",
                      "series": "rep", "format": "0%"}, **extra)
            wd = self.payload_widget(w, "rates.csv", self.rate_rows())
            self.assertNotIn("Other", wd["series"], extra)
            self.assertEqual(len(wd["series"]), 8)
            cols = wd["data"]["cols"]
            ys = [r[cols.index("y")] for r in wd["data"]["rows"]]
            self.assertLessEqual(max(ys), 29)
            self.assertTrue(any("2 more series are not shown" in n for n in wd["notes"]), wd["notes"])

    def test_rate_bars_are_cut_not_folded(self):
        rows = [["rep", "rate"]] + [[f"R{i % 25:02d}", "10"] for i in range(50)]
        wd = self.payload_widget({"type": "hbar", "title": "Rate", "data": "r.csv", "x": "rep", "y": "rate",
                                  "format": "0.0%"}, "r.csv", rows)
        self.assertNotIn("Other", wd["opts"]["xOrder"])

    def test_mostly_text_measure_is_refused(self):
        rows = [["stage", "owner"]] + [["A", "R1"], ["B", "R2"], ["C", "3"]]
        write_csv(os.path.join(self.dir, "t.csv"), rows)
        err = self.build_err(self.spec([{"type": "column", "title": "T", "data": "t.csv", "x": "stage", "y": "owner"}]))
        self.assertIn("owner", err["error"])
        self.assertIn("text", err["error"])

    def test_measure_with_no_numbers_says_so(self):
        rows = [["stage", "amount"], ["A", ""], ["B", ""]]
        wd = self.payload_widget({"type": "column", "title": "T", "data": "e.csv", "x": "stage", "y": "amount"},
                                 "e.csv", rows)
        self.assertTrue(any("no numbers" in n for n in wd["notes"]), wd["notes"])

    def test_colour_follows_the_entity_across_widgets(self):
        spec = bd.load_json(TEMPLATE)
        page = bd.prepare_page(spec, os.path.dirname(TEMPLATE))
        slots = {}
        for m in page["widgets"]:
            for name, k in m["colors"].items():
                slots.setdefault(name, set()).add(k)
        for seg in ("Enterprise", "Mid-market", "Startups"):
            self.assertEqual(len(slots[seg]), 1, (seg, slots[seg]))

    def test_colour_clash_in_one_widget_takes_a_free_slot(self):
        models = [{"series": ["A", "B"]}, {"series": ["C", "A"]}, {"series": ["B", "C", "Other"]}]
        bd.assign_colors(models)
        self.assertEqual(models[0]["colors"], {"A": 1, "B": 2})
        self.assertEqual(models[1]["colors"], {"A": 1, "C": 2})
        self.assertEqual(models[2]["colors"], {"B": 2, "C": 1, "Other": "other"})

    def test_folding_function(self):
        totals = {"a": 10, "b": 9, "c": 1, "d": 0.5}
        keep, mapping = bd.fold_series(totals, 3)
        self.assertEqual(keep, ["a", "b", "Other"])
        self.assertEqual(mapping["c"], "Other")
        self.assertEqual(mapping["a"], "a")


class SizeAndSpeed(Workdir):
    def test_ten_thousand_rows_stay_small(self):
        rng = random.Random(42)
        rows = [["day", "rep", "segment", "amount", "discount"]]
        for _ in range(10000):
            day = dt.date(2025, 1, 1) + dt.timedelta(days=rng.randrange(700))
            rows.append([day.isoformat(), f"R{rng.randrange(23):02d}", rng.choice(["Startups", "Mid", "Ent"]),
                         f"{rng.uniform(500, 90000):.2f}", f"{rng.uniform(0, 45):.1f}"])
        write_csv(os.path.join(self.dir, "big.csv"), rows)
        ws = [
            {"type": "line", "title": "Amount by day", "data": "big.csv", "x": "day", "y": "amount"},
            {"type": "scatter", "title": "Amount vs discount", "data": "big.csv", "x": "discount", "y": "amount"},
            {"type": "table", "title": "Rows", "data": "big.csv"},
            {"type": "histogram", "title": "Discounts", "data": "big.csv", "value": "discount"},
        ]
        html, summary = self.build_ok(self.spec(ws, filters=[{"column": "segment"}, {"column": "day", "type": "date"}]))
        self.assertLess(len(html.encode("utf-8")), 1_500_000)
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        data = json.loads(m.group(1))
        for w in data["widgets"]:
            self.assertLessEqual(len(w["data"]["rows"]), bd.ROW_CAP, w["title"])
        scatter = data["widgets"][1]
        self.assertTrue(any("10,000" in n for n in scatter["notes"]), scatter["notes"])
        hist = data["widgets"][3]
        self.assertTrue(any("pre-binned" in n for n in hist["notes"]), hist["notes"])
        # the line keeps working filters: every embedded row still carries both filter keys
        line = data["widgets"][0]
        self.assertIn("f:segment", line["data"]["cols"])


class Assets(unittest.TestCase):
    def test_d3_hash(self):
        with open(os.path.join(SKILL, "assets", "d3.v7.9.0.min.js"), "rb") as fh:
            blob = fh.read()
        self.assertEqual(len(blob), 279706)
        self.assertEqual(hashlib.sha256(blob).hexdigest(), D3_SHA256)
        self.assertEqual(bd.D3_SHA256, D3_SHA256)

    def test_licences_present(self):
        for name in ("D3-LICENSE", "REDASH-LICENSE"):
            self.assertTrue(os.path.isfile(os.path.join(SKILL, "third_party", name)), name)


class OutputHygiene(Workdir):
    def test_self_contained_and_no_local_paths(self):
        html, _ = self.build_ok(self.spec([COL], source="CRM export"))
        self.assertNotIn(self.dir, html)
        self.assertNotIn(os.path.expanduser("~"), html)  # no home-folder paths
        self.assertNotIn(HERE, html)
        self.assertNotRegex(html, r'<script[^>]+src=')
        self.assertNotRegex(html, r'<link[^>]+href=')
        self.assertIsNone(re.search(r'(?:src|href)\s*=\s*["\']?(?:https?:)?//|url\(\s*["\']?(?:https?:)?//|@import',
                                    html), "external resource reference")
        self.assertIn("d3js.org v7.9.0", html)  # d3 inlined

    def test_no_js_fallback_has_tables_and_takeaways(self):
        html, _ = self.build_ok(self.spec([COL], takeaways=["Enterprise carries most of the amount."]))
        self.assertIn("<table", html)
        self.assertIn("Enterprise carries most of the amount.", html)
        self.assertIn("$400", html)  # 2026-Q1: 100 + 300
        self.assertIn("$420", html)  # 2026-Q2: 140 + 280

    def test_filters_validated_against_data(self):
        html, _ = self.build_ok(self.spec([COL], filters=[{"column": "segment", "label": "Segment"}]))
        m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
        data = json.loads(m.group(1))
        self.assertEqual(data["filters"][0]["values"], ["Enterprise", "Startups"])
        self.assertIn("f:segment", data["widgets"][0]["data"]["cols"])

    def test_print_uses_light_tokens_whatever_the_screen_theme(self):
        html, _ = self.build_ok(self.spec([COL]))
        m = re.search(r"@media print\{:root,:root\[data-theme\]\{color-scheme:light;--page:(#[0-9a-f]{6})", html)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), bd.pc.DEFAULT["light"]["page"])

    def test_filter_on_missing_everywhere_is_an_error(self):
        err = self.build_err(self.spec([COL], filters=[{"column": "region"}]))
        self.assertIn("region", err["error"])


if __name__ == "__main__":
    unittest.main()
