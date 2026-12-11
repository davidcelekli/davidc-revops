#!/usr/bin/env python3
"""Tests for data_audit.py. Run: python3 -m unittest -q (from this folder)."""

import csv
import datetime as dt
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_audit as m  # noqa: E402

ROOT = os.path.join(HERE, "..", "..", "..")
AS_OF = dt.date(2026, 11, 30)
FULL_EMAIL = re.compile(r"(?<![*])\b[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def rows(kind, *dicts):
    return [m.map_row({m.norm_header(k): str(v) for k, v in d.items()}, kind) for d in dicts]


STAGES = rows("stage",
              {"stage": "Discovery", "order": 1, "probability": 10, "is_closed": "false"},
              {"stage": "Qualification", "order": 2, "probability": 20, "is_closed": "false", "required_fields": "amount"},
              {"stage": "Proposal", "order": 3, "probability": 40, "is_closed": "false", "required_fields": "next_step"},
              {"stage": "Negotiation", "order": 4, "probability": 70, "is_closed": "false"},
              {"stage": "Closed Won", "order": 5, "probability": 100, "is_closed": "true", "is_won": "true"},
              {"stage": "Closed Lost", "order": 6, "probability": 0, "is_closed": "true", "is_won": "false"})


def opp(i, **kw):
    base = {"opportunity_id": f"O{i}", "account_id": "A1", "owner": "U1", "stage": "Proposal", "amount": 1000,
            "close_date": "2026-12-20", "created_date": "2026-10-01", "last_activity_date": "2026-11-25",
            "next_step": "call", "push_count": 0}
    base.update(kw)
    return base


def run(opps, cfg=None, **inputs):
    data = {"opportunity": rows("opportunity", *opps)}
    for k, v in inputs.items():
        data[k] = v
    return m.Audit(data, cfg or m.load_config(None), AS_OF).run()


def flagged(audit, check):
    return sorted(str(i["record_id"]) for i in audit.issues if i["check"] == check)


class Matching(unittest.TestCase):
    def test_jaro_winkler_reference_values(self):
        # standard worked examples from the Jaro-Winkler literature
        self.assertAlmostEqual(m.jaro_winkler("martha", "marhta"), 0.961, places=3)
        self.assertAlmostEqual(m.jaro_winkler("dwayne", "duane"), 0.840, places=3)
        self.assertAlmostEqual(m.jaro_winkler("dixon", "dicksonx"), 0.813, places=3)
        self.assertEqual(m.jaro_winkler("same", "same"), 1.0)
        self.assertEqual(m.jaro_winkler("", "x"), 0.0)

    def test_domain_normalisation(self):
        for v in ("https://www.Foo.example/about?x=1", "foo.example", "www2.foo.example:443", "Person@FOO.example"):
            self.assertEqual(m.norm_domain(v), "foo.example", v)
        self.assertEqual(m.norm_domain("not a domain"), "")
        self.assertEqual(m.registrable("eu.foo.example"), "foo.example")
        self.assertEqual(m.registrable("shop.foo.co.uk"), "foo.co.uk")

    def test_name_normalisation_strips_legal_suffixes(self):
        self.assertEqual(m.norm_name("Corfen, Inc."), "corfen")
        self.assertEqual(m.norm_name("The Corfen Ltd"), "corfen")
        self.assertEqual(m.norm_name("Corfen GmbH"), "corfen")
        self.assertEqual(m.norm_name("Inc"), "inc")  # a name that is only a suffix keeps it


class Dates(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(m.parse_date("2026-03-10"), dt.date(2026, 3, 10))
        self.assertEqual(m.parse_date("2026-03-10T09:00:00Z"), dt.date(2026, 3, 10))
        self.assertEqual(m.parse_date("03/10/2026"), dt.date(2026, 3, 10))
        self.assertEqual(m.parse_date("10/03/2026", "dmy"), dt.date(2026, 3, 10))
        self.assertEqual(m.parse_date("Mar 10, 2026"), dt.date(2026, 3, 10))
        self.assertEqual(m.parse_date("10 March 2026"), dt.date(2026, 3, 10))
        self.assertIsNone(m.parse_date("31/02/2026"))
        self.assertIsNone(m.parse_date("next week"))

    def test_style_detection_and_mixing(self):
        self.assertEqual(m.date_style(["25/03/2026", "01/02/2026"]), ("dmy", False))
        self.assertEqual(m.date_style(["03/25/2026", "01/02/2026"]), ("mdy", False))
        self.assertTrue(m.date_style(["25/03/2026", "03/25/2026"])[1])

    def test_unreadable_date_is_a_format_issue_not_a_blank(self):
        a = run([opp(1, close_date="soon"), opp(2)])
        self.assertEqual(flagged(a, "unreadable_value"), ["O1"])
        self.assertIn("format problem", [i for i in a.issues if i["check"] == "unreadable_value"][0]["detail"])
        self.assertNotIn("O1", flagged(a, "required_field_blank"))
        self.assertNotIn("O1", flagged(a, "past_close_date"))

    def test_mixed_column_is_flagged(self):
        a = run([opp(1, close_date="25/12/2026"), opp(2, close_date="12/25/2026")])
        self.assertIn("opportunity.dates", flagged(a, "unreadable_value"))  # order is decided per file

    def test_day_first_column_is_read_day_first(self):
        a = run([opp(1, close_date="05/11/2026"), opp(2, close_date="25/12/2026")])
        self.assertEqual(flagged(a, "past_close_date"), ["O1"])  # 5 Nov, before the as-of date


class Outcomes(unittest.TestCase):
    def test_closed_variants(self):
        for s in ("Closed Won", "Closed-Won", "closed_won", "Won"):
            self.assertEqual(m.outcome({"stage": s}, {})[0], "won", s)
        for s in ("Closed Lost", "closed-lost", "Lost"):
            self.assertEqual(m.outcome({"stage": s}, {})[0], "lost", s)
        self.assertEqual(m.outcome({"stage": "Proposal"}, {}), ("open", "assumed open (no closed signal)"))
        self.assertEqual(m.outcome({"stage": "Proposal", "is_closed": "true", "is_won": "true"}, {})[0], "won")
        self.assertEqual(m.outcome({"stage": "Done", "status": "Closed Won"}, {})[0], "won")

    def test_stage_settings_win(self):
        st = {s["stage"].lower(): s for s in STAGES}
        self.assertEqual(m.outcome({"stage": "Negotiation", "is_closed": "true"}, st)[0], "open")

    def test_assumed_open_is_reported(self):
        a = run([opp(1, stage="Mystery")])
        self.assertTrue(any("treated as open" in n for n in a.notes))

    def test_closed_deals_are_not_checked_for_past_dates(self):
        a = run([opp(1, stage="Closed Won", close_date="2025-01-01")], stage=STAGES)
        self.assertEqual(flagged(a, "past_close_date"), [])


class Masking(unittest.TestCase):
    def test_email_shows_domain_only(self):
        self.assertEqual(m.mask_email("write to Some.One@Corp.example now"), "write to ***@corp.example now")
        self.assertEqual(m.mask_email(0), "0")

    def test_phone_masked(self):
        self.assertEqual(m.mask_value("phone", "+1-555-0142"), "***42")
        self.assertEqual(m.mask_value("title", "VP 2"), "VP 2")


class Duplicates(unittest.TestCase):
    def accs(self, *d):
        return rows("account", *d)

    def test_same_domain_any_format(self):
        a = run([opp(1)], account=self.accs(
            {"account_id": "A1", "account_name": "Norly", "website": "https://www.norly.example/x", "country": "US"},
            {"account_id": "A2", "account_name": "Norly Inc", "website": "norly.example", "country": "US"}))
        self.assertEqual(flagged(a, "duplicate_account"), ["A1", "A2"])
        self.assertEqual(a.merges[0]["survivor"]["id"], "A1")  # holds the open pipeline

    def test_inc_and_ltd_names_match(self):
        a = run([opp(1)], account=self.accs({"account_id": "A1", "account_name": "Corfenly Inc", "website": ""},
                                             {"account_id": "A2", "account_name": "Corfenly Ltd", "website": ""}))
        self.assertEqual(flagged(a, "duplicate_account"), ["A1", "A2"])

    def test_free_mail_domain_is_not_a_match(self):
        a = run([opp(1)], account=self.accs({"account_id": "A1", "account_name": "Alpha Bakery", "website": "gmail.com"},
                                             {"account_id": "A2", "account_name": "Zulu Garage", "website": "gmail.com"}))
        self.assertEqual(flagged(a, "duplicate_account"), [])

    def test_different_real_domains_never_match_on_name(self):
        a = run([opp(1)], account=self.accs(
            {"account_id": "A1", "account_name": "Corfenly Inc", "website": "corfenly.example"},
            {"account_id": "A2", "account_name": "Corfenly Ltd", "website": "corfenly-uk.example"}))
        self.assertEqual(flagged(a, "duplicate_account"), [])

    def test_same_domain_other_country_is_hierarchy_not_merge(self):
        a = run([opp(1)], account=self.accs(
            {"account_id": "A1", "account_name": "Norly", "website": "norly.example", "country": "US"},
            {"account_id": "A2", "account_name": "Norly GmbH", "website": "de.norly.example", "country": "DE"}))
        self.assertEqual(flagged(a, "duplicate_account"), [])
        self.assertEqual(flagged(a, "account_hierarchy"), ["A1", "A2"])

    def test_parent_and_child_sharing_a_domain_are_not_duplicates(self):
        a = run([opp(1)], account=self.accs(
            {"account_id": "A1", "account_name": "Norly", "website": "norly.example", "owner": "U1"},
            {"account_id": "A2", "account_name": "Norly", "website": "norly.example", "parent_id": "A1", "owner": "U1"}))
        self.assertEqual(flagged(a, "duplicate_account"), [])
        self.assertEqual(flagged(a, "account_hierarchy"), [])

    def test_contacts_by_email_never_by_name(self):
        cons = rows("contact",
                    {"contact_id": "K1", "email": "a.b@x.example", "first_name": "Ari", "account_id": "A1"},
                    {"contact_id": "K2", "email": "A.B@X.example", "first_name": "Ari", "account_id": "A1"},
                    {"contact_id": "K3", "email": "c.d@x.example", "first_name": "Ari", "account_id": "A1"})
        a = run([opp(1)], contact=cons)
        self.assertEqual(flagged(a, "duplicate_contact"), ["K1", "K2"])

    def test_contacts_without_email_column_not_assessed(self):
        a = run([opp(1)], contact=rows("contact", {"contact_id": "K1", "first_name": "Ari"},
                                       {"contact_id": "K2", "first_name": "Ari"}))
        self.assertIn("duplicate_contact", a.not_assessed)
        self.assertEqual(flagged(a, "duplicate_contact"), [])


class StageChecks(unittest.TestCase):
    def test_next_step_and_amount_use_stage_settings(self):
        a = run([opp(1, stage="Discovery", next_step="", amount=""),     # too early for both
                 opp(2, stage="Qualification", next_step="", amount=0),  # amount required, next step not yet
                 opp(3, stage="Proposal", next_step="", amount=500),     # next step required
                 opp(4, stage="Proposal", next_step="", next_step_date="2026-12-02")],
                stage=STAGES)
        self.assertEqual(flagged(a, "zero_amount"), ["O2"])
        self.assertEqual(flagged(a, "no_next_step"), ["O3"])

    def test_unknown_stage_order_means_not_assessed(self):
        a = run([opp(1, next_step="", amount="")])
        self.assertIn("no_next_step", a.not_assessed)
        self.assertIn("zero_amount", a.not_assessed)
        self.assertEqual(flagged(a, "no_next_step") + flagged(a, "zero_amount"), [])

    def test_config_stage_order_enables_the_checks(self):
        cfg = m.load_config(None)
        cfg["stage_order"] = ["Discovery", "Proposal"]
        a = run([opp(1, next_step="")], cfg=cfg)
        self.assertEqual(flagged(a, "no_next_step"), ["O1"])

    def test_required_custom_field_from_stage(self):
        st = rows("stage", {"stage": "Discovery", "order": 1}, {"stage": "Proposal", "order": 2,
                                                                  "required_fields": "economic_buyer"})
        a = run([opp(1, economic_buyer=""), opp(2, economic_buyer="CFO"), opp(3, stage="Discovery", economic_buyer="")],
                stage=st)
        self.assertEqual(flagged(a, "required_field_blank"), ["O1"])

    def test_stage_design(self):
        names = [f"Stage {c}" for c in "ABCDEFGHI"] + ["Demo Scheduled"]
        st = rows("stage", *[{"stage": s, "order": i} for i, s in enumerate(names, 1)])
        opps = [opp(i, stage=names[i % 9]) for i in range(1, 100)] + [opp(100, stage="Demo Scheduled")]
        a = run(opps, stage=st)
        details = [(i["record_id"], i["detail"]) for i in a.issues if i["check"] == "stage_design"]
        text = {rid: " | ".join(d for r, d in details if r == rid) for rid, _ in details}
        self.assertIn("10 open stages", text["pipeline"])
        self.assertIn("seller activity", text["Demo Scheduled"])
        self.assertIn("1 of 100", text["Demo Scheduled"])
        self.assertNotIn("Stage A", text)

    def test_stage_not_in_settings_is_invalid(self):
        a = run([opp(1, stage="proposal"), opp(2, stage="Propsal")], stage=STAGES)
        details = {i["record_id"]: i["detail"] for i in a.issues if i["check"] == "picklist_sprawl"}
        self.assertIn("case variant", details["O1"])
        self.assertIn("O2", details)


class Timeliness(unittest.TestCase):
    def test_past_close_date(self):
        a = run([opp(1, close_date="2026-11-01"), opp(2, close_date="2026-11-30")])
        self.assertEqual(flagged(a, "past_close_date"), ["O1"])

    def test_stale_by_activity_boundary(self):
        a = run([opp(1, last_activity_date="2026-10-31"), opp(2, last_activity_date="2026-11-01")])
        self.assertEqual(flagged(a, "stale_deal"), ["O1"])  # 30 days stale, 29 not

    def test_stale_by_stage_median(self):
        opps = [opp(i, stage_entered_date="2026-11-20") for i in range(1, 6)]
        opps.append(opp(6, stage_entered_date="2026-10-20"))  # 41 days vs median 10
        a = run(opps)
        self.assertEqual(flagged(a, "stale_deal"), ["O6"])

    def test_custom_stale_days(self):
        cfg = m.load_config(None)
        cfg["stale_days"] = 14
        a = run([opp(1, last_activity_date="2026-11-10")], cfg=cfg)
        self.assertEqual(flagged(a, "stale_deal"), ["O1"])

    def test_repeat_pushes(self):
        a = run([opp(1, push_count=3), opp(2, push_count=2)])
        self.assertEqual(flagged(a, "repeat_pushes"), ["O1"])

    def test_pushes_without_history_not_assessed(self):
        o = opp(1)
        del o["push_count"]
        a = run([o])
        self.assertIn("repeat_pushes", a.not_assessed)


class Integrity(unittest.TestCase):
    def roles(self, *pairs):
        return rows("role", *[{"opportunity_id": o, "contact_id": c} for o, c in pairs])

    def test_single_threaded_late_stage(self):
        a = run([opp(1, stage="Negotiation"), opp(2, stage="Negotiation"), opp(3, stage="Discovery")],
                stage=STAGES, role=self.roles(("O1", "K1"), ("O2", "K1"), ("O2", "K2"), ("O3", "K9")))
        self.assertEqual(flagged(a, "single_threaded"), ["O1"])
        self.assertEqual(flagged(a, "orphan"), [])

    def test_no_contact_roles_file_is_not_assessed_not_a_violation(self):
        a = run([opp(1, stage="Negotiation")], stage=STAGES)
        self.assertIn("single_threaded", a.not_assessed)
        self.assertEqual(flagged(a, "single_threaded") + flagged(a, "orphan"), [])

    def test_early_deal_with_no_contact_is_orphan(self):
        a = run([opp(1, stage="Discovery")], stage=STAGES, role=self.roles(("O9", "K1")))
        self.assertEqual(flagged(a, "orphan"), ["O1"])

    def test_orphans_and_inactive_owner(self):
        users = rows("user", {"user_id": "U1", "active": "true"}, {"user_id": "U2", "active": "false"})
        accs = rows("account", {"account_id": "A1", "owner": "U1"})
        cons = rows("contact", {"contact_id": "K1", "email": "x@y.example", "account_id": "", "owner": "U1"})
        a = run([opp(1, account_id=""), opp(2, owner="U2"), opp(3, account_id="A9"), opp(4)],
                account=accs, contact=cons, user=users)
        got = {i["record_id"]: i["detail"] for i in a.issues if i["check"] == "orphan"}
        self.assertEqual(got["O1"], "deal with no account")
        self.assertEqual(got["O2"], "owned by an inactive user")
        self.assertIn("isn't in the account export", got["O3"])
        self.assertEqual(got["K1"], "contact with no account")
        self.assertNotIn("O4", got)
        self.assertNotIn("O1", flagged(a, "required_field_blank"))  # counted once, as an orphan

    def test_hierarchy_owner_mismatch(self):
        accs = rows("account", {"account_id": "A1", "owner": "U1"}, {"account_id": "A2", "parent_id": "A1", "owner": "U2"},
                    {"account_id": "A3", "parent_id": "A1", "owner": "U1"}, {"account_id": "A4", "parent_id": "A99"})
        self.assertEqual(flagged(run([opp(1)], account=accs), "account_hierarchy"), ["A4"])  # own owner is allowed
        cfg = m.load_config(None)
        cfg["child_owner_follows_parent"] = True   # opt in: children must follow the parent's owner
        self.assertEqual(flagged(run([opp(1)], cfg, account=accs), "account_hierarchy"), ["A2", "A4"])


class Fields(unittest.TestCase):
    def meta(self, *d):
        return rows("field", *d)

    def test_unused_underused_and_new(self):
        opps = [opp(i, used=("x" if i <= 2 else ""), rare=("x" if i == 1 else ""), empty="", fresh="")
                for i in range(1, 41)]
        meta = self.meta({"object": "Opportunity", "field": "used", "created_date": "2022-01-01", "owner": "R", "source": "CRM"},
                         {"object": "Opportunity", "field": "rare", "created_date": "2022-01-01", "owner": "R", "source": "CRM"},
                         {"object": "Opportunity", "field": "empty__c", "created_date": "2022-01-01", "owner": "R", "source": "CRM"},
                         {"object": "Opportunity", "field": "fresh", "created_date": "2026-09-01", "owner": "R", "source": "CRM"})
        a = run(opps, field=meta)
        got = {i["record_id"]: i["detail"] for i in a.issues if i["check"] == "unused_field"}
        self.assertIn("unused", got["opportunity.empty__c"])
        self.assertIn("underused", got["opportunity.rare"])
        self.assertNotIn("opportunity.used", got)      # 5% is not under 5%
        self.assertNotIn("opportunity.fresh", got)     # created inside 6 months

    def test_picklist_sprawl(self):
        vals = ["Inbound"] * 5 + ["inbound", "Outbund", "Telepathy"] + ["Other"] * 3
        opps = [opp(i, lead_source=v) for i, v in enumerate(vals, 1)]
        meta = self.meta({"object": "Opportunity", "field": "Lead_Source__c", "type": "Picklist",
                          "picklist_values": "Inbound;Outbound;Other"})
        a = run(opps, field=meta)
        rec = {i["record_id"]: i["detail"] for i in a.issues if i["check"] == "picklist_sprawl" and i["object"] == "opportunity"}
        self.assertIn("case variant of 'Inbound'", rec["O6"])
        self.assertIn("spelling variant of 'Outbound'", rec["O7"])
        self.assertIn("not in the allowed list", rec["O8"])
        self.assertEqual(len(rec), 3)
        fld = [i["detail"] for i in a.issues if i["record_id"] == "opportunity.lead_source"]
        self.assertTrue(any("27% of filled values are placeholders" in d for d in fld))

    def test_picklist_without_metadata_finds_case_variants(self):
        opps = [opp(i, lead_source=v) for i, v in enumerate(["Webinar"] * 3 + ["webinar"], 1)]
        a = run(opps)
        self.assertEqual([r for r in flagged(a, "picklist_sprawl") if r.startswith("O")], ["O4"])

    def test_ownership_gaps(self):
        meta = self.meta({"object": "Opportunity", "field": "amount", "owner": "Finance", "source_system": "CRM"},
                         {"object": "Opportunity", "field": "amount2", "owner": "", "source_system": "CRM"},
                         {"object": "Opportunity", "field": "next_step", "owner": "", "source_system": ""})
        a = run([opp(1)], field=meta)
        got = {i["record_id"]: i for i in a.issues if i["check"] == "field_ownership"}
        self.assertEqual(sorted(got), ["opportunity.amount2", "opportunity.next_step"])
        self.assertEqual(got["opportunity.next_step"]["severity"], "medium")  # an important field

    def test_ownership_not_assessed_without_owner_info(self):
        a = run([opp(1)], field=self.meta({"object": "Opportunity", "field": "amount"}))
        self.assertIn("field_ownership", a.not_assessed)


class Scoring(unittest.TestCase):
    def test_dimension_and_overall_scores(self):
        # distinct amounts so the deals aren't likely duplicates of each other
        a = run([opp(1, close_date="2026-11-01"), opp(2, amount=2000), opp(3, amount=3000),
                 opp(4, push_count=5, amount=4000)])
        sc = m.score(a)
        self.assertEqual(sc["dimensions"]["timeliness"]["score"], 0.5)
        self.assertEqual(sc["overall"]["score"], 0.5)
        self.assertEqual(sc["dimensions"]["uniqueness"]["score"], 1.0)

    def test_pipeline_weighted(self):
        a = run([opp(1, amount=9000, close_date="2026-11-01"), opp(2, amount=1000)])
        self.assertEqual(m.score(a)["pipeline_weighted"]["score"], 0.1)

    def test_unassessed_dimension_has_no_score(self):
        o = opp(1)
        for k in ("close_date", "last_activity_date", "push_count", "created_date"):
            del o[k]
        sc = m.score(run([o]))
        self.assertIsNone(sc["dimensions"]["timeliness"]["score"])
        self.assertEqual(sc["dimensions"]["timeliness"]["status"], "not assessed")
        self.assertIsNone(sc["accuracy"])

    def test_accuracy_from_trusted_source(self):
        accs = rows("account", {"account_id": "A1", "industry": "SaaS", "employees": 100},
                    {"account_id": "A2", "industry": "Fintech", "employees": 100})
        trusted = rows("trusted", {"account_id": "A1", "industry": "saas", "employees": 105},
                       {"account_id": "A2", "industry": "Retail", "employees": 100})
        self.assertEqual(m.score(run([opp(1)], account=accs, trusted=trusted))["accuracy"],
                         {"score": 0.5, "records": 2, "passed": 1})


class FixPlan(unittest.TestCase):
    def test_rank_is_amount_times_weight_over_effort(self):
        # past close date: 1000 at weight 0.4, effort S -> 400; single-threaded: 2000 at 0.7, effort M -> 700
        a = run([opp(1, close_date="2026-11-01", amount=1000), opp(2, stage="Negotiation", amount=2000)],
                stage=STAGES, role=rows("role", {"opportunity_id": "O1", "contact_id": "K1"},
                                        {"opportunity_id": "O1", "contact_id": "K2"},
                                        {"opportunity_id": "O2", "contact_id": "K1"}))
        plan = m.fix_plan(a)
        self.assertEqual([(r["check"], r["priority"]) for r in plan[:2]],
                         [("single_threaded", 700.0), ("past_close_date", 400.0)])

    def test_success_measure_target(self):
        self.assertEqual(m.target_for(8), 0)
        self.assertEqual(m.target_for(84), 10)

    def test_at_most_three_this_week(self):
        users = rows("user", {"user_id": "U1", "active": "true"}, {"user_id": "U2", "active": "false"})
        accs = rows("account", {"account_id": "A1", "account_name": "Norly", "website": "norly.example"},
                    {"account_id": "A2", "account_name": "Norly", "website": "norly.example"})
        a = run([opp(1, close_date="2026-11-01"), opp(2, owner="U2")], user=users, account=accs)
        recs = m.recommendations(a, m.fix_plan(a), m.score(a))
        self.assertLessEqual(sum(r["when"] == "this week" for r in recs), 3)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, rowsets):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rowsets[0]))
        w.writeheader()
        w.writerows(rowsets)


