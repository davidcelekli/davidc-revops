#!/usr/bin/env python3
"""Tests for tools/check_consistency.py on small synthetic outputs (no skill is run).

    python3 -m unittest tools/test_check_consistency.py
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_consistency as cc  # noqa: E402


def obs(family, skill, def_key, label, value, unit="pct", group="company", context="", dp=None, scope="overall",
        file=None):
    return cc.Obs(family, skill, def_key, label, value, unit, scope=scope, group=group,
                  file=file or f"{skill}/out.json", path="x", dp=dp, context=context)


def statuses(res):
    return [r[0] for r in res]


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        if isinstance(data, str):
            fh.write(data)
        else:
            json.dump(data, fh)


class Precision(unittest.TestCase):
    def test_decimals_and_shown_values(self):
        self.assertEqual(cc.decimals(0.2817), 4)
        self.assertEqual(cc.decimals(99.5), 1)
        self.assertEqual(cc.decimals(8), 0)
        self.assertEqual(cc.parse_shown("28%")[:3], (28.0, 0, "pct"))
        self.assertEqual(cc.parse_shown("2.11x")[:3], (2.11, 2, "x"))
        v, dp, unit = cc.parse_shown("$1.22M")
        self.assertEqual((round(v), dp, unit), (1220000, -4, "money"))

    def test_fraction_to_percent_keeps_precision(self):
        self.assertEqual(cc.as_pct(0.27), (27.0, 0))
        self.assertEqual(cc.as_pct(0.2817), (28.17, 2))


class Compare(unittest.TestCase):
    def test_equal_within_shown_precision_is_ok(self):
        a = obs("win rate", "pipeline-forecast", "wr.count.broad.4fq", "Win rate", 28.17, dp=2)
        b = obs("win rate", "claim-check", "wr.count.broad.4fq", "win rate", 28, dp=0)
        self.assertEqual(statuses(cc.compare([a, b])), ["OK"])

    def test_planted_disagreement_same_definition_is_an_error(self):
        a = obs("win rate", "pipeline-forecast", "wr.count.broad.4fq", "Win rate", 28.17, dp=2)
        b = obs("win rate", "win-loss", "wr.count.broad.4fq", "Win rate", 31.5, dp=1)
        res = cc.compare([a, b])
        self.assertEqual(statuses(res), ["ERROR"])
        self.assertIn("28.17", res[0][5])
        self.assertIn("31.5", res[0][5])
        self.assertIn("pipeline-forecast/out.json", res[0][5])
        self.assertIn("win-loss/out.json", res[0][5])

    def test_different_definitions_stated_in_the_text_is_a_warning(self):
        a = obs("win rate", "pipeline-forecast", "wr.count.broad.4fq", "Win rate", 28.17, dp=2,
                context="Win rate, 355 deals closed 2025-Q4 to 2026-Q3")
        b = obs("win rate", "territories", "wr.value.t12m", "value win rate", 26.6, dp=1,
                context="value win rate (won amount / closed amount), deals closed in the last 12 months")
        res = cc.compare([a, b])
        self.assertEqual(statuses(res), ["WARNING"])
        self.assertIn("differs by definition", res[0][5])

    def test_different_definitions_under_a_bare_label_is_an_error(self):
        a = obs("sales cycle", "pipeline-forecast", "cycle.won.4fq", "Median won cycle", 99.5, unit="days",
                context="Median won cycle: 99.5 days. Window: the 4-quarter window (2025-Q4 to 2026-Q3)")
        b = obs("sales cycle", "data-audit", "cycle.won.all", "median won cycle", 97, unit="days",
                context="aged: open 291 days, over 2x the median won cycle (97 days, 176 won deals)")
        res = cc.compare([a, b])
        self.assertEqual(statuses(res), ["ERROR"])
        self.assertIn("data-audit", res[0][5])
        self.assertIn("'all'", res[0][5])

    def test_text_naming_the_other_definition_is_called_out(self):
        a = obs("win rate", "claim-check", "wr.count.broad.4fq", "win rate", 28, dp=0,
                context="Win rate over the trailing year: 28% (n=355)")
        b = obs("win rate", "territories", "wr.count.t12m", "count win rate", 27, dp=0,
                context="count win rate, deals closed in the last 12 months")
        res = cc.compare([a, b])
        self.assertEqual(statuses(res), ["ERROR"])
        self.assertIn("names 't12m' instead", res[0][5])

    def test_no_shared_input_is_not_assessed(self):
        a = obs("attainment", "territories", "att.median.ramped.t12m", "attainment", 96, group="territories")
        b = obs("attainment", "quota-capacity", "att.median.ramped.plan", "median attainment", 74.4,
                group="quota")
        res = cc.compare([a, b])
        self.assertEqual(statuses(res), ["N/A"])
        self.assertIn("not assessed", res[0][5])

    def test_value_never_shown_to_a_reader_needs_no_qualifier(self):
        a = obs("sales cycle", "pipeline-forecast", "cycle.won.4fq", "Median won cycle", 99.5, unit="days",
                context="the 4-quarter window")
        b = obs("sales cycle", "territories", "cycle.won.t12m", "median won cycle", 101, unit="days", context=None)
        self.assertEqual(statuses(cc.compare([a, b])), ["WARNING"])

    def test_different_scopes_are_not_paired(self):
        a = obs("pipeline coverage", "pipeline-forecast", "cov.open.period", "coverage", 1.5, unit="x",
                scope="2026-Q4")
        b = obs("pipeline coverage", "claim-check", "cov.open.period", "coverage", 2.1, unit="x", scope="2027-Q1")
        self.assertEqual(cc.compare([a, b]), [])


class ApprovalReplica(unittest.TestCase):
    """The bug that started this: 37 'approved below policy' on the dashboard, 32 in the pack."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        d = os.path.join(self.tmp, "deal-desk")
        write(os.path.join(d, "deal_desk_summary.json"),
              {"won_deals": 110, "rule_counts": {"under_approved": 32, "nonstandard_unapproved": 5}})
        write(os.path.join(d, "report.md"), "# Deal desk\n32 won deals were approved below their discount level.\n")

    def plan(self, claim_text):
        dash = os.path.join(self.tmp, "dash-deal-desk")
        write(os.path.join(dash, "dashboard.json"),
              {"widgets": [], "sections": [{"id": "risk", "claim": claim_text}]})
        write(os.path.join(dash, "data", "kpis.csv"), "metric,value,target,target_source\n")
        pack = os.path.join(self.tmp, "pack")
        write(os.path.join(pack, "claims.json"), {"claims": [
            {"id": "under_approved", "metric": "won deals above their approval level", "value": "32",
             "text": "32 of 110 won deals carried a discount above their approval level.",
             "source": {"json": "deal-desk/deal_desk_summary.json", "path": "rule_counts.under_approved"}}]})
        write(os.path.join(pack, "pack.md"), "32 of 110 won deals carried a discount above their approval level.\n")
        return [("deal-desk", [], os.path.join(self.tmp, "deal-desk"), "company"),
                ("dashboards:deal-desk", [], dash, "company"), ("claim-check", [], pack, "company")]

    def run_checks(self, plan):
        o, texts = cc.extract(plan)
        return o, cc.compare(o) + cc.scan_text(texts, o)

    def test_discount_label_on_the_discount_and_terms_count_fails(self):
        _, res = self.run_checks(self.plan("37 won deals were signed below the approver their discount needed"))
        errs = [r for r in res if r[0] == "ERROR"]
        self.assertEqual(len(errs), 1)
        self.assertIn("says 37", errs[0][5])
        self.assertIn("appr.discount is 32", errs[0][5])

    def test_labelled_split_passes(self):
        o, res = self.run_checks(self.plan(
            "37 won deals lacked the approval their discount or terms needed (32 on discount, 5 on terms)"))
        self.assertNotIn("ERROR", statuses(res))
        pack = [x for x in o if x.skill == "claim-check"]
        self.assertEqual([(x.def_key, x.value) for x in pack], [("appr.discount", 32.0)])

    def test_risk_sentence_naming_discount_or_terms_is_the_total(self):
        # B2: the dashboards' risk sentence now says "discount or terms" and carries the split
        _, res = self.run_checks(self.plan("37 won deals were signed below the approver their discount or terms "
                                           "needed (32 on discount, 5 on non-standard terms)"))
        self.assertNotIn("ERROR", statuses(res))
        _, res = self.run_checks(self.plan("35 won deals were signed below the approver their discount or terms "
                                           "needed"))
        errs = [r for r in res if r[0] == "ERROR"]
        self.assertEqual(len(errs), 1)
        self.assertIn("appr.discount+terms is 37", errs[0][5])

    def test_unlabelled_total_against_the_pack_fails(self):
        a = obs("under-approved deals", "dashboards", "appr.discount+terms", "approved below policy", 37,
                unit="count", context="37 won deals approved below policy")
        b = obs("under-approved deals", "claim-check", "appr.discount", "won deals above their approval level", 32,
                unit="count", context="32 won deals carried a discount above their approval level")
        res = cc.compare([a, b])
        self.assertEqual(statuses(res), ["ERROR"])
        self.assertIn("dashboards shows 37", res[0][5])


