#!/usr/bin/env python3
"""Tests for check_source_links.py, against a local server only. Run: python3 -m unittest tools/test_check_source_links.py"""
import http.server
import os
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_source_links as csl  # noqa: E402


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self, body):
        routes = {"/ok": (200, None), "/gone": (410, None), "/missing": (404, None), "/forbidden": (403, None),
                  "/broken": (500, None), "/hop": (301, "/hop/"), "/hop/": (200, None), "/hop-elsewhere": (301, "/other-page"),
                  "/other-page": (200, None), "/head-refused": (405, None)}
        if self.path == "/head-refused" and self.command == "GET":
            code, loc = 200, None
        else:
            code, loc = routes.get(self.path, (404, None))
        self.send_response(code)
        if loc:
            self.send_header("Location", loc)
        self.send_header("Content-Length", "2")
        self.end_headers()
        if body:
            self.wfile.write(b"ok")

    def do_HEAD(self):
        self.answer(False)

    def do_GET(self):
        self.answer(True)


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = "http://127.0.0.1:%d" % cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def run_one(self, path):
        url = self.base + path
        return csl.check([("sources/x.md", url)], pause=0, timeout=5)[0]

    def test_classes(self):
        want = {"/ok": "ok", "/hop": "ok", "/gone": "dead", "/missing": "dead", "/forbidden": "blocked",
                "/broken": "error", "/hop-elsewhere": "moved", "/head-refused": "ok"}
        got = {p: self.run_one(p)["class"] for p in want}
        self.assertEqual(got, want)

    def test_moved_names_the_new_address(self):
        self.assertIn("/other-page", self.run_one("/hop-elsewhere")["detail"])

    def test_unresolvable_name_is_dead_and_refused_port_is_error(self):
        self.assertEqual(csl.classify("https://x.invalid/", failure="dns")[0], "dead")
        status, final, failure = csl.fetch("http://127.0.0.1:9/", timeout=2)
        self.assertEqual(csl.classify("http://127.0.0.1:9/", status, final, failure)[0], "error")


class Pure(unittest.TestCase):
    def test_a_site_known_to_404_automated_readers_counts_as_blocked(self):
        self.assertEqual(csl.classify("https://www.ftc.gov/x", 404, None)[0], "blocked")
        self.assertEqual(csl.classify("https://example.com/x", 404, None)[0], "dead")

    def test_same_page_ignores_scheme_www_index_and_trailing_slash(self):
        self.assertTrue(csl.same_page("http://example.com/a/", "https://www.example.com/a/index.html"))
        self.assertFalse(csl.same_page("https://example.com/a", "https://example.com/"))
        self.assertFalse(csl.same_page("https://example.com/a", "https://other.com/a"))

    def test_site_keeps_country_second_level(self):
        self.assertEqual(csl.site("https://news.bbc.co.uk/x"), "bbc.co.uk")
        self.assertEqual(csl.site("https://handbook.gitlab.com/x"), "gitlab.com")

    def test_source_links_reads_only_http_resources(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sources"))
            pages = {"a.md": 'resource: "https://example.com/a"', "b.md": "resource: operator interview",
                     "c.md": "title: no resource"}
            for name, line in pages.items():
                with open(os.path.join(d, "sources", name), "w") as fh:
                    fh.write("---\ntype: Source\n%s\n---\n\n# x\n" % line)
            self.assertEqual(csl.source_links(d), [("sources/a.md", "https://example.com/a")])

    def test_exit_code_follows_fail_on(self):
        dead = [{"page": "p", "url": "u", "class": "dead", "detail": "HTTP 404"}]
        orig = csl.check
        try:
            csl.check = lambda links, **kw: dead
            with tempfile.TemporaryDirectory() as d:
                os.makedirs(os.path.join(d, "sources"))
                self.assertEqual(csl.main(["--wiki", d]), 1)
                self.assertEqual(csl.main(["--wiki", d, "--fail-on", "moved"]), 0)
        finally:
            csl.check = orig

    def test_report_groups_problems(self):
        text = csl.report([{"page": "p1", "url": "u1", "class": "dead", "detail": "HTTP 404"},
                           {"page": "p2", "url": "u2", "class": "ok", "detail": "HTTP 200"}])
        self.assertIn("2 links: 1 ok, 0 moved, 1 dead", text)
        self.assertIn("| p1 | u1 | HTTP 404 |", text)
        self.assertNotIn("p2", text)


if __name__ == "__main__":
    unittest.main()
