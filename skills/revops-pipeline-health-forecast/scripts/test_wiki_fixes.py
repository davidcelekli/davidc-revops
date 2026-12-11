#!/usr/bin/env python3
"""Regression tests for the fixes taken from the RevOps wiki (sources in references/sources.md).
Run: python3 -m unittest test_wiki_fixes.py (from this folder)."""

import csv
import os
import tempfile
import unittest

from test_pipeline_forecast import m, opp, run_case


class Exclusions(unittest.TestCase):
    """Duplicate, junk and Unqualified/Disqualified records are exclusions, not losses (GitLab's stage design)."""

    def test_status_words(self):
        for st in ("Duplicate", "Unqualified", "Disqualified", "Junk"):
            self.assertEqual(m.norm_status(st, "", "")[0], "excluded", st)
            self.assertEqual(m.norm_status("", st, "")[0], "excluded", st)
        # a closed-lost deal whose reason says it was a duplicate was never a deal
        self.assertEqual(m.norm_status("Closed Lost", "Closed Lost", "Duplicate")[0], "excluded")
        self.assertEqual(m.norm_status("Closed Lost", "Closed Lost", "Unqualified - no budget")[0], "lost")
        self.assertEqual(m.norm_status("Closed Won", "", "Duplicate")[0], "won")
        self.assertEqual(m.norm_status("", "Dead", "")[0], "lost")
        self.assertTrue(m.is_exit_stage("Duplicate"))

    def test_duplicate_is_not_open_pipeline_and_not_a_loss(self):
        deals = [opp("A", 1000, "Duplicate", "2026-10-01", "2026-12-01"),   # a future close date: still not a deal
                 opp("B", 500, "Negotiation", "2026-10-01", "2026-12-10"),
                 opp("W", 400, "Closed Won", "2026-04-01", "2026-08-01", status="won"),
                 opp("L", 400, "Closed Lost", "2026-04-01", "2026-08-02", status="lost"),
                 opp("U", 400, "Unqualified", "2026-04-01", "2026-08-03", status="unqualified"),
                 opp("D", 400, "Closed Lost", "2026-04-01", "2026-08-04", status="lost", loss_reason="Duplicate"),
                 # a real loss whose reason mentions qualification: only never-a-deal words count in a reason
                 opp("Q", 400, "Closed Lost", "2026-04-01", "2026-08-05", status="lost",
                     loss_reason="Unqualified - no budget")]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals)
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["coverage"]["current"]["open_pipeline"], 500)
        self.assertEqual(s["win_rate"]["won"], 1)
        self.assertEqual(s["win_rate"]["lost"], 2)          # L and Q; U and D are not losses
        self.assertEqual(s["exclusions"]["excluded"], 3)
        self.assertIn("left out as not deals", report)
        self.assertEqual(s["exclusions"]["open_stage_values"], {"Negotiation": 1})

    def test_disqualified_after_acceptance_is_lost(self):
        """With acceptance_stage set, Unqualified/Disqualified after acceptance counts as lost and is reported;
        Duplicate never does."""
        deals, hist = [], []
        for i in range(20):
            deals.append(opp(f"L{i}", 100, "Disqualified", "2026-01-01", "2026-03-01", status="disqualified"))
            hist += [{"opportunity_id": f"L{i}", "stage": "Discovery", "entered_date": "2026-01-01"},
                     {"opportunity_id": f"L{i}", "stage": "Disqualified", "entered_date": "2026-02-01"}]
        for i in range(10):
            deals.append(opp(f"W{i}", 100, "Closed Won", "2026-01-01", "2026-03-01", status="won"))
            hist += [{"opportunity_id": f"W{i}", "stage": st, "entered_date": d}
                     for st, d in (("Discovery", "2026-01-01"), ("Demo", "2026-01-10"), ("Nego", "2026-01-20"))]
        deals.append(opp("DUP", 100, "Duplicate", "2026-01-01", "2026-03-01", status="duplicate"))
        hist.append({"opportunity_id": "DUP", "stage": "Discovery", "entered_date": "2026-01-01"})
        deals.append(opp("OPEN", 1000, "Nego", "2026-10-01", "2026-12-10", status="open"))
        for cfg, conv, lost in (({}, 10 / 10, 0), ({"acceptance_stage": "Discovery"}, 10 / 30, 20)):
            with tempfile.TemporaryDirectory() as tmp:
                extra = {"--stage-history": hist}
                args = ("--as-of", "2026-11-30")
                if cfg:
                    p = os.path.join(tmp, "cfg.json")
                    with open(p, "w") as fh:
                        fh.write(__import__("json").dumps(cfg))
                    args += ("--config", p)
                rc, s, report, out = run_case(tmp, deals, extra=extra, args=args)
                with open(os.path.join(tmp, "out", "stage_conversion.csv")) as fh:
                    rows = {r["stage"]: r for r in csv.DictReader(fh)}
            self.assertEqual(rc, 0, out)
            self.assertEqual(s["stage_order"]["stages"], ["Discovery", "Demo", "Nego"])
            self.assertAlmostEqual(float(rows["Discovery"]["conversion_to_next"]), conv, places=3)
            self.assertEqual(s["win_rate"]["lost"], lost, cfg)
            self.assertEqual(s["exclusions"]["after_acceptance_counted_lost"], lost)
            self.assertEqual(s["exclusions"]["excluded"], 21 - lost)

    def test_disqualified_after_as_of_was_open_then(self):
        deals = [opp("A", 1000, "Disqualified", "2026-10-01", "2026-11-20", status="disqualified"),
                 opp("B", 500, "Negotiation", "2026-10-01", "2026-12-10")]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, _, out = run_case(tmp, deals, args=("--as-of", "2026-11-10"))
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["coverage"]["current"]["open_pipeline"], 1500)


