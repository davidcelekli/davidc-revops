#!/usr/bin/env python3
"""--from-skill presets, run on the pack's real example folders (examples/<skill>/)."""

import io
import csv
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dashboard as bd  # noqa: E402
import presets  # noqa: E402

PACK = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
EXAMPLES = os.path.join(PACK, "examples")
FOLDERS = {"pipeline": "pipeline-forecast", "deal_desk": "deal-desk", "territories": "territories",
           "icp": "icp-scoring", "data_audit": "data-audit", "call_notes": "call-notes",
           "deal_journeys": "deal-journeys"}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def bd_models(html):
    import re
    m = re.search(r'<script type="application/json" id="dash-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1))["widgets"]


def have(kind):
    return os.path.isdir(os.path.join(EXAMPLES, FOLDERS[kind]))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dash-preset-")
        self.addCleanup(shutil.rmtree, self.dir)

    def preset(self, kind, folder=None):
        out = os.path.join(self.dir, kind)
        spec_path, got = presets.write_preset(folder or os.path.join(EXAMPLES, FOLDERS[kind]), out)
        self.assertEqual(got, kind)
        with open(spec_path, encoding="utf-8") as fh:
            spec = json.load(fh)
        result = bd.build(spec_path, out)
        with open(os.path.join(out, "dashboard.html"), encoding="utf-8") as fh:
            html = fh.read()
        return spec, result, html

    def common(self, spec, html):
        self.assertEqual(len(spec["takeaways"]), 3)
        self.assertTrue(spec.get("as_of") or "as-of date: not stated" in spec["source"])
        self.assertTrue(spec["source"])
        for t in spec["takeaways"]:
            self.assertRegex(t, r"\d", "a takeaway should carry a computed number")
            self.assertIn(bd.esc(t), html)
        for w in spec["widgets"]:
            if w.get("data"):
                self.assertFalse(os.path.isabs(w["data"]))
        self.assertNotIn(EXAMPLES, html)

    def widget(self, spec, title_part):
        hits = [w for w in spec["widgets"] if w.get("id") == title_part] or \
            [w for w in spec["widgets"] if title_part.lower() in w["title"].lower() and w["type"] != "kpi"]
        self.assertTrue(hits, f"no widget titled like {title_part!r}: {[w['title'] for w in spec['widgets']]}")
        return hits[0]


@unittest.skipUnless(have("pipeline"), "pipeline example missing")
class Pipeline(Base):
    def test_builds_with_the_brief_widgets(self):
        spec, result, html = self.preset("pipeline")
        self.common(spec, html)
        types = {w["type"] for w in spec["widgets"]}
        self.assertTrue({"bullet", "range", "funnel", "hbar", "column", "waterfall"} <= types)
        bias = self.widget(spec, "rep-bias")
        self.assertTrue(bias["diverging"])
        self.assertEqual(bias["band"], [-10, 10])  # the skill's own bias_flag of 0.1
        funnel = self.widget(spec, "stage-funnel")
        self.assertEqual((funnel["step"], funnel["value"]), ("stage", "deals"))
        bars = self.csv_rows(spec, funnel)
        self.assertEqual(bars[-1]["stage"], "Won")                        # the last step is in it
        n = [float(r["deals"]) for r in bars]
        self.assertEqual(n, sorted(n, reverse=True))
        lost = [a - b for a, b in zip(n, n[1:])]                          # every drop is deals not won: name the largest
        self.assertTrue(funnel["title"].startswith(bars[lost.index(max(lost))]["stage"]), funnel["title"])
        self.assertIn("2026-Q4", spec["takeaways"][0])
        self.assertIn("R05", spec["takeaways"][2])

    def csv_rows(self, spec, w):
        import csv
        with open(os.path.join(self.dir, "pipeline", w["data"]), encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def test_funnel_counts_losses_not_wins_that_skipped_a_stage(self):
        # 133, 114 reach the stages and 88 win: the last step loses the most (26), not the one before it (19)
        f = presets.funnel_steps([{"stage": "Proposal", "reached": 133, "win_probability": 0.662},
                                  {"stage": "Negotiation", "reached": 114, "win_probability": 0.772}])
        self.assertEqual(f["bars"], [("Proposal", 133, 88), ("Negotiation", 114, 88), ("Won", 88, 88)])
        self.assertEqual(f["lost"], {"Proposal": 19, "Negotiation": 26})
        # 55 reach Bought-In and 31 win, 24 of them through Contract Sent (36): 12 are lost at each, 7 wins skipped a stage
        f = presets.funnel_steps([{"stage": "Bought-In", "reached": 55, "won": 31}, {"stage": "Contract Sent", "reached": 36, "won": 24}])
        self.assertEqual((f["lost"], f["skipped"]), ({"Bought-In": 12, "Contract Sent": 12}, 7))
        self.assertEqual([n for _, n, _ in f["bars"]], [55, 43, 31])
        self.assertIsNone(presets.funnel_steps([{"stage": "A", "reached": 5}]))

    def edited(self, edit):
        import shutil
        folder = os.path.join(self.dir, "pf")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["pipeline"]), folder)
        path = os.path.join(folder, "pipeline_summary.json")
        s = load(path)
        edit(s)
        save(path, s)
        return self.preset("pipeline", folder)[0]

    def test_slipped_tile_counts_what_its_target_says(self):
        spec = self.edited(lambda s: s["slippage"].update(flagged=14, out_of_quarter=10))
        sl = next(w for w in spec["widgets"] if w["type"] == "kpi" and w["title"].startswith("Slipped"))
        self.assertIn("4 more had the close date pushed inside the quarter", sl["detail"])
        self.assertEqual(next(r["value"] for r in self.csv_rows(spec, sl) if r["metric"] == "slipped"), "10")

    def test_a_met_target_needs_no_coverage(self):
        def edit(s):
            for c in (s["coverage"]["current"], s["coverage"]["next"]):
                c.update(target_met=True, late=False, total=0.8, target_coverage=3.7)
        spec = self.edited(edit)
        self.assertNotIn("3.7x", json.dumps([spec["takeaways"], [w for w in spec["widgets"] if w.get("id") == "coverage"]]))
        self.assertIn("target is already met", spec["takeaways"][0])
        self.assertTrue(all(r["target_coverage"] == "" for r in self.csv_rows(spec, self.widget(spec, "coverage"))))

    def test_the_coverage_tile_never_says_no_target_beside_a_target(self):
        import shutil
        # judge pass 4: "No target set" stood directly above "Target already met"
        def tile(**kw):
            def edit(s):
                for c in (s["coverage"]["current"], s["coverage"]["next"]):
                    c.update({"late": False, "total": 0.8, "target_met": False, "target_coverage": 3.7, **kw})
            spec = self.edited(edit)
            shutil.rmtree(os.path.join(self.dir, "pf"))
            return next(w for w in spec["widgets"] if w["type"] == "kpi" and w["title"].startswith("Pipeline coverage"))
        met = tile(target_met=True)
        self.assertEqual(met["no_target"], "No coverage needed: the quarter's target is already met")
        self.assertEqual(met["detail"], "This pipeline comes on top")
        self.assertIn("no week-3 history", tile(target_coverage=None)["no_target"])
        self.assertNotIn("no_target", tile())

    def test_movement_does_not_ask_a_met_quarter_for_cover(self):
        def edit(met):
            def f(s):
                s["coverage"]["current"].update(target_met=met)
                s["waterfall"].update(lost=900.0, new=100.0)
            return f
        w = self.widget(self.edited(edit(True)), "pipeline-movement")
        self.assertNotIn("has to cover", w["so_what"])
        self.assertIn("target is already met", w["so_what"])
        self.assertIn("comes on top", w["so_what"])

    def test_movement_asks_an_open_quarter_for_cover(self):
        def edit(s):
            s["coverage"]["current"].update(target_met=False)
            s["coverage"]["next"].update(target_met=True)        # another quarter's target changes nothing
            s["waterfall"].update(lost=900.0, new=100.0)
        self.assertIn("what is left has to cover the quarter", self.widget(self.edited(edit), "pipeline-movement")["so_what"])

    def test_movement_counts_everything_that_added_pipeline(self):
        def edit(s):
            s["waterfall"].update(lost=900.0, new=800.0, pulled_in=150.0, increased=50.0)
        so = self.widget(self.edited(edit), "pipeline-movement")["so_what"]
        self.assertNotIn("more than", so)                        # 900 lost is more than new deals alone, not than the 1,000 added
        self.assertIn("lost deals took out $900", so)

    def test_movement_says_so_when_more_was_lost_than_added(self):
        def edit(s):
            s["waterfall"].update(lost=1100.0, new=800.0, pulled_in=150.0, increased=50.0)
        self.assertIn("more than the $1.0k that new, pulled-in and larger deals added", self.widget(self.edited(edit), "pipeline-movement")["so_what"])

    def test_a_rep_call_under_what_has_closed_is_flagged(self):
        nm = lambda k, d: d  # noqa: E731
        c = type("C", (), {"money": staticmethod(lambda v: f"{v:,.0f}")})()
        out = presets._range_so_what(c, nm, ["Q2", 210, 230, 260], "inside", 150, 200)
        self.assertIn("less than the 200 already closed", out)
        for call, won in ((205, 200), (200, 200), (150, None)):
            self.assertNotIn("already closed", presets._range_so_what(c, nm, ["Q2", 210, 230, 260], "inside", call, won))

    def test_the_page_passes_the_closed_amount_to_the_rep_call_check(self):
        import csv
        import shutil
        folder = os.path.join(self.dir, "pf-call")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["pipeline"]), folder)
        path = os.path.join(folder, "forecast.csv")
        with open(path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        next(r for r in rows if r["method"] == "rep call")["amount"] = "1000000.0"       # 1,219,100 has closed
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, rows[0])
            w.writeheader()
            w.writerows(rows)
        self.assertIn("already closed", self.widget(self.preset("pipeline", folder)[0], "forecast-range")["so_what"])

    def test_movement_names_the_quarter_it_covers(self):
        spec, _, _ = self.preset("pipeline")
        w = self.widget(spec, "pipeline-movement")
        self.assertIn("Pipeline closing in 2026-Q4", w["title"])
        self.assertNotIn("Open pipeline fell", w["title"])
        self.assertNotIn("they lead the review list", self.widget(spec, "aging")["so_what"])

    def summary(self, kind, name):
        with open(os.path.join(EXAMPLES, FOLDERS[kind], name), encoding="utf-8") as fh:
            return json.load(fh)

    def test_coverage_names_its_basis_and_respects_week_3(self):
        # review P0-1: total is open / target (not won plus open), and a late quarter drops the week-3 multiple
        cur = self.summary("pipeline", "pipeline_summary.json")["coverage"]["current"]
        self.assertAlmostEqual(cur["total"], cur["open_pipeline"] / cur["target"], places=6)
        spec, _, _ = self.preset("pipeline")
        cov = self.widget(spec, "coverage")
        x = lambda v: bd.fmt.format_value(v, "0.0x")
        for text in (cov["title"], spec["takeaways"][0]):
            self.assertNotIn("won plus open", text)
            self.assertIn(f"Open pipeline covers {x(cur['total'])}", text)
        self.assertTrue(cur["late"])
        self.assertIn("week 3", spec["takeaways"][0])
        self.assertNotIn(f"against the {x(cur['target_coverage'])} your week-3 conversion history says is needed for "
                         f"{cur['period']}", spec["takeaways"][0])
        import csv
        with open(os.path.join(self.dir, "pipeline", cov["data"]), encoding="utf-8") as fh:
            rows = {r["period"]: r for r in csv.DictReader(fh)}
        self.assertEqual(rows[cur["period"]]["target_coverage"], "")  # no "needed" tick past week 3

    def test_thresholds_come_from_the_skill_config(self):
        s = self.summary("pipeline", "pipeline_summary.json")
        spec, _, _ = self.preset("pipeline")
        aged = self.widget(spec, "aging")
        self.assertIn(bd.fmt.format_value(s["config"]["aging_flag"], "0.0[0]") + "x", aged["so_what"])

    def test_skill_not_assessed_items_are_carried(self):
        spec, _, html = self.preset("pipeline")
        na = self.widget(spec, "not assessed")
        self.assertIn("decision-maker", na["text"])
        self.assertIn("Not assessed", html)

    def pipeline_copy(self, summary=None, losses=None):
        folder = os.path.join(self.dir, "pf")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["pipeline"]), folder)
        if summary:
            path = os.path.join(folder, "pipeline_summary.json")
            s = load(path)
            summary(s)
            save(path, s)
        if losses:
            with open(os.path.join(folder, "losses_by_reason.csv"), "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["group_by", "group", "reason", "competitor", "lost_count", "lost_amount", "share_text"])
                w.writerows(losses)
        return folder

    def test_forecast_range_columns_say_what_they_are(self):
        # LLM judge (f50b feldspire, brindlemoor): the table said Low/Point/High, but low and high are the reps'
        # commit and best case and the point is the model's median, so "Low" sat above "Point" (and "High" below)
        # (the example's commit roll-up no longer sits above the point since the week-3 commit basis; the labels
        # must say what each column is whichever way round the numbers fall)
        spec, _, html = self.preset("pipeline")
        w = self.widget(spec, "forecast-range")
        model = next(m for m in bd_models(html) if m["id"] == "forecast-range")
        labels = [c["label"] for c in model["table"]]
        self.assertEqual(labels[1:4], ["Commit or P10", "Model point or P50", "Best case or P90"])
        self.assertNotIn("Low", labels)
        self.assertNotIn("High", labels)
        self.assertEqual((model["opts"]["low_label"], model["opts"]["high_label"]), ("Commit or P10", "Best case or P90"))
        with open(os.path.join(self.dir, "pipeline", w["data"]), encoding="utf-8") as fh:
            self.assertEqual(next(csv.reader(fh)),
                             ["period", "commit_or_p10", "model_point_or_p50", "best_case_or_p90", "target"])

    def test_time_to_win_heading_rounds_like_its_table(self):
        # LLM judge (f50b brindlemoor): a won-only median of 70.5 days read 70 in the heading and 71 in the table
        folder = self.pipeline_copy(summary=lambda s: s["time_to_win"].update(won_only_median=70.5, median=74.5))
        spec, _, _ = self.preset("pipeline", folder)
        w = self.widget(spec, "time-to-win")
        self.assertIn("take 75 days or more", w["title"])
        self.assertIn("won deals alone say 71", w["title"])
        with open(os.path.join(self.dir, "pipeline", w["data"]), encoding="utf-8") as fh:
            days = {r["measure"]: r["days"] for r in csv.DictReader(fh)}
        self.assertEqual(bd.fmt.format_value(float(days["Won only, median"]), w["format"]), "71")

    def test_win_rate_and_losses_state_their_windows(self):
        # LLM judge (f50b lindqvarr): the win-rate tile said 536 closed deals and the losses chart 1,085 lost
        # deals, with no window on either
        folder = self.pipeline_copy(losses=[["all", "all", "Price", "", 30, 300000, "30 of 50"],
                                            ["all", "all", "Timing", "", 20, 100000, "20 of 50"]])
        s = load(os.path.join(folder, "pipeline_summary.json"))
        spec, _, html = self.preset("pipeline", folder)
        kpi = next(w for w in spec["widgets"] if w["type"] == "kpi" and w.get("where") == {"metric": "win_rate"})
        n, (a, b) = s["history"]["closed_in_window"], (s["history"]["window"][0], s["history"]["window"][-1])
        self.assertEqual(kpi["period"], f"{n} deals closed {a} to {b}")
        losses = self.widget(spec, "losses-by-reason")
        self.assertIn(f"every deal lost up to {s['as_of']}, whatever its close date", losses["subtitle"])
        self.assertIn(f"the win rate counts only deals closed {a} to {b}", losses["subtitle"])

    def test_fiscal_quarters_are_named_fiscal(self):
        # lindqvarr's fiscal year starts in July: "2026-Q2 to 2027-Q1" ends before its as-of of 2026-11-30 only
        # when read as fiscal quarters
        def fiscal(s):
            s["fiscal_year_start_month"] = 7
        spec, _, _ = self.preset("pipeline", self.pipeline_copy(summary=fiscal))
        kpi = next(w for w in spec["widgets"] if w["type"] == "kpi" and w.get("where") == {"metric": "win_rate"})
        self.assertRegex(kpi["period"], r"^\d+ deals closed in fiscal \d{4}-Q\d to \d{4}-Q\d$")


@unittest.skipUnless(have("deal_desk"), "deal desk example missing")
class DealDesk(Base):
    def test_builds_with_the_brief_widgets(self):
        spec, _, html = self.preset("deal_desk")
        self.common(spec, html)
        self.assertIn("37 of 110", spec["takeaways"][0])
        self.assertIn("Startups", spec["takeaways"][1])
        wf = self.widget(spec, "leakage-waterfall")
        self.assertEqual(wf["type"], "waterfall")
        # review P1-1: one basis. Exception amounts span contract terms, so they are not subtracted from annual value
        import csv
        with open(os.path.join(self.dir, "deal_desk", wf["data"]), encoding="utf-8") as fh:
            steps = [r["step"] for r in csv.DictReader(fh)]
        self.assertEqual(steps, ["List price", "Discounts", "Net booked"])
        self.assertIn("annual", wf["y_label"].lower())
        self.assertIn("billing term", wf["note"])
        self.widget(spec, "discount-bands")
        self.widget(spec, "discount-by-segment")
        self.widget(spec, "approval-gaps")
        self.widget(spec, "billing-exceptions")

    def test_approval_violations_match_the_skill_count(self):
        out = os.path.join(self.dir, "dd")
        presets.write_preset(os.path.join(EXAMPLES, FOLDERS["deal_desk"]), out)
        import csv
        with open(os.path.join(out, "data", "approval_violations.csv"), encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 37)  # rule_counts.under_approved 32 + nonstandard_unapproved 5 in deal_desk_summary.json

    def test_unrecognised_approver_is_listed_apart_not_as_under_approved(self):
        # consistency check B1: revops-deal-desk raises approver_unrecognised (not under_approved) for a recorded
        # title missing from approver_rank; the dashboard ranked it 0 and counted it as a violation
        src = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["deal_desk"]), src)
        p = os.path.join(src, "deal_checks.csv")
        with open(p, newline="", encoding="utf-8") as fh:
            rd = csv.DictReader(fh)
            cols, rows = rd.fieldnames, list(rd)
        hit = next(r for r in rows if r["deal_id"] == "D0096")   # VP Sales needed, Manager recorded
        hit["recorded_approver"] = "Deal Desk Lead"
        hit["issues"] = "approver not recognised: add it to approver_rank (recorded 'Deal Desk Lead', needed VP Sales)"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, cols)
            w.writeheader()
            w.writerows(rows)
        s = load(os.path.join(src, "deal_desk_summary.json"))
        s["rule_counts"]["under_approved"] -= 1
        s["rule_counts"]["approver_unrecognised"] += 1
        save(os.path.join(src, "deal_desk_summary.json"), s)
        spec, _, _ = self.preset("deal_desk", src)
        with open(os.path.join(self.dir, "deal_desk", "data", "approval_violations.csv"), encoding="utf-8") as fh:
            ids = [r["deal_id"] for r in csv.DictReader(fh)]
        self.assertEqual(len(ids), 36)
        self.assertNotIn("D0096", ids)
        table = self.widget(spec, "approvals-below")
        self.assertIn("(31 on discount, 5 on non-standard terms)", table["title"])   # the split adds up again
        self.assertIn("1 more recorded an approver the policy doesn't list", spec["takeaways"][0])

    def test_risk_sentence_counts_discount_or_terms(self):
        # consistency check B2: 37 = 32 on discount + 5 on non-standard terms, so the sentence names both
        spec, _, _ = self.preset("deal_desk")
        risk = next(x for x in spec["sections"] if x["id"] == "risk")["claim"]
        self.assertIn("37 won deals were signed below the approver their discount or terms needed "
                      "(32 on discount, 5 on non-standard terms)", risk)
        self.assertNotIn("their discount needed", risk)

    def test_missing_reconciliation_is_not_assessed(self):
        src = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["deal_desk"]), src)
        os.remove(os.path.join(src, "reconciliation_exceptions.csv"))
        with open(os.path.join(src, "deal_desk_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        s["reconciliation"] = None
        with open(os.path.join(src, "deal_desk_summary.json"), "w", encoding="utf-8") as fh:
            json.dump(s, fh)
        spec, _, html = self.preset("deal_desk", src)
        na = self.widget(spec, "not assessed")
        self.assertIn("reconciliation", na["text"].lower())
        self.assertFalse([w for w in spec["widgets"] if w["type"] == "waterfall"])
        self.assertEqual(len(spec["takeaways"]), 3)


@unittest.skipUnless(have("territories"), "territories example missing")
class Territories(Base):
    def test_builds_with_the_brief_widgets(self):
        spec, _, html = self.preset("territories")
        self.common(spec, html)
        sc = self.widget(spec, "potential-vs-peer")
        self.assertEqual(sc["y"], "potential_vs_peer_mean")
        self.assertEqual(sc["band"], [-15, 15])  # the skill's band_pct
        self.widget(spec, "before-after")
        self.widget(spec, "segment-separation")
        self.assertIn({"column": "peer_group", "label": "Peer group"}, spec["filters"])


@unittest.skipUnless(have("deal_journeys"), "deal journeys example missing")
class DealJourneys(Base):
    def test_builds_with_the_timeline_and_the_charts(self):
        spec, _, html = self.preset("deal_journeys")
        self.common(spec, html)
        j = self.widget(spec, "journey")
        self.assertEqual(j["type"], "journey")
        self.assertEqual(j["time"], "timestamp")
        self.assertEqual(j["milestones"], "data/timeline_milestones.csv")
        summary = load(os.path.join(EXAMPLES, "deal-journeys", "deal_journeys_summary.json"))
        self.assertEqual(j["default_account"], summary["timelines"]["drawn"][0]["account"])
        self.assertLess(j["channels"].index("Email"), j["channels"].index("Deal update"))
        for wid in ("milestones-reached", "touchpoints-by-lane", "conversion", "engagement", "stalled"):
            self.widget(spec, wid)
        self.assertIn("became customers", spec["takeaways"][0])

    def test_win_rate_kpi_states_its_window(self):
        # consistency check D5: the tile said "N won of M" and no window; wiki metrics/opportunity-win-rate.md
        # has no standard definition, so every report says which window it uses
        summary = load(os.path.join(EXAMPLES, "deal-journeys", "deal_journeys_summary.json"))
        spec, _, _ = self.preset("deal_journeys")
        kpi = next(w for w in spec["widgets"] if w["type"] == "kpi" and w["title"].startswith("Win rate"))
        cw = summary["closed_window"]
        self.assertIn(f"closed {cw['from']} to {cw['to']}", kpi["period"])
        self.assertIn("4 full quarters before", kpi["period"])
        self.assertRegex(kpi["period"], r"^\d+ won of \d+, ")

    def test_win_rate_kpi_without_a_window_keeps_the_count(self):
        src = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(EXAMPLES, "deal-journeys"), src)
        s = load(os.path.join(src, "deal_journeys_summary.json"))
        s.pop("closed_window", None)
        save(os.path.join(src, "deal_journeys_summary.json"), s)
        spec, _, _ = self.preset("deal_journeys", src)
        kpi = next(w for w in spec["widgets"] if w["type"] == "kpi" and w["title"].startswith("Win rate"))
        self.assertRegex(kpi["period"], r"^\d+ won of \d+$")

    def test_journey_card_keeps_the_page_light(self):
        spec, _, _ = self.preset("deal_journeys")
        out = os.path.join(self.dir, "deal_journeys", "data", "timeline_touchpoints.csv")
        with open(out, encoding="utf-8") as fh:
            accounts = {line.split(",")[0] for line in list(fh)[1:]}
        self.assertLessEqual(len(accounts), presets.JOURNEY_MAX_ACCOUNTS)
        self.assertIn("richest", self.widget(spec, "journey")["subtitle"])

    def test_journey_card_reads_the_per_deal_file(self):
        if not os.path.isfile(os.path.join(EXAMPLES, "deal-journeys", "timeline_deals.csv")):
            self.skipTest("deal journeys example has no timeline_deals.csv")
        spec, _, _ = self.preset("deal_journeys")
        self.assertEqual(self.widget(spec, "journey")["deals"], "data/timeline_deals.csv")
        data = os.path.join(self.dir, "deal_journeys", "data")
        with open(os.path.join(data, "timeline_touchpoints.csv"), encoding="utf-8") as fh:
            kept = {r["account"] for r in csv.DictReader(fh)}
        with open(os.path.join(data, "timeline_deals.csv"), encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertTrue(rows)
        self.assertLessEqual({r["account"] for r in rows}, kept)   # trimmed with the touchpoints
        # the built page carries the per-deal gap for a milestone whose gap spans two deals
        _, _, html = self.preset("deal_journeys")
        exp = next(r for r in rows if r["account"] == "ACC-Story-Halvard" and r["type"] == "Expansion")
        self.assertIn(f"{exp['opportunity_id']} took {exp['days_created_to_close']} days from its opening", html)


@unittest.skipUnless(have("icp"), "ICP example missing")
class Icp(Base):
    def test_builds_with_the_brief_widgets(self):
        spec, _, html = self.preset("icp")
        self.common(spec, html)
        self.widget(spec, "prospect-tiers")
        iv = self.widget(spec, "attribute-iv")
        self.assertEqual(iv["y"], "iv")
        enr = self.widget(spec, "enrichment-gap")
        self.assertIn("Tier 1", spec["takeaways"][0])
        # review P0-2: "moves the most scores" is the skill's own top priority, not the lowest coverage
        with open(os.path.join(EXAMPLES, FOLDERS["icp"], "icp_model.json"), encoding="utf-8") as fh:
            top = max(json.load(fh)["enrichment"], key=lambda e: e["priority"])
        self.assertTrue(enr["so_what"].startswith(presets.label(top["attribute"])), enr["so_what"])

    def icp_with_enrichment(self, name, rows):
        folder = os.path.join(self.dir, name)
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["icp"]), folder)
        path = os.path.join(folder, "icp_model.json")
        with open(path, encoding="utf-8") as fh:
            model = json.load(fh)
        model["enrichment"] = [{"attribute": a, "prospect_coverage": cov, "priority": p, "where_to_get_it": "a data provider"} for a, cov, p in rows]
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(model, fh)
        return self.preset("icp", folder)[0]

    def test_full_coverage_is_not_called_a_gap(self):
        spec = self.icp_with_enrichment("icp-full", [("employees", 1.0, 0.0), ("industry", 1.0, 0.0)])
        w = self.widget(spec, "enrichment-gap")
        self.assertIn("no enrichment needed", w["title"])
        self.assertNotIn("first", w["title"] + w["subtitle"] + w["so_what"])
        self.assertNotIn("100%", " ".join(spec["takeaways"]))

    def test_a_real_gap_is_still_named(self):
        spec = self.icp_with_enrichment("icp-gap", [("employees", 0.4, 0.2), ("industry", 1.0, 0.0)])
        w = self.widget(spec, "enrichment-gap")
        self.assertIn("known for only 40% of prospects: fill it first", w["title"])

    def test_empty_engagement_is_not_assessed(self):
        spec, _, _ = self.preset("icp")
        na = self.widget(spec, "not assessed")
        self.assertIn("engagement", na["text"])
        self.assertFalse([w for w in spec["widgets"] if w["type"] == "scatter"])


