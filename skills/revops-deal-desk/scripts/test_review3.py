#!/usr/bin/env python3
"""Second review: refusals in negated words, redline values that say nothing, deals listed line by line, local dates
with AM/PM times, lost deals called "not won". Run: python3 -m unittest test_review3 (from this folder)."""

import unittest

import deal_metrics as dm
import deal_process as dp
import test_deal_metrics as tdm
from test_deal_metrics import check, deal, m, quote, run

REFUSED = ("Not accepted", "Disapproved", "Unapproved", "Did not pass", "Declined", "Rejected", "not approved", "Incorrect",
           "Denied", "Refused", "Non approved", "Didn't pass", "Incomplete")


class Decisions(unittest.TestCase):
    def test_a_refusal_in_any_form_is_a_refusal(self):
        for w in REFUSED:
            self.assertEqual(dm.decision(w), "refused", w)
            self.assertEqual(dm.booking_result({"result": w}), "rejected", w)

    def test_a_yes_is_still_a_yes(self):
        for w in ("Approved", "Accepted", "Passed", "Auto-approved", "Approved with conditions", "OK", "Correct", "Clean"):
            self.assertEqual(dm.decision(w), "approved", w)
            self.assertEqual(dm.booking_result({"result": w}), "pass", w)

    def test_not_decided_and_not_readable(self):
        for w in ("Pending approval", "Awaiting approval", "Not yet approved", "Approval requested", "Under review"):
            self.assertEqual(dm.decision(w), "open", w)
        for w in ("Not rejected", "See email", "Blue"):
            self.assertEqual(dm.decision(w), "unknown", w)

    def test_corrections(self):
        for r, want in (({"result": "Approved with corrections"}, "corrected"), ({"result": "Corrected"}, "corrected"),
                        ({"result": "Approved, no corrections"}, "pass"), ({"result": "No corrections needed"}, "pass"),
                        ({"result": "Approved", "corrected_fields": "price"}, "corrected"),
                        ({"result": "Approved", "corrected_fields": "N/A"}, "pass")):
            self.assertEqual(dm.booking_result(r), want, r)

    def test_seven_checks(self):
        res = ("Approved", "Accepted", "Not accepted", "Disapproved", "Unapproved", "Did not pass", "Blue")
        s, _ = run([deal(f"D{i}") for i in range(7)],
                   booking_checks=[check(f"D{i}", "2026-02-11", r) for i, r in enumerate(res)])
        b = s["booking_accuracy"]
        self.assertEqual((b["all"]["k"], b["all"]["n"], b["all"]["rejected"], list(b["not_assessed_deals"])), (2, 6, 4, ["D6"]))

    def test_the_approval_log(self):
        d = [deal("D1", nonstandard_terms="mfn")]
        for k in ("approver_role", "approved_at"):
            d[0].pop(k)
        for said, want in (("Disapproved", "no"), ("Unapproved", "no"), ("Not accepted", "no"), ("Blue", "no"),
                           ("Approved", "yes"), ("", "yes")):
            _, f = run(d, approval_requests=[{"request_id": "1", "deal_id": "D1", "level": "CFO", "requested_at": "2026-02-01",
                                              "decided_at": "2026-02-03", "decision": said}])
            row = f["non_standard_deals.csv"][0]
            self.assertEqual(row["approvals_complete"], want, said)
            if said == "Blue":
                self.assertIn("'Blue' not recognised", row["approval_gap"])

    def test_deal_events(self):
        for name, want in (("Security review completed", "sr_completed"), ("Security review not approved", None),
                           ("Security review approved", "sr_approved"), ("Vendor risk cleared", "sr_approved"),
                           ("Questionnaire completed", "sr_answered"), ("Security questionnaire answered", "sr_answered"),
                           ("Security questionnaire received", "sr_requested"),
                           ("Security review incomplete", None), ("Contract signed", "signed"), ("Not signed", None),
                           ("Signature requested", None), ("Sent for signature", None)):
            self.assertEqual(dp.event_kind(name), want, name)

    def test_not_won_is_lost(self):
        for w in ("Closed - Not Won", "Not won", "closednotwon"):
            self.assertEqual(m.normalise_status(w), "lost", w)
        for w in ("Closed Won", "won", "closedwon"):
            self.assertEqual(m.normalise_status(w), "won", w)


class Redlined(unittest.TestCase):
    def test_not_applicable_is_not_a_redline(self):
        vals = ["N/A", "N/A", "-", "unknown", "no", "No redlines", "Legal", "yes", "3", "Redlined"]
        s, _ = run([deal(f"D{i}", redlined=v) for i, v in enumerate(vals)])
        n = s["non_standard_share"]
        self.assertEqual((n["all"]["k"], n["by_type"]["redlines"]), (3, 3))
        self.assertEqual(n["redlined_not_read"], {"Legal": 1, "N/A": 2, "unknown": 1})


