#!/usr/bin/env python3
"""Regression tests for the fixes grounded in the RevOps wiki (2026-12). Run: python3 -m unittest -q"""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_audit as m  # noqa: E402
from test_data_audit import STAGES, opp, rows, run, flagged  # noqa: E402


def cfg(**kw):
    c = m.load_config(None)
    c.update(kw)
    return c


def prevention_text(audit):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "prevention_rules.md")
        m.write_prevention(p, audit, m.fix_plan(audit))
        with open(p, encoding="utf-8") as fh:
            return fh.read()


class ChildOwnerIsNotADefect(unittest.TestCase):
    """Wiki connective/data-model.md: each child account can have its own owner."""

    ACCS = rows("account", {"account_id": "A1", "owner": "U1"},
                {"account_id": "A2", "parent_id": "A1", "owner": "U2"},
                {"account_id": "A3", "parent_id": "A1", "owner": "U1"})

    def test_child_with_own_owner_not_flagged_by_default(self):
        a = run([opp(1)], account=self.ACCS)
        self.assertEqual(flagged(a, "account_hierarchy"), [])
        self.assertNotIn("update child owners", prevention_text(a))

    def test_fix_text_does_not_tell_users_to_align_owners_by_default(self):
        a = run([opp(1)], account=self.ACCS)
        self.assertNotIn("align child owners", m.fix_text(a, "account_hierarchy"))

    def test_recommendation_does_not_ask_to_align_owners_by_default(self):
        accs = rows("account", {"account_id": "A1", "owner": "U1"}, {"account_id": "A4", "parent_id": "A99"})
        a = run([opp(1)], account=accs)
        recs = m.recommendations(a, m.fix_plan(a), m.score(a))
        text = " ".join(r["what"] + " " + r["why"] for r in recs if r["check"] == "account_hierarchy")
        self.assertIn("parent", text)
        self.assertNotIn("owner", text)

    def test_opt_in_flags_and_keeps_the_prevention_rule(self):
        a = run([opp(1)], cfg(child_owner_follows_parent=True), account=self.ACCS)
        self.assertEqual(flagged(a, "account_hierarchy"), ["A2"])
        self.assertIn("update child owners", prevention_text(a))
        self.assertIn("align child owners", m.fix_text(a, "account_hierarchy"))


class PlaceholdersAreBlank(unittest.TestCase):
    """Wiki metrics/stage-field-completeness.md: placeholder values pass a filled check (Kellogg)."""

    def test_tbd_next_step_and_required_field_count_as_blank(self):
        a = run([opp(1, next_step="TBD", next_step_date=""), opp(2, next_step="n/a", next_step_date=""), opp(3)],
                stage=STAGES)
        self.assertEqual(flagged(a, "no_next_step"), ["O1", "O2"])

    def test_placeholder_in_account_required_field(self):
        accs = rows("account", {"account_id": "A1", "account_name": "Acme", "website": "unknown", "owner": "U1"},
                    {"account_id": "A2", "account_name": "Beta", "website": "beta.example", "owner": "U1"})
        a = run([opp(1)], account=accs)
        self.assertEqual(flagged(a, "required_field_blank"), ["A1"])
        self.assertTrue(any("placeholder" in i["detail"] for i in a.issues if i["record_id"] == "A1"))


class PreventionText(unittest.TestCase):
    def test_opp001_scope_new_or_changed_close_date(self):
        text = prevention_text(run([opp(1, close_date="2026-01-01")]))
        self.assertIn("OPP-001", text)
        self.assertIn("new deal or a changed close date", text)

    def test_auto_close_only_early_stages(self):
        text = prevention_text(run([opp(1)], account=rows("account", {"account_id": "A1", "owner": "U1"}),
                                   stage=STAGES))
        sweep = next(l for l in text.splitlines() if "Auto-close" in l)
        self.assertIn("early-stage", sweep)
        self.assertIn("warn", sweep)


class SurplusDuplicateRate(unittest.TestCase):
    """Wiki metrics/duplicate-record-rate.md: surplus copies (group minus one survivor) over active records."""

    def test_rate_counts_surplus_copies_by_object(self):
        cons = rows("contact",
                    {"contact_id": "K1", "email": "a@x.example", "account_id": "A1", "created_date": "2025-01-01"},
                    {"contact_id": "K2", "email": "A@x.example", "account_id": "A1", "created_date": "2026-11-20"},
                    {"contact_id": "K3", "email": "a@x.example", "account_id": "A1", "created_date": "2026-11-21"},
                    {"contact_id": "K4", "email": "b@x.example", "account_id": "A1", "created_date": "2026-11-22"})
        a = run([opp(1)], contact=cons, account=rows("account", {"account_id": "A1", "owner": "U1"}))
        r = m.duplicate_rates(a)["contact"]
        self.assertEqual((r["records"], r["groups"], r["surplus"]), (4, 1, 2))
        self.assertAlmostEqual(r["rate"], 0.5)
        self.assertEqual((r["new_records"], r["new_surplus"]), (3, 2))


