"""Each skill run with only its required inputs must still draw: optional files missing means fewer
charts and a 'not assessed' note, never a failed build or an empty story section."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DATA = os.path.join(ROOT, "sample-data")
BUILD = os.path.join(HERE, "build_dashboard.py")

RUNS = {
    "icp": ("revops-icp-scoring/scripts/icp_score.py",
            ["--customers", "customers.csv", "--prospects", "prospects.csv"]),
    "deal-desk": ("revops-deal-desk/scripts/deal_check.py",
                  ["--deals", "deals.csv", "--price-book", "price_book.csv", "--as-of", "2026-11-30"]),
    "territories": ("revops-territories/scripts/territories.py",
                    ["--accounts", "territory_accounts.csv", "--reps", "territory_reps.csv", "--as-of", "2026-12-01"]),
    "pipeline": ("revops-pipeline-health-forecast/scripts/pipeline_forecast.py",
                 ["--opportunities", "pipeline_opportunities.csv", "--targets", "pipeline_targets.csv",
                  "--as-of", "2026-11-30"]),
    "data-audit": ("revops-crm-data-audit/scripts/data_audit.py",
                   ["--opportunities", "crm_opportunities.csv", "--as-of", "2026-11-30"]),
}


@unittest.skipUnless(os.path.isdir(DATA), "needs the pack's sample-data folder")
class MinimalInputs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-min-")
        self.addCleanup(shutil.rmtree, self.dir)

    def check(self, name):
        script, args = RUNS[name]
        args = [os.path.join(DATA, a) if a.endswith(".csv") else a for a in args]
        skill_out = os.path.join(self.dir, name)
        p = subprocess.run([sys.executable, os.path.join(ROOT, "skills", script), *args, "--out", skill_out],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        dash = os.path.join(self.dir, name + "-dash")
        p = subprocess.run([sys.executable, BUILD, "--from-skill", skill_out, "--out", dash],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(dash, "dashboard.json"), encoding="utf-8") as fh:
            spec = json.load(fh)
        ids = {w.get("id") for w in spec["widgets"]} - {None}
        for sec in spec.get("sections") or []:
            self.assertTrue(sec["widgets"], f"{name}: section {sec['id']} is empty")
            self.assertTrue(set(sec["widgets"]) <= ids, f"{name}: section {sec['id']} names a missing chart")
            self.assertNotRegex(sec["claim"], r"\b1 [a-z ]*groups\b|\b0 more view", sec["claim"])

    def test_icp(self):
        self.check("icp")

    def test_deal_desk(self):
        self.check("deal-desk")

    def test_territories(self):
        self.check("territories")

    def test_pipeline(self):
        self.check("pipeline")

    def test_data_audit(self):
        self.check("data-audit")


if __name__ == "__main__":
    unittest.main()
