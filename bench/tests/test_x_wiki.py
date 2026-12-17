"""Wiki coverage: the metric oracle against hand-worked figures, the module's inputs and checks, and the coverage gate.

No skill runs here. Every expected figure is worked out in the test that uses it."""
import datetime as dt
import hashlib
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BENCH / "gen"), str(BENCH)]
import ext  # noqa: E402
import ext_jobs  # noqa: E402
import validate  # noqa: E402
import wiki_coverage as C  # noqa: E402
from ext import wiki_metrics as W  # noqa: E402

WIKI_DIR = BENCH.parent / "skills/revops-complete-audit/references/wiki"


class Oracle(unittest.TestCase):
    def test_coverage_is_over_what_is_left_to_sell(self):
        self.assertEqual(W.to_go(300, 250, 100), 2)  # 300 / (250 - 100)
        self.assertIsNone(W.to_go(300, 100, 100))
        self.assertIsNone(W.to_go(300, 100, 130))

    def test_retention_follows_the_customers_of_the_first_month(self):
        rows = [("a", "m1", 100, 0, 20, 0, 0), ("a", "m2", 120, 0, 0, 0, 0), ("b", "m1", 60, 0, 0, 30, 0), ("b", "m2", 30, 0, 0, 0, 30),
                ("c", "m1", 40, 0, 0, 0, 0), ("c", "m2", 40, 0, 0, 0, 0), ("new", "m1", 0, 500, 0, 0, 0), ("new", "m2", 500, 0, 100, 0, 0)]
        got = W.retention(rows, ["m1", "m2"])
        self.assertAlmostEqual(got["nrr"], (120 + 0 + 40) / 200)
        self.assertAlmostEqual(got["grr"], (100 + 0 + 40) / 200)
        self.assertAlmostEqual(got["logo_churn"], 1 / 3)

    def test_a_loss_after_growth_stops_at_the_starting_revenue(self):
        rows = [("a", "m1", 100, 0, 50, 0, 0), ("a", "m2", 150, 0, 0, 0, 150), ("b", "m1", 100, 0, 0, 0, 0)]
        self.assertAlmostEqual(W.retention(rows, ["m1", "m2"])["grr"], 0.5)

    def test_no_customer_at_the_start_is_no_rate(self):
        got = W.retention([("a", "m1", 0, 50, 0, 0, 0)], ["m1"])
        self.assertIsNone(got["nrr"])
        self.assertIsNone(got["logo_churn"])

    def test_business_hours_skip_nights_and_weekends(self):
        fri, mon = dt.datetime(2026, 11, 27, 15), dt.datetime(2026, 11, 30, 11)
        self.assertEqual(W.business_hours(fri, mon), 4)  # 15-17 on Friday, 9-11 on Monday
        self.assertEqual(W.business_hours(dt.datetime(2026, 11, 28, 10), dt.datetime(2026, 11, 29, 10)), 0)
        self.assertEqual(W.business_hours(dt.datetime(2026, 11, 30, 7), dt.datetime(2026, 11, 30, 20)), 8)

    def test_lift_and_auc(self):
        got = W.lift_table([("Red", True), ("Red", True), ("Red", False), ("Green", True)] + [("Green", False)] * 6)
        self.assertAlmostEqual(got["lift"]["Red"], (2 / 3) / 0.3)
        self.assertAlmostEqual(got["lift"]["Green"], (1 / 7) / 0.3)
        self.assertEqual((got["missed"], got["false_alarms"]), (1, 1))
        # 3 churned x 7 kept = 21 pairs: each red one beats 6 and ties 1; the green one ties 6 and loses 1
        self.assertAlmostEqual(got["auc"], (2 * 6.5 + 3) / 21)
        self.assertIsNone(W.lift_table([("Red", False)])["auc"])

    def test_board_ratios(self):
        bridge = [dict(start=1000, new=100, expansion=0, contraction=0, churn=0, end=1100), dict(start=1100, new=50, expansion=50, contraction=0, churn=0, end=1200),
                  dict(start=1200, new=0, expansion=0, contraction=0, churn=0, end=1200), dict(start=1200, new=200, expansion=40, contraction=10, churn=30, end=1400)]
        fin = [dict(free_cash_flow=-25, revenue=250, sm_expense=80, net_burn=90, cash=600, headcount=10, customers_churned=2, customers_start=50, ltv=90, cac=30)] * 4
        got = W.board(bridge, fin)
        self.assertEqual(got["net_new"], 200)
        self.assertEqual(got["quick"], 6)         # 240 / 40
        self.assertEqual(got["magic"], 2.5)       # 200 / 80
        self.assertEqual(got["burn"], 0.45)       # 90 / 200
        self.assertAlmostEqual(got["rule40"], 30)  # 40% growth, -10% margin
        self.assertEqual(got["runway"], 20)       # 600 / (90 / 3)
        self.assertEqual((got["per_head"], got["logo"], got["ltv_cac"]), (140, 4, 3))

    def test_board_ratios_with_nothing_to_divide_by(self):
        bridge = [dict(start=1000, new=0, expansion=0, contraction=0, churn=0, end=1000)] * 4
        fin = [dict(free_cash_flow=5, revenue=250, sm_expense=80, net_burn=-5, cash=600, headcount=10, customers_churned=0, customers_start=50, ltv=90, cac=30)] * 4
        got = W.board(bridge, fin)
        self.assertEqual((got["quick"], got["burn"], got["runway"]), (None, None, None))

    def test_discount_is_weighted_by_list_price(self):
        self.assertAlmostEqual(W.weighted_discount([(900, 810), (100, 50)]), 0.14)  # the plain mean would say 30%
        self.assertIsNone(W.weighted_discount([]))

    def test_percentile_refuses_an_n_where_methods_differ(self):
        self.assertEqual(W.rank_pct(list(range(11)), 80), 8)
        with self.assertRaises(ValueError):
            W.rank_pct(list(range(10)), 80)


