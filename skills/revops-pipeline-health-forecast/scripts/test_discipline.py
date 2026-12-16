#!/usr/bin/env python3
"""Forecast-call discipline (wiki: operating cadences, revenue forecasting, crm-update-cutoff-compliance,
forecast-category-conversion, forecast-call-on-stale-data, forecast-without-category-rules,
reviews-without-actions). Run: python3 -m unittest test_discipline.py (from this folder)."""

import csv
import datetime as dt
import json
import os
import tempfile
import unittest

import forecast_discipline as fd
from test_pipeline_forecast import HIST40, opp, run_case, run_cli, SAMPLE

D = dt.date
CALLS = [{"call_date": "2026-11-17", "cutoff": "2026-11-16"}, {"call_date": "2026-11-24", "cutoff": "2026-11-23"},
         {"call_date": "2026-12-01", "cutoff": "2026-11-30"}]   # the last is after as-of: not assessed


def deals():
    return [dict(d) for d in HIST40] + [
        opp("C1", 500, "Negotiation", "2026-09-01", "2026-12-15", status="open", forecast_category="Commit", owner="R1",
            next_step="Send order form"),
        opp("C2", 400, "Negotiation", "2026-09-01", "2026-12-20", status="open", forecast_category="Commit", owner="R2",
            next_step=""),                                             # rule break: no next step
        opp("C3", 300, "Negotiation", "2026-09-01", "2026-11-20", status="open", forecast_category="Commit", owner="R2",
            next_step="Chase signature"),                              # rule break: close date past
        opp("B1", 200, "Proposal", "2026-09-01", "2026-12-15", status="open", forecast_category="Best Case", owner="R1",
            next_step=""),                                             # decoy: best case with no next step
        opp("P1", 100, "Discovery", "2026-09-01", "2026-12-15", status="open", forecast_category="Pipeline", owner="R1"),
        opp("N1", 250, "Proposal", "2026-11-20", "2026-12-28", status="open", forecast_category="Commit", owner="R1",
            next_step="Kickoff"),                                      # created after the 11-16 cutoff
        opp("W1", 600, "Closed Won", "2026-08-01", "2026-11-10", status="won", forecast_category="Commit", owner="R1",
            next_step=""),                                             # decoy: closed, not open commit
    ]


FIELD_HISTORY = [
    {"opportunity_id": "C1", "field": "CloseDate", "changed_at": "2026-11-12"},      # in (11-09, 11-16]
    {"opportunity_id": "C1", "field": "Amount", "changed_at": "2026-11-21"},         # in (11-16, 11-23]
    {"opportunity_id": "C2", "field": "Description", "changed_at": "2026-11-15"},    # decoy: not a forecast field
    {"opportunity_id": "C2", "field": "NextStep", "changed_at": "2026-11-17"},       # after the cutoff, on the call day
    {"opportunity_id": "C3", "field": "StageName", "changed_at": "2026-11-16"},      # on the cutoff day: counts
    {"opportunity_id": "B1", "field": "ForecastCategoryName", "changed_at": "2026-11-22"},
    {"opportunity_id": "P1", "field": "Amount", "changed_at": "2026-11-12"},         # pipeline: not in scope
    {"opportunity_id": "C3", "field": "Amount", "changed_at": "2026-12-05"},         # after as-of: set aside
]

ACTIONS = [
    {"call_date": "2026-11-17", "action": "Get a next step on C2", "owner": "", "due": "2026-11-20", "done": ""},
    {"call_date": "2026-11-17", "action": "Reconfirm C3 close date", "owner": "R2", "due": "2026-11-21", "done": ""},
    {"call_date": "2026-11-17", "action": "Send pricing to B1", "owner": "R1", "due": "2026-11-19",
     "done": "2026-11-19"},                                            # decoy: done on time
    {"call_date": "2026-11-17", "action": "Update partner list", "owner": "R1", "due": "2026-11-18",
     "done": "2026-11-26"},                                            # decoy: done late, not open now
    {"call_date": "2026-11-24", "action": "Book exec meeting", "owner": "R1", "due": "2026-12-04", "done": ""},
    {"call_date": "2026-11-24", "action": "Clean up stages", "owner": "", "due": "", "done": "yes"},
]


