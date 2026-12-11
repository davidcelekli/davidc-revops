#!/usr/bin/env python3
"""The revenue widget types: pacing, arr_bridge, journey, stage_durations and kpi. Fixtures are small
CSVs written per test; the last class runs the revenue template on the generated sample data."""

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dashboard as bd  # noqa: E402
import revenue_types as rt  # noqa: E402

SKILL = os.path.dirname(HERE)
REVENUE = os.path.join(SKILL, "templates", "revenue_overview.json")


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-rev-")
        self.addCleanup(shutil.rmtree, self.dir)

    def page(self, widgets, **top):
        spec = {"title": "T", "as_of": "2026-11-30", "widgets": widgets}
        spec.update(top)
        return bd.prepare_page(spec, self.dir)

    def model(self, w, **top):
        return self.page([w], **top)["widgets"][0]

    def errors(self, w, **top):
        spec = {"title": "T", "as_of": "2026-11-30", "widgets": [w]}
        spec.update(top)
        return bd.validate_spec(spec, self.dir)

    def rows(self, m):
        return bd.unpack(m["data"])


class Pacing(Base):
    def daily(self, current_total=300.0, history=True):
        rows = [["date", "amount"]]
        if history:
            # two past quarters: half the total lands in the last month (days 62+)
            for start, days in (("2026-04", 91), ("2026-07", 92)):
                import datetime as dt
                d0 = dt.date(int(start[:4]), int(start[5:]), 1)
                for k in range(days):
                    d = d0 + dt.timedelta(days=k)
                    rows.append([d.isoformat(), "10" if k < 61 else str(round(610 / (days - 61), 4))])
        import datetime as dt
        for k in range(61):  # 2026-Q4 to 2026-11-30: day 61 of 92
            rows.append([(dt.date(2026, 10, 1) + dt.timedelta(days=k)).isoformat(), str(current_total / 61)])
        write_csv(os.path.join(self.dir, "daily.csv"), rows)
        write_csv(os.path.join(self.dir, "tiers.csv"), [["quarter", "tier", "amount"], ["2026-Q4", "commit", "550"],
                                                        ["2026-Q4", "base", "600"], ["2026-Q4", "best case", "700"],
                                                        ["2026-Q3", "commit", "1"]])
        return {"type": "pacing", "title": "Bookings pace", "data": "daily.csv", "x": "date", "y": "amount",
                "tiers": "tiers.csv", "target": 650, "format": "$0,0"}

    def test_expected_pace_comes_from_history(self):
        m = self.model(self.daily())
        o = m["opts"]
        self.assertEqual((o["day"], o["days"], o["period"]), (61, 92, "2026-Q4"))
        # history: 610 of 1220 by day 61 -> half the quarter's total is expected by now
        self.assertAlmostEqual(o["share_now"], 0.5, places=2)
        self.assertIn("2 past quarters", o["basis"])
        rows = self.rows(m)
        now = [r for r in rows if r["day"] == 61][0]
        self.assertAlmostEqual(now["actual"], 300, places=6)
        self.assertAlmostEqual(now["expected"], 650 * o["share_now"], places=3)
        self.assertAlmostEqual(o["projected_end"], 300 / o["share_now"], places=3)
        self.assertEqual(rows[-1]["day"], 92)
        self.assertIsNone(rows[-1].get("actual"))

    def test_tiers_and_target_are_labelled_reference_lines(self):
        o = self.model(self.daily())["opts"]
        self.assertEqual([(r["label"], r["value"]) for r in o["refs"]],
                         [("Commit", 550), ("Base", 600), ("Target", 650), ("Best case", 700)])

    def test_so_what_states_the_gap_to_each_line(self):
        m = self.model(self.daily(current_total=310))
        # 310 / 0.5 = 620: above commit and base, below target and best case
        self.assertTrue(m["so_what"].startswith("On pace for $620"), m["so_what"])
        for part in ("above commit $550", "above base $600", "below target $650", "below best case $700"):
            self.assertIn(part, m["so_what"])

    def test_no_history_falls_back_to_linear_and_says_so(self):
        m = self.model(self.daily(history=False))
        self.assertIn("linear", m["opts"]["basis"])
        self.assertTrue(any("linear" in n for n in m["notes"]))
        self.assertAlmostEqual(m["opts"]["share_now"], 61 / 92, places=4)

    def test_validation(self):
        w = self.daily()
        self.assertTrue(any("target" in e for e in self.errors(dict(w, target="x"))))
        self.assertTrue(any("tiers" in e for e in self.errors(dict(w, tiers="nope.csv"))))


