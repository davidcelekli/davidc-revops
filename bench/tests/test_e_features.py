"""Feature value checks: the world oracles (bench/gen/oracles.py) and the key builders that use them
(deal-journeys conversion by type and engagement, pipeline totals, dashboard KPI tiles, pack content).

Expected values below are worked by hand from the method docs on a five-deal world, never from the builders.
"""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(BENCH, "gen"))
import keys  # noqa: E402
import oracles as orc  # noqa: E402
import plan_plants  # noqa: E402
import validate  # noqa: E402


def act(i, oid, acc, day, typ, direction="outbound", contact="C1"):
    return {"id": f"ACT{i:03d}", "opportunity_id": oid, "account_id": acc, "contact_id": contact, "date": day,
            "type": typ, "direction": direction, "employee_id": "E1", "subject": None}


def ev(oid, stage, day):
    return {"opportunity_id": oid, "stage": stage, "entered_date": day}


def opp(oid, acc, typ, status, created, close, amount=1000.0, currency="USD", loss_reason=None):
    return {"id": oid, "account_id": acc, "type": typ, "status": status, "created_date": created,
            "close_date": close, "amount": amount, "currency": currency, "loss_reason": loss_reason}


def mini_world():
    """As of 2026-11-30, fiscal year from January: closed window 2025-10-01..2026-09-30, quarter 2026-Q4."""
    return {
        "company": {"slug": "minimo", "as_of": "2026-11-30", "fy_start_month": 1, "home_currency": "USD",
                    "fx_to_home": {"USD": 1.0, "EUR": 1.1}, "motion": "plg", "model": "subscription",
                    "era": "scale_up", "size_band": "small", "crm_style": "SF", "currencies": ["USD", "EUR"],
                    "archetype": "plg_freemium", "crm": {"stage_labels": {"B": "Stage B"}}},
        "stages": [{"name": "A", "order": 1, "is_closed": False, "is_won": False},
                   {"name": "B", "order": 2, "is_closed": False, "is_won": False},
                   {"name": "C", "order": 3, "is_closed": False, "is_won": False},
                   {"name": "Closed Won", "order": 4, "is_closed": True, "is_won": True},
                   {"name": "Closed Lost", "order": 5, "is_closed": True, "is_won": False}],
        "opportunities": [
            opp("O1", "A1", "new", "won", "2026-01-01", "2026-03-01"),
            opp("O2", "A2", "new", "lost", "2026-02-01", "2026-04-01", loss_reason="No decision"),
            opp("O3", "A3", "expansion", "won", "2026-05-01", "2026-06-01"),
            opp("O4", "A4", "renewal", "lost", "2025-03-01", "2025-06-01"),       # closed before the window
            opp("O5", "A5", "new", "open", "2026-10-01", "2026-12-20"),
            opp("O6", "A6", "new", "won", "2026-10-05", "2026-11-15", amount=1000.0, currency="EUR"),
            opp("O7", "A7", "new", "won", "2027-01-01", "2027-02-01"),            # created after as-of
        ],
        "stage_events": [
            ev("O1", "A", "2026-01-01"), ev("O1", "B", "2026-01-10"), ev("O1", "C", "2026-01-20"),
            ev("O1", "Closed Won", "2026-03-01"),
            ev("O2", "A", "2026-02-01"), ev("O2", "B", "2026-02-15"), ev("O2", "Closed Lost", "2026-04-01"),
            ev("O3", "A", "2026-05-01"), ev("O3", "C", "2026-05-10"), ev("O3", "Closed Won", "2026-06-01"),
            ev("O3", "B", "2026-06-05"),                                             # after close: dropped
            ev("O4", "A", "2025-03-01"), ev("O4", "Closed Lost", "2025-06-01"),
            ev("O5", "A", "2026-10-01"), ev("O5", "B", "2026-10-20"),
            ev("O6", "A", "2026-10-05"), ev("O6", "Closed Won", "2026-11-15"),
        ],
        "activities": [
            act(1, "O1", "A1", "2026-01-02", "email", "outbound", "C1"),
            act(2, "O1", "A1", "2026-01-02", "call", "inbound", "C2"),
            act(3, "O1", "A1", "2026-01-05", "note", "outbound", "C1"),
            act(4, "O1", "A1", "2026-01-15", "demo", "outbound", "C3"),
            act(5, None, "A1", "2026-01-20", "call", "inbound", None),               # account-only: O1's
            act(6, "O1", "A1", "2026-03-05", "email", "outbound", "C1"),             # after close: dropped
            act(7, "O1", "A1", "2025-12-30", "email", "outbound", "C4"),             # before created: dropped
        ],
        "targets": [{"period": "2026-Q4", "owner_id": None, "metric": "bookings", "target": 5000.0,
                     "currency": "USD"},
                    {"period": "2026-Q4", "owner_id": "E1", "metric": "bookings", "target": 2500.0,
                     "currency": "USD"}],
        "calls": [{"id": "CALL1"}, {"id": "CALL2"}, {"id": "CALL3"}],
        "prospects": [{"id": f"P{i}"} for i in range(1234)],
        "plants": [],
    }