class AgedAgainstWonDeals(unittest.TestCase):
    """Wiki failure-modes/stale-pipeline.md: a whole deal is aged when older than twice the usual cycle
    (Salesloft; templates/validation-rule-catalogue.md OPP-R02 "times the median cycle"); the 75th percentile
    for won deals is a time-in-stage rule (Revspire), so it needs won deals' stage history."""

    # won cycles 30, 40, 50, 60, 70, 80 days: median 55, 75th percentile 67.5
    WON = [opp(10 + i, stage="Closed Won", created_date="2026-01-01", close_date=d)
           for i, d in enumerate(("2026-01-31", "2026-02-10", "2026-02-20", "2026-03-02", "2026-03-12", "2026-03-22"))]

    def detail(self, a, rid):
        return next(i["detail"] for i in a.issues if i["record_id"] == rid and i["check"] == "stale_deal")

    def test_open_deal_older_than_won_p75_is_aged(self):
        won = [opp(10 + i, stage="Closed Won", created_date="2026-01-01", close_date=f"2026-0{2 + i % 3}-01")
               for i in range(6)]   # cycles 31, 59, 90 days: median 59, twice is 118
        old = opp(1, created_date="2026-06-01")   # 182 days open, recent activity
        young = opp(2, created_date="2026-10-15")
        a = run(won + [old, young], stage=STAGES)
        self.assertEqual(flagged(a, "stale_deal"), ["O1"])
        self.assertIn("2x the median won cycle", self.detail(a, "O1"))

    def test_won_cycles_fixture(self):
        cyc = sorted((m.date(o["close_date"]) - m.date(o["created_date"])).days for o in self.WON)
        self.assertEqual(cyc, [30, 40, 50, 60, 70, 80])

    def test_active_deal_between_won_p75_and_2x_cycle_is_not_aged(self):
        # 90 days open: past the won P75 (67.5) but under twice the median (110); active, young in its stage
        o = opp(1, created_date="2026-09-01", last_activity_date="2026-11-20", stage_entered_date="2026-11-25")
        a = run(self.WON + [o], stage=STAGES)
        self.assertEqual(flagged(a, "stale_deal"), [])

    def test_deal_over_twice_median_won_cycle_is_aged(self):
        o = opp(1, created_date="2026-08-02", last_activity_date="2026-11-20", stage_entered_date="2026-11-25")   # 120
        a = run(self.WON + [o], stage=STAGES)
        self.assertEqual(flagged(a, "stale_deal"), ["O1"])
        d = self.detail(a, "O1")
        self.assertIn("2x the median won cycle", d)
        self.assertIn("55 days, 6 won deals", d)
        self.assertEqual((a.won_age["median_days"], a.won_age["days"], a.won_age["won_deals"]), (55, 110, 6))

    def test_won_cycle_says_it_spans_every_won_deal_in_the_file(self):
        # consistency check D3: the median is over every won deal in the file, while revops-pipeline-health-forecast and
        # revops-stage-conversion use a 4-quarter window; wiki metrics/sales-cycle-length.md measures it quarterly
        # from closed deals, so the text names its (absent) window. Numbers unchanged.
        o = opp(1, created_date="2026-08-02", last_activity_date="2026-11-20", stage_entered_date="2026-11-25")
        a = run(self.WON + [o], stage=STAGES)
        self.assertIn("over 2x the median won cycle (55 days, 6 won deals: every won deal in the file, no window)",
                      self.detail(a, "O1"))
        self.assertEqual(a.won_age["basis"],
                         "median won cycle (created to close) over every won deal in the file, no window")

    def test_won_cycle_multiple_is_configurable(self):
        o = opp(1, created_date="2026-09-01", last_activity_date="2026-11-20", stage_entered_date="2026-11-25")   # 90
        a = run(self.WON + [o], cfg(won_cycle_multiple=1.5), stage=STAGES)
        self.assertEqual(flagged(a, "stale_deal"), ["O1"])

    def test_won_p75_time_in_stage_needs_stage_history(self):
        o = opp(1, created_date="2026-10-01", last_activity_date="2026-11-20", stage_entered_date="2026-11-10")  # 20 in stage
        a = run(self.WON + [o], stage=STAGES)
        self.assertEqual(flagged(a, "stale_deal"), [])
        self.assertTrue(any("stage history" in n and "75th percentile" in n for n in a.notes))
        self.assertFalse(a.won_age["stage_history"])
        # won deals spent 5, 8, 10, 12, 15, 18 days in Proposal: P75 is 14.25, so 20 days is past it
        hist = rows("stage_history", *({"opportunity_id": f"O{10 + i}", "stage": "Proposal",
                                        "entered_date": "2026-01-10", "exited_date": f"2026-01-{10 + d:02d}"}
                                       for i, d in enumerate((5, 8, 10, 12, 15, 18))))
        a = run(self.WON + [o], stage=STAGES, stage_history=hist)
        self.assertEqual(flagged(a, "stale_deal"), ["O1"])
        self.assertIn("75th percentile of won deals' time in Proposal", self.detail(a, "O1"))
        self.assertFalse(any("stage history" in n and "75th percentile" in n for n in a.notes))
        # under the won P75 for its stage: not aged
        young = opp(1, created_date="2026-10-01", last_activity_date="2026-11-20", stage_entered_date="2026-11-20")
        self.assertEqual(flagged(run(self.WON + [young], stage=STAGES, stage_history=hist), "stale_deal"), [])

    WON_VISITS = tuple({"opportunity_id": f"O{10 + i}", "stage": "Proposal", "entered_date": "2026-01-10",
                        "exited_date": f"2026-01-{10 + d:02d}"} for i, d in enumerate((5, 8, 10, 12, 15, 18)))   # P75 14.25

    def aged(self, *visits, **kw):
        o = opp(1, created_date="2026-10-01", last_activity_date="2026-11-20", **kw)
        hist = rows("stage_history", *self.WON_VISITS, *({"opportunity_id": "O1", **v} for v in visits))
        return run(self.WON + [o], stage=STAGES, stage_history=hist)

    def test_stage_history_supplies_the_current_stages_entry_date(self):
        a = self.aged({"stage": "Discovery", "entered_date": "2026-10-01", "exited_date": "2026-11-01"},
                      {"stage": "Proposal", "entered_date": "2026-11-01", "exited_date": ""})                   # 29 days
        self.assertEqual(flagged(a, "stale_deal"), ["O1"])
        self.assertIn("aged: 29 days in stage", self.detail(a, "O1"))
        self.assertIn("entry date from the stage history", self.detail(a, "O1"))
        self.assertEqual(a.won_age["stage_entry_from"], {"opportunity row": 0, "stage history": 1, "neither": 0})
        self.assertTrue(any("from the stage history for 1" in n for n in a.notes))

    def test_the_opportunity_rows_own_date_comes_first(self):
        a = self.aged({"stage": "Proposal", "entered_date": "2026-10-05", "exited_date": ""}, stage_entered_date="2026-11-25")
        self.assertEqual(flagged(a, "stale_deal"), [])
        self.assertEqual(a.won_age["stage_entry_from"]["opportunity row"], 1)

    def test_history_that_disagrees_or_has_no_row_is_not_used_and_said(self):
        for visits in ((), ({"stage": "Discovery", "entered_date": "2026-10-01", "exited_date": ""},),            # another stage
                       ({"stage": "Proposal", "entered_date": "2026-10-01", "exited_date": "2026-10-20"},),       # left it
                       ({"stage": "Proposal", "entered_date": "2026-10-01", "exited_date": "2026-10-20"},
                        {"stage": "Discovery", "entered_date": "2026-10-20", "exited_date": ""})):
            a = self.aged(*visits)
            self.assertEqual(flagged(a, "stale_deal"), [], visits)
            self.assertTrue(any("1 have no entry date in either file" in n for n in a.notes))

    def test_a_deal_back_in_its_stage_counts_from_the_last_entry(self):
        a = self.aged({"stage": "Proposal", "entered_date": "2026-10-01", "exited_date": "2026-10-20"},
                      {"stage": "Proposal", "entered_date": "2026-11-24", "exited_date": ""})                   # 6 days
        self.assertEqual(flagged(a, "stale_deal"), [])

    def test_stage_history_open_deals_rows_do_not_count_as_won(self):
        o = opp(1, created_date="2026-10-01", last_activity_date="2026-11-20", stage_entered_date="2026-11-10")
        hist = rows("stage_history", *({"opportunity_id": "O1", "stage": "Proposal", "entered_date": "2026-01-10",
                                        "exited_date": "2026-01-12"} for _ in range(6)))
        a = run(self.WON + [o], stage=STAGES, stage_history=hist)
        self.assertEqual(flagged(a, "stale_deal"), [])
        self.assertTrue(any("Fewer than 5 won deals in the stage history for Proposal" in n for n in a.notes))

    def test_too_few_won_deals_no_won_base(self):
        won = [opp(10, stage="Closed Won", created_date="2026-01-01", close_date="2026-02-01")]
        a = run(won + [opp(1, created_date="2026-06-01")], stage=STAGES)
        self.assertEqual(flagged(a, "stale_deal"), [])


