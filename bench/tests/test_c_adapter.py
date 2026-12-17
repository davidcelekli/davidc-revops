"""Lane C: bench/adapter.py grading semantics (key.v1) on synthetic run folders."""
import json
import os
import tempfile
import unittest

import c_helpers as h
import adapter

CSV = "opportunity_id,reasons,amount,flag\nO1,close date pushed 4 times,\"CA$1,200.50\",Over cap\nO2,,(300),Within cap\n"
SUMMARY = {"traps": {"missed_window": ["K1", 7]}, "fields": [{"name": "cap", "status": "found", "value": "5%"},
                                                             {"name": "cap", "status": "not found", "value": None}],
           "status": "ready", "ignored": 2}


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        c = h.check
        self.checks = [
            c("t-csv", "pipeline-forecast", "main", "recall",
              {"kind": "csv_row", "match": {"opportunity_id": "O1"}, "regex": {"reasons": r"pushed \d+ times"}}, {"hit": True}),
            c("t-csv-decoy", "pipeline-forecast", "main", "decoy",
              {"kind": "csv_row", "match": {"opportunity_id": "O2"}, "regex": {"reasons": "pushed"}}, {"hit": False},
              requires={"kind": "csv_row", "match": {"opportunity_id": "O2"}}),
            c("t-csv-num", "pipeline-forecast", "main", "numeric",
              {"kind": "csv_row", "match": {"opportunity_id": "O1"}, "field": "amount"}, {"value": 1200.5, "rel_tol": 0.005}),
            c("t-csv-neg", "pipeline-forecast", "main", "numeric",
              {"kind": "csv_row", "match": {"opportunity_id": "O2"}, "field": "amount"}, {"value": -310, "rel_tol": 0.005}),
            c("t-ci", "pipeline-forecast", "main", "recall",
              {"kind": "csv_row", "match_ci": {"flag": "over CAP"}}, {"hit": True}),
            c("t-unique", "pipeline-forecast", "main", "recall",
              {"kind": "csv_row", "match": {}, "regex": {"flag": "cap"}, "unique": True}, {"hit": True}),
            c("t-contains", "renewals", "main", "recall",
              {"kind": "json_contains", "pointer": "/traps/missed_window", "value": "K1"}, {"hit": True}, output_file="s.json"),
            c("t-contains-num", "renewals", "main", "recall",
              {"kind": "json_contains", "pointer": "/traps/missed_window", "value": 7}, {"hit": True}, output_file="s.json"),
            c("t-find", "doc-extract", "main", "numeric",
              {"kind": "json_find", "pointer": "/fields", "match": {"name": "cap", "status": "found"}, "field": "/value"},
              {"value": 5, "rel_tol": 0.005}, output_file="s.json"),
            c("t-value-eq", "cpq", "main", "decoy",
              {"kind": "json_value", "pointer": "/status", "equals": "needs_approval"}, {"hit": False}, output_file="s.json",
              requires={"kind": "json_value", "pointer": "/status", "equals": "ready"}),
            c("t-atleast", "doc-extract", "main", "messy",
              {"kind": "json_value", "pointer": "/ignored"}, {"at_least": 3}, output_file="s.json"),
            c("t-regex-value", "cpq", "main", "recall",
              {"kind": "json_value", "pointer": "/status", "regex_value": "^rea"}, {"hit": True}, output_file="s.json"),
            c("t-exists", "dashboards", "main", "robust", {"kind": "file_exists"}, {"hit": True}, output_file="s.json"),
            c("t-exit-refuse", "doc-extract", "bad", "robust",
              {"kind": "exit_code", "code": "nonzero", "stdout_regex": "not a readable PDF"}, {"hit": True}),
            c("t-exit-tb", "doc-extract", "tb", "robust", {"kind": "exit_code", "code": "nonzero"}, {"hit": True}),
            c("t-timeout", "doc-extract", "slow", "robust", {"kind": "exit_code", "code": "nonzero"}, {"hit": True}),
            c("t-crash-decoy", "deal-desk", "main", "decoy",
              {"kind": "csv_row", "match": {"deal_id": "D1"}}, {"hit": False}),
            *(c(f"t-{kind}-{name}", "doc-extract", "main", "robust",
                {"kind": kind, "of": [{"kind": "json_find", "pointer": "/fields", "match": {"name": "cap", "status": st}}
                                      for st in states]}, {"hit": True}, output_file="s.json")
              for kind in ("any_of", "all_of") for name, states in
              (("both", ("found", "not found")), ("one", ("found", "weak")), ("none", ("weak", "gone")))),
            c("t-requires-miss", "renewals", "main", "decoy",
              {"kind": "json_value", "pointer": "/nope"}, {"hit": False}, output_file="s.json",
              requires={"kind": "json_contains", "pointer": "/traps/missed_window", "value": "K9"}),
        ]
        files = {"pipeline-forecast/main/out.csv": CSV, "renewals/main/s.json": json.dumps(SUMMARY),
                 "doc-extract/main/s.json": json.dumps(SUMMARY), "cpq/main/s.json": json.dumps(SUMMARY),
                 "dashboards/main/s.json": "{}", "doc-extract/bad/run.stdout.txt": '{"error": "not a readable PDF"}',
                 "doc-extract/tb/run.stderr.txt": "Traceback (most recent call last):\n",
                 "deal-desk/main/out.csv": "deal_id\nD2\n"}
        runs = {("pipeline-forecast", "main"): {}, ("renewals", "main"): {}, ("doc-extract", "main"): {},
                ("cpq", "main"): {}, ("dashboards", "main"): {}, ("doc-extract", "bad"): {"exit_code": 1},
                ("doc-extract", "tb"): {"exit_code": 1, "traceback": True},
                ("doc-extract", "slow"): {"exit_code": 124, "timed_out": True}, ("deal-desk", "main"): {"exit_code": 1}}
        self.run_root = h.make_run(self.tmp.name, "r1", self.checks, files, runs)

    def tearDown(self):
        self.tmp.cleanup()

    def g(self, cid):
        return adapter.grade({"run_dir": self.run_root, "slug": "tinyco", "check_id": cid})

    def test_the_check_index_grades_the_same(self):
        import make_cases
        plain = {c["id"]: self.g(c["id"]) for c in self.checks}
        make_cases.write_check_index(self.run_root)
        self.assertTrue(os.path.isdir(os.path.join(self.run_root, "check_index", "tinyco")))
        self.assertEqual({c["id"]: self.g(c["id"]) for c in self.checks}, plain)
        self.assertFalse(self.g("not-a-check")["ran"])

    def test_csv_row_match_and_regex(self):
        self.assertEqual(self.g("t-csv"), {"hit": True, "value": None, "ran": True})

    def test_decoy_with_requires_passes_as_hit_false_ran_true(self):
        self.assertEqual(self.g("t-csv-decoy"), {"hit": False, "value": None, "ran": True})

    def test_numeric_reads_currency_and_parentheses(self):
        r = self.g("t-csv-num")
        self.assertEqual((r["hit"], r["value"], r["rel_err"]), (True, 1200.5, 0.0))
        r = self.g("t-csv-neg")
        self.assertEqual(r["value"], -300.0)
        self.assertFalse(r["hit"])
        self.assertAlmostEqual(r["rel_err"], 10 / 310, places=9)

    def test_match_ci_and_unique(self):
        self.assertTrue(self.g("t-ci")["hit"])
        self.assertFalse(self.g("t-unique")["hit"], "two rows match: unique must miss")

    def test_any_of_and_all_of(self):
        got = {k: self.g(f"t-{k}")["hit"] for k in ("any_of-both", "any_of-one", "any_of-none", "all_of-both", "all_of-one")}
        self.assertEqual(got, {"any_of-both": True, "any_of-one": True, "any_of-none": False, "all_of-both": True,
                               "all_of-one": False})

    def test_json_contains_string_and_number(self):
        self.assertTrue(self.g("t-contains")["hit"])
        self.assertTrue(self.g("t-contains-num")["hit"])

    def test_json_find_field_percent(self):
        r = self.g("t-find")
        self.assertEqual((r["hit"], r["value"]), (True, 5.0))

    def test_json_value_equals_with_requires(self):
        self.assertEqual(self.g("t-value-eq"), {"hit": False, "value": None, "ran": True})

    def test_at_least_below_threshold_misses(self):
        r = self.g("t-atleast")
        self.assertEqual((r["hit"], r["value"]), (False, 2.0))

    def test_regex_value_and_file_exists(self):
        self.assertTrue(self.g("t-regex-value")["hit"])
        self.assertTrue(self.g("t-exists")["hit"])

    def test_exit_code_nonzero_with_regex_and_traceback(self):
        self.assertEqual(self.g("t-exit-refuse"), {"hit": True, "value": 1.0, "ran": True})
        r = self.g("t-exit-tb")
        self.assertTrue(r["ran"])
        self.assertFalse(r["hit"], "a traceback is never a clean refusal")

    def test_timeout_is_not_a_clean_refusal(self):
        self.assertEqual(self.g("t-timeout"), {"hit": False, "value": None, "ran": False})

    def test_csv_cell_with_embedded_newline(self):
        h.write(os.path.join(self.run_root, "tinyco", "pipeline-forecast", "main", "out.csv"),
                'opportunity_id,reasons,amount,flag\nO1,"close date pushed 4 times\nand stalled",1,x\n')
        self.assertTrue(self.g("t-csv")["hit"])

    def test_crashed_run_is_not_ran_so_decoy_cannot_pass(self):
        self.assertEqual(self.g("t-crash-decoy"), {"hit": False, "value": None, "ran": False})

    def test_requires_miss_is_not_ran(self):
        self.assertFalse(self.g("t-requires-miss")["ran"])

    def test_unknown_check_never_raises(self):
        r = self.g("t-nope")
        self.assertEqual((r["hit"], r["ran"], r["error"]), (False, False, "LookupError"))
        self.assertFalse(adapter.grade(None)["ran"])

    def test_to_number_normalisation(self):
        cases = {"CA$1,234.50": 1234.5, "(1,000)": -1000.0, "12.5%": 12.5, "USD 100": 100.0, "1'000 CHF": 1000.0,
                 "€ 2 500": 2500.0, "": None, "n/a": None, "1e400": None}
        for raw, want in cases.items():
            self.assertEqual(adapter.to_number(raw), want, raw)
        self.assertIsNone(adapter.to_number(True))