class Extractors(unittest.TestCase):
    def test_missing_output_gives_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            for fn in cc.EXTRACT.values():
                self.assertEqual(fn(os.path.join(t, "absent"), "company"), [])
            self.assertEqual(cc.x_revenue_dashboard(t, "revenue"), [])

    def test_pipeline_and_win_loss_from_the_same_file_agree(self):
        with tempfile.TemporaryDirectory() as t:
            write(os.path.join(t, "pipeline", "pipeline_summary.json"),
                  {"win_rate": {"used": "broad", "used_count": 0.2817}, "median_won_cycle_days": 99.5})
            write(os.path.join(t, "pipeline", "report.md"),
                  "Data: the 4-quarter window (2025-Q4 to 2026-Q3).\n## Win rate\n- Broad (counting no-decisions)"
                  ": 28% by count\n- Median won cycle: 99.5 days.\n")
            write(os.path.join(t, "win-loss", "win_loss_summary.json"),
                  {"win_rate": {"used": "broad", "used_count": 0.2817, "definition": "won / (won + lost + "
                                "no-decision) by count"}, "window": {"quarters": ["2025-Q4", "2026-Q3"]}})
            o, _ = cc.extract([("pipeline-forecast", [], os.path.join(t, "pipeline"), "company"),
                               ("win-loss", [], os.path.join(t, "win-loss"), "company")])
            res = [r for r in cc.compare(o) if r[1] == "win rate"]
            self.assertEqual(statuses(res), ["OK"])


    def test_cac_payback_rows_carry_their_revenue_term(self):
        # the dashboards row is "CAC payback (net new ARR)", marketing-performance's "CAC payback (new-customer ARR)"
        with tempfile.TemporaryDirectory() as t:
            write(os.path.join(t, "dash", "dashboard.html"),
                  '<tr><th scope="row">CAC payback (net new ARR)</th><td>23.6 months</td><td class="wide">prior-period '
                  'S&M ÷ (net new ARR × gross margin) × 12</td></tr>')
            got = cc.x_revenue_dashboard(os.path.join(t, "dash"), "revenue")
            self.assertEqual([(o.family, o.value, o.label) for o in got],
                             [("CAC/payback", 23.6, "CAC payback (net new ARR)")])
            write(os.path.join(t, "mp", "marketing_summary.json"),
                  {"cac_payback": {"trailing": {"payback_months": 14.2}}})
            got = cc.x_marketing(os.path.join(t, "mp"), "marketing")
            self.assertEqual(got[0].label, "CAC payback (new-customer ARR)")
            a, b = cc.x_revenue_dashboard(os.path.join(t, "dash"), "g")[0], cc.x_marketing(os.path.join(t, "mp"), "g")[0]
            self.assertEqual(cc.unclear_sides(a, b), [])     # each names its own revenue term

    def test_deal_journeys_win_rate_tile_states_its_window(self):
        # D5: the tile's period now carries the closed window, which names the 4 quarters
        per = ("100 won of 355, closed 2025-10-01 to 2026-09-30 (the 4 full quarters before 2026-Q4, as the "
               "pipeline forecast counts them)")
        self.assertRegex(per, cc.TOKEN_RE["4fq"])
        self.assertNotRegex("100 won of 355", cc.TOKEN_RE["4fq"])


