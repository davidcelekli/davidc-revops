#!/usr/bin/env python3
"""Tests for icp_score.py. Run: python3 -m unittest test_icp_score.py (from this folder)."""

import csv
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import icp_score as m  # noqa: E402

RULES = m.load_reason_map(os.path.join(HERE, "..", "references", "reason-map.csv"))
SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
FIX = os.path.join(HERE, "fixtures")


def rec(**kw):
    return kw


def write_csv(path, rows, drop=()):
    head = [k for k in rows[0] if k not in drop]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, head, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def run(out, customers, prospects, lost=None, config=None):
    cmd = [sys.executable, os.path.join(HERE, "icp_score.py"), "--customers", customers,
           "--prospects", prospects, "--out", out]
    if lost:
        cmd += ["--lost", lost]
    if config:
        cmd += ["--config", config]
    return subprocess.run(cmd, capture_output=True, text=True)


def report(out):
    with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
        return fh.read()


class ReasonMapping(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(m.reason_group("Lost to competitor", RULES)[0], "situational")
        self.assertEqual(m.reason_group("Timing", RULES)[0], "situational")
        self.assertEqual(m.reason_group("No real need", RULES)[0], "not_fit")
        self.assertEqual(m.reason_group("Low adoption", RULES)[0], "not_fit")
        self.assertEqual(m.reason_group("Missing feature", RULES)[0], "partial_fit")

    def test_longest_pattern_wins(self):
        # "budget too small" must not be caught by the shorter "too small" (not_fit)
        self.assertEqual(m.reason_group("Budget too small this year", RULES)[0], "partial_fit")

    def test_blank_and_other_are_unknown(self):
        for r in ("", "Other", "n/a", None):
            self.assertEqual(m.reason_group(r, RULES)[0], "unknown")
        self.assertEqual(m.reason_group("Some new reason", RULES), ("unknown", False))

    def test_price_after_evaluating_is_situational_bare_price_is_partial(self):
        for r in ("Chose a cheaper competitor", "Lost on price after evaluating", "Too expensive after trial"):
            self.assertEqual(m.reason_group(r, RULES)[0], "situational", r)
        self.assertEqual(m.reason_group("Price", RULES)[0], "partial_fit")

    def test_competitor_named_or_went_with_is_situational(self):
        lost = [rec(company="L1", industry="X", lost_reason="Went with Acme"),
                rec(company="L2", industry="X", lost_reason="Price", competitor="Acme"),
                rec(company="L3", industry="X", lost_reason="Picked a competitor")]
        customers = [rec(company="C", industry="X", nrr_pct="110", status="active")]
        recs, notes = m.label_training(customers, lost, RULES, m.DEFAULTS)
        kinds = [r["kind"] for r in recs if r["kind"].startswith("lost")]
        self.assertEqual(kinds, ["lost:situational"] * 3)
        self.assertTrue(all(r["pos"] == m.DEFAULTS["weights"]["competitor_loss_positive"]
                            for r in recs if r["kind"].startswith("lost")))
        self.assertEqual(notes["unmapped_reasons"], {})

    def test_unmapped_reasons_listed(self):
        lost = [rec(company="L1", industry="X", lost_reason="Procurement stalled")]
        customers = [rec(company="C", industry="X", nrr_pct="110", status="active")]
        _, notes = m.label_training(customers, lost, RULES, m.DEFAULTS)
        self.assertEqual(notes["unmapped_reasons"], {"Procurement stalled": 1})


def build(lost_reason, n_lost=10):
    """Customers: fintech mostly good. Lost deals: all fintech, with the given reason."""
    customers = []
    for i in range(20):
        customers.append(rec(company=f"G{i}", industry="Fintech", employees="300", nrr_pct=str(130 - i), status="active"))
    for i in range(20):
        customers.append(rec(company=f"B{i}", industry="Retail", employees="20", nrr_pct=str(90 - i), status="active"))
    for i in range(8):
        customers.append(rec(company=f"C{i}", industry="Retail", employees="15", status="churned", churn_reason="No real need"))
    lost = [rec(company=f"L{i}", industry="Fintech", employees="300", lost_reason=lost_reason) for i in range(n_lost)]
    return customers, lost


class LostReasonWeighting(unittest.TestCase):
    def woe_fintech(self, reason):
        customers, lost = build(reason)
        recs, _ = m.label_training(customers, lost, RULES, m.DEFAULTS)
        table, _, _ = m.woe_table(recs, "industry")
        return table["Fintech"]["woe"]

    def test_competitor_losses_do_not_lower_fit(self):
        self.assertGreater(self.woe_fintech("Lost to competitor"), 0)
        self.assertGreater(self.woe_fintech("Timing"), 0)

    def test_fit_losses_lower_fit(self):
        self.assertLess(self.woe_fintech("No real need"), self.woe_fintech("Timing"))

    def test_competitor_loss_is_a_mild_positive(self):
        self.assertGreater(self.woe_fintech("Lost to competitor"), self.woe_fintech("Timing"))

    def test_value_seen_only_in_situational_losses_is_left_out(self):
        customers, _ = build("Timing")
        lost = [rec(company=f"Z{i}", industry="Zeta", lost_reason="Timing") for i in range(15)]
        recs, _ = m.label_training(customers, lost, RULES, m.DEFAULTS)
        table, _, present = m.woe_table(recs, "industry")
        self.assertNotIn("Zeta", table)
        self.assertEqual(present, 48)  # zero-weight rows don't count toward coverage either

    def test_timing_only_value_scores_exactly_as_without_lost(self):
        # reviewer repro: 40 customers (16 best in A), 15 "Timing" losses all in industry Z
        c, p, l = (os.path.join(FIX, f) for f in ("timing_customers.csv", "timing_prospects.csv", "timing_lost.csv"))
        with tempfile.TemporaryDirectory() as o1, tempfile.TemporaryDirectory() as o2:
            self.assertEqual(run(o1, c, p).returncode, 0)
            self.assertEqual(run(o2, c, p, lost=l).returncode, 0)
            a = {r["prospect_id"]: r for r in read_csv(os.path.join(o1, "scored_prospects.csv"))}
            b = {r["prospect_id"]: r for r in read_csv(os.path.join(o2, "scored_prospects.csv"))}
            self.assertEqual(a["PZ"]["fit_score"], b["PZ"]["fit_score"])
            self.assertEqual(a["PZ"]["tier"], b["PZ"]["tier"])
            self.assertNotIn("industry = Z", b["PZ"]["reasons"])


class Scale(unittest.TestCase):
    MODEL = [{"attr": "industry", "iv": 1.0, "table": {"A": {"woe": 2.0}, "B": {"woe": -1.0}}},
             {"attr": "country", "iv": 1.0, "table": {"US": {"woe": 1.0}, "DE": {"woe": -3.0}}}]

    def test_missing_values_score_neutral_and_lower_confidence(self):
        model = [{"attr": "industry", "iv": 1.0, "table": {"A": {"woe": 1.0}, "B": {"woe": -1.0}}}]
        score, _, conf = m.score_features({}, model)
        self.assertEqual(score, 50.0)
        self.assertEqual(conf, 0.0)

    def test_raw_zero_maps_to_50_with_asymmetric_ranges(self):
        # hi = 3, lo = -4; raw 0 used to map to 4/7 = 57
        self.assertEqual(m.score_features({"industry": "A", "country": "DE"}, self.MODEL)[0], 50 + 50 * -1 / 4)
        self.assertEqual(m.score_features({"industry": "B", "country": "US"}, self.MODEL)[0], 50.0)
        self.assertEqual(m.score_features({"industry": "A", "country": "US"}, self.MODEL)[0], 100.0)
        self.assertEqual(m.score_features({"industry": "B", "country": "DE"}, self.MODEL)[0], 0.0)
        self.assertEqual(m.score_features({"industry": "A"}, self.MODEL)[0], round(50 + 50 * 2 / 3, 1))

    def test_low_confidence_is_enrich_first(self):
        self.assertEqual(m.tier_of(90, m.DEFAULTS, conf=0.4), "Enrich first")
        self.assertEqual(m.tier_of(90, m.DEFAULTS, conf=0.5), "Tier 1")
        self.assertEqual(m.route("Enrich first", "high", False), "enrich before routing")

    def test_blank_prospect_is_enrich_first_without_lookalikes(self):
        if not os.path.exists(os.path.join(SAMPLE, "prospects.csv")):
            self.skipTest("sample data not generated")
        pros = read_csv(os.path.join(SAMPLE, "prospects.csv"))[:3]
        blank = {k: "" for k in pros[0]}
        blank.update(prospect_id="PX", company="Blankco")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.csv")
            write_csv(p, pros + [blank])
            out = os.path.join(d, "out")
            r = run(out, os.path.join(SAMPLE, "customers.csv"), p, lost=os.path.join(SAMPLE, "lost_deals.csv"))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            row = next(x for x in read_csv(os.path.join(out, "scored_prospects.csv")) if x["prospect_id"] == "PX")
            self.assertEqual(row["fit_score"], "50.0")
            self.assertEqual(row["tier"], "Enrich first")
            self.assertEqual(row["suggested_routing"], "enrich before routing")
            self.assertEqual(row["look_alike_customers"], "")
            self.assertEqual(row["value_band"], "")


class Backtest(unittest.TestCase):
    def rows(self, ret, ff, n=30):
        return [{"tier": t, "records": n, "customers": n, "retention": r, "fit_failure_rate": f,
                 "win_rate": 1.0, "win_rate_fit_losses_only": 1.0} for t, r, f in zip(("Tier 1", "Tier 2", "Tier 3"), ret, ff)]

    def test_gap_needs_a_real_margin(self):
        self.assertAlmostEqual(m.top_minus_bottom(self.rows([0.78, 0.79, 0.78], [0, 0, 0]), "retention", "customers"), 0.0)
        self.assertAlmostEqual(m.top_minus_bottom(self.rows([0.9, 0.7, 0.75], [0, 0, 0]), "retention", "customers"), 0.15)

    def test_small_tier_1_or_3_means_not_enough_data(self):
        # null-test run 6: Tier 1 under 20 must not let Tier 2 minus Tier 3 pass as "rises"
        rows = self.rows([0.737, 0.886, 0.74], [0, 0, 0])
        rows[0]["customers"] = 12
        self.assertIsNone(m.top_minus_bottom(rows, "retention", "customers"))
        rows = self.rows([0.9, 0.8, 0.2], [0, 0, 0])
        rows[1]["customers"] = 10   # a small middle tier doesn't matter
        self.assertAlmostEqual(m.top_minus_bottom(rows, "retention", "customers"), 0.7)

    def test_raw_win_rate_sentence(self):
        self.assertNotIn("does not rise", m.raw_win_sentence(0.12, 0.10))
        self.assertNotIn("does not rise", m.raw_win_sentence(None, 0.10))
        self.assertIn("does not rise", m.raw_win_sentence(-0.02, 0.10))

    def test_retention_not_assessed_without_churn(self):
        customers, lost = build("No real need")
        customers = [c for c in customers if c["status"] == "active"]
        recs, _ = m.label_training(customers, lost, RULES, m.DEFAULTS)
        bt = m.backtest(recs, m.DEFAULTS)
        self.assertIsNone(bt["retention_rises_with_tier"])
        self.assertFalse(bt["passed"])

    @unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "customers.csv")), "sample data not generated")
    def test_shuffled_firmographics_fail_the_backtest(self):
        # reviewer's null test: firmographics shuffled against outcomes must not pass
        cust, lost = read_csv(os.path.join(SAMPLE, "customers.csv")), read_csv(os.path.join(SAMPLE, "lost_deals.csv"))
        feat = ["industry", "sub_industry", "naics", "employees", "country", "state", "funding_stage",
                "company_type", "use_case", "tech_stack", "gtm_share_pct"]
        for seed in (0, 1):
            rng = random.Random(seed)
            allf = [{k: r[k] for k in feat} for r in cust + lost]
            rng.shuffle(allf)
            for r, f in zip(cust + lost, allf):
                r.update(f)
            customers = [m.normalise(r) for r in cust]
            lost_recs = [m.normalise(r) for r in lost]
            recs, _ = m.label_training(customers, lost_recs, RULES, m.DEFAULTS)
            bt = m.backtest(recs, m.DEFAULTS)
            self.assertFalse(bt["passed"], seed)
            self.assertEqual(len(bt["shuffled_retention_gaps"]), 5)


