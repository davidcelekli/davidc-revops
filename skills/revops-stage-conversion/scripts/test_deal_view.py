#!/usr/bin/env python3
"""Journeys per deal as well as per account (timeline_deals.csv, "## Deal journeys", each drawn account's deals,
a Deals lane on the SVG), a <title> on every SVG mark, the stalled table without a type column, verdicts that
follow the small-sample rule, the won-vs-lost path table without rows that show no difference, and the scope
each report section uses.
Run: python3 -m unittest test_deal_view.py (from this folder)."""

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
import deal_journeys as m  # noqa: E402
import timeline as tl  # noqa: E402

D = dt.date
NS = "{http://www.w3.org/2000/svg}"
COMM = {"email": ["email"], "call": ["call", "phone"], "meeting": ["meeting", "demo"]}
AS_OF = D(2026, 6, 1)


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)
    return path


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def deal(id_, acct, type_, created, close=None, status="open", owner="R1"):
    return {"id": id_, "account": acct, "type": type_, "created": created, "close": close, "status": status,
            "owner": owner}


def act(acct, day, type_, direction, oid="", contact="K1"):
    return {"account": acct, "opportunity_id": oid, "date": day, "type": type_, "direction": direction,
            "contact": contact}


# one account whose first new-business deal was lost and a second one won, so the account's milestones run from
# one deal's opening to another deal's win
DEALS = [deal("N1", "ACME", "New business", D(2025, 2, 1), D(2025, 4, 1), "lost"),
         deal("N2", "ACME", "New business", D(2025, 6, 1), D(2025, 9, 1), "won"),
         deal("N3", "BETA", "New business", D(2026, 1, 1)),
         deal("X9", "GAMMA", "Expansion", D(2024, 1, 1), D(2024, 6, 1), "lost")]
ACTS = [act("ACME", D(2025, 1, 2), "Email", "outbound"),
        act("ACME", D(2025, 1, 20), "Email", "outbound", "N1"),
        act("ACME", D(2025, 3, 1), "Meeting", "inbound", "N1"),
        act("ACME", D(2025, 6, 10), "Call", "outbound", "N2"),
        act("ACME", D(2025, 7, 1), "Meeting", "inbound", "N2"),
        act("BETA", D(2026, 1, 5), "Email", "outbound", "N3")]


class DealRows(unittest.TestCase):
    def rows(self):
        touches, _ = tl.build(DEALS, {}, ACTS, [], AS_OF, COMM)
        return {r["opportunity_id"]: r for r in tl.deal_rows(DEALS, touches, AS_OF)}

    def test_one_row_per_deal_with_its_own_cycle(self):
        r = self.rows()
        self.assertEqual(list(r), ["N1", "N2", "N3", "X9"])
        self.assertEqual((r["N1"]["outcome"], r["N1"]["created"], r["N1"]["closed"], r["N1"]["days_created_to_close"]),
                         ("lost", "2025-02-01", "2025-04-01", 59))
        self.assertEqual((r["N2"]["outcome"], r["N2"]["days_created_to_close"]), ("won", 92))
        self.assertEqual((r["N3"]["outcome"], r["N3"]["closed"], r["N3"]["days_created_to_close"]), ("open", "", None))

    def test_first_touch_and_touchpoints_are_the_deals_own(self):
        r = self.rows()
        # the account's unlinked first email (2025-01-02) belongs to no deal; deal updates are not touchpoints
        self.assertEqual((r["N1"]["first_touch"], r["N1"]["days_first_touch_to_close"], r["N1"]["touchpoints"]),
                         ("2025-01-20", 71, 2))
        self.assertEqual((r["N2"]["first_touch"], r["N2"]["days_first_touch_to_close"], r["N2"]["touchpoints"]),
                         ("2025-06-10", 83, 2))
        self.assertEqual((r["N3"]["first_touch"], r["N3"]["days_first_touch_to_close"]), ("2026-01-05", None))
        self.assertEqual((r["X9"]["first_touch"], r["X9"]["touchpoints"]), ("", 0))

    def test_deal_summary_medians_by_type_and_outcome(self):
        rows = list(self.rows().values()) + [
            {"type": "New business", "outcome": "won", "days_created_to_close": 30, "days_first_touch_to_close": None,
             "created": "2025-01-01"}]
        got = {(g["type"], g["outcome"]): g for g in m.deal_summary(rows, AS_OF)}
        self.assertEqual((got[("New business", "won")]["deals"], got[("New business", "won")]["median_days"]), (2, 61))
        self.assertEqual(got[("New business", "won")]["first_touch_n"], 1)
        self.assertEqual(got[("New business", "won")]["median_first_touch_days"], 83)
        self.assertEqual(got[("New business", "open")]["median_open_days"], (AS_OF - D(2026, 1, 1)).days)


