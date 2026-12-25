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


if __name__ == "__main__":
    unittest.main()
