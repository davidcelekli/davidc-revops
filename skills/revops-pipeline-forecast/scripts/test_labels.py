#!/usr/bin/env python3
"""Your own names in the pipeline forecast: config "columns", "forecast_categories", "category_names"
(or the pack-wide "names"), and --prep. Run: python3 -m unittest test_labels.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline_forecast as m  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
SCRIPT = os.path.join(HERE, "pipeline_forecast.py")
# "Probable, maybe" holds a comma and sorts before the standard names; "Will close" is the team's Commit
YOURS = {"Commit": "Will close", "Best case": "Probable, maybe", "Pipeline": "Uncommitted"}
CONFIG = {"columns": {"Fcst Cat": "forecast_category"},
          "forecast_categories": {v: k.lower() for k, v in YOURS.items()},
          "category_names": {k.lower(): v for k, v in YOURS.items()}}


def sh(*args):
    p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


class Words(unittest.TestCase):
    def test_negated_commit_is_not_commit(self):
        for v in ("uncommitted", "non commit", "not committed", "no commit"):
            with self.subTest(v=v):
                self.assertNotEqual(m.guess_category(v)[0], "commit")
        self.assertEqual(m.guess_category("commit"), ("commit", "standard"))
        self.assertEqual(m.guess_category("rep commit"), ("commit", "guess"))
        self.assertEqual(m.guess_category("will close"), ("will close", None))   # left for the user to say

    def test_config_problems_are_named(self):
        cases = [({"forecast_categories": {"Will close": "certain"}}, "use one of"),
                 ({"category_names": {"certain": "X"}}, "not a category meaning"),
                 ({"category_names": {"commit": " "}}, "non-empty"),
                 ({"category_names": {"commit": "Best case"}}, "standard name of another category"),
                 ({"category_names": {"commit": "Top", "best case": "top"}}, "used for both"),
                 ({"columns": {"Fcst Cat": "nope"}}, "not a field this skill reads"),
                 ({"names": {"Commit": "Pipeline"}}, "standard name of another category")]
        for cfg, words in cases:
            with self.subTest(cfg=cfg):
                self.assertIn(words, m.check_labels(cfg))


@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class YourNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        with open(os.path.join(SAMPLE, "pipeline_opportunities.csv"), newline="", encoding="utf-8") as fh:
            data = list(csv.reader(fh))
        col = data[0].index("forecast_category")
        data[0][col] = "Fcst Cat"
        for r in data[1:]:
            r[col] = YOURS.get(r[col], r[col])
        with open(os.path.join(d, "opps.csv"), "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(data)
        with open(os.path.join(d, "config.json"), "w") as fh:
            json.dump(CONFIG, fh)
        with open(os.path.join(d, "names.json"), "w") as fh:
            json.dump({"names": {"Commit": "Will close"}}, fh)
        t = ["--targets", os.path.join(SAMPLE, "pipeline_targets.csv"), "--as-of", "2026-11-30"]
        cls.prep = sh("--prep", "--opportunities", os.path.join(d, "opps.csv"), "--out", os.path.join(d, "prep"))
        cls.std = sh("--opportunities", os.path.join(SAMPLE, "pipeline_opportunities.csv"), *t,
                     "--out", os.path.join(d, "std"))
        cls.mine = sh("--opportunities", os.path.join(d, "opps.csv"), *t, "--config",
                      os.path.join(d, "config.json"), "--out", os.path.join(d, "mine"))
        cls.alias = sh("--opportunities", os.path.join(SAMPLE, "pipeline_opportunities.csv"), *t, "--config",
                       os.path.join(d, "names.json"), "--out", os.path.join(d, "alias"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def summary(self, run):
        with open(os.path.join(self.d, run, "pipeline_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        s.pop("config", None)
        return s

    def read(self, run, name):
        with open(os.path.join(self.d, run, name), encoding="utf-8") as fh:
            return fh.read()

    def test_prep_proposes_the_column_and_asks_about_the_values(self):
        self.assertEqual(self.prep[0], 0)
        with open(os.path.join(self.d, "prep", "prep.json")) as fh:
            p = json.load(fh)
        self.assertEqual(p["proposed_config"]["columns"], {"Fcst Cat": "forecast_category"})
        how = {c["value"]: c["how"] for c in p["forecast_categories"]}
        # none of the three wordings is a standard name, and "Uncommitted" must not be read as Commit
        self.assertEqual({how[v] for v in YOURS.values()}, {"unmapped"})

    def test_numbers_do_not_change(self):
        self.assertEqual((self.std[0], self.mine[0]), (0, 0))
        std, mine = json.dumps(self.summary("std")), json.dumps(self.summary("mine"))
        for k, v in YOURS.items():   # names the summary shows, back to the standard ones
            mine = mine.replace(json.dumps(v)[1:-1], k)
        # prose writes a name mid-sentence in lower case ("a written commit test"); compare without case
        self.assertEqual(mine.lower(), std.lower())

    def test_report_and_risks_use_your_names(self):
        report = self.read("mine", "report.md")
        self.assertIn("Will close", report)
        self.assertIn("Probable, maybe", report)
        with open(os.path.join(self.d, "mine", "deal_risks.csv"), newline="", encoding="utf-8") as fh:
            cats = {r["forecast_category"] for r in csv.DictReader(fh)}   # the comma stays inside its cell
        self.assertTrue(cats <= set(YOURS.values()) | {""}, cats)

    def test_methods_keep_their_ids_for_the_dashboards(self):
        with open(os.path.join(self.d, "mine", "forecast.csv"), newline="", encoding="utf-8") as fh:
            methods = {r["method"] for r in csv.DictReader(fh)}
        self.assertIn("rep roll-up: commit", methods)

    def test_names_is_read_as_category_names(self):
        self.assertEqual(self.alias[0], 0)
        with open(os.path.join(self.d, "alias", "pipeline_summary.json")) as fh:
            cfg = json.load(fh)["config"]
        self.assertEqual(cfg["category_names"], {"commit": "Will close"})
        self.assertNotIn("names", cfg)
        self.assertIn("Will close", self.read("alias", "report.md"))


if __name__ == "__main__":
    unittest.main()
