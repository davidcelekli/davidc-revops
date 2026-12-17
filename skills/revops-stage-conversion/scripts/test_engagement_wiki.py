"""Who counts as engaged (wiki stakeholders-per-opportunity), when the sales cycle starts (sales-cycle-length), and
which dates decide the day/month order."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_journeys as m  # noqa: E402

D = dt.date
ORDER = ["Intro", "Scoping", "Quote", "Terms"]
CFG = dict(m.DEFAULTS)


def act(day, kind, way, who):
    return {"date": day, "type": kind, "direction": way, "contact": who}


def metrics(acts, roles, **kw):
    d = {"id": "A", "account": "Acme", "owner": "Ana", "amount": 1.0, "type": "New business", "segment": "SMB",
         "status": "open", "stage": "Terms", "created": D(2026, 1, 1), "close": None}
    path = [("Intro", D(2026, 1, 1)), ("Scoping", D(2026, 1, 10)), ("Quote", D(2026, 1, 20)), ("Terms", D(2026, 2, 1))]
    return m.deal_metrics(d, path, acts, roles, ORDER, CFG, D(2026, 3, 1), **kw)


class Engaged(unittest.TestCase):
    ROLES = {"K1": "Economic buyer", "K2": "User"}

    def test_outbound_alone_is_touched_not_engaged(self):
        v = metrics([act(D(2026, 1, 3), "Email", "outbound", "K1"), act(D(2026, 1, 4), "Call", "outbound", "K1"),
                     act(D(2026, 1, 5), "Email", "inbound", "K2")], self.ROLES)
        self.assertEqual((v["contacts_touched"], v["contacts_engaged"], v["contacts_engaged_with_role"]), (2, 1, 1))
        self.assertFalse(v["dm_engaged"])
        self.assertTrue(v["single_threaded"])
        self.assertEqual((v["window_contacts_touched"], v["window_contacts_engaged"]), (2, 1))

    def test_a_meeting_we_booked_or_a_reply_engages(self):
        v = metrics([act(D(2026, 1, 3), "Meeting", "outbound", "K1"), act(D(2026, 1, 5), "Email", "inbound", "K2")], self.ROLES)
        self.assertEqual(v["contacts_engaged"], 2)
        self.assertTrue(v["dm_engaged"] and v["dm_engaged_by_stage2"])
        self.assertFalse(v["single_threaded"])

    def test_a_meeting_that_did_not_happen_does_not_engage(self):
        v = metrics([act(D(2026, 1, 3), t, "outbound", "K1") for t in ("Meeting - no show", "Meeting cancelled")], self.ROLES)
        self.assertEqual((v["contacts_engaged"], v["contacts_touched"]), (0, 1))

    def test_decision_maker_by_stage_two_dates_from_the_reply(self):
        v = metrics([act(D(2026, 1, 3), "Email", "outbound", "K1"), act(D(2026, 2, 5), "Email", "inbound", "K1")], self.ROLES)
        self.assertTrue(v["dm_engaged"])
        self.assertFalse(v["dm_engaged_by_stage2"])       # written to in January, answered after the third stage

    def test_an_export_without_direction_keeps_any_activity(self):
        v = metrics([act(D(2026, 1, 3), "Email", "", "K1")], self.ROLES, by_direction=False)
        self.assertEqual((v["contacts_engaged"], v["contacts_touched"]), (1, 1))


class CycleFromAcceptance(unittest.TestCase):
    DEALS = [{"id": i, "status": "won", "type": "New", "created": D(2026, 1, 1), "close": D(2026, 3, 1)} for i in "ABC"]

    def test_first_entry_to_the_stage_or_a_later_one(self):
        hist = {"A": [("Intro", D(2026, 1, 1)), ("Scoping", D(2026, 2, 1))], "B": [("Intro", D(2026, 1, 1)), ("Quote", D(2026, 2, 9))],
                "C": [("Intro", D(2026, 1, 1))]}
        got = m.cycle_lengths(self.DEALS, hist, dict(CFG, acceptance_stage="Scoping"), False, ORDER)["all"]
        self.assertEqual((got["won_median"], got["won_n"], got["won_without_start"]), (24, 2, 1))     # 28 and 20; C never accepted

    def test_without_a_stage_the_created_date_starts_it(self):
        got = m.cycle_lengths(self.DEALS, {}, CFG, False, ORDER)["all"]
        self.assertEqual((got["won_median"], got["won_n"], got["won_without_start"]), (59, 3, 0))


class DateOrder(unittest.TestCase):
    def test_impossible_dates_do_not_vote(self):
        self.assertEqual(m.date_order(["31/02/2026", "03/25/2026", "04/05/2026"]), "mdy")
        self.assertIsNone(m.date_order(["31/02/2026", "04/05/2026"]))

    def test_one_stray_is_outvoted_a_real_mix_is_not(self):
        many = [f"{d}/03/2026" for d in range(13, 31)]
        self.assertEqual(m.date_order(many + ["03/25/2026"]), "dmy")
        self.assertEqual(m.date_order(many[:3] + ["03/25/2026"]), "dmy")      # 3 against 1: the majority
        self.assertIsNone(m.date_order(many[:3] + ["03/25/2026"] * 2))      # 3 of 5 is under two thirds


if __name__ == "__main__":
    unittest.main()
