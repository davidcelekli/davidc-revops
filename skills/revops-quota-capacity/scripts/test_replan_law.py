#!/usr/bin/env python3
"""Unit tests for the in-year reforecast triggers and the plan change rules by country, on small hand-computed
fixtures. Expected values are worked out by hand in the comments, never taken from the script's constants.

The reforecast world: four SMB AEs ramped long ago, each booking 10,000 a month of new business in 2026, so the
model's productivity is 120,000 a year, 10,000 a month per seat, with no attrition last year. Target 480,000:
planned-to-date on an even split is 40,000 a month.
Run: python3 -B -m unittest test_replan_law.py (from this folder)."""

import csv
import json
import os
import random
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quota_capacity as qc  # noqa: E402
import test_quota_capacity as tq  # noqa: E402

ROSTER_C = tq.ROSTER + ["country", "state"]
FOUR = [{"rep": f"R{i}", "role": "AE", "segment": "SMB", "start_date": "2020-01-06", "quota": "150000",
         "prior_quota": "150000", "ote": "50000", "currency": "USD"} for i in range(4)]
HISTORY = [{"deal_id": f"H{i}-{m}", "rep": f"R{i}", "close_date": f"2026-{m:02d}-15", "amount": "10000",
            "currency": "USD", "type": "New Business"} for i in range(4) for m in range(1, 13)]
BASE = {"target": 480000}


def in_year(totals):
    """2027 bookings for R0: `totals` is each month's amount, January first."""
    return [{"deal_id": f"Y{m}", "rep": "R0", "close_date": f"2027-{m:02d}-10", "amount": str(a), "currency": "USD",
             "type": "New Business"} for m, a in enumerate(totals, start=1) if a]