class Inputs(unittest.TestCase):
    def test_prefixed_dollar_amounts(self):
        # A$, C$, US$ ... as non-US CRM exports write them; an unknown prefix stays unreadable
        for v, x in (("A$339,608.62", 339608.62), ("AU$1,200", 1200.0), ("C$5", 5.0), ("CA$ 5", 5.0),
                     ("US$1,200.50", 1200.5), ("NZ$10", 10.0), ("HK$10", 10.0), ("S$10", 10.0), ("SG$10", 10.0),
                     ("MX$10", 10.0), ("R$10", 10.0), ("a$7", 7.0), ("$1,200", 1200.0)):
            self.assertEqual(m.num(v), x, v)
        for v in ("ZZ$5", "X$5"):
            self.assertIsNone(m.num(v), v)

    def test_employee_bands(self):
        self.assertEqual(m.parse_count("51-200"), 125.5)
        self.assertEqual(m.parse_count("1,000+"), 1000)
        self.assertEqual(m.parse_count("5001 - 10000"), 7500.5)
        self.assertEqual(m.size_band("51-200"), "50-199")
        self.assertEqual(m.size_band("1,200"), "1,000-4,999")
        self.assertIsNone(m.size_band("unknown"))

    def test_exclusion_works_on_banded_employees(self):
        self.assertIn("under", m.excluded_by(rec(employees="1-9"), [{"field": "employees", "lt": 10}]))

    def test_exclusion_only_from_rules(self):
        r = rec(industry="Marketing agency", employees="8")
        self.assertEqual(m.excluded_by(r, []), "")
        self.assertIn("industry", m.excluded_by(r, [{"field": "industry", "in": ["marketing agency"]}]))
        self.assertIn("under", m.excluded_by(r, [{"field": "employees", "lt": 10}]))

    def test_no_status_column_warns_and_ignores_churn_reasons(self):
        customers, _ = build("Timing")
        recs, notes = m.label_training(customers, [], RULES, m.DEFAULTS, has_status=False)
        self.assertEqual(notes["churned"], 0)
        self.assertTrue(any("no status column" in w for w in notes["warnings"]))

    def test_no_status_column_cli_warns(self):
        with tempfile.TemporaryDirectory() as d:
            c = os.path.join(d, "c.csv")
            write_csv(c, read_csv(os.path.join(FIX, "timing_customers.csv")), drop=("status",))
            r = run(os.path.join(d, "o"), c, os.path.join(FIX, "timing_prospects.csv"))
            self.assertEqual(r.returncode, 0, r.stdout)
            text = report(os.path.join(d, "o"))
            self.assertIn("no status column", text)
            self.assertIn("Churn reasons are not used", text)

    def test_more_reasons_map(self):
        for r, g in (("Pricing", "partial_fit"), ("Too expensive", "partial_fit"), ("Lost to incumbent", "situational"),
                     ("Status quo", "situational"), ("Product didn't integrate with SAP", "partial_fit")):
            self.assertEqual(m.reason_group(r, RULES)[0], g, r)

    def test_no_outcome_with_status_uses_retention(self):
        customers, _ = build("Timing")
        for c in customers:
            c.pop("nrr_pct", None)
        recs, notes = m.label_training(customers, [], RULES, m.DEFAULTS)
        self.assertEqual(notes["outcome_field"], "retention")
        self.assertEqual(sum(1 for r in recs if r["kind"] == "best"), 40)

    def test_lifetime_revenue_is_the_outcome_when_no_nrr_or_arr(self):
        customers, _ = build("Timing")
        for i, c in enumerate(customers):
            c.pop("nrr_pct", None)
            c.pop("arr", None)
            c["lifetime_revenue"] = str(1000 * (i + 1))
        recs, notes = m.label_training(customers, [], RULES, m.DEFAULTS)
        self.assertEqual(notes["outcome_field"], "lifetime_revenue")
        active = [c for c in customers if (c.get("status") or "active").lower() not in ("churned", "cancelled", "lost")]
        top = sorted(active, key=lambda c: float(c["lifetime_revenue"]), reverse=True)[:round(len(active) * 0.4)]
        self.assertEqual(sorted(r["rec"]["company"] for r in recs if r["kind"] == "best"),
                         sorted(c["company"] for c in top))

    def test_revenue_column_aliases(self):
        for h in ("Lifetime revenue", "total_revenue", "LTV"):
            self.assertEqual(m.canonical_field(m.norm_header(h)), "lifetime_revenue", h)
        self.assertNotEqual(m.canonical_field(m.norm_header("Revenue")), "lifetime_revenue")

    def test_ranking_never_uses_file_order(self):
        customers, _ = build("Timing")
        a, _ = m.label_training(customers, [], RULES, m.DEFAULTS)
        b, _ = m.label_training(list(reversed(customers)), [], RULES, m.DEFAULTS)
        self.assertEqual(sorted(r["rec"]["company"] for r in a if r["kind"] == "best"),
                         sorted(r["rec"]["company"] for r in b if r["kind"] == "best"))

    def test_no_outcome_and_no_status_exits_with_json_error(self):
        with tempfile.TemporaryDirectory() as d:
            rows = read_csv(os.path.join(FIX, "timing_customers.csv"))
            c = os.path.join(d, "c.csv")
            write_csv(c, rows, drop=("status", "nrr_pct"))
            r = run(os.path.join(d, "o"), c, os.path.join(FIX, "timing_prospects.csv"))
            self.assertEqual(r.returncode, 1)
            self.assertIn("outcome", json.loads(r.stdout)["error"])

    def test_missing_file_is_a_json_error(self):
        with tempfile.TemporaryDirectory() as d:
            r = run(os.path.join(d, "o"), os.path.join(d, "nope.csv"), os.path.join(FIX, "timing_prospects.csv"))
            self.assertEqual(r.returncode, 1)
            self.assertIn("error", json.loads(r.stdout))
            self.assertNotIn("Traceback", r.stderr)

    def test_unparseable_values_are_counted(self):
        recs = [m.normalise({"employees": "lots", "nrr_pct": "n/a"}), m.normalise({"employees": "51-200", "nrr_pct": "110"})]
        fails = m.parse_failures(recs, "customers")
        self.assertEqual(fails["customers.employees"], 1)
        self.assertEqual(fails["customers.nrr_pct"], 1)


