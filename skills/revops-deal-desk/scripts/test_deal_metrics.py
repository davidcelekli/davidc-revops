"""Wiki metrics (deal_metrics.py) and the date, prepayment and order checks fixed with them. Every figure is worked
out by hand in the comments."""
import csv
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deal_check as m  # noqa: E402

BOOK = [{"product": "Core", "unit": "seat/year", "list_price": "100"},
        {"product": "Plus", "unit": "seat/year", "list_price": "100"}]


def deal(did, **kw):
    r = {"deal_id": did, "account": "Acct " + did, "rep": "Ana", "segment": "SMB", "status": "Won",
         "close_date": "2026-02-10", "product": "Core", "quantity": "100", "list_price": "100", "net_price": "100",
         "term_months": "12", "payment_terms": "net 30", "contract_start": "2026-03-01", "nonstandard_terms": "",
         "approver_role": "", "approved_at": ""}
    r.update(kw)
    return r


def run(deals, policy=None, as_of="2026-06-30", **tables):
    """Run the checks in-process; tables: quotes=[...], booking_checks=[...], ... Returns (summary, out files)."""
    with tempfile.TemporaryDirectory() as d:
        def put(name, rows):
            path = os.path.join(d, name)
            heads = list(dict.fromkeys(k for r in rows for k in r))
            with open(path, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, heads, restval="")
                w.writeheader()
                w.writerows(rows)
            return path
        argv = ["--deals", put("deals.csv", deals), "--price-book", put("book.csv", BOOK), "--as-of", as_of]
        for k, rows in tables.items():
            argv += ["--" + k.replace("_", "-"), put(k + ".csv", rows)]
        if policy:
            with open(os.path.join(d, "p.json"), "w") as fh:
                json.dump(policy, fh)
            argv += ["--policy", os.path.join(d, "p.json")]
        out = os.path.join(d, "out")
        stdout, sys.stdout = sys.stdout, open(os.devnull, "w")
        try:
            code = m.main(argv + ["--out", out])
        finally:
            sys.stdout.close()
            sys.stdout = stdout
        assert not code, f"exit {code}"
        files = {}
        for f in os.listdir(out):
            with open(os.path.join(out, f), encoding="utf-8", newline="") as fh:
                files[f] = list(csv.DictReader(fh)) if f.endswith(".csv") else fh.read()
        return json.loads(files["deal_desk_summary.json"]), files


def quote(qid, did="D1", **kw):
    r = {"quote_id": qid, "deal_id": did, "created_at": "2026-01-05 09:00", "approval_requested_at": "", "approved_at": "",
         "ready_at": "2026-01-05 11:00", "sent_at": "2026-01-05 12:00", "request_type": "basic", "primary": "yes"}
    r.update(kw)
    return r


