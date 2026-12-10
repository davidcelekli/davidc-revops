#!/usr/bin/env python3
"""Spec alerts (evaluated offline into a banner, exported for POST /api/alerts) and typed Redash query
parameters for the page's filters."""

import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import alerts  # noqa: E402
import build_dashboard as bd  # noqa: E402
import push_to_redash as push  # noqa: E402

# POST /api/alerts requires these (redash/handlers/alerts.py: require_fields(req, ("options", "name", "query_id")))
REDASH_ALERT_BODY = {"name", "query_id", "options"}
REDASH_ALERT_OPTIONS = {"column", "op", "value"}  # plus "selector": first, min or max (models Alert.evaluate)


class Evaluate(unittest.TestCase):
    def ev(self, rows, op, value, selector="first", column="v"):
        return alerts.evaluate([{"v": x} for x in rows], column, op, value, selector)

    def test_numeric_states(self):
        self.assertEqual(self.ev(["3.5", "9"], "<", 4), "triggered")
        self.assertEqual(self.ev(["3.5", "9"], ">=", 4), "ok")
        self.assertEqual(self.ev(["3.5", "9"], ">", 8, "max"), "triggered")
        self.assertEqual(self.ev(["3.5", "9"], "<", 3, "min"), "ok")
        self.assertEqual(self.ev(["1,200"], "==", 1200), "triggered")
        self.assertEqual(self.ev(["5"], "!=", 5), "ok")

    def test_unknown_is_never_ok(self):
        self.assertEqual(self.ev(["n/a"], ">", 4), "unknown")       # non-numeric value with an ordering op
        self.assertEqual(self.ev(["n/a"], "<=", 4), "unknown")
        self.assertEqual(self.ev([], ">", 4), "unknown")             # no rows
        self.assertEqual(self.ev([""], ">", 4), "unknown")           # blank first cell
        self.assertEqual(self.ev(["3", "x"], ">", 1, "max"), "unknown")  # an unreadable cell under min/max
        self.assertEqual(self.ev(["3"], ">", "high"), "unknown")     # threshold isn't a number
        self.assertEqual(self.ev(["3"], ">", 1, column="missing"), "unknown")

    def test_text_equality(self):
        self.assertEqual(self.ev(["late"], "==", "late"), "triggered")
        self.assertEqual(self.ev(["late"], "!=", "late"), "ok")


