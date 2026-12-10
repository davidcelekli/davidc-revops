#!/usr/bin/env python3
"""A skill run's own names (its summary's labels.names) reach the dashboard. Run: python3 -m unittest test_labels.py"""

import csv
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import presets  # noqa: E402

ICP = os.path.join(HERE, "..", "..", "..", "examples", "icp-scoring")
NAMES = {"Tier 1": "Named Accounts", "Tier 2": "Target Accounts", "Tier 3": "Long tail"}


@unittest.skipUnless(os.path.isdir(ICP), "needs the repo's examples")
class IcpNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        src = os.path.join(cls.tmp.name, "run")
        shutil.copytree(ICP, src)
        # what icp_score.py writes with names set: labels in the model, the user's names in the prospect list,
        # and here a company whose own name holds a tier name
        with open(os.path.join(src, "icp_model.json"), encoding="utf-8") as fh:
            model = json.load(fh)
        model["labels"] = {"names": NAMES}
        with open(os.path.join(src, "icp_model.json"), "w", encoding="utf-8") as fh:
            json.dump(model, fh)
        path = os.path.join(src, "scored_prospects.csv")
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            r["tier"] = NAMES.get(r["tier"], r["tier"])
        rows[0]["company"] = "Tier 1 Capital"
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        cls.out = os.path.join(cls.tmp.name, "out")
        cls.std = os.path.join(cls.tmp.name, "std")
        presets.write_preset(src, cls.out)
        presets.write_preset(ICP, cls.std)
        with open(os.path.join(cls.out, "dashboard.json"), encoding="utf-8") as fh:
            cls.spec_text = fh.read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def data(self, run, name):
        with open(os.path.join(run, "data", name), newline="", encoding="utf-8") as fh:
            return list(csv.reader(fh))

    def test_text_uses_your_names(self):
        self.assertIn("Named Accounts", self.spec_text)
        self.assertNotRegex(self.spec_text, r"\bTier [123]\b")

    def test_the_preset_still_reads_the_numbers(self):
        # the KPI for Tier 1-2 share is computed from the standard names, so it must match the plain build
        self.assertEqual(self.data(self.out, "kpis.csv"), self.data(self.std, "kpis.csv"))

    def test_data_cells_are_renamed_exactly(self):
        mine = self.data(self.out, "prospect_tiers.csv")
        std = self.data(self.std, "prospect_tiers.csv")
        self.assertEqual(mine, [[NAMES.get(v, v) for v in r] for r in std])

    def test_your_data_values_are_left_alone(self):
        companies = {r[1] for r in self.data(self.out, "scored_prospects.csv")[1:]}
        self.assertIn("Tier 1 Capital", companies)
        self.assertNotIn("Named Accounts Capital", self.spec_text)

    def test_ids_and_column_names_are_not_renamed(self):
        spec = json.loads(self.spec_text)
        ids = [w.get("id") for w in spec["widgets"] if w.get("id")]
        with open(os.path.join(self.std, "dashboard.json"), encoding="utf-8") as fh:
            std = json.load(fh)
        self.assertEqual(ids, [w.get("id") for w in std["widgets"] if w.get("id")])


PIPE = os.path.join(HERE, "..", "..", "..", "examples", "pipeline-forecast")
SOURCE = os.path.join(HERE, "..", "..", "..", "sample-data")


@unittest.skipUnless(os.path.isdir(PIPE) and os.path.isdir(SOURCE), "needs the repo's examples and sample-data")
class PipelineNames(unittest.TestCase):
    """The pipeline run records your category names in its config; the preset shows them."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        src = os.path.join(cls.tmp.name, "run")
        shutil.copytree(PIPE, src)
        with open(os.path.join(src, "pipeline_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        s.setdefault("config", {})["category_names"] = {"commit": "Will close", "best case": "Probable"}
        with open(os.path.join(src, "pipeline_summary.json"), "w", encoding="utf-8") as fh:
            json.dump(s, fh)
        for run, folder in (("out", src), ("std", PIPE)):
            presets.write_preset(folder, os.path.join(cls.tmp.name, run), source_data=SOURCE)
        with open(os.path.join(cls.tmp.name, "out", "dashboard.json"), encoding="utf-8") as fh:
            cls.spec = json.load(fh)
        with open(os.path.join(cls.tmp.name, "std", "dashboard.json"), encoding="utf-8") as fh:
            cls.std = json.load(fh)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_your_names_reach_the_page(self):
        text = json.dumps(self.spec)
        self.assertIn("Will close", text)
        self.assertNotIn("Will close", json.dumps(self.std))

    def test_pacing_tiers_are_labelled(self):
        pace = [w for w in self.spec["widgets"] if w.get("type") == "pacing"]
        self.assertTrue(pace, "the sample has closed-won dates, so the pacing chart is drawn")
        self.assertEqual(pace[0]["tier_labels"], {"Commit": "Will close", "Best case": "Probable"})
        self.assertNotIn("tier_labels", [w for w in self.std["widgets"] if w.get("type") == "pacing"][0])

    def test_methods_keep_their_ids(self):
        # the range chart looks methods up by their standard names, so its data must not change
        def data(spec):
            return [(w.get("id"), w.get("data"), w.get("where")) for w in spec["widgets"]]
        self.assertEqual(data(self.spec), data(self.std))


if __name__ == "__main__":
    unittest.main()