class QuoteTurnaround(unittest.TestCase):
    def test_from_creation_to_approved_and_ready_not_to_sent(self):
        s, files = run([deal("D1"), deal("D2"), deal("D3")], quotes=[
            quote("Q1"),                                                          # Mon 9 to 11: 2 h, no approval
            # Mon 9:00 to Wed 10:00 = 17 h; waiting Mon 15:00 to Wed 10:00 = 2 + 8 + 1 = 11; building 6; sent days later
            quote("Q2", "D2", request_type="complex", approval_requested_at="2026-01-05 15:00",
                  approved_at="2026-01-07 10:00", ready_at="2026-01-06 09:00", sent_at="2026-01-12 09:00"),
            quote("Q3", "D3", created_at="2026-01-09 16:00", ready_at="2026-01-12 10:00", sent_at="2026-01-12 11:00")])
        t = s["quote_turnaround"]
        self.assertEqual((t["all"]["n"], t["all"]["median"], t["all"]["p90"]), (3, 2.0, 17.0))   # 2, 2 (Fri 1 + Mon 1), 17
        self.assertEqual((t["by_request_type"]["complex"]["building"]["median"],
                          t["by_request_type"]["complex"]["approval_wait"]["median"]), (6.0, 11.0))
        self.assertEqual(t["all"]["approval_wait"]["n"], 1)      # only quotes that needed approval
        self.assertEqual(files["quote_turnaround.csv"][1]["turnaround_hours"], "17.0")

    def test_drafts_and_revisions_are_left_out_and_counted(self):
        s, _ = run([deal("D1"), deal("D2")], quotes=[
            quote("Q1"), quote("Q2", sent_at=""),
            quote("Q3", created_at="2026-01-06 09:00", ready_at="2026-01-06 17:00", sent_at="2026-01-07 09:00"),
            quote("Q4", "D2")])
        t = s["quote_turnaround"]
        self.assertEqual((t["all"]["n"], t["drafts_never_sent"], t["revisions_after_sending"], t["revisions_per_deal"]),
                         (2, 1, 1, 0.5))

    def test_a_second_version_made_before_the_first_was_sent_is_not_a_revision(self):
        s, _ = run([deal("D1")], quotes=[quote("Q1", sent_at="2026-01-08 09:00"),
                                         quote("Q2", created_at="2026-01-07 09:00", ready_at="2026-01-07 10:00",
                                               sent_at="2026-01-08 10:00")])
        self.assertEqual((s["quote_turnaround"]["all"]["n"], s["quote_turnaround"]["revisions_after_sending"]), (2, 0))

    def test_dates_without_a_time_are_not_assessed(self):
        s, _ = run([deal("D1")], quotes=[quote("Q1", created_at="2026-01-05", ready_at="2026-01-06")])
        self.assertEqual(s["quote_turnaround"]["all"]["n"], 0)
        self.assertIsNone(s["quote_turnaround"]["all"]["median"])
        self.assertEqual(sum(s["quote_turnaround"]["not_assessed_quotes"].values()), 1)

    def test_no_ready_time_is_not_assessed_rather_than_request_to_sent(self):
        q = quote("Q1")
        q.pop("ready_at")
        s, _ = run([deal("D1")], quotes=[q])
        self.assertIn("ready-to-send", s["quote_turnaround"]["not_assessed"])

    def test_waiting_for_an_approval_that_never_came_has_no_turnaround(self):
        s, _ = run([deal("D1")], quotes=[quote("Q1", approval_requested_at="2026-01-05 10:00")])
        self.assertEqual(s["quote_turnaround"]["all"]["n"], 0)

    def test_period(self):
        qs = [quote("Q1"), quote("Q2", "D2", sent_at="2026-04-02 09:00")]
        s, _ = run([deal("D1"), deal("D2")], {"metrics_from": "2026-04-01", "metrics_to": "2026-06-30"}, quotes=qs)
        self.assertEqual(list(s["quote_turnaround"]["by_quarter"]), ["2026-Q2"])
        self.assertEqual(s["quote_turnaround"]["all"]["n"], 1)


def check(did, at, result, reason="", **kw):
    return {"deal_id": did, "submitted_at": at, "result": result, "reason": reason, "corrected_fields": "", "self_serve": "", **kw}


class BookingAccuracy(unittest.TestCase):
    def test_first_submission_decides_and_quiet_corrections_fail(self):
        s, files = run([deal(f"D{i}") for i in range(1, 8)] + [deal("L1", status="Lost")], booking_checks=[
            check("D1", "2026-02-11", "Approved"),
            check("D2", "2026-02-20", "Approved"), check("D2", "2026-02-12", "Rejected", "Missing signature"),
            check("D3", "2026-04-03", "Approved", corrected_fields="payment terms"),
            check("D4", "2026-04-04", "Approved", self_serve="yes"),
            check("D5", "2026-04-05", ""), check("D6", "2026-04-06", "accepted"),
            check("L1", "2026-04-06", "Approved")])
        b = s["booking_accuracy"]
        self.assertEqual((b["all"]["k"], b["all"]["n"], b["all"]["share"]), (2, 4, 0.5))       # D1, D6 of D1 D2 D3 D6
        self.assertEqual((b["all"]["rejected"], b["all"]["corrected"]), (1, 1))
        self.assertEqual({k: (v["k"], v["n"]) for k, v in b["by_quarter"].items()}, {"2026-Q1": (1, 2), "2026-Q2": (1, 2)})
        self.assertEqual({k: v["n"] for k, v in b["by_month"].items()}, {"2026-02": 2, "2026-04": 2})
        self.assertEqual(b["reasons"], {"Missing signature": 1, "quiet correction": 1})
        self.assertEqual(list(b["not_assessed_deals"]), ["D5"])
        self.assertEqual(b["won_deals_never_submitted"], 2)      # D4 had no human check, D7 no row

    def test_without_the_log_it_is_not_assessed(self):
        s, files = run([deal("D1")])
        self.assertIn("not_assessed", s["booking_accuracy"])
        self.assertNotIn("booking_checks.csv", files)

    def test_result_words(self):
        for text, want in (("Approved", "pass"), ("Approved with corrections", "corrected"), ("Not approved", "rejected"),
                           ("Approved, no corrections", "pass"), ("Returned to rep", "rejected"), ("In review", "pending"),
                           ("Correct", "pass"), ("???", "pending"), ("maybe", "unknown")):
            self.assertEqual(m.dp.dm.booking_result({"result": text}), want, text)


