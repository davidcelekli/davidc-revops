#!/usr/bin/env python3
"""Third review: a few inbound rows don't turn every other contact into one who never answered, meetings under other
names count, a file that can't tell its date order follows the others, and an optional file never stops the run.
Run: python3 -m unittest test_review5 (from this folder)."""

import unittest

import deal_journeys as m
from test_review3 import run

OUT = [("Email", "outbound", c) for c in ("boss", "ops", "it")] * 5


class FewReplies(unittest.TestCase):
    def test_one_inbound_row_changes_nothing(self):
        got = []
        for way in ("outbound", "inbound"):
            _, s, rows, text = run(lambda i: OUT[:-1] + [("Email", way if i == 0 else "outbound", "it")], n=10)
            got.append((s["single_threading"]["single_threaded"], rows["P3"]["contacts_engaged"], rows["P3"]["single_threaded"]))
            self.assertIn("P3", s["engagement"]["not_assessed_deals"]["single-threaded"])
            self.assertEqual(s["engagement"]["direction"]["mode"], "too few replies")
            self.assertIn("Not assessed, single-threaded: ", text)
        self.assertEqual(got[0], got[1])
        self.assertEqual(got[0], (0, "", ""))

    def test_one_contact_in_all_is_single_threaded_whatever_the_replies(self):
        _, s, _, _ = run(lambda i: [("Email", "outbound", "ops")] * 6, n=10)
        self.assertEqual((s["single_threading"]["single_threaded"], s["engagement"]["not_assessed_deals"]["single-threaded"]), (10, []))

    def test_real_replies_are_used(self):
        _, s, rows, _ = run(lambda i: OUT[:-1] + [("Email", "inbound", "ops")], n=10)       # 10 of 150 is 7%
        self.assertEqual((s["engagement"]["direction"]["used"], rows["P3"]["contacts_engaged"], rows["P3"]["single_threaded"]),
                         (True, "1", "yes"))

    def test_meetings_still_count_when_replies_are_scarce(self):
        _, s, rows, _ = run(lambda i: OUT + [("Meeting", "", "boss"), ("Meeting", "", "ops")], n=10)
        self.assertEqual((s["single_threading"]["single_threaded"], s["engagement"]["not_assessed_deals"]["single-threaded"]), (0, []))


class NotAFinding(unittest.TestCase):
    def test_the_sentence_reads_for_each_way_of_counting(self):
        say = lambda bases, early="no clear difference": m.exposure_text(  # noqa: E731
            {"label": "communications", "bases": bases, "early_window": early}, 30)
        self.assertTrue(say(["per week"]).startswith("Not a finding: win rates by communications differ when counted per "
                                                     "week the deal was open, but not in its first 30 days."))
        self.assertIn("differ when counted over the deal's full life, but not", say(["full life"]))
        self.assertIn("counted over the deal's full life and per week the deal was open, but not", say(["full life", "per week"]))
        self.assertIn("on an equal window the gap disappears", say(["per week"]))

    def test_too_few_early_deals_is_not_called_a_gap_that_disappears(self):
        text = m.exposure_text({"label": "touchpoints", "bases": ["per week"], "early_window": "small sample"}, 30)
        self.assertNotIn("disappears", text)
        self.assertIn("too few deals to compare on their first 30 days", text)


class EarlyDecisionMaker(unittest.TestCase):
    """The rate is over every deal that reached stage 2; leaving out the ones a reply could change would bias it."""
    def test_no_rate_when_a_reply_could_change_many_deals(self):
        for way in ("outbound", "inbound"):
            _, s, _, text = run(lambda i: OUT[:-1] + [("Email", way if i == 0 else "outbound", "boss")]
                                + ([("Meeting", "", "boss")] if i == 1 else []), n=10)
            st = s["single_threading"]
            self.assertIsNone(st["early_dm_rate"], way)
            self.assertGreaterEqual(st["early_dm_not_assessed"], 8)
            self.assertIn("Early decision-maker rate: not assessed", text)
            self.assertNotIn("A decision-maker was engaged by the end of stage 2 on", text)

    def test_one_open_deal_in_many_is_left_out_and_counted(self):
        full = [("Email", "inbound", "boss"), ("Email", "inbound", "ops"), ("Call", "outbound", "it")]
        _, s, _, text = run(lambda i: [("Email", "", "boss")] if i == 4 else full, n=30)
        st = s["single_threading"]
        self.assertEqual((st["early_dm_rate"], st["early_dm_n"], st["early_dm_not_assessed"]), (1.0, 29, 1))
        self.assertIn("1 more deal is left out", text)

    def test_real_replies_give_a_rate(self):
        _, s, _, _ = run(lambda i: [("Email", "inbound" if i % 2 else "outbound", "boss"), ("Email", "inbound", "ops")], n=10)
        st = s["single_threading"]
        self.assertEqual((st["early_dm_rate"], st["early_dm_n"], st["early_dm_not_assessed"]), (0.5, 10, 0))