class Unchanged(unittest.TestCase):
    """Without the new inputs every existing output is exactly as before; with them, only the new section, files
    and summary key are added."""

    def test_new_inputs_only_add(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "a"))
            rc, s0, r0, out = run_case(os.path.join(tmp, "a"), deals())
            self.assertEqual(rc, 0, out)
            files0 = sorted(os.listdir(os.path.join(tmp, "a", "out")))
            os.makedirs(os.path.join(tmp, "b"))
            rc, s1, r1, out = run_case(os.path.join(tmp, "b"), deals(),
                                       extra={"--call-calendar": CALLS, "--field-history": FIELD_HISTORY,
                                              "--actions-log": ACTIONS})
            self.assertEqual(rc, 0, out)
            files1 = sorted(os.listdir(os.path.join(tmp, "b", "out")))
        self.assertNotIn("forecast_discipline", s0)
        self.assertNotIn("Forecast-call discipline", r0)
        self.assertNotIn("cutoff_compliance.csv", files0)
        self.assertEqual(sorted(set(files1) - set(files0)),
                         ["category_conversion.csv", "category_rule_breaks.csv", "cutoff_compliance.csv",
                          "review_actions.csv"])
        # the summary only gains the new key, and the new files' row counts and matched share
        s1 = dict(s1)
        s1.pop("forecast_discipline")
        for k in ("call_calendar", "field_history", "actions_log"):
            s1["rows"].pop(k)
        self.assertEqual(s1["id_join"].pop("field_history")["matched_share"], 1.0)
        s1["recommendations"] = [r for r in s1["recommendations"] if not r.get("discipline")]
        for s in (s0, s1):
            for r in s["recommendations"]:
                r.pop("when", None)
        self.assertEqual(s0, s1)
        start = r1.index("## Forecast-call discipline")
        end = r1.index("\n## ", start + 5)
        self.assertEqual([x for x in r0.splitlines() if not x.startswith("- **this")],
                         [x for x in (r1[:start] + r1[end + 1:]).splitlines() if not x.startswith("- **this")])

    def test_no_new_config_keys_without_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, _, out = run_case(tmp, deals())
        self.assertEqual(rc, 0, out)
        self.assertNotIn("cutoff_days_before_call", s["config"])
        self.assertNotIn("call_calendar", s["rows"])


