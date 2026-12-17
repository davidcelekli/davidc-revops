#!/usr/bin/env python3
"""Third review: one date that can't be read stops nothing, small files follow the order the run's other files show, an
assumed order is said on top of the report, and a remark after "Approved" is not a refusal.
Run: python3 -m unittest test_review5 (from this folder)."""

import unittest

import deal_metrics as dm
from test_deal_metrics import check, deal, m, quote, run


def deals(n=12, **kw):
    return [deal(f"D{i}", **kw) for i in range(n)]


def ask(i, at, decided, **kw):
    return {"request_id": str(i), "deal_id": f"D{i}", "level": "Manager", "requested_at": at, "decided_at": decided, **kw}


BAD = ("TBD", "31/02/2026", "28/03/2026")        # words, no such day, the other order


class OneBadDate(unittest.TestCase):
    """26 US dates, one of them unreadable, in each file the deal desk reads."""
    def files(self, bad):
        us = [f"03/{d}/2026" for d in range(13, 31)]
        yield "deals", {}, [deal(f"D{i}", close_date=bad if i == 3 else us[i]) for i in range(18)]
        one = deals()
        yield "invoices", {"invoices": [{"deal_id": f"D{i}", "invoice_date": x, "period_start": x, "amount": "10000"}
                                        for i, x in enumerate([bad] + us[:11])]}, one
        yield "amendments", {"amendments": [{"deal_id": f"D{i}", "effective_date": x, "annual_change": "100"}
                                            for i, x in enumerate([bad] + us[:11])],
                             "invoices": [{"deal_id": "D1", "invoice_date": "2026-03-01", "amount": "10000"}]}, one
        yield "booking checks", {"booking_checks": [check(f"D{i}", x, "Accepted") for i, x in enumerate([bad] + us[:11])]}, one
        yield "approval requests", {"approval_requests": [ask(i, x, x) for i, x in enumerate([bad] + us[:11])]}, one
        yield "quotes", {"quotes": [quote(f"Q{i}", deal_id=f"D{i}", created_at=f"{x} 09:00", ready_at=f"{x} 11:00",
                                          sent_at=f"{x} 12:00") for i, x in enumerate([bad] + us[:11])]}, one
        yield "deal events", {"deal_events": [{"deal_id": f"D{i}", "event": "Security review requested", "date": x}
                                              for i, x in enumerate([bad] + us[:11])]}, one

    def test_the_run_goes_on_and_names_the_value(self):
        for bad in BAD:
            for name, tables, rows in self.files(bad):
                with self.subTest(file=name, value=bad):
                    s, f = run(rows, **tables)
                    notes = s["data_notes"]
                    self.assertTrue(any(k.startswith(name + ".") for k in notes["parse_failures"]) or
                                    any(bad in c["note"] for c in notes.get("date_check", [])), notes)

    def test_clean_files_have_nothing_to_tell(self):
        for name, tables, rows in self.files("03/31/2026"):
            with self.subTest(file=name):
                notes = run(rows, **tables)[0]["data_notes"]
                self.assertEqual((notes["parse_failures"], notes.get("date_check")), ({}, None))


