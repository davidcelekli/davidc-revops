"""Lane C: the regression ratchet records a run, holds on the same run, and goes red on each rule."""
import copy
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

import c_helpers as h
import ratchet

CHECKS = [
    h.check("tinyco-rec", "pipeline-forecast", "main", "recall", {"kind": "csv_row", "match": {"id": "O1"}},
            {"hit": True}),
    h.check("tinyco-dec", "pipeline-forecast", "main", "decoy", {"kind": "csv_row", "match": {"id": "O2"}},
            {"hit": False}),
    h.check("tinyco-num", "pipeline-forecast", "main", "numeric",
            {"kind": "csv_row", "match": {"id": "O1"}, "field": "amount"}, {"value": 100, "rel_tol": 0.005}),
    h.check("tinyco-bad", "pipeline-forecast", "main", "recall", {"kind": "csv_row", "match": {"id": "O7"}},
            {"hit": True}),
    h.check("tinyco-gap", "pipeline-forecast", "main", "recall", {"kind": "csv_row", "match": {"id": "O9"}},
            {"hit": True}, known_gap="mismatch 9"),
]
GOOD = "id,amount\nO1,100\n"


class RatchetTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.file = os.path.join(self.root, "ratchet.json")

    def tearDown(self):
        self.tmp.cleanup()

    def run_dir(self, run_id, csv_text, checks=None):
        return h.make_run(self.root, run_id, copy.deepcopy(checks or CHECKS),
                          {"pipeline-forecast/main/out.csv": csv_text}, {("pipeline-forecast", "main"): {}})

    def call(self, mode, run_root, *extra):
        out = io.StringIO()
        with redirect_stdout(out):
            code = ratchet.main([mode, "--run-dir", run_root, "--ratchet", self.file, *extra])
        return code, out.getvalue()

    def test_record_lists_only_gated_failures(self):
        self.assertEqual(self.call("record", self.run_dir("b", GOOD))[0], 0)
        with open(self.file, encoding="utf-8") as fh:
            world = json.load(fh)["worlds"]["tinyco"]
        self.assertEqual(world, {"checks": {"pipeline-forecast": 4}, "known_fails": ["tinyco-bad"]})

    def test_same_run_holds(self):
        self.call("record", self.run_dir("b", GOOD))
        code, out = self.call("check", self.run_dir("c", GOOD))
        self.assertEqual(code, 0, out)
        self.assertIn("0 problems", out)

    def test_new_failure_is_a_regression(self):
        self.call("record", self.run_dir("b", GOOD))
        code, out = self.call("check", self.run_dir("c", "id,amount\nO1,90\nO2,5\n"))
        self.assertEqual(code, 1)
        self.assertIn("regressed", out)
        self.assertIn("tinyco-num", out)
        self.assertIn("tinyco-dec", out)

    def test_fixed_failure_must_be_recorded(self):
        self.call("record", self.run_dir("b", GOOD))
        code, out = self.call("check", self.run_dir("c", GOOD + "O7,1\n"))
        self.assertEqual(code, 1)
        self.assertIn("now_passes", out)
        self.assertIn("tinyco-bad", out)

    def test_deleted_check_is_caught(self):
        self.call("record", self.run_dir("b", GOOD))
        fewer = [c for c in CHECKS if c["id"] != "tinyco-dec"]
        code, out = self.call("check", self.run_dir("c", GOOD, fewer))
        self.assertEqual(code, 1)
        self.assertIn("fewer_checks", out)

    def test_unrecorded_world_fails(self):
        code, out = self.call("check", self.run_dir("c", GOOD))
        self.assertEqual(code, 1)
        self.assertIn("unrecorded", out)

    def test_known_gap_never_counts(self):
        self.call("record", self.run_dir("b", GOOD))
        code, _ = self.call("check", self.run_dir("c", GOOD + "O9,1\n"))
        self.assertEqual(code, 0)

    def test_record_refuses_new_failures(self):
        self.call("record", self.run_dir("b", GOOD))
        worse = self.run_dir("c", "id,amount\nO1,90\n")
        code, out = self.call("record", worse)
        self.assertEqual(code, 1)
        self.assertIn("refused", out)
        with open(self.file, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["worlds"]["tinyco"]["known_fails"], ["tinyco-bad"])
        self.assertEqual(self.call("record", worse, "--rebaseline")[0], 0)

    def test_record_shrinks_and_keeps_other_worlds(self):
        self.call("record", self.run_dir("b", GOOD))
        with open(self.file, encoding="utf-8") as fh:
            data = json.load(fh)
        data["worlds"]["otherco"] = {"checks": {"cpq": 3}, "known_fails": ["otherco-x"]}
        data["baseline"] = "frozen-sha"
        with open(self.file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        self.assertEqual(self.call("record", self.run_dir("c", GOOD + "O7,1\n"))[0], 0)
        with open(self.file, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["worlds"]["tinyco"]["known_fails"], [])
        self.assertIn("otherco", data["worlds"])
        self.assertEqual(data["baseline"], "frozen-sha")


if __name__ == "__main__":
    unittest.main()
