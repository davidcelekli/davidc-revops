#!/usr/bin/env python3
"""Second review: a few rows with a direction, meeting types CRMs really write, held vs cancelled, "not won", dates.
Run: python3 -m unittest test_review3 (from this folder)."""

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest

import deal_journeys as m
from test_review import SCRIPT, read_csv, write_csv

OPP = ["opportunity_id", "account_id", "type", "segment", "owner", "amount", "created_date", "close_date", "stage", "status"]
ORDER = ["Scan", "Fit", "Offer", "Papers"]


def run(acts, n=6, opps=None, config=None):
    """n late open deals with the same activities each: [(type, direction, contact)] -> (exit, summary, rows, report)."""
    with tempfile.TemporaryDirectory() as d:
        opps = opps or [[f"P{i}", f"C{i}", "New", "SMB", "Kim", 100, "2026-01-05", "", "Papers", "open"] for i in range(n)]
        rows = [[o[0], s, f"2026-0{j + 1}-06"] for o in opps for j, s in enumerate(ORDER)]
        heads = ["opportunity_id", "account_id", "date", "type", "direction", "contact_id"]
        arows = [[f"P{i}", f"C{i}", f"2026-01-{10 + j}", *a] for i in range(n) for j, a in enumerate(acts(i))]
        roles = [[f"P{i}", "boss", "CFO"] for i in range(n)]
        conf = os.path.join(d, "c.json")
        with open(conf, "w") as fh:
            json.dump({"stage_order": ORDER, "closed_window": "all", **(config or {})}, fh)
        out = os.path.join(d, "out")
        p = subprocess.run([sys.executable, SCRIPT, "--opportunities", write_csv(os.path.join(d, "o.csv"), OPP, opps),
                            "--stage-history", write_csv(os.path.join(d, "h.csv"), ["opportunity_id", "stage", "entered_date"], rows),
                            "--activities", write_csv(os.path.join(d, "a.csv"), heads, arows),
                            "--contact-roles", write_csv(os.path.join(d, "r.csv"), ["opportunity_id", "contact_id", "role"], roles),
                            "--config", conf, "--as-of", "2026-05-20", "--out", out], capture_output=True, text=True)
        if p.returncode:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1]), None, None
        with open(os.path.join(out, "deal_journeys_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
            return 0, s, {r["opportunity_id"]: r for r in read_csv(os.path.join(out, "deal_engagement.csv"))}, fh.read()


TALKS = [("Email", "", "boss"), ("Call", "", "ops"), ("Email", "", "it")]


class FewDirections(unittest.TestCase):
    def test_one_marked_row_changes_nothing(self):
        for way in ("outbound", "inbound"):
            _, s, rows, text = run(lambda i: TALKS + ([("Email", way, "boss")] if i == 0 else []))
            self.assertEqual(s["single_threading"]["single_threaded"], 0, way)
            self.assertEqual(rows["P3"]["contacts_engaged"], "3")
            self.assertIn("1 of 19 emails and calls say inbound or outbound", text)

    def test_an_export_that_only_says_outbound_shows_no_reply(self):
        _, s, rows, _ = run(lambda i: [(t, "outbound", c) for t, _w, c in TALKS])
        self.assertEqual((s["single_threading"]["single_threaded"], rows["P0"]["contacts_engaged"]), (0, ""))
        self.assertEqual(len(s["engagement"]["not_assessed_deals"]["single-threaded"]), 6)      # a missing reply proves nothing

    def test_a_marked_file_still_tells_engaged_from_touched(self):
        _, s, rows, _ = run(lambda i: [("Email", "outbound", "boss"), ("Email", "inbound", "ops"), ("Call", "outbound", "it")])
        self.assertEqual((s["single_threading"]["single_threaded"], rows["P0"]["contacts_engaged"]), (6, "1"))
        self.assertNotIn("Not assessed, ", "".join(s["engagement"]["not_assessed_deals"]))
        self.assertEqual(s["engagement"]["not_assessed_deals"], {"contacts engaged": [], "single-threaded": []})

    def test_the_deals_with_no_direction_are_named(self):
        full = [("Email", "inbound", "boss"), ("Email", "inbound", "ops"), ("Call", "outbound", "it")]
        _, s, rows, text = run(lambda i: TALKS if i == 4 else full)
        self.assertEqual((s["single_threading"]["late_open"], s["single_threading"]["single_threaded"]), (5, 0))
        self.assertEqual(s["engagement"]["not_assessed_deals"], {"contacts engaged": ["P4"], "single-threaded": ["P4"]})
        self.assertEqual((rows["P4"]["contacts_engaged"], rows["P4"]["single_threaded"], rows["P4"]["contacts_touched"]), ("", "", "3"))
        self.assertIn("Not assessed, single-threaded: 1 deal where", text)

    def test_an_unknown_that_cannot_change_the_answer_is_judged(self):
        full = [("Email", "inbound", "boss"), ("Email", "inbound", "ops"), ("Call", "outbound", "it")]
        _, s, rows, _ = run(lambda i: full + [("Email", "", "new")] if i == 4 else full)
        self.assertEqual((rows["P4"]["contacts_engaged"], rows["P4"]["engagement_unknown_contacts"]), ("2", "1"))
        self.assertEqual(s["engagement"]["not_assessed_deals"]["single-threaded"], [])


class Meetings(unittest.TestCase):
    def engaged(self, kind, way=""):
        a = {"type": kind, "direction": way, "contact": "boss", "date": dt.date(2026, 1, 9)}
        return m.is_engagement(a, m.comm_kind(kind, m.DEFAULTS), True)

    def test_meetings_that_took_place(self):
        for t in ("Event", "Google Meet", "Video Call", "Teams call", "Teams", "Webex", "Calendar", "Zoom", "Onsite visit",
                  "Meeting - Invited & attended", "Meeting: rescheduled, held", "Event - completed"):
            self.assertTrue(self.engaged(t), t)

    def test_and_those_that_did_not(self):
        for t in ("Meeting - invited", "Meeting cancelled", "Event cancelled", "Meeting - not attended", "Demo: didn't attend",
                  "Event registration", "Teams chat", "Email", "Call", "Task", "Meeting - no show", "Calendar invite"):
            self.assertFalse(self.engaged(t), t)

    def test_directions(self):
        for v, want in (("INCOMING_EMAIL", "inbound"), ("Received", "inbound"), ("In", "inbound"), ("Sent", "outbound"),
                        ("Internal", None), ("In person", None), ("", None)):
            self.assertEqual(m.direction(v), want, v)


class Outcomes(unittest.TestCase):
    def test_not_won_is_lost(self):
        for s in ("Closed - Not Won", "closednotwon", "Unwon", "Not won"):
            self.assertEqual(m.norm_status("", s, m.DEFAULTS)[0], "lost", s)
        for s in ("Closed Won", "closedwon"):
            self.assertEqual(m.norm_status("", s, m.DEFAULTS)[0], "won", s)


class Dates(unittest.TestCase):
    def opps(self, *created):
        return [[f"P{i}", f"C{i}", "New", "SMB", "Kim", 100, c, "", "Papers", "open"] for i, c in enumerate(created)]

    def test_three_against_one_reads_the_majority_and_lists_the_other(self):
        code, s, rows, text = run(lambda i: TALKS, opps=self.opps("25/01/2026", "26/01/2026", "27/01/2026", "01/28/2026", "03/04/2026"),
                                  n=5)
        self.assertEqual(code, 0)
        self.assertEqual(rows["P4"]["created_date"], "2026-04-03")
        self.assertIn("01/28/2026 (created, row 5)", text)

    def test_undecided_stops_and_the_setting_settles_it(self):
        o = self.opps("25/01/2026", "01/28/2026", "03/04/2026")
        code, s, _, _ = run(lambda i: TALKS, opps=o, n=3)
        self.assertEqual(code, 1)
        self.assertIn('"date_order"', s["error"])
        o += self.opps(*["2026-01-05"] * 20)[3:]
        code, _, rows, _ = run(lambda i: TALKS, opps=o, n=3, config={"date_order": "dmy"})
        self.assertEqual((code, rows["P2"]["created_date"]), (0, "2026-04-03"))

    def test_times_and_short_years(self):
        self.assertEqual(m.parse_moment("3/2/2026 9:30 PM"), (dt.date(2026, 3, 2), 77400))
        self.assertEqual(m.parse_date("3/2/26"), dt.date(2026, 3, 2))
        self.assertIsNone(m.parse_date("3/2/2026 14:30 PM"))


if __name__ == "__main__":
    unittest.main()