class ArrBridge(Base):
    def bridge(self, end_q4="1110"):
        write_csv(os.path.join(self.dir, "bridge.csv"), [
            ["quarter", "start", "new", "expansion", "contraction", "churn", "end"],
            ["2026-Q3", "900", "80", "50", "10", "20", "1000"],
            ["2026-Q4", "1000", "100", "60", "20", "30", end_q4]])
        return {"type": "arr_bridge", "title": "ARR bridge", "data": "bridge.csv", "period": "quarter", "format": "$0,0"}

    def test_steps_in_fixed_order_with_signs(self):
        m = self.model(self.bridge())
        rows = [r for r in self.rows(m) if r["period"] == "2026-Q4"]
        self.assertEqual([r["step"] for r in rows], ["Starting ARR", "New", "Expansion", "Contraction", "Churn", "Ending ARR"])
        self.assertEqual([r["value"] for r in rows], [1000, 100, 60, -20, -30, 1110])
        self.assertEqual([r["kind"] for r in rows], ["total", "up", "up", "down", "down", "total"])
        self.assertEqual(m["opts"]["periods"], ["2026-Q3", "2026-Q4"])
        self.assertEqual(m["opts"]["selected"], "2026-Q4")

    def test_nrr_and_grr_in_the_so_what(self):
        m = self.model(self.bridge())
        # NRR = (1000 + 60 - 20 - 30) / 1000 = 101%; GRR = (1000 - 20 - 30) / 1000 = 95%
        self.assertEqual(m["opts"]["metrics"]["2026-Q4"]["nrr"], 101.0)
        self.assertEqual(m["opts"]["metrics"]["2026-Q4"]["grr"], 95.0)
        self.assertIn("NRR 101%", m["so_what"])
        self.assertIn("GRR 95%", m["so_what"])
        self.assertEqual(m["warnings"], [])

    def test_mismatch_is_a_visible_warning_not_a_fix(self):
        m = self.model(self.bridge(end_q4="1150"))
        self.assertEqual(len(m["warnings"]), 1)
        self.assertIn("doesn't reconcile by $40", m["warnings"][0])
        end = [r for r in self.rows(m) if r["period"] == "2026-Q4" and r["step"] == "Ending ARR"][0]
        self.assertEqual(end["value"], 1150)  # the reported figure, not a silent correction
        html = bd.render_html(self.page([self.bridge(end_q4="1150")]), bd.pc.merge_theme({}))
        self.assertIn("doesn&#x27;t reconcile by $40", html)

    def test_missing_column_is_named(self):
        write_csv(os.path.join(self.dir, "b2.csv"), [["quarter", "start", "new"], ["2026-Q4", "1", "2"]])
        errs = self.errors({"type": "arr_bridge", "title": "B", "data": "b2.csv"})
        self.assertTrue(any("expansion" in e for e in errs), errs)


