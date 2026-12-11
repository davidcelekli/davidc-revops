#!/usr/bin/env python3
"""Routing, engagement scale and recalibration checks taken from the RevOps wiki (lead lifecycle, the
lead and account routing spec, owned-account leads misrouted, stale scoring model).
Run: python3 -m unittest test_wiki_routing.py (from this folder)."""

import csv
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import icp_score as m  # noqa: E402
from test_icp_score import read_csv, report  # noqa: E402
from test_ranking_checks import prospect, run, world  # noqa: E402

PERSON_ROUTES = ("AE now", "SDR outbound", "SDR follow-up", "qualification check")


def scored(d, prospects, extra=(), customer_extra=None, config=None):
    c, p, l = world(d, prospects, customer_extra=customer_extra)
    out = os.path.join(d, "o")
    args = list(extra)
    if config is not None:
        cfg = os.path.join(d, "config.json")
        with open(cfg, "w") as fh:
            json.dump(config, fh)
        args += ["--config", cfg]
    r = run(out, c, p, lost=l, extra=args)
    if r.returncode != 0:
        raise AssertionError(r.stdout + r.stderr)
    return out, read_csv(os.path.join(out, "scored_prospects.csv"))


class SharedEngagementScale(unittest.TestCase):
    """The pack's one engagement scale, shared with revops-territories (same vectors in its tests)."""

    def test_vectors(self):
        cases = [(0, "low"), (33.9, "low"), (34, "medium"), (66.9, "medium"), (67, "high"), (100, "high"),
                 ("warm", "medium"), ("Hot", "high"), ("", None)]
        for v, want in cases:
            self.assertEqual(m.engagement_level(v), want, repr(v))

    def test_unit_scale(self):
        scale = m.engagement_scale(["0.5", "0.2", "1", "high"])
        self.assertEqual(scale, 100.0)
        self.assertEqual(m.engagement_level("0.5", scale), "medium")
        self.assertEqual(m.engagement_scale(["0.5", "40"]), 1.0)

    def test_medium_cells(self):
        self.assertEqual(m.route("Tier 1", "medium", False), "SDR follow-up")
        self.assertEqual(m.route("Tier 2", "medium", False), "nurture")
        self.assertEqual(m.quadrant("Tier 2", "medium"), "high fit, medium engagement")


class IntentIsATiebreaker(unittest.TestCase):
    def test_intent_is_not_engagement(self):
        with tempfile.TemporaryDirectory() as d:
            _, rows = scored(d, [prospect("P1", industry="Retail", employees="20", country="DE", intent="high")])
        self.assertEqual(rows[0]["tier"], "Tier 3")
        self.assertEqual(rows[0]["engagement"], "")
        self.assertEqual(rows[0]["intent"], "high")
        self.assertNotIn(rows[0]["suggested_routing"], PERSON_ROUTES)

    def test_low_fit_never_goes_to_a_person(self):
        # routing spec R06: low fit -> nurture or self-serve, no person, however engaged
        for eng in ("high", "medium", "low", ""):
            for intent in ("high", ""):
                self.assertTrue(m.route("Tier 3", eng or None, False, intent=intent or None).startswith("self-serve"),
                                (eng, intent))
        with tempfile.TemporaryDirectory() as d:
            _, rows = scored(d, [prospect("P1", industry="Retail", employees="20", country="DE",
                                          engagement="high", intent="high")])
        self.assertEqual(rows[0]["tier"], "Tier 3")
        self.assertNotIn(rows[0]["suggested_routing"], PERSON_ROUTES)
        self.assertEqual(rows[0]["routing_rule"], "R06 low fit")

    def test_intent_alone_does_not_trigger_outreach(self):
        self.assertEqual(m.route("Tier 2", None, False, intent="high"), "nurture")
        self.assertEqual(m.route("Tier 2", "low", False, intent="high"), "nurture")

    def test_intent_breaks_ties_in_the_order(self):
        with tempfile.TemporaryDirectory() as d:
            _, rows = scored(d, [prospect("P1", intent="low"), prospect("P2", intent="high"), prospect("P3")])
        same = [r["prospect_id"] for r in rows if r["tier"] == "Tier 1"]
        self.assertEqual(same, ["P2", "P1", "P3"])


