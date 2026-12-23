"""Metric specs, the metric catalogue and the routing check in wiki_graph.py."""
import json
import os
import shutil
import tempfile
import unittest

import wiki_graph as wg
from test_wiki_graph import MET_BODY, page


class Bundle(unittest.TestCase):
    """A temporary wiki folder (not test_wiki_graph.Bundle, whose tests would run again here)."""

    def setUp(self):
        self.root = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.root)

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

VOCAB = os.path.join(wg.DEFAULT_ROOT, wg.VOCAB_FILE)
STAGE_BODY = "".join("## %s\n\nx\n\n" % h for h in wg.HEADINGS[wg.STG])
GOOD_SPEC = ("{ kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, "
             "cohort: closed_in_period, grain: opportunity, splits: [segment], direction: higher_better }")


def metric(slug, mid=None, synonyms='["WR"]', hint='"Closed deals only."', spec=GOOD_SPEC, title=None):
    head = 'type: Metric\ntitle: "%s"\n' % (title or slug)
    if mid is not False:
        head += "x-revops-id: %s\n" % (mid or "revops.sales.%s" % slug.replace("-", "_"))
    if synonyms is not None:
        head += "x-revops-synonyms: %s\n" % synonyms
    if hint is not None:
        head += "x-revops-hint: %s\n" % hint
    if spec is not None:
        head += "x-revops-spec: %s\n" % spec
    return page(head, MET_BODY)


class Specs(Bundle):
    def setUp(self):
        super().setUp()
        shutil.copy(VOCAB, os.path.join(self.root, wg.VOCAB_FILE))
        self.put("stages/sales.md", page('type: Stage\ntitle: "Sales"\nx-revops-order: 2', STAGE_BODY))

    def spec_errors(self):
        wg.build(self.root)
        return [m for p, m in wg.lint(self.root, today="2026-12-10")["errors"] if p.startswith("/metrics/")]

    def test_a_complete_spec_passes_and_is_catalogued(self):
        self.put("metrics/win-rate.md", metric("win-rate"))
        self.assertEqual(self.spec_errors(), [])
        wg.build(self.root)
        with open(os.path.join(self.root, "metrics.json"), encoding="utf-8") as fh:
            rec = json.load(fh)["metrics"][0]
        self.assertEqual(rec["id"], "revops.sales.win_rate")
        self.assertEqual(rec["synonyms"], ["WR"])
        self.assertEqual(rec["spec"]["window"], "period")
        with open(os.path.join(self.root, "index.md"), encoding="utf-8") as fh:
            self.assertIn("Also called: WR.", fh.read())

    def test_missing_fields_are_named(self):
        self.put("metrics/win-rate.md", metric("win-rate", mid=False, synonyms=None, hint=None, spec=None))
        got = " | ".join(self.spec_errors())
        for want in ("x-revops-id", "x-revops-synonyms", "x-revops-hint", "x-revops-spec"):
            self.assertIn(want, got)

    def test_values_outside_the_vocabulary_fail(self):
        self.put("metrics/win-rate.md", metric("win-rate", spec=GOOD_SPEC.replace("window: period", "window: fortnight")))
        self.assertTrue(any("window 'fortnight'" in m for m in self.spec_errors()))
        self.put("metrics/win-rate.md", metric("win-rate", spec=GOOD_SPEC.replace("[segment]", "[mood]")))
        self.assertTrue(any("splits 'mood'" in m for m in self.spec_errors()))
        self.put("metrics/win-rate.md", metric("win-rate", spec=GOOD_SPEC.replace(" }", ", colour: red }")))
        self.assertTrue(any("unknown field 'colour'" in m for m in self.spec_errors()))

    def test_id_must_name_a_stage_and_the_slug(self):
        self.put("metrics/win-rate.md", metric("win-rate", mid="revops.nowhere.win_rate"))
        self.assertTrue(any("revops.<stage>.win_rate" in m for m in self.spec_errors()))
        self.put("metrics/win-rate.md", metric("win-rate", mid="revops.sales.loss_rate"))
        self.assertTrue(any("revops.<stage>.win_rate" in m for m in self.spec_errors()))

    def test_a_name_may_belong_to_one_metric_only(self):
        self.put("metrics/win-rate.md", metric("win-rate", synonyms='["close rate"]'))
        self.put("metrics/close-rate.md", metric("close-rate", synonyms="[]", title="Close rate"))
        self.assertTrue(any("'close rate' is used by more than one metric" in m for m in self.spec_errors()))

    def test_durations_need_a_clock_and_percentiles_need_stats(self):
        dur = ("{ kind: duration, unit: days, aggregation: percentile, window: period, "
               "cohort: closed_in_period, grain: opportunity, direction: lower_better }")
        self.put("metrics/cycle.md", metric("cycle", spec=dur))
        got = " | ".join(self.spec_errors())
        self.assertIn("needs a clock", got)
        self.assertIn("needs stats", got)

    def test_formula_inputs_must_be_metric_pages(self):
        f = ("{ kind: composite, unit: multiple, aggregation: formula, window: period, cohort: none, "
             "grain: company, inputs: [win-rate, nothing-here], direction: higher_better }")
        self.put("metrics/win-rate.md", metric("win-rate"))
        self.put("metrics/ratio.md", metric("ratio", synonyms="[]", spec=f))
        got = " | ".join(self.spec_errors())
        self.assertIn("nothing-here", got)
        self.assertNotIn("names a metric with no page: win-rate", got)
        self.put("metrics/ratio.md", metric("ratio", synonyms="[]", spec=f.replace("inputs: [win-rate, nothing-here], ", "")))
        self.assertTrue(any("needs inputs" in m for m in self.spec_errors()))

    def test_without_a_vocabulary_file_specs_are_not_required(self):
        os.remove(os.path.join(self.root, wg.VOCAB_FILE))
        self.put("metrics/win-rate.md", metric("win-rate", mid=False, spec=None))
        self.assertEqual(self.spec_errors(), [])