class ConfigAndReport(unittest.TestCase):
    def test_unknown_config_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = os.path.join(d, "c.json")
            with open(cfg, "w") as fh:
                json.dump({"tier_cutoffs": {"tier1": 80}}, fh)
            r = run(os.path.join(d, "o"), os.path.join(FIX, "timing_customers.csv"),
                    os.path.join(FIX, "timing_prospects.csv"), config=cfg)
            self.assertEqual(r.returncode, 1)
            self.assertIn("tier_cutoffs", json.loads(r.stdout)["error"])

    def test_drop_attributes_removes_an_attribute(self):
        customers, lost = build("No real need")
        cfg = json.loads(json.dumps(m.DEFAULTS))
        recs, _ = m.label_training(customers, lost, RULES, cfg)
        self.assertIn("industry", [s["attr"] for s in m.select_attributes(recs, cfg)[0]])
        cfg["drop_attributes"] = ["industry"]
        self.assertNotIn("industry", [s["attr"] for s in m.select_attributes(recs, cfg)[0]])
        cfg["drop_attributes"] = ["employees"]   # by label
        self.assertNotIn("size_band", [s["attr"] for s in m.select_attributes(recs, cfg)[0]])

    def test_no_lost_report_says_win_rate_not_assessed(self):
        with tempfile.TemporaryDirectory() as d:
            r = run(d, os.path.join(FIX, "timing_customers.csv"), os.path.join(FIX, "timing_prospects.csv"))
            self.assertEqual(r.returncode, 0, r.stdout)
            text = report(d)
            self.assertIn("win-rate checks are not assessed", text)
            self.assertNotIn("Losses to a competitor", text)
            self.assertIn("The model is weak", text)   # no churn and no losses: nothing validates the tiers
            self.assertNotIn("rises with each tier: yes", text.split("Win rate")[-1])