class StageCompleteness(unittest.TestCase):
    """Wiki metrics/stage-field-completeness.md: per stage, deals with all required fields filled / deals."""

    def test_per_stage_share(self):
        a = run([opp(1, stage="Proposal", next_step="", next_step_date=""), opp(2, stage="Proposal"),
                 opp(3, stage="Discovery")], stage=STAGES)
        t = {r["stage"]: r for r in m.stage_completeness(a)}
        self.assertEqual((t["Proposal"]["deals"], t["Proposal"]["complete"]), (2, 1))
        self.assertAlmostEqual(t["Proposal"]["share"], 0.5)
        self.assertEqual(t["Discovery"]["complete"], 1)


class ProductLedAndCatchAll(unittest.TestCase):
    """Wiki connective/data-model.md: leave unmatched sign-ups unlinked; no parent over 10,000 child records."""

    CONS = rows("contact", {"contact_id": "K1", "email": "a@x.example", "account_id": ""},
                {"contact_id": "K2", "email": "b@y.example", "account_id": "A1"})

    def test_unmatched_contacts_expected_are_not_orphans(self):
        accs = rows("account", {"account_id": "A1", "owner": "U1"})
        self.assertEqual(flagged(run([opp(1)], account=accs, contact=self.CONS), "orphan"), ["K1"])
        a = run([opp(1)], cfg(unmatched_contacts_expected=True), account=accs, contact=self.CONS)
        self.assertEqual(flagged(a, "orphan"), [])
        self.assertTrue(any("left unlinked" in n for n in a.notes))

    def test_catch_all_account_flagged(self):
        accs = rows("account", {"account_id": "A1", "owner": "U1"}, {"account_id": "A2", "owner": "U1"})
        cons = rows("contact", *({"contact_id": f"K{i}", "email": f"p{i}@x.example", "account_id": "A1"}
                                 for i in range(12)))
        a = run([opp(1)], cfg(catch_all_children=10), account=accs, contact=cons)
        self.assertEqual(flagged(a, "account_hierarchy"), ["A1"])
        self.assertIn("catch-all", next(i["detail"] for i in a.issues if i["record_id"] == "A1"))