class ContactsAndWinRate(unittest.TestCase):
    """Won against lost by contacts engaged: the same bias when the deals a reply could change are left out."""
    OPPS = [[f"P{i}", f"C{i}", "New", "SMB", "Kim", 100, "2026-01-05", "2026-04-20", "Papers", "won" if i % 2 else "lost"]
            for i in range(80)]

    def compare(self, acts):
        _, s, _, text = run(acts, n=80, opps=self.OPPS)
        return {v["verdict"] for v in s["engagement"]["verdicts"] if v["variable"] == "contacts_engaged"}, \
            [x for x in s["engagement"]["medians"] if x["variable"] == "contacts_engaged"], text

    def test_not_compared_when_many_are_open(self):
        verdicts, medians, text = self.compare(lambda i: [("Meeting", "", "boss"), ("Email", "outbound", "ops")]
                                               if i % 4 else [("Meeting", "", "boss")])
        self.assertEqual(verdicts, {"not assessed"})
        self.assertTrue(all(x["won_median"] is None and x["lost_median"] is None for x in medians))
        self.assertIn("Contacts engaged against win rate: not assessed", text)

    def test_compared_when_replies_are_there(self):
        verdicts, medians, text = self.compare(lambda i: [("Email", "inbound", "boss"), ("Email", "outbound", "ops")])
        self.assertNotIn("not assessed", verdicts)
        self.assertEqual(medians[0]["won_median"], 1)
        self.assertNotIn("Contacts engaged against win rate: not assessed", text)


class MeetingNames(unittest.TestCase):
    FULL = [("Email", "inbound", "boss"), ("Email", "inbound", "ops"), ("Call", "outbound", "it")]

    def engaged(self, kind):
        acts = [(kind, "", c) for c in ("boss", "ops", "it")]
        _, s, rows, text = run(lambda i: acts if i == 4 else self.FULL)
        return rows["P4"], s, text

    def test_held_meetings_under_other_names(self):
        for kind in ("Workshop", "QBR", "Sync", "Weekly sync", "Discovery", "Presentation", "Web conference", "Lunch", "Besprechung",
                     "Reunión", "Check-in", "1:1", "Business review", "Kick-off"):
            r, s, _ = self.engaged(kind)
            self.assertEqual((r["contacts_engaged"], r["single_threaded"]), ("3", "no"), kind)
            self.assertEqual(s["engagement"]["types_not_read"], {})

    def test_a_type_nobody_knows_is_listed_and_not_assessed(self):
        r, s, text = self.engaged("Stammtisch")
        self.assertEqual((r["contacts_engaged"], r["single_threaded"]), ("", ""))
        self.assertEqual(s["engagement"]["types_not_read"], {"Stammtisch": 3})
        self.assertEqual(s["engagement"]["not_assessed_deals"]["single-threaded"], ["P4"])
        self.assertIn("Activity types not read as an email, call or meeting: Stammtisch (3)", text)

    def test_what_is_no_meeting_stays_out(self):
        for kind in ("Note", "Task", "Website visit", "CRM sync", "Presentation sent", "Form submitted", "Webinar registration",
                     "Workshop cancelled", "Event registration"):
            r, s, _ = self.engaged(kind)
            self.assertEqual((r["contacts_engaged"], r["engagement_unknown_contacts"]), ("0", "0"), kind)
            self.assertEqual(s["engagement"]["types_not_read"], {}, kind)

    def test_a_message_we_sent_is_a_touch(self):
        acts = [("LinkedIn message", "outbound", c) for c in ("boss", "ops")]
        _, s, rows, _ = run(lambda i: acts if i == 4 else self.FULL)
        self.assertEqual((rows["P4"]["contacts_engaged"], rows["P4"]["engagement_unknown_contacts"]), ("0", "0"))


