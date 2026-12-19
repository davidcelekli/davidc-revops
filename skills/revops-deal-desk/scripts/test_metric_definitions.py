#!/usr/bin/env python3
"""Each metric as its wiki page defines it (skills/revops-complete-audit/references/wiki/metrics/):
SLA compliance rate (an open request past its service level is a miss), average discount by band (per rep,
segment and week of quarter weighted by list value), deal desk turnaround (business hours, the clock stopped while
waiting on the rep, by request type), security review cycle time (seller and buyer time apart, by review type, the
wiki's late-find rule) and contract cycle time (renewals and self-serve left out, by size band and paper).

Every test plants the case the old code got wrong next to a decoy that must not change.
Run: python3 -m unittest test_metric_definitions.py (from this folder)."""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deal_check as m  # noqa: E402
from test_deal_process import DEALS, EVENTS, SAMPLE, line, read_csv, run, write_csv  # noqa: E402

# The wiki's machine-readable definition of each metric (generated from its Metric page). The
# behaviour tests below also check the wiki still says what this skill does, so changing either
# side alone fails a test.
_WIKI_METRICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                             "revops-complete-audit", "references", "wiki", "metrics.json")


def wiki_spec(case, slug):
    if not os.path.exists(_WIKI_METRICS):
        case.skipTest("the wiki is not installed next to this skill")
    with open(_WIKI_METRICS, encoding="utf-8") as fh:
        import json as _json
        return next(m["spec"] for m in _json.load(fh)["metrics"] if m["slug"] == slug)



def report(out):
    with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
        return fh.read()


# ---------- SLA compliance rate ----------

SLA_ROWS = [
    # Friday 27 Nov 10:00, CFO (16 business hours): due Tuesday 1 Dec 10:00 (7 h Fri, 8 h Mon, 1 h Tue), never decided
    {"request_id": "C9", "deal_id": "D1", "level": "CFO", "requested_at": "2026-11-27T10:00", "decided_at": ""},
    {"request_id": "C1", "deal_id": "D1", "level": "CFO", "requested_at": "2026-11-02T09:00",
     "decided_at": "2026-11-02T15:00"},
    {"request_id": "C2", "deal_id": "D3", "level": "CFO", "requested_at": "2026-11-03T09:00",
     "decided_at": "2026-11-03T12:00"},
    # a level whose only request is open and overdue still shows up
    {"request_id": "V1", "deal_id": "D3", "level": "VP Sales", "requested_at": "2026-11-16T09:00", "decided_at": ""},
]