class EarlyCallAccuracy(unittest.TestCase):
    """Forecast accuracy is scored on the call standing at week 3 (accuracy_snapshot_day), not the latest call,
    which flatters it (Balderton founder's guide; wiki metrics/forecast-accuracy)."""

    def test_early_call_is_scored_and_latest_is_secondary(self):
        calls = [{"owner": "R1", "period": "2026-Q3", "call_date": c, "forecast": f}
                 for c, f in (("2026-07-03", 1500), ("2026-07-20", 1400), ("2026-08-10", 1300), ("2026-09-20", 1000))]
        deals = [opp("W", 1000, "Closed Won", "2026-01-01", "2026-08-10", status="won", owner="R1")]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals, extra={"--forecast-calls": calls})
        self.assertEqual(rc, 0, out)
        rep = s["accuracy"]["reps"][0]
        self.assertEqual(rep["bias"], 0.4)              # the 20 July call: the last one on or before day 21
        self.assertEqual(s["accuracy"]["basis"], "call standing on day 21 of the quarter")
        self.assertEqual(s["accuracy"]["latest_call"]["team_bias"], 0)
        self.assertIn("flatters accuracy", report)

    def test_rep_whose_first_call_is_late_and_undated_calls(self):
        calls = [{"owner": "R1", "period": "2026-Q3", "call_date": "2026-08-15", "forecast": 1200},
                 {"owner": "R1", "period": "2026-Q3", "call_date": "2026-09-25", "forecast": 1000},
                 {"owner": "R2", "period": "2026-Q3", "call_date": "", "forecast": 900}]
        deals = [opp("W", 1000, "Closed Won", "2026-01-01", "2026-08-10", status="won", owner="R1"),
                 opp("V", 1000, "Closed Won", "2026-01-01", "2026-08-10", status="won", owner="R2")]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals, extra={"--forecast-calls": calls})
        self.assertEqual(rc, 0, out)
        reps = {r["owner"]: r for r in s["accuracy"]["reps"]}
        self.assertEqual(reps["R1"]["bias"], 0.2)       # no call by day 21: the first call, counted as late
        self.assertEqual(s["accuracy"]["late_first_calls"], 1)
        self.assertEqual(s["accuracy"]["undated_calls"], 1)
        self.assertEqual(reps["R2"]["bias"], -0.1)

    def test_early_calls_selector(self):
        D = m.dt.date
        calls = [{"owner": "R1", "period": "2026-Q3", "call_date": D(2026, 7, 21), "forecast": 5},
                 {"owner": "R1", "period": "2026-Q3", "call_date": D(2026, 7, 22), "forecast": 7}]
        picked = m.early_calls(calls, m.DEFAULT_CONFIG, 1)
        self.assertEqual([c["forecast"] for c in picked], [5])