class NonStandardShare(unittest.TestCase):
    DEALS = [
        deal("D1"),                                                                     # standard, 10,000
        deal("D2", net_price="75", approver_role="VP Sales", approved_at="2026-02-09"),       # 25% off, approved: 7,500
        deal("D3", nonstandard_terms="roadmap;ramp", approver_role="Manager", approved_at="2026-02-12"),   # too late
        deal("D4", payment_terms="net 90", close_date="2026-05-02"),                          # no approval
        deal("D5", nonstandard_terms="mfn", list_price="EUR 100", net_price="EUR 100", close_date="2026-05-02"),
        deal("D6", nonstandard_terms="uplift_waived", auto_renewed="yes"),
    ]

    def test_share_by_count_and_value_by_type_and_approvals(self):
        s, files = run([{**{"auto_renewed": ""}, **d} for d in self.DEALS])
        n = s["non_standard_share"]
        q1 = n["by_quarter"]["2026-Q1"]
        self.assertEqual((q1["k"], q1["n"], q1["share"]), (2, 3, 0.6667))         # D6 renewed automatically: not in the base
        self.assertEqual(n["auto_renewed_left_out"], ["D6"])
        self.assertEqual(q1["value"]["unstated"], {"non_standard": 17500.0, "won": 27500.0, "share": 0.6364})
        self.assertEqual((q1["approval_completeness"]["k"], q1["approval_completeness"]["n"]), (1, 2))
        self.assertEqual({k: v for k, v in n["by_type"].items() if v},
                         {"discount_above_band": 1, "payment_terms": 1, "term_length_or_ramp": 1, "roadmap_dependency": 1,
                          "other_term": 1})
        gap = {r["deal_id"]: r["approval_gap"] for r in files["non_standard_deals.csv"]}
        self.assertEqual((gap["D2"], gap["D3"], gap["D4"]), ("", "approved after signature", "no approval at the level needed"))

    def test_currencies_are_never_added(self):
        v = run(self.DEALS)[0]["non_standard_share"]["by_quarter"]["2026-Q2"]["value"]
        self.assertEqual({c: x["won"] for c, x in v.items()}, {"EUR": 10000.0, "unstated": 10000.0})

    def test_a_changed_automatic_renewal_still_counts(self):
        s, _ = run([deal("D1", auto_renewed="yes", terms_changed="yes", nonstandard_terms="mfn")])
        self.assertEqual(s["non_standard_share"]["all"]["k"], 1)

    def test_every_logged_approval_must_be_in_before_signature(self):
        d = [deal("D1", nonstandard_terms="mfn")]
        for k in ("approver_role", "approved_at"):
            d[0].pop(k)
        ok = {"request_id": "1", "deal_id": "D1", "level": "CFO", "requested_at": "2026-02-01", "decided_at": "2026-02-03",
              "decision": "approved"}
        legal = {**ok, "request_id": "2", "level": "Legal"}
        for rows, want in (([ok, legal], 1), ([ok, {**legal, "decided_at": "2026-02-20"}], 0),
                           ([ok, {**legal, "decision": "rejected"}], 0),
                           # asked again after a refusal: the last answer counts
                           ([ok, {**legal, "decision": "rejected"}, {**legal, "requested_at": "2026-02-04",
                                                                    "decided_at": "2026-02-05"}], 1)):
            c = run(d, approval_requests=rows)[0]["non_standard_share"]["all"]["approval_completeness"]
            self.assertEqual((c["k"], c["n"]), (want, 1), rows)

    def test_no_approval_data_is_not_assessed(self):
        d = deal("D1", nonstandard_terms="mfn")
        d.pop("approved_at")
        self.assertIn("not_assessed", run([d])[0]["non_standard_share"]["all"]["approval_completeness"])

    def test_billing_frequency_needs_the_standard(self):
        d = [deal("D1", billing_frequency="monthly")]
        self.assertIn("billing_frequency", run(d)[0]["non_standard_share"]["types_not_assessed"])
        s, _ = run(d, {"standard_billing_frequencies": ["Annual"]})
        self.assertEqual(s["non_standard_share"]["by_type"]["billing_frequency"], 1)


