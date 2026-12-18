#!/usr/bin/env python3
"""Account timelines: lanes, milestones (first touch, first reply, deal opened, won or lost, expansions,
renewals), usage weeks, the as-of cut, the drawn SVG, and the CLI flags.
Run: python3 -m unittest test_timeline.py (from this folder)."""

import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "deal_journeys.py")
sys.path.insert(0, HERE)
import timeline as tl  # noqa: E402

D = dt.date
COMM = {"email": ["email"], "call": ["call", "phone"], "meeting": ["meeting", "demo"]}
AS_OF = D(2026, 12, 1)


def deal(id_, acct, type_, created, close=None, status="open", owner="R1"):
    return {"id": id_, "account": acct, "type": type_, "created": created, "close": close, "status": status,
            "owner": owner}


def act(acct, day, type_, direction, oid="", contact="K1"):
    return {"account": acct, "opportunity_id": oid, "date": day, "type": type_, "direction": direction,
            "contact": contact}


class Lanes(unittest.TestCase):
    def test_activity_types_land_in_their_lane(self):
        cases = {"Email": "Email", "Outbound call": "Phone", "Phone": "Phone", "Demo": "Meeting",
                 "Webinar": "Event", "Trade show": "Event", "Note": "Note", "Product login": "Product usage",
                 "Trial signup": "Product usage", "LinkedIn message": "Other", "": "Other"}
        for t, lane in cases.items():
            with self.subTest(type=t):
                self.assertEqual(tl.lane_of(t, COMM), lane)

    def test_deal_kind(self):
        self.assertEqual(tl.deal_kind("Renewal"), "renewal")
        self.assertEqual(tl.deal_kind("Upsell"), "expansion")
        self.assertEqual(tl.deal_kind("Cross-sell"), "expansion")
        self.assertEqual(tl.deal_kind("Expansion"), "expansion")
        self.assertEqual(tl.deal_kind("New business"), "new business")
        self.assertEqual(tl.deal_kind(""), "new business")