def digest(folder):
    h = hashlib.sha256()
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(folder)).encode() + p.read_bytes())
    return h.hexdigest()


class Module(unittest.TestCase):
    """Two companies: one whose year starts in January, one whose year does not; one on each side of the plant/look-alike draw."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.worlds, months, sides = {}, set(), set()
        for f in sorted((BENCH / "worlds").glob("*/world.json")):
            w = json.loads(f.read_text(encoding="utf-8"))
            month, side = w["company"]["fy_start_month"] == 1, W.Lane(w, cls.tmp.name).odd
            if month not in months and side not in sides:
                months.add(month)
                sides.add(side)
                cls.worlds[w["company"]["slug"]] = w
            if len(cls.worlds) == 2:
                break
        cls.built = {s: W.build(w, Path(cls.tmp.name) / s) for s, w in cls.worlds.items()}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def checks(self):
        return [(s, c) for s, b in self.built.items() for c in b["checks"]]

    def test_two_companies_that_differ(self):
        self.assertEqual(len(self.worlds), 2)

    def test_same_bytes_twice(self):
        for s, w in self.worlds.items():
            with tempfile.TemporaryDirectory() as again:
                self.assertEqual(W.build(w, Path(again)), self.built[s])
                self.assertEqual(digest(again), digest(Path(self.tmp.name) / s))

    def test_files_stay_small_and_in_their_folder(self):
        for s in self.worlds:
            files = [p for p in (Path(self.tmp.name) / s).rglob("*") if p.is_file()]
            self.assertLess(sum(p.stat().st_size for p in files), 2.5e6)
            for p in files:
                self.assertEqual(p.relative_to(Path(self.tmp.name) / s).parts[1], W.SUB)

    def test_jobs_are_valid_and_every_check_has_one(self):
        for s, b in self.built.items():
            self.assertEqual(ext_jobs.validate(b["jobs"]), [])
            runs = {(j["skill"], j["run"]) for j in b["jobs"]}
            self.assertEqual({(c["skill"], c["run"]) for c in b["checks"]} - runs, set())
            for j in b["jobs"]:
                for x in j["steps"][0]["argv"]:
                    if x.startswith("{data}/"):
                        self.assertTrue((Path(self.tmp.name) / s / x[7:]).exists(), x)

    def test_checks_are_unique_gated_and_cite_their_page(self):
        for s, b in self.built.items():
            ids = [c["id"] for c in b["checks"]]
            self.assertEqual(len(ids), len(set(ids)))
        for s, c in self.checks():
            page = W.WIKI[c["finding_type"]]
            self.assertIn(f"wiki={page}", c["note"])
            self.assertTrue((WIKI_DIR / page).is_file(), page)
            if c["expect"].get("hit") is False:
                self.assertIn("requires", c, c["id"])

    def test_every_declared_type_is_built(self):
        self.assertEqual({c["finding_type"] for _, c in self.checks()}, set(W.WIKI))

    def test_a_key_with_these_checks_is_valid(self):
        schema = json.loads((BENCH / "schema/key.v1.json").read_text(encoding="utf-8"))
        for s, w in self.worlds.items():
            with tempfile.TemporaryDirectory() as d:
                checks = ext.build(w, Path(d), ("wiki_metrics",))
            key = json.loads((BENCH / "keys/ambershale.json").read_text(encoding="utf-8"))
            self.assertEqual(validate.validate({**key, "checks": [{**c, "tags": key["checks"][0]["tags"]} for c in checks]}, schema), [])

    def test_a_definition_gap_says_so_in_its_note(self):
        for s, c in self.checks():
            self.assertEqual("differs from the skill's own rule" in c["note"], c["finding_type"] in W.GAPS, c["id"])


class Coverage(unittest.TestCase):
    PAGES = ["metrics/a.md", "sources/s.md"]
    PLAN = {"pages": {"metrics/a.md": {"status": "tested", "grades": "value", "tests": [{"skill": "x", "types": ["t"], "cited": True}]}},
            "folders": {"sources": {"status": "not_testable", "reason": "evidence"}}}
    KEY = {"slug": "co", "checks": [{"id": "1", "skill": "x", "finding_type": "t", "note": "2 / 4; wiki=metrics/a.md"}]}

    def run_it(self, pages=None, plan=None, key=None):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "keys").mkdir()
            (d / "keys/co.json").write_text(json.dumps(key or self.KEY))
            (d / "map.json").write_text(json.dumps(plan or self.PLAN))
            (d / "graph.json").write_text(json.dumps({"nodes": [{"path": "/" + p} for p in pages or self.PAGES]}))
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                code = C.main(["--keys", str(d / "keys"), "--map", str(d / "map.json"), "--graph", str(d / "graph.json"), "--out", str(d / "o")])
            return code, out.getvalue(), json.loads((d / "o/wiki.json").read_text()), (d / "o/WIKI.md").read_text()

    def plan(self, **change):
        return {**self.PLAN, "pages": {"metrics/a.md": {**self.PLAN["pages"]["metrics/a.md"], **change}}}

    def test_a_full_map_passes(self):
        code, _, got, text = self.run_it()
        self.assertEqual((code, got["short"], got["pages"][0]["checks"]), (0, [], 1))
        self.assertIn("No page is short", text)

    def test_a_page_nobody_mapped_is_short(self):
        code, out, _, _ = self.run_it(pages=self.PAGES + ["metrics/b.md"])
        self.assertEqual(code, 1)
        self.assertIn("SHORT metrics/b.md: no entry", out)

    def test_a_named_test_with_no_check_is_short(self):
        other = {"slug": "co", "checks": [{**self.KEY["checks"][0], "note": "wiki=metrics/other-a.md"}]}
        self.assertEqual(self.run_it(key=other)[0], 1)  # the type exists, but no check of it cites this page
        self.assertEqual(self.run_it(key=other, plan=self.plan(tests=[{"skill": "x", "types": ["t"]}]))[0], 0)

    def test_no_reason_is_short(self):
        for change in ({"status": "not_testable", "tests": []}, {"status": "audit_interview"}, {"grades": "part"}, {"tests": []}, {"status": "planned"}):
            self.assertEqual(self.run_it(plan=self.plan(**change))[0], 1, change)

    def test_an_interview_cannot_pass_as_a_data_test(self):
        key = {"slug": "co", "checks": [{**self.KEY["checks"][0], "skill": "complete-audit"}]}
        self.assertEqual(self.run_it(key=key, plan=self.plan(tests=[{"skill": "complete-audit", "types": ["t"], "cited": True}]))[0], 1)

    def test_a_data_check_citing_an_untested_page_must_be_answered(self):
        key = {"slug": "co", "checks": [{"id": "1", "skill": "complete-audit", "finding_type": "f", "note": "wiki: metrics/a.md"},
                                        {"id": "2", "skill": "x", "finding_type": "t", "note": "wiki: metrics/a.md"}]}
        says = dict(status="audit_interview", reason="asked", tests=[{"skill": "complete-audit", "types": ["f"], "cited": True}])
        code, out, _, _ = self.run_it(key=key, plan=self.plan(**says))
        self.assertEqual(code, 1)
        self.assertIn("yet t cites or claims it", out)
        self.assertEqual(self.run_it(key=key, plan=self.plan(**says, considered={"t": "an input to it"}))[0], 0)

    def test_a_page_the_wiki_lost_is_short(self):
        self.assertEqual(self.run_it(pages=["sources/s.md"])[0], 1)

    def test_bad_input_is_a_usage_error(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(C.main(["--keys", "/nowhere"]), 2)

    def test_the_real_map_names_every_page_and_every_type_of_this_module(self):
        plan = C.read(BENCH / "wiki_map.json")
        pages = [n["path"].lstrip("/") for n in C.read(C.GRAPH)["nodes"]]
        self.assertEqual([p for p in pages if not C.entry_of(p, plan)], [])
        self.assertEqual([p for p in plan["pages"] if p not in pages], [])
        for kind, page in W.WIKI.items():
            self.assertIn(kind, [t for x in plan["pages"][page].get("tests", []) for t in x["types"]], page)

    def test_every_case_teaches_something_that_has_a_row(self):
        plan = C.read(BENCH / "wiki_map.json")
        for p, e in plan["pages"].items():
            if p.startswith("cases/"):
                self.assertTrue(e["lessons"], p)
                self.assertTrue(any(plan["pages"][x]["status"] != "not_testable" for x in e["lessons"]), p)

    def test_reported_counts_are_the_keys_counts(self):
        _, _, got, text = self.run_it()
        self.assertTrue(re.search(r"\| a \| Tested from data \| value \| 1 \| 1 \| x: t 1 \|", text))
        self.assertEqual(got["totals"], {"tested": 1, "audit_interview": 0, "not_testable": 1})


if __name__ == "__main__":
    unittest.main()