class OwnershipAwareRouting(unittest.TestCase):
    def test_owned_tier1_never_goes_to_sdr(self):
        with tempfile.TemporaryDirectory() as d:
            _, rows = scored(d, [prospect("P1", owner="Dana Reyes", owner_role="AE", engagement="low"),
                                 prospect("P2", owner="", engagement="low")])
        by = {r["prospect_id"]: r for r in rows}
        self.assertEqual(by["P1"]["tier"], "Tier 1")
        self.assertEqual(by["P1"]["suggested_routing"], "account owner: Dana Reyes (AE)")
        self.assertEqual(by["P1"]["routing_rule"], "R04 owned account")
        self.assertEqual(by["P2"]["suggested_routing"], "SDR outbound")
        self.assertEqual(by["P2"]["routing_rule"], "R08 fit, unowned")

    def test_open_opportunity_goes_to_its_owner_first(self):
        with tempfile.TemporaryDirectory() as d:
            _, rows = scored(d, [prospect("P1", owner="Dana Reyes", open_opportunity="yes", engagement="high"),
                                 prospect("P2", industry="Retail", employees="20", country="DE",
                                          owner="Sam Lee", open_opportunity="OPP-7")])
        by = {r["prospect_id"]: r for r in rows}
        self.assertEqual(by["P1"]["suggested_routing"], "opportunity owner: Dana Reyes")
        self.assertEqual(by["P1"]["routing_rule"], "R01 open opportunity")
        self.assertEqual(by["P2"]["routing_rule"], "R01 open opportunity")   # rule order beats low fit

    def test_existing_customer_lane(self):
        self.assertEqual(m.route(m.EXISTING, "high", False, expansion="same team"),
                         "CSM: expansion of the current agreement")
        self.assertEqual(m.route(m.EXISTING, None, False, expansion="new product"),
                         "account executive: new team or product")
        self.assertEqual(m.route(m.EXISTING, None, False), "account owner: expansion")

    def test_routing_rule_without_owner_columns(self):
        with tempfile.TemporaryDirectory() as d:
            _, rows = scored(d, [prospect("P1", engagement="high")])
        self.assertEqual(rows[0]["suggested_routing"], "AE now")
        self.assertEqual(rows[0]["routing_rule"], "R07 fit, engaged")


class ProductQualifiedAccounts(unittest.TestCase):
    def test_pqa_sends_fit_account_to_sales_assist(self):
        self.assertEqual(m.route("Tier 2", None, False, pqa=True), "sales assist: product-qualified account")
        self.assertTrue(m.route("Tier 3", None, False, pqa=True).startswith("self-serve"))

    def test_pqa_column(self):
        with tempfile.TemporaryDirectory() as d:
            _, rows = scored(d, [prospect("P1", pqa="yes"), prospect("P2", pqa="no")])
        by = {r["prospect_id"]: r for r in rows}
        self.assertEqual(by["P1"]["suggested_routing"], "sales assist: product-qualified account")
        self.assertEqual(by["P1"]["routing_rule"], "R07 product-qualified account")
        self.assertEqual(by["P2"]["suggested_routing"], "SDR outbound")