def cli(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = m.main(list(args))
    return code, buf.getvalue()


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.opps = os.path.join(self.d, "opps.csv")
        write(self.opps, [opp(1, close_date="2026-11-01", next_step="email pat@corp.example"), opp(2)])

    def tearDown(self):
        self.tmp.cleanup()

    def test_opportunities_only(self):
        out = os.path.join(self.d, "out")
        code, _ = cli("--opportunities", self.opps, "--as-of", "2026-11-30", "--out", out)
        self.assertEqual(code, 0)
        s = json.loads(read(os.path.join(out, "audit_summary.json")))
        for c in ("duplicate_account", "duplicate_contact", "single_threaded", "unused_field", "field_ownership"):
            self.assertIn(c, s["not_assessed"])
        report = read(os.path.join(out, "report.md"))
        self.assertNotIn("None", report)
        self.assertNotIn("nan", report.lower().replace("financ", ""))
        self.assertIn("### Not assessed", report)
        self.assertEqual(len(os.listdir(out)), 9)

    def test_bad_inputs_exit_1_with_json(self):
        empty = os.path.join(self.d, "empty.csv")
        with open(empty, "w") as fh:
            fh.write("opportunity_id,stage\n")
        noid = os.path.join(self.d, "noid.csv")
        write(noid, [{"stage": "Proposal", "amount": 1}])
        for args in (["--opportunities", empty], ["--opportunities", noid],
                     ["--opportunities", self.opps, "--as-of", "not-a-date"],
                     ["--opportunities", os.path.join(self.d, "missing.csv")]):
            code, out = cli(*args, "--out", os.path.join(self.d, "x"))
            self.assertEqual(code, 1, args)
            self.assertIn("error", json.loads(out))

    def test_empty_optional_file_is_not_supplied(self):
        users = os.path.join(self.d, "users.csv")
        with open(users, "w") as fh:
            fh.write("user_id,active\n")
        fields = os.path.join(self.d, "fields.csv")
        with open(fields, "w") as fh:
            fh.write("object,field\n")
        out = os.path.join(self.d, "o2")
        code, _ = cli("--opportunities", self.opps, "--users", users, "--fields", fields, "--as-of", "2026-11-30",
                      "--out", out)
        self.assertEqual(code, 0)
        s = json.loads(read(os.path.join(out, "audit_summary.json")))
        self.assertFalse(any("owner isn't in the user list" in json.dumps(r) for r in s["fix_plan"]))
        self.assertIn("unused_field", s["not_assessed"])
        self.assertTrue(any("has no rows" in n for n in s["notes"]))

    def test_custom_config(self):
        cfg = os.path.join(self.d, "cfg.json")
        with open(cfg, "w") as fh:
            json.dump({"stale_days": 3}, fh)
        out = os.path.join(self.d, "o3")
        cli("--opportunities", self.opps, "--config", cfg, "--as-of", "2026-11-30", "--out", out)
        s = json.loads(read(os.path.join(out, "audit_summary.json")))
        self.assertEqual(s["issue_counts"].get("stale_deal"), 2)

    def test_no_full_email_in_any_output(self):
        out = os.path.join(self.d, "o4")
        cons = os.path.join(self.d, "contacts.csv")
        write(cons, [{"contact_id": "K1", "email": "ari.b@corp.example", "account_id": "", "phone": "+1-555-0101"},
                     {"contact_id": "K2", "email": "ARI.B@corp.example", "account_id": "", "phone": ""}])
        code, stdout = cli("--opportunities", self.opps, "--contacts", cons, "--as-of", "2026-11-30", "--out", out)
        self.assertEqual(code, 0)
        texts = [stdout] + [read(p) for p in glob.glob(os.path.join(out, "*"))]
        self.assertFalse(any(FULL_EMAIL.search(t) for t in texts), "unmasked email in an output")
        self.assertFalse(any("0101" in t for t in texts), "unmasked phone in an output")

    def test_report_text_follows_custom_config(self):
        stages = os.path.join(self.d, "stages.csv")
        write(stages, [{"stage": "Discovery", "order": 1, "probability": 10},
                       {"stage": "Proposal", "order": 2, "probability": 60}])
        roles = os.path.join(self.d, "roles.csv")
        write(roles, [{"opportunity_id": "O9", "contact_id": "K1"}])
        opps = os.path.join(self.d, "opps2.csv")
        write(opps, [opp(1, push_count=2), opp(2)])
        cfg = os.path.join(self.d, "cfg2.json")
        with open(cfg, "w") as fh:
            json.dump({"push_flag": 2, "min_contact_roles": 3}, fh)
        out = os.path.join(self.d, "o5")
        code, _ = cli("--opportunities", opps, "--stages", stages, "--contact-roles", roles, "--config", cfg,
                      "--as-of", "2026-11-30", "--out", out)
        self.assertEqual(code, 0)
        text = read(os.path.join(out, "report.md")) + read(os.path.join(out, "fix_plan.csv"))
        self.assertIn("2+", text)
        self.assertNotIn("3+ times", text)
        self.assertIn("Require 3 contact roles", text)
        self.assertNotIn("two contact roles", text)

    def test_bad_config_exits_1(self):
        bad = os.path.join(self.d, "bad.json")
        with open(bad, "w") as fh:
            fh.write("{not json")
        for path in (bad, os.path.join(self.d, "nope.json")):
            code, out = cli("--opportunities", self.opps, "--config", path, "--out", os.path.join(self.d, "x"))
            self.assertEqual(code, 1)
            self.assertIn("config", json.loads(out)["error"])


class EdgeCases(unittest.TestCase):
    def test_amount_formats(self):
        self.assertEqual(m.num("€50,000"), 50000.0)
        self.assertEqual(m.num("EUR 1,250.50"), 1250.5)
        self.assertEqual(m.num("$7"), 7.0)
        self.assertEqual(m.num("\u20a9452,045,325.72"), 452045325.72)   # KRW, as the bench exports write it
        self.assertIsNone(m.num("about ten"))

    def test_unreadable_amount_is_format_problem_not_zero(self):
        a = run([opp(1, stage="Qualification", amount="lots"), opp(2, stage="Qualification", amount="€5,000")],
                stage=STAGES)
        self.assertEqual(flagged(a, "zero_amount"), [])
        self.assertEqual(flagged(a, "unreadable_value"), ["O1"])
        self.assertEqual(a.amt([o for o in a.opps if o["id"] == "O2"][0]), 5000.0)

    def test_unreadable_activity_date_is_not_called_inactivity(self):
        a = run([opp(1, last_activity_date="yesterday-ish")])
        self.assertEqual(flagged(a, "stale_deal"), [])
        self.assertEqual(flagged(a, "unreadable_value"), ["O1"])

    def test_duplicate_ids(self):
        a = run([opp(1), opp(1), opp(2, amount=5000)])
        self.assertEqual(flagged(a, "duplicate_id"), ["O1"])
        self.assertEqual(m.score(a)["dimensions"]["uniqueness"]["failing"], 1)

    def test_usage_score(self):
        meta = rows("field", {"object": "Opportunity", "field": "a", "used_in_reports": 3},
                    {"object": "Opportunity", "field": "b", "used_in_reports": 0},
                    {"object": "Opportunity", "field": "c", "used_in_reports": "yes"},
                    {"object": "Opportunity", "field": "d", "used_in_reports": ""})
        self.assertEqual(m.score(run([opp(1)], field=meta))["usage"], {"score": 0.667, "records": 3, "passed": 2})

    def test_name_only_accounts_do_not_assess_hierarchy(self):
        accs = rows("account", {"account_id": "A1", "account_name": "Norly"},
                    {"account_id": "A2", "account_name": "Zulu"})
        a = run([opp(1)], account=accs)
        self.assertIn("duplicate_account", a.assessed)
        self.assertIn("account_hierarchy", a.not_assessed)

    def test_owner_notes_alone_assess_ownership(self):
        notes = rows("owner_note", {"object": "Opportunity", "field": "amount", "owner": "Finance", "source_system": "CRM"},
                     {"object": "Opportunity", "field": "next_step", "owner": "", "source_system": "CRM"})
        a = run([opp(1)], owner_note=notes)
        self.assertEqual(flagged(a, "field_ownership"), ["opportunity.next_step"])
        self.assertIn("unused_field", a.not_assessed)
        self.assertNotIn("field_ownership", a.not_assessed)
        names = {r["field"]: r["owner"] for r in m.dictionary_rows(a)}
        self.assertEqual(names["amount"], "Finance")

    def test_closed_deals_are_outside_open_only_denominators(self):
        a = run([opp(1, close_date="2026-11-01"), opp(2), opp(3, stage="Closed Won", close_date="2025-01-01"),
                 opp(4, stage="Closed Lost", close_date="2025-01-01")])
        t = m.score(a)["dimensions"]["timeliness"]
        self.assertEqual((t["records"], t["score"]), (2, 0.5))

    def test_fix_plan_handles_format_issues(self):
        a = run([opp(1, close_date="soon")])
        self.assertIn("unreadable_value", [r["check"] for r in m.fix_plan(a)])


class EndToEnd(unittest.TestCase):
    """Generates the sample data itself, so this test can't silently skip."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        data, cls.out = os.path.join(cls.tmp.name, "data"), os.path.join(cls.tmp.name, "out")
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_audit_data.py"), "--out", data],
                           capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
        assert sorted(os.listdir(data)) == sorted(f"crm_{n}.csv" for n in (
            "opportunities", "accounts", "contacts", "fields", "users", "stages", "contact_roles",
            # optional governance exports (test_governance.SampleData checks their plants)
            "fields_governance", "accounts_governance", "automations", "automation_runs", "stage_requirements"))
        args = [sys.executable, os.path.join(HERE, "data_audit.py"), "--as-of", "2026-11-30", "--out", cls.out]
        for flag, name in (("--opportunities", "opportunities"), ("--accounts", "accounts"), ("--contacts", "contacts"),
                           ("--fields", "fields"), ("--users", "users"), ("--stages", "stages"),
                           ("--contact-roles", "contact_roles")):
            args += [flag, os.path.join(data, f"crm_{name}.csv")]
        p = subprocess.run(args, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
        with open(os.path.join(cls.out, "issues.csv"), newline="") as fh:
            cls.issues = list(csv.DictReader(fh))
        cls.summary = json.loads(read(os.path.join(cls.out, "audit_summary.json")))
        with open(os.path.join(cls.out, "merge_proposals.csv"), newline="") as fh:
            cls.merges = list(csv.DictReader(fh))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def ids(self, check, obj=None):
        return {i["record_id"] for i in self.issues if i["check"] == check and (obj is None or i["object"] == obj)}

    def test_duplicate_accounts_are_exactly_the_planted_groups(self):
        with open(os.path.join(self.out, "merge_proposals.csv"), newline="") as fh:
            groups = {(r["survivor_id"], r["merge_ids"], r["verdict"]) for r in csv.DictReader(fh)
                      if r["object"] == "account"}
        # A0012/A0122 share a domain but not a name: a possible subsidiary, not a merge.
        # A0010/A0128 disagree on customer status: review, don't merge.
        self.assertEqual(groups, {("A0005", "A0121", "merge"), ("A0007", "A0123", "merge"),
                                  ("A0020", "A0124", "merge"), ("A0010", "A0128", "review")})

    def test_new_checks_fire_on_their_plants(self):
        expect = {"invalid_email": {"K0961"}, "role_mailbox": {"K0962"}, "junk_record": {"K0963"},
                  "email_domain_mismatch": {"K0964"}, "bounced_email": {"K0965"}, "inactive_contact": {"K0966"}}
        for check, ids in expect.items():
            self.assertEqual(self.ids(check), ids, check)
        self.assertGreater(self.summary["loss_reasons"]["share"], 0.2)
        self.assertIn("lost_without_reason", [r["check"] for r in self.summary["recommendations"]])
        self.assertTrue(any(i["record_id"] == "Security Review" and "lower than" in i["detail"] for i in self.issues))
        keep = [g["keep_fields"] for g in self.merges if g["object"] == "contact" and g["keep_fields"]]
        self.assertEqual(keep, ["email_opt_out=true on K0902"])
        self.assertEqual(self.summary["change_since_last_run"], "first run")

    def test_duplicate_contacts(self):
        self.assertEqual(self.ids("duplicate_contact"), {"K0004", "K0901", "K0031", "K0902", "K0077", "K0903"})

    def test_planted_deal_issues(self):
        expect = {"no_next_step": range(10, 16), "past_close_date": range(20, 28), "stale_deal": range(30, 38),
                  "repeat_pushes": range(40, 44), "zero_amount": range(45, 49), "single_threaded": range(50, 57)}
        for check, rng in expect.items():
            self.assertEqual(self.ids(check), {f"O{k:04d}" for k in rng}, check)
        # economic buyer blank at Business Case; A0123 and A0124 have no website (account domain is required)
        # K0962 is a role mailbox with no name, and the field list marks contact last name required
        self.assertEqual(self.ids("required_field_blank"), {"O0075", "O0076", "O0077", "A0123", "A0124", "K0962"})
        self.assertEqual(self.ids("duplicate_deal"), {"O0166", "O0198"})   # planted, and no accidental ones
        deal_groups = [g for g in self.merges if g["object"] == "opportunity"]
        self.assertEqual([(g["survivor_id"], g["merge_ids"]) for g in deal_groups], [("O0166", "O0198")])

    def test_orphans_and_inactive_owner(self):
        got = self.ids("orphan")
        self.assertTrue({"O0065", "O0066", "O0067", "O0070", "A0060", "A0061", "A0062"} <= got)
        self.assertTrue({f"K{k:04d}" for k in range(951, 956)} <= got)

    def test_picklist_stages_and_fields(self):
        self.assertEqual(self.ids("picklist_sprawl", "opportunity"), {f"O{k:04d}" for k in range(90, 96)})
        field_details = " ".join(i["detail"] for i in self.issues if i["record_id"] == "opportunity.lead_source")
        self.assertIn("placeholders", field_details)
        self.assertEqual(self.ids("stage_design"), {"pipeline", "Security Review", "Proposal Sent"})
        self.assertEqual(self.ids("unused_field"), {"opportunity.partner_region", "account.legacy_segment",
                                                    "opportunity.competitor_notes"})

    def test_hierarchy(self):
        # A0125 is a child with its own owner: allowed by default (wiki data-model), so not flagged
        self.assertEqual(self.ids("account_hierarchy"), {"A0126", "A0040", "A0012", "A0122"})

    def test_clean_controls_are_not_flagged(self):
        flagged_ids = {i["record_id"] for i in self.issues}
        for rid in ("O0060", "O0100", "A0127", "opportunity.renewal_owner"):
            self.assertNotIn(rid, flagged_ids)

    def test_outputs_and_scores(self):
        self.assertEqual(sorted(os.listdir(self.out)), sorted([
            "report.md", "issues.csv", "fix_plan.csv", "prevention_rules.md", "data_dictionary_draft.csv",
            "merge_proposals.csv", "merge_rollback.csv", "audit_summary.json", "archive_proposals.csv"]))
        sc = self.summary["scores"]
        self.assertTrue(0 < sc["overall"]["score"] < 1)
        self.assertTrue(all(sc["dimensions"][d]["score"] is not None for d in m.DIMENSIONS))
        self.assertIsNone(sc["accuracy"])
        report = read(os.path.join(self.out, "report.md"))
        self.assertNotIn("None", report)
        texts = [read(p) for p in glob.glob(os.path.join(self.out, "*"))]
        self.assertFalse(any(FULL_EMAIL.search(t) for t in texts), "unmasked email in an output")


if __name__ == "__main__":
    unittest.main()
