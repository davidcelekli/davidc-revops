#!/usr/bin/env python3
"""Transitions, where deals die, loops, skipped stages, per-deal engagement variables, the equal-window
comparison and stall detection, on small hand-worked inputs.
Run: python3 -m unittest test_journeys.py (from this folder)."""

import datetime as dt
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deal_journeys as m  # noqa: E402

D = dt.date
ORDER = ["Discovery", "Qualified", "Proposal", "Negotiation"]
CFG = m.load_config(None)[0]


def deal(oid, status, created, close=None, type_="New business", segment="SMB"):
    return {"id": oid, "account": "A-" + oid, "type": type_, "segment": segment, "owner": "R1", "amount": 1000.0,
            "created": created, "close": close, "stage": "", "status": status}


def hist(*pairs):
    return [(s, d) for s, d in pairs]


class Transitions(unittest.TestCase):
    def setUp(self):
        self.deals = [deal("A", "won", D(2026, 1, 1), D(2026, 3, 1)), deal("B", "lost", D(2026, 1, 1), D(2026, 2, 1)),
                      deal("C", "lost", D(2026, 1, 1), D(2026, 3, 1)), deal("E", "open", D(2026, 2, 1))]
        self.hist = {
            "A": hist(("Discovery", D(2026, 1, 1)), ("Qualified", D(2026, 1, 10)), ("Proposal", D(2026, 1, 20)),
                      ("Negotiation", D(2026, 2, 1))),
            "B": hist(("Discovery", D(2026, 1, 1)), ("Qualified", D(2026, 1, 5))),
            # C bounces Proposal -> Qualified -> Proposal and skipped nothing; dies at Proposal
            "C": hist(("Discovery", D(2026, 1, 1)), ("Qualified", D(2026, 1, 5)), ("Proposal", D(2026, 1, 9)),
                      ("Qualified", D(2026, 1, 15)), ("Proposal", D(2026, 1, 25))),
            # E skips Qualified
            "E": hist(("Discovery", D(2026, 2, 1)), ("Proposal", D(2026, 2, 10))),
        }
        self.t = m.transitions(self.hist, self.deals, ORDER)

    def row(self, a, b):
        return next(r for r in self.t["matrix"] if r["from_stage"] == a and r["to_stage"] == b)

    def test_matrix_counts_shares_and_kinds(self):
        r = self.row("Discovery", "Qualified")
        self.assertEqual((r["count"], r["deals"], r["share"], r["kind"]), (3, 3, 0.75, "forward"))
        self.assertEqual(self.row("Discovery", "Proposal")["kind"], "skip")
        self.assertEqual(self.row("Proposal", "Qualified")["kind"], "back")
        self.assertEqual(self.row("Start", "Discovery")["count"], 4)
        # Proposal is left 4 times: to Qualified (C), Negotiation (A), Lost (C's end) and Open (E's end)
        self.assertEqual(self.row("Proposal", "Lost")["share"], 0.25)
        self.assertEqual(self.row("Negotiation", "Won")["count"], 1)
        self.assertEqual(self.row("Proposal", "Open")["kind"], "end")

    def test_where_deals_die(self):
        die = {r["stage"]: r for r in self.t["deaths"]}
        self.assertEqual(die["Qualified"]["lost_here"], 1)
        self.assertEqual(die["Proposal"]["lost_here"], 1)
        self.assertEqual(die["Proposal"]["share_of_lost"], 0.5)
        # of closed deals that entered Qualified (A, B, C), one died there
        self.assertEqual((die["Qualified"]["entered"], die["Qualified"]["died_share"]), (3, 0.333))

    def test_loops_and_skips(self):
        self.assertEqual(self.t["loops"], [{"pattern": "Proposal -> Qualified -> Proposal", "deals": 1, "won": 0,
                                            "lost": 1, "open": 0}])
        self.assertEqual(self.t["skips"], [{"stage": "Qualified", "deals": 1, "won": 0, "lost": 0, "open": 1}])