class Replan(tq.Base):
    def triggers(self, roster=None, bookings=(), cfg=None, as_of="2027-06-30", comp=None):
        self.go(roster or FOUR, HISTORY + list(bookings), {**BASE, **(cfg or {})}, comp=comp, as_of=as_of)
        return {t["trigger"]: t for t in self.s["replan"]["triggers"]}

    # ----- T1 bookings pace
    def test_pace_below_the_band_two_month_ends_running_fires(self):
        # as of 2027-03-31: planned 80,000 by February and 120,000 by March. Booked 70,000 (87.5%) then 100,000 (83%)
        t = self.triggers(bookings=in_year([35000, 35000, 30000]), as_of="2027-03-31")["T1_pace"]
        self.assertEqual((t["fired"], t["measured"], t["plan_assumption"]), ("yes", 100000.0, 120000.0))
        self.assertIn("even split", t["detail"])

    def test_pace_exactly_at_the_band_does_not_fire(self):
        # 72,000 of 80,000 and 108,000 of 120,000: exactly 90%, not below it
        t = self.triggers(bookings=in_year([36000, 36000, 36000]), as_of="2027-03-31")["T1_pace"]
        self.assertEqual(t["fired"], "no")
        self.assertIn("(90%)", t["detail"])

    def test_one_bad_month_end_does_not_fire(self):
        # February 70,000 of 80,000 (below), March 110,000 of 120,000 (92%, inside)
        t = self.triggers(bookings=in_year([35000, 35000, 40000]), as_of="2027-03-31")["T1_pace"]
        self.assertEqual(t["fired"], "no")

    def test_pace_needs_enough_complete_months(self):
        t = self.triggers(bookings=in_year([1000]), as_of="2027-01-31")["T1_pace"]
        self.assertEqual(t["fired"], "not assessed")
        self.assertIn("1 complete month(s)", t["detail"])

    def test_a_partial_month_is_not_a_month_end(self):
        self.triggers(bookings=in_year([40000, 40000, 40000]), as_of="2027-03-30")
        self.assertEqual(self.s["replan"]["months_elapsed"], 2)
        self.assertEqual(self.s["replan"]["bookings_to_date"], 80000.0)   # to the end of February

    def test_the_plans_own_split_sets_planned_to_date(self):
        # split 10/20/30/40: the first quarter expects 480,000 x 10% = 48,000; 50,000 booked is on plan
        t = self.triggers(bookings=in_year([20000, 20000, 10000]), cfg={"quota_quarter_split": [10, 20, 30, 40]},
                          as_of="2027-03-31")["T1_pace"]
        self.assertEqual((t["fired"], t["plan_assumption"]), ("no", 48000.0))
        self.assertNotIn("even split", t["detail"])

    def test_capacity_to_date_is_reported_beside_planned_to_date(self):
        self.triggers(bookings=in_year([40000] * 6))
        r = self.s["replan"]
        self.assertEqual((r["planned_to_date"], r["capacity_to_date"], r["bookings_to_date"]),
                         (240000.0, 240000.0, 240000.0))   # 4 seats x 10,000 x 6 months
        self.assertIn("The pace trigger uses planned-to-date.", self.report)

    def test_other_currency_bookings_are_left_out_and_named(self):
        eur = [{"deal_id": "E1", "rep": "R1", "close_date": "2027-02-10", "amount": "1000000", "currency": "EUR",
                "type": "New Business"}]
        t = self.triggers(bookings=in_year([35000, 35000, 30000]) + eur, as_of="2027-03-31")["T1_pace"]
        self.assertEqual((t["fired"], t["measured"]), ("yes", 100000.0))
        self.assertIn("Bookings in another currency this year are left out, never converted or added: €1,000,000 (1 rows)",
                      self.report)

    # ----- T2 planned seats
    HIRES = {"planned_hires": [{"role": "AE", "segment": "SMB", "approved": "2027-01-01", "count": 2}]}

    def starter(self, name, start, seg="SMB"):
        return {"rep": name, "role": "AE", "segment": seg, "start_date": start, "quota": "150000", "ote": "50000",
                "currency": "USD"}

    def test_empty_seat_past_grace_fires(self):
        # two seats expected 2027-04-01; one filled 2027-04-10, the other still empty a month and more later
        t = self.triggers(FOUR + [self.starter("New A", "2027-04-10")], cfg=self.HIRES)["T2_seats"]
        self.assertEqual((t["fired"], t["measured"], t["plan_assumption"]), ("yes", 1, 2))
        self.assertIn("filled by New A from 2027-04-10", t["detail"])
        self.assertIn("still empty", t["detail"])

    def test_both_seats_filled_does_not_fire(self):
        t = self.triggers(FOUR + [self.starter("New A", "2027-04-10"), self.starter("New B", "2027-05-03")],
                          cfg=self.HIRES)["T2_seats"]
        self.assertEqual((t["fired"], t["measured"]), ("no", 0))

    def test_inside_the_grace_month_does_not_fire(self):
        # expected 2027-04-01; on 2027-04-30 the month's grace has not run out
        t = self.triggers(cfg=self.HIRES, as_of="2027-04-30")["T2_seats"]
        self.assertEqual((t["fired"], t["measured"], t["plan_assumption"]), ("no", 0, 2))

    def test_a_start_in_another_segment_fills_no_seat(self):
        t = self.triggers(FOUR + [self.starter("Ent A", "2027-04-10", "Enterprise")], cfg=self.HIRES)["T2_seats"]
        self.assertEqual(t["measured"], 2)

    def test_no_planned_hires(self):
        t = self.triggers()["T2_seats"]
        self.assertEqual((t["fired"], t["detail"]), ("no", "the plan has no planned hires"))

    def test_a_filled_seat_is_not_counted_twice_in_the_plan(self):
        # the plan as built is the roster at plan start plus the planned hires; the 2027 start is the hire, not a seat
        self.triggers(FOUR + [self.starter("New A", "2027-04-10")], cfg=self.HIRES)
        with_start = self.s["plan"]["capacity_net"]
        self.triggers(cfg=self.HIRES)
        self.assertEqual(self.s["plan"]["capacity_net"], with_start)

    # ----- T3 attrition
    def ten(self, leave_on=()):
        rows = [{"rep": f"S{i}", "role": "AE", "segment": "SMB", "start_date": "2020-01-06", "quota": "150000",
                 "currency": "USD"} for i in range(10)]
        for i, day in enumerate(leave_on):
            rows[i]["end_date"], rows[i]["leave_type"] = day, "Resigned"
        return rows

    def attrition(self, n, rate):
        # 10 heads at every month start (the leavers go in June, after its first day): expected = rate x 10 x 6/12
        roster = self.ten([f"2027-06-{10 + i}" for i in range(n)])
        self.go(roster, None, {**BASE, "attrition_by_role": {"AE": rate}}, as_of="2027-06-30")
        return {t["trigger"]: t for t in self.s["replan"]["triggers"]}["T3_attrition"]

    def test_attrition_at_the_ratio_but_one_extra_does_not_fire(self):
        t = self.attrition(3, 0.4)          # expected 2.0: 3 is 1.5x but only 1 more
        self.assertEqual((t["fired"], t["measured"], t["plan_assumption"]), ("no", 3, 2.0))

    def test_attrition_at_the_ratio_and_two_extra_fires(self):
        t = self.attrition(6, 0.8)          # expected 4.0: 6 is exactly 1.5x and exactly 2 more
        self.assertEqual((t["fired"], t["plan_assumption"]), ("yes", 4.0))

    def test_attrition_two_extra_but_under_the_ratio_does_not_fire(self):
        t = self.attrition(7, 0.99)         # expected 4.95: 7 is 2.05 more but only 1.41x
        self.assertEqual((t["fired"], t["plan_assumption"]), ("no", 4.95))

    def test_unplanned_starts_are_listed(self):
        roster = self.ten(["2027-02-10"]) + [{"rep": "Back Fill", "role": "AE", "segment": "SMB",
                                              "start_date": "2027-03-01", "quota": "150000", "currency": "USD"}]
        self.go(roster, None, BASE, as_of="2027-06-30")
        t = {t["trigger"]: t for t in self.s["replan"]["triggers"]}["T3_attrition"]
        self.assertIn("unplanned starts (backfills): Back Fill (AE) 2027-03-01", t["detail"])

    # ----- T4 projection
    def test_projection_on_plan_does_not_fire(self):
        # 200,000 booked + 4 seats x 10,000 x 6 months = 440,000: 92%
        t = self.triggers(bookings=in_year([40000, 40000, 40000, 40000, 40000]))["T4_projection"]
        self.assertEqual((t["fired"], t["measured"]), ("no", 440000.0))

    def test_projection_after_a_leaver_fires_high(self):
        # R3 leaves 2027-05-31: 200,000 + 3 seats x 60,000 = 380,000: 79%, under 85%: high
        roster = [dict(r) for r in FOUR]
        roster[3].update(end_date="2027-05-31", leave_type="Resigned")
        t = self.triggers(roster, in_year([40000] * 5))["T4_projection"]
        self.assertEqual((t["fired"], t["measured"]), ("yes", 380000.0))
        self.assertEqual(self.s["replan"]["projected_coverage"], 0.7917)
        f = [f for f in self.s["findings"] if f["id"] == "QC-PLAN-1"]
        self.assertEqual(f[0]["severity"], "high")

    def test_projection_between_the_edges_is_medium(self):
        # 230,000 + 180,000 = 410,000: 85.4%, under 90% but not under 85%
        roster = [dict(r) for r in FOUR]
        roster[3].update(end_date="2027-05-31", leave_type="Resigned")
        t = self.triggers(roster, in_year([46000] * 5))["T4_projection"]
        self.assertEqual(t["fired"], "yes")
        self.assertEqual([f["severity"] for f in self.s["findings"] if f["id"] == "QC-PLAN-1"], ["medium"])

    def test_projection_exactly_at_the_band_does_not_fire(self):
        # 252,000 + 180,000 = 432,000 = 90% of 480,000
        roster = [dict(r) for r in FOUR]
        roster[3].update(end_date="2027-05-31", leave_type="Resigned")
        t = self.triggers(roster, in_year([50400] * 5))["T4_projection"]
        self.assertEqual((t["fired"], t["measured"]), ("no", 432000.0))

    def test_an_empty_planned_seat_is_pushed_out_from_today(self):
        # one seat expected 2027-04-01, still empty on 2027-06-30: it starts no earlier than 2027-09-30, so the
        # projection gains less than the plan's own hire did
        cfg = {"planned_hires": [{"role": "AE", "segment": "SMB", "approved": "2027-01-01", "count": 1}]}
        t = self.triggers(bookings=in_year([40000] * 5), cfg=cfg)["T4_projection"]
        self.assertIn("1 overdue empty planned seat(s) starting 3 months from now", t["detail"])
        self.assertGreater(t["measured"], 440000.0)
        self.assertLess(t["measured"] - 440000.0, self.s["plan"]["planned_hires"][0]["capacity_each"])

    def test_a_seat_not_yet_due_keeps_its_date(self):
        # approved 2027-05-01: expected 2027-08-01, after the as-of date; it is not overdue, so it is not pushed out
        cfg = {"planned_hires": [{"role": "AE", "segment": "SMB", "approved": "2027-05-01", "count": 1}]}
        t = self.triggers(bookings=in_year([40000] * 5), cfg=cfg)
        self.assertEqual(t["T2_seats"]["fired"], "no")
        self.assertIn("0 overdue empty planned seat(s)", t["T4_projection"]["detail"])
        self.assertAlmostEqual(t["T4_projection"]["measured"] - 440000.0,
                               self.s["plan"]["planned_hires"][0]["capacity_each"], delta=1)

    # ----- when it applies, and what it says
    def test_before_the_plan_year_nothing_runs(self):
        self.go(FOUR, HISTORY, BASE, as_of="2026-12-31")
        r = self.s["replan"]
        self.assertEqual((r["in_plan_year"], r["triggers"], r["triggers_fired"], r["months_elapsed"]),
                         (False, [], None, None))
        self.assertEqual(self.rows("replan.csv"), [])
        self.assertIn("Not assessed: the plan year has not started.", self.report)

    def test_after_the_plan_year_nothing_runs(self):
        self.go(FOUR, HISTORY, BASE, as_of="2028-01-15")
        self.assertIn("the plan year has ended", self.s["replan"]["reason"])

    def test_nothing_fired_is_zero_not_null(self):
        self.triggers(bookings=in_year([40000] * 6))
        self.assertEqual(self.s["replan"]["triggers_fired"], 0)
        self.assertNotIn("QC-PLAN-1", [f["id"] for f in self.s["findings"]])
        self.assertEqual([r["fired"] for r in self.rows("replan.csv")], ["no", "no", "no", "no"])

    def test_finding_names_the_plan_version_and_the_rule(self):
        self.triggers(bookings=in_year([35000, 35000, 30000]), cfg={"plan_version": "FY27 v1"}, as_of="2027-03-31")
        f = next(f for f in self.s["findings"] if f["id"] == "QC-PLAN-1")
        self.assertIn("the plan of record (FY27 v1) needs a reforecast", f["finding"])
        self.assertIn("new named version beside the plan of record", f["finding"])
        self.assertIn("written relief rule", self.report)
        self.assertEqual(f["value"], 1)

    def test_no_target_is_not_assessed(self):
        self.go(FOUR, HISTORY + in_year([1000] * 6), {}, as_of="2027-06-30")
        t = {t["trigger"]: t for t in self.s["replan"]["triggers"]}
        self.assertEqual((t["T1_pace"]["fired"], t["T4_projection"]["fired"]), ("not assessed", "not assessed"))

    def test_config_keys_are_checked(self):
        for bad in ({"replan_pace_band": 1.5}, {"replan_months": 0}, {"plan_version": 3},
                    {"replan_attrition_ratio": -1}):
            with self.subTest(bad=bad):
                res = self.go(FOUR, None, bad, expect=1)
                self.assertIn(next(iter(bad)), res["error"])

    def test_row_and_date_order_do_not_change_the_triggers(self):
        roster = [dict(r) for r in FOUR] + [self.starter("New A", "2027-04-10")]
        roster[3].update(end_date="2027-05-31", leave_type="Resigned")
        book = HISTORY + in_year([35000, 35000, 30000, 30000, 30000])
        self.triggers(roster, book, self.HIRES)
        first = self.rows("replan.csv")
        rnd = random.Random(5)
        roster, book = roster[::-1], list(book)
        rnd.shuffle(book)
        for b in book:   # the same dates written day first: 15/03/2027
            y, m, d = b["close_date"].split("-")
            b["close_date"] = f"{d}/{m}/{y}"
        self.triggers(roster, book, {**self.HIRES, "date_order": "dmy"})
        self.assertEqual(self.rows("replan.csv"), first)