class Routing(Bundle):
    def setUp(self):
        super().setUp()
        self.put("metrics/win-rate.md", page('type: Metric\ntitle: "Win rate"', MET_BODY))

    def route(self, load, section, extra=""):
        self.put("CONTEXT.md", "# Wiki routing\n\n| Task | Load | Section |\n|---|---|---|\n"
                 "| Check a metric | %s | %s |\n%s" % (load, section, extra))
        wg.build(self.root)
        return [m for p, m in wg.lint(self.root, today="2026-12-10")["errors"] if p == "/CONTEXT.md"]

    def test_a_good_route_passes(self):
        self.assertEqual(self.route("`metrics/<metric>.md`", '"Definition", "Formula"'), [])

    def test_a_missing_file_fails(self):
        self.assertTrue(any("does not exist" in m for m in self.route("`metrics/win-rates.md`", "full page")))
        self.assertTrue(any("does not exist" in m for m in self.route("`playbooks/*.md`", "full page")))

    def test_a_missing_section_fails(self):
        self.assertTrue(any('"Benchmark"' in m for m in self.route("`metrics/<metric>.md`", '"Benchmark"')))

    def test_a_qualified_section_is_looked_up_in_its_folder(self):
        self.put("failure-modes/x.md", page('type: Failure Mode\ntitle: "X"', "## Signal\n\nx\n"))
        self.assertEqual(self.route("`metrics/<metric>.md`", "\"Formula\"; failure modes' \"Signal\""), [])

    def test_links_and_anchors_must_resolve(self):
        good = "\n[ok](metrics/win-rate.md#formula)\n"
        self.assertEqual(self.route("`metrics/win-rate.md`", "full page", good), [])
        bad = "\n[gone](metrics/loss-rate.md) [anchor](metrics/win-rate.md#no-such-heading)\n"
        got = " | ".join(self.route("`metrics/win-rate.md`", "full page", bad))
        self.assertIn("broken link: metrics/loss-rate.md", got)
        self.assertIn("#no-such-heading points at a heading", got)