@unittest.skipUnless(have("data_audit"), "data audit example missing")
class DataAudit(Base):
    def test_builds_with_the_brief_widgets(self):
        spec, _, html = self.preset("data_audit")
        self.common(spec, html)
        self.widget(spec, "dimension-scores")
        self.widget(spec, "top-issues")
        self.widget(spec, "duplicate-groups")
        self.assertIn("797 of 917", spec["takeaways"][0])   # data-audit example as regenerated by its own fixes
        # review P1-2: usage is scored per field; it is named with its base, not silently skipped
        with open(os.path.join(EXAMPLES, FOLDERS["data_audit"], "audit_summary.json"), encoding="utf-8") as fh:
            us = json.load(fh)["scores"]["usage"]
        dim = self.widget(spec, "dimension-scores")
        self.assertIn("record-level", dim["so_what"])
        self.assertIn(f"{us['records']} fields", dim["so_what"])
        issues = self.widget(spec, "top-issues")
        self.assertIn("stage design", issues["note"])

    def test_a_score_with_a_failing_record_never_reads_100(self):
        # the brief's rule for the audit report, kept on the dashboard: the summary's 3-decimal score of 1.0 for
        # 1 failing record of 5,000 drew 100.0% next to "Failing: 1"; shares now come from the counts
        folder = os.path.join(self.dir, "da")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["data_audit"]), folder)
        path = os.path.join(folder, "audit_summary.json")
        s = load(path)
        s["scores"]["dimensions"]["uniqueness"].update(score=1.0, records=5000, failing=1)
        s["scores"]["dimensions"]["validity"].update(score=0.995, records=1336, failing=7)
        s["scores"]["overall"].update(score=1.0, records=5000, clean=4999)
        save(path, s)
        spec, _, _ = self.preset("data_audit", folder)
        with open(os.path.join(self.dir, "data_audit", self.widget(spec, "dimension-scores")["data"]),
                  encoding="utf-8") as fh:
            pct = {r["dimension"]: r["score_pct"] for r in csv.DictReader(fh)}
        self.assertEqual(pct["Uniqueness"], "99.9")
        self.assertEqual(pct["Validity"], "99.5")       # 1329 / 1336 = 99.48%, rounded once
        with open(os.path.join(self.dir, "data_audit", "data", "kpis.csv"), encoding="utf-8") as fh:
            kpi = {r["metric"]: r["value"] for r in csv.DictReader(fh)}
        self.assertEqual(kpi["overall"], "99.9")
        self.assertIn("4999 of 5000 records (99.9%) pass every check", spec["takeaways"][0])

    def test_unscored_dimension_is_not_assessed(self):
        spec, _, _ = self.preset("data_audit")
        na = self.widget(spec, "not assessed")
        self.assertIn("accuracy", na["text"].lower())