class CutoffCompliance(unittest.TestCase):
    def run_full(self, extra, args=("--as-of", "2026-11-30")):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals(), extra=extra, args=args)
            files = {}
            if rc == 0:
                for f in ("cutoff_compliance.csv", "category_rule_breaks.csv", "review_actions.csv",
                          "category_conversion.csv"):
                    with open(os.path.join(tmp, "out", f), encoding="utf-8") as fh:
                        files[f] = list(csv.DictReader(fh))
        self.assertEqual(rc, 0, out)
        return s["forecast_discipline"], report, files

    def test_field_history_per_call(self):
        fdisc, report, files = self.run_full({"--call-calendar": CALLS, "--field-history": FIELD_HISTORY})
        cc = fdisc["cutoff_compliance"]
        self.assertEqual(cc["basis"], "field history")
        self.assertEqual([r["call_date"] for r in cc["calls"]], ["2026-11-17", "2026-11-24"])   # 12-01 after as-of
        first, second = cc["calls"]
        # at the 11-16 cutoff: C1, C2, C3 (commit) and B1 (best case) are in scope; P1 is pipeline; N1 not yet created
        self.assertEqual(first["in_scope"], 4)
        self.assertEqual(first["updated"], 2)            # C1 (11-12) and C3 (on the cutoff day)
        self.assertEqual(first["not_updated"], 2)        # C2 (only a Description edit before; NextStep on the call day), B1
        self.assertEqual(first["changed_after_cutoff"], 1)   # C2's next step on the call day
        self.assertEqual(first["share"], 0.5)
        # at the 11-23 cutoff: N1 (created 11-20) is new since the previous cutoff and not counted against anyone
        self.assertEqual(second["new_since_last_cutoff"], 1)
        self.assertEqual(second["assessed"], 4)
        # C1 amount 11-21, B1 category 11-22, and C2's call-day change: late for 11-16, it counts for the next week
        self.assertEqual(second["updated"], 3)
        self.assertEqual(second["commit_past_close"], 1)     # C3's 11-20 close date is past at the 11-24 call
        self.assertEqual(cc["four_call_average"], 0.625)   # (2/4 + 3/4) / 2
        self.assertIn("## Forecast-call discipline", report)
        self.assertIn("CRM update cutoff", report)
        self.assertEqual(len([r for r in files["cutoff_compliance.csv"] if r["owner"] == "all"]), 2)

    def test_last_modified_only_assesses_latest_call(self):
        ds = deals()
        for d in ds:
            d["last_modified_date"] = {"C1": "2026-11-20", "C2": "2026-11-24", "C3": "2026-11-01",
                                       "B1": "2026-11-22"}.get(d["opportunity_id"], "2026-11-01")
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, ds, extra={"--call-calendar": CALLS})
        self.assertEqual(rc, 0, out)
        cc = s["forecast_discipline"]["cutoff_compliance"]
        self.assertEqual(cc["basis"], "last-modified date")
        self.assertEqual([r["call_date"] for r in cc["calls"]], ["2026-11-24"])
        self.assertEqual(cc["skipped_calls"], ["2026-11-17"])
        r = cc["calls"][0]
        self.assertEqual(r["unknown"], 1)                # C2 modified on the call day: can't tell
        self.assertEqual(r["updated"], 2)                # C1, B1
        self.assertEqual(r["assessed"], 3)               # C1, C3, B1 (N1 new, C2 unknown)
        self.assertIn("automations", report)

    def test_no_update_source_is_not_assessed(self):
        fdisc, report, _ = self.run_full({"--call-calendar": CALLS})
        self.assertIsNone(fdisc["cutoff_compliance"])
        self.assertIn("Not assessed: no field history", report)

    def test_salesforce_field_history_headers(self):
        sf = [{"OpportunityId": r["opportunity_id"], "Field": r["field"], "CreatedDate": r["changed_at"] + "T10:00:00Z"}
              for r in FIELD_HISTORY]
        fdisc, _, _ = self.run_full({"--call-calendar": CALLS, "--field-history": sf})
        self.assertEqual([r["updated"] for r in fdisc["cutoff_compliance"]["calls"]], [2, 3])

    def test_config_key_turns_it_on_without_new_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfgp = os.path.join(tmp, "cfg.json")
            with open(cfgp, "w") as fh:
                json.dump({"forecast_discipline": True}, fh)
            rc, s, report, out = run_case(tmp, deals(), args=("--as-of", "2026-11-30", "--config", cfgp))
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(s["forecast_discipline"]["category_rules"]["breaks"]), 2)
        self.assertIn("no call calendar", report)

    def test_default_cutoff_is_day_before_call(self):
        sched = fd.call_schedule([(D(2026, 11, 17), None), (D(2026, 11, 24), None)], D(2026, 11, 30), 1)
        self.assertEqual(sched, [(D(2026, 11, 17), D(2026, 11, 16), D(2026, 11, 9)),
                                 (D(2026, 11, 24), D(2026, 11, 23), D(2026, 11, 16))])

    def test_field_kind(self):
        for f in ("CloseDate", "close_date", "Amount", "StageName", "ForecastCategoryName", "Next Step",
                  "Last Reviewed Date"):
            self.assertIsNotNone(fd.field_kind(f), f)
        for f in ("Description", "LastModifiedBy", "OwnerId", ""):
            self.assertIsNone(fd.field_kind(f), f)