class Cli(unittest.TestCase):
    def test_exit_1_on_error_and_0_without(self):
        bad = {"dataset": "x", "status": {}, "obs": [], "matrix": [],
               "results": [("ERROR", "win rate", "overall", None, None, "planted")]}
        good = dict(bad, results=[("WARNING", "win rate", "overall", None, None, "differs by definition: x")])
        with tempfile.TemporaryDirectory() as t:
            for rep, code in ((bad, 1), (good, 0)):
                orig = cc.check_dataset
                cc.check_dataset = lambda n, w, s, rep=rep: rep
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        got = cc.main(["--dataset", "tallowfin", "--work", t, "--skip-run", "--json"])
                finally:
                    cc.check_dataset = orig
                self.assertEqual(got, code)

    def test_dataset_may_be_given_as_a_folder(self):
        seen = []
        orig = cc.check_dataset
        cc.check_dataset = lambda n, w, s: seen.append(n) or {"dataset": n, "status": {}, "obs": [], "matrix": [],
                                                              "results": []}
        try:
            with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
                cc.main(["--dataset", "evals/tallowfin/", "--work", t, "--skip-run", "--json"])
                cc.main(["--dataset", "sample-data", "--work", t, "--skip-run", "--json"])
        finally:
            cc.check_dataset = orig
        self.assertEqual(seen, ["tallowfin", "sample"])

    def test_refuses_the_wiki_set_and_a_work_folder_inside_the_repo(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                cc.main(["--dataset", "wiki", "--work", tmp])
            with self.assertRaises(SystemExit):
                cc.main(["--dataset", "tallowfin", "--work", os.path.join(cc.ROOT, "out", "cc")])

    def test_never_plans_a_read_of_evals_wiki(self):
        self.assertNotIn("wiki", cc.EVAL_COMPANIES)
        with tempfile.TemporaryDirectory() as t:
            plans = [cc.eval_plan(c, t) for c in cc.EVAL_COMPANIES] + [cc.sample_plan(t)]
        for plan in plans:
            for _name, argv, _out, _grp in plan:
                self.assertFalse(any("evals/wiki" in str(a) for a in argv))

    def test_inventory_rows_are_complete(self):
        for row in cc.INVENTORY:
            self.assertEqual(len(row), 6, row)
        for key in cc.AXIS:
            self.assertIn(key, cc.TOKEN_RE)


if __name__ == "__main__":
    unittest.main()