class Domains(unittest.TestCase):
    def test_normalise(self):
        for raw in ("https://www.X.com/", "http://x.com/about?a=1", "WWW.x.com", "x.com.", "x.com:443", "jo@x.com",
                    " x.com "):
            self.assertEqual(m.norm_domain(raw), "x.com", raw)
        self.assertEqual(m.norm_domain(""), "")
        self.assertEqual(m.norm_domain(None), "")

    def test_free_mail(self):
        for d in ("gmail.com", "https://www.Yahoo.co.uk/", "outlook.com", "hotmail.fr", "live.com", "icloud.com",
                  "aol.com", "proton.me", "protonmail.com", "gmx.de", "yandex.ru", "mail.ru", "qq.com", "163.com"):
            self.assertTrue(m.is_free_mail(d), d)
        for d in ("gmailtools.com", "live.example", "outlookhq.io", "acme.com", "", "mail.example"):
            self.assertFalse(m.is_free_mail(d), d)

    def test_exclude_rules_compare_normalised_domains(self):
        rule = [{"field": "domain", "in": ["x.com"]}]
        self.assertIn("domain", m.excluded_by(rec(domain="https://www.X.com/"), rule))
        self.assertEqual(m.excluded_by(rec(domain="y.com"), rule), "")
        self.assertIn("under", m.excluded_by(rec(employees="1-9"), [{"field": "headcount", "lt": 10}]))
        # a rule written with a URL matches a bare domain too, and a column alias works as the field
        self.assertIn("domain", m.excluded_by(rec(domain="x.com"), [{"field": "website", "in": ["http://www.x.com/"]}]))

    def test_precedence(self):
        cfg = json.loads(json.dumps(m.DEFAULTS))
        cfg["competitor_domains"] = ["rival.example"]
        cfg["exclude"] = [{"field": "employees", "lt": 10}]
        cases = [(rec(domain="https://app.rival.example/", employees="5"), 0.9, ("Excluded", "Competitor: excluded")),
                 (rec(domain="gmail.com", employees="5"), 0.9, ("Excluded", "employees under 10")),
                 (rec(domain="gmail.com", employees="50"), 0.1, ("Check record", "")),
                 (rec(domain="acme.example", employees="50"), 0.1, ("Enrich first", "")),
                 (rec(domain="acme.example", employees="50"), 0.9, ("Tier 1", ""))]
        for p, conf, want in cases:
            self.assertEqual(m.prospect_tier(p, 80, conf, cfg), want, p)

    def test_cli_free_mail_and_competitor(self):
        c, l = os.path.join(FIX, "timing_customers.csv"), os.path.join(FIX, "timing_lost.csv")
        base = read_csv(os.path.join(FIX, "timing_prospects.csv"))
        extra = [{"prospect_id": "PF", "company": "Freeco", "industry": "", "country": "", "employees": "",
                  "funding_stage": "", "domain": "gmail.com"},
                 {"prospect_id": "PC", "company": "Rival", "industry": "A", "country": "US", "employees": "300",
                  "funding_stage": "Series B", "domain": "https://www.Rival.example/"}]
        with tempfile.TemporaryDirectory() as d:
            p0, p1, cfg = (os.path.join(d, n) for n in ("p0.csv", "p1.csv", "c.json"))
            write_csv(p1, [dict(r, domain="") for r in base] + extra)
            with open(cfg, "w") as fh:
                json.dump({"competitor_domains": ["rival.example"]}, fh)
            r = run(os.path.join(d, "o1"), c, p1, lost=l, config=cfg)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rows = {x["prospect_id"]: x for x in read_csv(os.path.join(d, "o1", "scored_prospects.csv"))}
            self.assertEqual((rows["PF"]["tier"], rows["PC"]["tier"]), ("Check record", "Excluded"))
            self.assertEqual(rows["PC"]["excluded_because"], "Competitor: excluded")
            self.assertIn("free-mail", rows["PF"]["suggested_routing"])
            # neither row changes the enrichment plan: same plan as a run without them
            with open(os.path.join(d, "o1", "icp_model.json")) as fh:
                e1 = json.load(fh)["enrichment"]
            write_csv(p0, [dict(r, domain="") for r in base])
            self.assertEqual(run(os.path.join(d, "o2"), c, p0, lost=l).returncode, 0)
            with open(os.path.join(d, "o2", "icp_model.json")) as fh:
                e2 = json.load(fh)["enrichment"]
            self.assertEqual(e1, e2)
            text = report(os.path.join(d, "o1"))
            self.assertIn("free-mail domain: 1", text)
            self.assertIn("Competitor: excluded: 1", text)