class Dates(unittest.TestCase):
    def go(self, opened, acts, config=None):
        """Deals opened on `opened`, with activities on the dates `acts`; stage history in ISO."""
        import json, os, subprocess, sys, tempfile
        from test_review import SCRIPT, write_csv
        from test_review3 import OPP, ORDER
        with tempfile.TemporaryDirectory() as d:
            opps = [[f"P{i}", f"C{i}", "New", "SMB", "Kim", 100, x, "", "Papers", "open"] for i, x in enumerate(opened)]
            hist = [[f"P{i}", s, f"2026-0{j + 1}-28"] for i in range(len(opened)) for j, s in enumerate(ORDER)]
            heads = ["opportunity_id", "account_id", "date", "type", "direction", "contact_id"]
            rows = [[f"P{i % len(opened)}", "", x, "Meeting", "", "boss"] for i, x in enumerate(acts)]
            conf = os.path.join(d, "c.json")
            with open(conf, "w") as fh:
                json.dump({"stage_order": ORDER, "closed_window": "all", **(config or {})}, fh)
            out = os.path.join(d, "out")
            p = subprocess.run([sys.executable, SCRIPT, "--opportunities", write_csv(os.path.join(d, "o.csv"), OPP, opps),
                                "--stage-history", write_csv(os.path.join(d, "h.csv"), ["opportunity_id", "stage", "entered_date"], hist),
                                "--activities", write_csv(os.path.join(d, "a.csv"), heads, rows), "--config", conf,
                                "--as-of", "2026-05-20", "--out", out], capture_output=True, text=True)
            if p.returncode:
                return p.returncode, json.loads(p.stdout.strip().splitlines()[-1]), ""
            with open(os.path.join(out, "deal_journeys_summary.json"), encoding="utf-8") as fh:
                s = json.load(fh)
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                return 0, s, fh.read()

    MIXED = ["25/02/2026", "02/25/2026", "03/04/2026", "04/03/2026"]

    def test_mixed_activities_are_set_aside(self):
        code, s, text = self.go(["2026-01-05"] * 4, self.MIXED)
        self.assertEqual(code, 0, s)
        self.assertIsNone(s["single_threading"])
        self.assertTrue(any("activities' dates can't be read" in x for x in s["not_assessed"]), s["not_assessed"])
        self.assertIn("the activities file is set aside", text)

    def test_mixed_opportunities_stop_the_run(self):
        code, s, _ = self.go(self.MIXED, ["2026-04-01"])
        self.assertEqual(code, 1)
        self.assertIn('"date_order"', s["error"])

    def test_a_file_that_cannot_tell_follows_the_others(self):
        code, s, text = self.go(["25/01/2026", "26/01/2026"], ["03/02/2026", "04/02/2026"])
        c = next(c for c in s["data_checks"]["date_check"] if c["file"] == "activities")
        self.assertEqual((c["order"], c["basis"], c["from_files"], c["dates_affected"]), ("dmy", "other files", ["opportunities"], 2))
        self.assertIn("read day first, as in opportunities", text)

    def test_an_assumed_order_is_said_and_counted(self):
        code, s, text = self.go(["2026-01-05", "2026-01-06"], ["03/02/2026", "04/02/2026"])
        self.assertIn("2 dates with two readings (such as 03/04/2026), in 2 of 2 rows, were assumed to be month first", text)

    def test_a_set_order_that_does_not_fit(self):
        code, s, text = self.go(["2026-01-05"] * 3, ["25/02/2026", "26/02/2026", "03/04/2026"], {"date_order": "mdy"})
        self.assertEqual(code, 0, s)
        self.assertIsNone(s["single_threading"])
        self.assertIn("2 dates are impossible in that order, more than 5% of date, so what rests on it is not assessed", text)
        code, s, _ = self.go(["25/01/2026", "26/01/2026", "03/04/2026"], ["2026-04-01"], {"date_order": "mdy"})
        self.assertEqual(code, 1)
        self.assertIn("not assessed: opportunities", s["error"])

    def test_a_set_order_that_misses_one_date_in_twenty(self):
        code, s, text = self.go(["2026-01-05"] * 3, ["02/25/2026"] * 19 + ["25/02/2026"], {"date_order": "mdy"})
        self.assertEqual(code, 0, s)
        self.assertIsNotNone(s["single_threading"])
        self.assertIn("25/02/2026 (date, row 21)", text)

    def test_the_majority_decides_a_small_file(self):
        code, s, _ = self.go(["2026-01-05"] * 3, ["25/02/2026", "26/02/2026", "02/25/2026", "03/02/2026"])
        c = s["data_checks"]["date_check"][0]
        self.assertEqual((code, c["order"], c["basis"], len(c["unread"])), (0, "dmy", "majority", 1))


if __name__ == "__main__":
    unittest.main()