class OutOfTimeCheck(unittest.TestCase):
    def test_not_assessed_without_dates(self):
        with tempfile.TemporaryDirectory() as d:
            out, _ = scored(d, [prospect("P1")])
            model = json.load(open(os.path.join(out, "icp_model.json")))
            self.assertEqual(model["out_of_time"]["verdict"], "not assessed")
            self.assertIsNone(model["model_tested_on"])
            self.assertIn("Out-of-time check", report(out))

    def test_recent_wins_outside_the_profile_are_flagged(self):
        # 12 recent wins all look like the poor-fit profile: the older model would not have put them in Tier 1-2
        recent = [{"account_id": f"N{i}", "company": f"New{i}", "domain": f"new{i}.example", "industry": "Retail",
                   "employees": "20", "country": "DE", "nrr_pct": "100", "status": "active",
                   "start_date": "2026-10-15"} for i in range(12)]
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, [prospect("P1")], customer_extra=recent)
            rows = read_csv(c)
            for r in rows:
                if not r.get("start_date"):
                    r["start_date"] = "2025-03-01"
            with open(c, "w", newline="") as fh:
                w = csv.DictWriter(fh, list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            out = os.path.join(d, "o")
            r = run(out, c, p, lost=l)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            model = json.load(open(os.path.join(out, "icp_model.json")))
            oot = model["out_of_time"]
            self.assertEqual(oot["recent_wins"], 12)
            self.assertEqual(oot["recent_wins_tier12"], 0.0)
            self.assertEqual(oot["verdict"], "drifting")
            self.assertEqual(model["model_tested_on"], "2026-10-15")
            self.assertEqual(model["retest_by"], "2027-01-13")
            self.assertIn("Recalibrate", report(out))


class ExtraAttributes(unittest.TestCase):
    def test_domain_measure_can_be_added(self):
        # a domain measure (clients managed) that separates good from poor fit is offered to the model
        with tempfile.TemporaryDirectory() as d:
            c, p, l = world(d, [prospect("P1", clients_managed="400")])
            rows = read_csv(c)
            for r in rows:
                r["clients_managed"] = "500" if r["industry"] == "Fintech" else "5"
            lrows = read_csv(l)
            for r in lrows:
                r["clients_managed"] = "450" if r["industry"] == "Fintech" else "8"
            for path, data in ((c, rows), (l, lrows)):
                with open(path, "w", newline="") as fh:
                    w = csv.DictWriter(fh, list(data[0]))
                    w.writeheader()
                    w.writerows(data)
            cfg = os.path.join(d, "config.json")
            with open(cfg, "w") as fh:
                json.dump({"extra_attributes": ["clients_managed"]}, fh)
            out = os.path.join(d, "o")
            r = run(out, c, p, lost=l, extra=["--config", cfg])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            model = json.load(open(os.path.join(out, "icp_model.json")))
            cands = {x["attr"] for x in model["all_candidates"]}
            self.assertIn("extra:clients_managed", cands)
            iv = next(x["iv"] for x in model["all_candidates"] if x["attr"] == "extra:clients_managed")
            self.assertGreater(iv, 0.1)


class EarlyStageLens(unittest.TestCase):
    def test_early_stage_uses_tiers_as_a_beachhead_hypothesis(self):
        # no churn and no lost deals: the backtest can't pass. Early-stage teams still run one written ICP.
        with tempfile.TemporaryDirectory() as d:
            c, p, _l = world(d, [prospect("P1")])
            rows = [r for r in read_csv(c) if r["status"] == "active"]
            with open(c, "w", newline="") as fh:
                w = csv.DictWriter(fh, list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            cfg = os.path.join(d, "config.json")
            with open(cfg, "w") as fh:
                json.dump({"company_stage": "early"}, fh)
            out = os.path.join(d, "o")
            r = run(out, c, p, extra=["--config", cfg])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            model = json.load(open(os.path.join(out, "icp_model.json")))
            whats = [x["what"] for x in model["recommendations"]]
            self.assertNotIn("Do not route on these tiers yet", whats)
            self.assertTrue(any(w.startswith("Use the tiers as a written beachhead hypothesis") for w in whats), whats)
            r = run(os.path.join(d, "o2"), c, p)
            whats = [x["what"] for x in json.load(open(os.path.join(d, "o2", "icp_model.json")))["recommendations"]]
            self.assertIn("Do not route on these tiers yet", whats)


if __name__ == "__main__":
    unittest.main()
