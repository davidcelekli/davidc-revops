#!/usr/bin/env python3
"""The same data in a different row order gives the same files."""

import contextlib
import csv
import io
import os
import random
import re
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import marketing_performance as skill  # noqa: E402
import test_sample as sample  # noqa: E402

DATA = sample.DATA
# A message that names a line of the input file moves with the line.
LINE = re.compile(r"\brows? \d+(?:, \d+)*")


@unittest.skipUnless(os.path.isdir(DATA), "sample data not alongside")
class RowOrder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def outputs(self, seed):
        """Every output file after shuffling every input file with this seed (None: as they are)."""
        data, out = os.path.join(self.tmp, "data"), os.path.join(self.tmp, "out")
        for d in (data, out):
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(DATA, data)
        for name in sorted(os.listdir(data)):
            if seed is None or not name.endswith(".csv"):
                continue
            path = os.path.join(data, name)
            with open(path, newline="", encoding="utf-8") as fh:
                head, *body = csv.reader(fh)
            random.Random(seed).shuffle(body)
            with open(path, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh, lineterminator="\n").writerows([head] + body)
        args = [a.replace(DATA, data) for a in (sample.ARGS + ["--config", os.path.join(DATA, "config.json"), "--as-of", "2026-12-01"])]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(skill.main(args + ["--out", out]), 0)
        got = {}
        for name in sample.OUTPUTS:
            with open(os.path.join(out, name), encoding="utf-8") as fh:
                got[name] = LINE.sub("row N", fh.read().replace(data, "DATA"))
        return got

    def test_shuffled_rows_give_the_same_files(self):
        base = self.outputs(None)
        for seed in (1, 2, 3):
            got = self.outputs(seed)
            for name in sample.OUTPUTS:
                with self.subTest(seed=seed, file=name):
                    self.assertEqual(got[name].splitlines(), base[name].splitlines())


if __name__ == "__main__":
    unittest.main()