class ProductLedSignupsAreABacklog(unittest.TestCase):
    """Round 2: in a product-led motion, sign-up contacts with no company yet were medium-severity orphans and the
    fix said to link every contact to an account (read as: park them under a catch-all). Wiki
    connective/data-model.md (sign-ups create contacts and are matched automatically; leave unmatched records
    unlinked, no catch-all "Unassigned" account) and segments/plg.md: a matching backlog, a note at most."""

    ACCS = rows("account", {"account_id": "A1", "owner": "U1"})

    def signups(self, n=8, source="Product sign-up"):
        return [{"contact_id": f"S{i}", "email": f"u{i}@s{i}.example", "account_id": "", "lead_source": source}
                for i in range(n)]

    def test_detected_from_signup_sources(self):
        cons = rows("contact", *self.signups(),
                    {"contact_id": "K1", "email": "a@x.example", "account_id": "A1", "lead_source": "Outbound"})
        a = run([opp(1)], account=self.ACCS, contact=cons)
        self.assertEqual(flagged(a, "orphan"), [])
        self.assertFalse([i for i in a.issues if i["object"] == "contact" and i["severity"] in ("medium", "high")])
        self.assertEqual(a.motion, ("plg", "detected: 8 of 9 contacts come from self-serve sign-ups"))
        note = next(n for n in a.notes if "matching backlog" in n.lower())
        self.assertIn("8 sign-up contacts", note)
        self.assertIn("catch-all", note)                       # says not to use one
        self.assertNotIn("catch-all", m.fix_text(a, "orphan").replace("never a catch-all", ""))
        self.assertNotIn("contacts must have an account", prevention_text(a))

    def test_motion_flag_without_a_source_column(self):
        cons = rows("contact", {"contact_id": "K1", "email": "a@x.example", "account_id": ""})
        self.assertEqual(flagged(run([opp(1)], account=self.ACCS, contact=cons), "orphan"), ["K1"])   # sales-led
        a = run([opp(1)], cfg(motion="plg"), account=self.ACCS, contact=cons)
        self.assertEqual(flagged(a, "orphan"), [])
        self.assertEqual(a.motion, ("plg", "set in the config"))

    def test_sales_led_contact_without_account_is_still_an_orphan(self):
        cons = rows("contact", *self.signups(1),
                    {"contact_id": "K1", "email": "a@x.example", "account_id": "", "lead_source": "Outbound"},
                    *({"contact_id": f"K{i}", "email": f"p{i}@x.example", "account_id": "A1", "lead_source": "Event"}
                      for i in range(2, 12)))
        a = run([opp(1)], account=self.ACCS, contact=cons)
        self.assertEqual(a.motion[0], "hybrid")         # some sign-ups, mostly sales-led
        self.assertEqual(flagged(a, "orphan"), ["K1"])         # the one sign-up is backlog, not an orphan
        self.assertTrue(any("1 sign-up contact" in n for n in a.notes))

    def test_blank_owner_other_source_words_and_signup_dates(self):
        users = rows("user", {"user_id": "U1", "name": "Ann", "active": "true"})
        for source in ("Self-service", "PLG", "Product", "Free trial"):
            cons = rows("contact", *({"contact_id": f"S{i}", "email": f"u{i}@s{i}.example", "account_id": "",
                                      "owner": "", "lead_source": source} for i in range(5)))
            with self.subTest(source=source):
                a = run([opp(1)], account=self.ACCS, contact=cons, user=users)
                self.assertEqual(a.motion[0], "plg")
                self.assertEqual([i for i in a.issues if i["object"] == "contact"], [])   # no orphan, no "no owner"
        cons = rows("contact", *({"contact_id": f"S{i}", "email": f"u{i}@s{i}.example", "account_id": "",
                                  "signup_date": "2026-10-01"} for i in range(3)))
        self.assertEqual(flagged(run([opp(1)], account=self.ACCS, contact=cons), "orphan"), [])
        for v in ("product_led", "Product led", "PLG", "sales led"):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "c.json")
                with open(p, "w") as fh:
                    fh.write('{"motion": "%s"}' % v)
                self.assertIn(m.load_config(p)["motion"], ("plg", "sales-led"))

    def test_bad_motion_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            with open(p, "w") as fh:
                fh.write('{"motion": "viral"}')
            with self.assertRaises(ValueError):
                m.load_config(p)


