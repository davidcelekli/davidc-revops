#!/usr/bin/env python3
"""Tests for the optional deal-process inputs: deal events (procurement and security review), quote history
(early discounting, quotes outside the CRM), signed orders (quote vs order), approval requests (deal desk
turnaround) and --discount-bands (average discount by band).

Run: python3 -m unittest test_deal_process.py (from this folder)."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deal_check as m  # noqa: E402

FIX = os.path.join(HERE, "fixtures")
SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
OLD_FILES = {"deal_checks.csv", "deal_desk_summary.json", "realization.csv", "report.md", "non_standard_deals.csv"}
# the wiki metrics in deal_metrics.py: always in the summary, "not assessed" without their input (test_deal_metrics.py)
WIKI_KEYS = {"non_standard_share", "quote_turnaround", "quote_data_integrity", "booking_accuracy"}
NEW_KEYS = {"procurement", "early_discounting", "quote_integrity", "approval_turnaround", "discount_by_band"}


def write_csv(path, rows):
    head = []
    for r in rows:
        head += [k for k in r if k not in head]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, head)
        w.writeheader()
        w.writerows(rows)
    return path


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def line(did, seg, status, close, disc, approver="", qty=10):
    return {"deal_id": did, "account": f"Acct {did}", "rep": "R1", "segment": seg, "status": status,
            "close_date": close, "product": "Seat", "quantity": qty, "list_price": 1200,
            "net_price": round(1200 * (1 - disc / 100), 2), "discount_pct": disc, "term_months": 12,
            "payment_terms": "annual_upfront", "contract_start": close, "approver_role": approver,
            "discount_reason": "volume" if disc else ""}


DEALS = [line("D1", "Enterprise", "won", "2026-06-30", 25, "VP Sales", qty=150),
         line("D2", "Startups", "won", "2026-06-15", 5, qty=8),
         line("D3", "Enterprise", "won", "2026-05-31", 15, "Manager", qty=60),
         line("D4", "Enterprise", "open", "2026-09-30", 0),
         line("D5", "Startups", "lost", "2026-04-30", 12, "Manager")]

EVENTS = [
    # D1: review asked for in Commit, ten days before close: late on both counts
    {"deal_id": "D1", "event": "security_review_requested", "date": "2026-06-20", "stage": "Commit"},
    {"deal_id": "D1", "event": "security_review_completed", "date": "2026-06-28", "stage": "Commit"},
    {"deal_id": "D1", "event": "legal_sent", "date": "2026-06-01", "stage": "Negotiation"},
    {"deal_id": "D1", "event": "legal_returned", "date": "2026-06-10", "stage": "Negotiation"},
    {"deal_id": "D1", "event": "Redline round", "date": "2026-06-18", "stage": "Negotiation"},
    {"deal_id": "D1", "event": "signed", "date": "2026-06-29", "stage": "Closed Won"},
    # D2: asked for in Demo, an early stage, but only 21 days before close: late by the window
    {"deal_id": "D2", "event": "security_review_requested", "date": "2026-05-25", "stage": "Demo"},
    {"deal_id": "D2", "event": "security_review_completed", "date": "2026-06-04", "stage": "Demo"},
    {"deal_id": "D2", "event": "contract_sent", "date": "2026-06-01", "stage": "Proposal"},
    {"deal_id": "D2", "event": "redline", "date": "2026-06-05", "stage": "Proposal"},
    {"deal_id": "D2", "event": "signed", "date": "2026-06-12", "stage": "Closed Won"},
    # D3 (decoy): asked for in Discovery, 91 days before close: planned, not late
    {"deal_id": "D3", "event": "security_review_requested", "date": "2026-03-01", "stage": "Discovery"},
    {"deal_id": "D3", "event": "security_review_completed", "date": "2026-03-15", "stage": "Discovery"},
    {"deal_id": "D3", "event": "legal_sent", "date": "2026-05-20", "stage": "Negotiation"},
    {"deal_id": "D3", "event": "legal_returned", "date": "2026-05-25", "stage": "Negotiation"},   # returned clean
    {"deal_id": "D3", "event": "signed", "date": "2026-05-30", "stage": "Closed Won"},
    # D4: a review still open
    {"deal_id": "D4", "event": "security_review_requested", "date": "2026-08-01", "stage": "Discovery"},
    # an event for a deal the deals file doesn't have
    {"deal_id": "D99", "event": "signed", "date": "2026-06-01", "stage": ""},
]

QUOTES = [
    {"quote_id": "Q1", "deal_id": "D1", "stage": "Discovery", "created": "2026-04-01", "discount_pct": 10,
     "quote_total": 144000, "currency": "USD", "primary": "no"},
    {"quote_id": "Q1b", "deal_id": "D1", "stage": "Negotiation", "created": "2026-06-01", "discount_pct": 25,
     "quote_total": 135000, "currency": "USD", "primary": "yes"},
    # D3 (decoy): 0% at Discovery, discount first offered at Negotiation
    {"quote_id": "Q2", "deal_id": "D3", "stage": "Discovery", "created": "2026-03-01", "discount_pct": 0,
     "quote_total": 72000, "currency": "USD", "primary": "no"},
    {"quote_id": "Q3", "deal_id": "D3", "stage": "Negotiation", "created": "2026-05-01", "discount_pct": 15,
     "quote_total": 61200, "currency": "USD", "primary": "yes"},
    # D5: a stage name that can't be ranked
    {"quote_id": "Q5", "deal_id": "D5", "stage": "Stage 4", "created": "2026-04-01", "discount_pct": 12,
     "quote_total": 10000, "currency": "USD", "primary": "yes"},
    # a quote linked to no opportunity
    {"quote_id": "Q9", "deal_id": "", "stage": "Proposal", "created": "2026-04-01", "discount_pct": 0,
     "quote_total": 5000, "currency": "USD", "primary": ""},
]

ORDERS = [
    {"deal_id": "D1", "order_total": "135500.00", "currency": "USD", "page": 1, "source_field": "total_contract_value",
     "confidence": "table_total", "flags": "", "document": "d1.pdf"},      # 0.37% off: inside tolerance
    {"deal_id": "D3", "order_total": "64200.00", "currency": "USD", "page": 2, "source_field": "total_contract_value",
     "confidence": "table_total", "flags": "", "document": "d3.pdf"},      # 4.9% off: a mismatch
    {"deal_id": "D2", "order_total": "", "currency": "", "page": "", "source_field": "",
     "confidence": "", "flags": "not_found", "document": "d2.pdf"},        # no quote and nothing read
]

APPROVALS = [
    # Friday 16:00 to Monday 10:00: 66 calendar hours but 2 business hours (decoy)
    {"request_id": "A1", "deal_id": "D3", "level": "Manager", "requested_at": "2026-06-05T16:00:00",
     "decided_at": "2026-06-08T10:00:00", "decision": "approved"},
    # Monday 09:00 to Thursday 12:00: 27 business hours, past a VP's 16
    {"request_id": "A2", "deal_id": "D1", "level": "VP Sales", "requested_at": "2026-06-01T09:00:00",
     "decided_at": "2026-06-04T12:00:00", "decision": "approved"},
    {"request_id": "A3", "deal_id": "D1", "level": "CFO", "requested_at": "2026-06-10T09:00:00",
     "decided_at": "", "decision": ""},
    {"request_id": "A4", "deal_id": "D2", "level": "Manager", "requested_at": "2026-06-01T09:00:00+01:00",
     "decided_at": "2026-06-01T12:00:00", "decision": "approved"},
    {"request_id": "A5", "deal_id": "D2", "level": "Manager", "requested_at": "2026-06-03T12:00:00",
     "decided_at": "2026-06-02T12:00:00", "decision": "approved"},
    # offsets on both stamps: read in the requester's offset, 10:00 to 12:00 = 2 business hours
    {"request_id": "A6", "deal_id": "D2", "level": "Manager", "requested_at": "2026-06-02T10:00:00+02:00",
     "decided_at": "2026-06-02T10:00:00Z", "decision": "approved"},
]


def run(d, *extra, deals=DEALS, policy=None, as_of="2026-11-30", book=None):
    out = os.path.join(d, "out")
    dpath = write_csv(os.path.join(d, "deals.csv"), deals)
    cmd = [sys.executable, os.path.join(HERE, "deal_check.py"), "--deals", dpath,
           "--price-book", book or os.path.join(FIX, "book.csv"), "--out", out, *extra]
    if as_of is not None:
        cmd += ["--as-of", as_of]
    if policy is not None:
        pp = os.path.join(d, "policy.json")
        with open(pp, "w", encoding="utf-8") as fh:
            json.dump(policy, fh)
        cmd += ["--policy", pp]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise AssertionError(p.stdout + p.stderr)
    with open(os.path.join(out, "deal_desk_summary.json"), encoding="utf-8") as fh:
        return json.load(fh), out


def files(out):
    res = {}
    for f in sorted(os.listdir(out)):
        with open(os.path.join(out, f), "rb") as fh:
            res[f] = fh.read()
    return res


class Unchanged(unittest.TestCase):
    def test_outputs_unchanged_without_the_new_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            s, out = run(d)
            self.assertEqual(set(os.listdir(out)), OLD_FILES)
            self.assertFalse(NEW_KEYS & set(s))
            report = open(os.path.join(out, "report.md"), encoding="utf-8").read()
            for heading in ("## Procurement", "## Early discounting", "## Quotes", "## Deal desk turnaround",
                            "## Average discount by band"):
                self.assertNotIn(heading, report)
            base = files(out)
        with tempfile.TemporaryDirectory() as d:
            ev = write_csv(os.path.join(d, "events.csv"), EVENTS)
            q = write_csv(os.path.join(d, "quotes.csv"), QUOTES)
            o = write_csv(os.path.join(d, "orders.csv"), ORDERS)
            ap = write_csv(os.path.join(d, "approvals.csv"), APPROVALS)
            s2, out2 = run(d, "--deal-events", ev, "--quotes", q, "--orders", o, "--approval-requests", ap,
                           "--discount-bands")
            new = files(out2)
            # the existing CSVs are byte for byte the same; the summary only gains the new keys
            for f in ("deal_checks.csv", "realization.csv"):
                self.assertEqual(base[f], new[f], f)
            old_summary = json.loads(base["deal_desk_summary.json"])
            self.assertEqual({k: v for k, v in old_summary.items() if k not in WIKI_KEYS},
                             {k: v for k, v in s2.items() if k not in NEW_KEYS | WIKI_KEYS})
            for k in WIKI_KEYS - {"non_standard_share"}:
                self.assertIn("not_assessed", old_summary[k])
            self.assertTrue(NEW_KEYS <= set(s2))
            # the old report is the start of the new one
            old_part = base["report.md"].split(b"## Non-standard deal share")[0].rstrip(b"\n")
            self.assertTrue(new["report.md"].startswith(old_part))

    def test_policy_dump_has_no_new_defaults(self):
        self.assertFalse(set(m.EXT_DEFAULTS) & set(m.DEFAULT_POLICY))
        pol = m.load_policy(None)
        self.assertFalse(set(m.EXT_DEFAULTS) & set(pol))

    def test_new_policy_keys_are_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.json")
            with open(p, "w") as fh:
                json.dump({"security_review_late_days": 45, "early_stages": ["Stage 4"]}, fh)
            pol = m.load_policy(p)
            self.assertEqual(pol["security_review_late_days"], 45)


class Procurement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        ev = write_csv(os.path.join(cls.tmp.name, "events.csv"), EVENTS)
        cls.s, cls.out = run(cls.tmp.name, "--deal-events", ev)
        cls.p = cls.s["procurement"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_late_security_reviews(self):
        late = self.p["security_review"]["late"]
        self.assertEqual(sorted(x["deal_id"] for x in late), ["D1", "D2"])
        why = {x["deal_id"]: x["why"] for x in late}
        self.assertIn("Commit", why["D1"])
        self.assertIn("21 days before close", why["D2"])
        self.assertEqual(self.p["security_review"]["late_rate"]["n"], 4)   # D4 is open: its expected close counts
        self.assertNotIn("D3", [x["deal_id"] for x in late])

    def test_security_review_cycle_time(self):
        sr = self.p["security_review"]
        self.assertEqual(sr["completed"], 3)
        self.assertEqual(sr["open"], 1)
        self.assertEqual(sr["cycle_days"]["all"]["median"], 10)        # 8, 10, 14
        self.assertEqual(sr["cycle_days"]["by_segment"]["Enterprise"]["median"], 11)

    def test_contract_cycle_time_and_redlines(self):
        c = self.p["contract"]
        self.assertEqual(c["cycle_days"]["all"]["n"], 3)                # D1 28, D2 11, D3 10
        self.assertEqual(c["cycle_days"]["all"]["median"], 11)
        self.assertEqual(c["cycle_days"]["by_segment"]["Startups"]["median"], 11)
        self.assertEqual(c["redline_rounds"]["D1"], 1)   # a return and a redline round: one round, not two
        self.assertEqual(c["redline_source"], "redline events")
        self.assertEqual(c["redline_rounds"]["D2"], 1)
        self.assertEqual(c["redline_rounds"]["D3"], 0)
        self.assertEqual(c["share_with_redlines"]["k"], 2)
        self.assertEqual(c["share_with_redlines"]["n"], 3)
        self.assertEqual(c["by_segment"]["Startups"]["with_redlines"], 1)

    def test_unknown_deal_and_report(self):
        self.assertEqual(self.p["events_for_unknown_deals"], 1)
        rows = read_csv(os.path.join(self.out, "procurement_deals.csv"))
        self.assertEqual({r["deal_id"] for r in rows}, {"D1", "D2", "D3", "D4"})
        report = open(os.path.join(self.out, "report.md"), encoding="utf-8").read()
        self.assertIn("## Procurement and security review", report)

    def test_returns_count_only_when_no_redline_events(self):
        with tempfile.TemporaryDirectory() as d:
            ev = write_csv(os.path.join(d, "events.csv"), [
                {"deal_id": "D1", "event": "legal_sent", "date": "2026-06-01"},
                {"deal_id": "D1", "event": "legal_returned", "date": "2026-06-05"},
                {"deal_id": "D1", "event": "contract_returned", "date": "2026-06-09"},
                {"deal_id": "D1", "event": "legal_assigned", "date": "2026-06-10"},
                {"deal_id": "D1", "event": "signed", "date": "2026-06-20"}])
            s, _ = run(d, "--deal-events", ev)
            c = s["procurement"]["contract"]
            self.assertEqual(c["redline_rounds"]["D1"], 2)
            self.assertEqual(c["redline_source"], "returned contracts (no redline events in the file)")
            self.assertEqual(c["cycle_days"]["all"]["median"], 19)      # legal_assigned is not a signature
            self.assertEqual(s["procurement"]["events_not_recognised"], {"legal_assigned": 1})

    def test_window_boundary_and_lost_deals(self):
        with tempfile.TemporaryDirectory() as d:
            ev = write_csv(os.path.join(d, "events.csv"), [
                {"deal_id": "D1", "event": "security_review_requested", "date": "2026-05-31", "stage": "Demo"},  # 30
                {"deal_id": "D3", "event": "security_review_requested", "date": "2026-04-30", "stage": "Demo"},  # 31
                {"deal_id": "D5", "event": "security_review_requested", "date": "2026-04-20", "stage": "Demo"}])  # lost
            s, _ = run(d, "--deal-events", ev)
            sr = s["procurement"]["security_review"]
            self.assertEqual([x["deal_id"] for x in sr["late"]], ["D1"])
            self.assertEqual(sr["late_rate"]["n"], 2)                    # the lost deal's date isn't a close

    def test_redline_floor(self):
        with tempfile.TemporaryDirectory() as d:
            ev = write_csv(os.path.join(d, "events.csv"), EVENTS)
            s, _ = run(d, "--deal-events", ev, policy={"redline_floor": 25000})
            self.assertEqual([x["deal_id"] for x in s["procurement"]["contract"]["redlines_below_floor"]], ["D2"])

    def test_signed_before_sent_is_not_assessed(self):
        with tempfile.TemporaryDirectory() as d:
            ev = write_csv(os.path.join(d, "events.csv"), [
                {"deal_id": "D1", "event": "legal_sent", "date": "2026-06-10"},
                {"deal_id": "D1", "event": "signed", "date": "2026-06-01"}])
            s, _ = run(d, "--deal-events", ev)
            self.assertEqual(s["procurement"]["contract"]["out_of_order"], 1)
            self.assertEqual(s["procurement"]["contract"]["cycle_days"]["all"]["n"], 0)

    def test_late_stage_from_policy(self):
        with tempfile.TemporaryDirectory() as d:
            ev = write_csv(os.path.join(d, "events.csv"), [
                {"deal_id": "D3", "event": "security_review_requested", "date": "2026-03-01", "stage": "Stage 5"}])
            s, _ = run(d, "--deal-events", ev, policy={"late_stages": ["Stage 5"]})
            self.assertEqual([x["deal_id"] for x in s["procurement"]["security_review"]["late"]], ["D3"])


class EarlyDiscounting(unittest.TestCase):
    def test_first_discount_stage(self):
        with tempfile.TemporaryDirectory() as d:
            q = write_csv(os.path.join(d, "quotes.csv"), QUOTES)
            s, out = run(d, "--quotes", q)
            e = s["early_discounting"]
            self.assertEqual([x["deal_id"] for x in e["early"]], ["D1"])
            self.assertEqual(e["early"][0]["stage"], "Discovery")
            self.assertEqual(e["stages_not_ranked"], {"Stage 4": 1})
            self.assertEqual(e["by_stage"]["Negotiation"]["avg_discount"], 20.0)
            self.assertEqual(e["by_stage"]["Discovery"]["quotes"], 2)
            self.assertIn("correlation", e["caveat"])
            self.assertTrue(os.path.isfile(os.path.join(out, "early_discounts.csv")))

    def test_stage_list_from_policy(self):
        with tempfile.TemporaryDirectory() as d:
            q = write_csv(os.path.join(d, "quotes.csv"), QUOTES)
            s, _ = run(d, "--quotes", q, policy={"early_stages": ["Discovery", "Stage 4"]})
            self.assertEqual(sorted(x["deal_id"] for x in s["early_discounting"]["early"]), ["D1", "D5"])

    def test_fraction_discounts(self):
        with tempfile.TemporaryDirectory() as d:
            rows = [dict(r, discount_pct=r["discount_pct"] / 100) for r in QUOTES]
            q = write_csv(os.path.join(d, "quotes.csv"), rows)
            s, _ = run(d, "--quotes", q)
            self.assertEqual(s["early_discounting"]["by_stage"]["Negotiation"]["avg_discount"], 20.0)


class QuoteIntegrity(unittest.TestCase):
    def test_quotes_outside_crm_and_order_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            q = write_csv(os.path.join(d, "quotes.csv"), QUOTES)
            o = write_csv(os.path.join(d, "orders.csv"), ORDERS)
            s, out = run(d, "--quotes", q, "--orders", o)
            qi = s["quote_integrity"]
            self.assertEqual(qi["won_without_quote"], ["D2"])
            self.assertEqual(qi["quotes_without_opportunity"], ["Q9"])
            self.assertEqual([x["deal_id"] for x in qi["mismatches"]], ["D3"])
            self.assertEqual(qi["mismatches"][0]["quote_id"], "Q3")
            self.assertAlmostEqual(qi["mismatches"][0]["difference"], 3000.0)
            self.assertEqual(qi["matched"], 1)
            self.assertEqual(qi["orders_not_assessed"]["D2"], "no CRM quote")
            rows = read_csv(os.path.join(out, "quote_checks.csv"))
            self.assertIn("quote-order mismatch", {r["check"] for r in rows})

    def test_tolerance_boundary_in_cents(self):
        with tempfile.TemporaryDirectory() as d:
            q = write_csv(os.path.join(d, "quotes.csv"), QUOTES)
            o = write_csv(os.path.join(d, "orders.csv"), [
                {"deal_id": "D1", "order_total": "135675.00", "currency": "USD"},     # exactly 0.5%: a match
                {"deal_id": "D3", "order_total": "61506.01", "currency": "USD", "source_field": "net_price"}])
            s, _ = run(d, "--quotes", q, "--orders", o)
            qi = s["quote_integrity"]
            self.assertEqual(qi["matched"], 1)
            self.assertEqual([x["deal_id"] for x in qi["mismatches"]], ["D3"])   # 0.50002%: over
            self.assertEqual(qi["mismatches"][0]["source_field"], "net_price")

    def test_currency_mismatch_and_formula_guard(self):
        with tempfile.TemporaryDirectory() as d:
            q = write_csv(os.path.join(d, "quotes.csv"), QUOTES)
            o = write_csv(os.path.join(d, "orders.csv"), [
                {"deal_id": "D3", "order_total": "64200.00", "currency": "EUR"},
                {"deal_id": "D1", "order_total": "135000", "currency": "USD", "flags": "'=weak"}])
            s, _ = run(d, "--quotes", q, "--orders", o)
            qi = s["quote_integrity"]
            self.assertEqual(qi["mismatches"], [])
            self.assertEqual(qi["orders_not_assessed"]["D3"], "not assessed: currency mismatch")
            self.assertEqual(qi["matched"], 1)

    def test_orders_without_quotes_file(self):
        with tempfile.TemporaryDirectory() as d:
            o = write_csv(os.path.join(d, "orders.csv"), ORDERS)
            s, _ = run(d, "--orders", o)
            self.assertIn("needs --quotes", s["quote_integrity"]["not_assessed"])

    def test_no_quote_id_column(self):
        with tempfile.TemporaryDirectory() as d:
            q = write_csv(os.path.join(d, "quotes.csv"), [{k: v for k, v in r.items() if k != "quote_id"}
                                                          for r in QUOTES])
            s, _ = run(d, "--quotes", q)
            self.assertIn("quote_id", s["quote_integrity"]["not_assessed"])
            self.assertIn("early_discounting", s)


class Guard(unittest.TestCase):
    def test_unguard(self):
        self.assertEqual(m.dp.unguard("'=SUM(A1)"), "=SUM(A1)")
        self.assertEqual(m.dp.unguard("'D1"), "'D1")
        self.assertEqual(m.dp.unguard("D1"), "D1")


class Turnaround(unittest.TestCase):
    def test_business_hours(self):
        bh = m.dp.business_hours
        D = m.dt.datetime
        self.assertEqual(bh(D(2026, 6, 5, 16), D(2026, 6, 8, 10), (9, 17)), 2.0)
        self.assertEqual(bh(D(2026, 6, 1, 9), D(2026, 6, 4, 12), (9, 17)), 27.0)
        self.assertEqual(bh(D(2026, 6, 6, 9), D(2026, 6, 7, 18), (9, 17)), 0.0)   # a weekend
        self.assertEqual(bh(D(2026, 6, 1, 18), D(2026, 6, 2, 8), (9, 17)), 0.0)   # overnight

    def test_turnaround_by_level(self):
        with tempfile.TemporaryDirectory() as d:
            ap = write_csv(os.path.join(d, "approvals.csv"), APPROVALS)
            s, out = run(d, "--approval-requests", ap)
            t = s["approval_turnaround"]
            self.assertEqual(t["by_level"]["Manager"]["n"], 2)
            self.assertEqual(t["by_level"]["Manager"]["median"], 2.0)
            self.assertEqual(t["by_level"]["Manager"]["sla_hours"], 8)
            self.assertEqual(t["by_level"]["VP Sales"]["sla_hours"], 16)
            self.assertEqual([x["request_id"] for x in t["over_sla"]], ["A2"])
            self.assertEqual(t["open"], 1)
            self.assertEqual(t["not_assessed"], {"A4": "mixed time zones", "A5": "decided before requested"})
            rows = read_csv(os.path.join(out, "approval_turnaround.csv"))
            self.assertEqual(len(rows), 6)

    def test_exactly_at_the_sla_is_within(self):
        with tempfile.TemporaryDirectory() as d:
            ap = write_csv(os.path.join(d, "approvals.csv"), [
                {"request_id": "B1", "level": "Manager", "requested_at": "2026-06-01T09:00", "decided_at": "2026-06-01T17:00"}])
            s, _ = run(d, "--approval-requests", ap)
            self.assertEqual(s["approval_turnaround"]["over_sla"], [])
            self.assertEqual(s["approval_turnaround"]["by_level"]["Manager"]["within_sla"], 1)

    def test_bad_new_policy_values_stop_the_run(self):
        for bad in ({"late_stages": "Commit"}, {"size_bands": []}, {"business_hours": [17, 9]},
                    {"approval_sla_hours": 8}, {"security_review_late_days": "30"}):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "p.json")
                with open(p, "w") as fh:
                    json.dump(bad, fh)
                with self.assertRaises(m.InputError, msg=str(bad)):
                    m.load_policy(p)

    def test_sla_from_policy(self):
        with tempfile.TemporaryDirectory() as d:
            ap = write_csv(os.path.join(d, "approvals.csv"), APPROVALS)
            s, _ = run(d, "--approval-requests", ap, policy={"approval_sla_hours": {"VP Sales": 40}})
            self.assertEqual(s["approval_turnaround"]["over_sla"], [])


class DiscountByBand(unittest.TestCase):
    def test_bands(self):
        with tempfile.TemporaryDirectory() as d:
            s, out = run(d, "--discount-bands")
            b = s["discount_by_band"]
            # D1 list 180,000 (100k+), D3 72,000 (25k-100k), D2 9,600 (under 25k)
            self.assertEqual(b["deal_size"]["100k+"]["weighted_discount"], 25.0)
            self.assertEqual(b["deal_size"]["under 25k"]["deals"], 1)
            seg = b["segment"]["Enterprise"]
            self.assertEqual(seg["deals"], 2)
            self.assertAlmostEqual(seg["weighted_discount"], round(100 * (45000 + 10800) / 252000, 1))
            self.assertEqual(seg["median_discount"], 20.0)
            self.assertIn("VP Sales", b["approval_level"])
            self.assertTrue(b["week_of_quarter"])
            rows = read_csv(os.path.join(out, "discount_by_band.csv"))
            self.assertEqual({r["dimension"] for r in rows},
                             {"deal_size", "segment", "approval_level", "week_of_quarter"})


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "deal_events.csv")), "sample data not generated")
class SampleData(unittest.TestCase):
    """The generator plants each problem with a decoy beside it (tools/make_sample_data.py, deal_process_data)."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        import random
        cls.tmp = tempfile.TemporaryDirectory()
        spec = importlib.util.spec_from_file_location("gen", os.path.join(HERE, "..", "..", "..", "tools",
                                                                          "make_sample_data.py"))
        gen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen)
        regen = os.path.join(cls.tmp.name, "regen")
        os.makedirs(regen)
        deals = gen.deal_data(random.Random(8), regen, random.Random(10))     # seed 7: +1, +3, +5
        cls.planted = gen.deal_process_data(deals, regen, random.Random(12))
        cls.regen = regen
        out = os.path.join(cls.tmp.name, "out")
        cmd = [sys.executable, os.path.join(HERE, "deal_check.py"), "--deals", os.path.join(SAMPLE, "deals.csv"),
               "--price-book", os.path.join(SAMPLE, "price_book.csv"), "--as-of", "2026-11-30", "--out", out,
               "--deal-events", os.path.join(SAMPLE, "deal_events.csv"), "--quotes", os.path.join(SAMPLE, "quotes.csv"),
               "--orders", os.path.join(SAMPLE, "signed_orders.csv"),
               "--approval-requests", os.path.join(SAMPLE, "approval_requests.csv"), "--discount-bands"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        assert p.returncode == 0, p.stdout + p.stderr
        with open(os.path.join(out, "deal_desk_summary.json"), encoding="utf-8") as fh:
            cls.s = json.load(fh)

    def test_sample_files_are_current(self):
        for f in ("deal_events.csv", "quotes.csv", "signed_orders.csv", "approval_requests.csv", "deals.csv"):
            with open(os.path.join(self.regen, f), "rb") as a, open(os.path.join(SAMPLE, f), "rb") as b:
                self.assertEqual(a.read(), b.read(), f)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_late_reviews_found_decoys_not(self):
        late = {x["deal_id"] for x in self.s["procurement"]["security_review"]["late"]}
        self.assertEqual(late, set(self.planted["late_security_review"]))
        self.assertFalse(late & set(self.planted["decoy_security_review"]))

    def test_redlines_by_segment(self):
        seg = self.s["procurement"]["contract"]["by_segment"]
        self.assertEqual(seg["Startups"]["with_redlines"], len(self.planted["redline_below_floor"]))
        self.assertEqual(seg["Enterprise"]["with_redlines"], seg["Enterprise"]["deals"])
        self.assertEqual(seg["Mid-market"]["with_redlines"], 0)

    def test_early_discounts_found_decoys_not(self):
        early = {x["deal_id"] for x in self.s["early_discounting"]["early"]}
        self.assertEqual(early, set(self.planted["early_discount"]))
        self.assertFalse(early & set(self.planted["decoy_early_discount"]))

    def test_quote_integrity(self):
        qi = self.s["quote_integrity"]
        self.assertEqual(set(qi["won_without_quote"]), set(self.planted["won_without_quote"]))
        self.assertEqual({x["deal_id"] for x in qi["mismatches"]}, set(self.planted["quote_order_mismatch"]))
        self.assertFalse({x["deal_id"] for x in qi["mismatches"]} & set(self.planted["decoy_quote_order"]))
        self.assertEqual(set(qi["quotes_without_opportunity"]), set(self.planted["quotes_without_opportunity"]))

    def test_slow_approvals(self):
        over = {x["request_id"] for x in self.s["approval_turnaround"]["over_sla"]}
        self.assertEqual(over, set(self.planted["approval_over_sla"]))
        self.assertFalse(over & set(self.planted["decoy_approval"]))


if __name__ == "__main__":
    unittest.main()
