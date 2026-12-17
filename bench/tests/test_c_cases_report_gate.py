"""Lane C: make_cases shards, report scoring through gradia, gate rules (each exit-1 rule goes red)."""
import copy
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

import c_helpers as h
import gate
import make_cases
import report

GRADIA_OK = os.path.isfile(os.path.join(h.GRADIA, "gradia", "agent_eval.py"))


def load_agent_eval():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("gradia_agent_eval_ro", os.path.join(h.GRADIA, "gradia", "agent_eval.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def many_checks(n):
    return [h.check(f"tinyco-r{i:03d}", "pipeline-forecast", "main", "recall",
                    {"kind": "csv_row", "match": {"opportunity_id": f"O{i}"}}, {"hit": True}) for i in range(n)]


class MakeCasesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_shards_at_150_with_pointer_inputs_and_rubrics(self):
        checks = many_checks(160) + [
            h.check("tinyco-n1", "claim-check", "check", "numeric", {"kind": "csv_row", "match": {"id": "a"},
                    "field": "recomputed"}, {"value": 9, "rel_tol": 0.005}),
            h.check("tinyco-m1", "doc-extract", "D1", "messy", {"kind": "json_value", "pointer": "/x"}, {"at_least": 1}),
            h.check("tinyco-d1", "renewals", "main", "decoy", {"kind": "csv_row", "match": {"a": "b"}}, {"hit": False})]
        run_root = h.make_run(self.tmp.name, "r1", checks, {}, {})
        shards, index = make_cases.build(run_root)
        self.assertEqual(sorted(shards), ["claim-check__numeric__01", "doc-extract__messy__01",
                                          "pipeline-forecast__recall__01", "pipeline-forecast__recall__02",
                                          "renewals__decoy__01"])
        self.assertEqual([len(shards[n]["cases"]) for n in ("pipeline-forecast__recall__01",
                                                             "pipeline-forecast__recall__02")], [150, 10])
        case = shards["claim-check__numeric__01"]["cases"][0]
        self.assertEqual(case["input"], {"run_dir": run_root, "slug": "tinyco", "check_id": "tinyco-n1"})
        self.assertEqual(case["expected"], {"rel_err": 0, "ran": True})
        self.assertEqual(shards["doc-extract__messy__01"]["cases"][0]["expected"], {"hit": True, "ran": True})
        self.assertEqual(shards["renewals__decoy__01"]["cases"][0]["expected"], {"hit": False, "ran": True})
        crit = index["shards"]["claim-check__numeric__01"]["config"]["criteria"]
        self.assertEqual([(c["pointer"], c["required"]) for c in crit], [("/rel_err", True), ("/ran", True)])
        self.assertEqual(crit[0]["tolerance"], 0.005)
        self.assertEqual(index["cases"]["tinyco-d1"]["tags"]["crm_style"], "SF")

    @unittest.skipUnless(GRADIA_OK, "gradia-main not present")
    def test_gradia_accepts_every_shard_and_config(self):
        run_root = h.make_run(self.tmp.name, "r1", many_checks(3), {}, {})
        shards, index = make_cases.build(run_root)
        ae = load_agent_eval()
        evaluate = report.load_evaluate(h.GRADIA)
        for name, ds in shards.items():
            ae.parse_dataset(json.dumps(ds).encode())
            evaluate(ds, index["shards"][name]["config"], [c["id"] for c in ds["cases"]])

    def test_refuses_key_with_other_world_fingerprint(self):
        run_root = h.make_run(self.tmp.name, "r1", many_checks(1), {}, {})
        h.write(os.path.join(self.tmp.name, "data", "tinyco", "meta.json"), json.dumps({"world_fingerprint": "other"}))
        with self.assertRaises(make_cases.Refused):
            make_cases.build(run_root)

    def test_refuses_changed_key_even_when_world_fingerprint_is_unchanged(self):
        run_root = h.make_run(self.tmp.name, "r1", many_checks(1), {}, {})
        manifest_path = os.path.join(run_root, "manifest.json")
        key_path = os.path.join(self.tmp.name, "keys", "tinyco.json")
        manifest = report.adapter.load_json(manifest_path)
        with open(key_path, "rb") as fh:
            manifest["companies"]["tinyco"]["key_sha256"] = hashlib.sha256(fh.read()).hexdigest()
        h.write(manifest_path, json.dumps(manifest))
        self.assertEqual(len(make_cases.build(run_root)[1]["cases"]), 1)
        with open(key_path, "a", encoding="utf-8") as fh:
            fh.write("\n")
        with self.assertRaisesRegex(make_cases.Refused, "key bytes changed"):
            make_cases.build(run_root)
        with self.assertRaisesRegex(LookupError, "key bytes changed"):
            report.adapter.load_check(run_root, "tinyco", "tinyco-r000")

    def test_refuses_non_empty_output_folder(self):
        run_root = h.make_run(self.tmp.name, "r1", many_checks(1), {}, {})
        out = os.path.join(self.tmp.name, "cases")
        h.write(os.path.join(out, "x.json"), "{}")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(make_cases.main(["--run-dir", run_root, "--out", out]), 2)


def scorecard(**over):
    sc = {"run_id": "r2", "baseline": {"sha": "s", "found": True, "fingerprints_match": True, "expected_mismatch": []},
          "totals": {"paired": 10, "unpaired": 0, "improved": 0, "regressed": 0, "candidate_error": 0,
                     "candidate_missing": 0, "candidate_unscorable": 0},
          "shards": {"x__recall__01": {"comparison": {"regressed": 0}}},
          "decoy_fp": {"candidate": 0.0, "baseline": 0.0, "candidate_fp": 0, "baseline_fp": 0, "paired_decoys": 4},
          "runtime": {"total_s": 60.0}, "dropped_cases": [], "known_gap": []}
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(sc.get(k), dict):
            sc[k].update(v)
        else:
            sc[k] = v
    return sc


class GateRulesTest(unittest.TestCase):
    def assertRed(self, sc, phrase):
        r = gate.judge(sc)
        self.assertEqual(r["verdict"], "fail")
        self.assertTrue(any(phrase in x for x in r["reasons"]), r["reasons"])

    def test_clean_scorecard_passes(self):
        self.assertEqual(gate.judge(scorecard())["verdict"], "pass")

    def test_each_rule_goes_red(self):
        self.assertRed(scorecard(totals={"regressed": 1}, shards={"x__recall__01": {"comparison": {"regressed": 1}}}),
                       "regressed in x__recall__01")
        self.assertRed(scorecard(totals={"candidate_error": 1}), "error/missing/unscorable")
        self.assertRed(scorecard(totals={"candidate_unscorable": 2}), "error/missing/unscorable")
        self.assertRed(scorecard(jobs_total={"crashes": 1}), "skill job(s) crashed")
        self.assertRed(scorecard(baseline={"found": False}), "no baseline")
        self.assertRed(scorecard(baseline={"fingerprints_match": False}), "refused: data or keys fingerprint")
        self.assertRed(scorecard(decoy_fp={"candidate": 0.25, "candidate_fp": 1}), "decoy false positives rose")
        self.assertRed(scorecard(runtime={"total_s": 18001.0}), "runtime")
        self.assertEqual(gate.judge(scorecard(runtime={"total_s": 4500.0}))["verdict"], "pass")
        self.assertRed(scorecard(dropped_cases=["a"]), "missing from this run")
        self.assertRed(scorecard(baseline={"expected_mismatch": ["a"]}), "different result")

    def test_missing_scorecard_exits_1(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            self.assertEqual(gate.main(["--report", d]), 1)


@unittest.skipUnless(GRADIA_OK, "gradia-main not present")
class EndToEndGateTest(unittest.TestCase):
    """make_cases -> report (freeze baseline) -> report (candidate) -> gate, via the real agent_eval runner."""

    CHECKS = [
        h.check("tinyco-rec", "pipeline-forecast", "main", "recall", {"kind": "csv_row", "match": {"id": "O1"}},
                {"hit": True}),
        h.check("tinyco-dec", "pipeline-forecast", "main", "decoy", {"kind": "csv_row", "match": {"id": "O2"}},
                {"hit": False}, requires={"kind": "file_exists"}),
        h.check("tinyco-num", "pipeline-forecast", "main", "numeric",
                {"kind": "csv_row", "match": {"id": "O1"}, "field": "amount"}, {"value": 100, "rel_tol": 0.005}),
        h.check("tinyco-pos", "pipeline-forecast", "main", "decoy", {"kind": "csv_row", "match": {"id": "O1"}},
                {"hit": True}),
        h.check("tinyco-gap", "pipeline-forecast", "main", "recall", {"kind": "csv_row", "match": {"id": "O9"}},
                {"hit": True}, known_gap="mismatch 9"),
    ]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.base = os.path.join(self.root, "baselines")

    def tearDown(self):
        self.tmp.cleanup()

    def run_and_score(self, run_id, csv_text, runs=None, slot="candidate"):
        run_root = h.make_run(self.root, run_id, copy.deepcopy(self.CHECKS),
                              {"pipeline-forecast/main/out.csv": csv_text}, runs or {("pipeline-forecast", "main"): {}})
        cases = os.path.join(run_root, "cases")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(make_cases.main(["--run-dir", run_root, "--out", cases]), 0)
            args = ["--cases", cases, "--slot", slot, "--baselines", self.base, "--workers", "4"]
            if slot == "candidate":
                args += ["--out", os.path.join(self.root, "reports", run_id)]
            self.assertEqual(report.main(args), 0)
        if slot == "candidate":
            with open(os.path.join(self.root, "reports", run_id, "scorecard.json"), encoding="utf-8") as fh:
                return json.load(fh)
        return None

    def test_pipeline_green_then_red(self):
        good = "id,amount\nO1,100\n"
        self.run_and_score("r1", good, slot="baseline")
        sc = self.run_and_score("r2", good)
        self.assertEqual(gate.judge(sc)["verdict"], "pass", gate.judge(sc)["reasons"])
        self.assertEqual(sc["overall"]["cases"], 4, "known_gap excluded from scores")
        self.assertEqual(sc["overall"]["decoy"]["fp"], 0, "a positive decoy that hits is not a false positive")
        self.assertEqual(sc["known_gap"][0]["id"], "tinyco-gap")
        self.assertTrue(os.path.isfile(os.path.join(self.root, "reports", "r2", "REPORT.md")))
        # a decoy row appears and the recall amount drifts: regression + decoy FP rise
        sc = self.run_and_score("r3", "id,amount\nO1,120\nO2,5\n")
        r = gate.judge(sc)
        self.assertEqual(r["verdict"], "fail")
        self.assertEqual(sc["totals"]["regressed"], 2)
        self.assertEqual((sc["decoy_fp"]["baseline_fp"], sc["decoy_fp"]["candidate_fp"]), (0, 1))
        self.assertTrue(any("decoy false positives rose" in x for x in r["reasons"]))
        # a crash: every case fails via /ran (paired, so it counts as regressed), decoy included
        sc = self.run_and_score("r4", good, runs={("pipeline-forecast", "main"): {"exit_code": 1}})
        self.assertEqual(sc["totals"]["regressed"], 4)
        self.assertEqual(sc["totals"]["unpaired"], 0)
        self.assertEqual(sc["overall"]["decoy"]["fp"], 0, "a crash is not ran, not a false positive")

    def test_baseline_is_write_once(self):
        self.run_and_score("r1", "id,amount\nO1,100\n", slot="baseline")
        run_root = os.path.join(self.root, "r1")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(report.main(["--cases", os.path.join(run_root, "cases"), "--slot", "baseline",
                                          "--baselines", self.base]), 2)

    def test_freeze_from_a_finished_report(self):
        good = "id,amount\nO1,100\n"
        self.run_and_score("r1", good)
        cases, rep = os.path.join(self.root, "r1", "cases"), os.path.join(self.root, "reports", "r1")
        freeze = ["--cases", cases, "--slot", "baseline", "--baselines", self.base, "--from-report"]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(report.main(freeze + [rep]), 0)
        sc = self.run_and_score("r2", "id,amount\nO1,120\n")
        self.assertEqual((sc["totals"]["paired"], sc["totals"]["regressed"]), (5, 1), "the frozen attempts are compared")
        # r2's report graded another run folder, so it can't become r1's baseline
        other = os.path.join(self.root, "b2")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(report.main(["--cases", cases, "--slot", "baseline", "--baselines", other, "--from-report",
                                          os.path.join(self.root, "reports", "r2")]), 2)
            self.assertFalse(os.path.exists(other))
            self.assertEqual(report.main(["--cases", cases, "--slot", "candidate", "--baselines", self.base,
                                          "--from-report", rep]), 2)


if __name__ == "__main__":
    unittest.main()