class QuarterLabels(unittest.TestCase):
    """2026-Q4 and FY2026-Q4 are one fiscal quarter in two spellings; nothing else is let through."""

    def test_either_spelling_matches(self):
        for got in ("2026-Q4", "FY2026-Q4"):
            self.assertTrue(adapter.same(got, "2026-Q4", "pipeline-forecast", "quarter"))
            self.assertEqual(adapter.pointer_get({"q": {got: 7}}, "/q/2026-Q4"), 7)

    def test_another_quarter_or_label_does_not(self):
        for got in ("FY2026-Q3", "FY2025-Q4", "FY2026", "2026-Q41", "xFY2026-Q4"):
            self.assertFalse(adapter.same(got, "2026-Q4", "pipeline-forecast", "quarter"))
            self.assertIs(adapter.pointer_get({"q": {got: 7}}, "/q/2026-Q4"), adapter._MISSING)


if __name__ == "__main__":
    unittest.main()


class TextLocateTest(unittest.TestCase):
    REPORT = ("# Renewals\n\nRun summary.\n\n## Missed notice windows\n\n| K-7 | Acme |\n\n### Detail\nK-8\n\n"
              "## Renewal calendar\n\n| K-9 | Beta | $1,200 |\n")

    def test_regex_anywhere(self):
        self.assertTrue(adapter.text_hit(self.REPORT, {"kind": "text", "regex": r"K-9"}))

    def test_section_keeps_subsections_and_stops_at_the_next_peer(self):
        loc = {"kind": "text", "regex": r"K-8", "section": r"^## Missed notice windows"}
        self.assertTrue(adapter.text_hit(self.REPORT, loc))
        loc["regex"] = r"K-9"
        self.assertFalse(adapter.text_hit(self.REPORT, loc))

    def test_absent(self):
        loc = {"kind": "text", "regex": r"\$\d", "absent": True}
        self.assertFalse(adapter.text_hit(self.REPORT, loc))
        loc["section"] = r"^## Missed notice windows"
        self.assertTrue(adapter.text_hit(self.REPORT, loc))

    def test_missing_section_is_never_a_hit(self):
        for absent in (False, True):
            self.assertFalse(adapter.text_hit(self.REPORT, {"kind": "text", "regex": "x", "section": "^## Nope",
                                                            "absent": absent}))
