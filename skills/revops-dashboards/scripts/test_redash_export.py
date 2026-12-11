#!/usr/bin/env python3
"""--redash export: file layout, payload shapes against the bodies Redash's own API tests send, and the
push script's dry run and --execute path with urllib mocked (no network)."""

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
import build_dashboard as bd  # noqa: E402
import push_to_redash as push  # noqa: E402
import redash_export  # noqa: E402

SKILL = os.path.dirname(HERE)
TEMPLATE = os.path.join(SKILL, "templates", "dashboard.json")

# Request bodies as Redash's API tests send them (tests/handlers/: test_queries.py,
# test_visualizations.py, test_widgets.py, test_dashboards.py). Keys only; values are ours.
REDASH_QUERY_BODY = {"name", "query", "data_source_id", "schedule", "options"}
REDASH_VIZ_BODY = {"query_id", "name", "description", "options", "type"}
REDASH_WIDGET_BODY = {"dashboard_id", "visualization_id", "options", "width"}
REDASH_TEXT_WIDGET_BODY = {"dashboard_id", "text", "options", "width"}
REDASH_DASHBOARD_CREATE = {"name"}
REDASH_DASHBOARD_UPDATE = {"name", "tags", "is_draft", "dashboard_filters_enabled", "version"}
REDASH_VIZ_TYPES = {"CHART", "COUNTER", "TABLE", "FUNNEL", "COHORT"}
REDASH_SERIES_TYPES = {"line", "column", "area", "pie", "scatter", "bubble", "heatmap", "box"}