class Milestones(unittest.TestCase):
    def build(self, deals, acts, hist=None, usage=()):
        return tl.build(deals, hist or {}, acts, list(usage), AS_OF, COMM)

    def kinds(self, ms):
        return [(k, d) for k, d, _ in ms]

    def test_whole_journey(self):
        deals = [deal("N1", "A", "New business", D(2025, 2, 1), D(2025, 4, 1), "won"),
                 deal("E1", "A", "Expansion", D(2025, 8, 1), D(2025, 9, 1), "won"),
                 deal("R1", "A", "Renewal", D(2026, 3, 1), D(2026, 4, 1), "won"),
                 deal("R2", "A", "Renewal", D(2026, 10, 1), None, "open")]
        acts = [act("A", D(2025, 1, 2), "Email", "outbound"), act("A", D(2025, 1, 5), "Call", "outbound"),
                act("A", D(2025, 1, 9), "Email", "inbound"), act("A", D(2025, 1, 20), "Email", "inbound")]
        _, ms = self.build(deals, acts)
        self.assertEqual(self.kinds(ms["A"]), [
            ("first_touch", D(2025, 1, 2)), ("first_reply", D(2025, 1, 9)), ("deal_created", D(2025, 2, 1)),
            ("closed_won", D(2025, 4, 1)), ("expansion", D(2025, 9, 1)), ("renewal", D(2026, 4, 1))])

    def test_no_reply_when_the_first_touch_was_inbound(self):
        acts = [act("B", D(2025, 1, 2), "Email", "inbound"), act("B", D(2025, 1, 3), "Email", "outbound"),
                act("B", D(2025, 1, 4), "Email", "inbound")]
        _, ms = self.build([], acts)
        self.assertEqual([k for k, _, _ in ms["B"]], ["first_touch"])

    def test_no_reply_without_an_inbound_touch(self):
        acts = [act("B", D(2025, 1, 2), "Email", "outbound"), act("B", D(2025, 1, 3), "Call", "outbound")]
        _, ms = self.build([], acts)
        self.assertEqual([k for k, _, _ in ms["B"]], ["first_touch"])

    def test_deal_updates_and_usage_are_not_touches_for_first_touch(self):
        deals = [deal("N1", "C", "New business", D(2025, 2, 1))]
        usage = [{"account": "C", "date": D(2025, 1, 6), "lane": "Product usage", "direction": "", "count": 4,
                  "subject": "4 usage events", "person": "", "opportunity_id": ""}]
        touches, ms = self.build(deals, [act("C", D(2025, 3, 1), "Email", "outbound")], usage=usage)
        self.assertEqual(self.kinds(ms["C"])[0], ("deal_created", D(2025, 2, 1)))
        self.assertIn(("first_touch", D(2025, 3, 1)), self.kinds(ms["C"]))
        self.assertEqual({t["lane"] for t in touches}, {"Product usage", "Deal update", "Email"})

    def test_lost_lead_deal_then_a_later_win(self):
        deals = [deal("N1", "D", "New business", D(2025, 1, 1), D(2025, 3, 1), "lost"),
                 deal("N2", "D", "New business", D(2025, 6, 1), D(2025, 8, 1), "won")]
        _, ms = self.build(deals, [])
        self.assertEqual(self.kinds(ms["D"]), [("deal_created", D(2025, 1, 1)), ("closed_won", D(2025, 8, 1))])

    def test_lost_only(self):
        deals = [deal("N1", "D", "New business", D(2025, 1, 1), D(2025, 3, 1), "lost")]
        _, ms = self.build(deals, [])
        self.assertEqual(self.kinds(ms["D"]), [("deal_created", D(2025, 1, 1)), ("closed_lost", D(2025, 3, 1))])

    def test_lost_expansions_and_open_renewals_are_not_milestones(self):
        deals = [deal("N1", "E", "New business", D(2025, 1, 1), D(2025, 2, 1), "won"),
                 deal("E1", "E", "Expansion", D(2025, 5, 1), D(2025, 6, 1), "lost"),
                 deal("R1", "E", "Renewal", D(2026, 1, 1), None, "open")]
        _, ms = self.build(deals, [])
        self.assertEqual([k for k, _, _ in ms["E"]], ["deal_created", "closed_won"])

    def test_closes_after_the_as_of_date_are_not_milestones(self):
        deals = [deal("N1", "F", "New business", D(2026, 10, 1), D(2026, 12, 20), "won")]
        touches, ms = self.build(deals, [])
        self.assertEqual([k for k, _, _ in ms["F"]], ["deal_created"])
        self.assertFalse(any("closed" in t["subject"] for t in touches))

    def test_stage_history_becomes_deal_updates(self):
        deals = [deal("N1", "G", "New business", D(2025, 1, 1), D(2025, 3, 1), "won")]
        hist = {"N1": [("Discovery", D(2025, 1, 1)), ("Proposal", D(2025, 2, 1))]}
        touches, _ = self.build(deals, [], hist)
        subjects = [t["subject"] for t in touches if t["lane"] == "Deal update"]
        self.assertEqual(subjects, ["New business N1 opened", "New business N1 moved to Proposal",
                                    "New business N1 closed won"])


class Sentence(unittest.TestCase):
    def ms(self, *rows):
        return {"account": "A", "touchpoints": 3, "by_lane": {"Email": 3},
                "milestones": [{"milestone": k, "label": tl.LABEL[k], "date": d, "opportunity_id": o} for k, d, o in rows],
                "gaps_days": [{"between": "x", "days": n} for n in (2, 267)][:len(rows) - 1]}

    def test_milestones_are_dated_never_chained_gaps(self):
        # found by LLM judges: "deal opened ... first reply 1 days later, closed won 267 days later (O2)" read as one
        # deal's cycle, though the 267 days ran from the first reply to a later deal's win (lindqvarr A00108), and
        # "closed won 23 days later" was counted from the first reply, not the deal's opening (brindlemoor A00120).
        # The head line dates each milestone; each deal's own span is on its own line under it.
        s = tl.sentence(self.ms(("deal_created", "2022-07-19", "O1"), ("first_touch", "2022-07-21", "O1"),
                                ("closed_won", "2023-04-15", "O2")))
        self.assertIn("deal opened 2022-07-19 (O1), first touch 2022-07-21, closed won 2023-04-15 (O2)", s)
        self.assertNotIn("days later", s)

    def test_one_deal_reads_without_ids(self):
        s = tl.sentence(self.ms(("deal_created", "2022-07-19", "O1"), ("closed_won", "2022-07-21", "O1")))
        self.assertNotIn("(O1)", s)


