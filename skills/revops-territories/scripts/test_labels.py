#!/usr/bin/env python3
"""Your own names in territories: size_labels, names, segment_codes, columns and --prep.
Run: python3 -m unittest test_labels.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import territories as m  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
SCRIPT = os.path.join(HERE, "territories.py")
RENAME = {"Startups": "Small Business", "Mid-market": "Mid-Market", "Enterprise": "Named Accounts"}


def sh(*args):
    p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh))


class Codes(unittest.TestCase):
    def test_short_codes(self):
        self.assertEqual(m.short_code("Commercial"), "COMM")        # unchanged for one word
        self.assertEqual(m.short_code("Small Business"), "SB")
        self.assertEqual(m.short_code("Named Accounts"), "NAMED")   # "NA" reads as a region
        self.assertEqual(m.short_code("Mid-Market"), "MM")

    def test_size_rank(self):
        self.assertLess(m.size_rank("Small Business"), m.size_rank("Mid-Market"))
        self.assertLess(m.size_rank("Mid-Market"), m.size_rank("Named Accounts"))
        self.assertIsNone(m.size_rank("West"))


@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class SegmentNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        reps = rows(os.path.join(SAMPLE, "territory_reps.csv"))
        seg = reps[0].index("segment")
        for r in reps[1:]:
            r[seg] = RENAME[r[seg]]
        with open(os.path.join(d, "reps.csv"), "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(reps)
        acc = rows(os.path.join(SAMPLE, "territory_accounts.csv"))
        acc[0] = ["Emp Count" if h == "employees" else h for h in acc[0]]
        with open(os.path.join(d, "accounts.csv"), "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(acc)
        common = ["--history", os.path.join(SAMPLE, "territory_history.csv"), "--target", "30000000",
                  "--as-of", "2026-12-01"]
        cls.prep = sh("--prep", "--accounts", os.path.join(d, "accounts.csv"), "--reps", os.path.join(d, "reps.csv"),
                      "--out", os.path.join(d, "prep"))
        with open(os.path.join(d, "prep", "config.proposed.json")) as fh:
            cls.proposal = json.load(fh)
        cls.std = sh("--accounts", os.path.join(SAMPLE, "territory_accounts.csv"), "--reps",
                     os.path.join(SAMPLE, "territory_reps.csv"), *common, "--out", os.path.join(d, "std"))
        cls.mine = sh("--accounts", os.path.join(d, "accounts.csv"), "--reps", os.path.join(d, "reps.csv"), *common,
                      "--config", os.path.join(d, "prep", "config.proposed.json"), "--out", os.path.join(d, "mine"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_prep_reads_the_segments_off_the_reps_file(self):
        self.assertEqual(self.prep[0], 0)
        self.assertEqual(self.proposal, {"columns": {"Emp Count": "employees"},
                                         "size_labels": ["Small Business", "Mid-Market", "Named Accounts"]})

    def test_same_moves_and_books_under_your_names(self):
        self.assertEqual((self.std[0], self.mine[0]), (0, 0))
        def back(v):
            for k, yours in RENAME.items():
                v = v.replace(yours, k)
            return v
        for f in ("moves.csv", "before_after.csv"):
            mine = sorted([back(v) for v in r] for r in rows(os.path.join(self.d, "mine", f)))
            std = sorted(rows(os.path.join(self.d, "std", f)))
            self.assertEqual(mine, std, f)

    def test_statistics_do_not_depend_on_the_names(self):
        def tests(run):
            with open(os.path.join(self.d, run, "territories_summary.json")) as fh:
                opts = json.load(fh)["segments"]["options"]
            out = set()
            for o in opts:
                if o["dimension"] == "size_class":   # its own groups are called Enterprise too
                    continue
                scope = o["scope"]
                for k, v in RENAME.items():
                    scope = scope.replace(v, k)
                for ms, t in (o.get("outcomes") or {}).items():
                    out.add((scope, o["dimension"], ms, t.get("p"), t.get("verdict")))
            return out
        self.assertEqual(tests("mine"), tests("std"))

    def test_territory_codes(self):
        codes = {r[1].rsplit("-", 1)[0] for r in rows(os.path.join(self.d, "mine", "balance_scorecard.csv"))[1:]}
        self.assertTrue({"NA-SB", "NA-MM"} <= codes, codes)
        self.assertTrue(any(c.startswith("NA-NAMED") for c in codes), codes)


@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class ConfigErrors(unittest.TestCase):
    def check(self, cfg, words):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.json")
            with open(path, "w") as fh:
                json.dump(cfg, fh)
            code, out = sh("--accounts", os.path.join(SAMPLE, "territory_accounts.csv"), "--config", path,
                           "--out", os.path.join(d, "o"))
        self.assertEqual(code, 1)
        self.assertIn(words, out["error"])

    def test_size_labels_must_fit_the_bands(self):
        self.check({"size_labels": ["Small", "Large"]}, "size_labels needs 3")
        self.check({"size_labels": ["A", "a", "B"]}, "different names")

    def test_names_and_codes(self):
        self.check({"names": {"Startup": "Enterprise"}}, "standard name of 'Enterprise'")
        self.check({"names": {"Strategic": "X"}}, "not a name this skill shows")
        self.check({"segment_codes": ["ST"]}, "segment_codes must be an object")
        self.check({"columns": {"Emp": "nope"}}, "doesn't read")


if __name__ == "__main__":
    unittest.main()