class SkippersLeftOutOfTheRest(unittest.TestCase):
    def test_a_group_that_skips_a_stage_does_not_inflate_the_rest(self):
        deals, h = [], {}
        for i in range(80):   # A: enter Q, 60% advance. B: skip Q straight to P, so it "converts" 100% at Q
            for t, path in (("A", ["Discovery", "Qualified"] + (["Proposal"] if i % 5 < 3 else [])),
                            ("B", ["Discovery", "Proposal"])):
                oid = f"{t}{i}"
                deals.append(deal(oid, "lost", D(2026, 1, 1), D(2026, 3, 1), type_=t))
                h[oid] = [(s, D(2026, 1, 1 + j)) for j, s in enumerate(path)]
        data = {"hist": h, "order": ORDER, "type_known": True, "segment_known": False}
        rows, _ = m.conversion_table(data, CFG, deals)
        q = {r["group"]: r for r in rows if r["group_by"] == "type" and r["stage"] == "Qualified"}
        self.assertEqual(q["B"]["verdict"], "mostly skipped")
        self.assertEqual(q["A"]["rest_n"], 0)             # B is not a comparison pool for a stage it skips
        self.assertNotEqual(q["A"]["verdict"], "lower than the rest")


class Engagement(unittest.TestCase):
    def setUp(self):
        self.d = deal("A", "won", D(2026, 1, 1), D(2026, 3, 2))   # 60 days
        self.entries = hist(("Discovery", D(2026, 1, 1)), ("Qualified", D(2026, 1, 21)), ("Proposal", D(2026, 2, 10)))
        a = lambda day, t, di, c: {"date": day, "type": t, "direction": di, "contact": c}  # noqa: E731
        self.acts = [a(D(2026, 1, 3), "Email", "outbound", "K1"), a(D(2026, 1, 3), "Call", "outbound", "K1"),
                     a(D(2026, 1, 10), "Meeting", "inbound", "K2"), a(D(2026, 1, 15), "event", "inbound", "K3"),
                     a(D(2026, 2, 5), "Demo", "outbound", "K2"), a(D(2026, 2, 20), "email", "inbound", "")]
        self.roles = {"K1": "Champion", "K9": "Economic buyer"}
        self.v = m.deal_metrics(self.d, self.entries, self.acts, self.roles, ORDER, CFG, D(2026, 12, 1))

    def test_people_and_counts(self):
        v = self.v
        self.assertEqual((v["contacts_engaged"], v["contacts_with_roles"], v["contacts_engaged_with_role"]), (3, 2, 1))
        self.assertEqual((v["touchpoints"], v["emails"], v["calls"], v["meetings"], v["communications"]), (6, 2, 1, 2, 5))
        self.assertEqual((v["inbound"], v["outbound"]), (3, 3))

    def test_gaps_and_silence(self):
        # communication days: Jan 3, Jan 10, Feb 5, Feb 20 -> gaps 7, 26, 15; the event is not a communication
        self.assertEqual((self.v["median_gap_days"], self.v["max_gap_days"]), (15, 26))
        # created Jan 1 -> first Jan 3 (2); last Feb 20 -> close Mar 2 (10): longest silence stays 26
        self.assertEqual(self.v["longest_silence_days"], 26)
        self.assertEqual(self.v["days_since_last_comm"], 10)

    def test_stage_timing(self):
        self.assertEqual(self.v["days_in"], {"Discovery": 20, "Qualified": 20, "Proposal": 20})
        self.assertEqual(self.v["median_days_between_stage_changes"], 20)
        # Qualified on Jan 21: last communication Jan 10 (11 days); Proposal on Feb 10: last Feb 5 (5 days)
        self.assertEqual(self.v["median_days_last_comm_to_stage_change"], 8)

    def test_early_window_counts_only_the_first_n_days(self):
        v = self.v   # window = Jan 1 + 30 days: Jan 3 email, Jan 3 call, Jan 10 meeting, Jan 15 event
        self.assertTrue(v["in_early_window"])
        self.assertEqual((v["window_contacts_engaged"], v["window_communications"], v["window_touchpoints"],
                          v["window_meetings"]), (3, 3, 4, 1))

    def test_a_deal_closed_before_day_n_is_left_out_of_the_window(self):
        short = deal("S", "lost", D(2026, 1, 1), D(2026, 1, 20))
        v = m.deal_metrics(short, self.entries[:1], self.acts[:3], {}, ORDER, CFG, D(2026, 12, 1))
        self.assertFalse(v["in_early_window"])
        self.assertIsNone(v["window_communications"])