class Usage(unittest.TestCase):
    def test_rows_sum_per_account_and_week(self):
        rows = [{"account": "A", "date": D(2026, 3, 2), "event": "Login", "count": 3},
                {"account": "A", "date": D(2026, 3, 4), "event": "Login", "count": 2},
                {"account": "A", "date": D(2026, 3, 8), "event": "Report", "count": None},
                {"account": "A", "date": D(2026, 3, 9), "event": "Login", "count": 1},
                {"account": "", "date": D(2026, 3, 9), "event": "Login", "count": 1},
                {"account": "A", "date": None, "event": "Login", "count": 1},
                {"account": "A", "date": D(2027, 1, 1), "event": "Login", "count": 1}]
        weeks, dropped = tl.usage_weeks(rows, AS_OF)
        self.assertEqual([(w["date"], w["count"]) for w in weeks], [(D(2026, 3, 2), 6), (D(2026, 3, 9), 1)])
        self.assertIn("Login", weeks[0]["subject"])
        self.assertEqual(sum(dropped.values()), 3)


class Svg(unittest.TestCase):
    def test_svg_is_valid_and_every_mark_has_a_title(self):
        deals = [deal("N1", "A&B <Co>", "New business", D(2025, 2, 1), D(2025, 4, 1), "won"),
                 deal("E1", "A&B <Co>", "Expansion", D(2025, 8, 1), D(2025, 9, 1), "won")]
        acts = [act("A&B <Co>", D(2025, 1, 2), "Email", "outbound"), act("A&B <Co>", D(2025, 1, 9), "Email", "inbound")]
        touches, ms = tl.build(deals, {}, acts, [], AS_OF, COMM)
        svg = tl.render_svg("A&B <Co>", touches, ms["A&B <Co>"], AS_OF)
        root = ET.fromstring(svg)
        ns = "{http://www.w3.org/2000/svg}"
        marks = root.findall(f".//{ns}circle") + [r for r in root.findall(f".//{ns}rect") if r.find(f"{ns}title") is not None]
        # one titled mark per touch (bands, milestone lines and the legend carry titles of their own, not dated ones)
        dated = [m for m in marks if re.match(r"\d{4}-\d{2}-\d{2} · ", m.find(f"{ns}title").text or "")]
        self.assertEqual(len(dated), len(touches))
        texts = " ".join(t.text or "" for t in root.iter(f"{ns}text"))
        for label in ("First touch", "First reply", "Deal opened", "Closed won", "Expansion"):
            self.assertIn(label, texts)
        self.assertIn("A&B <Co>", root.find(f"{ns}title").text)

    def test_crowded_labels_get_more_rows_not_overlap(self):
        day = D(2025, 1, 1)
        ms = [(k, day + dt.timedelta(days=i), "") for i, k in enumerate(tl.KINDS)]
        touches = [{"account": "A", "date": day, "lane": "Email", "direction": "outbound", "subject": "", "person": "",
                    "opportunity_id": ""}, {"account": "A", "date": D(2026, 6, 1), "lane": "Email",
                                            "direction": "inbound", "subject": "", "person": "", "opportunity_id": ""}]
        root = ET.fromstring(tl.render_svg("A", touches, ms, AS_OF))
        ns = "{http://www.w3.org/2000/svg}"
        ys = {t.get("y") for t in root.iter(f"{ns}text") if t.get("font-weight") == "600" and t.text
              and any(t.text.startswith(tl.LABEL[k]) for k in tl.KINDS)}
        self.assertGreaterEqual(len(ys), 4)

    def test_safe_file_names(self):
        self.assertEqual(tl.safe_name("../../etc/passwd"), "etc-passwd")
        self.assertEqual(tl.safe_name("Acme, Inc."), "Acme-Inc")
        self.assertEqual(tl.safe_name("///"), "account")


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)
    return path


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.opps = write(os.path.join(d, "o.csv"), ["opportunity_id", "account_id", "type", "created_date",
                                                     "close_date", "stage", "status"],
                          [["N1", "ACME", "New business", "2025-02-01", "2025-04-01", "Closed won", "won"],
                           ["R1", "ACME", "Renewal", "2026-03-01", "2026-04-01", "Closed won", "won"],
                           ["N2", "BETA", "New business", "2026-01-01", "", "Proposal", "open"]])
        self.acts = write(os.path.join(d, "a.csv"), ["opportunity_id", "account_id", "date", "type", "direction",
                                                     "contact_id"],
                          [["", "ACME", "2025-01-02", "Email", "Outbound", "K1"],
                           ["", "ACME", "2025-01-06", "Email", "Inbound", "K1"],
                           ["N1", "ACME", "2025-03-01", "Meeting", "Outbound", "K2"],
                           ["", "ACME", "2025-12-01", "Call", "Inbound", "K1"],   # after the deal: kept on the timeline
                           ["N2", "BETA", "2026-01-05", "Email", "Outbound", "K3"]])
        self.usage = write(os.path.join(d, "u.csv"), ["account_id", "date", "event", "count"],
                           [["ACME", "2025-05-05", "Login", "7"], ["ACME", "2025-05-07", "Report", "3"]])

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *extra):
        out = os.path.join(self.tmp.name, "out")
        p = subprocess.run([sys.executable, SCRIPT, "--opportunities", self.opps, "--activities", self.acts,
                            "--usage", self.usage, "--as-of", "2026-06-01", "--out", out, *extra],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(out, "deal_journeys_summary.json"), encoding="utf-8") as fh:
            return out, json.load(fh)

    def test_files_and_summary(self):
        out, s = self.run_cli()
        t = s["timelines"]
        self.assertEqual(t["usage_rows"], 2)
        self.assertEqual(t["by_lane"]["Product usage"], 1)
        self.assertEqual([r["account"] for r in t["drawn"]], ["ACME", "BETA"])
        self.assertTrue(os.path.isfile(os.path.join(out, "timelines", "ACME.svg")))
        with open(os.path.join(out, "timeline_milestones.csv"), encoding="utf-8") as fh:
            got = [(r["account"], r["milestone"], r["date"]) for r in csv.DictReader(fh)]
        self.assertIn(("ACME", "first_reply", "2025-01-06"), got)
        self.assertIn(("ACME", "renewal", "2026-04-01"), got)
        with open(os.path.join(out, "timeline_touchpoints.csv"), encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertIn("2025-12-01", [r["timestamp"] for r in rows if r["account"] == "ACME" and r["channel"] == "Phone"])
        with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
            rep = fh.read()
        self.assertIn("## Account timelines", rep)
        self.assertIn("timelines/ACME.svg", rep)
        # an account's renewal is counted as a renewal, so the count says it is about new business
        self.assertIn("1 new business won", rep)
        self.assertIn("1 renewal won", rep)
        self.assertNotIn("1 closed won,", rep)

    def test_named_accounts_and_count(self):
        out, s = self.run_cli("--timeline-account", "BETA", "--timeline-account", "NOPE")
        self.assertEqual([r["account"] for r in s["timelines"]["drawn"]], ["BETA"])
        self.assertEqual(s["timelines"]["not_found"], ["NOPE"])
        self.assertEqual(os.listdir(os.path.join(out, "timelines")), ["BETA.svg"])
        _, s = self.run_cli("--timeline-accounts", "0")
        self.assertEqual(s["timelines"]["drawn"], [])

    def test_no_activity_inputs_means_not_assessed(self):
        out = os.path.join(self.tmp.name, "out2")
        p = subprocess.run([sys.executable, SCRIPT, "--opportunities", self.opps, "--out", out],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(out, "deal_journeys_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        self.assertIsNone(s["timelines"])
        self.assertTrue(any("Account timelines" in x for x in s["not_assessed"]))


if __name__ == "__main__":
    unittest.main()