class SegmentDefaults(unittest.TestCase):
    """Wiki segments/early-stage.md (about five stages), segments/enterprise.md (6-8)."""

    def test_segment_sets_max_open_stages(self):
        c = m.load_config(None)
        self.assertEqual(c["max_open_stages"], 8)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            with open(p, "w") as fh:
                fh.write('{"segment": "smb"}')
            self.assertEqual(m.load_config(p)["max_open_stages"], 5)
            with open(p, "w") as fh:
                fh.write('{"segment": "smb", "max_open_stages": 7}')
            self.assertEqual(m.load_config(p)["max_open_stages"], 7)   # an explicit value wins


class ShippedExample(unittest.TestCase):
    """examples/data-audit is regenerated from sample-data and shows the wiki-backed behaviour."""
    EX = os.path.join(HERE, "..", "..", "..", "examples", "data-audit")

    def test_example_has_no_child_owner_defect_and_reports_new_metrics(self):
        import csv
        import json
        with open(os.path.join(self.EX, "issues.csv"), newline="", encoding="utf-8") as fh:
            ids = {r["record_id"] for r in csv.DictReader(fh) if r["check"] == "account_hierarchy"}
        self.assertNotIn("A0125", ids)
        with open(os.path.join(self.EX, "audit_summary.json"), encoding="utf-8") as fh:
            summary = json.load(fh)
        self.assertEqual(summary["duplicate_rates"]["account"]["surplus"], 4)
        self.assertTrue(summary["stage_completeness"])
        with open(os.path.join(self.EX, "prevention_rules.md"), encoding="utf-8") as fh:
            self.assertNotIn("update child owners", fh.read())


if __name__ == "__main__":
    unittest.main()
