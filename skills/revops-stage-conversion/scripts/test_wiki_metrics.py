#!/usr/bin/env python3
"""Opportunity stage conversion by entry cohort, by count and value (wiki metrics/opportunity-stage-conversion.md),
and stakeholders per opportunity by stage and deal type, from engaged contacts (metrics/stakeholders-per-opportunity.md).
Run: python3 -m unittest test_wiki_metrics (from this folder)."""

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_journeys as m  # noqa: E402
from test_conversion import FORECAST, ORDER, fixture, read_csv, run, write_csv  # noqa: E402

# The wiki's machine-readable definition of each metric (generated from its Metric page). The
# behaviour tests below also check the wiki still says what this skill does, so changing either
# side alone fails a test.
_WIKI_METRICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                             "revops-complete-audit", "references", "wiki", "metrics.json")


def wiki_spec(case, slug):
    if not os.path.exists(_WIKI_METRICS):
        case.skipTest("the wiki is not installed next to this skill")
    with open(_WIKI_METRICS, encoding="utf-8") as fh:
        import json as _json
        return next(m["spec"] for m in _json.load(fh)["metrics"] if m["slug"] == slug)


D = dt.date
CFG = dict(m.DEFAULTS)


def deal(i, status, amount, typ="New business"):
    return {"id": i, "status": status, "amount": amount, "type": typ, "segment": "SMB"}


class EntryCohortFunction(unittest.TestCase):
    ORDER = ["A", "B", "C"]
    DEALS = [deal("W", "won", 900), deal("L", "lost", 100), deal("O", "open", 500), deal("Q", "lost", 100),
             deal("E", "lost", 100), deal("N", "open", 100)]
    HIST = {"W": [("A", D(2026, 2, 1)), ("C", D(2026, 3, 1))],      # skips B: passes it on the day it entered C
            "L": [("A", D(2026, 2, 1))],
            "O": [("A", D(2026, 3, 1)), ("B", D(2026, 4, 1))],      # open at B
            "Q": [("A", D(2026, 3, 1))],                              # lost after the window: still in the cohort
            "E": [("A", D(2025, 8, 1)), ("B", D(2025, 9, 1))],      # decoy: entered before the window
            "N": [("A", D(2026, 10, 5))]}                             # decoy: entered after it

    def test_cohort_counts_and_value(self):
        self.assertEqual(wiki_spec(self, "opportunity-stage-conversion")["cohort"], "entered_in_period")
        rows = {r["stage"]: r for r in m.entry_cohorts(self.HIST, self.DEALS, self.ORDER, D(2025, 10, 1), D(2026, 9, 30), CFG)}
        a, b = rows["A"], rows["B"]
        self.assertEqual((a["entered"], a["advanced"], a["open"]), (4, 2, 0))
        self.assertEqual(a["conversion"], 0.5)
        self.assertEqual(a["conversion_value"], round(1400 / 1600, 3))
        self.assertEqual((b["entered"], b["advanced"], b["open"], b["conversion"]), (2, 1, 1, 0.5))
        self.assertTrue(b["maturing"])
        self.assertFalse(a["maturing"])
        self.assertIsNone(rows["C"]["conversion"])

    def test_no_window_takes_every_entry(self):
        rows = {r["stage"]: r for r in m.entry_cohorts(self.HIST, self.DEALS, self.ORDER, None, None, CFG)}
        self.assertEqual(rows["A"]["entered"], 6)


class EntryCohortInTheRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        cls.opps, cls.hist = fixture(d)
        with open(os.path.join(d, "cfg.json"), "w") as fh:
            json.dump({"stage_order": ORDER}, fh)
        cls.code, cls.out = run("--opportunities", cls.opps, "--stage-history", cls.hist, "--config",
                                os.path.join(d, "cfg.json"), "--as-of", "2026-11-15", "--out", os.path.join(d, "out"))
        cls.rows = read_csv(os.path.join(d, "out", "conversion_by_type.csv")) if cls.code == 0 else []
        with open(os.path.join(d, "out", "deal_journeys_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)
        with open(os.path.join(d, "out", "report.md"), encoding="utf-8") as fh:
            cls.report = fh.read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_overall_cohort_worked_by_hand(self):
        # entered in 2025-10-01..2026-09-30: D1-D5, D7 (open), D9, D10; D6 entered in 2025, D8 has no history
        got = {r["stage"]: r for r in self.rows if r["group_by"] == "overall"}
        self.assertEqual([got[s]["cohort_entered"] for s in ORDER], ["8", "7", "6", "3"])
        self.assertEqual([got[s]["cohort_conversion"] for s in ORDER], ["0.875", "0.857", "0.5", ""])
        self.assertEqual(got["Proposal"]["cohort_open"], "1")
        self.assertEqual(got["Proposal"]["cohort_conversion_value"], "0.5")    # every deal is 1,000
        rows = {r["stage"]: r for r in self.s["conversion"]["entry_cohort"]["rows"]}
        self.assertEqual(rows["Discovery"]["entered"], 8)
        self.assertIn("Conversion by entry cohort", self.report)

    def test_close_date_columns_unchanged(self):
        got = {r["stage"]: r for r in self.rows if r["group_by"] == "overall"}
        self.assertEqual([got[s]["conversion"] for s in ORDER], ["0.857", "0.833", "0.6", ""])

    def test_by_type_has_its_own_cohort(self):
        nb = {r["stage"]: r for r in self.rows if r["group_by"] == "type" and r["group"] == "New business"}
        # D1, D2, D3, D5, D7, D9
        self.assertEqual(nb["Discovery"]["cohort_entered"], "6")

    @unittest.skipUnless(os.path.isfile(FORECAST), "needs revops-pipeline-health-forecast next to this skill")
    def test_same_cohort_as_pipeline_forecast(self):
        d = self.d
        targets = write_csv(os.path.join(d, "targets.csv"), ["period", "target"], [("2026-Q4", 100000)])
        p = subprocess.run([sys.executable, FORECAST, "--opportunities", self.opps, "--targets", targets,
                            "--stage-history", self.hist, "--config", os.path.join(d, "cfg.json"),
                            "--as-of", "2026-11-15", "--out", os.path.join(d, "fc")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        theirs = {r["stage"]: r for r in read_csv(os.path.join(d, "fc", "stage_conversion.csv"))}
        mine = {r["stage"]: r for r in self.rows if r["group_by"] == "overall"}
        for s in ORDER:
            with self.subTest(stage=s):
                self.assertEqual(mine[s]["cohort_entered"], theirs[s]["cohort_entered"])
                self.assertEqual(mine[s]["cohort_conversion"], theirs[s]["cohort_conversion"])


def rec(stage, typ, engaged, roles=5, outcome="open", **kw):
    return {"outcome": outcome, "current_stage": stage, "type": typ, "contacts_engaged": engaged,
            "contacts_with_roles": roles, "opportunity_id": f"{stage}-{typ}-{engaged}", **kw}


class StakeholdersByStage(unittest.TestCase):
    RECS = [rec("Proposal", "New business", 3), rec("Proposal", "New business", 1), rec("Proposal", "Renewal", 2),
            rec("Discovery", "New business", None),                    # engagement can't be told: left out, counted
            rec("Proposal", "New business", 10, outcome="won")]        # decoy: closed deals aren't open opportunities

    def rows(self, basis="engaged contacts"):
        return {(r["deal_type"], r["stage"]): r for r in m.stakeholders_by_stage(self.RECS, ["Discovery", "Proposal"], basis)}

    def test_engaged_contacts_per_open_opportunity(self):
        rows = self.rows()
        allp, nbp, rnp = rows[("all", "Proposal")], rows[("New business", "Proposal")], rows[("Renewal", "Proposal")]
        self.assertEqual((allp["open_deals"], allp["assessed"], allp["contacts"], allp["per_opportunity"]), (3, 3, 6, 2.0))
        self.assertEqual((nbp["assessed"], nbp["per_opportunity"]), (2, 2.0))
        self.assertEqual(rnp["per_opportunity"], 2.0)
        disc = rows[("all", "Discovery")]
        self.assertEqual((disc["open_deals"], disc["assessed"], disc["not_assessed"], disc["per_opportunity"]), (1, 0, 1, None))

    def test_contact_roles_only_when_there_is_no_activity(self):
        rows = self.rows("contact roles")
        self.assertEqual(rows[("all", "Proposal")]["per_opportunity"], 5.0)
        self.assertEqual(rows[("all", "Discovery")]["per_opportunity"], 5.0)

    def test_early_decision_maker_rate_by_type(self):
        recs = [rec("Proposal", "New business", 2, outcome=o, dm_engaged_by_stage2=v)
                for o, v in (("won", True), ("lost", False), ("lost", False), ("won", True))]
        recs += [rec("Proposal", "Expansion", 2, outcome="won", dm_engaged_by_stage2=True) for _ in range(3)]
        st = m.single_threading(recs)
        self.assertEqual(st["early_dm_rate"], round(5 / 7, 3))
        self.assertEqual({t: (v["early_dm_rate"], v["early_dm_n"]) for t, v in st["by_type"].items()},
                         {"New business": (0.5, 4), "Expansion": (1.0, 3)})


if __name__ == "__main__":
    unittest.main()
