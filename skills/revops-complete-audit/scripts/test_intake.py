"""intake.py: infers the profile from the files, asks only for what it can't infer, writes a profile every skill
reads, and routes the question to a skill, a wiki search and a calculation. Synthetic files only."""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import intake  # noqa: E402
import revops_columns  # noqa: E402


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)
    return path


def run(*args):
    r = subprocess.run([sys.executable, os.path.join(HERE, "intake.py"), *args], capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


class Describe(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        self.prof = os.path.join(self.d, ".revops", "profile.json")
        rows = []
        for i in range(60):
            rows.append([f"D{i}", f"2025-Q{1 + i % 4}", ["won", "lost", "open"][i % 3], str(1000 * (i + 1)),
                         ["yes", "no"][i % 2], "2025-03-31", f"Acme {i}"])
        self.deals = write(os.path.join(self.d, "deals.csv"),
                           ["Deal Ref", "Quarter", "Result", "Deal Size", "Budget Confirmed", "Closed On", "Customer Name"],
                           rows)

    def test_infers_columns_outcome_and_period_and_routes_a_forecast(self):
        code, out = run("describe", "--data", self.deals, "--goal", "forecast the quarter", "--profile", self.prof)
        self.assertEqual(code, 0, out)
        f = out["files"][0]
        self.assertEqual(f["mapped"]["deal_id"], "Deal Ref")
        self.assertEqual(f["mapped"]["amount"], "Deal Size")
        self.assertEqual(f["mapped"]["close_date"], "Closed On")
        self.assertEqual(f["outcome"]["column"], "Result")           # not the yes/no checkbox
        self.assertEqual(f["outcome"]["positive"], ["won"])
        self.assertEqual(f["outcome"]["open"], ["open"])
        self.assertEqual(f["period"], "Quarter")
        r = out["route"]
        self.assertEqual(r["skill"], "revops-pipeline-health-forecast")
        self.assertEqual(r["wiki"][:3], ["python3", "revops-pipeline-health-forecast/scripts/wiki.py", "ask"])
        cmd = r["calculation"]["command"]
        for flag, val in (("--open-values", "open"), ("--id", "Deal Ref"), ("--outcome", "Result"),
                          ("--positive", "won"), ("--period", "Quarter"), ("--weight", "Deal Size")):
            self.assertEqual(cmd[cmd.index(flag) + 1], val)

    def test_profile_is_local_matches_the_schema_and_skills_read_its_mapping(self):
        run("describe", "--data", self.deals, "--profile", self.prof)
        self.assertTrue(os.path.isfile(os.path.join(self.d, ".revops", ".gitignore")))
        with open(self.prof, encoding="utf-8") as fh:
            p = json.load(fh)
        with open(os.path.join(ROOT, "references", "company-profile.schema.json"), encoding="utf-8") as fh:
            schema = json.load(fh)
        self.assertLessEqual(set(p), set(schema["properties"]))
        # the shared contract: name never leaves the machine, bands are closed, both local files are ignored
        self.assertTrue(schema["properties"]["company"]["x-local-only"])
        for band in ("acv_band", "cycle_band"):
            self.assertIn("enum", schema["properties"]["facts"]["properties"][band])
        self.assertIn("enum", schema["properties"]["data"]["items"]["properties"]["row_band"])
        self.assertEqual(schema["x-local-paths"], {"profile": ".revops/profile.json", "learning": ".revops/learning.jsonl"})
        with open(os.path.join(self.d, ".revops", ".gitignore"), encoding="utf-8") as fh:
            self.assertIn("*", fh.read().split())
        entry_keys = set(schema["properties"]["data"]["items"]["properties"])
        roles = schema["properties"]["data"]["items"]["properties"]["role"]["enum"]
        for e in p["data"]:
            self.assertLessEqual(set(e), entry_keys)
            self.assertIn(e["role"], roles)
        mapping = revops_columns.load_mapping(self.prof)
        self.assertIn(("closed_deals", p["data"][0]["columns"]), mapping)
        t = {"id": ["opportunity_id"], "close_date": ["close_date"]}
        revops_columns.widen(t, table="opportunities", profile=self.prof)
        self.assertEqual(t["id"][1], "deal_ref")

    def test_asks_only_for_what_it_cannot_infer_then_takes_the_answer(self):
        path = write(os.path.join(self.d, "jobs.csv"), ["Job No", "Started", "Kind", "Booked Hours"],
                     [[f"J{i}", f"2025-{1 + i % 9:02d}-01", "a", str(10 + i)] for i in range(30)])
        code, out = run("describe", "--data", path, "--goal", "how many hours will each project take",
                        "--profile", self.prof)
        self.assertEqual(code, 3)
        self.assertEqual([m["field"] for m in out["missing"]], ["outcome"])
        code, out = run("describe", "--data", path, "--set", "outcome=Booked Hours", "--set", "role=projects",
                        "--goal", "how many hours will each project take", "--profile", self.prof)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["files"][0]["mapped"]["outcome"], "Booked Hours")

    def test_missing_lists_a_skills_needs(self):
        run("describe", "--data", self.deals, "--profile", self.prof)
        code, out = run("missing", "--skill", "revops-renewals", "--profile", self.prof)
        self.assertEqual(code, 3)
        self.assertEqual(out["missing"][0]["field"], "files")

    def test_routes_by_the_question(self):
        for goal, skill in (("which customers will leave next quarter", "revops-renewals"),
                            ("which leads should sales work first", "revops-lead-lifecycle"),
                            ("why do we lose to competitors", "revops-win-loss"),
                            ("is our CAC payback by channel ok", "revops-marketing-performance")):
            self.assertEqual(intake.pick_route(goal, set())[2], skill, goal)

    def test_every_routed_skill_exists_with_its_own_wiki_lookup(self):
        skills = os.path.dirname(ROOT)
        for r in intake.ROUTES:
            self.assertTrue(os.path.isfile(os.path.join(skills, r[2], "scripts", "wiki.py")), r[2])


if __name__ == "__main__":
    unittest.main()
