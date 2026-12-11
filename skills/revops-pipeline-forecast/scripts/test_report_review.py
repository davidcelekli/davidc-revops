#!/usr/bin/env python3
"""Report fixes from independent reviews of report.md on simulated companies. Run from this folder:
python3 -m unittest test_report_review.py"""

import csv
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline_forecast as m  # noqa: E402
from test_pipeline_forecast import run_cli, write_csv, deal, opp  # noqa: E402

CFG = m.DEFAULT_CONFIG
EXAMPLES = os.path.normpath(os.path.join(HERE, "..", "..", "..", "examples", "pipeline-forecast"))
PAST = ("2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")
QUARTER_DAYS = {"Q1": ("01-10", "02-10", "03-20"), "Q2": ("04-10", "05-10", "06-20"),
                "Q3": ("07-10", "08-10", "09-20"), "Q4": ("10-10", "11-10", "12-20")}


def table_problems(text):
    """Markdown tables whose rows don't match the header's column count, or that run straight into text."""
    lines, problems, i = text.split("\n"), [], 0
    while i < len(lines):
        if lines[i].startswith("|") and (i == 0 or not lines[i - 1].startswith("|")):
            width = len(lines[i].strip().strip("|").split("|"))
            j = i + 1
            while j < len(lines) and lines[j].startswith("|"):
                if len(lines[j].strip().strip("|").split("|")) != width:
                    problems.append(f"line {j + 1}: column count differs from its header")
                j += 1
            if j < len(lines) and lines[j].strip():
                problems.append(f"line {j + 1}: text runs on from the table above")
            i = j
        else:
            i += 1
    return problems


def history():
    """40 closed deals in the 4-quarter window, all in the pipeline category (30 won), in EUR."""
    rows = []
    for i in range(40):
        won = i % 4 != 0
        rows.append(opp(f"H{i}", 100, "Closed Won" if won else "Closed Lost", "2026-01-01", "2026-0%d-10" % (i % 8 + 1),
                        status="won" if won else "lost", forecast_category="Pipeline", owner="R1" if i % 2 else "R2",
                        currency="EUR", source="Inbound", segment="Startups",
                        loss_reason="" if won else ("Price" if i % 8 else "Timing")))
    return rows


def scenario(r1_calls=True):
    opps = history()
    opps.append(opp("W1", 800, "Closed Won", "2026-09-01", "2026-10-15", status="won", owner="R1",
                    forecast_category="Pipeline", currency="EUR", source="Inbound", segment="Startups"))
    for i in range(6):
        opps.append(opp(f"N{i}", 100, "Proposal", "2026-10-01", "2026-12-15", status="open", owner="R2",
                        forecast_category="Pipeline", currency="EUR", source="Inbound", segment="Startups"))
        opps.append(opp(f"M{i}", 100, "Proposal", "2026-11-01", "2027-02-15", status="open", owner="R2",
                        forecast_category="Pipeline", currency="EUR", source="Partner", segment="Startups"))
    calls = []
    for q in PAST:
        year, qn = q.split("-")
        for k, day in enumerate(QUARTER_DAYS[qn]):
            if r1_calls:   # calls 3% under the result every quarter: inside the bias limit, but a steady drift
                calls.append({"owner": "R1", "period": q, "forecast": 97, "actual": 100, "call_date": f"{year}-{day}"})
            calls.append({"owner": "R2", "period": q, "forecast": 0, "actual": 0, "call_date": f"{year}-{day}"})
    calls.append({"owner": "R1", "period": "2026-Q4", "forecast": 500, "call_date": "2026-11-20"})
    calls.append({"owner": "R2", "period": "2026-Q4", "forecast": 200, "call_date": "2026-11-20"})
    return opps, calls


def run_scenario(tmp, r1_calls=True):
    opps, calls = scenario(r1_calls)
    o, t, c, out = (os.path.join(tmp, x) for x in ("o.csv", "t.csv", "c.csv", "out"))
    write_csv(o, opps)
    write_csv(t, [{"period": "2026-Q4", "target": 1000}, {"period": "2027-Q1", "target": 1000}])
    write_csv(c, calls)
    p = run_cli("--opportunities", o, "--targets", t, "--forecast-calls", c, "--as-of", "2026-11-30", "--out", out)
    assert p.returncode == 0, p.stdout + p.stderr
    with open(os.path.join(out, "pipeline_summary.json"), encoding="utf-8") as fh:
        s = json.load(fh)
    with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
        return s, fh.read(), out