class Journey(Base):
    def files(self, wide=False):
        write_csv(os.path.join(self.dir, "touch.csv"), [
            ["account_id", "timestamp", "channel", "direction", "subject", "person"],
            ["A1", "2026-01-01T10:00", "web visit", "inbound", "Pricing", "Ada"],
            ["A1", "2026-01-20", "email", "outbound", "Intro", "Bo"],
            ["A1", "2026-02-10", "call", "outbound", "Discovery", "Bo"],
            ["A1", "2026-03-15", "meeting", "outbound", "Demo", "Bo"],
            ["A1", "2026-05-01", "product usage", "inbound", "Seats added", "Ada"],
            ["A2", "2026-02-01", "email", "outbound", "Intro", "Cy"],
        ])
        if wide:
            write_csv(os.path.join(self.dir, "accts.csv"), [
                ["AccountId", "hs_lifecyclestage_marketingqualifiedlead_date", "CreatedDate", "CloseDate", "IsWon"],
                ["A1", "2026-01-31", "2026-02-20", "2026-04-20", "true"],
                ["A2", "2026-02-15", "", "", ""]])
            return {"type": "journey", "title": "Journey", "data": "touch.csv", "accounts": "accts.csv"}
        write_csv(os.path.join(self.dir, "miles.csv"), [
            ["account_id", "milestone", "date"], ["A1", "First touch", "2026-01-01"], ["A1", "MQL", "2026-01-31"],
            ["A1", "Deal created", "2026-02-20"], ["A1", "Closed Won", "2026-04-20"], ["A1", "Renewal", "2027-04-20"],
            ["A2", "first touch", "2026-02-01"], ["A2", "closed lost", "2026-03-01"]])
        return {"type": "journey", "title": "Journey", "data": "touch.csv", "milestones": "miles.csv"}

    def test_milestones_phases_and_so_what(self):
        m = self.model(self.files(), as_of="2027-12-31")
        o = m["opts"]
        self.assertEqual(o["channels"], ["web visit", "email", "call", "meeting", "product usage"])
        self.assertEqual(o["selected"], "A1")
        kinds = [x["kind"] for x in o["milestones"]["A1"]]
        self.assertEqual(kinds, ["first_touch", "mql", "deal_created", "closed_won", "renewal"])
        # 30 days first touch to MQL, 20 to deal, 59 to close; touches: 2 pre-MQL, 1 MQL-to-deal, 1 open, 1 customer
        self.assertIn("30 days from first touch to MQL", m["so_what"])
        self.assertIn("20 from MQL to deal", m["so_what"])
        self.assertIn("59 from deal to close", m["so_what"])
        self.assertIn("2 pre-MQL, 1 MQL to deal, 1 open deal, 1 customer", m["so_what"])
        self.assertEqual({r["direction"] for r in self.rows(m)}, {"inbound", "outbound"})

    def test_each_account_gets_its_own_title(self):
        # the card title follows the in-card account picker, so each account needs a finding of its own
        t = self.model(self.files(), as_of="2027-12-31")["opts"]["titles"]
        self.assertEqual(t["A1"], "A1 took 109 days from first touch to a won deal")
        self.assertEqual(t["A2"], "A2 took 28 days from first touch to a lost deal")

    def test_crm_column_names_on_an_accounts_file(self):
        m = self.model(self.files(wide=True))
        kinds = [x["kind"] for x in m["opts"]["milestones"]["A1"]]
        self.assertEqual(kinds, ["first_touch", "mql", "deal_created", "closed_won"])
        self.assertEqual(m["opts"]["milestones"]["A1"][0]["date"], "2026-01-01")  # earliest touch stands in

    def test_milestones_after_as_of_are_left_off_and_said(self):
        m = self.model(self.files(), as_of="2026-06-30")
        kinds = [x["kind"] for x in m["opts"]["milestones"]["A1"]]
        self.assertNotIn("renewal", kinds)  # 2027-04-20 is after the as-of date
        self.assertTrue(any("after the as-of date" in n for n in m["notes"]), m["notes"])

    def test_closed_lost_is_its_own_kind(self):
        m = self.model(self.files())
        self.assertIn("closed_lost", [x["kind"] for x in m["opts"]["milestones"]["A2"]])

    def test_stage_durations_are_medians_across_accounts(self):
        self.files()
        m = self.model({"type": "stage_durations", "title": "Days", "data": "touch.csv", "milestones": "miles.csv"})
        got = {r["x"]: r["y"] for r in self.rows(m)}
        self.assertEqual(got["First touch to MQL"], 30)
        self.assertEqual(got["Deal created to close"], 59)
        self.assertIn("accounts", m["so_what"])

    def timeline_files(self):
        """The shape revops-deal-journeys writes: timeline_touchpoints.csv and timeline_milestones.csv."""
        write_csv(os.path.join(self.dir, "tp.csv"), [
            ["account", "timestamp", "channel", "direction", "subject", "person", "opportunity_id"],
            ["B1", "2026-01-02", "Email", "outbound", "Email", "K1", ""],
            ["B1", "2026-01-05", "Phone", "outbound", "Call", "K1", ""],
            ["B1", "2026-01-09", "Email", "inbound", "Email", "K1", ""],
            ["B1", "2026-02-01", "Deal update", "", "New business N1 opened", "R1", "N1"],
            ["B1", "2026-05-04", "Product usage", "", "40 usage events", "", ""],
            ["B2", "2026-01-03", "Email", "outbound", "Email", "K2", ""]])
        write_csv(os.path.join(self.dir, "tm.csv"), [
            ["account", "milestone", "date", "label", "opportunity_id"],
            ["B1", "first_touch", "2026-01-02", "First touch", ""], ["B1", "deal_created", "2026-02-01", "Deal opened", "N1"],
            ["B1", "closed_won", "2026-03-01", "Closed won", "N1"], ["B1", "expansion", "2026-06-01", "Expansion", "E1"],
            ["B1", "expansion", "2026-09-01", "Expansion", "E2"], ["B1", "renewal", "2026-10-01", "Renewal", "R1"]])
        return {"type": "journey", "title": "Journey", "data": "tp.csv", "milestones": "tm.csv"}

    def test_reply_is_derived_and_expansions_repeat(self):
        m = self.model(self.timeline_files(), as_of="2026-11-30")
        kinds = [x["kind"] for x in m["opts"]["milestones"]["B1"]]
        self.assertEqual(kinds, ["first_touch", "first_reply", "deal_created", "closed_won", "expansion", "expansion",
                                 "renewal"])
        self.assertEqual(m["opts"]["milestones"]["B1"][1]["date"], "2026-01-09")
        self.assertNotIn("first_reply", [x["kind"] for x in m["opts"]["milestones"]["B2"]])  # never answered

    def test_reply_expansion_and_renewal_gaps_in_the_summary(self):
        m = self.model(self.timeline_files(), as_of="2026-11-30")
        s = m["opts"]["summaries"]["B1"]
        self.assertIn("7 days from first touch to first reply", s)
        self.assertIn("92 from won to first expansion", s)
        self.assertIn("214 from won to first renewal", s)
        self.assertIn("before the deal", s)   # no MQL: the first phase is named for what ends it
        self.assertNotIn("pre-MQL", s)

    def deals_file(self):
        write_csv(os.path.join(self.dir, "td.csv"), [
            ["account", "opportunity_id", "type", "created", "closed", "outcome", "days_created_to_close"],
            ["B1", "N1", "New business", "2026-02-01", "2026-03-01", "won", "28"],
            ["B1", "E1", "Expansion", "2026-05-01", "2026-06-01", "won", "31"]])
        return "td.csv"

    def test_milestone_hover_names_both_deals_when_the_gap_spans_two(self):
        # Closed won (N1) to Expansion (E1) is 92 days between two different deals: the hover must say so
        m = self.model(self.timeline_files(), as_of="2026-11-30")
        ms = {(x["kind"], x["date"]): x for x in m["opts"]["milestones"]["B1"]}
        e1 = ms[("expansion", "2026-06-01")]
        self.assertEqual(e1["deal"], "E1")
        self.assertIn("92 days after closed won", e1["since"])
        self.assertIn("N1", e1["since"])
        self.assertIn("E1", e1["since"])
        self.assertNotIn("deal_gap", e1)   # no per-deal data and no earlier milestone of E1
        won = ms[("closed_won", "2026-03-01")]
        self.assertEqual(won["since"], "28 days after deal opened")   # same deal: no names needed
        self.assertNotIn("deal_gap", won)

    def test_per_deal_gap_from_the_skills_deal_file(self):
        w = dict(self.timeline_files(), deals=self.deals_file())
        m = self.model(w, as_of="2026-11-30")
        ms = {(x["kind"], x["date"]): x for x in m["opts"]["milestones"]["B1"]}
        self.assertEqual(ms[("expansion", "2026-06-01")]["deal_gap"],
                         "E1 took 31 days from its opening (2026-05-01) to its close")
        self.assertNotIn("deal_gap", ms[("expansion", "2026-09-01")])   # E2 is not in the deal file

    def test_per_deal_gap_from_an_earlier_milestone_of_the_same_deal(self):
        write_csv(os.path.join(self.dir, "tm2.csv"), [
            ["account", "milestone", "date", "label", "opportunity_id"],
            ["B1", "first_touch", "2026-01-02", "First touch", "N2"], ["B1", "deal_created", "2026-01-20", "Deal opened", "N1"],
            ["B1", "closed_won", "2026-03-01", "Closed won", "N2"]])
        self.timeline_files()
        m = self.model({"type": "journey", "title": "J", "data": "tp.csv", "milestones": "tm2.csv"}, as_of="2026-11-30")
        won = next(x for x in m["opts"]["milestones"]["B1"] if x["kind"] == "closed_won")
        self.assertIn("N1", won["since"])
        self.assertEqual(won["deal_gap"], "58 days after first touch of N2")

    def two_deal_files(self):
        self.timeline_files()
        write_csv(os.path.join(self.dir, "tm3.csv"), [
            ["account", "milestone", "date", "label", "opportunity_id"],
            ["B1", "first_touch", "2026-01-02", "First touch", ""], ["B1", "deal_created", "2026-01-20", "Deal opened", "N1"],
            ["B1", "first_reply", "2026-02-01", "First reply", ""], ["B1", "closed_won", "2026-03-01", "Closed won", "N2"]])
        return {"type": "journey", "title": "J", "data": "tp.csv", "milestones": "tm3.csv"}

    def test_a_milestone_without_a_deal_in_between_does_not_hide_the_span(self):
        # Deal opened (N1), First reply (no deal), Closed won (N2): the win is not N1's
        m = self.model(self.two_deal_files(), as_of="2026-11-30")
        won = next(x for x in m["opts"]["milestones"]["B1"] if x["kind"] == "closed_won")
        self.assertTrue(won["since"].startswith("28 days after first reply"), won["since"])
        self.assertIn("N1", won["since"])
        self.assertIn("N2", won["since"])

    def test_the_account_summary_names_the_deals_of_a_cross_deal_gap(self):
        m = self.model(self.two_deal_files(), as_of="2026-11-30")
        self.assertIn("40 from deal to close (N1 to N2)", m["opts"]["summaries"]["B1"])
        one = self.model(self.timeline_files(), as_of="2026-11-30")["opts"]["summaries"]["B1"]
        self.assertIn("28 from deal to close,", one)   # one deal (N1): no names
        self.assertIn("92 from won to first expansion (N1 to E1)", one)

    def test_deal_column_and_events_without_direction(self):
        m = self.model(self.timeline_files(), as_of="2026-11-30")
        rows = self.rows(m)
        self.assertIn("N1", {r["deal"] for r in rows})
        self.assertIn("", {r["direction"] for r in rows if r["channel"] in ("Deal update", "Product usage")})