class Readability(Base):
    """Labels read as words, tables stay narrow, and status colour isn't used for direction."""

    def x_values(self, spec, out, w):
        import csv
        with open(os.path.join(out, w["data"]), encoding="utf-8") as fh:
            return [r[w["x"]] for r in csv.DictReader(fh)]

    def test_no_raw_field_names_in_bar_labels_or_table_headers(self):
        for kind in FOLDERS:
            if not have(kind):
                continue
            spec, _, html = self.preset(kind)
            out = os.path.join(self.dir, kind)
            for w in spec["widgets"]:
                if w["type"] in ("hbar", "column", "grouped_bar") and w.get("data"):
                    for v in self.x_values(spec, out, w):
                        self.assertNotIn("_", v, f"{kind} / {w['title']}: {v}")
                        self.assertFalse(v.startswith("tech:"), f"{kind} / {w['title']}: {v}")
                if w["type"] == "table":
                    self.assertLessEqual(len(w.get("columns") or []), 7, f"{kind} / {w['title']}")
                    self.assertTrue(w.get("columns"), f"{kind} / {w['title']} should pick its columns")

    def test_icp_attribute_labels(self):
        spec, _, _ = self.preset("icp")
        out = os.path.join(self.dir, "icp")
        names = self.x_values(spec, out, self.widget(spec, "attribute-iv"))
        self.assertIn("Uses Stripe", names)
        self.assertIn("Employees", names)
        self.assertIn("NAICS 3", names)

    def test_segment_detail_names_read_as_words(self):
        spec, _, _ = self.preset("territories")
        w = self.widget(spec, "segment-detail")
        import csv
        with open(os.path.join(self.dir, "territories", w["data"]), encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            self.assertNotIn("_", r["dimension"])
            self.assertEqual(r["scope"][:1], r["scope"][:1].upper())
        self.assertIn("Size band", [r["dimension"] for r in rows])

    def test_data_audit_issue_table_matches_the_dimension_filter(self):
        import csv
        spec, _, _ = self.preset("data_audit")
        out = os.path.join(self.dir, "data_audit")
        def read(w):
            with open(os.path.join(out, w["data"]), encoding="utf-8") as fh:
                return list(csv.DictReader(fh))
        dims = {r["dimension"] for r in read(self.widget(spec, "dimension-scores"))}
        rows = read(self.widget(spec, "issues"))
        self.assertTrue(rows)
        self.assertTrue(dims & {r["dimension"] for r in rows})
        for r in rows:
            same = [d for d in dims if d.lower() == r["dimension"].lower()]
            self.assertIn(same, ([], [r["dimension"]]), "filter value spelt differently across widgets")
            self.assertNotIn("_", r["check"])
        self.assertNotIn("pct", self.widget(spec, "dimension-scores").get("y_label", "pct"))
        for r in read(self.widget(spec, "merges")):
            self.assertEqual(r["object"][:1], r["object"][:1].upper())

    def test_data_audit_issue_labels(self):
        spec, _, _ = self.preset("data_audit")
        names = self.x_values(spec, os.path.join(self.dir, "data_audit"), self.widget(spec, "top-issues"))
        self.assertIn("Lost without reason", names)

    def test_quarter_to_date_bookings_are_paced_not_a_miss(self):
        spec, _, html = self.preset("pipeline")
        c = [w for w in spec["widgets"] if w["type"] == "kpi" and "so far" in w["title"]][0]
        self.assertAlmostEqual(c["elapsed"], 61 / 92, places=3)  # 2026-11-30 is day 61 of Q4's 92
        self.assertEqual(c["period_label"], "quarter")
        self.assertIn("66% of quarter gone, 41% of target", html)
        self.assertFalse([w for w in spec["widgets"] if w["type"] == "counter"], "the tile replaces the counter")

    def test_direction_charts_name_their_reference(self):
        spec, _, _ = self.preset("territories")
        sc = self.widget(spec, "potential-vs-peer")
        self.assertEqual(sc["diverging_labels"], ["Below peer mean", "Above peer mean"])
        ba = self.widget(spec, "before-after")
        self.assertEqual(ba["band"], [-15, 15])
        spec, _, _ = self.preset("pipeline")
        bias = self.widget(spec, "rep-bias")
        self.assertEqual(bias["diverging_labels"], ["Called under actual", "Called over actual"])

    def test_source_share_states_its_denominator(self):
        spec, _, _ = self.preset("pipeline")
        src = self.widget(spec, "by-source")
        self.assertIn("closing in", src["title"])
        self.assertIn("2026-Q4", src["so_what"])
        self.assertIn("of all open pipeline", src["so_what"])


KPI_BRIEF = {  # the brief's tiles for each preset, as title fragments
    "pipeline": ("bookings", "coverage", "win rate", "forecast", "slipped"),
    "deal_desk": ("average discount", "right level", "leakage", "reason"),
    "territories": ("inside", "spread", "capacity", "unowned"),
    "icp": ("tier 1-2 share", "enrichment", "back-test", "best customers"),
    "data_audit": ("overall", "pipeline-weighted", "duplicate", "past close", "without a reason"),
}


class KpiRows(Base):
    """Every preset opens with a row of 4-6 tiles, each tied to the chart that explains it."""

    def tiles(self, spec):
        return [w for w in spec["widgets"] if w["type"] == "kpi"]

    def test_every_preset_opens_with_its_tiles(self):
        for kind, wanted in KPI_BRIEF.items():
            if not have(kind):
                continue
            with self.subTest(kind=kind):
                spec, _, html = self.preset(kind)
                tiles = self.tiles(spec)
                self.assertTrue(4 <= len(tiles) <= 6, len(tiles))
                self.assertEqual(spec["widgets"][:len(tiles)], tiles, "tiles come first, so they flow to row 0")
                self.assertEqual(sum(t["position"]["sizeX"] for t in tiles), 12)
                for frag, t in zip(wanted, tiles):
                    self.assertIn(frag, t["title"].lower())
                secs = {x["id"] for x in spec["sections"]}
                for t in tiles:
                    if t.get("explains"):
                        self.assertIn(t["explains"], secs, "a tile links to the section that explains it")
                        self.assertIn(f'href="#{t["explains"]}"', html)
                page = bd.prepare_page(spec, os.path.join(self.dir, kind))
                self.assertTrue(all(m["pos"]["row"] == 0 for m in page["widgets"][:len(tiles)]))
                for m in page["widgets"][:len(tiles)]:
                    o = m["opts"]
                    if o["target"] is not None or o.get("target_range"):
                        self.assertRegex(o.get("target_source") or "", r"^\[[a-z -]+\]", m["title"])

    def opts(self, spec, kind, frag):
        page = bd.prepare_page(spec, os.path.join(self.dir, kind))
        return [m for m in page["widgets"] if m["type"] == "kpi" and frag in m["title"].lower()][0]["opts"]

    @unittest.skipUnless(have("pipeline"), "pipeline example missing")
    def test_pipeline_numbers(self):
        s = load(os.path.join(EXAMPLES, FOLDERS["pipeline"], "pipeline_summary.json"))
        spec, _, html = self.preset("pipeline")
        b = self.opts(spec, "pipeline", "bookings")
        self.assertEqual((b["value"], b["target"]), (s["coverage"]["current"]["won"], s["coverage"]["current"]["target"]))
        self.assertIn("No pacing chart", b["detail"])  # no closed-won dates here: say why, with no file or flag names
        self.assertNotIn("--", b["detail"])
        cov = self.opts(spec, "pipeline", "coverage")  # 2026-Q4 is past week 3, so the tile judges 2027-Q1
        self.assertEqual(cov["period"], "2027-Q1")
        self.assertAlmostEqual(cov["value"], s["coverage"]["next"]["total"], places=2)
        self.assertAlmostEqual(cov["target"], s["coverage"]["target_coverage"], places=2)
        f = self.opts(spec, "pipeline", "forecast")
        self.assertAlmostEqual(f["value"], s["forecast"]["current"]["point"], places=0)
        self.assertIn("Commit $4.3m", f["detail"])
        sl = self.opts(spec, "pipeline", "slipped")
        self.assertEqual((sl["value"], sl["target"]), (s["slippage"]["out_of_quarter"], 0))
        self.assertTrue(sl["target_source"].startswith("[pack default]"))

    @unittest.skipUnless(have("pipeline"), "pipeline example missing")
    def test_pipeline_pacing_from_source_data(self):
        src = os.path.join(PACK, "sample-data")
        out = os.path.join(self.dir, "pp")
        spec_path, _ = presets.write_preset(os.path.join(EXAMPLES, FOLDERS["pipeline"]), out, source_data=src)
        spec = load(spec_path)
        pace = [w for w in spec["widgets"] if w["type"] == "pacing"]
        self.assertEqual(len(pace), 1)
        self.assertNotIn(src, json.dumps(spec))  # basenames only
        page = bd.prepare_page(spec, out)
        m = [x for x in page["widgets"] if x["type"] == "pacing"][0]
        s = load(os.path.join(EXAMPLES, FOLDERS["pipeline"], "pipeline_summary.json"))
        self.assertAlmostEqual(m["opts"]["actual_now"], s["coverage"]["current"]["won"], places=0)
        self.assertEqual(m["opts"]["period"], "2026-Q4")
        labels = {r["label"] for r in m["opts"]["refs"]}
        self.assertTrue({"Commit", "Base", "Best case", "Target"} <= labels, labels)
        b = [w for w in spec["widgets"] if w["type"] == "kpi" and "bookings" in w["title"].lower()][0]
        self.assertEqual(b["explains"], "where")
        where = [x for x in spec["sections"] if x["id"] == "where"][0]
        self.assertEqual(where["widgets"][0], pace[0]["id"])
        self.assertNotIn("detail", b)
        bd.build(spec_path, out)

    @unittest.skipUnless(have("pipeline"), "pipeline example missing")
    def test_source_data_flag(self):
        src = os.path.join(PACK, "sample-data")
        out = os.path.join(self.dir, "cli")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--from-skill", os.path.join(EXAMPLES, FOLDERS["pipeline"]), "--source-data", src, "--out", out])
        self.assertEqual(code, 0, buf.getvalue())
        with open(os.path.join(out, "dashboard.html"), encoding="utf-8") as fh:
            html = fh.read()
        self.assertIn("bookings against the usual pace", html)
        self.assertNotIn(src, html)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--from-skill", os.path.join(EXAMPLES, FOLDERS["pipeline"]), "--source-data",
                            os.path.join(self.dir, "nope"), "--out", out])
        self.assertEqual(code, 1)
        self.assertIn("--source-data", json.loads(buf.getvalue())["error"])

    @unittest.skipUnless(have("pipeline"), "pipeline example missing")
    def test_unreadable_close_dates_are_left_out_not_fatal(self):
        src = os.path.join(self.dir, "srcdata")
        os.makedirs(src)
        with open(os.path.join(src, "pipeline_opportunities.csv"), "w", encoding="utf-8") as fh:
            fh.write("status,close_date,amount\nwon,2026-10-05,1000\nwon,someday,500\nwon,15/11/2026,700\nlost,2026-10-06,9\n")
        out = os.path.join(self.dir, "bad")
        spec_path, _ = presets.write_preset(os.path.join(EXAMPLES, FOLDERS["pipeline"]), out, source_data=src)
        pace = [w for w in load(spec_path)["widgets"] if w["type"] == "pacing"][0]
        self.assertIn("2 won deals with no readable close date", pace["note"])  # "someday" and a day-first date
        bd.build(spec_path, out)

    @unittest.skipUnless(have("deal_desk"), "deal desk example missing")
    def test_deal_desk_numbers(self):
        spec, _, _ = self.preset("deal_desk")
        ok = self.opts(spec, "deal_desk", "right level")
        self.assertAlmostEqual(ok["value"], (110 - 37) / 110 * 100, places=1)   # same 37 as the approvals table
        self.assertEqual(ok["target"], 100)
        avg = self.opts(spec, "deal_desk", "average discount")
        self.assertEqual((avg["value"], avg["target"]), (14.4, 10))

    @unittest.skipUnless(have("icp"), "icp example missing")
    def test_icp_range_and_pass_fail(self):
        spec, _, html = self.preset("icp")
        share = self.opts(spec, "icp", "tier 1-2 share")
        self.assertEqual(share["target_range"], [15, 35])
        self.assertAlmostEqual(share["value"], (31 + 26) / 200 * 100)
        self.assertIn(">Passed<", html)

    @unittest.skipUnless(have("data_audit"), "data audit example missing")
    def test_missing_input_is_a_not_assessed_tile(self):
        src = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["data_audit"]), src)
        p = os.path.join(src, "audit_summary.json")
        s = load(p)
        s["merge_groups"] = None
        s["issue_counts"].pop("duplicate_account")
        save(p, s)
        spec, _, html = self.preset("data_audit", src)
        d = self.opts(spec, "data_audit", "duplicate")
        self.assertIsNone(d["value"])
        self.assertIn("Not assessed", html)