class SlaCompliance(unittest.TestCase):
    def run_at(self, as_of, rows=SLA_ROWS):
        with tempfile.TemporaryDirectory() as d:
            ap = write_csv(os.path.join(d, "approvals.csv"), rows)
            s, out = run(d, "--approval-requests", ap, as_of=as_of)
            return s["approval_turnaround"], report(out), read_csv(os.path.join(out, "approval_turnaround.csv"))

    def test_open_request_past_its_service_level_is_a_miss(self):
        self.assertEqual(wiki_spec(self, "sla-compliance-rate")["cohort"], "due_in_period")
        t, text, rows = self.run_at("2026-12-02")
        cfo = t["by_level"]["CFO"]
        self.assertEqual(cfo["n"], 2)                         # turnaround is still decided requests only
        self.assertEqual(cfo["within_sla"], 2)
        self.assertEqual(cfo["within_rate"]["n"], 3)          # the open, overdue C9 is in the base
        self.assertEqual(cfo["open_past_due"], 1)
        self.assertEqual([x["request_id"] for x in t["open_past_due"]], ["V1", "C9"])
        self.assertEqual(t["by_level"]["VP Sales"]["within_rate"]["n"], 1)
        self.assertEqual(t["by_level"]["VP Sales"]["within_sla"], 0)
        self.assertEqual(t["sla_compliance"]["k"], 2)
        self.assertEqual(t["sla_compliance"]["n"], 4)
        self.assertIn("CFO", text)
        self.assertIn("2 of 3 within", text)
        self.assertNotIn("2 of 2 within", text)
        row = next(r for r in rows if r["request_id"] == "C9")
        self.assertEqual(row["status"], "open past due")
        self.assertEqual(row["due_at"], "2026-12-01T10:00")
        # the decided-only list keeps its meaning
        self.assertEqual(t["over_sla"], [])

    def test_open_request_not_yet_due_is_pending(self):
        self.assertIn("items_not_yet_due", wiki_spec(self, "sla-compliance-rate")["excludes"])
        t, text, rows = self.run_at("2026-11-30")              # Monday: 15 of 16 business hours used
        cfo = t["by_level"]["CFO"]
        self.assertEqual(cfo["within_rate"]["n"], 2)
        self.assertEqual(cfo["pending"], 1)
        self.assertEqual([x["request_id"] for x in t["open_past_due"]], ["V1"])
        self.assertEqual(next(r for r in rows if r["request_id"] == "C9")["status"], "open, not yet due")
        self.assertIn("2 of 2 within", text)

    def test_inferred_as_of_is_said(self):
        # no --as-of: the run's as-of is the latest close date (D4, 2026-09-30), before C9 was even asked for
        t, text, rows = self.run_at(None)
        self.assertEqual(t["as_of"], "2026-09-30")
        self.assertIn("inferred", t["as_of_source"])
        self.assertIn("inferred", text)
        self.assertEqual(next(r for r in rows if r["request_id"] == "C9")["status"], "open, asked for after the as-of date")

    def test_open_request_waiting_on_the_rep_is_not_a_miss(self):
        rows = [dict(SLA_ROWS[0], decision="Waiting on rep"), SLA_ROWS[1]]
        t, _, out = self.run_at("2026-12-02", rows)
        self.assertEqual(t["by_level"]["CFO"]["within_rate"]["n"], 1)
        self.assertEqual(t["open_past_due"], [])
        self.assertEqual(next(r for r in out if r["request_id"] == "C9")["status"], "open, waiting on the rep")


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "approval_requests.csv")), "sample data not generated")
class SlaOnSample(unittest.TestCase):
    """The audit's case: AR0071 (CFO, Fri 27 Nov 10:00, never decided) falls due Tue 1 Dec 10:00."""

    def run_sample(self, as_of):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "out")
            import json
            import subprocess
            p = subprocess.run([sys.executable, os.path.join(HERE, "deal_check.py"),
                                "--deals", os.path.join(SAMPLE, "deals.csv"),
                                "--price-book", os.path.join(SAMPLE, "price_book.csv"), "--as-of", as_of,
                                "--approval-requests", os.path.join(SAMPLE, "approval_requests.csv"), "--out", out],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(out, "deal_desk_summary.json"), encoding="utf-8") as fh:
                return json.load(fh)["approval_turnaround"], report(out)

    def test_ar0071_is_a_breach_after_its_due_time(self):
        t, text = self.run_sample("2026-12-18")
        self.assertEqual([x["request_id"] for x in t["open_past_due"]], ["AR0071"])
        self.assertEqual(t["by_level"]["CFO"]["within_rate"]["n"], 3)
        self.assertIn("2 of 3 within", text)

    def test_ar0071_is_pending_at_the_documented_as_of(self):
        t, _ = self.run_sample("2026-11-30")
        self.assertEqual(t["open_past_due"], [])
        self.assertEqual(t["by_level"]["CFO"]["pending"], 1)


# ---------- average discount by band ----------

def rep_line(did, rep, seg, close, disc, qty):
    return dict(line(did, seg, "won", close, disc, qty=qty), rep=rep)


# R1: a 100-seat deal at 25% and an 8-seat deal at 5%: simple mean 15%, weighted by list (120,000 + 9,600) 23.5%
WEIGHT_DEALS = [rep_line("W1", "R1", "Enterprise", "2026-05-04", 25, 100),
                rep_line("W2", "R1", "Enterprise", "2026-05-05", 5, 8),
                # R2 (decoy): two deals of the same size, so weighted and simple mean agree at 10%
                rep_line("W3", "R2", "Startups", "2026-06-10", 8, 10),
                rep_line("W4", "R2", "Startups", "2026-06-11", 12, 10)]