class CommitFromSnapshot(unittest.TestCase):
    """Commit conversion = commit at the week-3 snapshot -> closed won by quarter end; a pushed deal counts as a
    slip (Salesloft slip rate; wiki metrics/commit-slip-rate). Closed-only rates never see pushed deals."""

    def case(self):
        deals = [opp("W", 1000, "Closed Won", "2026-04-01", "2026-08-20", status="won", forecast_category="Commit"),
                 opp("L", 1000, "Closed Lost", "2026-04-01", "2026-08-25", status="lost", forecast_category="Commit"),
                 opp("P", 1000, "Closed Won", "2026-04-01", "2026-10-15", status="won", forecast_category="Commit"),
                 opp("B", 1000, "Closed Won", "2026-04-01", "2026-09-10", status="won", forecast_category="Best Case")]
        snaps = [{"snapshot_date": "2026-07-16", "opportunity_id": i, "amount": 1000, "stage": "Negotiation",
                  "status": "open", "forecast_category": c, "close_date": "2026-09-15"}
                 for i, c in (("W", "Commit"), ("L", "Commit"), ("P", "Commit"), ("B", "Best Case"))]
        return deals, snaps

    def test_three_commit_deals_won_lost_pushed_give_a_third(self):
        deals, snaps = self.case()
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals, extra={"--snapshots": snaps})
        self.assertEqual(rc, 0, out)
        c = s["category_rates"]["commit"]
        self.assertAlmostEqual(c["rate"], 1 / 3, places=4)
        self.assertEqual((c["won"], c["lost"], c["pushed"], c["n"]), (1, 1, 1, 3))
        self.assertAlmostEqual(c["value_rate"], 1 / 3, places=4)
        self.assertEqual(s["commit_quality"]["basis"], "snapshot")
        self.assertIn("pushed", s["commit_quality"]["source"])
        self.assertAlmostEqual(s["category_rates"]["best case"]["rate"], 1.0)
        self.assertIn("1 pushed", report)

    def test_thin_snapshot_rates_do_not_weight_the_forecast(self):
        # 3 commit deals at week 3 (under commit_min_n 20): the category forecast keeps the closed-deal rate
        deals, snaps = self.case()
        deals.append(opp("N", 1000, "Negotiation", "2026-10-01", "2026-12-20", forecast_category="Commit"))
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals, extra={"--snapshots": snaps})
        self.assertEqual(rc, 0, out)
        self.assertTrue(s["category_weight_basis"]["commit"].startswith("closed deals (under 20"))
        cw = next(r for r in s["forecast"]["current"]["rows"] if r["method"] == "category-weighted")
        # 1000 won to date + N 1000 x the closed-deal commit rate (W won, L lost: 50%); the week-3 third gives 1333
        self.assertAlmostEqual(cw["amount"], 1500.0)
        self.assertIn("too few to weight on", report)

    def test_without_snapshots_the_closed_only_rate_is_labelled(self):
        deals, _ = self.case()
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals)
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["commit_quality"]["basis"], "closed deals")
        self.assertIn("runs high", s["commit_quality"]["source"])


