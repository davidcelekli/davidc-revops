#!/usr/bin/env python3
"""A stated coverage rule (--coverage-target, or coverage_target / coverage_target_by_segment in the config)
checked against the coverage each segment's own history implies (wiki: failure-modes/fixed-coverage-rule.md,
metrics/pipeline-coverage.md). Optional: without it the summary has no coverage_rule key and the report no
section. Run: python3 -m unittest test_coverage_rule (from this folder)."""

import json
import os
import tempfile
import unittest

from test_pipeline_forecast import SAMPLE, m, opp, run_case, run_cli


def closed(seg, n_won, n_lost, start=0):
    rows = []
    for i in range(n_won + n_lost):
        won = i < n_won
        rows.append(opp(f"{seg[:3]}{start + i}", 100, "Closed Won" if won else "Closed Lost", "2026-01-01",
                        "2026-0%d-10" % (i % 8 + 1), status="won" if won else "lost", segment=seg))
    return rows


# Enterprise wins 20% by value (implies 5.0x), SMB 50% (2.0x), Startup has too few closed deals to judge.
DEALS = (closed("Enterprise", 2, 8) + closed("SMB", 5, 5) + closed("Startup", 1, 2)
         + [opp("O1", 400, "Demo", "2026-10-01", "2026-12-20", status="open", segment="Enterprise")])


def run(tmp, cfg=None, args=()):
    extra = ("--as-of", "2026-11-30") + tuple(args)
    if cfg is not None:
        p = os.path.join(tmp, "cfg.json")
        with open(p, "w") as fh:
            json.dump(cfg, fh)
        extra += ("--config", p)
    return run_case(tmp, DEALS, args=extra)


class CoverageRule(unittest.TestCase):
    def test_absent_without_a_stated_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run(tmp)
        self.assertEqual(rc, 0, out)
        self.assertNotIn("coverage_rule", s)
        self.assertNotIn("Stated coverage rule", report)
        self.assertEqual(set(s["config"]), set(m.DEFAULT_CONFIG))   # no new default keys in the dumped config
        self.assertNotIn("coverage_target", m.DEFAULT_CONFIG)

    def test_one_multiple_for_every_segment_is_flagged_where_history_differs(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run(tmp, args=("--coverage-target", "3"))
        self.assertEqual(rc, 0, out)
        cr = s["coverage_rule"]
        rows = {r["scope"]: r for r in cr["rows"]}
        self.assertEqual(rows["Enterprise"]["stated"], 3)
        self.assertAlmostEqual(rows["Enterprise"]["implied"], 5.0)
        self.assertEqual(rows["Enterprise"]["verdict"], "below what its own history implies")
        self.assertAlmostEqual(rows["SMB"]["implied"], 2.0)
        self.assertEqual(rows["SMB"]["verdict"], "above what its own history implies")
        self.assertEqual(rows["all"]["verdict"], "in line")            # 800 / 2300 won by value: about 2.9x
        self.assertEqual(rows["Startup"]["verdict"], "not assessed")
        self.assertIn("fewer than 10 closed deals", rows["Startup"]["why"])
        self.assertEqual(sorted(r["scope"] for r in cr["differs"]), ["Enterprise", "SMB"])
        self.assertEqual(cr["assessed"], 3)
        self.assertEqual(cr["tolerance"], 0.25)
        self.assertIn("win rate by value", rows["SMB"]["basis"])
        self.assertIn("## Stated coverage rule", report)
        self.assertIn("fixed-coverage-rule", report)
        self.assertIn("pipeline-coverage", report)

    def test_per_segment_rule_from_config(self):
        cfg = {"coverage_target_by_segment": {"Enterprise": 5, "SMB": 2.2, "Mid-market": 3}}
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run(tmp, cfg)
        self.assertEqual(rc, 0, out)
        cr = s["coverage_rule"]
        self.assertEqual(cr["differs"], [])
        self.assertEqual({r["scope"] for r in cr["rows"]}, {"Enterprise", "SMB"})   # no team rule stated
        self.assertEqual(cr["segments_not_found"], ["Mid-market"])
        self.assertEqual(cr["assessed"], 2)

    def test_nothing_assessable_leaves_assessed_null(self):
        cfg = {"coverage_target_by_segment": {"Startup": 3}}
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run(tmp, cfg)
        self.assertEqual(rc, 0, out)
        self.assertIsNone(s["coverage_rule"]["assessed"])
        self.assertEqual(s["coverage_rule"]["differs"], [])

    def test_tolerance_from_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run(tmp, {"coverage_target": 3, "coverage_rule_tolerance": 0.6})
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["coverage_rule"]["differs"], [])

    def test_bad_values_stop_with_an_error(self):
        for cfg, args in (({}, ("--coverage-target", "0")), ({"coverage_target_by_segment": {"SMB": -1}}, ()),
                          ({"coverage_target_by_segment": [3]}, ()), ({"coverage_rule_tolerance": 2}, ())):
            with tempfile.TemporaryDirectory() as tmp:
                rc, s, report, out = run(tmp, cfg, args)
            self.assertNotEqual(rc, 0, (cfg, args))


@unittest.skipUnless(os.path.isfile(os.path.join(SAMPLE, "pipeline_snapshots.csv")), "pack sample-data not found")
class CoverageRuleOnSnapshots(unittest.TestCase):
    """With week-3 snapshots, each segment's implied coverage is 1 / its own week-3 conversion."""

    def test_sample_data(self):
        with tempfile.TemporaryDirectory() as out:
            p = run_cli("--opportunities", os.path.join(SAMPLE, "pipeline_opportunities.csv"),
                        "--targets", os.path.join(SAMPLE, "pipeline_targets.csv"),
                        "--snapshots", os.path.join(SAMPLE, "pipeline_snapshots.csv"),
                        "--as-of", "2026-11-30", "--coverage-target", "3", "--out", out)
            self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
            with open(os.path.join(out, "pipeline_summary.json")) as fh:
                s = json.load(fh)
        rows = {r["scope"]: r for r in s["coverage_rule"]["rows"]}
        self.assertAlmostEqual(rows["all"]["implied"], round(1 / s["coverage"]["conversion"], 4))
        segs = [r for k, r in rows.items() if k != "all"]
        self.assertTrue(segs)
        for r in segs:
            self.assertTrue(r["basis"].startswith("week-3 pipeline conversion"), r)
        self.assertEqual(s["config"]["coverage_target"], 3)


if __name__ == "__main__":
    unittest.main()