class Kpi(Base):
    def test_gap_and_pace_from_literals(self):
        m = self.model({"type": "kpi", "title": "Bookings", "value": 1219100, "target": 2968000, "format": "$0.0a",
                        "elapsed": 0.66, "period": "2026-Q4", "source": "pipeline_summary.json",
                        "target_source": "[practitioner] quota"})
        o = m["opts"]
        self.assertEqual(o["gap"], 1219100 - 2968000)
        self.assertAlmostEqual(o["gap_pct"], (1219100 - 2968000) / 2968000 * 100)
        self.assertEqual(o["pace_text"], "66% of quarter gone, 41% of target")
        self.assertEqual(o["status"], "behind")

    def test_no_target_says_so(self):
        m = self.model({"type": "kpi", "title": "Win rate", "value": 31.5, "format": "0.0%"})
        self.assertIsNone(m["opts"]["target"])
        html = bd.render_html(self.page([{"type": "kpi", "title": "Win rate", "value": 31.5, "format": "0.0%"}]),
                              bd.pc.merge_theme({}))
        self.assertIn("No target set", html)

    def test_value_and_target_from_data_and_targets_block(self):
        write_csv(os.path.join(self.dir, "arr.csv"), [["quarter", "end"], ["2026-Q3", "900"], ["2026-Q4", "1000"]])
        m = self.model({"type": "kpi", "title": "ARR", "data": "arr.csv", "value": "end", "agg": "last", "x": "quarter",
                        "spark": True, "target": "targets.arr", "format": "$0,0"},
                       targets={"arr": {"value": 1200, "source": "[practitioner] board plan"}})
        o = m["opts"]
        self.assertEqual((o["value"], o["target"]), (1000, 1200))
        self.assertEqual(o["target_source"], "[practitioner] board plan")
        self.assertEqual(o["spark"], [900, 1000])

    def test_target_from_a_targets_file(self):
        write_csv(os.path.join(self.dir, "t.csv"), [["metric", "period", "target", "source"],
                                                    ["nrr_pct", "2026-Q4", "105", "[practitioner] goal"]])
        m = self.model({"type": "kpi", "title": "NRR", "value": 102.5, "format": "0.0%",
                        "target": {"data": "t.csv", "where": {"metric": "nrr_pct"}, "column": "target",
                                   "source_column": "source"}})
        self.assertEqual(m["opts"]["target"], 105)
        self.assertEqual(m["opts"]["target_source"], "[practitioner] goal")

    def kpi_html(self, w):
        return bd.render_html(self.page([w]), bd.pc.merge_theme({}))

    def test_rate_gap_reads_in_points(self):
        html = self.kpi_html({"type": "kpi", "title": "NRR", "value": 102.5, "target": 105, "format": "0.0%"})
        self.assertIn("-2.5 pts vs target", html)
        self.assertNotIn("(-2%)", html)

    def test_target_range(self):
        w = {"type": "kpi", "title": "Tier 1-2 share", "value": 28.5, "target_range": [15, 35], "format": "0.0%",
             "target_source": "[pack default] tier_share_range"}
        o = self.model(w)["opts"]
        self.assertEqual((o["gap"], o["status"]), (0, "on"))
        html = self.kpi_html(w)
        self.assertIn("Target 15.0%–35.0%", html)
        self.assertIn("inside the range", html)
        o = self.model(dict(w, value=40))["opts"]
        self.assertAlmostEqual(o["gap"], 5)
        self.assertEqual(o["status"], "below")
        self.assertTrue(self.errors(dict(w, target_range=[35, 15])))

    def test_value_labels_for_pass_fail(self):
        html = self.kpi_html({"type": "kpi", "title": "Back-test", "value": 1, "target": 1, "format": "0",
                              "value_labels": {"1": "Passed", "0": "Failed"}})
        self.assertIn(">Passed<", html)
        self.assertNotIn("+0 vs", html)

    def test_missing_value_says_not_assessed_and_why(self):
        write_csv(os.path.join(self.dir, "k.csv"), [["metric", "value", "target"], ["slipped", "", "0"]])
        w = {"type": "kpi", "title": "Slipped", "data": "k.csv", "where": {"metric": "slipped"}, "value": "value",
             "target": 0, "missing": "needs pipeline_snapshots.csv"}
        self.assertEqual(self.errors(w), [])
        html = self.kpi_html(w)
        self.assertIn("Not assessed", html)
        self.assertIn("needs pipeline_snapshots.csv", html)

    def test_neutral_gap_has_no_status_colour(self):
        html = self.kpi_html({"type": "kpi", "title": "ARR", "value": 10, "target": 11, "neutral": True})
        self.assertIn('kpi-gap flat', html)
        self.assertTrue(self.errors({"type": "kpi", "title": "ARR", "value": 10, "neutral": "yes"}))

    def test_detail_line(self):
        html = self.kpi_html({"type": "kpi", "title": "Forecast", "value": 3.9e6, "target": 2.9e6, "format": "$0.0a",
                              "detail": "Commit $4.3m · best case $5.6m"})
        self.assertIn("Commit $4.3m · best case $5.6m", html)

    def test_explains_links_to_a_widget(self):
        page = self.page([{"type": "kpi", "title": "X", "value": 1, "explains": "chart-x"},
                          {"type": "text", "title": "Chart", "text": "x", "id": "chart-x"}])
        html = bd.render_html(page, bd.pc.merge_theme({}))
        self.assertIn('href="#chart-x"', html)
        errs = self.errors({"type": "kpi", "title": "X", "value": 1, "explains": "nowhere"})
        self.assertTrue(any("explains" in e for e in errs))


@unittest.skipUnless(os.path.isfile(REVENUE), "revenue template missing")
class RevenueTemplate(unittest.TestCase):
    def test_builds_and_reconciles(self):
        out = tempfile.mkdtemp(prefix="dash-revenue-")
        self.addCleanup(shutil.rmtree, out)
        p = subprocess.run([sys.executable, os.path.join(HERE, "build_dashboard.py"), "--spec", REVENUE, "--out", out],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        spec = bd.load_json(REVENUE)
        page = bd.prepare_page(spec, os.path.dirname(REVENUE))
        types = [m["type"] for m in page["widgets"]]
        self.assertGreaterEqual(types[:6].count("kpi"), 4)
        for t in ("pacing", "arr_bridge", "journey", "bullet"):
            self.assertIn(t, types)
        bridge = [m for m in page["widgets"] if m["type"] == "arr_bridge"][0]
        self.assertEqual(bridge["warnings"], [])


if __name__ == "__main__":
    unittest.main()
