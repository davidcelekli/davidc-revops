"""wiki_query.py answers from the shipped wiki without reading whole files."""
import contextlib
import io
import json
import unittest

import wiki_query as wq

W = wq.Wiki()


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = wq.main(list(argv))
    return code, json.loads(out.getvalue())


class Resolve(unittest.TestCase):
    def test_path_slug_id_and_synonym_name_the_same_page(self):
        want = "/metrics/net-revenue-retention.md"
        for ref in ("metrics/net-revenue-retention.md", "/metrics/net-revenue-retention", "NRR",
                    "net dollar retention", "revops.renewal-expansion.net_revenue_retention"):
            self.assertEqual(W.resolve(ref), want, ref)

    def test_unknown_name_resolves_to_nothing(self):
        self.assertIsNone(W.resolve("no such metric at all"))


class Search(unittest.TestCase):
    def test_a_synonym_finds_its_metric_first(self):
        res = W.search("net dollar retention")
        self.assertEqual(res[0]["path"], "metrics/net-revenue-retention.md")
        self.assertEqual(res[0]["why"], "match")

    def test_type_filter_and_limit(self):
        res = W.search("renewal", type_="Failure Mode", limit=4)
        self.assertLessEqual(len(res), 4)
        self.assertTrue(res and all(r["type"] == "Failure Mode" for r in res))

    def test_neighbours_of_top_hits_fill_a_share_of_the_slots(self):
        res = W.search("net revenue retention", limit=8)
        direct = [r for r in res if r["why"] == "match"]
        linked = [r for r in res if r["why"] != "match"]
        self.assertGreaterEqual(len(direct), 6)
        self.assertTrue(all(" " in r["why"] for r in linked))

    def test_sources_are_left_out_unless_asked(self):
        self.assertFalse(any(r["type"] == "Source" for r in W.search("10-K filing", limit=20)))


class Commands(unittest.TestCase):
    def test_metric_returns_the_spec_and_the_skill(self):
        code, doc = run("metric", "NRR")
        self.assertEqual(code, 0)
        self.assertEqual(doc["spec"]["window"], "trailing_12m")
        self.assertIn("revops-renewals", doc["computed_by"])

    def test_metric_refuses_a_page_that_is_not_a_metric(self):
        code, doc = run("metric", "glossary")
        self.assertEqual(code, 1)
        self.assertIn("not a metric page", doc["error"])

    def test_get_one_section(self):
        code, doc = run("get", "net-revenue-retention", "--section", "Formula")
        self.assertEqual(code, 0)
        self.assertIn("Cohort method", doc["text"])
        self.assertIn("Benchmarks", doc["sections"])
        code, doc = run("get", "net-revenue-retention", "--section", "Nope")
        self.assertEqual(code, 1)

    def test_neighbours_follow_typed_edges_both_ways(self):
        code, doc = run("neighbors", "metrics/net-revenue-retention.md", "--rel", "measures", "--dir", "out")
        self.assertEqual(code, 0)
        self.assertTrue(all(n["rel"] == "measures" and n["direction"] == "out" for n in doc["neighbors"]))
        self.assertIn("areas/renewals-expansion.md", [n["path"] for n in doc["neighbors"]])
        _, back = run("neighbors", "areas/renewals-expansion.md", "--rel", "measures", "--dir", "in")
        self.assertIn("metrics/net-revenue-retention.md", [n["path"] for n in back["neighbors"]])

    def test_route_finds_the_routing_row(self):
        code, doc = run("route", "check a metric definition")
        self.assertEqual(code, 0)
        self.assertEqual(doc["routes"][0]["task"], "Check a metric's definition")

    def test_an_unknown_page_suggests_close_names(self):
        code, doc = run("get", "net revenue retentionn")
        self.assertEqual(code, 1)
        self.assertIn("did_you_mean", doc)


if __name__ == "__main__":
    unittest.main()