class WeightedDiscountCuts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.s, cls.out = run(cls.tmp.name, "--discount-bands", deals=WEIGHT_DEALS)
        cls.a = cls.s["discounts"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_by_rep_is_weighted_by_list_value(self):
        self.assertEqual(wiki_spec(self, "average-discount-by-band")["aggregation"], "weighted_mean")
        r1 = next(r for r in self.a["by_rep"] if r["rep"] == "R1")
        self.assertEqual(r1["weighted_discount"], 23.5)
        self.assertEqual(r1["median_discount"], 15.0)
        self.assertEqual(r1["avg_discount"], 15.0)          # the simple mean is kept, and labelled
        r2 = next(r for r in self.a["by_rep"] if r["rep"] == "R2")
        self.assertEqual(r2["weighted_discount"], 10.0)
        self.assertIn("simple mean", self.a["simple_mean_basis"])

    def test_rep_outlier_rows_keep_their_shape(self):
        deals = [rep_line(f"O{i}", "R9", "Enterprise", "2026-05-04", 30, 10) for i in range(5)] + \
                [rep_line(f"N{i}", f"R{i}", "Enterprise", "2026-05-04", 2, 10) for i in range(5)]
        with tempfile.TemporaryDirectory() as d:
            s, out = run(d, deals=deals)
            text = report(out)
        self.assertEqual([set(x) for x in s["discounts"]["rep_outliers"]], [{"rep", "deals", "avg_discount", "vs_team"}])
        self.assertIn("| R9 | 5 | 30.0% | 30.0% | 30.0% | 1.88x **outlier** |", text)

    def test_weighted_basis_is_stated(self):
        self.assertIn("first-year", self.a["weighted_basis"])
        self.assertIn("first-year", report(self.out))

    def test_by_segment_and_week_are_weighted(self):
        ent = self.a["by_segment_weighted"]["Enterprise"]
        self.assertEqual(ent, {"deals": 2, "weighted_discount": 23.5, "median_discount": 15.0})
        self.assertEqual(self.a["by_segment"]["Enterprise"], 15.0)
        wk = self.a["by_week_of_quarter"]["5"]                 # 4 and 5 May 2026: week 5 of Q2
        self.assertEqual(wk["weighted_discount"], 23.5)
        self.assertEqual(wk["avg_discount"], 15.0)

    def test_report_leads_with_the_weighted_figures(self):
        text = report(self.out)
        self.assertIn("| R1 | 2 | 23.5% | 15.0% | 15.0% |", text)
        self.assertIn("- By segment (value-weighted): Enterprise 23.5% (median 15.0%, n=2)", text)
        self.assertIn("value-weighted discount, deals in brackets", text)
        self.assertIn("wk 5 23.5% (2)", text)

    def test_cuts_agree_with_discount_by_band(self):
        b = self.s["discount_by_band"]
        for seg, v in self.a["by_segment_weighted"].items():
            self.assertEqual(v["weighted_discount"], b["segment"][seg]["weighted_discount"], seg)
        for wk, v in self.a["by_week_of_quarter"].items():
            self.assertEqual(v["weighted_discount"], b["week_of_quarter"][wk]["weighted_discount"], wk)

    def test_two_currencies_are_never_added(self):
        deals = [dict(WEIGHT_DEALS[0], currency="USD"), dict(WEIGHT_DEALS[1], currency="EUR"),
                 dict(WEIGHT_DEALS[2], currency="USD")]
        with tempfile.TemporaryDirectory() as d:
            book = write_csv(os.path.join(d, "book.csv"), [
                {"product": "Seat", "unit": "seat/year", "list_price": 1200, "currency": "USD"},
                {"product": "Seat", "unit": "seat/year", "list_price": 1200, "currency": "EUR"}])
            s, _ = run(d, deals=deals, book=book)
        r1 = next(r for r in s["discounts"]["by_rep"] if r["rep"] == "R1")
        self.assertIsNone(r1["weighted_discount"])
        self.assertIsNone(s["discounts"]["by_segment_weighted"]["Enterprise"]["weighted_discount"])


# ---------- deal desk turnaround ----------

class Turnaround(unittest.TestCase):
    def run_rows(self, rows, as_of="2026-11-30"):
        with tempfile.TemporaryDirectory() as d:
            ap = write_csv(os.path.join(d, "approvals.csv"), rows)
            s, out = run(d, "--approval-requests", ap, as_of=as_of)
            return s["approval_turnaround"], report(out), read_csv(os.path.join(out, "approval_turnaround.csv"))

    def test_clock_stops_while_waiting_on_the_rep(self):
        spec = wiki_spec(self, "deal-desk-turnaround-time")
        self.assertEqual(spec["clock"], "business_hours")
        self.assertIn("waiting_on_requester", spec["excludes"])
        rows = [
            # Mon 9:00 to Tue 13:00 is 12 business hours; 8 of them (Mon 11:00 to Tue 11:00) waiting on the rep
            {"request_id": "P1", "level": "Manager", "request_type": "Discount", "requested_at": "2026-06-01T09:00",
             "waiting_on_rep_at": "2026-06-01T11:00", "rep_replied_at": "2026-06-02T11:00",
             "decided_at": "2026-06-02T13:00"},
            # decoy: no pause, 3 business hours
            {"request_id": "P2", "level": "Manager", "request_type": "Payment terms",
             "requested_at": "2026-06-03T09:00", "decided_at": "2026-06-03T12:00"}]
        t, text, out = self.run_rows(rows)
        hours = {r["request_id"]: float(r["business_hours"]) for r in out}
        self.assertEqual(hours, {"P1": 4.0, "P2": 3.0})
        self.assertEqual(float(next(r for r in out if r["request_id"] == "P1")["waiting_on_rep_hours"]), 8.0)
        self.assertEqual(t["by_level"]["Manager"]["within_sla"], 2)       # 12 raw hours would breach the 8
        self.assertEqual(t["over_sla"], [])
        self.assertEqual(t["waiting_on_rep"]["requests_paused"], 1)

    def test_paused_hours_column(self):
        rows = [{"request_id": "P1", "level": "Manager", "requested_at": "2026-06-01T09:00",
                 "decided_at": "2026-06-02T13:00", "waiting_on_rep_hours": "5"}]
        t, _, out = self.run_rows(rows)
        self.assertEqual(float(out[0]["business_hours"]), 7.0)

    def test_open_request_paused_with_no_end_is_not_overdue(self):
        rows = [{"request_id": "P1", "level": "Manager", "requested_at": "2026-11-02T09:00",
                 "waiting_on_rep_at": "2026-11-02T10:00", "decided_at": ""}]
        t, _, out = self.run_rows(rows)
        self.assertEqual(t["open_past_due"], [])
        self.assertEqual(out[0]["status"], "open, waiting on the rep")

    def test_by_request_type_and_definition(self):
        self.assertIn("request_type", wiki_spec(self, "deal-desk-turnaround-time")["splits"])
        rows = [{"request_id": f"R{i}", "level": "Manager", "request_type": typ, "requested_at": "2026-06-01T09:00",
                 "decided_at": f"2026-06-01T{9 + h:02d}:00"} for i, (typ, h) in
                enumerate([("Discount", 1), ("Discount", 3), ("Redlines", 6)])]
        t, text, _ = self.run_rows(rows)
        self.assertEqual(t["by_request_type"]["Discount"]["median"], 2.0)
        self.assertEqual(t["by_request_type"]["Redlines"]["n"], 1)
        self.assertIn("business hours", t["definition"])
        self.assertIn("waiting on the rep", t["definition"])
        self.assertIn("Discount: median 2.0 h", text)

    def test_missing_columns_are_named(self):
        rows = [{"request_id": "R1", "level": "Manager", "requested_at": "2026-06-01T09:00",
                 "decided_at": "2026-06-01T10:00"}]
        t, text, _ = self.run_rows(rows)
        self.assertIn("not_assessed", t["by_request_type"])
        self.assertIn("request_type", t["by_request_type"]["not_assessed"])
        self.assertIn("not_assessed", t["waiting_on_rep"])
        self.assertIn("By request type: not assessed", text)
        self.assertIn("Waiting on the rep: not assessed", text)

    def test_deal_file_approval_time_is_labelled(self):
        # Friday 16:00 to Monday 10:00: 66 calendar hours, 2 business hours
        deals = [dict(DEALS[0], requested_at="2026-06-05T16:00", approved_at="2026-06-08T10:00")] + DEALS[1:]
        with tempfile.TemporaryDirectory() as d:
            s, out = run(d, deals=deals)
            text = report(out)
        h = s["discounts"]["approval_hours"]
        self.assertEqual(h["median"], 66.0)
        self.assertIn("calendar", h["clock"])
        self.assertEqual(s["discounts"]["approval_business_hours"]["median"], 2.0)
        self.assertNotIn("\nApproval time: median", text)
        self.assertIn("median 2.0 business hours", text)
        self.assertIn("66.0 calendar hours", text)


# ---------- security review cycle time ----------

def ev(did, name, date, stage="Discovery", **kw):
    return {"deal_id": did, "event": name, "date": date, "stage": stage, **kw}


class SecurityReview(unittest.TestCase):
    def proc(self, events, policy=None, deals=DEALS):
        with tempfile.TemporaryDirectory() as d:
            p = write_csv(os.path.join(d, "events.csv"), events)
            s, out = run(d, "--deal-events", p, deals=deals, policy=policy)
            return s["procurement"], report(out), read_csv(os.path.join(out, "procurement_deals.csv"))

    def test_seller_and_buyer_time_apart(self):
        p, text, rows = self.proc([
            ev("D1", "Security questionnaire received", "2026-03-01"),
            ev("D1", "Questionnaire completed", "2026-03-06"),        # the seller's answers
            ev("D1", "Security review approved", "2026-03-13"),       # the buyer's approval: the clock stops here
            ev("D3", "Security review requested", "2026-03-01"),
            ev("D3", "Security review completed", "2026-03-04")])     # answered, never approved: still open
        sr = p["security_review"]
        self.assertEqual(sr["cycle_days"]["all"]["median"], 12)
        self.assertEqual(sr["cycle_days"]["all"]["n"], 1)
        self.assertEqual(sr["seller_days"]["median"], 4)              # D1 5 days, D3 3 (answered, not yet approved)
        self.assertEqual(sr["seller_days"]["n"], 2)
        self.assertEqual(sr["buyer_days"]["median"], 7)
        self.assertEqual(sr["open"], 1)
        self.assertEqual(sr["clock_end"], "buyer approval")
        row = next(r for r in rows if r["deal_id"] == "D1")
        self.assertEqual((row["security_seller_days"], row["security_buyer_days"], row["security_cycle_days"]),
                         ("5", "7", "12"))
        self.assertIn("Seller time", text)

    def test_seller_answers_alone_are_seller_time_not_cycle_time(self):
        p, text, _ = self.proc([ev("D1", "Security review requested", "2026-03-01"),
                                ev("D1", "Security questionnaire answered", "2026-03-09")])
        sr = p["security_review"]
        self.assertEqual(sr["cycle_days"]["all"]["n"], 0)
        self.assertEqual(sr["seller_days"]["median"], 8)
        self.assertIn("not_assessed", sr["buyer_days"])
        self.assertIn("not assessed", sr["clock_end"])
        self.assertEqual(sr["open"], 1)

    def test_one_kind_of_completion_keeps_the_number(self):
        p, text, _ = self.proc([e for e in EVENTS if "security" in e["event"]])
        sr = p["security_review"]
        self.assertEqual(sr["cycle_days"]["all"]["median"], 10)       # 8, 10, 14 as before
        self.assertIn("not_assessed", sr["seller_days"])
        self.assertIn("not_assessed", sr["buyer_days"])
        self.assertIn("seller time and buyer time: not assessed", text)

    def test_by_review_type(self):
        p, _, _ = self.proc([
            ev("D1", "security_review_requested", "2026-03-01", review_type="SIG"),
            ev("D1", "security_review_completed", "2026-03-21", review_type="SIG"),
            ev("D3", "security_review_requested", "2026-03-01", review_type="Trust centre"),
            ev("D3", "security_review_completed", "2026-03-03", review_type="Trust centre")])
        by = p["security_review"]["cycle_days"]["by_review_type"]
        self.assertEqual(by["SIG"]["median"], 20)
        self.assertEqual(by["Trust centre"]["median"], 2)

    def test_no_review_type_column_is_named(self):
        p, text, _ = self.proc([e for e in EVENTS if "security" in e["event"]])
        self.assertIn("not_assessed", p["security_review"]["cycle_days"]["by_review_type"])
        self.assertIn("By review type: not assessed", text)

    def test_wiki_late_find_rule(self):
        p, text, rows = self.proc(EVENTS)
        sr = p["security_review"]
        # D1 asked for in Commit: late by the wiki's rule. D2 (Demo, 21 days before close) is late only by the window.
        self.assertEqual(sr["late_rate_wiki"]["k"], 1)
        self.assertEqual(sr["late_rate_wiki"]["n"], 4)                # all reviews, the open D4 included
        self.assertEqual(sr["late_wiki"], ["D1"])
        self.assertEqual(sr["late_rate"]["k"], 2)                     # the stage-or-window rule, labelled, unchanged
        self.assertIn("wiki", sr["late_rule_wiki"])
        by_stage = {r["deal_id"]: r["late_by_stage"] for r in rows}
        self.assertEqual(by_stage["D1"], "yes")
        self.assertEqual(by_stage["D2"], "no")
        self.assertIn("Found late (the wiki's late-find rate", text)

    def test_window_can_be_switched_off(self):
        p, _, _ = self.proc(EVENTS, policy={"security_review_late_days": False})
        sr = p["security_review"]
        self.assertEqual([x["deal_id"] for x in sr["late"]], ["D1"])
        self.assertNotIn("days or less before close", sr["late_rule"])


# ---------- contract cycle time ----------

class ContractCycle(unittest.TestCase):
    def proc(self, deals):
        with tempfile.TemporaryDirectory() as d:
            p = write_csv(os.path.join(d, "events.csv"), EVENTS)
            s, out = run(d, "--deal-events", p, deals=deals)
            return s["procurement"]["contract"], report(out), read_csv(os.path.join(out, "procurement_deals.csv"))

    def test_automatic_renewals_and_self_serve_left_out(self):
        typed = {"D1": ("New business", "Customer paper"), "D2": ("Auto-renewal", "Standard"),
                 "D3": ("New business", "Standard"), "D4": ("Self-serve", ""), "D5": ("New business", "")}
        deals = [dict(x, deal_type=typed[x["deal_id"]][0], paper=typed[x["deal_id"]][1]) for x in DEALS]
        c, text, rows = self.proc(deals)
        # D1 28 days, D3 10; D2 (11 days) renewed automatically
        self.assertEqual(c["cycle_days"]["all"]["n"], 2)
        self.assertEqual(c["cycle_days"]["all"]["median"], 19)
        self.assertEqual(c["left_out"], {"automatic renewal": ["D2"]})
        self.assertEqual(next(r for r in rows if r["deal_id"] == "D2")["contract_cycle_days"],
                         "left out: automatic renewal")
        self.assertEqual(c["cycle_days"]["by_paper"]["Customer paper"]["median"], 28)
        self.assertEqual(c["cycle_days"]["by_paper"]["Standard"]["median"], 10)
        self.assertEqual(c["cycle_days"]["by_size_band"]["100k+"]["median"], 28)
        self.assertEqual(c["cycle_days"]["by_size_band"]["25k-100k"]["median"], 10)
        self.assertEqual(c["columns_missing"], [])
        self.assertIn("Left out of contract cycle time: 1 automatic renewal (D2)", text)
        self.assertIn("automatic renewals and self-serve", c["definition"])
        self.assertEqual(c["redline_rounds"]["D2"], 1)                # redlines still count every contract

    def test_a_negotiated_renewal_stays_in(self):
        # the wiki leaves out automatic renewals only: a renewal with its own contract round is a contract cycle
        typed = {"D1": "New business", "D2": "Renewal", "D3": "New business", "D4": "Self-serve", "D5": "New business"}
        c, _, rows = self.proc([dict(x, deal_type=typed[x["deal_id"]]) for x in DEALS])
        self.assertEqual(c["left_out"], {})
        self.assertEqual(c["cycle_days"]["all"]["n"], 3)
        self.assertEqual(c["cycle_days"]["all"]["median"], 11)

    def test_flag_columns_mark_self_serve_and_auto_renewals(self):
        deals = [dict(x, self_serve="yes" if x["deal_id"] == "D2" else "no") for x in DEALS]
        c, _, _ = self.proc(deals)
        self.assertEqual(c["left_out"], {"self-serve": ["D2"]})
        self.assertEqual(c["cycle_days"]["all"]["n"], 2)

    def test_missing_columns_are_said(self):
        c, text, _ = self.proc(DEALS)
        self.assertEqual(c["cycle_days"]["all"]["n"], 3)              # unchanged: D1 28, D2 11, D3 10
        self.assertEqual(c["cycle_days"]["all"]["median"], 11)
        missing = " ".join(c["columns_missing"])
        self.assertIn("deal_type", missing)
        self.assertIn("paper", missing)
        self.assertIn("not_assessed", c["cycle_days"]["by_paper"])
        self.assertTrue(c["cycle_days"]["by_size_band"])              # size comes from the deals file's list prices
        self.assertIn("no deal type column", text)
        self.assertIn("By paper: not assessed", text)


if __name__ == "__main__":
    unittest.main()