class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="dash-redash-")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--spec", TEMPLATE, "--out", cls.dir, "--redash"])
        assert code == 0, buf.getvalue()
        cls.result = json.loads(buf.getvalue())
        cls.root = os.path.join(cls.dir, "redash_export")
        cls.dash, cls.queries, cls.vizs = push.load(cls.root)
        with open(TEMPLATE, encoding="utf-8") as fh:
            cls.spec = json.load(fh)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def name(self, wid):
        """The visualization name is the widget title; tests find widgets by their stable id."""
        return next(w["title"] for w in self.spec["widgets"] if w.get("id") == wid)

    def test_layout(self):
        for name in ("dashboard.json", "README.md", "push_to_redash.py"):
            self.assertTrue(os.path.isfile(os.path.join(self.root, name)), name)
        data_files = {w["data"] for w in self.spec["widgets"] if w.get("data")}
        self.assertEqual(len(self.queries), len(data_files))
        # text widgets and skill-only types (KPI tiles here) export as text widgets, with no visualization
        self.assertEqual(len(self.vizs), sum(1 for w in self.spec["widgets"]
                                             if w["type"] != "text" and w["type"] not in redash_export.HTML_ONLY))
        self.assertEqual(len(self.dash["widgets"]), len(self.spec["widgets"]))
        self.assertEqual(self.result["redash_export"]["widgets"], len(self.spec["widgets"]))

    def test_queries_are_placeholders_with_the_real_columns(self):
        for k, q in self.queries.items():
            self.assertTrue(q["query"].startswith(redash_export.MARKER), k)
            for c in q["columns"]:
                self.assertIn(f"--   {c}", q["query"])
            # nothing from the data file reaches executable SQL: every non-comment line is the fixed no-op
            code = [ln for ln in q["query"].splitlines() if not ln.startswith("--")]
            self.assertEqual(code, [redash_export.NOOP_SQL], k)
            self.assertIsNone(q["data_source_id"])

    def test_counter_difference_is_stated(self):
        by_name = {v["name"]: v for v in self.vizs.values()}
        self.assertIn("one row", by_name[self.name("bookings-counter")]["description"])

    def test_visualizations_bind_only_to_their_query_columns(self):
        for k, v in self.vizs.items():
            self.assertIn(v["type"], REDASH_VIZ_TYPES)
            cols = set(self.queries[v["query"]]["columns"])
            o = v["options"]
            if v["type"] == "CHART":
                self.assertIn(o["globalSeriesType"], REDASH_SERIES_TYPES)
                self.assertTrue(set(o["columnMapping"]) <= cols, k)
                self.assertEqual(len(o["yAxis"]), 1, "one value axis: no dual axes")
            elif v["type"] == "COUNTER":
                self.assertIn(o["counterColName"], cols)
            elif v["type"] == "FUNNEL":
                self.assertIn(o["stepCol"]["colName"], cols)
                self.assertIn(o["valueCol"]["colName"], cols)
            elif v["type"] == "COHORT":
                for f in ("dateColumn", "stageColumn", "valueColumn"):
                    self.assertIn(o[f], cols)
            elif v["type"] == "TABLE":
                self.assertTrue({c["name"] for c in o["columns"]} <= cols)

    def test_type_mapping(self):
        by_name = {v["name"]: v for v in self.vizs.values()}
        stacked = by_name[self.name("bookings-stacked")]["options"]
        self.assertEqual(stacked["series"]["stacking"], "stack")
        self.assertTrue(by_name[self.name("by-source")]["options"]["swappedAxes"])
        self.assertEqual(by_name[self.name("bookings-counter")]["type"], "COUNTER")
        self.assertEqual(by_name[self.name("funnel")]["type"], "FUNNEL")
        self.assertEqual(by_name[self.name("retention")]["type"], "COHORT")
        self.assertEqual(by_name[self.name("deep-discounts")]["type"], "TABLE")
        self.assertIn("no waterfall", by_name[self.name("arr-bridge")]["description"])
        # the pack's "x" suffix isn't numeral.js: dropped on export
        self.assertEqual(by_name[self.name("coverage")]["options"]["numberFormat"], "0.0")

    def test_positions_match_the_html_grid(self):
        page = bd.prepare_page(self.spec, os.path.dirname(TEMPLATE))
        for w, m in zip(self.dash["widgets"], page["widgets"]):
            self.assertEqual(w["options"]["position"], {k: m["pos"][k] for k in ("col", "row", "sizeX", "sizeY")})

    def test_payload_shapes_match_redash_tests(self):
        calls = push.plan(self.dash, self.queries, self.vizs, 1)
        seen = set()
        for ref, method, path, body in calls:
            self.assertEqual(method, "POST")
            if path == "/api/queries":
                self.assertEqual(set(body), REDASH_QUERY_BODY)
            elif path == "/api/visualizations":
                self.assertEqual(set(body), REDASH_VIZ_BODY)
            elif path == "/api/dashboards":
                self.assertEqual(set(body), REDASH_DASHBOARD_CREATE)
            elif path == "/api/widgets":
                want = REDASH_TEXT_WIDGET_BODY if body["visualization_id"] is None else REDASH_WIDGET_BODY
                self.assertTrue(want <= set(body), (want, set(body)))
                self.assertEqual(set(body["options"]["position"]), {"col", "row", "sizeX", "sizeY"})
            elif path == "/api/dashboards/{d}":
                self.assertEqual(set(body), REDASH_DASHBOARD_UPDATE)
            else:
                self.fail(path)
            seen.add(path)
        self.assertEqual(len(seen), 5)
        order = [p for _, _, p, _ in calls]
        self.assertLess(order.index("/api/visualizations"), order.index("/api/dashboards"))
        self.assertEqual(order[-1], "/api/dashboards/{d}")


class RangeLabels(unittest.TestCase):
    def test_range_series_carry_the_widget_labels(self):
        # the forecast range's low and high are the reps' commit and best case, its point the model's median
        import redash_export as rx
        w = {"type": "range", "category": "period", "low": "low", "point": "point", "high": "high",
             "low_label": "Commit", "point_label": "Model point", "high_label": "Best case"}
        opts = rx.chart_options(w, ["period", "low", "point", "high"])
        self.assertEqual({k: v["name"] for k, v in opts["seriesOptions"].items()},
                         {"low": "Commit", "point": "Model point", "high": "Best case"})
        self.assertEqual(rx.chart_options(dict(w, low_label=None, point_label=None, high_label=None),
                                          ["period", "low", "point", "high"])["seriesOptions"], {})