class DealJourneysOracle(unittest.TestCase):
    def setUp(self):
        self.dj = orc.DealJourneys(mini_world())

    def test_scope_and_stage_labels(self):
        self.assertNotIn("O7", self.dj.deals)
        self.assertEqual(self.dj.order, ["A", "Stage B", "C"])
        self.assertEqual([d for d in sorted(self.dj.deals) if self.dj.in_scope(self.dj.deals[d])],
                         ["O1", "O2", "O3", "O5"])   # O6 closed in the current quarter: out of the window
        self.assertEqual([s for s, _ in self.dj.hist["O3"]], ["A", "C"])   # the after-close entry is dropped

    def test_conversion_by_type(self):
        # new business: O1 reached A, B, C; O2 reached A, B -> A 2/2, B 1/2 (O6 closed in 2026-Q4: out of the
        # window). Expansion: O3 entered A and C, so it reached B by skipping it -> A 1/1, B 1/1
        self.assertEqual(self.dj.conversion_by_type(), [
            ("Expansion", "A", 1, 1, 1.0), ("Expansion", "Stage B", 1, 1, 1.0),
            ("New business", "A", 2, 2, 1.0), ("New business", "Stage B", 2, 1, 0.5)])

    def test_engagement_of_one_deal(self):
        v = self.dj.engagement("O1")
        # kept: 01-02 email C1, 01-02 call C2, 01-05 note C1, 01-15 demo C3, 01-20 account-only call (no contact)
        self.assertEqual(v["touchpoints"], 5)
        self.assertEqual(v["communications"], 4)          # a note is a touchpoint only
        self.assertEqual(v["meetings"], 1)                # demo is a meeting
        self.assertEqual(v["contacts_engaged"], 3)
        # communication days 01-02, 01-15, 01-20: gaps 13 and 5
        self.assertEqual(v["median_gap_days"], 9)
        self.assertEqual(v["max_gap_days"], 13)
        # created 01-01 -> 01-02 -> 01-15 -> 01-20 -> close 03-01: 1, 13, 5, 40
        self.assertEqual(v["longest_silence_days"], 40)
        self.assertEqual(v["days_since_last_comm"], 40)
        # stage entries 01-01, 01-10, 01-20: 9 and 10 days
        self.assertEqual(v["median_days_between_stage_changes"], 9.5)

    def test_blank_gap_without_two_communication_days(self):
        v = self.dj.engagement("O5")
        self.assertEqual(v["touchpoints"], 0)
        self.assertIsNone(v["median_gap_days"])
        self.assertIsNone(v["days_since_last_comm"])
        self.assertEqual(v["longest_silence_days"], 60)   # created 10-01 to as-of 11-30, no communication


class PipelineOracle(unittest.TestCase):
    def test_totals(self):
        t = orc.pipeline_totals(mini_world())
        self.assertEqual(t["period"], "2026-Q4")
        self.assertEqual(t["won_qtd"], 1100.0)           # O6: EUR 1000 x 1.1, closed 2026-11-15
        self.assertEqual(t["target"], 5000.0)            # the team row, not the rep's
        # window 2025-10-01..2026-09-30: O1, O3 won, O2 lost as a no-decision; O4 is outside
        self.assertEqual((t["won"], t["lost"], t["no_decision"], t["used_n"], t["used"]), (2, 0, 1, 3, "broad"))
        self.assertAlmostEqual(t["used_count"], 2 / 3)

    def test_fiscal_quarters(self):
        import datetime as dt
        self.assertEqual(orc.quarter_label(dt.date(2026, 11, 30), 2), "2027-Q4")
        self.assertEqual(orc.quarter_start(dt.date(2026, 11, 30), 2), dt.date(2026, 11, 1))
        self.assertEqual(orc.quarter_label(dt.date(2026, 11, 30), 7), "2027-Q2")