class DealType(unittest.TestCase):
    """New business, expansion and renewal are reported apart (wiki pipeline-management PIP-Q09; Ebsta: 19% vs
    45% win rates); the headline numbers say they are blended."""

    def deals(self, renewals):
        out = [opp(f"N{i}", 1000, "Closed Won" if i % 4 == 0 else "Closed Lost", "2026-02-01", "2026-06-01",
                   status="won" if i % 4 == 0 else "lost", type="New Business") for i in range(12)]
        out += [opp("NO", 1500, "Negotiation", "2026-10-01", "2026-12-10", type="New Business")]
        if renewals:
            out += [opp(f"R{i}", 1000, "Closed Won", "2026-02-01", "2026-06-01", status="won", type="Renewal")
                    for i in range(6)]
            out += [opp("RO", 9000, "Negotiation", "2026-10-01", "2026-12-15", type="Renewal")]
        return out

    def run_(self, renewals):
        targets = [{"period": "2026-Q4", "type": "New Business", "target": 1000},
                   {"period": "2026-Q4", "type": "Renewal", "target": 3000},
                   {"period": "2027-Q1", "target": 1000}]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, self.deals(renewals), targets=targets)
        self.assertEqual(rc, 0, out)
        return s, report

    def test_adding_renewals_leaves_new_business_unchanged(self):
        s0, _ = self.run_(False)
        s1, report = self.run_(True)
        nb0, nb1 = s0["by_type"]["types"]["New Business"], s1["by_type"]["types"]["New Business"]
        self.assertEqual(nb0["coverage"]["current"]["total"], nb1["coverage"]["current"]["total"])
        self.assertEqual(nb1["coverage"]["current"]["open_pipeline"], 1500)
        self.assertEqual(nb1["coverage"]["current"]["target"], 1000)
        self.assertAlmostEqual(nb1["win_rate"], 0.25)
        self.assertEqual(s1["by_type"]["types"]["Renewal"]["kind"], "renewal")
        self.assertNotEqual(s0["coverage"]["current"]["open_pipeline"], s1["coverage"]["current"]["open_pipeline"])
        self.assertTrue(s1["by_type"]["blended"])
        self.assertIn("blended across deal types", report)

    def test_no_type_column_says_blended(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, [opp("A", 100, "Demo", "2026-10-01", "2026-12-10")])
        self.assertEqual(rc, 0, out)
        self.assertIsNone(s["by_type"])
        self.assertIn("no deal type column", report)


class Pushes(unittest.TestCase):
    """Pushed = moved 30+ days, or into a later month or quarter (Gong, as the wiki reads it); a commit deal pushed
    twice or out of the quarter is its own risk (Revspire: no deal pushed more than twice without a manager review)."""

    def test_push_thresholds(self):
        D = m.dt.date
        self.assertFalse(m.slip(D(2026, 12, 1), D(2026, 12, 26), 1, m.DEFAULT_CONFIG, 1)["flagged"])   # 25 days, same month
        self.assertTrue(m.slip(D(2026, 10, 20), D(2026, 11, 5), 1, m.DEFAULT_CONFIG, 1)["flagged"])    # later month
        self.assertTrue(m.slip(D(2026, 10, 1), D(2026, 10, 31), 1, m.DEFAULT_CONFIG, 1)["flagged"])    # 30 days
        self.assertTrue(m.slip(D(2026, 10, 20), D(2026, 11, 5), 1, m.DEFAULT_CONFIG, 1)["later_month"])

    def test_commit_pushed_risk(self):
        deals = [opp("C2", 1000, "Negotiation", "2026-10-01", "2026-12-10", forecast_category="Commit",
                     original_close_date="2026-12-05", push_count=2),
                 opp("B2", 1000, "Negotiation", "2026-10-01", "2026-12-10", forecast_category="Best Case",
                     original_close_date="2026-12-05", push_count=2),
                 opp("C1", 1000, "Negotiation", "2026-10-01", "2026-12-10", forecast_category="Commit",
                     original_close_date="2026-12-05", push_count=1)]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals)
            with open(os.path.join(tmp, "out", "deal_risks.csv"), newline="") as fh:
                risks = {r["opportunity_id"]: r for r in csv.DictReader(fh)}
        self.assertEqual(rc, 0, out)
        self.assertIn("commit pushed 2 times", risks["C2"]["reasons"])
        self.assertNotIn("B2", {k for k, r in risks.items() if "commit pushed" in r["reasons"]})
        self.assertNotIn("commit pushed", risks.get("C1", {}).get("reasons", ""))


