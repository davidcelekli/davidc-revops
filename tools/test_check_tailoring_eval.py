"""Tests for the rules in tools/check_tailoring_eval.py that judge a tailored run (no skill runs here)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_tailoring_eval as t  # noqa: E402

CLIENT = {"size": ["mid-market"], "motion": ["plg"], "model": ["usage-based"]}


class CaseRules(unittest.TestCase):
    def test_relation_reads_match_differ_and_unknown(self):
        self.assertEqual(t.relation(CLIENT, {"size": "mid-market"}, "size"), "match")
        self.assertEqual(t.relation(CLIENT, {"size": "enterprise"}, "size"), "differ")
        self.assertIsNone(t.relation(CLIENT, {}, "size"))
        self.assertIsNone(t.relation(CLIENT, {"complexity": "complex-deal"}, "complexity"))

    def test_a_hybrid_value_neither_matches_nor_differs(self):
        self.assertIsNone(t.relation(CLIENT, {"model": "hybrid-pricing"}, "model"))
        self.assertIsNone(t.relation(CLIENT, {"motion": "hybrid-motion"}, "motion"))
        self.assertEqual(t.relation(CLIENT, {"model": "services-heavy"}, "model"), "differ")

    def test_dominates_needs_every_axis_at_least_as_close_and_one_closer(self):
        near = {"size": "mid-market", "motion": "plg"}
        far = {"size": "mid-market", "motion": "field-sales"}
        self.assertTrue(t.dominates(CLIENT, near, far))
        self.assertFalse(t.dominates(CLIENT, far, near))
        self.assertFalse(t.dominates(CLIENT, near, near))
        # closer on size, farther on pricing: weights would decide, so neither dominates
        self.assertFalse(t.dominates(CLIENT, {"size": "mid-market", "model": "seat-subscription"},
                                     {"size": "enterprise", "model": "usage-based"}))

    def test_cases_fit_flags_a_case_with_no_shared_axis_and_a_closer_one_left_out(self):
        pool = {"a": {"size": "mid-market", "motion": "plg"}, "b": {"size": "mid-market"},
                "c": {"size": "enterprise"}}
        self.assertEqual(t.cases_fit(CLIENT, ["a", "b"], pool), [])
        bad = t.cases_fit(CLIENT, ["b", "c"], pool)
        self.assertTrue(any("c shares no axis" in x for x in bad))
        self.assertTrue(any("a is left out" in x for x in bad))
        self.assertTrue(any("listed second" in x for x in t.cases_fit(CLIENT, ["b", "a"], pool)))


class ReportRules(unittest.TestCase):
    BODY = "# Deal desk report\n\nSome findings.\n"

    def tailored(self):
        section = t.SECTION + "\n\nProfile: x.\n\n- a line\n\nWhat was adapted: kept 1 line.\n\n"
        return "# Deal desk report\n\n" + section + "Some findings.\n"

    def test_strip_section_gives_back_the_untailored_report(self):
        self.assertEqual(t.strip_section(self.tailored()), t.body_as_placed(self.BODY))
        self.assertEqual(t.strip_section(self.BODY), self.BODY)

    def test_a_dropped_finding_is_seen(self):
        cut = self.tailored().replace("Some findings.\n", "")
        self.assertNotEqual(t.strip_section(cut), t.body_as_placed(self.BODY))

    def test_body_as_placed_keeps_one_blank_line_under_the_title(self):
        self.assertEqual(t.body_as_placed("# T\nx\n"), "# T\n\nx\n")
        self.assertEqual(t.body_as_placed("no title\n"), "no title\n")

    def test_command_for_swaps_the_out_folder_and_adds_the_profile(self):
        cmd = "python3 skills/x/scripts/y.py --in a.csv --out out/evals/q/x"
        self.assertEqual(t.command_for(cmd, "o", None)[-2:], ["--out", "o"])
        self.assertEqual(t.command_for(cmd, "o", "p.json")[-4:], ["--out", "o", "--profile", "p.json"])


class CoverageCheck(unittest.TestCase):
    RESULTS = ("# Tailoring eval results\n\n## Acme (`acme`)\n\n| Skill | Check | Result | Evidence |\n|---|---|---|---|\n"
               "| revops-deal-desk | T1 | PASS | untailored |\n| revops-deal-desk | T2 | PASS | identical |\n\n"
               "## Worked cases called closest (coverage, not pass or fail)\n\n| revops-not-a-row | x |\n")

    def test_recorded_pairs_reads_each_company_section_only(self):
        self.assertEqual(t.recorded_pairs(self.RESULTS), {("acme", "revops-deal-desk")})

    def make_root(self, results, skills):
        import json
        import tempfile
        root = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, root)
        for d in ("evals/tailoring/keys", "evals/acme"):
            os.makedirs(os.path.join(root, d))
        with open(os.path.join(root, "evals/tailoring/keys/acme.json"), "w") as fh:
            json.dump({"company": "acme"}, fh)
        cmds = {}
        for s in skills:
            script = "skills/%s/scripts/run.py" % s
            os.makedirs(os.path.join(root, os.path.dirname(script)))
            with open(os.path.join(root, script), "w") as fh:
                fh.write("revops_profile.run_main(main, None, __file__, fail)\n")
            cmds[s] = "python3 %s --out out/x" % script
        with open(os.path.join(root, "evals/acme/answer_key.json"), "w") as fh:
            json.dump({"commands": cmds}, fh)
        with open(os.path.join(root, t.RESULTS), "w") as fh:
            fh.write(results)
        return root

    def test_check_coverage_passes_when_the_results_match(self):
        ok, msg = t.check_coverage(self.make_root(self.RESULTS, ["revops-deal-desk"]))
        self.assertTrue(ok, msg)

    def test_check_coverage_fails_on_a_new_skill_and_names_the_rerun(self):
        ok, msg = t.check_coverage(self.make_root(self.RESULTS, ["revops-deal-desk", "revops-renewals"]))
        self.assertFalse(ok)
        self.assertIn("acme/revops-renewals", msg)
        self.assertIn(t.RERUN, msg)

    def test_tailors_finds_both_ways_a_skill_tailors(self):
        self.assertTrue(t.tailors("return revops_profile.run_main(_main, argv, __file__, fail)"))
        self.assertTrue(t.tailors("revops_profile.apply(company, a.out, __file__)"))
        self.assertFalse(t.tailors("import revops_profile  # labels only"))

    def test_check_coverage_fails_on_a_dropped_skill(self):
        ok, msg = t.check_coverage(self.make_root(self.RESULTS, []))
        self.assertFalse(ok)
        self.assertIn("no longer in the eval commands", msg)


if __name__ == "__main__":
    unittest.main()
