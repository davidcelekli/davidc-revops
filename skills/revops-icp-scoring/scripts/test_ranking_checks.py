#!/usr/bin/env python3
"""Tests for existing customers, expected value, intervals, lost-reason differentials, rank comparison and
CSV formula safety. Run: python3 -m unittest test_ranking_checks.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import icp_score as m  # noqa: E402
from test_icp_score import read_csv, report, write_csv  # noqa: E402


def run(out, customers, prospects, lost=None, extra=()):
    cmd = [sys.executable, os.path.join(HERE, "icp_score.py"), "--customers", customers,
           "--prospects", prospects, "--out", out] + (["--lost", lost] if lost else []) + list(extra)
    return subprocess.run(cmd, capture_output=True, text=True)

BASE_COLUMNS = ["prospect_id", "company", "domain", "fit_score", "tier", "data_confidence", "reasons",
                "excluded_because", "fit_flag", "look_alike_customers", "value_band", "engagement",
                "fit_x_engagement", "suggested_routing", "missing_data", "routing_rule"]
EV_COLUMNS = ["headroom", "win_chance", "win_chance_n", "expected_arr", "expected_rank"]


def world(d, prospects, customer_extra=None, lost_extra=None):
    """A small world: Fintech customers are the best, Retail is a poor fit. Returns (customers, prospects, lost)."""
    customers = []
    for i in range(20):
        customers.append({"account_id": f"G{i}", "company": f"Good{i}", "domain": f"good{i}.example", "aliases": "",
                          "industry": "Fintech", "employees": "300", "country": "US", "nrr_pct": str(130 - i),
                          "arr": "50000", "status": "active", "churn_reason": "", "relationship_stage": "warm"})
    for i in range(20):
        customers.append({"account_id": f"B{i}", "company": f"Ok{i}", "domain": f"ok{i}.example", "aliases": "",
                          "industry": "Retail", "employees": "20", "country": "DE", "nrr_pct": str(90 - i),
                          "arr": "10000", "status": "active", "churn_reason": "", "relationship_stage": "cold"})
    for i in range(8):
        customers.append({"account_id": f"C{i}", "company": f"Gone{i}", "domain": f"gone{i}.example", "aliases": "",
                          "industry": "Retail", "employees": "15", "country": "DE", "nrr_pct": "", "arr": "5000",
                          "status": "churned", "churn_reason": "No real need", "relationship_stage": "cold"})
    for r in customer_extra or []:
        customers.append(dict(customers[0], **r))
    lost = []
    for i in range(10):
        lost.append({"opportunity_id": f"L{i}", "company": f"Lost{i}", "industry": "Fintech", "employees": "300",
                     "country": "US", "lost_reason": "Price", "competitor": "Rival", "relationship_stage": "warm"})
    for i in range(30):
        lost.append({"opportunity_id": f"M{i}", "company": f"Miss{i}", "industry": "Retail", "employees": "20",
                     "country": "DE", "lost_reason": "No real need", "competitor": "", "relationship_stage": "cold"})
    lost += lost_extra or []
    paths = [os.path.join(d, n) for n in ("customers.csv", "prospects.csv", "lost.csv")]
    for p, rows in zip(paths, (customers, prospects, lost)):
        head = list(dict.fromkeys(k for r in rows for k in r))
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, head)
            w.writeheader()
            w.writerows(rows)
    return paths


def prospect(pid, **kw):
    r = {"prospect_id": pid, "company": f"Co {pid}", "domain": f"{pid.lower()}.example", "industry": "Fintech",
         "employees": "300", "country": "US"}
    r.update(kw)
    return r


class FormulaSafety(unittest.TestCase):
    def test_rule(self):
        for bad in ('=HYPERLINK("x")', "+cmd", "-2+3", "@SUM(A1)", "\tx", "\rx"):
            self.assertEqual(m.csv_safe(bad), "'" + bad, repr(bad))
        for ok in ("-12%", "+15%", "-1,234.5", "-", "Acme", "", "a=b"):
            self.assertEqual(m.csv_safe(ok), ok, repr(ok))
        self.assertEqual(m.csv_safe(-3.5), -3.5)
        self.assertEqual(m.csv_safe(7), 7)

    def test_scored_prospects_neutralise_a_formula_name(self):
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, [prospect("P1", company='=HYPERLINK("x")'), prospect("P2")])
            r = run(os.path.join(d, "o"), c, p, lost=l)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rows = {x["prospect_id"]: x for x in read_csv(os.path.join(d, "o", "scored_prospects.csv"))}
            self.assertEqual(rows["P1"]["company"], "'=HYPERLINK(\"x\")")
            float(rows["P1"]["fit_score"])   # numbers stay numbers


class ExistingCustomers(unittest.TestCase):
    def test_domain_alias_and_subdomain_go_to_expansion(self):
        extra = [{"account_id": "X1", "company": "Acme", "domain": "acme.example", "aliases": "acme.io; acme-group.example"},
                 {"account_id": "X2", "company": "Mailco", "domain": "gmail.com", "aliases": ""},
                 {"account_id": "X3", "company": "Leftco", "domain": "left.example", "status": "churned",
                  "churn_reason": "Timing"}]
        pros = [prospect("P1", domain="https://www.ACME.example/about"), prospect("P2", domain="acme.io"),
                prospect("P3", domain="eu.acme-group.example"), prospect("P4", domain="gmail.com"),
                prospect("P5", domain="left.example"), prospect("P6")]
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, pros, customer_extra=extra)
            out = os.path.join(d, "o")
            r = run(out, c, p, lost=l)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rows = {x["prospect_id"]: x for x in read_csv(os.path.join(out, "scored_prospects.csv"))}
            for pid in ("P1", "P2", "P3"):
                self.assertEqual(rows[pid]["tier"], "Existing customer: expansion", pid)
            self.assertEqual(rows["P4"]["tier"], "Check record")          # a free-mail domain never matches
            self.assertTrue(rows["P5"]["tier"].startswith("Tier"))       # a churned customer is a prospect again
            self.assertTrue(rows["P6"]["tier"].startswith("Tier"))
            exp = read_csv(os.path.join(out, "expansion_list.csv"))
            self.assertEqual(sorted(x["prospect_id"] for x in exp), ["P1", "P2", "P3"])
            self.assertEqual({x["matched_customer"] for x in exp}, {"Acme"})
            self.assertEqual({x["matched_on"] for x in exp if x["prospect_id"] == "P2"}, {"alias acme.io"})
            self.assertEqual({x["status"] for x in exp}, {"Existing customer: expansion"})
            model = json.load(open(os.path.join(out, "icp_model.json")))
            self.assertEqual(model["prospect_tiers"]["Existing customer: expansion"], 3)
            self.assertIn("already customers", report(out))


class Wilson(unittest.TestCase):
    def test_worked_values(self):
        lo, hi = m.wilson(0, 10)
        self.assertEqual((round(lo, 4), round(hi, 4)), (0.0, 0.2775))
        lo, hi = m.wilson(43, 47)
        self.assertEqual((round(lo, 3), round(hi, 3)), (0.801, 0.966))
        self.assertIsNone(m.wilson(0, 0))

    def test_backtest_rows_carry_intervals(self):
        customers, lost = build_recs()
        bt = m.backtest(customers, m.DEFAULTS)
        t1 = bt["tiers"][0]
        self.assertEqual(t1["win_rate_ci"], [round(x, 3) for x in m.wilson(t1["wins"], t1["records"])])

    def test_inconclusive_only_when_intervals_overlap(self):
        def rows(r1, n1, r3, n3):
            return [{"tier": "Tier 1", "customers": n1, "retained": r1}, {"tier": "Tier 2", "customers": 0, "retained": 0},
                    {"tier": "Tier 3", "customers": n3, "retained": r3}]
        base = {"passed": False, "retention_rises_with_tier": False, "retention_gap": 0.094, "beats_shuffled": True,
                "fit_failures_fall_with_tier": True}
        self.assertEqual(m.backtest_verdict(dict(base, tiers=rows(43, 47, 92, 112))), "inconclusive")
        self.assertEqual(m.backtest_verdict(dict(base, tiers=rows(470, 470, 920, 1120))), "NOT passed")  # no overlap
        self.assertEqual(m.backtest_verdict(dict(base, retention_gap=-0.05, tiers=rows(40, 47, 92, 112))), "NOT passed")
        self.assertEqual(m.backtest_verdict(dict(base, fit_failures_fall_with_tier=False, tiers=rows(43, 47, 92, 112))),
                         "NOT passed")
        self.assertEqual(m.backtest_verdict(dict(base, passed=True, tiers=rows(43, 47, 92, 112))), "passed")
        self.assertIn("inconclusive", m.not_passed_why({"verdict": "inconclusive"}))
        self.assertNotIn("inconclusive", m.not_passed_why({"verdict": "NOT passed"}))
        # overlapping intervals that still rule out the margin: Tier 1 at most ~2.7 points above Tier 3
        self.assertEqual(m.backtest_verdict(dict(base, retention_gap=0.01, tiers=rows(4500, 5000, 4450, 5000))),
                         "NOT passed")


def build_recs():
    with tempfile.TemporaryDirectory() as d:
        c, _, l = world(d, [prospect("P1")])
        customers, _ = m.read_table(c)
        lost, _ = m.read_table(l)
    rules = m.load_reason_map(os.path.join(HERE, "..", "references", "reason-map.csv"))
    recs, _ = m.label_training(customers, lost, rules, m.DEFAULTS)
    return recs, lost


class ExpectedValue(unittest.TestCase):
    def test_stage_win_chance_is_shrunk_toward_the_overall_rate(self):
        won = [{"relationship_stage": "Warm"}] * 8 + [{"relationship_stage": "cold"}] * 2 + [{}] * 5
        lost = [{"relationship_stage": "warm"}] * 2 + [{"relationship_stage": "Cold"}] * 18
        table, overall = m.stage_win_chances(won, lost, 10)
        self.assertAlmostEqual(overall, 10 / 30)
        self.assertEqual((table["warm"]["wins"], table["warm"]["closed"]), (8, 10))
        self.assertAlmostEqual(table["warm"]["win_chance"], (8 + 10 * (10 / 30)) / 20)
        self.assertAlmostEqual(table["cold"]["win_chance"], (2 + 10 * (10 / 30)) / 30)

    def test_columns_at_the_end_and_ranking(self):
        pros = [prospect("P1", relationship_stage="warm", current_arr="0", potential_arr="100000"),
                prospect("P2", relationship_stage="cold", current_arr="0", potential_arr="100000"),
                prospect("P3", relationship_stage="warm", current_arr="90000", potential_arr="50000"),
                prospect("P4", relationship_stage="never seen", current_arr="", potential_arr="400000"),
                prospect("P5", relationship_stage="warm", current_arr="", potential_arr="")]
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, pros)
            out = os.path.join(d, "o")
            r = run(out, c, p, lost=l)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(os.path.join(out, "scored_prospects.csv"), newline="") as fh:
                head = next(csv.reader(fh))
            self.assertEqual(head, BASE_COLUMNS + EV_COLUMNS)
            rows = {x["prospect_id"]: x for x in read_csv(os.path.join(out, "scored_prospects.csv"))}
            # warm: 20 wins of 30 closed; cold: 28 wins of 58 closed; overall 48 of 88
            p_all = 48 / 88
            warm = (20 + 10 * p_all) / 40
            self.assertAlmostEqual(float(rows["P1"]["win_chance"]), round(warm, 3))
            self.assertEqual(rows["P1"]["win_chance_n"], "30")
            self.assertAlmostEqual(float(rows["P1"]["expected_arr"]), round(100000 * warm))
            self.assertEqual(rows["P3"]["headroom"], "0")             # current above potential: floor 0
            self.assertEqual(rows["P5"]["expected_arr"], "")          # no potential: no expected value
            self.assertEqual(rows["P5"]["expected_rank"], "")
            # an unseen stage falls back to the prospect's tier win rate
            model = json.load(open(os.path.join(out, "icp_model.json")))
            tier = next(t for t in model["backtest"]["tiers"] if t["tier"] == rows["P4"]["tier"])
            self.assertAlmostEqual(float(rows["P4"]["win_chance"]), tier["win_rate"])
            self.assertEqual(rows["P4"]["win_chance_n"], str(tier["records"]))
            ranks = sorted((int(x["expected_rank"]), x["prospect_id"]) for x in rows.values() if x["expected_rank"])
            evs = [float(rows[pid]["expected_arr"]) for _, pid in ranks]
            self.assertEqual(evs, sorted(evs, reverse=True))
            self.assertEqual(ranks[0][1], "P4")
            text = report(out)
            self.assertIn("Work first by expected value", text)
            self.assertIn("ranked by fit", text)

    def test_without_the_columns_nothing_changes(self):
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, [prospect("P1"), prospect("P2", industry="Retail", employees="20", country="DE")])
            out = os.path.join(d, "o")
            self.assertEqual(run(out, c, p, lost=l).returncode, 0)
            with open(os.path.join(out, "scored_prospects.csv"), newline="") as fh:
                self.assertEqual(next(csv.reader(fh)), BASE_COLUMNS)
            self.assertNotIn("expected value", report(out))


class LostReasonDifferential(unittest.TestCase):
    def test_share_minus_pooled_share_elsewhere(self):
        lost = ([{"competitor": "Rival", "lost_reason": "Price", "industry": "A"}] * 6
                + [{"competitor": "Rival", "lost_reason": "Missing feature", "industry": "A"}] * 4
                + [{"competitor": "", "lost_reason": "Price", "industry": "B"}] * 2
                + [{"competitor": "", "lost_reason": "No real need", "industry": "B"}] * 18)
        rows = m.lost_reason_differential(lost, 0.05)
        r = next(x for x in rows if x["dimension"] == "competitor" and x["segment"] == "Rival" and x["reason"] == "Price")
        self.assertEqual(r["in_segment"], "6 of 10")
        self.assertEqual(r["elsewhere"], "2 of 20")
        self.assertAlmostEqual(r["difference_points"], 50.0)
        self.assertEqual(rows[0]["difference_points"], max(x["difference_points"] for x in rows))

    def test_competitor_reason_is_not_news_within_a_competitor(self):
        lost = ([{"competitor": "Rival", "lost_reason": "Lost to competitor", "industry": "A"}] * 8
                + [{"competitor": "", "lost_reason": "No real need", "industry": "A"}] * 8)
        rows = m.lost_reason_differential(lost, 0.05)
        self.assertFalse([x for x in rows if x["dimension"] == "competitor"])
        self.assertTrue([x for x in rows if x["dimension"] == "industry"] == [])   # one industry: nothing elsewhere

    def test_minimum_share_and_count(self):
        lost = ([{"competitor": "", "lost_reason": "No real need", "industry": "A"}] * 48
                + [{"competitor": "", "lost_reason": "Odd", "industry": "A"}] * 2
                + [{"competitor": "", "lost_reason": "Price", "industry": "B"}] * 10)
        rows = m.lost_reason_differential(lost, 0.05)
        self.assertFalse([x for x in rows if x["reason"] == "Odd"])   # 2 of 50 = 4%, under 5%

    def test_cli_writes_the_file_and_report_section(self):
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, [prospect("P1")])
            out = os.path.join(d, "o")
            self.assertEqual(run(out, c, p, lost=l).returncode, 0)
            rows = read_csv(os.path.join(out, "lost_reasons.csv"))
            top = rows[0]
            self.assertEqual((top["dimension"], top["segment"], top["reason"]), ("competitor", "Rival", "Price"))
            self.assertEqual(top["in_segment"], "10 of 10")
            self.assertIn("Lost reasons that set a segment apart", report(out))
            self.assertIn("under 30 lost deals is a small sample", report(out))
            self.assertNotIn("{cfg", report(out))


class RankComparison(unittest.TestCase):
    def test_spearman(self):
        self.assertAlmostEqual(m.spearman([1, 2, 3, 4], [1, 2, 3, 4]), 1.0)
        self.assertAlmostEqual(m.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        self.assertAlmostEqual(m.spearman([1, 2, 3, 4, 5], [2, 1, 4, 3, 5]), 0.8)
        self.assertIsNone(m.spearman([1, 2], [2, 1]))

    def test_compare_list(self):
        pros = [prospect(f"P{i}") for i in range(1, 7)] + [prospect(f"R{i}", industry="Retail", employees="20",
                                                                    country="DE") for i in range(1, 7)]
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, pros)
            rep = os.path.join(d, "rep_ranked.csv")
            # the rep puts every Retail account first: the opposite of the fit order
            order = [f"R{i}" for i in range(1, 7)] + [f"P{i}" for i in range(1, 7)] + ["NOPE"]
            write_csv(rep, [{"prospect_id": pid, "rank": str(k + 1), "reason": f"rep note {pid}"}
                            for k, pid in enumerate(order)])
            out = os.path.join(d, "o")
            r = run(out, c, p, lost=l, extra=["--compare-list", rep])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            model = json.load(open(os.path.join(out, "icp_model.json")))
            rc = model["rank_comparison"]
            self.assertEqual(rc["matched"], 12)
            self.assertEqual(rc["unmatched_rep_rows"], 1)
            self.assertLess(rc["spearman"], -0.5)
            rows = read_csv(os.path.join(out, "rank_comparison.csv"))
            self.assertEqual(len(rows), 12)
            self.assertTrue(rows[0]["rep_reason"].startswith("rep note"))
            gaps = [abs(int(x["rank_gap"])) for x in rows]
            self.assertEqual(gaps, sorted(gaps, reverse=True))
            text = report(out)
            self.assertIn("Your ranking vs the fit ranking", text)
            self.assertEqual(text.count("| rep note"), 10)


if __name__ == "__main__":
    unittest.main()