class QuoteDataIntegrity(unittest.TestCase):
    def test_four_checks_with_their_own_denominators(self):
        def od(did, stage, status="Open", **kw):
            return deal(did, status=status, stage=stage, amount=kw.pop("amount", "10000"), **kw)
        deals = [od("W1", "Closed", "Won"), od("W2", "Closed", "Won"), od("W3", "Closed", "Won", self_serve="yes"),
                 od("W4", "Closed", "Won", product="Plus", amount="12000"),
                 od("O1", "Proposal"), od("O2", "Discovery"), od("O3", "Negotiation"), od("L1", "Closed", "Lost")]
        base = {"created": "2026-01-05", "sent_at": "2026-01-06", "quote_total": "10000", "term_months": "12",
                "start_date": "2026-03-01", "status": "sent", "primary": "yes"}
        quotes = [{"quote_id": "Q1", "deal_id": "W1", **base}, {"quote_id": "Q4", "deal_id": "W4", **base},
                  {"quote_id": "QX", "deal_id": "", **base, "sent_at": ""},
                  {"quote_id": "QT", "deal_id": "", **base, "status": "Template"},
                  {"quote_id": "Q5", "deal_id": "O1", **base, "primary": "no"},
                  {"quote_id": "Q6", "deal_id": "O3", **base, "term_months": "24", "quote_total": "10040"}]
        lines = [{"quote_id": q, "product": "Core", "quantity": "100", "net_price": "100", "approved_free": ""}
                 for q in ("Q1", "Q4", "Q5", "Q6")]
        lines += [{"quote_id": "Q1", "product": "Core", "quantity": "5", "net_price": "0", "approved_free": "yes"},
                  {"quote_id": "Q5", "product": "Core", "quantity": "", "net_price": "$0.00", "approved_free": ""}]
        s, files = run(deals, quotes=quotes, quote_lines=lines)
        r = s["quote_data_integrity"]
        self.assertEqual((r["orphan_quotes"]["k"], r["orphan_quotes"]["n"]), (1, 5))           # the template is not a quote
        self.assertEqual((r["missing_quotes"]["won"]["deals"], r["missing_quotes"]["won"]["n"]), (["W2"], 3))
        self.assertEqual((r["missing_quotes"]["open"]["deals"], r["missing_quotes"]["open"]["n"]), (["O1"], 2))   # not primary
        self.assertEqual((r["incomplete_quotes"]["k"], r["incomplete_quotes"]["n"]), (1, 4))
        self.assertEqual((r["mismatches"]["won"]["deals"], r["mismatches"]["won"]["n"]), (["W4"], 2))
        self.assertEqual((r["mismatches"]["open"]["deals"], r["mismatches"]["open"]["n"]), (["O3"], 1))
        detail = {x["deal_id"]: x["detail"] for x in files["quote_integrity_exceptions.csv"]
                  if x["check"] == "quote-opportunity mismatch"}
        self.assertIn("amount", detail["W4"])
        self.assertIn("products", detail["W4"])
        self.assertEqual(detail["O3"], "term: 12 months on the deal, 24 on the quote")       # 0.4% on the amount is rounding

    def test_missing_inputs_are_named_not_zero(self):
        s, _ = run([deal("D1")], quotes=[{"quote_id": "Q1", "deal_id": "D1", "created": "2026-01-05"}])
        r = s["quote_data_integrity"]
        self.assertIn("not_assessed", r["incomplete_quotes"])
        self.assertIn("not_assessed", r["mismatches"])
        self.assertIn("not_assessed", r["missing_quotes"]["open"])


def inv(i, a, b, amount, did="D1"):
    return {"invoice_id": f"I{i}", "deal_id": did, "invoice_date": a, "period_start": a, "period_end": b, "amount": str(amount)}