import re  # noqa: E402
import story  # noqa: E402

RAW = re.compile(r"_|\w:\w")


class Story(Base):
    """Each preset reads as one story: a question, at most 5 tiles, 2-4 sections whose claims carry a number,
    finding titles, and nothing beyond the budget outside More detail."""

    def presets_built(self):
        for kind in FOLDERS:
            if have(kind):
                spec, _, html = self.preset(kind)
                yield kind, spec, html
        # a deal-desk run in four currencies: one chart per currency must still follow the story rules
        spec, _, html = self.preset("deal_desk", os.path.join(HERE, "fixtures", "deal_desk_currencies"))
        yield "deal_desk", spec, html

    def test_budget_and_sections(self):
        for kind, spec, html in self.presets_built():
            with self.subTest(kind=kind):
                b = story.budget(spec)
                self.assertLessEqual(b["kpi"], story.BUDGET["kpi"])
                self.assertLessEqual(b["charts"], story.BUDGET["charts"])
                self.assertLessEqual(b["tables"], story.BUDGET["tables"])
                main = [x for x in spec["sections"] if not x.get("more")]
                self.assertTrue(2 <= len(main) <= 4, len(main))
                owners = {}
                for sec in spec["sections"]:
                    self.assertRegex(sec["claim"], r"\d", sec["id"])
                    for x in sec["widgets"]:
                        self.assertNotIn(x, owners)
                        owners[x] = sec["id"]
                for w in spec["widgets"]:
                    if w["type"] != "kpi":
                        self.assertIn(w["id"], owners, w["title"])
                last = main[-1]
                self.assertEqual([w["type"] for w in spec["widgets"] if w.get("id") in last["widgets"]], ["table"],
                                 "the story ends with one action table")
                self.assertTrue(spec.get("subtitle", "").endswith("?"), "the header asks the page's question")
                page = bd.prepare_page(spec, os.path.join(self.dir, kind))
                act = [m for m in page["widgets"] if m["id"] in last["widgets"]][0]
                # one short list: the closing table shows ACTION_ROWS rows (moves to approve may run to 12)
                self.assertLessEqual(len(act["data"]["rows"]), max(presets.ACTION_ROWS, 12), kind)

    def test_titles_are_findings_in_plain_words(self):
        for kind, spec, html in self.presets_built():
            for w in spec["widgets"]:
                if w["type"] in ("kpi", "text"):
                    continue
                with self.subTest(kind=kind, widget=w["id"]):
                    self.assertRegex(w["title"], r"\d", "a title states a finding with a number")
                    for k in ("title", "subtitle", "x_label", "y_label"):
                        self.assertIsNone(RAW.search(w.get(k) or ""), f"{k}: {w.get(k)}")
                    for col in w.get("columns") or []:
                        if isinstance(col, dict) and col.get("label"):
                            self.assertIsNone(RAW.search(col["label"]))
            for t in spec["takeaways"]:
                self.assertRegex(t, r"\d")
            page = bd.prepare_page(spec, os.path.join(self.dir, kind))
            for m in page["widgets"]:
                for col in m.get("table") or []:
                    self.assertIsNone(RAW.search(col.get("label") or ""), f"{kind} / {m['title']}: {col}")

    def test_one_question_per_chart(self):
        for kind, spec, html in self.presets_built():
            seen = set()
            for w in spec["widgets"]:
                if w["type"] in ("kpi", "text"):
                    continue
                key = (w["type"], w.get("data"), w.get("x"), w.get("y"), w.get("value"), w.get("step"))
                self.assertNotIn(key, seen, f"{kind}: {w['title']}")
                seen.add(key)

    def test_no_sentence_said_twice(self):
        for kind, spec, html in self.presets_built():
            said = {}
            texts = [("takeaway", t) for t in spec["takeaways"]] + [("claim", x["claim"]) for x in spec["sections"]]
            for w in spec["widgets"]:
                texts += [("title", w["title"])] + ([("so_what", w["so_what"])] if w.get("so_what") else [])
            for where, t in texts:
                for sent in re.split(r"(?<=[.;])\s+", t):
                    sent = sent.strip(" .;").lower()
                    if len(sent) < 25:
                        continue
                    self.assertNotIn(sent, said, f"{kind}: '{sent}' in {where} and {said.get(sent)}")
                    said[sent] = where

    def test_section_highlight_is_shared_by_its_charts(self):
        for kind, spec, html in self.presets_built():
            page = bd.prepare_page(spec, os.path.join(self.dir, kind))
            by = {m["id"]: m for m in page["widgets"]}
            for sec in spec["sections"]:
                for ent in sec.get("highlight") or []:
                    for x in sec["widgets"]:
                        m = by[x]
                        if m["type"] in ("hbar", "column") and ent in [r[0] for r in m["data"]["rows"]]:
                            self.assertIn(ent, m["opts"]["highlight"], f"{kind}/{x}")


class Detection(Base):
    def test_unknown_folder_is_a_json_error(self):
        empty = os.path.join(self.dir, "empty")
        os.makedirs(empty)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--from-skill", empty, "--out", os.path.join(self.dir, "o")])
        self.assertEqual(code, 1)
        err = json.loads(buf.getvalue())
        self.assertIn("pipeline_summary.json", err["error"])

    def test_broken_summary_is_a_json_error(self):
        src = os.path.join(self.dir, "bad")
        os.makedirs(src)
        with open(os.path.join(src, "audit_summary.json"), "w", encoding="utf-8") as fh:
            fh.write("{not json")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bd.main(["--from-skill", src, "--out", os.path.join(self.dir, "o")])
        self.assertEqual(code, 1)
        self.assertIn("audit_summary.json", json.loads(buf.getvalue())["error"])


if __name__ == "__main__":
    unittest.main()