class Svg(unittest.TestCase):
    def svg(self):
        touches, ms = tl.build(DEALS, {}, ACTS, [], AS_OF, COMM)
        drows = [r for r in tl.deal_rows(DEALS, touches, AS_OF) if r["account"] == "ACME"]
        acme = [t for t in touches if t["account"] == "ACME"]
        return ET.fromstring(tl.render_svg("ACME", acme, ms["ACME"], AS_OF, deals=drows)), ms["ACME"]

    def test_every_mark_has_a_title(self):
        root, ms = self.svg()
        background = root.find(f"{NS}rect")
        marks = root.findall(f".//{NS}circle") + [r for r in root.findall(f".//{NS}rect") if r is not background]
        marks += [ln for ln in root.findall(f".//{NS}line") if "milestone" in (ln.get("class") or "")]
        self.assertTrue(marks)
        self.assertEqual([mk.tag for mk in marks if mk.find(f"{NS}title") is None], [])

    def test_milestone_lines_name_label_date_and_deal(self):
        root, ms = self.svg()
        lines = [ln for ln in root.findall(f".//{NS}line") if "milestone" in (ln.get("class") or "")]
        self.assertEqual(len(lines), len(ms))
        titles = [ln.find(f"{NS}title").text for ln in lines]
        won = next(t for t in titles if t.startswith("Closed won"))
        self.assertIn("2025-09-01", won)
        self.assertIn("N2", won)
        self.assertIn("N1", next(t for t in titles if t.startswith("Deal opened")))

    def band_titles(self, with_deals):
        touches, ms = tl.build(DEALS, {}, ACTS, [], AS_OF, COMM)
        drows = [r for r in tl.deal_rows(DEALS, touches, AS_OF) if r["account"] == "ACME"] if with_deals else None
        root = ET.fromstring(tl.render_svg("ACME", [t for t in touches if t["account"] == "ACME"], ms["ACME"], AS_OF,
                                           deals=drows))
        background = root.find(f"{NS}rect")
        return {t.split(":")[0]: t for t in (r.find(f"{NS}title").text for r in root.findall(f".//{NS}rect")
                                             if r is not background and "deal" not in (r.get("class") or "").split())
                if t.split(":")[0] in ("Before the deal", "Open deal", "Customer")}

    def test_band_titles_state_real_spans_of_one_deal(self):
        b = self.band_titles(with_deals=True)
        self.assertEqual(b["Before the deal"], "Before the deal: 2025-01-02 to 2025-02-01")
        # the open-deal band is N1's own life, not N1's opening to N2's win
        self.assertEqual(b["Open deal"], "Open deal: N1, 2025-02-01 to 2025-04-01")
        self.assertEqual(b["Customer"], "Customer: from 2025-09-01 (N2 won) to the as-of date 2026-06-01")

    def test_without_deal_rows_a_band_over_two_deals_says_so(self):
        b = self.band_titles(with_deals=False)
        self.assertIn("N1", b["Open deal"])
        self.assertIn("N2", b["Open deal"])
        self.assertIn("two different deals", b["Open deal"])

    def test_a_bar_per_deal_on_a_deals_lane(self):
        root, _ = self.svg()
        bars = [r for r in root.findall(f".//{NS}rect") if "deal" in (r.get("class") or "").split()]
        self.assertEqual(len(bars), 2)
        tips = sorted(b.find(f"{NS}title").text for b in bars)
        self.assertIn("N1", tips[0])
        self.assertIn("closed lost", tips[0])
        self.assertIn("59 days", tips[0])
        self.assertIn("N2", tips[1])
        texts = [t.text for t in root.iter(f"{NS}text")]
        self.assertIn("Deals", texts)
        self.assertIn("N1", texts)
        self.assertIn("N2", texts)


class Gaps(unittest.TestCase):
    def test_a_gap_between_two_deals_names_both(self):
        _, ms = tl.build(DEALS, {}, ACTS, [], AS_OF, COMM)
        got = dict(tl.gaps(ms["ACME"]))
        self.assertIn("First reply to closed won (N1 to N2)", got)
        self.assertIn("First touch to deal opened", got)   # the first touch carries no deal: nothing to name

    def test_the_svg_subtitle_names_them_too(self):
        root, _ = Svg.svg(self)
        sub = " ".join(t.text or "" for t in root.iter(f"{NS}text") if t.get("fill") == "#555")
        self.assertIn("(N1 to N2)", sub)