class OtherFiles(unittest.TestCase):
    ASKS = [ask(i, "03/02/2026 09:00", "04/02/2026 09:00") for i in range(3)]      # 3 and 4 February, or 2 March and 2 April

    def hours(self, close):
        s, f = run([deal(f"D{i}", close_date=c) for i, c in enumerate(close)], approval_requests=self.ASKS)
        return s["approval_turnaround"]["all"]["median"], s["data_notes"], f["report.md"]

    def test_a_file_that_cannot_tell_follows_the_others(self):
        h, notes, report = self.hours(["25/02/2026", "26/02/2026", "27/02/2026"])
        self.assertLess(h, 12)
        c = next(c for c in notes["date_check"] if c["file"] == "approval requests")
        self.assertEqual((c["order"], c["basis"], c["from_files"], c["dates_affected"]), ("dmy", "other files", ["deals"], 6))
        self.assertIn("approval requests: no date shows the day/month order", report)

    def test_nothing_tells_so_month_first_is_assumed_and_said_on_top(self):
        h, notes, report = self.hours(["2026-02-25", "2026-02-26", "2026-02-27"])
        self.assertGreater(h, 100)
        top = report.split("## Data check")[1].strip().splitlines()[0]
        self.assertIn("approval requests", top)
        self.assertIn("6 dates with two readings (such as 03/04/2026), in 3 of 3 rows, were assumed to be month first", top)
        self.assertIn("Say which comes first, the day or the month", top)

    def test_dotted_dates_are_assumed_day_first(self):
        s, f = run(deals(2), booking_checks=[check("D1", "02.03.2026", "Accepted")])
        self.assertEqual(f["booking_checks.csv"][0]["month"], "2026-03")
        self.assertIn("day first with . or -", s["data_notes"]["date_check"][0]["note"])

    def test_every_assumed_file_is_named_once(self):
        s, f = run(deals(2), booking_checks=[check("D1", "02/03/2026", "Accepted")],
                   quotes=[quote("Q1", created_at="02/03/2026 09:00", ready_at="02/03/2026 11:00", sent_at="02/03/2026 12:00")],
                   approval_requests=[ask(1, "02/03/2026 09:00", "02/03/2026 11:00")])
        self.assertEqual(sorted(c["file"] for c in s["data_notes"]["date_check"]), ["approval requests", "booking checks", "quotes"])
        self.assertEqual(f["report.md"].count("assumed to be month first"), 3)


class Undecided(unittest.TestCase):
    MIXED = ["25/02/2026", "02/25/2026", "03/02/2026", "04/02/2026"]

    def test_an_optional_file_is_set_aside(self):
        s, f = run(deals(4), approval_requests=[ask(i, f"{x} 09:00", f"{x} 11:00") for i, x in enumerate(self.MIXED)],
                   deal_events=[{"deal_id": f"D{i}", "event": "Security review requested", "date": x} for i, x in enumerate(self.MIXED)],
                   invoices=[{"deal_id": f"D{i}", "invoice_date": x, "amount": "10000"} for i, x in enumerate(self.MIXED)])
        self.assertEqual(s["approval_turnaround"]["all"]["n"], 0)
        self.assertIn("can't be decided", s["procurement"]["not_assessed"])
        self.assertIn("can't be decided", s["reconciliation_not_assessed"])
        self.assertIn("are not used, and what needs them is not assessed", f["report.md"])

    def test_the_deals_file_stops_the_run(self):
        with self.assertRaises(AssertionError):
            run([deal(f"D{i}", close_date=x) for i, x in enumerate(self.MIXED)])

    def test_not_when_another_file_settles_it(self):
        s, _ = run([deal(f"D{i}", close_date=x) for i, x in enumerate(self.MIXED)],
                   approval_requests=[ask(i, "25/02/2026 09:00", "25/02/2026 11:00") for i in range(3)])
        self.assertEqual(s["data_notes"]["date_check"][0]["basis"], "other files")

    def test_two_odd_dates_of_one_row_do_not_stop_a_small_file(self):
        rows = [deal(f"D{i}", close_date=f"03/{13 + i}/2026", contract_start=f"04/{13 + i}/2026") for i in range(7)]
        s, f = run(rows + [deal("D7", close_date="28/03/2026", contract_start="15/04/2026")])
        c = s["data_notes"]["date_check"][0]
        self.assertEqual((c["order"], c["basis"], len(c["unread"])), ("mdy", "majority", 2))
        self.assertIn("28/03/2026", f["report.md"])