class ShippedWiki(unittest.TestCase):
    def test_every_metric_is_catalogued_with_a_spec(self):
        with open(os.path.join(wg.DEFAULT_ROOT, "metrics.json"), encoding="utf-8") as fh:
            recs = json.load(fh)["metrics"]
        pages = [f for f in os.listdir(os.path.join(wg.DEFAULT_ROOT, "metrics")) if f.endswith(".md")]
        self.assertEqual(len(recs), len(pages))
        for r in recs:
            self.assertTrue(r["id"] and r["hint"] and r["spec"], r["slug"])

    def test_every_metric_a_skill_computes_has_a_spec(self):
        with open(os.path.join(wg.DEFAULT_ROOT, "metrics.json"), encoding="utf-8") as fh:
            recs = {r["slug"]: r for r in json.load(fh)["metrics"]}
        for slug, skills in wg.registry_measures(wg.DEFAULT_ROOT).items():
            self.assertIn(slug, recs, "%s computes %s, which has no metric page" % (skills, slug))
            self.assertEqual(recs[slug]["computed_by"], sorted(skills))


class Additivity(unittest.TestCase):
    """Whether a metric's values can be summed comes from its spec, so a dashboard never adds a rate."""

    def test_totals_over_a_period_add(self):
        self.assertEqual(wg.additivity({"kind": "amount", "unit": "currency", "aggregation": "sum",
                                        "window": "period"}), "additive")
        self.assertEqual(wg.additivity({"kind": "amount", "unit": "currency", "aggregation": "formula",
                                        "window": "period"}), "additive")

    def test_a_level_at_a_date_is_a_balance(self):
        self.assertEqual(wg.additivity({"kind": "amount", "unit": "currency", "aggregation": "sum",
                                        "window": "point_in_time"}), "balance")
        self.assertEqual(wg.additivity({"kind": "count", "unit": "count", "aggregation": "latest",
                                        "window": "month"}), "balance")

    def test_rates_averages_and_per_person_figures_never_add(self):
        for spec in ({"kind": "ratio", "unit": "percent", "aggregation": "ratio_of_counts", "window": "period"},
                     {"kind": "count", "unit": "count", "aggregation": "mean", "window": "period"},
                     {"kind": "amount", "unit": "currency", "aggregation": "ratio_of_sums", "window": "period"},
                     {"kind": "amount", "unit": "currency_per_person", "aggregation": "formula",
                      "window": "trailing_12m"},
                     {"kind": "duration", "unit": "days", "aggregation": "median", "window": "period"},
                     {}, None):
            self.assertEqual(wg.additivity(spec), "non_additive", spec)

    def test_the_catalogue_and_the_dashboard_extract_agree(self):
        with open(os.path.join(wg.DEFAULT_ROOT, "metrics.json"), encoding="utf-8") as fh:
            recs = {r["id"]: r for r in json.load(fh)["metrics"]}
        extract = os.path.join(wg.DEFAULT_ROOT, wg.DASHBOARD_SPECS)
        if not os.path.exists(extract):
            self.skipTest("revops-dashboards is not installed beside this skill")
        with open(extract, encoding="utf-8") as fh:
            dash = json.load(fh)["metrics"]
        self.assertEqual(len(dash), len(recs))
        for d in dash:
            self.assertEqual(d["additivity"], recs[d["id"]]["additivity"], d["slug"])
            self.assertEqual(d["additivity"], wg.additivity(recs[d["id"]]["spec"]), d["slug"])

    def test_a_stale_dashboard_extract_fails_the_check(self):
        extract = os.path.join(wg.DEFAULT_ROOT, wg.DASHBOARD_SPECS)
        if not os.path.exists(extract):
            self.skipTest("revops-dashboards is not installed beside this skill")
        pages, _ = wg.load(wg.DEFAULT_ROOT)
        nodes, edges, _ = wg.build_graph(wg.DEFAULT_ROOT, pages)
        self.assertNotIn(wg.DASHBOARD_SPECS, wg.check_generated(wg.DEFAULT_ROOT, pages, nodes, edges))
        with open(extract, encoding="utf-8") as fh:
            keep = fh.read()
        try:
            with open(extract, "w", encoding="utf-8") as fh:
                fh.write(keep.replace('"non_additive"', '"additive"', 1))
            self.assertIn(wg.DASHBOARD_SPECS, wg.check_generated(wg.DEFAULT_ROOT, pages, nodes, edges))
        finally:
            with open(extract, "w", encoding="utf-8") as fh:
                fh.write(keep)


if __name__ == "__main__":
    unittest.main()