class Work(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-alerts-")
        self.addCleanup(shutil.rmtree, self.dir)
        with open(os.path.join(self.dir, "c.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["period", "segment", "coverage", "close_date"])
            w.writerow(["2026-Q4", "Startups", "2.1", "2026-10-01"])
            w.writerow(["2027-Q1", "Enterprise", "3.4", "2026-12-15"])
            w.writerow(["2027-Q1", "O'Brien; DROP", "1.0", "2027-01-05"])

    def spec(self, alerts_=None, **top):
        s = {"title": "Alerts test", "filters": [{"column": "segment"}, {"column": "close_date", "type": "date"}],
             "widgets": [{"type": "hbar", "id": "cov", "title": "Coverage by period, 2 periods", "data": "c.csv",
                          "x": "period", "y": "coverage", "format": "0.0x"}]}
        if alerts_ is not None:
            s["alerts"] = alerts_
        s.update(top)
        path = os.path.join(self.dir, "dashboard.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(s, fh)
        return path

    def build(self, path, *extra):
        out = os.path.join(self.dir, "out")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--spec", path, "--out", out, *extra])
        return code, json.loads(buf.getvalue()), out


ALERTS = [{"widget": "cov", "column": "coverage", "op": "<", "value": 3, "selector": "min", "name": "Coverage under 3x"},
          {"widget": "cov", "column": "segment", "op": ">", "value": 1}]


class Spec(Work):
    def test_bad_alerts_are_named_errors(self):
        cases = [([{"widget": "nope", "column": "coverage", "op": "<", "value": 3}], "nope"),
                 ([{"widget": "cov", "column": "coverage", "op": "=<", "value": 3}], "op"),
                 ([{"widget": "cov", "column": "coverage", "op": "<", "value": 3, "selector": "avg"}], "selector"),
                 ([{"widget": "cov", "column": "zzz", "op": "<", "value": 3}], "zzz"),
                 ([{"widget": "cov", "column": "coverage", "op": "<", "value": 3, "when": 1}], "unknown key"),
                 ([{"widget": "cov", "column": "coverage", "op": "<"}], "value"),
                 ("x", "list")]
        for al, frag in cases:
            with self.subTest(frag=frag):
                code, out, _ = self.build(self.spec(al))
                self.assertEqual(code, 1)
                self.assertTrue(any(frag in e for e in out["errors"]), out["errors"])

    def test_banner_states(self):
        code, out, d = self.build(self.spec(ALERTS))
        self.assertEqual(code, 0, out)
        with open(os.path.join(d, "dashboard.html"), encoding="utf-8") as fh:
            html = fh.read()
        self.assertIn('class="alerts"', html)
        self.assertIn("Coverage under 3x", html)
        self.assertIn("Triggered", html)
        self.assertIn("Unknown", html)  # text value with an ordering op
        self.assertEqual(out["alerts"], {"triggered": 1, "ok": 0, "unknown": 1})

    def test_no_alerts_no_banner(self):
        code, out, d = self.build(self.spec())
        with open(os.path.join(d, "dashboard.html"), encoding="utf-8") as fh:
            self.assertNotIn('class="alerts"', fh.read())


class Export(Work):
    def test_alerts_exported_and_pushed_after_their_query(self):
        code, out, d = self.build(self.spec(ALERTS), "--redash")
        self.assertEqual(code, 0, out)
        root = os.path.join(d, "redash_export")
        files = sorted(os.listdir(os.path.join(root, "alerts")))
        self.assertEqual(len(files), 2)
        with open(os.path.join(root, "alerts", files[0]), encoding="utf-8") as fh:
            a = json.load(fh)
        self.assertTrue(REDASH_ALERT_OPTIONS <= set(a["options"]))
        self.assertIn(a["options"]["selector"], ("first", "min", "max"))
        dash, queries, vizs = push.load(root)
        calls = push.plan(dash, queries, vizs, 3, push.load_alerts(root))
        al = [c for c in calls if c[2] == "/api/alerts"]
        self.assertEqual(len(al), 2)
        for _, _, _, body in al:
            self.assertTrue(REDASH_ALERT_BODY <= set(body))
            self.assertTrue(body["query_id"].startswith("{q:"))
        order = [c[0] for c in calls]
        self.assertLess(max(order.index(k) for k in order if k.startswith("q:")),
                        min(order.index(c[0]) for c in al))

    def test_execute_fills_the_query_id(self):
        code, out, d = self.build(self.spec(ALERTS), "--redash")
        root = os.path.join(d, "redash_export")
        sent, ids = [], iter(range(100, 1000))

        class R:
            def __init__(self, obj):
                self.obj = obj

            def read(self):
                return json.dumps(self.obj).encode()

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake(req, timeout=None):
            sent.append((req.full_url, json.loads(req.data.decode())))
            if req.full_url.endswith("/api/dashboards"):
                return R({"id": 7, "slug": "s", "version": 1})
            return R({"id": next(ids)})

        env = {"REDASH_URL": "https://r.example.com", "REDASH_API_KEY": "k"}
        buf = io.StringIO()
        with mock.patch.object(push.OPENER, "open", side_effect=fake), mock.patch.dict(os.environ, env), \
                redirect_stdout(buf):
            code = push.main(["--export", root, "--data-source-id", "3", "--execute", "--allow-placeholders"])
        self.assertEqual(code, 0, buf.getvalue())
        qid = [i for i, (u, b) in enumerate(sent) if u.endswith("/api/queries")]
        for u, b in sent:
            if u.endswith("/api/alerts"):
                self.assertEqual(b["query_id"], 100 + qid[0])

    def test_filters_become_typed_parameters_never_text(self):
        code, out, d = self.build(self.spec(), "--redash")
        root = os.path.join(d, "redash_export")
        dash, queries, vizs = push.load(root)
        params = [p for q in queries.values() for p in q["options"]["parameters"]]
        self.assertTrue(params)
        for p in params:
            self.assertNotIn(p["type"], ("text", "text-pattern"))
        seg = [p for p in params if p["name"] == "segment"][0]
        self.assertEqual(seg["type"], "enum")
        self.assertEqual(seg["enumOptions"].split("\n"), ["Enterprise", "Startups"])  # O'Brien; DROP left out
        self.assertIsInstance(seg["multiValuesOptions"], dict)
        self.assertEqual(seg["value"], ["Enterprise", "Startups"])
        dr = [p for p in params if p["name"] == "close_date"][0]
        self.assertEqual(dr["type"], "date-range")
        self.assertEqual(dr["value"], {"start": "2026-10-01", "end": "2027-01-05"})
        for q in queries.values():
            self.assertNotIn("{{", q["query"])
        with open(os.path.join(root, "README.md"), encoding="utf-8") as fh:
            self.assertIn("1 segment value", fh.read())

    def test_old_export_without_alerts_loads(self):
        code, out, d = self.build(self.spec(), "--redash")
        root = os.path.join(d, "redash_export")
        self.assertFalse(os.path.isdir(os.path.join(root, "alerts")))
        self.assertEqual(push.load_alerts(root), {})


if __name__ == "__main__":
    unittest.main()
