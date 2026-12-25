#!/usr/bin/env python3
"""The same input gives the same output in every run (found by tools/skill_robustness.py determinism)."""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

# Many open deals with amounts whose float sum depends on the order they are added in.
PROGRAM = """
import datetime as dt, pipeline_forecast as m
d = dt.date(2026, 11, 15)
start = {f"opp-{i}": {"amount": a, "close": d, "status": "open", "category": "pipeline"}
         for i, a in enumerate([0.1, 0.2, 0.3, 1e9, 11177910.06, 0.7, 3.3] * 40)}
print(repr(m.waterfall(start, {}, {}, dt.date(2026, 10, 1), dt.date(2026, 12, 31))))
"""


class Determinism(unittest.TestCase):
    def test_the_waterfall_is_the_same_whatever_the_hash_seed(self):
        outs = set()
        for seed in ("1", "2", "3", "4"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            outs.add(subprocess.run([sys.executable, "-c", PROGRAM], cwd=HERE, env=env, capture_output=True,
                                    text=True, check=True).stdout)
        self.assertEqual(len(outs), 1, outs)


if __name__ == "__main__":
    unittest.main()