class RulesAndConversion(unittest.TestCase):
    def test_commit_rule_breaks(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals(), extra={"--call-calendar": CALLS})
            with open(os.path.join(tmp, "out", "category_rule_breaks.csv"), encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
        self.assertEqual(rc, 0, out)
        self.assertEqual(sorted((r["opportunity_id"], r["rule"]) for r in rows),
                         [("C2", "no next step"), ("C3", "close date past")])   # not B1 (best case), not W1 (closed)
        self.assertIn("no next step", report)

    def test_no_next_step_column_is_not_assessed(self):
        ds = [{k: v for k, v in d.items() if k != "next_step"} for d in deals()]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, ds, extra={"--call-calendar": CALLS})
        self.assertEqual(rc, 0, out)
        rb = s["forecast_discipline"]["category_rules"]
        self.assertFalse(rb["next_step_known"])
        self.assertEqual([r["opportunity_id"] for r in rb["breaks"]], ["C3"])
        self.assertIn("no next step column", report)
        why = next(r["why"] for r in s["recommendations"] if r.get("discipline"))
        self.assertNotIn("0 open", why)
        self.assertIn("not assessed", why)

    def test_conversion_per_quarter_from_snapshots(self):
        ds = [opp("K1", 1000, "Closed Won", "2026-06-01", "2026-09-20", status="won", forecast_category="Commit"),
              opp("K2", 500, "Closed Lost", "2026-06-01", "2026-09-25", status="lost", forecast_category="Commit"),
              opp("K3", 200, "Closed Won", "2026-06-01", "2026-09-28", status="won", forecast_category="Commit"),
              opp("K4", 400, "Closed Won", "2026-06-01", "2026-10-15", status="won", forecast_category="Commit")]
        snaps = [{"snapshot_date": "2026-07-15", "opportunity_id": i, "amount": a, "stage": "Negotiation",
                  "status": "open", "forecast_category": c, "close_date": cl}
                 for i, a, c, cl in (("K1", 1000, "Commit", "2026-09-20"), ("K2", 500, "Commit", "2026-09-25"),
                                     ("K3", 200, "Best case", "2026-09-28"), ("K4", 400, "Best case", "2026-09-30"))]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, HIST40 + ds, extra={"--snapshots": snaps, "--call-calendar": CALLS})
        self.assertEqual(rc, 0, out)
        rows = {(r["quarter"], r["category"]): r for r in s["forecast_discipline"]["category_conversion"]["rows"]}
        c, b = rows[("2026-Q3", "commit")], rows[("2026-Q3", "best case")]
        self.assertEqual((c["deals"], c["won"], c["value_rate"], c["count_rate"]), (2, 1, round(1000 / 1500, 4), 0.5))
        # K4 was pushed into Q4: not won in Q3
        self.assertEqual((b["deals"], b["won"], b["value_rate"]), (2, 1, round(200 / 600, 4)))
        self.assertEqual(s["forecast_discipline"]["category_conversion"]["out_of_order"], [])

    def test_conversion_without_snapshots_not_assessed(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals(), extra={"--call-calendar": CALLS})
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["forecast_discipline"]["category_conversion"], None)
        self.assertIn("Category conversion by quarter: not assessed", report)


class Actions(unittest.TestCase):
    def test_carried_forward_unowned_or_overdue(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals(), extra={"--call-calendar": CALLS, "--actions-log": ACTIONS})
            with open(os.path.join(tmp, "out", "review_actions.csv"), encoding="utf-8") as fh:
                rows = {r["action"]: r for r in csv.DictReader(fh)}
        self.assertEqual(rc, 0, out)
        a = s["forecast_discipline"]["actions"]
        self.assertEqual(a["actions"], 6)
        self.assertEqual(a["open"], 3)                    # two from 11-17 and the exec meeting
        self.assertEqual(a["carried_forward_open"], 2)    # the 11-17 ones still open at the 11-24 call
        self.assertEqual(a["carried_unowned"], 1)
        self.assertEqual(a["carried_overdue"], 2)
        self.assertEqual(rows["Send pricing to B1"]["status"], "done")
        self.assertEqual(rows["Update partner list"]["status"], "done late")
        self.assertEqual(rows["Update partner list"]["carried_forward"], "yes")   # still open at 11-24... done 11-26
        self.assertEqual(rows["Book exec meeting"]["carried_forward"], "")        # no later call by as-of
        self.assertEqual(rows["Clean up stages"]["status"], "done")
        self.assertEqual(rows["Get a next step on C2"]["flags"], "no owner; overdue")
        self.assertEqual(a["done_by_next_call"], 0.25)   # 1 of the 4 measured 11-17 actions done by 11-24
        self.assertIn("carried forward", report)
        self.assertTrue(any(r.get("discipline") for r in s["recommendations"]))

    def test_action_calls_from_log_when_no_calendar(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals(), extra={"--actions-log": ACTIONS})
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["forecast_discipline"]["actions"]["carried_forward_open"], 2)
        self.assertIsNone(s["forecast_discipline"]["cutoff_compliance"])