class Formats(unittest.TestCase):
    def test_numeral_abbrev(self):
        self.assertEqual(orc.numeral_abbrev(80265.1), "80.3k")
        self.assertEqual(orc.numeral_abbrev(3204911.9), "3.2m")
        self.assertEqual(orc.numeral_abbrev(52729741.2), "52.7m")
        self.assertIsNone(orc.numeral_abbrev(31345.5))   # 31.3455k: too close to the 31.35 half-way point
        self.assertIsNone(orc.numeral_abbrev(999990.0))  # would print 1000.0k

    def test_percent(self):
        self.assertEqual(orc.percent_1(44.68), "44.7%")
        self.assertIsNone(orc.percent_1(45.95))

    def test_pack_formats(self):
        self.assertEqual(orc.pack_money(80265.1, "$"), "$80k")
        self.assertEqual(orc.pack_money(1195968.51, "$"), "$1.20M")
        self.assertEqual(orc.pack_money(9300.75, "€"), "€9,301")
        self.assertIsNone(orc.pack_money(999700.0, "$"))  # $1000k or $1.00M: no check
        self.assertEqual(orc.pack_percent(28.77), "29%")
        self.assertIsNone(orc.pack_percent(28.5))
        self.assertEqual(orc.pack_count(1234), "1,234")


def plant(pid, skill, ft, record_ids=(), hint=None, cls="recall"):
    return {"id": pid, "skill": skill, "finding_type": ft, "class": cls, "record_ids": list(record_ids),
            "expected": {"handling": "", "hit": True, "value": None, "output_hint": hint, "known_gap": None},
            "margin": {}, "messy_kind": None, "archetype_tags": []}


class Builders(unittest.TestCase):
    def setUp(self):
        self.w = mini_world()
        self.K = keys.Ctx(self.w)
        with open(os.path.join(BENCH, "schema", "key.v1.json"), encoding="utf-8") as fh:
            self.schema = json.load(fh)

    def valid(self, checks):
        key = {"schema": "revops-bench.key.v1", "slug": "minimo", "as_of": "2026-11-30", "world_fingerprint": "x",
               "tags": self.K.tags, "checks": checks}
        self.assertEqual(validate.validate(key, self.schema), [])

    def test_conversion_checks(self):
        p = plant("minimo-DJ-conversion_by_type-01", "deal-journeys", "conversion_by_type")
        checks = {c["id"]: c for c in keys.dj_conversion_by_type(self.K, p)}
        self.valid(list(checks.values()))
        self.assertEqual(len(checks), 8)
        c = checks["minimo-DJ-conversion_by_type-01-New_business-Stage_B-conversion"]
        self.assertEqual(c["expect"], {"value": 0.5, "rel_tol": 0.005})
        self.assertEqual(c["locate"], {"kind": "csv_row", "match": {"group_by": "type", "group": "New business",
                                                                   "stage": "Stage B"}, "field": "conversion"})
        c = checks["minimo-DJ-conversion_by_type-01-New_business-Stage_B-counts"]
        self.assertEqual(c["locate"]["match"]["reached"], 2)
        self.assertEqual(c["locate"]["match"]["advanced"], 1)

    def test_engagement_checks(self):
        p = plant("minimo-DJ-engagement_variables-01", "deal-journeys", "engagement_variables", ["O1", "O5"])
        checks = {c["id"]: c for c in keys.dj_engagement(self.K, p)}
        self.valid(list(checks.values()))
        self.assertEqual(len(checks), 2 * len(orc.ENGAGEMENT_COLUMNS))
        c = checks["minimo-DJ-engagement_variables-01-O1-longest_silence_days"]
        self.assertEqual((c["class"], c["expect"]["value"]), ("numeric", 40))
        c = checks["minimo-DJ-engagement_variables-01-O1-median_days_between_stage_changes"]
        self.assertEqual(c["expect"]["value"], 9.5)
        c = checks["minimo-DJ-engagement_variables-01-O5-median_gap_days"]   # blank cell expected
        self.assertEqual(c["locate"]["match"], {"opportunity_id": "O5", "median_gap_days": None})
        self.assertEqual(c["expect"], {"hit": True})

    def test_engagement_out_of_scope_is_an_error(self):
        p = plant("minimo-DJ-engagement_variables-01", "deal-journeys", "engagement_variables", ["O4"])
        with self.assertRaises(keys.UnknownFinding):
            keys.dj_engagement(self.K, p)

    def test_pipeline_totals_checks(self):
        p = plant("minimo-PF-pipeline_totals-01", "pipeline-forecast", "pipeline_totals")
        checks = {c["id"]: c for c in keys.pf_totals(self.K, p)}
        self.valid(list(checks.values()))
        self.assertEqual(checks["minimo-PF-pipeline_totals-01-won_qtd"]["expect"]["value"], 1100)
        self.assertEqual(checks["minimo-PF-pipeline_totals-01-no_decision"]["locate"]["equals"], 1)
        self.assertEqual(checks["minimo-PF-pipeline_totals-01-used_count"]["expect"]["value"], 0.6667)

    def test_pack_content_only_when_the_pack_builds(self):
        built = plant("minimo-CC-pack_build-01", "claim-check", "pack_build", hint="pack run exit code 0",
                      cls="robust")
        refused = plant("minimo-CC-pack_build-02", "claim-check", "pack_build", hint="pack run exit code nonzero",
                        cls="robust")
        self.assertEqual(len(keys.cc_pack(self.K, refused)), 1)
        checks = {c["id"]: c for c in keys.cc_pack(self.K, built)}
        self.valid(list(checks.values()))
        # won 1,100 -> $1,100; target $5,000; 22%; win rate 67% of 3; 1,234 prospects
        self.assertEqual(keys.pack_claims(self.w), {"bookings_attainment": "22%", "bookings_qtd": "$1,100",
                                                    "bookings_target": "$5,000", "icp_scored": "1,234",
                                                    "win_rate": "67%", "win_rate_n": "3"})
        c = checks["minimo-CC-pack_build-01-md-bookings_qtd"]
        rx = c["locate"]["regex"]["# 2026-Q4 review"]
        import re
        # csv_row ends a cell at its first comma, so a figure with a comma is matched up to it
        self.assertRegex("| bookings_qtd | $1", rx)
        self.assertIsNone(re.search(rx, "| bookings_qtd | $12"))
        rx = checks["minimo-CC-pack_build-01-md-bookings_attainment"]["locate"]["regex"]["# 2026-Q4 review"]
        self.assertRegex("| bookings_attainment | 22% | ratio of [a] to [b]; x 100 | TRUE |", rx)
        self.assertIsNone(re.search(rx, "| bookings_attainment | 22% | ratio | FALSE |"))
        self.assertEqual(checks["minimo-CC-pack_build-01-all_true"]["class"], "decoy")

    def test_dashboard_kpi_checks(self):
        checks = {c["id"]: c for c in keys.generic_checks(self.K, ["pipeline-forecast", "call-notes"])}
        self.valid(list(checks.values()))
        rx = checks["minimo-DB-pipeline-kpi-bookings"]["locate"]["regex"][keys.HTML_HEAD]
        # the run's currency: the test world's home currency sign, and no other sign
        sign = {"USD": "$", "EUR": "€", "GBP": "£"}.get(self.K.w["company"]["home_currency"], "")
        self.assertRegex(f'<div class="kpi"><p class="kpi-value">{sign}1.1k</p><p class="kpi-target">', rx)
        for other in {"$", "€", "£", "JPY "} - {sign}:
            self.assertNotRegex(f'<div class="kpi"><p class="kpi-value">{other}1.1k</p>', rx)
        rx = checks["minimo-DB-pipeline-kpi-win_rate"]["locate"]["regex"][keys.HTML_HEAD]
        self.assertRegex('<div class="kpi"><p class="kpi-value">66.7%</p>', rx)
        rx = checks["minimo-DB-call-notes-kpi-calls"]["locate"]["regex"][keys.HTML_HEAD]
        self.assertRegex('<div class="kpi"><p class="kpi-value">3</p>', rx)
        self.assertNotRegex('<div class="kpi"><p class="kpi-value">33</p>', rx)