class SetOrder(unittest.TestCase):
    def go(self, closes, starts):
        rows = [deal(f"D{i}", close_date=c, contract_start=s, approved_at="2026-12-01") for i, (c, s) in enumerate(zip(closes, starts))]
        return run(rows, policy={"date_order": "mdy"})

    def test_close_dates_it_does_not_fit_are_not_used(self):
        s, f = self.go([f"{n}/03/2026" for n in range(13, 23)], ["04/15/2026"] * 10)
        self.assertIn("10 dates are impossible in that order, more than 5% of close_date", f["report.md"])
        self.assertIn("later than the close date): not assessed", f["report.md"])
        self.assertEqual(s["data_notes"]["date_check"][0]["columns_withheld"], ["close_date"])

    def test_one_date_in_twenty_is_listed_and_the_rest_is_used(self):
        s, f = self.go(["03/13/2026"] * 19 + ["13/03/2026"], ["04/15/2026"] * 20)
        self.assertIn("later than the close date): **19**", f["report.md"])
        self.assertIn("13/03/2026 (close_date, row 21)", f["report.md"])


class Remarks(unittest.TestCase):
    def test_a_leading_yes_wins_over_a_remark(self):
        for w in ("Approved (replaces expired quote)", "Accepted - cancels PO 1", "Approved; return policy waived",
                  "Approved (supersedes the rejected version)"):
            self.assertEqual(dm.decision(w), "approved", w)

    def test_a_yes_taken_back_is_a_refusal(self):
        for w in ("Approved, then revoked", "Approved - withdrawn 3 May", "Accepted, later rejected", "Approved (expired)",
                  "Approved by finance, declined by legal", "Accepted but cancelled", "Not approved (replaces expired quote)"):
            self.assertEqual(dm.decision(w), "refused", w)
        self.assertEqual(dm.decision("Approved, pending legal review"), "open")

    def test_a_yes_that_is_negated_is_never_an_approval(self):
        for w in ("Never got approved", "Wasn't approved by finance", "Havent approved it", "Couldn\u2019t get this approved",
                  "Nobody approved this", "Approved by no one", "Approval was withheld", "The approval never arrived",
                  "Approval lapsed", "Approval overturned", "Approved? No", "Approve? Nope", "Approved - not", "Not a yes"):
            self.assertEqual(dm.decision(w), "refused", w)
            self.assertEqual(dm.booking_result({"result": w}), "rejected", w)
        for w in ("Approval has yet to come", "Approval still outstanding", "Yet to be accepted"):
            self.assertEqual(dm.decision(w), "open", w)

    def test_a_yes_hoped_for_or_not_clear_is_named_and_not_counted(self):
        for w in ("Will approve after changes", "Approval expected Friday", "Approval form sent", "Approval put on ice",
                  "Approval not required", "Approved in draft only, not final", "Approver on holiday", "Thumbs down"):
            self.assertEqual(dm.decision(w), "unknown", w)

    def test_a_no_about_something_else_leaves_the_yes(self):
        for w in ("Approved, no comments", "Approved with no changes", "Approved without conditions", "Approval given",
                  "Approval received from the CFO", "CFO approved it", "Signed off by legal", "Yes, approved", "Approved as an exception",
                  "Approved - not the standard term, but fine"):
            self.assertEqual(dm.decision(w), "approved", w)
            self.assertEqual(dm.booking_result({"result": w}), "pass", w)

    def test_a_negated_approval_leaves_the_gap_open(self):
        for said, want in (("Nobody approved this", "no"), ("Approval given", "yes")):
            d = deal("D1", nonstandard_terms="mfn")
            for k in ("approver_role", "approved_at"):
                d.pop(k)
            _, f = run([d], approval_requests=[{"request_id": "1", "deal_id": "D1", "level": "CFO", "requested_at": "2026-02-01",
                                                "decided_at": "2026-02-03", "decision": said}])
            self.assertEqual(f["non_standard_deals.csv"][0]["approvals_complete"], want, said)

    def test_no_false_gap(self):
        d = deal("D1", nonstandard_terms="mfn")
        for k in ("approver_role", "approved_at"):
            d.pop(k)
        _, f = run([d], approval_requests=[{"request_id": "1", "deal_id": "D1", "level": "CFO", "requested_at": "2026-02-01",
                                            "decided_at": "2026-02-03", "decision": "Approved (replaces expired quote)"}])
        self.assertEqual(f["non_standard_deals.csv"][0]["approvals_complete"], "yes")


if __name__ == "__main__":
    unittest.main()
