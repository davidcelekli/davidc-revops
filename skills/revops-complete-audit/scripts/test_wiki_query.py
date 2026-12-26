"""wiki_query.py answers from the shipped wiki without reading whole files."""
import contextlib
import glob
import io
import json
import os
import tempfile
import unittest
from unittest import mock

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

    def test_an_exact_name_or_id_comes_first(self):
        for ref, want in (("NRR", "metrics/net-revenue-retention.md"),
                          ("pipeline coverage", "metrics/pipeline-coverage.md"),
                          ("Fixed coverage rule", "failure-modes/fixed-coverage-rule.md")):
            self.assertEqual(W.search(ref)[0]["path"], want, ref)

    def test_a_question_in_practitioner_words_reaches_page_text(self):
        # These words are in the page's body only, not its title, tags or description.
        res = W.search("leads parked with no reason code, no cooling period and no return date, so the rep starts cold",
                       limit=5)
        self.assertIn("failure-modes/no-recycle-path.md", [r["path"] for r in res])

    def test_the_first_five_are_the_first_five_of_ten(self):
        for q in ("Our MQL acceptance is 99% but closed pipeline did not improve", "renewal", "NRR"):
            self.assertEqual([r["path"] for r in W.search(q, limit=5)],
                             [r["path"] for r in W.search(q, limit=10)][:5], q)

    def test_results_are_ordered_and_say_why(self):
        res = W.search("net revenue retention", limit=10)
        scores = [r["score"] for r in res]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for r in res:
            self.assertTrue(r["why"] == "match" or len(r["why"].split()) == 3, r["why"])

    def test_a_question_of_stop_words_still_searches(self):
        self.assertIsInstance(W.search("what is it"), list)
        self.assertEqual(W.search("zzzz qqqq"), [])

    def test_sources_are_left_out_unless_asked(self):
        self.assertFalse(any(r["type"] == "Source" for r in W.search("10-K filing", limit=20)))


class Cache(unittest.TestCase):
    Q = "Our MQL acceptance is 99%, but closed pipeline did not improve. What should we check?"

    def test_a_cached_index_ranks_exactly_like_a_fresh_one(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"REVOPS_WIKI_CACHE": d}):
            first = wq.Wiki().rank(self.Q)
            self.assertTrue(os.path.exists(next(iter(glob.glob(os.path.join(d, "wiki-search-*-pages.json"))), "")))
            again = wq.Wiki().rank(self.Q)
        with mock.patch.dict(os.environ, {"REVOPS_WIKI_CACHE": "off"}):
            fresh = wq.Wiki().rank(self.Q)
        self.assertEqual(first, fresh)
        self.assertEqual(again, fresh)

    def test_a_broken_or_stale_cache_is_rebuilt(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"REVOPS_WIKI_CACHE": d}):
            wq.Wiki().search("NRR")
            path = glob.glob(os.path.join(d, "wiki-search-*-pages.json"))[0]
            for junk in ("not json", json.dumps({"stamp": "old", "docs": {}, "avg": {}, "df": {}}), "[]"):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(junk)
                self.assertEqual(wq.Wiki().search("NRR")[0]["path"], "metrics/net-revenue-retention.md")
                with open(path, encoding="utf-8") as fh:
                    self.assertNotEqual(json.load(fh).get("stamp"), "old")

    def test_off_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.dict(os.environ, {"REVOPS_WIKI_CACHE": "off", "XDG_CACHE_HOME": d}):
                self.assertIsNone(wq.cache_dir())
                wq.Wiki().search("NRR")
            self.assertEqual(os.listdir(d), [])


class Stem(unittest.TestCase):
    def test_regular_forms_meet(self):
        for group in (("renewal", "renewals", "renewed", "renewing", "renew"),
                      ("discount", "discounts", "discounted", "discounting"),
                      ("approve", "approved", "approval"), ("quarter", "quarters", "quarterly"),
                      ("forecast", "forecasts", "forecasting")):
            self.assertEqual(len({wq.stem(w) for w in group}), 1, group)

    def test_irregular_verbs_meet_their_base(self):
        for a, b in (("won", "win"), ("sold", "sell"), ("paid", "pay"), ("lost", "lose"), ("bought", "buy")):
            self.assertEqual(wq.stem(a), wq.stem(b))

    def test_short_words_and_look_alikes_stay_apart(self):
        self.assertNotEqual(wq.stem("signal"), wq.stem("sign"))
        self.assertNotEqual(wq.stem("customer"), wq.stem("custom"))
        self.assertEqual(wq.stem("arr"), "arr")
        self.assertEqual(wq.stem("2025"), "2025")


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


class Tailored(unittest.TestCase):
    SMALL = ["--segment", "size=smb", "--segment", "model=usage-based", "--segment", "motion=plg"]
    LARGE = ["--segment", "size=enterprise", "--segment", "model=seat-subscription", "--segment", "motion=field-sales"]
    PAGE = ["--for", "failure-modes/comp-pays-wrong-behaviour.md"]

    def test_cases_lead_differs_by_profile(self):
        _, small = run("cases", *(self.SMALL + self.PAGE))
        _, large = run("cases", *(self.LARGE + self.PAGE))
        self.assertNotEqual(small["closest"][0]["path"], large["closest"][0]["path"])
        self.assertTrue(small["closest"][0]["why"] and small["closest"][0]["differs"])

    def test_tailor_gathers_lines_for_the_profiles_segments(self):
        code, doc = run("tailor", *(self.SMALL + self.PAGE))
        self.assertEqual(code, 0)
        self.assertTrue(doc["for_this_profile"])
        self.assertTrue(all(set(x["segments"]) <= {"smb", "usage-based", "plg"} for x in doc["for_this_profile"]))
        self.assertEqual(doc["for_this_profile"][0]["page"], "failure-modes/comp-pays-wrong-behaviour.md")
        self.assertIn("segments/usage-based.md", [s["path"] for s in doc["segments"]])
        self.assertTrue(doc["cases"]["closest"])
        self.assertTrue(doc["templates"])

    def test_a_wrong_axis_is_an_error(self):
        code, doc = run("cases", "--segment", "size=plg")
        self.assertEqual(code, 1)
        self.assertIn("not a size segment", doc["error"])


if __name__ == "__main__":
    unittest.main()