class Plan(unittest.TestCase):
    def test_type_slot_keeps_plan_indices(self):
        with open(os.path.join(BENCH, "roster.json"), encoding="utf-8") as fh:
            roster = json.load(fh)
        plans = [plan_plants.plan_for(i, co) for i, co in enumerate(roster["companies"])]
        no_type = {*plan_plants.NO_TYPE_COMPANIES, *(co["slug"] for co in roster["companies"] if co.get("no_type"))}
        typed = [p for p in plans if p["slug"] not in no_type]
        untyped = [p for p in plans if p["slug"] in no_type]
        self.assertEqual(len(untyped), len(no_type))
        for p in plans:
            fts = [e["finding_type"] for e in p["plants"]]
            want, other = ("no_type_column", "conversion_by_type") if p in untyped else \
                ("conversion_by_type", "no_type_column")
            self.assertIn(want, fts)
            self.assertNotIn(other, fts)
            self.assertEqual(fts[-2:], ["engagement_variables", "pipeline_totals"])
        # the type entry sits in the no_type_column slot: right after the second clean_path_decoy
        for p in plans:
            fts = [e["finding_type"] for e in p["plants"]]
            last_clean = max(i for i, f in enumerate(fts) if f == "clean_path_decoy")
            self.assertIn(fts[last_clean + 1], ("conversion_by_type", "no_type_column"))


if __name__ == "__main__":
    unittest.main()