class Prepaid(unittest.TestCase):
    """24 months at 10,000 a year, 4,000 a year more from year 2: 10,000 + 14,000."""
    AMEND = [{"deal_id": "D1", "effective_date": "2026-01-01", "annual_change": "4000"}]

    def exceptions(self, invoices, amend=True, **kw):
        d = deal("D1", term_months="24", contract_start="2025-01-01", close_date="2024-12-20", **kw)
        extra = {"amendments": self.AMEND} if amend else {}
        _, files = run([d], invoices=invoices, **extra)
        return [(x["check"], float(x["amount_at_stake"])) for x in files["reconciliation_exceptions.csv"]]

    def test_one_invoice_for_an_uneven_term_is_neither_leakage_nor_overbilling(self):
        self.assertEqual(self.exceptions([inv(1, "2025-01-01", "2026-12-31", 24000)]), [])

    def test_short_prepayment_is_one_gap_of_the_right_size(self):
        self.assertEqual(self.exceptions([inv(1, "2025-01-01", "2026-12-31", 21000)]), [("year 2 underbilled", 3000.0)])

    def test_annual_invoices_with_a_short_second_year_are_still_found(self):
        got = self.exceptions([inv(1, "2025-01-01", "2025-12-31", 10000), inv(2, "2026-01-01", "2026-12-31", 10000)])
        self.assertEqual(got, [("year 2 underbilled", 4000.0)])

    def test_a_wrong_first_year_invoice_is_not_smoothed_by_the_total(self):
        got = self.exceptions([inv(1, "2025-01-01", "2025-12-31", 14000), inv(2, "2026-01-01", "2026-12-31", 10000)])
        self.assertEqual({c for c, _ in got}, {"year 1 overbilled", "year 2 underbilled"})

    def test_no_term_on_file_runs_as_long_as_it_is_invoiced(self):
        months = [inv(i, f"{2025 + (i - 1) // 12}-{(i - 1) % 12 + 1:02d}-01",
                      (m.add_months(dt.date(2025, 1, 1), i) - dt.timedelta(days=1)).isoformat(), 833.33) for i in range(1, 16)]
        d = deal("D1", term_months="", contract_start="2025-01-01", close_date="2024-12-20")
        _, files = run([d], as_of="2026-04-05", invoices=months)
        self.assertEqual(files["reconciliation_exceptions.csv"], [])
        # near miss: a stated 12-month term billed for 15 months is still overbilling
        _, files = run([dict(d, term_months="12")], as_of="2026-04-05", invoices=months)
        self.assertEqual([x["check"] for x in files["reconciliation_exceptions.csv"]], ["year 1 overbilled"])


class YearlyOrderPrice(unittest.TestCase):
    Q = [{"quote_id": "Q1", "deal_id": "D1", "created": "2026-01-05", "quote_total": "30000", "primary": "yes"}]

    def got(self, flags, term="36", total="10000"):
        s, _ = run([deal("D1", term_months=term)], quotes=self.Q,
                   orders=[{"deal_id": "D1", "order_total": total, "flags": flags, "source_field": "net_price"}])
        q = s["quote_integrity"]
        return len(q["mismatches"]), q["orders_not_assessed"].get("D1", "")

    def test_a_yearly_price_is_not_compared_with_a_multi_year_quote(self):
        n, why = self.got("per_unit: per year, not a total")
        self.assertEqual(n, 0)
        self.assertTrue(why.startswith("not comparable"))

    def test_near_misses_stay_mismatches(self):
        self.assertEqual(self.got("", total="30900")[0], 1)                         # more than the quote: no fee left out
        self.assertEqual(self.got("per_unit: per year, not a total", term="12")[0], 1)   # one year against one year


class DateOrder(unittest.TestCase):
    def test_an_impossible_date_does_not_decide_the_order(self):
        self.assertEqual(m.detect_date_order(["31/02/2026", "03/25/2026", "04/05/2026"]), "mdy")
        self.assertEqual(m.detect_date_order(["25/03/2026", "26/03/2026", "03/27/2026"]), "dmy")
        rows = [{"close_date": v} for v in ["31/02/2026", "03/25/2026", "04/05/2026"]]
        self.assertEqual(m.file_date_order(rows, "deals", ["close_date"])[0], "mdy")

    def test_a_stray_is_outvoted_and_a_real_mix_is_refused(self):
        rows = [{"close_date": f"{d}/03/2026"} for d in range(13, 31)] + [{"close_date": "03/25/2026"}]
        self.assertEqual(m.file_date_order(rows, "deals", ["close_date"])[0], "dmy")
        with self.assertRaises(m.InputError):
            m.file_date_order(rows[:3] + rows[-1:] * 2 + [{"close_date": "03/04/2026"}], "deals", ["close_date"])

    def test_approval_date_follows_the_files_order(self):
        def approved(close, at):
            rows = [{"close_date": close, "approved_at": at}]
            m.convert_file_dates(rows, "deals", ["close_date"], {"parse_failures": {}, "date_orders": {}})
            return m.date(rows[0]["approved_at"]), rows[0]["approved_at"]
        self.assertEqual(approved("25/03/2026", "04/03/2026")[0], m.dt.date(2026, 3, 4))       # not 3 April
        self.assertEqual(approved("03/25/2026", "04/03/2026")[0], m.dt.date(2026, 4, 3))
        self.assertEqual(approved("25/03/2026", "2026-03-04T10:30")[1], "2026-03-04T10:30")    # a time is kept


if __name__ == "__main__":
    unittest.main()
