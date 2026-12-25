"""Smoke the twelve newer skills through their CLI and the benchmark adapter."""

import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import c_helpers as h  # makes the bench modules importable in unittest discovery
import adapter
import make_cases
import run_skills
from gen import open_cases


class OpenCasesTest(unittest.TestCase):
    def test_public_cases_and_reformatted_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle = root / "fixtures"
            open_cases.generate(bundle)
            skills = sorted({scenario[1] for scenario in open_cases.scenarios()})
            self.assertEqual(len(skills), 12)
            for run in ("original", "reformatted"):
                if run == "reformatted":
                    self.reformat_exports(bundle / "data")
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(run_skills.main([
                        "--run-id", run, "--data", str(bundle / "data"), "--keys", str(bundle / "keys"),
                        "--out", str(root), "--skills", ",".join(skills), "--workers", "2",
                    ]), 0)
                shards, index = make_cases.build(str(root / run))
                self.assertEqual({meta["skill"] for meta in index["cases"].values()}, set(skills))
                for shard in shards.values():
                    for case in shard["cases"]:
                        with self.subTest(run=run, case=case["id"]):
                            result = adapter.grade(case["input"])
                            self.assertTrue(result["ran"], result)
                            self.assertEqual(result["hit"], case["expected"].get("hit", True), result)

    @staticmethod
    def reformat_exports(root):
        for path in root.rglob("*.csv"):
            with path.open(encoding="utf-8", newline="") as source:
                header, *rows = csv.reader(source)
            with path.open("w", encoding="utf-8-sig", newline="") as output:
                writer = csv.writer(output, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
                writer.writerow(header[::-1])
                writer.writerows(row[::-1] for row in reversed(rows))


if __name__ == "__main__":
    unittest.main()