class Scenario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.s, cls.report, cls.out = run_scenario(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()


class CallBelowClosedWon(Scenario):
    """1. A call below what has already closed won this quarter is impossible: the call is stale or wrong."""

    def test_json_flags_team_and_rep(self):
        f = self.s["forecast"]["current"]
        self.assertIs(f["call_below_won"], True)
        self.assertEqual(f["call_below_won_detail"], {"call": 700.0, "won_to_date": 800.0, "short_by": 100.0})
        self.assertEqual(f["reps_call_below_won"], [{"owner": "R1", "call": 500.0, "won": 800.0, "short_by": 300.0}])
        self.assertIsNone(self.s["forecast"]["next"]["call_below_won"])

    def test_report_calls_it_stale_not_just_below_the_model(self):
        line = next(x for x in self.report.split("\n") if "below what has already closed won" in x)
        self.assertIn("€700", line)
        self.assertIn("€800", line)
        self.assertIn("stale or wrong", line)
        self.assertIn("R1 called €500 with €800 already won", self.report)

    def test_no_flag_when_call_covers_won(self):
        f = m.call_won_check(900.0, 800.0, {"R1": 900.0}, {"R1": 800.0})
        self.assertEqual((f["call_below_won"], f["reps_call_below_won"]), (False, []))
        self.assertIsNone(m.call_won_check(None, 800.0, {}, {})["call_below_won"])


class SimulatedP10AboveBestCase(Scenario):
    """2. A P10 above the best-case roll-up is warned for every quarter where it happens."""

    def test_both_quarters_flagged_in_json(self):
        for key in ("current", "next"):
            f = self.s["forecast"][key]
            self.assertGreater(f["simulation"]["p10"], f["high"], key)
            self.assertIs(f["simulation"]["p10_above_best_case"], True, key)

    def test_warning_in_each_quarter(self):
        cur, nxt = self.report.split("### 2027-Q1 (next)")
        cur = cur.split("### 2026-Q4 (current)")[1]
        for part in (cur, nxt):
            self.assertIn("P10", part.split("## Commit quality")[0])
            self.assertIn("above the best-case roll-up", part.split("## Commit quality")[0])

    def test_example_quarters_without_it_are_not_flagged(self):
        with open(os.path.join(EXAMPLES, "pipeline_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        for key in ("current", "next"):
            f = s["forecast"][key]
            self.assertEqual(f["simulation"]["p10_above_best_case"], f["simulation"]["p10"] > f["high"])


class OpenAndWonCoverage(Scenario):
    """3. 'Total coverage' left out won deals: the column is Open coverage, and Won + open coverage is added."""

    def test_json_keeps_total_and_adds_won_plus_open(self):
        c = self.s["coverage"]["current"]
        self.assertAlmostEqual(c["total"], 600 / 1000)                 # old key: open pipeline / target
        self.assertAlmostEqual(c["won_plus_open"], (800 + 600) / 1000)
        self.assertAlmostEqual(m.coverage(1000, 800, 600, 2.5)["won_plus_open"], 1.4)

    def test_report_columns(self):
        self.assertIn("| Open coverage | Won + open coverage |", self.report)
        self.assertNotIn("Total coverage", self.report)
        row = next(x for x in self.report.split("\n") if x.startswith("| 2026-Q4 | €1,000"))
        self.assertIn("| 0.6x | 1.4x |", row)


class LossReasonSignificance(unittest.TestCase):
    """4. A reason stands out only with 5+ deals in the cell and a Bonferroni-corrected p-value."""

    def lost(self, odd_in_a, per_rest=0):
        rows = [deal(i, "lost", owner="A", loss_reason="Odd" if i < odd_in_a else "Price") for i in range(30)]
        rows += [deal(100 + i, "lost", owner=f"B{i % 3}", loss_reason="Odd" if i < per_rest else "Price")
                 for i in range(900)]
        return rows

    def test_one_or_two_deals_never_stand_out(self):
        rows = m.loss_reasons(self.lost(2), ["owner"], False)
        cell = next(r for r in rows if r["group"] == "A" and r["reason"] == "Odd")
        self.assertLess(cell["p_value"], 0.001)       # a raw test would call 2 of 30 vs 0 of 900 a difference
        self.assertFalse(cell["tested"])
        self.assertFalse(cell["stands_out"])

    def test_bonferroni_over_every_tested_cell(self):
        rows = m.loss_reasons(self.lost(6, per_rest=90), ["owner"], False)
        meta = m.loss_reason_meta(rows, CFG)
        tested = [r for r in rows if r["tested"]]
        self.assertEqual(meta["tests"], len(tested))
        self.assertGreater(meta["tests"], 1)
        self.assertAlmostEqual(meta["threshold"], CFG["alpha"] / meta["tests"])
        cell = next(r for r in rows if r["group"] == "A" and r["reason"] == "Odd")
        self.assertTrue(cell["tested"])
        self.assertEqual(cell["stands_out"], cell["p_value"] < meta["threshold"] and cell["differential"] > 0)
        # a p-value under 0.05 but over alpha / tests is not called out
        between = [r for r in tested if meta["threshold"] <= r["p_value"] < CFG["alpha"]]
        self.assertTrue(all(not r["stands_out"] for r in between))

    def test_min_count_is_configurable_and_csv_has_columns(self):
        rows = m.loss_reasons(self.lost(2), ["owner"], False, dict(CFG, loss_reason_min_count=2))
        self.assertTrue(next(r for r in rows if r["group"] == "A" and r["reason"] == "Odd")["tested"])

    def test_report_states_the_correction(self):
        with tempfile.TemporaryDirectory() as tmp:
            s, report, out = run_scenario(tmp)
            with open(os.path.join(out, "losses_by_reason.csv"), newline="", encoding="utf-8") as fh:
                head = next(csv.reader(fh))
        self.assertEqual(head[:14], ["group_by", "group", "reason", "competitor", "lost_count", "lost_amount", "share",
                                     "share_text", "amount_share", "rest_share", "rest_text", "differential", "p_value",
                                     "small_sample"])
        self.assertIn("tested", head)
        self.assertIn("stands_out", head)
        self.assertIn("Bonferroni", report)
        self.assertIn(f"{CFG['loss_reason_min_count']}+ deals with that reason", report)
        self.assertIn("tests", s["loss_reason_tests"])


class TrackingSignalAgreesWithVerdict(Scenario):
    """5. A flagged tracking signal is never shown next to a plain 'within the bias limit'."""

    def test_flagged_rep_verdict_names_the_drift(self):
        r1 = next(r for r in self.s["accuracy"]["reps"] if r["owner"] == "R1")
        self.assertTrue(r1["tracking_flag"])
        self.assertEqual(r1["tracking_direction"], "under")
        self.assertFalse(r1["over_optimistic"] or r1["under_calling"])      # bench keys unchanged
        self.assertTrue(r1["verdict"].startswith("within the bias limit"))
        self.assertIn("persistently low", r1["verdict"])
        row = next(x for x in self.report.split("\n") if x.startswith("| R1 | 6 |"))
        self.assertIn("(flag)", row)
        self.assertIn("persistently low", row)

    def test_unit(self):
        qs = PAST[:5]
        calls = [{"owner": "A", "period": q, "forecast": 103} for q in qs]
        r = m.rep_accuracy(calls, {("A", q): 100 for q in qs}, set(qs), CFG)["reps"][0]
        self.assertTrue(r["tracking_flag"])
        self.assertEqual((r["tracking_direction"], r["over_optimistic"]), ("over", False))
        self.assertIn("persistently high", r["verdict"])
        calls = [{"owner": "B", "period": q, "forecast": f} for q, f in zip(qs, (103, 97, 103, 97, 100))]
        r = m.rep_accuracy(calls, {("B", q): 100 for q in qs}, set(qs), CFG)["reps"][0]
        self.assertEqual((r["verdict"], r["tracking_direction"]), ("within the bias limit", None))


class CallTrajectoryOwnSection(unittest.TestCase):
    """6. Calls through the quarter get their own section and CSV; no table runs into another."""

    def test_tables_are_well_formed_and_trajectory_is_a_section(self):
        for r1 in (True, False):    # without R1, no rep has accuracy rows: the 'not assessed' line followed the table
            with tempfile.TemporaryDirectory() as tmp:
                s, report, out = run_scenario(tmp, r1_calls=r1)
                self.assertEqual(table_problems(report), [], r1)
                self.assertIn("## Forecast calls through the quarter", report)
                with open(os.path.join(out, "call_trajectory.csv"), newline="", encoding="utf-8") as fh:
                    rows = list(csv.DictReader(fh))
            self.assertEqual(list(rows[0])[:4], ["owner", "period", "calls", "first"])
            self.assertEqual(len(rows), len(s["call_trajectory"]))
            section = report.split("## Forecast calls through the quarter")[1].split("\n## ")[0]
            self.assertNotIn("| R2 |", section)       # all-zero rep-quarters stay in the CSV, out of the table
            self.assertIn("6 rep-quarters with every call and the result at 0", section)

    def test_example_report_tables(self):
        with open(os.path.join(EXAMPLES, "report.md"), encoding="utf-8") as fh:
            self.assertEqual(table_problems(fh.read()), [])


class PathTableDropsNoDifferenceRows(unittest.TestCase):
    """7. Won-vs-lost moves that won and lost deals made at the same rate carry no information."""

    def test_all_rows_equal(self):
        with tempfile.TemporaryDirectory() as tmp:
            o, t, h, out = (os.path.join(tmp, x) for x in ("o.csv", "t.csv", "h.csv", "out"))
            write_csv(o, [{"id": f"D{i}", "amount": "100", "stage": "Closed Won" if i % 2 else "Closed Lost",
                           "status": "won" if i % 2 else "lost", "created": "2026-01-01", "close_date": "2026-06-01"}
                          for i in range(6)])
            write_csv(h, [{"id": f"D{i}", "stage": s, "entered": f"2026-0{n + 1}-01"} for i in range(6)
                          for n, s in enumerate(("A", "B", "C", "D"))])
            write_csv(t, [{"period": "2026-Q4", "target": "1000"}])
            p = run_cli("--opportunities", o, "--targets", t, "--stage-history", h, "--as-of", "2026-11-30", "--out", out)
            self.assertEqual(p.returncode, 0, p.stdout)
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                report = fh.read()
            with open(os.path.join(out, "pipeline_summary.json"), encoding="utf-8") as fh:
                meta = json.load(fh)["stage_path_diff"]["meta"]
            with open(os.path.join(out, "stage_path_diff.csv"), newline="", encoding="utf-8") as fh:
                csv_rows = list(csv.DictReader(fh))
        section = report.split("## Won vs lost stage paths")[1].split("\n## ")[0]
        self.assertNotIn("| A -> B |", section)
        self.assertEqual(meta["no_difference"], 2)
        self.assertEqual(len(csv_rows), 2)         # the CSV keeps every move
        self.assertIn("Every move in the first 3 stage entries (2 in all, in the CSV) was made by the same share", section)


class NoInternalText(Scenario):
    """8. Text meant for the agent stays out of the report."""

    def test_no_agent_instructions(self):
        for text in (self.report, open(os.path.join(EXAMPLES, "report.md"), encoding="utf-8").read()):
            self.assertNotIn("The agent turns", text)
            self.assertNotIn("SKILL.md", text)
            self.assertNotIn("see SKILL", text)


class CurrencyEverywhere(Scenario):
    """9. A non-USD run never prints a $ (source table zero cells, velocity header)."""

    def test_no_dollar_in_eur_report(self):
        self.assertEqual(self.s["currency"], "EUR")
        self.assertIn("| Partner | €0 | - | - |", self.report)
        self.assertNotIn("$", self.report)

    def test_velocity_header_names_no_currency(self):
        self.assertIn("| Velocity per day |", self.report)


if __name__ == "__main__":
    unittest.main()