class OutOfOrder(unittest.TestCase):
    def conv(self, commit, best):
        snaps = {D(2026, 7, 15): {}}
        by_id = {}
        for i, (amt, won) in enumerate(commit + best):
            oid = f"X{i}"
            cat = "commit" if i < len(commit) else "best case"
            snaps[D(2026, 7, 15)][oid] = {"status": "open", "category": cat, "close": D(2026, 9, 1), "amount": amt}
            by_id[oid] = {"status": "won" if won else "lost", "close": D(2026, 9, 1)}
        return fd.category_conversion(snaps, [D(2026, 7, 15)], ["2026-Q3"],
                                      lambda lab: (D(2026, 7, 1), D(2026, 9, 30)), [14, 20], by_id)

    def test_flag_only_when_value_and_count_agree(self):
        # commit: 1 big loss, 3 small wins -> 75% by count, low by value; best case: 1 of 2, half the value
        c = self.conv([(1000, False), (100, True), (100, True), (100, True)], [(100, True), (100, False)])
        self.assertEqual((c["out_of_order"], c["mixed"]), ([], ["2026-Q3"]))
        c = self.conv([(100, False), (100, True)], [(100, True), (100, True)])
        self.assertEqual((c["out_of_order"], c["mixed"]), (["2026-Q3"], []))


class Templates(unittest.TestCase):
    def test_new_templates_are_read(self):
        import pipeline_forecast as m
        names = list(m.ALIASES.values()) + list(fd.ALIASES.values())
        tdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates")
        for f in ("forecast_call_calendar.csv", "field_history.csv", "review_actions.csv"):
            with open(os.path.join(tdir, f)) as fh:
                lines = fh.read().splitlines()
            self.assertEqual(len(lines), 1, f)
            heads = [m.norm_header(h) for h in lines[0].split(",")]
            self.assertTrue(all(any(h in n for n in names) for h in heads), f)


class Sample(unittest.TestCase):
    """The sample's planted forecast-discipline problems are found; the decoys are not flagged."""

    def test_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out")
            p = run_cli("--opportunities", os.path.join(SAMPLE, "pipeline_opportunities.csv"),
                        "--targets", os.path.join(SAMPLE, "pipeline_targets.csv"),
                        "--snapshots", os.path.join(SAMPLE, "pipeline_snapshots.csv"),
                        "--call-calendar", os.path.join(SAMPLE, "pipeline_call_calendar.csv"),
                        "--field-history", os.path.join(SAMPLE, "pipeline_field_history.csv"),
                        "--actions-log", os.path.join(SAMPLE, "pipeline_review_actions.csv"),
                        "--as-of", "2026-11-30", "--out", out)
            self.assertEqual(p.returncode, 0, p.stdout)
            with open(os.path.join(out, "pipeline_summary.json")) as fh:
                s = json.load(fh)["forecast_discipline"]
            with open(os.path.join(out, "review_actions.csv"), encoding="utf-8") as fh:
                acts = list(csv.DictReader(fh))
        cc = s["cutoff_compliance"]
        owners = {r["owner"]: r for r in cc["by_owner"]}
        # planted: R07 updates after the cutoff, on the call day
        others = [r for o, r in owners.items() if o != "R07"]
        self.assertLess(owners["R07"]["share"], min(r["share"] for r in others) - 0.2)
        self.assertGreater(owners["R07"]["changed_after_cutoff"], max(r["changed_after_cutoff"] for r in others))
        self.assertGreater(sum(r["changed_after_cutoff"] for r in cc["calls"]), 0)
        # planted rule breaks in the opportunities file
        rules = {(r["opportunity_id"], r["rule"]) for r in s["category_rules"]["breaks"]}
        self.assertIn(("OP01503", "no next step"), rules)
        self.assertIn(("OP01565", "close date past"), rules)
        # planted: carried-forward actions with no owner or past due; decoys done or done late are not open
        a = s["actions"]
        self.assertGreaterEqual(a["carried_unowned"], 1)
        self.assertGreaterEqual(a["carried_overdue"], 1)
        by = {r["action"]: r for r in acts}
        self.assertEqual(by["Agree a written Commit checklist"]["flags"], "no owner; overdue")
        self.assertEqual(by["Get legal to confirm the Q4 signing calendar"]["flags"], "overdue")
        self.assertEqual(by["Send the renewal list to finance"]["status"], "done late")     # decoys
        self.assertEqual(by["Share the win-loss notes"]["status"], "done")
        self.assertEqual(by["Book the year-end commit review"]["carried_forward"], "")
        self.assertEqual(cc["skipped_calls"], [])
        self.assertNotIn("2026-12-01", [r["call_date"] for r in cc["calls"]])
        # decoy: description and automation edits before the cutoff are not updates
        self.assertGreater(s["field_history"]["other_fields"], 0)
        self.assertTrue(s["category_conversion"]["rows"])


if __name__ == "__main__":
    unittest.main()