class BacktestDescriptives(unittest.TestCase):
    def test_medians_per_tier(self):
        customers, lost = build("No real need")
        for i, c in enumerate(customers):
            c["sales_cycle_days"] = str(30 + i)
            c["arr"] = str(1000 * (i + 1))
        recs, _ = m.label_training(customers, lost, RULES, m.DEFAULTS)
        bt = m.backtest(recs, m.DEFAULTS)
        rows = {r["tier"]: r for r in bt["tiers"]}
        for r in rows.values():
            self.assertIn("median_cycle_days_won", r)
            self.assertIn("median_won_deal_size", r)
        filled = [r for r in rows.values() if r["wins"]]
        self.assertTrue(all(r["median_cycle_days_won"] is not None for r in filled))
        self.assertTrue(all(r["median_won_deal_size"] is not None for r in filled))
        self.assertEqual(bt["descriptives_assessed"], {"sales_cycle_days": True, "won_deal_size": True})

    def test_median_values(self):
        recs = [{"rec": {"sales_cycle_days": str(d), "arr": str(a)}, "kind": "best", "won": 1, "retained": 1}
                for d, a in ((10, 100), (20, 300), (60, 200))]
        recs.append({"rec": {"sales_cycle_days": "999", "amount": "9999"}, "kind": "lost:not_fit", "won": 0,
                     "retained": None})
        rows = m.tier_rows(recs, {0: 80, 1: 80, 2: 80, 3: 80}, m.DEFAULTS)
        self.assertEqual((rows[0]["median_cycle_days_won"], rows[0]["median_won_deal_size"]), (20, 200))

    def test_not_assessed_without_columns(self):
        # the timing fixture also has no domain column
        with tempfile.TemporaryDirectory() as d:
            r = run(d, os.path.join(FIX, "timing_customers.csv"), os.path.join(FIX, "timing_prospects.csv"),
                    lost=os.path.join(FIX, "timing_lost.csv"))
            self.assertEqual(r.returncode, 0, r.stdout)
            text = report(d)
            self.assertIn("Median sales cycle of won deals by tier: not assessed", text)
            self.assertIn("Median won deal size by tier: not assessed", text)
            self.assertIn("Free-mail and competitor domains: not assessed: no domain column", text)
            self.assertNotIn("free-mail domain: 0", text)
            self.assertNotIn("None", text)


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "customers.csv")), "sample data not generated")
class EndToEndNewChecks(unittest.TestCase):
    def test_sample_run_fires_the_new_checks(self):
        pros = read_csv(os.path.join(SAMPLE, "prospects.csv"))
        url = next(p["domain"] for p in pros if p["domain"].startswith("https://"))
        with tempfile.TemporaryDirectory() as d:
            cfg = os.path.join(d, "c.json")
            with open(cfg, "w") as fh:
                json.dump({"competitor_domains": [m.norm_domain(url)]}, fh)
            r = run(d, os.path.join(SAMPLE, "customers.csv"), os.path.join(SAMPLE, "prospects.csv"),
                    lost=os.path.join(SAMPLE, "lost_deals.csv"), config=cfg)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rows = read_csv(os.path.join(d, "scored_prospects.csv"))
            self.assertGreater(sum(1 for x in rows if x["tier"] == "Check record"), 0)
            self.assertEqual([x["excluded_because"] for x in rows if x["domain"] == url], ["Competitor: excluded"])
            text = report(d)
            self.assertIn("Median sales cycle of won deals by tier: Tier 1", text)
            self.assertIn("Median won deal size by tier: Tier 1", text)
            self.assertNotIn("None", text)


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "customers.csv")), "sample data not generated")
class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = cls.tmp.name
        cls.proc = run(cls.out, os.path.join(SAMPLE, "customers.csv"), os.path.join(SAMPLE, "prospects.csv"),
                       lost=os.path.join(SAMPLE, "lost_deals.csv"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_sample_run(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        with open(os.path.join(self.out, "icp_model.json")) as fh:
            model = json.load(fh)
        self.assertTrue(3 <= len(model["attributes"]) <= 5)
        self.assertTrue(model["backtest"]["passed"])
        self.assertTrue(model["backtest"]["fit_failures_fall_with_tier"])
        rows = read_csv(os.path.join(self.out, "scored_prospects.csv"))
        self.assertEqual(len(rows), 200)
        self.assertTrue(all(0 <= float(r["fit_score"]) <= 100 for r in rows))
        self.assertTrue(all(r["reasons"] for r in rows if r["data_confidence"] != "0.0"))
        text = report(self.out)
        for section in ("## Data check", "## The ICP", "## Backtest", "## Enrichment plan", "## Recommendation candidates"):
            self.assertIn(section, text)
        self.assertIn("attributes were chosen and weighted inside each fold", text)
        self.assertNotIn("The model is weak", text)

    def test_report_labels_thresholds(self):
        text = report(self.out)
        for needle in ("Tier 1 at 70 [pack default]", "15-35% [vendor", "under 60% [pack default]",
                       "data confidence under 0.5 [pack default]", "30 won deals [vendor"):
            self.assertIn(needle, text)

    def test_first_recommendation_uses_suggested_cutoffs(self):
        with open(os.path.join(self.out, "icp_model.json")) as fh:
            model = json.load(fh)
        cut = model["suggested_cutoffs"]
        rows = read_csv(os.path.join(self.out, "scored_prospects.csv"))
        if cut:
            n = sum(1 for r in rows if r["tier"].startswith("Tier") and float(r["fit_score"]) >= cut["tier1"])
        else:
            n = sum(1 for r in rows if r["tier"] == "Tier 1")
        self.assertIn(f"Work the {n} Tier 1 prospects first", model["recommendations"][0]["what"])

    def test_xlsx_input(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(SAMPLE, "prospects.csv")
            wb = openpyxl.Workbook()
            ws = wb.active
            with open(src, newline="") as fh:
                for row in csv.reader(fh):
                    ws.append(row)
            x = os.path.join(d, "prospects.xlsx")
            wb.save(x)
            self.assertEqual(len(m.read_table(x)[0]), 200)


if __name__ == "__main__":
    unittest.main()
