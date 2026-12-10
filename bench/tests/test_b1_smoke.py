"""Lane B1 integration: run the 7 lane-B1 skills (and dashboards --from-skill) on the tiny export and grade the
key. About 10 s. The key is never derived from these runs: this only proves the checks locate in real output."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
PACK = os.path.dirname(BENCH)
sys.path.insert(0, os.path.join(BENCH, "gen"))
sys.path.insert(0, HERE)
import b1_locate  # noqa: E402
import export_all  # noqa: E402
import export_common as ec  # noqa: E402
import keys  # noqa: E402

TINY = os.path.join(BENCH, "fixtures", "tiny", "world.json")
B1 = ("pipeline-forecast", "deal-journeys", "data-audit", "icp-scoring", "territories", "deal-desk", "renewals")
COMPARE = {"pipeline-forecast": "deal_risks.csv", "deal-journeys": "deal_engagement.csv", "data-audit": "issues.csv",
           "icp-scoring": "scored_prospects.csv", "territories": "balance_scorecard.csv",
           "deal-desk": "deal_checks.csv", "renewals": "uplift.csv"}


def run_skills(world, root, skills, dashboards=()):
    """{(skill, run): (exit code, output)} running each commands.json run from the pack root."""
    export_all.export_world(world, os.path.join(root, "data"), None, b2_modules=())
    slug = world["company"]["slug"]
    data, out = os.path.join(root, "data", slug), os.path.join(root, "out", slug)
    res = {}
    for s in list(skills) + ["dashboards"] * bool(dashboards):
        with open(os.path.join(data, s, "commands.json"), encoding="utf-8") as fh:
            runs = json.load(fh)["runs"]
        for name, argv in sorted(runs.items()):
            if s == "dashboards" and name not in dashboards:
                continue
            argv = [a.replace("{data}", data).replace("{run}", out) for a in argv]
            os.makedirs(os.path.join(out, s, name), exist_ok=True)
            p = subprocess.run(argv, capture_output=True, text=True, cwd=PACK, timeout=120)
            res[(s, name)] = (p.returncode, p.stdout + p.stderr)
    return res, out


class TinySmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.world = ec.load_world(TINY)
        cls.res, cls.out = run_skills(cls.world, cls.tmp.name, B1,
                                      dashboards=("pipeline-forecast", "deal-desk", "territories", "icp-scoring",
                                                  "data-audit", "revenue"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_run_exits_zero_without_traceback(self):
        for (s, run), (code, output) in self.res.items():
            self.assertEqual(code, 0, f"{s}/{run}: {output[-400:]}")
            self.assertNotIn("Traceback (most recent call last)", output, f"{s}/{run}")

    def test_b1_checks_locate(self):
        key = keys.build_key(self.world)
        graded = 0
        for c in key["checks"]:
            if (c["skill"], c["run"]) not in self.res:
                continue
            code, output = self.res[(c["skill"], c["run"])]
            r = b1_locate.grade(c, os.path.join(self.out, c["skill"], c["run"]), code, output)
            ok = b1_locate.passes(c, r)
            if c["known_gap"]:
                self.assertTrue(r["ran"], c["id"])   # a known gap may miss, but the run must be gradable
            else:
                self.assertTrue(ok, f"{c['id']}: {r}")
            graded += 1
        self.assertGreaterEqual(graded, 12)

    def test_same_findings_under_custom_x_headers(self):
        """SF headers vs custom X headers with export noise (no other messy kind): identical skill output."""
        outs = []
        for style, messy in (("SF", []), ("X", [{"kind": "crm_headers", "params": {}, "skills": list(B1)}])):
            w = ec.load_world(TINY)
            w["company"]["crm_style"] = style
            w["company"]["messy"] = messy
            res, out = run_skills(w, os.path.join(self.tmp.name, style), B1)
            for s in B1:
                self.assertEqual(res[(s, "main")][0], 0, f"{style} {s}")
            outs.append(out)
        for s, f in COMPARE.items():
            with open(os.path.join(outs[0], s, "main", f), "rb") as a, open(os.path.join(outs[1], s, "main", f), "rb") as b:
                self.assertEqual(a.read(), b.read(), f"{s}/{f}")


if __name__ == "__main__":
    unittest.main()