class UsageLens(unittest.TestCase):
    """Usage-based and hybrid deals: coverage and the forecast use the committed amount only; expected consumption
    is forecast as a range elsewhere (RevOps Impact, forecasting in a usage-based world)."""

    def test_committed_amount_only(self):
        deals = [opp("U", 10000, "Negotiation", "2026-10-01", "2026-12-10", pricing_model="Usage", committed_amount=4000),
                 opp("H", 5000, "Negotiation", "2026-10-01", "2026-12-11", pricing_model="Hybrid", committed_amount=3000),
                 opp("S", 2000, "Negotiation", "2026-10-01", "2026-12-12", pricing_model="Seat", committed_amount="")]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals)
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["coverage"]["current"]["open_pipeline"], 9000)
        u = s["usage"]
        self.assertEqual((u["usage_deals"], u["consumption_left_out"], u["missing_committed"]), (2, 8000, 0))
        self.assertIn("committed amount", report)

    def test_config_default_and_missing_commitment(self):
        deals = [opp("U", 10000, "Negotiation", "2026-10-01", "2026-12-10")]
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "c.json")
            with open(p, "w") as fh:
                fh.write('{"pricing_model": "usage"}')
            rc, s, report, out = run_case(tmp, deals, args=("--as-of", "2026-11-30", "--config", p))
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["usage"]["missing_committed"], 1)
        self.assertEqual(s["coverage"]["current"]["open_pipeline"], 10000)
        self.assertIn("no committed amount", report)

    def test_snapshot_amounts_are_committed_too(self):
        # a usage deal in commit at week 3, won at its committed amount: the snapshot must read the same basis,
        # or committed wins are divided by expected pipeline
        deals = [opp("U", 10000, "Closed Won", "2026-04-01", "2026-08-20", status="won", forecast_category="Commit",
                     pricing_model="Usage", committed_amount=4000),
                 opp("O", 10000, "Negotiation", "2026-10-01", "2026-12-20", forecast_category="Commit",
                     pricing_model="Usage", committed_amount=4000)]
        snaps = [{"snapshot_date": "2026-07-16", "opportunity_id": "U", "amount": 10000, "stage": "Negotiation",
                  "status": "open", "forecast_category": "Commit", "close_date": "2026-09-15"},
                 {"snapshot_date": "2026-11-20", "opportunity_id": "O", "amount": 10000, "stage": "Negotiation",
                  "status": "open", "forecast_category": "Commit", "close_date": "2026-12-20"}]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, _, out = run_case(tmp, deals, extra={"--snapshots": snaps})
        self.assertEqual(rc, 0, out)
        self.assertAlmostEqual(s["category_rates"]["commit"]["value_rate"], 1.0)
        self.assertAlmostEqual(s["coverage"]["conversion"], 1.0)     # 4000 won / 4000 committed at week 3
        self.assertEqual(s["coverage"]["current"]["open_pipeline"], 4000)

    def test_a_reopened_usage_deal_keeps_its_committed_amount(self):
        deals = [opp("U", 10000, "Closed Won", "2026-10-01", "2026-12-20", status="won", forecast_category="Commit",
                     pricing_model="Usage", committed_amount=4000)]
        snaps = [{"snapshot_date": "2026-11-20", "opportunity_id": "U", "amount": 10000, "stage": "Negotiation",
                  "status": "open", "forecast_category": "Commit", "close_date": "2026-12-20"}]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, _, out = run_case(tmp, deals, extra={"--snapshots": snaps})
        self.assertEqual(rc, 0, out)
        self.assertEqual(s["coverage"]["current"]["open_pipeline"], 4000)

    def test_seat_only_data_has_no_usage_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, _, out = run_case(tmp, [opp("A", 100, "Demo", "2026-10-01", "2026-12-10")])
        self.assertIsNone(s["usage"])


class StaleAllDeals(unittest.TestCase):
    """Every open deal with no activity in stale_activity_days (30, an operator default) is a risk, not only commit;
    coverage is also shown with stale deals removed (wiki failure-modes/stale-pipeline, metrics/pipeline-coverage)."""

    def test_quiet_pipeline_deal_is_stale(self):
        deals = [opp("Q", 1000, "Demo", "2026-09-01", "2026-12-10", forecast_category="Pipeline",
                     last_activity_date="2026-10-01"),
                 opp("A", 500, "Demo", "2026-09-01", "2026-12-10", forecast_category="Pipeline",
                     last_activity_date="2026-11-25")]
        with tempfile.TemporaryDirectory() as tmp:
            rc, s, report, out = run_case(tmp, deals)
            with open(os.path.join(tmp, "out", "deal_risks.csv"), newline="") as fh:
                risks = {r["opportunity_id"]: r for r in csv.DictReader(fh)}
        self.assertEqual(rc, 0, out)
        self.assertIn("no activity in 60 days", risks["Q"]["reasons"])
        self.assertNotIn("A", risks)
        c = s["coverage"]["current"]
        self.assertEqual(c["open_pipeline_not_stale"], 500)
        self.assertEqual(c["stale_pipeline"], 1000)


if __name__ == "__main__":
    unittest.main()
