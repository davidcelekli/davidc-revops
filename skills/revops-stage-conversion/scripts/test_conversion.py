#!/usr/bin/env python3
"""Stage conversion: reached -> advanced per stage, overall and by deal type and segment, and its agreement
with revops-pipeline-health-forecast's definition (reached(s) = closed deals that entered s or any later stage;
conversion(s) = reached(next) / reached(s)). The definition is replicated, never imported.
Run: python3 -m unittest test_conversion.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "deal_journeys.py")
FORECAST = os.path.normpath(os.path.join(HERE, "..", "..", "revops-pipeline-health-forecast", "scripts",
                                         "pipeline_forecast.py"))
SAMPLE = os.path.normpath(os.path.join(HERE, "..", "..", "..", "sample-data"))
ORDER = ["Discovery", "Qualified", "Proposal", "Negotiation"]

# id, type, segment, status, created, close, stage
OPPS = [
    ("D1", "New business", "SMB", "won", "2026-01-05", "2026-03-10", "Closed won"),
    ("D2", "New business", "SMB", "lost", "2026-01-10", "2026-04-01", "Closed lost"),
    ("D3", "New business", "SMB", "lost", "2026-02-01", "2026-05-01", "Closed lost"),
    ("D4", "Renewal", "Mid-market", "won", "2026-02-10", "2026-06-01", "Closed won"),
    ("D5", "New business", "Mid-market", "lost", "2026-03-01", "2026-07-01", "Closed lost"),
    ("D6", "New business", "SMB", "won", "2025-02-01", "2025-06-01", "Closed won"),     # closed outside the window
    ("D7", "New business", "SMB", "open", "2026-08-01", "2026-12-20", "Proposal"),       # open: never counted
    ("D8", "New business", "SMB", "lost", "2026-05-01", "2026-08-01", "Closed lost"),    # no stage history
    ("D9", "New business", "Mid-market", "lost", "2025-11-01", "2026-02-01", "Closed lost"),
    ("D10", "Expansion", "Mid-market", "won", "2026-06-01", "2026-09-15", "Closed won"),
]
HIST = [
    ("D1", "Discovery", "2026-01-05"), ("D1", "Qualified", "2026-01-20"), ("D1", "Proposal", "2026-02-01"),
    ("D1", "Negotiation", "2026-02-20"), ("D1", "Closed won", "2026-03-10"),               # exit row: dropped
    ("D2", "Discovery", "2026-01-10"), ("D2", "Qualified", "2026-02-10"),
    ("D3", "Discovery", "2026-02-01"),
    ("D4", "Discovery", "2026-02-10"), ("D4", "Proposal", "2026-03-10"), ("D4", "Negotiation", "2026-04-10"),
    ("D5", "Discovery", "2026-03-01"), ("D5", "Qualified", "2026-03-20"), ("D5", "Proposal", "2026-04-20"),
    ("D5", "Legal review", "2026-05-20"),                                                  # not in the order: ignored
    ("D6", "Discovery", "2025-02-01"), ("D6", "Qualified", "2025-03-01"),
    ("D7", "Discovery", "2026-08-01"), ("D7", "Qualified", "2026-08-20"), ("D7", "Proposal", "2026-09-10"),
    ("D9", "Qualified", "2025-11-01"), ("D9", "Proposal", "2025-12-01"),
    ("D10", "Discovery", "2026-06-01"), ("D10", "Qualified", "2026-06-15"), ("D10", "Proposal", "2026-07-01"),
    ("D10", "Negotiation", "2026-08-01"),
]
# Worked by hand over the 7 closed deals in the window with history (D1-D5, D9, D10).
EXPECTED = {  # stage: (reached, advanced, conversion)
    "Discovery": (7, 6, 0.857), "Qualified": (6, 5, 0.833), "Proposal": (5, 3, 0.6), "Negotiation": (3, None, None)}


def reader_leaks(text):
    """What a business reader can't act on: the skill's config keys, command-line flags and its own files."""
    import re
    sys.path.insert(0, HERE)
    import deal_journeys as dj
    keys = [k for k in dj.DEFAULTS if "_" in k
            and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_])", text)]
    flags = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)))
    return keys + flags


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)
    return path


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def run(*args):
    p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
    try:
        return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise AssertionError(f"no JSON on stdout (exit {p.returncode}): {p.stdout!r} {p.stderr[-2000:]!r}")


def fixture(d):
    opps = write_csv(os.path.join(d, "opps.csv"),
                     ["opportunity_id", "type", "segment", "owner", "amount", "status", "created_date", "close_date",
                      "stage"],
                     [(i, t, s, "R1", 1000, st, c, cl, sg) for i, t, s, st, c, cl, sg in OPPS])
    hist = write_csv(os.path.join(d, "hist.csv"), ["opportunity_id", "stage", "entered_date"], HIST)
    return opps, hist


class Agreement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        cls.opps, cls.hist = fixture(d)
        with open(os.path.join(d, "cfg.json"), "w") as fh:
            json.dump({"stage_order": ORDER}, fh)   # no window: the default is the forecast's four quarters
        cls.code, cls.out = run("--opportunities", cls.opps, "--stage-history", cls.hist, "--config",
                                os.path.join(d, "cfg.json"), "--as-of", "2026-11-15", "--out", os.path.join(d, "out"))
        cls.rows = read_csv(os.path.join(d, "out", "conversion_by_type.csv")) if cls.code == 0 else []

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def overall(self):
        return {r["stage"]: r for r in self.rows if r["group_by"] == "overall"}

    def test_overall_matches_the_hand_worked_definition(self):
        self.assertEqual(self.code, 0, self.out)
        got = self.overall()
        self.assertEqual(list(got), ORDER)
        for s, (reached, advanced, conv) in EXPECTED.items():
            with self.subTest(stage=s):
                self.assertEqual(int(got[s]["reached"]), reached)
                self.assertEqual(got[s]["advanced"], "" if advanced is None else str(advanced))
                self.assertEqual(got[s]["conversion"], "" if conv is None else str(conv))

    def test_every_rate_has_n_and_a_wilson_interval(self):
        q = self.overall()["Discovery"]
        self.assertEqual(q["n"], "7")
        self.assertEqual((q["conversion_low"], q["conversion_high"]), ("0.4869", "0.9743"))   # Wilson 6 of 7
        self.assertEqual(q["small_sample"], "yes")

    def test_by_type_and_segment(self):
        nb = {r["stage"]: r for r in self.rows if r["group_by"] == "type" and r["group"] == "New business"}
        # D1, D2, D3, D5, D9 (D6 outside the window, D7 open, D8 no history)
        self.assertEqual([nb[s]["reached"] for s in ORDER], ["5", "4", "3", "1"])
        exp = {r["stage"]: r for r in self.rows if r["group_by"] == "type" and r["group"] == "Expansion"}
        self.assertEqual(exp["Proposal"]["conversion"], "1.0")
        seg = {r["stage"]: r for r in self.rows if r["group_by"] == "segment" and r["group"] == "Mid-market"}
        self.assertEqual([seg[s]["reached"] for s in ORDER], ["4", "4", "4", "2"])

    def test_report_header_states_the_window(self):
        with open(os.path.join(self.d, "out", "report.md"), encoding="utf-8") as fh:
            head = fh.read().split("## Findings")[0]
        self.assertIn("closed 2025-10-01 to 2026-09-30 (the 4 full quarters before 2026-Q4", head)

    def test_closed_window_all_counts_every_closed_deal(self):
        code, out = run("--opportunities", self.opps, "--stage-history", self.hist, "--config",
                        os.path.join(self.d, "cfg.json"), "--closed-window", "all", "--as-of", "2026-11-15",
                        "--out", os.path.join(self.d, "all"))
        self.assertEqual(code, 0, out)
        rows = {r["stage"]: r for r in read_csv(os.path.join(self.d, "all", "conversion_by_type.csv"))
                if r["group_by"] == "overall"}
        self.assertEqual(rows["Discovery"]["reached"], "8")   # D6, closed in 2025-Q2, now counts
        with open(os.path.join(self.d, "all", "report.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("every closed deal (as asked for this run)", text)
        self.assertEqual(reader_leaks(text), [])

    def test_closed_dates_from_the_config_are_stated_in_plain_words(self):
        cfg = os.path.join(self.d, "dates.json")
        with open(os.path.join(self.d, "cfg.json")) as fh:
            c = json.load(fh)
        with open(cfg, "w") as fh:
            json.dump(dict(c, closed_from="2026-01-01", closed_to="2026-06-30"), fh)
        code, out = run("--opportunities", self.opps, "--stage-history", self.hist, "--config", cfg,
                        "--as-of", "2026-11-15", "--out", os.path.join(self.d, "dates"))
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.d, "dates", "report.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("closed 2026-01-01 to 2026-06-30 (the dates set for this run)", text)
        self.assertEqual(reader_leaks(text), [])

    @unittest.skipUnless(os.path.isfile(FORECAST), "needs revops-pipeline-health-forecast next to this skill")
    def test_same_numbers_as_pipeline_forecast_on_the_same_inputs(self):
        d = self.d
        targets = write_csv(os.path.join(d, "targets.csv"), ["period", "target"], [("2026-Q4", 100000)])
        with open(os.path.join(d, "fcfg.json"), "w") as fh:
            json.dump({"stage_order": ORDER}, fh)
        p = subprocess.run([sys.executable, FORECAST, "--opportunities", self.opps, "--targets", targets,
                            "--stage-history", self.hist, "--config", os.path.join(d, "fcfg.json"),
                            "--as-of", "2026-11-15", "--out", os.path.join(d, "fc")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        theirs = {r["stage"]: r for r in read_csv(os.path.join(d, "fc", "stage_conversion.csv"))}
        mine = self.overall()
        for s in ORDER:
            with self.subTest(stage=s):
                self.assertEqual(int(mine[s]["reached"]), int(theirs[s]["reached"]))
                self.assertEqual(mine[s]["conversion"], theirs[s]["conversion_to_next"])


# Exclusions, shared with revops-pipeline-health-forecast: Duplicate and junk are never deals; Unqualified and Disqualified
# are left out unless acceptance_stage is set and the deal had reached it, when they count as lost.
EXCL_OPPS = [o + ("",) for o in OPPS] + [
    ("X1", "New business", "SMB", "duplicate", "2026-02-01", "2026-03-01", "Duplicate", ""),
    ("X2", "New business", "SMB", "", "2026-02-01", "2026-03-01", "Disqualified", ""),
    # stage-only, with a close date after the as-of date: still not a deal, never open pipeline
    ("X3", "New business", "SMB", "", "2026-02-01", "2026-12-20", "Duplicate", ""),
    ("X4", "New business", "SMB", "lost", "2026-02-01", "2026-03-01", "Closed lost", "Duplicate"),
    ("X5", "New business", "SMB", "lost", "2026-02-01", "2026-03-01", "Closed lost", "Unqualified - no budget"),
]
EXCL_HIST = HIST + [("X1", "Discovery", "2026-02-01"), ("X2", "Discovery", "2026-02-01"),
                    ("X2", "Qualified", "2026-02-10"), ("X3", "Discovery", "2026-02-01"),
                    ("X4", "Discovery", "2026-02-01"), ("X5", "Discovery", "2026-02-01")]


class Exclusions(unittest.TestCase):
    def runs(self, extra_cfg):
        with tempfile.TemporaryDirectory() as d:
            opps = write_csv(os.path.join(d, "opps.csv"),
                             ["opportunity_id", "type", "segment", "owner", "amount", "status", "created_date",
                              "close_date", "stage", "loss_reason"],
                             [(i, t, s, "R1", 1000, st, c, cl, sg, lr) for i, t, s, st, c, cl, sg, lr in EXCL_OPPS])
            hist = write_csv(os.path.join(d, "hist.csv"), ["opportunity_id", "stage", "entered_date"], EXCL_HIST)
            with open(os.path.join(d, "cfg.json"), "w") as fh:
                json.dump({"stage_order": ORDER, **extra_cfg}, fh)
            code, out = run("--opportunities", opps, "--stage-history", hist, "--config", os.path.join(d, "cfg.json"),
                            "--as-of", "2026-11-15", "--out", os.path.join(d, "out"))
            self.assertEqual(code, 0, out)
            mine = {r["stage"]: r for r in read_csv(os.path.join(d, "out", "conversion_by_type.csv"))
                    if r["group_by"] == "overall"}
            with open(os.path.join(d, "out", "deal_journeys_summary.json"), encoding="utf-8") as fh:
                summary = json.load(fh)
            theirs = None
            if os.path.isfile(FORECAST):
                targets = write_csv(os.path.join(d, "targets.csv"), ["period", "target"], [("2026-Q4", 100000)])
                p = subprocess.run([sys.executable, FORECAST, "--opportunities", opps, "--targets", targets,
                                    "--stage-history", hist, "--config", os.path.join(d, "cfg.json"),
                                    "--as-of", "2026-11-15", "--out", os.path.join(d, "fc")],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                theirs = {r["stage"]: r for r in read_csv(os.path.join(d, "fc", "stage_conversion.csv"))}
        return mine, summary, theirs

    def test_excluded_records_leave_conversion_unchanged(self):
        mine, summary, theirs = self.runs({})
        for s_, (reached, _, conv) in EXPECTED.items():   # X5 (a real loss) adds one deal at Discovery only
            self.assertEqual(int(mine[s_]["reached"]), reached + (s_ == "Discovery"), s_)
        self.assertEqual(summary["exclusions"]["excluded"], 4)
        self.assertEqual(summary["deals"]["open"], 1)      # D7 only: X3 is not open pipeline
        if theirs:
            for s_ in ORDER:
                self.assertEqual(int(mine[s_]["reached"]), int(theirs[s_]["reached"]), s_)
                self.assertEqual(mine[s_]["conversion"], theirs[s_]["conversion_to_next"], s_)

    def test_disqualified_after_acceptance_is_lost_in_both_skills(self):
        mine, summary, theirs = self.runs({"acceptance_stage": "Qualified"})
        self.assertEqual(int(mine["Discovery"]["reached"]), 9)    # X2 reached Qualified: a loss now; X5 too
        self.assertEqual(int(mine["Qualified"]["reached"]), 7)
        self.assertEqual(summary["exclusions"]["after_acceptance_counted_lost"], 1)
        self.assertEqual(summary["exclusions"]["excluded"], 3)
        if theirs:
            for s_ in ORDER:
                self.assertEqual(int(mine[s_]["reached"]), int(theirs[s_]["reached"]), s_)
                self.assertEqual(mine[s_]["conversion"], theirs[s_]["conversion_to_next"], s_)


class SharedWords(unittest.TestCase):
    @unittest.skipUnless(os.path.isfile(FORECAST), "needs revops-pipeline-health-forecast next to this skill")
    def test_default_word_lists_match_pipeline_forecast(self):
        import importlib.util
        sys.path.insert(0, HERE)
        import deal_journeys as dj
        spec = importlib.util.spec_from_file_location("pf_for_words", FORECAST)
        pf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pf)
        c = pf.DEFAULT_CONFIG
        self.assertEqual(dj.DEFAULTS["excluded_words"], c["excluded_stage_words"])
        self.assertEqual(dj.DEFAULTS["unqualified_words"], c["unqualified_stage_words"])
        self.assertEqual(set(dj.DEFAULTS["lost_words"]), set(pf.CORE_LOST + c["lost_stage_words"]))
        self.assertEqual(dj.DEFAULTS["decision_maker_words"], c["decision_maker_words"])


class Window(unittest.TestCase):
    def test_four_full_fiscal_quarters_before_the_as_of_quarter(self):
        sys.path.insert(0, HERE)
        import datetime as dt
        import deal_journeys as m
        D = dt.date
        self.assertEqual(m.closed_window_dates(D(2026, 11, 15), 4, 1)[:2], (D(2025, 10, 1), D(2026, 9, 30)))
        self.assertEqual(m.closed_window_dates(D(2026, 11, 15), 4, 2)[:2], (D(2025, 11, 1), D(2026, 10, 31)))
        self.assertEqual(m.closed_window_dates(D(2026, 1, 1), 2, 1)[:2], (D(2025, 7, 1), D(2025, 12, 31)))
        self.assertEqual(m.closed_window_dates(D(2026, 11, 15), 4, 2)[2], "FY2027-Q4")   # named for the year it ends


@unittest.skipUnless(os.path.isfile(FORECAST) and os.path.isfile(os.path.join(SAMPLE, "pipeline_opportunities.csv")),
                     "needs revops-pipeline-health-forecast and the pack's sample data")
class AgreementOnPackSample(unittest.TestCase):
    """The pack's pipeline sample (no deal type column): same closed window, same stage order, same numbers."""

    def test_overall_conversion_equals_the_forecast_on_the_pack_sample(self):
        with tempfile.TemporaryDirectory() as d:
            opps = os.path.join(SAMPLE, "pipeline_opportunities.csv")
            hist = os.path.join(SAMPLE, "pipeline_stage_history.csv")
            p = subprocess.run([sys.executable, FORECAST, "--opportunities", opps, "--targets",
                                os.path.join(SAMPLE, "pipeline_targets.csv"), "--stage-history", hist,
                                "--as-of", "2026-11-30", "--out", os.path.join(d, "fc")], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            theirs = read_csv(os.path.join(d, "fc", "stage_conversion.csv"))
            with open(os.path.join(d, "cfg.json"), "w") as fh:   # same stage order; the window is the default
                json.dump({"stage_order": [r["stage"] for r in theirs]}, fh)
            code, out = run("--opportunities", opps, "--stage-history", hist, "--config", os.path.join(d, "cfg.json"),
                            "--as-of", "2026-11-30", "--out", os.path.join(d, "dj"))
            self.assertEqual(code, 0, out)
            mine = {r["stage"]: r for r in read_csv(os.path.join(d, "dj", "conversion_by_type.csv"))
                    if r["group_by"] == "overall"}
            for r in theirs:
                with self.subTest(stage=r["stage"]):
                    self.assertEqual(mine[r["stage"]]["reached"], r["reached"])
                    self.assertEqual(mine[r["stage"]]["conversion"], r["conversion_to_next"])
            with open(os.path.join(d, "dj", "report.md"), encoding="utf-8") as fh:
                self.assertIn("Deal type: not assessed", fh.read())


if __name__ == "__main__":
    unittest.main()