class PathRows(unittest.TestCase):
    def test_rows_that_read_as_no_difference_are_left_out(self):
        rows = [{"transition": "A -> B", "difference": 0.0}, {"transition": "B -> C", "difference": -0.003},
                {"transition": "C -> D", "difference": 0.08}, {"transition": "D -> E", "difference": None}]
        shown, dropped = m.path_rows_shown(rows)
        self.assertEqual([r["transition"] for r in shown], ["C -> D"])
        self.assertEqual(dropped, 3)


class Verdicts(unittest.TestCase):
    def rec(self, won, contacts):
        return {"outcome": "won" if won else "lost", "in_early_window": True, "window_contacts_engaged": contacts,
                "contacts_engaged": contacts, "window_communications": None, "communications": None,
                "window_meetings": None, "meetings": None, "window_touchpoints": None, "touchpoints": None,
                "communications_per_week": None, "touchpoints_per_week": None}

    def test_a_band_with_enough_deals_is_never_called_small_sample(self):
        # 98 deals with one contact, 5 with four: the variable can't be judged, but the big band is not "small"
        recs = [self.rec(i % 3 == 0, 1) for i in range(98)] + [self.rec(True, 4) for _ in range(5)]
        res = m.engagement_vs_outcome(recs, m.DEFAULTS)
        rows = {(r["basis"], r["band"]): r for r in res["rows"] if r["variable"] == "contacts_engaged"}
        big, small = rows[("early window", "1")], rows[("early window", "4+")]
        self.assertEqual((big["deals"], big["small_sample"]), (98, False))
        self.assertNotEqual(big["verdict"], "small sample")
        self.assertEqual((small["small_sample"], small["verdict"]), (True, "small sample"))
        for r in res["rows"]:
            self.assertEqual(r["verdict"] == "small sample", r["small_sample"], r)


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def run_dj(self, opps, ohead, hist=None, acts=None, cfg=None, as_of="2026-06-01"):
        d = self.d
        args = ["--opportunities", write(os.path.join(d, "o.csv"), ohead, opps)]
        if hist is not None:
            args += ["--stage-history", write(os.path.join(d, "h.csv"), ["opportunity_id", "stage", "entered_date"],
                                              hist)]
        if acts is not None:
            args += ["--activities", write(os.path.join(d, "a.csv"), ["opportunity_id", "account_id", "date", "type",
                                                                     "direction", "contact_id"], acts)]
        if cfg:
            with open(os.path.join(d, "c.json"), "w") as fh:
                json.dump(cfg, fh)
            args += ["--config", os.path.join(d, "c.json")]
        p = subprocess.run([sys.executable, SCRIPT, *args, "--as-of", as_of, "--out", os.path.join(d, "out")],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(d, "out", "report.md"), encoding="utf-8") as fh:
            return fh.read()

    def out(self, name):
        return os.path.join(self.d, "out", name)

    def journey_files(self):
        opps = [["N1", "ACME", "New business", "2025-02-01", "2025-04-01", "Closed lost", "lost"],
                ["N2", "ACME", "New business", "2025-06-01", "2025-09-01", "Closed won", "won"],
                ["N3", "BETA", "New business", "2026-01-01", "", "Proposal", "open"],
                ["X9", "GAMMA", "Expansion", "2024-01-01", "2024-06-01", "Closed lost", "lost"]]
        acts = [["", "ACME", "2025-01-02", "Email", "Outbound", "K1"],
                ["N1", "ACME", "2025-01-20", "Email", "Outbound", "K1"],
                ["N1", "ACME", "2025-03-01", "Meeting", "Inbound", "K2"],
                ["N2", "ACME", "2025-06-10", "Call", "Outbound", "K2"],
                ["N2", "ACME", "2025-07-01", "Meeting", "Inbound", "K2"],
                ["N3", "BETA", "2026-01-05", "Email", "Outbound", "K3"]]
        head = ["opportunity_id", "account_id", "type", "created_date", "close_date", "stage", "status"]
        return self.run_dj(opps, head, acts=acts)

    def test_timeline_deals_csv(self):
        self.journey_files()
        rows = read_csv(self.out("timeline_deals.csv"))
        for col in ("account", "opportunity_id", "type", "created", "closed", "outcome", "days_created_to_close",
                    "first_touch", "days_first_touch_to_close", "touchpoints"):
            self.assertIn(col, rows[0])
        by = {r["opportunity_id"]: r for r in rows}
        self.assertEqual(set(by), {"N1", "N2", "N3", "X9"})
        self.assertEqual((by["N1"]["outcome"], by["N1"]["days_created_to_close"], by["N1"]["first_touch"]),
                         ("lost", "59", "2025-01-20"))
        self.assertEqual((by["N3"]["closed"], by["N3"]["outcome"]), ("", "open"))
        # the closed window for 2026-06-01 is 2025-04-01..2026-03-31: X9 closed before it
        self.assertEqual((by["X9"]["in_closed_window"], by["N2"]["in_closed_window"]), ("no", "yes"))
        with open(self.out("deal_journeys_summary.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        self.assertIn("timeline_deals.csv", s["timelines"]["files"])
        self.assertEqual(s["timelines"]["deals"], 4)

    def test_deal_journeys_section_and_each_accounts_deals(self):
        rep = self.journey_files()
        self.assertIn("## Deal journeys", rep)
        sec = rep.split("## Deal journeys", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(sec, r"\| New business \| lost \| 1 \| 59 \|")
        self.assertRegex(sec, r"\| New business \| won \| 1 \| 92 \| 83 \(n=1\) \|")
        self.assertNotIn("Expansion", sec)   # X9 closed outside the window: the summary uses the window
        acme = next(ln for ln in rep.splitlines() if ln.startswith("- ACME:"))
        after = rep.split(acme, 1)[1].splitlines()
        self.assertIn("  - N1 (New business): opened 2025-02-01, closed lost 2025-04-01 after 59 days.", after[:3])
        self.assertIn("  - N2 (New business): opened 2025-06-01, closed won 2025-09-01 after 92 days.", after[:3])

    def test_opportunities_only_still_writes_the_deal_file(self):
        opps = [["N1", "ACME", "New business", "2025-02-01", "2025-04-01", "Closed lost", "lost"],
                ["N2", "ACME", "New business", "2025-06-01", "2025-09-01", "Closed won", "won"]]
        head = ["opportunity_id", "account_id", "type", "created_date", "close_date", "stage", "status"]
        rep = self.run_dj(opps, head)
        rows = read_csv(self.out("timeline_deals.csv"))
        self.assertEqual([r["opportunity_id"] for r in rows], ["N1", "N2"])
        self.assertEqual({r["touchpoints"] for r in rows}, {""})   # no activities file: not zero, unknown
        self.assertIn("`timeline_deals.csv`", rep.split("## Deal journeys", 1)[1])

    def test_activities_without_a_deal_id_column_leave_the_link_columns_blank(self):
        # account-only activities can't link a touch to a deal: unknown, not zero
        opps = [["N1", "ACME", "New business", "2025-02-01", "2025-04-01", "Closed lost", "lost"]]
        head = ["opportunity_id", "account_id", "type", "created_date", "close_date", "stage", "status"]
        d = self.d
        acts = write(os.path.join(d, "acc.csv"), ["account_id", "date", "type", "direction", "contact_id"],
                     [["ACME", "2025-02-10", "Email", "Outbound", "K1"]])
        p = subprocess.run([sys.executable, SCRIPT, "--opportunities", write(os.path.join(d, "o.csv"), head, opps),
                            "--activities", acts, "--as-of", "2026-06-01", "--out", os.path.join(d, "out")],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        r = read_csv(self.out("timeline_deals.csv"))[0]
        self.assertEqual((r["touchpoints"], r["first_touch"], r["days_first_touch_to_close"]), ("", "", ""))

    def test_every_section_says_its_scope(self):
        rep = self.journey_files()
        sections = re.split(r"\n## ", rep)[1:]
        for sec in sections:
            title = sec.splitlines()[0]
            if title in ("Findings", "Data"):
                continue
            with self.subTest(section=title):
                self.assertRegex(sec, r"\nScope: ")
        tl_sec = rep.split("## Account timelines", 1)[1]
        self.assertIn("every deal up to the as-of date", tl_sec.split("\n\n", 2)[1])

    def stall_files(self, with_type, stalled=1):
        """Twelve closed deals and one open deal stuck in Demo; no type column unless asked for."""
        order = ["Discovery", "Demo", "Proposal", "Negotiation"]
        opps, hist = [], []
        for i in range(12):
            won, oid = i % 3 == 0, f"O{i:02d}"
            opps.append([oid, "A" + oid] + (["New"] if with_type else []) +
                        ["2026-01-05", "2026-06-20", "Closed Won" if won else "Closed Lost", "won" if won else "lost"])
            hist += [[oid, "Discovery", "2026-01-05"], [oid, "Demo", "2026-02-01"]]
            if won or i % 2:
                hist.append([oid, "Proposal", "2026-03-01"])
            if won or i == 5:
                hist.append([oid, "Negotiation", "2026-04-01"])
        for k in range(2, stalled + 1):
            opps.append([f"OPEN{k}", f"AOPEN{k}"] + (["New"] if with_type else []) + ["2026-01-05", "", "Demo", "open"])
            hist += [[f"OPEN{k}", "Discovery", "2026-01-05"], [f"OPEN{k}", "Demo", "2026-02-01"]]
        opps.append(["OPEN1", "AOPEN"] + (["New"] if with_type else []) + ["2026-01-05", "", "Demo", "open"])
        hist += [["OPEN1", "Discovery", "2026-01-05"], ["OPEN1", "Demo", "2026-02-01"]]
        head = ["opportunity_id", "account_id"] + (["type"] if with_type else []) + \
               ["created_date", "close_date", "stage", "status"]
        return self.run_dj(opps, head, hist=hist, as_of="2026-11-15",
                           cfg={"stage_order": order, "closed_window": "all", "stall_min_visits": 1})

    def test_stalled_table_without_a_type_column(self):
        rep = self.stall_files(with_type=False)
        sec = rep.split("## Stalled open deals", 1)[1].split("\n## ", 1)[0]
        self.assertIn("| Deal | Stage | Days in stage | Days quiet | Why |", sec)
        self.assertNotIn("| Type |", sec)
        dj = rep.split("## Deal journeys", 1)[1].split("\n## ", 1)[0]   # no type column there either
        self.assertIn("| Outcome | Deals |", dj)
        self.assertNotIn("Type", dj)
        self.assertNotIn("(no type)", dj)
        row = next(r for r in read_csv(self.out("stalled_open_deals.csv")) if r["opportunity_id"] == "OPEN1")
        self.assertIn("type", row)   # the CSV keeps its columns
        self.assertTrue(row["reasons"].endswith("(Demo)"), row["reasons"])
        self.assertNotRegex(row["reasons"], r", \)")

    def test_a_cut_stalled_table_says_so(self):
        rep = self.stall_files(with_type=True, stalled=17)
        self.assertEqual(rep.count("| OPEN"), 15)
        self.assertIn("17 of 17 open deals flagged; the 15 largest are below, all are in `stalled_open_deals.csv`.", rep)

    def test_stalled_table_keeps_type_when_there_is_one(self):
        rep = self.stall_files(with_type=True)
        self.assertIn("| Deal | Type | Stage | Days in stage | Days quiet | Why |", rep)

    def test_path_rows_with_no_difference_are_dropped_and_counted(self):
        rep = self.stall_files(with_type=True)
        sec = rep.split("## Won vs lost paths, same early window", 1)[1].split("\n## ", 1)[0]
        n = len(read_csv(self.out("path_diff.csv")))   # the CSV keeps every row
        self.assertGreater(n, 0)
        self.assertNotIn("| Move |", sec)
        self.assertIn(f"{n} moves with no difference between won and lost (under half a percentage point) are left out", sec)

    def test_conversion_verdict_small_sample_only_on_small_rows(self):
        order = ["Discovery", "Demo", "Proposal"]
        opps, hist = [], []
        for i in range(13):   # type A: 10 deals, type B: 3 (A's comparison group is the small one)
            oid, won = f"O{i:02d}", i % 2 == 0
            opps.append([oid, "A" + oid, "A" if i < 10 else "B", "2026-01-05", "2026-06-20",
                         "Closed Won" if won else "Closed Lost", "won" if won else "lost"])
            hist += [[oid, "Discovery", "2026-01-05"], [oid, "Demo", "2026-02-01"]]
            if won:
                hist.append([oid, "Proposal", "2026-03-01"])
        head = ["opportunity_id", "account_id", "type", "created_date", "close_date", "stage", "status"]
        self.run_dj(opps, head, hist=hist, as_of="2026-11-15",
                    cfg={"stage_order": order, "closed_window": "all", "small_sample_n": 6})
        rows = [r for r in read_csv(self.out("conversion_by_type.csv")) if r["group_by"] == "type" and r["verdict"]]
        self.assertTrue(rows)
        for r in rows:
            with self.subTest(group=r["group"], stage=r["stage"]):
                self.assertEqual(r["verdict"] == "small sample", r["small_sample"] == "yes")
        a = next(r for r in rows if r["group"] == "A" and r["stage"] == "Discovery")
        self.assertEqual(a["verdict"], "small comparison group")


if __name__ == "__main__":
    unittest.main()