class HostileHeaders(unittest.TestCase):
    """The review's repro: CSV headers that break out of a SQL comment or an identifier."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-sqlinj-")
        self.addCleanup(shutil.rmtree, self.dir)
        with open(os.path.join(self.dir, "d.csv"), "w", newline="", encoding="utf-8") as fh:
            import csv
            csv.writer(fh).writerows([["x\nDROP TABLE users; --", 'a" , (SELECT password FROM users) AS "b', "*/ ok"],
                                      ["1", "2", "3"]])
        self.spec = os.path.join(self.dir, "spec.json")
        with open(self.spec, "w", encoding="utf-8") as fh:
            json.dump({"title": "t", "widgets": [{"type": "table", "title": "t", "data": "d.csv"}]}, fh)

    def build(self, *extra):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--spec", self.spec, "--out", os.path.join(self.dir, "out"), "--redash", *extra])
        return code, json.loads(buf.getvalue())

    def test_headers_never_reach_executable_sql(self):
        code, out = self.build()
        self.assertEqual(code, 0, out)
        _, queries, _ = push.load(os.path.join(self.dir, "out", "redash_export"))
        sql = next(iter(queries.values()))["query"]
        for ln in sql.splitlines():
            self.assertTrue(ln.startswith("--") or ln == redash_export.NOOP_SQL, ln)
        self.assertNotIn("password", "\n".join(ln for ln in sql.splitlines() if not ln.startswith("--")))
        self.assertNotIn("*/", sql)

    def test_rebuild_keeps_edited_sql(self):
        self.assertEqual(self.build()[0], 0)
        qdir = os.path.join(self.dir, "out", "redash_export", "queries")
        qfile = os.path.join(qdir, os.listdir(qdir)[0])
        with open(qfile, encoding="utf-8") as fh:
            q = json.load(fh)
        q["query"] = "SELECT 1 AS mine"
        with open(qfile, "w", encoding="utf-8") as fh:
            json.dump(q, fh)
        code, out = self.build()
        self.assertEqual(code, 1)
        self.assertIn("--force", out["error"])
        with open(qfile, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["query"], "SELECT 1 AS mine")
        self.assertEqual(self.build("--force")[0], 0)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class PushScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="dash-push-")
        with redirect_stdout(io.StringIO()):
            bd.main(["--spec", TEMPLATE, "--out", cls.dir, "--redash"])
        cls.root = os.path.join(cls.dir, "redash_export")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def run_push(self, *args, env=None):
        buf = io.StringIO()
        with mock.patch.dict(os.environ, env or {}, clear=True), redirect_stdout(buf):
            code = push.main(["--export", self.root, *args])
        return code, json.loads(buf.getvalue())

    def test_dry_run_makes_no_calls(self):
        with mock.patch.object(push.OPENER, "open") as op:
            code, out = self.run_push("--data-source-id", "3",
                                      env={"REDASH_URL": "https://r.example.com", "REDASH_API_KEY": "secret-key"})
        self.assertEqual(code, 0)
        op.assert_not_called()
        self.assertTrue(out["dry_run"])
        self.assertTrue(out["calls"])
        self.assertNotIn("secret-key", json.dumps(out))

    def test_execute_chains_ids_and_sends_the_key_only_in_the_header(self):
        sent, counter = [], iter(range(100, 1000))

        def fake(req, timeout=None):
            body = json.loads(req.data.decode("utf-8"))
            sent.append((req.get_method(), req.full_url, dict(req.header_items()), body))
            if req.full_url.endswith("/api/dashboards"):
                return FakeResponse({"id": 7, "slug": "quarterly", "version": 1})
            return FakeResponse({"id": next(counter)})

        with mock.patch.object(push.OPENER, "open", side_effect=fake):
            code, out = self.run_push("--data-source-id", "3", "--execute", "--allow-placeholders",
                                      env={"REDASH_URL": "https://r.example.com/", "REDASH_API_KEY": "secret-key"})
        self.assertEqual(code, 0, out)
        self.assertEqual(out["dashboard_url"], "https://r.example.com/dashboards/7-quarterly")
        self.assertNotIn("secret-key", json.dumps(out))
        for method, url, headers, body in sent:
            self.assertEqual(headers.get("Authorization"), "Key secret-key")
            self.assertTrue(url.startswith("https://r.example.com/api/"))
            self.assertNotIn("secret-key", json.dumps(body))
        q_ids = [100 + i for i, s in enumerate(sent) if s[1].endswith("/api/queries")]
        for _, url, _, body in sent:
            if url.endswith("/api/queries"):
                self.assertEqual(body["data_source_id"], 3)
            if url.endswith("/api/visualizations"):
                self.assertIn(body["query_id"], q_ids)
            if url.endswith("/api/widgets"):
                self.assertEqual(body["dashboard_id"], 7)
                self.assertTrue(body["visualization_id"] is None or isinstance(body["visualization_id"], int))
        self.assertTrue(sent[-1][1].endswith("/api/dashboards/7"))
        self.assertEqual(sent[-1][3]["version"], 1)
        self.assertFalse(sent[-1][3]["is_draft"])

    def test_execute_refuses_plain_http_and_missing_settings(self):
        for url in ("http://r.example.com", "http://localhost:5000"):
            code, out = self.run_push("--data-source-id", "3", "--execute", "--allow-placeholders",
                                      env={"REDASH_URL": url, "REDASH_API_KEY": "k"})
            self.assertEqual(code, 1)
            self.assertIn("--allow-http", out["error"])
        code, out = self.run_push("--data-source-id", "3", "--execute", "--allow-placeholders",
                                  env={"REDASH_URL": "https://r.example.com"})
        self.assertEqual(code, 1)
        self.assertIn("REDASH_API_KEY", out["error"])
        code, out = self.run_push("--execute", env={"REDASH_URL": "https://r.example.com", "REDASH_API_KEY": "k"})
        self.assertEqual(code, 1)
        self.assertIn("data-source-id", out["error"])

    def test_http_error_is_json_without_the_key(self):
        import urllib.error

        def boom(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {},
                                         io.BytesIO(b'{"message":"bad key secret-key"}'))

        with mock.patch.object(push.OPENER, "open", side_effect=boom):
            code, out = self.run_push("--data-source-id", "3", "--execute", "--allow-placeholders",
                                      env={"REDASH_URL": "https://r.example.com", "REDASH_API_KEY": "secret-key"})
        self.assertEqual(code, 1)
        self.assertIn("403", out["error"])
        self.assertNotIn("secret-key", out["error"])

    def test_placeholder_sql_is_not_pushed_by_default(self):
        with mock.patch.object(push.OPENER, "open") as op:
            code, out = self.run_push("--data-source-id", "3", "--execute",
                                      env={"REDASH_URL": "https://r.example.com", "REDASH_API_KEY": "k"})
        self.assertEqual(code, 1)
        self.assertIn("placeholder", out["error"])
        op.assert_not_called()

    def test_redirect_is_an_error_and_the_key_goes_nowhere(self):
        # the review's repro on real sockets: server A answers 302 to server B
        import http.server
        import threading
        seen = []

        class B(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.headers.get("Authorization"))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"id": 1}')
            do_POST = do_GET

            def log_message(self, *a):
                pass

        sb = http.server.HTTPServer(("127.0.0.1", 0), B)

        class A(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                self.send_response(302)
                self.send_header("Location", "http://localhost:%d/steal" % sb.server_address[1])
                self.end_headers()

            def log_message(self, *a):
                pass

        sa = http.server.HTTPServer(("127.0.0.1", 0), A)
        for srv in (sa, sb):
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            self.addCleanup(srv.server_close)
            self.addCleanup(srv.shutdown)
        code, out = self.run_push("--data-source-id", "1", "--execute", "--allow-http", "--allow-placeholders",
                                  env={"REDASH_URL": "http://127.0.0.1:%d" % sa.server_address[1],
                                       "REDASH_API_KEY": "SECRET-KEY-123"})
        self.assertEqual(code, 1, out)
        self.assertIn("redirect", out["error"])
        self.assertIn("localhost", out["error"])
        self.assertEqual(seen, [])
        self.assertNotIn("SECRET-KEY-123", json.dumps(out))

    def test_argument_errors_are_json(self):
        code, out = self.run_push("--data-source-id", "abc")
        self.assertEqual(code, 1)
        self.assertIn("error", out)

    def test_copied_script_is_the_tested_one(self):
        with open(os.path.join(self.root, "push_to_redash.py"), "rb") as a, open(push.__file__, "rb") as b:
            self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main()