class Amounts(unittest.TestCase):
    def off(self, total, *amounts):
        rows = [deal("D1", amount=a, product=p) for a, p in zip(amounts, ("Core", "Plus"))]
        q = quote("Q1", quote_total=total)
        return run(rows, quotes=[q])[0]["quote_data_integrity"]["mismatches"]["won"]["k"]

    def test_lines_add_up(self):
        self.assertEqual(self.off("1500", "1000", "500"), 0)
        self.assertEqual(self.off("1000", "500", "500"), 0)

    def test_a_deal_amount_repeated_on_each_line(self):
        self.assertEqual(self.off("1500", "1500", "1500"), 0)

    def test_a_real_difference_stays(self):
        self.assertEqual(self.off("1800", "1000", "500"), 1)
        self.assertEqual(self.off("1800", "1500", "1500"), 1)


class LocalTimes(unittest.TestCase):
    def hours(self, *t, **kw):
        s, _ = run([deal("D1")], quotes=[quote("Q1", created_at=t[0], ready_at=t[1], sent_at=t[2])], **kw)
        return s["quote_turnaround"]["all"]

    def test_am_pm(self):
        a = self.hours("03/02/2026 9:30 AM", "03/02/2026 1:30 PM", "03/13/2026 2:00 PM")
        self.assertEqual((a["n"], a["median"]), (1, 4.0))

    def test_day_first_24_hours(self):
        a = self.hours("02.03.2026 09:30", "02.03.2026 13:30", "13.03.2026 14:00")
        self.assertEqual((a["n"], a["median"]), (1, 4.0))

    def test_no_time_is_still_not_assessed(self):
        self.assertEqual(self.hours("03/02/2026", "03/02/2026", "03/13/2026")["n"], 0)

    def test_noon_and_midnight_and_nonsense(self):
        self.assertEqual(dp.iso_time(m, "3/2/2026 12:05 AM", "mdy"), "2026-03-02T00:05:00")
        self.assertEqual(dp.iso_time(m, "3/2/2026 12:05 PM", "mdy"), "2026-03-02T12:05:00")
        for v in ("3/2/2026 13:05 PM", "3/2/2026 25:00", "2026-03-02T09:00:00Z", "soon"):
            self.assertEqual(dp.iso_time(m, v, "mdy"), v)

    def test_approval_requests_too(self):
        s, _ = run([deal("D1")], approval_requests=[{"request_id": "1", "deal_id": "D1", "level": "Manager",
                                                    "requested_at": "03/13/2026 9:00 AM", "decided_at": "03/13/2026 11:00 AM"}])
        self.assertEqual(s["approval_turnaround"]["not_assessed"], {})


class Currencies(unittest.TestCase):
    def value(self, *deals):
        s, f = run([deal(f"D{i}", **d) for i, d in enumerate(deals)])
        return s["non_standard_share"]["all"]["value"], s, f

    def test_no_currency_is_not_the_price_books(self):
        book, BOOK = list(tdm.BOOK), tdm.BOOK
        BOOK[:] = [{**b, "list_price": f"USD {b['list_price']}"} for b in book]
        try:
            v, s, _ = self.value({"list_price": "USD 100", "net_price": "USD 100"}, {}, {"list_price": "EUR 100", "net_price": "EUR 100"})
            self.assertEqual({k: x["won"] for k, x in v.items()}, {"EUR": 10000.0, "USD": 10000.0, "unstated": 10000.0})
            self.assertEqual(sorted(s["realization"]["by_currency"]), ["EUR", "USD", "unstated"])
            v, _, _ = self.value({"list_price": "USD 100", "net_price": "USD 100"}, {})      # one currency in the run: no doubt
            self.assertEqual(sum(x["won"] for x in v.values()), 20000.0)
            self.assertNotIn("unstated", v)
        finally:
            BOOK[:] = book

    def test_a_currency_column_is_read(self):
        v, _, f = self.value({"currency": "EUR"}, {"currency": "usd"}, {"currency": "CAD", "list_price": "$100", "net_price": "$100"})
        self.assertEqual({k: x["won"] for k, x in v.items()}, {"CAD": 10000.0, "EUR": 10000.0, "USD": 10000.0})

    def test_a_column_value_that_is_no_currency_is_named(self):
        v, s, f = self.value({"currency": "EUR"}, {"currency": "Euros?"}, {"currency": "GBP"})
        self.assertEqual(v["unstated"]["won"], 10000.0)
        self.assertEqual(s["data_notes"]["currency_not_read"], {"deals": {"Euros?": 1}})
        self.assertIn("Currencies not read", f["report.md"])

    def test_the_amount_wins_over_the_column_and_the_clash_is_counted(self):
        v, s, _ = self.value({"currency": "USD", "list_price": "EUR 100", "net_price": "EUR 100"}, {"currency": "USD"})
        self.assertEqual({k: x["won"] for k, x in v.items()}, {"EUR": 10000.0, "USD": 10000.0})
        self.assertEqual(s["data_notes"]["currency_conflicts"], {"deals": 2})


if __name__ == "__main__":
    unittest.main()
