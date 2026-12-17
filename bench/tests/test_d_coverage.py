"""Lane D tests: bench/coverage.py on synthetic keys and the tiny fixture key. Run:
python3 -m unittest discover -s bench/tests -p 'test_d_*.py'
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BENCH)
import coverage as CV  # noqa: E402

MOTION = ["plg", "plg", "plg", "sales_led", "sales_led", "sales_led", "hybrid", "hybrid", "hybrid"]
ERA = ["legacy", "scale_up", "ai_native"] * 3
SLUGS = [f"co{i}" for i in range(9)]
ROSTER = {"companies": [{"slug": s, "motion": MOTION[i], "era": ERA[i], "model": "usage" if i < 2 else "subscription",
                         "size_band": "micro" if i == 0 else "mid", "crm_style": "SF", "currency_tag": "single",
                         "archetype": "x"} for i, s in enumerate(SLUGS)]}
NO_EX = {"cells": [], "hosts": []}


def tags(slug, **kw):
    c = next(c for c in ROSTER["companies"] if c["slug"] == slug)
    t = {"motion": c["motion"], "era": c["era"], "model": c["model"], "size_band": c["size_band"],
         "crm_style": c["crm_style"], "currency": c["currency_tag"], "doc_format": None, "input_kind": None,
         "messy_kind": None}
    t.update(kw)
    return t


def check(slug, skill, ft, plant, cls="recall", hit=True, locate=None, requires=None, run="main", hard=False, **tg):
    c = {"id": f"{slug}-{plant}-{len(str(locate))}-{run}", "skill": skill, "run": run, "class": cls, "finding_type": ft,
         "plant_id": f"{slug}-{plant}", "output_file": "x.csv",
         "locate": locate or {"kind": "csv_row", "match": {"opportunity_id": plant}},
         "expect": {"hit": hit}, "tags": tags(slug, **tg)}
    if requires:
        c["requires"] = requires
    if hard:
        c["hard"] = True
    return c


def keys(checks):
    out = {}
    for c in checks:
        slug = c["id"].split("-")[0]
        out.setdefault(slug, {"schema": "revops-bench.key.v1", "slug": slug, "as_of": "2026-11-30",
                              "world_fingerprint": "0" * 64, "tags": tags(slug), "checks": []})["checks"].append(c)
    return [out[s] for s in sorted(out)]


def cells(res, rule, **kw):
    return [c for c in res["cells"] if c["rule"] == rule and all(c.get(k) == v for k, v in kw.items())]


class FindingTypeCells(unittest.TestCase):
    def test_nine_plants_over_all_slices_meet_the_minimums(self):
        res = CV.build(keys([check(s, "pipeline-forecast", "pushed_3plus", "P1") for s in SLUGS]), ROSTER, {}, NO_EX)
        for rule in ("ft_plants", "ft_companies", "ft_motion", "ft_era"):
            got = cells(res, rule, finding_type="pushed_3plus")
            self.assertTrue(got and all(c["ok"] for c in got), rule)
        self.assertEqual(9, res["matrix"]["pipeline-forecast"]["pushed_3plus"]["plants"])

    def test_missing_motion_is_short_and_suggests_a_matching_company(self):
        res = CV.build(keys([check(s, "pipeline-forecast", "pushed_3plus", "P1") for s in SLUGS if s != "co1"]),
                       ROSTER, {}, NO_EX)
        short = [c for c in res["short"] if c["rule"] == "ft_motion"]
        self.assertEqual(1, len(short))
        self.assertEqual(("plg", 2, 3), (short[0]["value"], short[0]["have"], short[0]["need"]))
        self.assertEqual("co1", short[0]["suggest"][0], "the plg company without the plant comes first")
        self.assertTrue(all(c["motion"] == "plg" for c in ROSTER["companies"] if c["slug"] in short[0]["suggest"]))

    def test_several_checks_of_one_plant_count_once(self):
        ks = keys([check("co0", "claim-check", "false_claim", "C1", locate={"kind": "csv_row", "match": {"id": "a"}}),
                   check("co0", "claim-check", "false_claim", "C1", cls="numeric",
                         locate={"kind": "csv_row", "match": {"id": "a"}, "field": "recomputed"})])
        res = CV.build(ks, ROSTER, {}, NO_EX)
        self.assertEqual(1, res["matrix"]["claim-check"]["false_claim"]["plants"])

    def test_decoy_only_finding_type_counts_decoys(self):
        res = CV.build(keys([check(s, "call-notes", "negated_stage_move", "D1", cls="decoy", hit=False)
                             for s in SLUGS[:2]]), ROSTER, {}, NO_EX)
        row = res["matrix"]["call-notes"]["negated_stage_move"]
        self.assertTrue(row["decoy_only"])
        self.assertEqual(2, row["plants"])
        self.assertEqual(2, cells(res, "ft_plants", finding_type="negated_stage_move")[0]["have"])


class DecoysAndHard(unittest.TestCase):
    def test_decoy_ratio_and_per_company_decoys(self):
        cs = [check("co0", "renewals", "notice_trap", f"R{i}") for i in range(4)]
        cs.append(check("co0", "renewals", "notice_trap", "D1", cls="decoy", hit=False))
        res = CV.build(keys(cs), ROSTER, {}, NO_EX)
        ratio = cells(res, "decoy_ratio", skill="renewals")[0]
        self.assertEqual((1, 2, False), (ratio["have"], ratio["need"], ratio["ok"]))
        per = cells(res, "decoys_per_company", skill="renewals", value="co0")[0]
        self.assertEqual((1, 2), (per["have"], per["need"]))
        self.assertEqual(["co0"], per["suggest"])

    def test_hard_cases_counted_per_skill(self):
        cs = [check(s, "deal-desk", "duplicate_invoice", "H1", hard=True) for s in SLUGS[:6]]
        res = CV.build(keys(cs), ROSTER, {}, NO_EX)
        self.assertTrue(cells(res, "hard", skill="deal-desk")[0]["ok"])
        res = CV.build(keys(cs[:5]), ROSTER, {}, NO_EX)
        self.assertFalse(cells(res, "hard", skill="deal-desk")[0]["ok"])


class SkillSlices(unittest.TestCase):
    def test_cpq_status_from_locate_and_requires(self):
        need = check("co0", "cpq", "over_limit", "Q1", run="Q1",
                     locate={"kind": "json_value", "pointer": "/status", "equals": "needs_approval"})
        at_limit = check("co0", "cpq", "discount_at_limit", "Q2", cls="decoy", hit=False, run="Q2",
                         locate={"kind": "json_value", "pointer": "/status", "equals": "needs_approval"},
                         requires={"kind": "json_value", "pointer": "/status", "equals": "ready"})
        res = CV.build(keys([need, at_limit]), ROSTER, {}, NO_EX)
        self.assertEqual(1, res["special"]["cpq_status"]["needs_approval"])
        self.assertEqual(1, res["special"]["cpq_status"]["ready"])

    def test_claim_verdicts_footing_and_packs(self):
        cs = [check("co0", "claim-check", "false_claim", "C1", run="check",
                    locate={"kind": "csv_row", "match": {"id": "c1", "verdict": "FALSE"}}),
              check("co0", "claim-check", "non_footing_total", "C2", run="check",
                    locate={"kind": "csv_row", "match": {"id": "c2", "verdict": "FALSE"}}),
              check("co0", "claim-check", "pack_refused", "P", cls="robust", run="pack",
                    locate={"kind": "exit_code", "code": "nonzero"}),
              check("co1", "claim-check", "pack_builds", "P", cls="robust", run="pack",
                    locate={"kind": "exit_code", "code": 0})]
        res = CV.build(keys(cs), ROSTER, {}, NO_EX)
        self.assertEqual(2, res["special"]["claim_verdict"]["FALSE"])
        self.assertEqual(1, res["special"]["claim_footing"])
        self.assertEqual({"companies": 2, "refused": 1}, res["special"]["claim_packs"])
        packs = cells(res, "claim_packs")[0]
        self.assertEqual((2, 9), (packs["have"], packs["need"]))

    def test_doc_formats_count_documents_and_companies(self):
        cs = [check(s, "doc-extract", "field_value", f"F{i}", cls="numeric", run=f"DOC{i}", doc_format="pdf")
              for s in SLUGS[:4] for i in range(2)]
        cs.append(check("co0", "doc-extract", "field_value", "F0", cls="numeric", run="DOC0", doc_format="pdf"))
        res = CV.build(keys(cs), ROSTER, {}, NO_EX)
        self.assertEqual({"documents": 8, "companies": 4}, res["special"]["doc_format"]["pdf"])
        self.assertTrue(all(c["ok"] for c in cells(res, "doc_format", value="pdf") +
                            cells(res, "doc_format_companies", value="pdf")))
        self.assertFalse(cells(res, "doc_format", value="html")[0]["ok"])

    def test_call_notes_inputs_are_distinct_files(self):
        cs = [check("co0", "call-notes", "amount_update", "A1", run="notes", input_kind="transcript",
                    locate={"kind": "csv_row", "match": {"call": "c001", "field": "amount"}}),
              check("co0", "call-notes", "stage_update", "A2", run="notes", input_kind="transcript",
                    locate={"kind": "csv_row", "match": {"call": "c001", "field": "stage"}})]
        res = CV.build(keys(cs), ROSTER, {}, NO_EX)
        self.assertEqual({"inputs": 1, "companies": 1}, res["special"]["input_kind"]["transcript"])

    def test_dashboards_need_every_company(self):
        cs = [check(s, "dashboards", "builds", "DB", cls="robust", run="pipeline-forecast",
                    locate={"kind": "exit_code", "code": 0}) for s in SLUGS[:8]]
        res = CV.build(keys(cs), ROSTER, {}, NO_EX)
        c = cells(res, "dashboards", value="pipeline-forecast")[0]
        self.assertEqual((8, 9, ["co8"]), (c["have"], c["need"], c["suggest"]))

    def test_messy_kinds_from_worlds(self):
        wm = {"data-audit": {"cp1252"}, "_by_company": {"co3": {("data-audit", "cp1252")}}}
        cs = [check("co3", "data-audit", "duplicate_pair", "M1", cls="messy", messy_kind="cp1252")]
        res = CV.build(keys(cs), ROSTER, wm, NO_EX)
        c = cells(res, "messy", skill="data-audit", value="cp1252")[0]
        self.assertEqual((1, 3, ["co3"]), (c["have"], c["need"], c["suggest"]))


class Exemptions(unittest.TestCase):
    def test_cell_exemption_lowers_minimum_with_reason(self):
        ex = {"cells": [{"rule": "ft_motion", "skill": "renewals", "finding_type": "seasonal_login_dip", "min": 0,
                         "reason": "single company"},
                        {"rule": "hard", "skill": "nope", "min": 0, "reason": "unused"}], "hosts": []}
        res = CV.build(keys([check("co6", "renewals", "seasonal_login_dip", "S1", cls="decoy", hit=False)]),
                       ROSTER, {}, ex)
        mot = cells(res, "ft_motion", finding_type="seasonal_login_dip")
        self.assertTrue(all(c["ok"] and c["exempt_reason"] == "single company" for c in mot))
        self.assertEqual(1, len(res["unused_exemptions"]))
        self.assertFalse(cells(res, "ft_plants", finding_type="seasonal_login_dip")[0]["ok"])

    def test_host_exclusion_filters_suggestions(self):
        ex = {"cells": [], "hosts": [{"skill": "deal-desk", "finding_type": "usage_overage",
                                      "only": {"model": ["usage"]}, "reason": "usage only"}]}
        res = CV.build(keys([check("co5", "deal-desk", "usage_overage", "U1", cls="decoy", hit=False)]), ROSTER, {},
                       ex)
        c = cells(res, "ft_companies", finding_type="usage_overage")[0]
        self.assertEqual(["co0", "co1"], c["suggest"])

    def test_list_tag_host_rule(self):
        roster = {"companies": [dict(c, messy_kinds=["cp1252"] if c["slug"] == "co4" else ["bom"])
                                for c in ROSTER["companies"]]}
        ex = {"cells": [], "hosts": [{"skill": "data-audit", "finding_type": "cp1252_export",
                                      "only": {"messy_kinds": ["cp1252"]}, "reason": "cp1252 exporters"}]}
        res = CV.build(keys([check("co0", "data-audit", "cp1252_export", "X1", hard=True)]), roster, {}, ex)
        self.assertEqual(["co4"], cells(res, "ft_companies", finding_type="cp1252_export")[0]["suggest"])

    def test_repo_exemptions_file_is_well_formed(self):
        ex = CV.load_exemptions(os.path.join(BENCH, "coverage_exemptions.json"))
        for e in ex["cells"] + ex["hosts"]:
            self.assertTrue(e.get("reason"), e)
        for e in ex["cells"]:
            self.assertIn("min", e)
        for e in ex["hosts"]:
            self.assertTrue(e.get("exclude") or e.get("only"), e)


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-d-cov-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = CV.main(list(args))
        return rc, out.getvalue()

    def test_tiny_key_is_short_and_names_cells(self):
        out = os.path.join(self.tmp, "cov")
        rc, text = self.run_cli("--keys", os.path.join(BENCH, "fixtures", "tiny", "key.json"), "--out", out,
                                "--worlds", os.path.join(self.tmp, "none"))
        self.assertEqual(1, rc)
        self.assertIn("SHORT ft_plants: pipeline-forecast x pushed_3plus: have 1, need 8; could host:", text)
        self.assertIn("SHORT key_missing: * x company=lumenquay", text)
        with open(os.path.join(out, "COVERAGE.md"), encoding="utf-8") as f:
            md = f.read()
        self.assertIn("## Short cells", md)
        with open(os.path.join(out, "coverage.json"), encoding="utf-8") as f:
            first = f.read()
        self.run_cli("--keys", os.path.join(BENCH, "fixtures", "tiny", "key.json"), "--out", out,
                     "--worlds", os.path.join(self.tmp, "none"))
        with open(os.path.join(out, "coverage.json"), encoding="utf-8") as f:
            self.assertEqual(first, f.read(), "deterministic")
        self.assertFalse(json.loads(first)["ok"])

    def test_no_keys_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            rc, _ = self.run_cli("--keys", os.path.join(self.tmp, "none"), "--out", self.tmp)
        self.assertEqual(2, rc)


class ExtensionChecks(unittest.TestCase):
    def test_cohort_3_extension_checks_get_no_cells(self):
        chk = {"id": "a", "skill": "claim-check", "run": "x-more", "class": "recall", "finding_type": "t",
               "locate": {"regex": "text"}, "expect": {"hit": True}}
        self.assertEqual(CV.facts({"slug": "aa", "checks": [chk, dict(chk, skill="win-loss", run="main")]}), [])
        self.assertEqual(len(CV.facts({"slug": "aa", "checks": [dict(chk, run="main", locate={})]})), 1)


class Breadth(unittest.TestCase):
    def test_counts_only_companies_with_a_key_and_skips_absent_fields(self):
        roster = {"companies": [
            {"slug": "aa", "currencies": ["JPY", "USD"], "home_currency": "JPY", "fy_start_month": 4,
             "wiki_segments": ["plg"]},
            {"slug": "bb", "currencies": ["USD", "JPY"], "home_currency": "USD", "fy_start_month": 4,
             "wiki_segments": ["plg"]}]}
        with tempfile.TemporaryDirectory() as d:
            for n in ("plg.md", "smb.md"):
                open(os.path.join(d, n), "w").close()
            res = CV.breadth(roster, ["aa", "bb"], d)
            self.assertEqual([(c["rule"], c["value"], c["have"]) for c in res["short"]], [("wiki_segment", "smb", 0)])
            res = CV.breadth(roster, ["bb"], d)
            self.assertEqual({(c["rule"], c["value"]) for c in res["short"]},
                             {("wiki_segment", "plg"), ("wiki_segment", "smb"), ("currency", "JPY"),
                              ("home_currency", "JPY"), ("fy_start", 4)})
        self.assertEqual(CV.breadth({"companies": [{"slug": "aa"}]}, ["aa"])["cells"], [])


if __name__ == "__main__":
    unittest.main()
