#!/usr/bin/env python3
"""Regression tests for the fixes taken from the RevOps wiki (coverage from history, attainment window,
role-aware capacity, hiring lead time, the shared engagement scale and the other P1 checks).
Run: python3 -m unittest -q test_wiki_fixes (from this folder)."""

import contextlib
import csv
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import territories as m  # noqa: E402

CFG = m.DEFAULTS
AS_OF = dt.date(2026, 1, 1)


def run(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main(list(args))
    return code, buf.getvalue()


def rep(rid, start=dt.date(2020, 1, 1), quota=1_000_000, role="AE", ote=220_000, active=True):
    return {"rep": rid, "active": active, "quota": quota, "start": start, "ote": ote, "role": role, "segment": "",
            "ramp": m.ramp_factor(start, AS_OF, CFG["ramp_months"])}


class EngagementScale(unittest.TestCase):
    """The pack's shared engagement scale (the ICP skill uses the same cut points and words)."""

    def test_shared_vectors(self):
        p = m.Parse()
        for v, want in ((0, "low"), (33.9, "low"), (34, "medium"), (66.9, "medium"), (67, "high"), (100, "high"),
                        ("warm", "medium"), ("Hot", "high"), ("", "")):
            self.assertEqual(m.engagement(v if isinstance(v, str) else str(v), p), want, v)
        # a 0-1 file is rescaled first: 0.5 is 50, so medium
        scale = m.unit_scale(["0.5", "0.2", "1"], "engagement", p)
        self.assertEqual(m.engagement("0.5", p, scale), "medium")

    def test_more_words(self):
        p = m.Parse()
        for v, want in (("active", "high"), ("yes", "high"), ("cold", "low"), ("no", "low"), ("Medium", "medium")):
            self.assertEqual(m.engagement(v, p), want, v)

    def test_intent_is_not_read_as_engagement(self):
        # third-party intent is a separate signal, never engagement
        self.assertNotIn("intent", m.ALIASES["engagement"])
        self.assertNotIn("engagement", m.canon({"account_id": "A1", "intent": "high"}))


class AttainmentWindow(unittest.TestCase):
    def test_rep_hired_13_months_ago_is_left_out_of_trailing_attainment(self):
        # quota-attainment: only reps fully ramped for the whole 12-month window count
        reps = {"OLD": rep("OLD"), "NEW": rep("NEW", start=AS_OF - dt.timedelta(days=396))}
        self.assertEqual(reps["NEW"]["ramp"], 1.0)   # ramped today, but ramping for part of the window
        hist = [{"won": True, "rep": "OLD", "amount": 800_000, "date": dt.date(2025, 10, 1)},
                {"won": True, "rep": "NEW", "amount": 100_000, "date": dt.date(2025, 10, 1)}]
        c = m.capacity(reps, hist, m.Parse(), CFG, AS_OF, None)
        self.assertEqual(sorted(c["trailing_attainment"]), ["OLD"])
        self.assertEqual(c["attainment"], 0.8)
        self.assertIn("NEW", c["ramping_in_window"])

    def test_rep_ramped_before_the_window_counts(self):
        start = AS_OF - dt.timedelta(days=365 + 200)   # 6.6 months before the window opens
        reps = {"R": rep("R", start=start)}
        hist = [{"won": True, "rep": "R", "amount": 500_000, "date": dt.date(2025, 10, 1)}]
        c = m.capacity(reps, hist, m.Parse(), CFG, AS_OF, None)
        self.assertEqual(c["trailing_attainment"], {"R": 0.5})

    def test_no_rep_ramped_for_the_window_says_so(self):
        # wins are dated and readable, but every rep was still ramping inside the window: the status must name
        # that reason, not claim there are no rep-level wins (bench orrinvale, 2026-12-11)
        reps = {"A": rep("A", start=AS_OF - dt.timedelta(days=455)), "B": rep("B", start=AS_OF - dt.timedelta(days=129))}
        hist = [{"won": True, "rep": "A", "amount": 400_000, "date": dt.date(2025, 10, 1)}]
        c = m.capacity(reps, hist, m.Parse(), CFG, AS_OF, 3_000_000)
        self.assertNotIn("gap", c)
        self.assertTrue(c["status"].startswith("not assessed"))
        self.assertIn("fully ramped", c["status"])
        self.assertNotIn("no dated, rep-level wins", c["status"])
        self.assertEqual(c["ramping_in_window"], ["A", "B"])


class RoleAwareCapacity(unittest.TestCase):
    def test_sdr_quota_is_not_counted_as_bookings_capacity(self):
        cfg = dict(CFG, expected_attainment=100, ramp_months=0)
        reps = {"AE1": rep("AE1"), "AE2": rep("AE2", role=""), "SDR1": rep("SDR1", role="SDR", quota=500_000),
                "SE1": rep("SE1", role="Sales Engineer", quota=300_000)}
        c = m.capacity(reps, [], m.Parse(), cfg, AS_OF, 3_000_000)
        self.assertEqual(c["reps_with_quota"], 2)
        self.assertAlmostEqual(c["capacity"], 2_000_000, delta=1)
        self.assertEqual(sorted(c["roles_excluded"]), ["SDR1", "SE1"])
        self.assertEqual(c["roles_unknown_counted"], ["AE2"])
        self.assertEqual(c["quota_to_target"], 0.67)

    def test_quota_roles_config_and_role_words(self):
        self.assertEqual(m.role_code("Enterprise Account Executive"), "AE")
        self.assertEqual(m.role_code("Account Manager"), "AM")
        self.assertEqual(m.role_code("BDR"), "BDR")
        self.assertIsNone(m.role_code("Founder"))
        cfg = dict(CFG, expected_attainment=100, ramp_months=0, quota_roles=["AE"])
        reps = {"AE1": rep("AE1"), "AM1": rep("AM1", role="Account Manager")}
        c = m.capacity(reps, [], m.Parse(), cfg, AS_OF, None)
        self.assertEqual(c["roles_excluded"], ["AM1"])

    def test_per_role_ramp(self):
        cfg = dict(CFG)
        self.assertEqual(m.ramp_months_for("SDR", cfg), 3.0)
        self.assertEqual(m.ramp_months_for("Account Executive", cfg), cfg["ramp_months"])
        self.assertEqual(m.ramp_months_for("", cfg), cfg["ramp_months"])


class HiringLeadTime(unittest.TestCase):
    def reps(self):
        return {r: rep(r) for r in ("R1", "R2")}

    def test_hires_start_after_the_hiring_lead_time(self):
        # capacity-coverage pitfall: hires don't start on the planned date; allow about three months to hire
        cfg = dict(CFG, expected_attainment=50, ramp_months=0)
        c = m.capacity(self.reps(), [], m.Parse(), cfg, AS_OF, 2_000_000)
        self.assertEqual(c["hire_lead_months"], 3)
        h = c["hires"][0]
        self.assertAlmostEqual(h["contribution_each"], 375_000, delta=1)   # 9 of 12 months
        self.assertEqual(h["hires_needed"], 3)
        no_lead = m.capacity(self.reps(), [], m.Parse(), dict(cfg, hire_lead_months=0), AS_OF, 2_000_000)
        self.assertEqual(no_lead["hires"][0]["hires_needed"], 2)

    def test_backfill_lead_adds_empty_months(self):
        cfg = dict(CFG, expected_attainment=100, ramp_months=12, rep_attrition_pct=50)
        quick = m.capacity(self.reps(), [], m.Parse(), dict(cfg, backfill_lead_months=0), AS_OF, 3_000_000)
        slow = m.capacity(self.reps(), [], m.Parse(), cfg, AS_OF, 3_000_000)
        self.assertGreater(slow["attrition"]["capacity_lost"], quick["attrition"]["capacity_lost"])

    def test_zero_attrition_shows_the_cost_of_one_departure(self):
        cfg = dict(CFG, expected_attainment=100, ramp_months=6)
        c = m.capacity(self.reps(), [], m.Parse(), cfg, AS_OF, 3_000_000)
        self.assertEqual(c["attrition"]["expected_departures"], 0)
        self.assertGreater(c["attrition"]["loss_per_departure"], 0)


class QuotaToOte(unittest.TestCase):
    def test_smb_band_is_about_3x(self):
        # quota-to-OTE: about 3x for SMB, 4-5x for mid-market and enterprise (Lemkin)
        cfg = dict(CFG, expected_attainment=100, ramp_months=0)
        reps = {"S1": dict(rep("S1", quota=600_000, ote=200_000), segment="SMB"),
                "E1": dict(rep("E1", quota=600_000, ote=200_000), segment="Enterprise")}
        c = m.capacity(reps, [], m.Parse(), cfg, AS_OF, None)
        out = {x["rep"]: x for x in c["quota_to_ote_outside"]}
        self.assertNotIn("S1", out)
        self.assertIn("E1", out)
        self.assertEqual(out["E1"]["band"], [4, 5])


class CoverageFromHistory(unittest.TestCase):
    """Pipeline coverage against the remaining ramp-adjusted target, with the multiple needed taken from the
    team's own win rate, instead of a fixed 3-5x of annual quota."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, rows):
        path = os.path.join(self.d, name)
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        return path

    def files(self, history=True):
        accts = [{"account_id": "A1", "owner": "R1", "potential": "100", "employees": "200", "open_pipeline": "2500000"},
                 {"account_id": "A2", "owner": "R2", "potential": "100", "employees": "200", "open_pipeline": "1500000"}]
        reps = [{"rep": "R1", "role": "AE", "start_date": "2020-01-01", "quota": "1000000", "active": "yes"},
                {"rep": "R2", "role": "AE", "start_date": "2020-01-01", "quota": "1000000", "active": "yes"}]
        hist = []
        for i in range(30):   # 15 won, 15 lost of equal size in the last year: value win rate 50%, so 2x needed
            hist.append({"account_id": "A1" if i % 2 else "A2", "outcome": "won" if i % 2 else "lost",
                         "amount": "50000", "cycle_days": "60", "close_date": "2026-06-01", "rep": "R1" if i % 2 else "R2"})
        args = ["--accounts", self.write("a.csv", accts), "--reps", self.write("r.csv", reps)]
        if history:
            args += ["--history", self.write("h.csv", hist)]
        return args

    def scorecard(self, out):
        with open(os.path.join(out, "balance_scorecard.csv"), newline="") as fh:
            return {r["rep"]: r for r in csv.DictReader(fh)}

    def test_required_multiple_comes_from_win_rate(self):
        out = os.path.join(self.d, "o")
        self.assertEqual(run(*self.files(), "--config", self.cfg(), "--as-of", "2026-12-01", "--out", out)[0], 0)
        sc = self.scorecard(out)
        self.assertEqual(sc["R1"]["required_coverage"], "2.0")
        self.assertEqual(sc["R1"]["pipeline_coverage"], "ok")    # 2.5x: was "low" under the fixed 3x rule
        self.assertEqual(sc["R2"]["pipeline_coverage"], "low")   # 1.5x against 2x needed
        with open(os.path.join(out, "territories_summary.json")) as fh:
            s = json.load(fh)
        cov = s["pipeline_coverage"]
        self.assertEqual(cov["status"], "assessed")
        self.assertEqual(cov["required"], 2.0)
        whats = [r["what"] for r in s["recommendations"]]
        self.assertTrue(any("1 rep" in w and "pipeline" in w for w in whats), whats)

    def cfg(self, **kw):
        path = os.path.join(self.d, "c.json")
        with open(path, "w") as fh:
            json.dump({"expected_attainment": 100, **kw}, fh)
        return path

    def test_without_history_coverage_is_not_assessed_and_not_recommended(self):
        out = os.path.join(self.d, "o")
        self.assertEqual(run(*self.files(history=False), "--as-of", "2026-12-01", "--out", out)[0], 0)
        sc = self.scorecard(out)
        self.assertEqual(sc["R2"]["pipeline_coverage"], "not assessed")
        with open(os.path.join(out, "territories_summary.json")) as fh:
            s = json.load(fh)
        self.assertTrue(s["pipeline_coverage"]["status"].startswith("not assessed"))
        self.assertFalse(any("pipeline generation" in r["what"] for r in s["recommendations"]))
        with open(os.path.join(out, "report.md")) as fh:
            self.assertNotIn("3-5x", fh.read())

    def test_too_few_closed_deals_is_not_assessed(self):
        deals = [{"won": True, "amount": 10.0, "date": dt.date(2026, 6, 1), "cycle": 30}] * 5
        need = m.coverage_need(deals, dt.date(2026, 12, 1), CFG)
        self.assertTrue(need["status"].startswith("not assessed"))
        self.assertIsNone(need["required"])

    def test_remaining_target_is_ramp_adjusted_and_net_of_closed_won(self):
        cfg = dict(CFG, ramp_months=12, period_start="2026-01-01")
        r = {"rep": "R", "quota": 1_200_000, "start": dt.date(2025, 7, 1), "active": True}
        won = [{"won": True, "rep": "R", "amount": 300_000, "date": dt.date(2026, 3, 1)}]
        left = m.remaining_target(r, won, dt.date(2026, 7, 1), cfg)
        # ramp over 2026 is 6.5/12 .. 11.5/12 then 1: ramp-adjusted period quota under 1.2M; 300K already won
        self.assertLess(left, 1_200_000 - 300_000)
        self.assertGreater(left, 0)


class CoverageBasisFollowsTheHistory(unittest.TestCase):
    """Round 2: 16 of 96 closed deals won (about 17%) needs about 6x; a rep at 4x is low. The value win rate was used
    even when lost deals carried no real amount (0 or blank, as many CRMs zero them) or when a few large wins made it
    far kinder than the count rate, so 4x read as "ok" (wiki metrics/pipeline-coverage.md,
    failure-modes/fixed-coverage-rule.md)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = self.tmp.name

    def write(self, name, rows):
        path = os.path.join(self.d, name)
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        return path

    def run_case(self, won_amount, lost_amount, lost_amount_every=1, lost_account=None, no_date=False):
        accts = [{"account_id": "A1", "owner": "R1", "potential": "100", "employees": "200", "open_pipeline": "4000000"},
                 {"account_id": "A2", "owner": "R2", "potential": "100", "employees": "200", "open_pipeline": "7000000"}]
        reps = [{"rep": r, "role": "AE", "start_date": "2020-01-01", "quota": "1000000", "active": "yes"} for r in ("R1", "R2")]
        hist = [{"account_id": (lost_account(i) if lost_account and i >= 16 else "A1" if i % 2 else "A2"),
                 "outcome": "won" if i < 16 else "lost",
                 "amount": won_amount if i < 16 else (lost_amount if i % lost_amount_every == 0 else ""),
                 "cycle_days": "60", "close_date": "2026-06-01", "rep": "R1" if i % 2 else "R2"} for i in range(96)]
        if no_date:
            for h in hist:
                h.pop("close_date")
        cfg = os.path.join(self.d, "c.json")
        with open(cfg, "w") as fh:
            json.dump({"expected_attainment": 100}, fh)
        out = os.path.join(self.d, "o")
        code = run("--accounts", self.write("a.csv", accts), "--reps", self.write("r.csv", reps),
                   "--history", self.write("h.csv", hist), "--config", cfg, "--as-of", "2026-12-01", "--out", out)[0]
        self.assertEqual(code, 0)
        with open(os.path.join(out, "balance_scorecard.csv"), newline="") as fh:
            sc = {r["rep"]: r for r in csv.DictReader(fh)}
        with open(os.path.join(out, "territories_summary.json")) as fh:
            s = json.load(fh)
        with open(os.path.join(out, "report.md")) as fh:
            return sc, s["pipeline_coverage"], fh.read()

    def test_lost_deals_zeroed_use_the_count_rate(self):
        sc, cov, report = self.run_case("50000", "0")
        self.assertEqual(cov["required"], 6.0)
        self.assertIn("count", cov["basis"])
        self.assertEqual((sc["R1"]["required_coverage"], sc["R1"]["pipeline_coverage"]), ("6.0", "low"))
        self.assertEqual(sc["R2"]["pipeline_coverage"], "ok")    # 7x against 6x
        self.assertIn("16 of 96", report)

    def test_some_lost_deals_without_amounts_use_the_count_rate(self):
        sc, cov, _ = self.run_case("50000", "50000", lost_amount_every=3)   # every won deal valued, a third of lost
        self.assertEqual(cov["required"], 6.0)
        self.assertEqual(sc["R1"]["pipeline_coverage"], "low")

    def test_lost_deals_at_companies_not_in_the_accounts_file_still_count(self):
        # most lost deals sit at companies that never became accounts; the team's win rate is still 16 of 96
        sc, cov, _ = self.run_case("50000", "50000", lost_account=lambda i: f"X{i}" if i % 4 else "A1")
        self.assertEqual((cov["closed_deals"], cov["required"]), (96, 6.0))
        self.assertEqual(sc["R1"]["pipeline_coverage"], "low")

    def test_no_close_dates_says_so(self):
        _, cov, _ = self.run_case("50000", "50000", no_date=True)
        self.assertIsNone(cov["required"])
        self.assertIn("close date", cov["status"])

    def test_large_wins_do_not_lower_the_multiple_below_the_count_rate(self):
        sc, cov, report = self.run_case("150000", "50000")   # value rate 37.5%, count rate 16.7%
        self.assertEqual(cov["required"], 6.0)
        self.assertEqual((cov["count_win_rate"], cov["value_win_rate"]), (0.167, 0.375))
        self.assertEqual(sc["R1"]["pipeline_coverage"], "low")
        self.assertIn("37.5%", report)


class IdleOwnedAccounts(unittest.TestCase):
    def test_idle_rate_from_last_activity(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        rows = [{"account_id": "A1", "owner": "R1", "employees": "200", "open_pipeline": "0", "last_activity_date": "2026-01-01"},
                {"account_id": "A2", "owner": "R1", "employees": "200", "open_pipeline": "500", "last_activity_date": "2026-01-01"},
                {"account_id": "A3", "owner": "R1", "employees": "200", "open_pipeline": "0", "last_activity_date": "2026-11-20"},
                {"account_id": "A4", "owner": "R2", "employees": "200", "open_pipeline": "0", "last_activity_date": ""}]
        path = os.path.join(tmp.name, "a.csv")
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        out = os.path.join(tmp.name, "o")
        self.assertEqual(run("--accounts", path, "--as-of", "2026-12-01", "--out", out)[0], 0)
        with open(os.path.join(out, "territories_summary.json")) as fh:
            idle = json.load(fh)["idle_owned_accounts"]
        self.assertEqual(idle["idle_days"], 60)
        self.assertEqual(idle["idle"], 2)          # A1 (old activity) and A4 (no activity), not A2 (pipeline) or A3
        self.assertEqual(idle["owned"], 4)
        self.assertEqual(idle["by_rep"]["R1"]["idle"], 1)

    def test_not_assessed_without_activity_column(self):
        idle = m.idle_owned({}, set(), dt.date(2026, 12, 1), CFG, None)
        self.assertTrue(idle["status"].startswith("not assessed"))


class EarlyStage(unittest.TestCase):
    def test_few_reps_get_a_round_robin_verdict(self):
        self.assertTrue(m.territories_premature(3, CFG))
        self.assertFalse(m.territories_premature(12, CFG))


if __name__ == "__main__":
    unittest.main()