class Bands(unittest.TestCase):
    def test_contact_bands_keep_zero_apart_from_one(self):
        self.assertEqual(m.band_of(0, [0, 1, 2, 4]), "0")
        self.assertEqual(m.band_of(1, [0, 1, 2, 4]), "1")
        self.assertEqual(m.band_of(3, [0, 1, 2, 4]), "2-3")
        self.assertEqual(m.band_of(9, [0, 1, 2, 4]), "4+")

    def test_tercile_cuts(self):
        self.assertEqual(m.tercile_bounds(list(range(1, 10))), [1, 4, 7])
        self.assertEqual(m.band_of(5, [1, 4, 7]), "4-6")


def closed_record(won, contacts, comms, life=90, wcomms=5, window=True):
    return {"outcome": "won" if won else "lost", "in_early_window": window, "life_days": life,
            "contacts_engaged": contacts, "communications": comms, "meetings": 0, "touchpoints": comms,
            "window_contacts_engaged": contacts if window else None,
            "window_communications": wcomms if window else None,
            "window_meetings": 0 if window else None, "window_touchpoints": wcomms if window else None,
            "communications_per_week": comms / life * 7, "touchpoints_per_week": comms / life * 7}


class Verdicts(unittest.TestCase):
    def test_full_life_gap_that_vanishes_on_the_window_is_not_a_finding(self):
        recs = []
        for i in range(300):   # same activity per day for everyone; winners simply stay open longer
            won = i % 2 == 0
            life = 120 if won else 45
            # the first 30 days look the same for both: each won/lost pair shares one window count
            recs.append(closed_record(won, 2, life // 3 + i % 5, life=life, wcomms=8 + (i // 2) % 5))
        res = m.engagement_vs_outcome(recs, CFG)
        v = {(x["variable"], x["basis"]): x for x in res["verdicts"]}
        self.assertEqual(v[("communications", "full life")]["verdict"], "differs")      # the decoy is real ...
        self.assertNotEqual(v[("communications", "early window")]["verdict"], "differs")
        self.assertFalse([f for f in res["findings"] if f["variable"] == "communications"])   # ... and not reported
        self.assertIn("communications", [x["variable"] for x in res["exposure_only"]])

    def test_small_bands_are_not_judged(self):
        recs = [closed_record(i < 10, 1 if i < 10 else 4, 5) for i in range(20)]
        res = m.engagement_vs_outcome(recs, CFG)
        v = {(x["variable"], x["basis"]): x for x in res["verdicts"]}
        self.assertEqual(v[("contacts_engaged", "early window")]["verdict"], "small sample")
        self.assertEqual(res["findings"], [])


class Stalls(unittest.TestCase):
    def test_p75_by_stage_and_type_with_fallback(self):
        won = [{"type": "Expansion", "visits": [("Proposal", x)]} for x in range(1, 13)]   # P75 = 9
        won += [{"type": "New business", "visits": [("Proposal", 40)]} for _ in range(3)]   # too few for its own P75
        p = m.stall_benchmarks(won, CFG)
        self.assertEqual(p.lookup("Proposal", "Expansion"), (9, "Proposal, Expansion"))
        self.assertEqual(p.lookup("Proposal", "New business"), (12, "Proposal, all types"))   # 15 visits, P75 rank 12
        self.assertEqual(p.lookup("Negotiation", "Expansion"), (None, ""))


if __name__ == "__main__":
    unittest.main()