class InYearSnapshot(unittest.TestCase):
    """The plan sections of an in-year run read the plan as built: the same as a run at plan start on the same files
    with the 2027 rows taken out."""

    def test_plan_as_built_matches_a_run_before_the_year(self):
        import tempfile
        import shutil
        sample = os.path.join(HERE, "..", "sample-data", "in-year")
        if not os.path.isdir(sample):
            self.skipTest("in-year sample not alongside")
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(sample, "roster.csv"), newline="", encoding="utf-8") as fh:
                rd = csv.DictReader(fh)
                cols, rows = rd.fieldnames, list(rd)
            kept = []
            for r in rows:
                if r["start_date"] >= "2027-01-01":
                    continue
                if r["end_date"] > "2027-01-01":
                    r["end_date"], r["leave_type"] = "", ""
                kept.append(r)
            with open(os.path.join(d, "roster.csv"), "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                w.writerows(kept)
            with open(os.path.join(sample, "bookings.csv"), newline="", encoding="utf-8") as fh:
                rd = csv.DictReader(fh)
                bcols, brows = rd.fieldnames, [b for b in rd if b["close_date"] < "2027-01-01"]
            with open(os.path.join(d, "bookings.csv"), "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=bcols)
                w.writeheader()
                w.writerows(brows)
            common = ["--comp-plan", os.path.join(sample, "comp_plan.json"), "--config",
                      os.path.join(sample, "config.json")]
            a, b = os.path.join(d, "a"), os.path.join(d, "b")
            self.assertEqual(tq.run("--roster", os.path.join(sample, "roster.csv"), "--bookings",
                                    os.path.join(sample, "bookings.csv"), *common, "--as-of", "2027-06-30",
                                    "--out", a)[0], 0)
            self.assertEqual(tq.run("--roster", os.path.join(d, "roster.csv"), "--bookings",
                                    os.path.join(d, "bookings.csv"), *common, "--as-of", "2026-12-31", "--out", b)[0], 0)
            for name in ("capacity.csv", "quota_ote.csv", "attrition.csv"):   # attainment lists every rep on file
                with open(os.path.join(a, name), encoding="utf-8") as fa, open(os.path.join(b, name),
                                                                               encoding="utf-8") as fb:
                    self.assertEqual(fa.read(), fb.read(), name)
        finally:
            shutil.rmtree(d, ignore_errors=True)


# ---------------------------------------------------------------- plan change rules by country

def seller(name, country="", state="", start="2024-01-08", end=""):
    return {"rep": name, "role": "AE", "segment": "SMB", "start_date": start, "end_date": end, "quota": "150000",
            "ote": "50000", "currency": "USD", "country": country, "state": state}


PLAN = {"effective_date": "2027-01-01", "roles": {"AE": {"credit": {"new": 1, "expansion": 1}, "clawback_days": 90}}}


class Law(tq.Base):
    def law(self, sellers, change=None, plan=None, cols=ROSTER_C):
        comp = dict(plan or PLAN)
        if change is not None:
            comp["change"] = change
        args = ["--roster", self.csv("roster.csv", cols, sellers), "--comp-plan", self.js("comp.json", comp),
                "--config", self.js("config.json", {"plan_start": "2027-01-01", "currency": "USD"}),
                "--as-of", "2026-12-31", "--out", self.out]
        code, res = tq.run(*args)
        self.assertEqual(code, 0, res)
        with open(os.path.join(self.out, "quota_capacity_summary.json"), encoding="utf-8") as fh:
            self.s = json.load(fh)
        with open(os.path.join(self.out, "report.md"), encoding="utf-8") as fh:
            self.report = fh.read()
        return [(r["check"], r["status"], r["evidence"]) for r in self.rows("comp_audit.csv")
                if r["check"].startswith("law_")]

    def checks(self, rows, eu=False):
        """(check, status) pairs; the EU row (every DE, NL, FR seller brings it) only when asked for."""
        return sorted((c, s) for c, s, _ in rows if eu or c != "law_EU")

    def test_no_country_column_no_rows(self):
        rows = self.law([seller("A")], {"structure_changed": True}, cols=tq.ROSTER)
        self.assertEqual(rows, [])
        self.assertEqual(self.s["plan_change_law"]["reason"], "not assessed: no country column in the roster")

    def test_germany_works_council(self):
        de = [seller("A", "DE"), seller("B", "de")]
        base = {"structure_changed": True, "targets_communicated": "2026-12-01"}
        for wc, agreed, want in (("yes", None, [("law_DE", "flag")]), ("unknown", None, [("law_DE", "review")]),
                                 (None, None, [("law_DE", "review")]), ("yes", "2027-02-01", [("law_DE", "flag")]),
                                 ("yes", "2026-12-15", []), ("no", None, [])):
            with self.subTest(wc=wc, agreed=agreed):
                ent = {"country": "DE", "agreed": agreed, **({"works_council": wc} if wc else {})}
                rows = self.law(de, {**base, "entities": [ent]})
                self.assertEqual([x for x in self.checks(rows) if x[0] == "law_DE"], want)
        self.assertIn("| DE | 2 |", self.report)   # the decoy still shows in the table

    def test_germany_targets_late_or_missing(self):
        de = [seller("A", "DE")]
        ent = [{"country": "DE", "works_council": "yes", "agreed": "2026-12-01"}]
        for change, want in (({"targets_communicated": "2027-02-15"}, ["review"]), ({"announced": "2026-11-01"}, []),
                             ({}, ["review"])):
            with self.subTest(change=change):
                rows = self.law(de, {"structure_changed": True, "entities": ent, **change})
                self.assertEqual([s for c, s in self.checks(rows) if c == "law_DE"], want)
        rows = self.law(de, {"structure_changed": False, "targets_communicated": "2027-02-15"})
        self.assertEqual(self.checks(rows), [("law_DE", "review")])   # targets only: the works-council row stays out

    def test_netherlands(self):
        nl = [seller("A", "NL")]
        ok = {"country": "NL", "works_council": "yes", "consent": "2026-12-10", "change_clause": True}
        self.assertEqual([x for x in self.checks(self.law(nl, {"structure_changed": True, "entities": [ok]}))
                          if x[0] == "law_NL"], [])
        rows = self.law(nl, {"structure_changed": True, "entities": [{"country": "NL", "works_council": "yes"}]})
        self.assertEqual([x for x in self.checks(rows) if x[0] == "law_NL"], [("law_NL", "flag"), ("law_NL", "review")])
        self.assertIn("written change clause: not stated", " ".join(e for _, _, e in rows))

    def test_france(self):
        fr = [seller("A", "FR")]
        for ent, want in (({"contractual_formula": True, "agreement_share": 0.7}, ["flag"]),
                          ({}, ["review"]), ({"contractual_formula": True, "agreement_share": 1.0}, []),
                          ({"contractual_formula": False}, [])):
            with self.subTest(ent=ent):
                rows = self.law(fr, {"structure_changed": True, "targets_communicated": "2026-12-20",
                                     "entities": [{"country": "FR", **ent}]})
                self.assertEqual([s for c, s in self.checks(rows) if c == "law_FR"], want)
        rows = self.law(fr, {"structure_changed": False, "targets_communicated": "2027-03-01"})
        self.assertEqual([x for x in self.checks(rows) if x[0] == "law_FR"], [("law_FR", "review")])
        self.assertIn("Cass. soc. 02.03.2011", self.report)

    def test_great_britain(self):
        self.assertEqual([x for x in self.checks(self.law([seller("A", "UK")], {"structure_changed": True}))
                          if x[0] == "law_GB"], [("law_GB", "review")])
        self.assertIn("commencement not confirmed", self.report)
        self.assertEqual([x for x in self.checks(self.law([seller("A", "GB")], {"structure_changed": False}))
                          if x[0] == "law_GB"], [])

    def test_us_states_from_a_separate_state_column(self):
        team = [seller("A", "US", "ca"), seller("B", "US", "CA"), seller("C", "US-NY")]
        for signed, want in (({"US-CA": 0.8, "US-NY": 1.0}, [("law_US-CA", "flag")]),
                             ({"US-NY": 0.5}, [("law_US-CA", "review"), ("law_US-NY", "flag")]),
                             ({"US-CA": 1.0, "US-NY": 1.0}, [])):
            with self.subTest(signed=signed):
                rows = self.law(team, {"structure_changed": False, "signed_share": signed})
                self.assertEqual(self.checks(rows, eu=True), want)
        self.assertEqual(self.s["plan_change_law"]["countries"], {"US-CA": 2, "US-NY": 1})

    def test_a_us_seller_with_no_state_goes_to_scope(self):
        rows = self.law([seller("A", "US")], {"structure_changed": False})
        self.assertEqual(self.checks(rows), [("law_scope", "review")])
        self.assertIn("needs a state", rows[0][2])

    def test_eu_criteria(self):
        # Italy: the EU row, and law_scope too, since the table covers no Italian law
        for cp, want in ((False, [("law_EU", "review"), ("law_scope", "review")]),
                         (None, [("law_EU", "review"), ("law_scope", "review")]), (True, [("law_scope", "review")])):
            with self.subTest(cp=cp):
                rows = self.law([seller("A", "IT")], {"structure_changed": False, "criteria_published": cp})
                self.assertEqual(self.checks(rows, eu=True), want)

    def test_uncovered_country_goes_to_scope(self):
        rows = self.law([seller("A", "JP"), seller("B", "JP"), seller("C", "")], {"structure_changed": False})
        self.assertEqual(self.checks(rows), [("law_scope", "review")])
        self.assertIn("JP (2)", rows[0][2])
        self.assertIn("(blank) (1)", rows[0][2])

    def test_missing_change_block(self):
        mid = {**PLAN, "effective_date": "2027-04-01"}
        rows = self.law([seller("A", "DE")], None, plan=mid)
        self.assertEqual(self.checks(rows), [("law_change_details", "review")])
        self.assertIn("Not provided is not a pass", " ".join(f["finding"] for f in self.s["findings"]))
        rows = self.law([seller("A", "DE")], None)
        self.assertEqual(rows, [])
        self.assertEqual(self.s["plan_change_law"]["reason"], "not assessed: the comp plan has no change block")

    def test_structure_not_stated(self):
        rows = self.law([seller("A", "DE")], {"targets_communicated": "2026-12-01"})
        self.assertEqual(self.checks(rows), [("law_change_details", "review")])

    def test_accounting_only_when_the_structure_changed(self):
        self.assertIn(("law_accounting", "review"), self.checks(self.law([seller("A", "JP")], {"structure_changed": True})))
        self.assertNotIn("law_accounting", [c for c, _ in self.checks(self.law([seller("A", "JP")],
                                                                               {"structure_changed": False}))])

    def test_only_sellers_in_seat_at_plan_start_or_after_count(self):
        rows = self.law([seller("A", "JP", end="2026-06-30"), seller("B", "DE")], {"structure_changed": False,
                                                                                   "targets_communicated": "2026-12-01"})
        self.assertEqual(self.checks(rows), [])
        self.assertEqual(self.s["plan_change_law"]["countries"], {"DE": 1})

    def test_findings_follow_the_comp_mapping(self):
        self.law([seller("A", "DE")], {"structure_changed": True, "targets_communicated": "2027-02-01",
                                       "entities": [{"country": "DE", "works_council": "yes"}]})
        got = sorted((f["id"], f["severity"]) for f in self.s["findings"] if f["id"].startswith("QC-COMP-law_"))
        self.assertEqual(got, [("QC-COMP-law_DE", "medium"), ("QC-COMP-law_DE", "review"),
                               ("QC-COMP-law_EU", "review"), ("QC-COMP-law_accounting", "review")])
        f = next(f for f in self.s["findings"] if f["id"] == "QC-COMP-law_DE")
        self.assertIn("Not legal advice", f["definition"])
        self.assertIn("BetrVG §87(1) Nr. 10", f["source"])

    def test_a_bad_change_block_stops_the_run(self):
        for bad in ({"structure_changed": "yes"}, {"entities": [{"country": "DE", "works_council": "maybe"}]},
                    {"signed_share": {"US-CA": 2}}, {"announced": "soon"}):
            with self.subTest(bad=bad):
                args = ["--roster", self.csv("roster.csv", ROSTER_C, [seller("A", "DE")]), "--comp-plan",
                        self.js("comp.json", {**PLAN, "change": bad}), "--as-of", "2026-12-31", "--out", self.out]
                code, res = tq.run(*args)
                self.assertEqual(code, 1)
                self.assertIn("change", res["error"])


if __name__ == "__main__":
    unittest.main()
