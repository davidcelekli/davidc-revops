"""Leaders who own accounts without a quota are not peers of the reps; a player-coach is.
Run: python3 -m unittest test_not_sellers.py (from this folder)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import territories as T  # noqa: E402
from test_review_round2 import ACC_HEAD, Run, book  # noqa: E402

HEAD = "rep,role,segment,quota"
SELLERS = ["R1,Field seller,Mid-market,100000", "R2,Field seller,Mid-market,100000", "R3,Field seller,Mid-market,100000"]


def rep(role="", quota=None, segment="", roster=True, unreadable=False):
    return {"role": role, "quota": quota, "segment": segment, "active": True, "in_roster": roster, "quota_unreadable": unreadable}


def who(**reps):
    return T.not_sellers(reps)


TEAM = {"a": rep("Field seller", 100.0), "b": rep("Field seller", 100.0)}


class Rule(unittest.TestCase):
    def test_leaders_with_no_quota_are_left_out(self):
        for role in ("CEO", "Group CEO", "Co-Founder", "Founder & CTO", "Chief Revenue Officer", "President", "Managing Director",
                     "VP Sales", "Head of Sales", "Finance manager"):
            out, _, status = who(x=rep(role), **TEAM)
            self.assertEqual(list(out), ["x"], role)
            self.assertIn(role, out["x"])
            self.assertEqual(status, "assessed")

    def test_anyone_with_a_quota_stays(self):
        for role in ("Founder", "CEO", "VP Sales", "Sales manager"):
            self.assertEqual(who(x=rep(role, 50.0), **TEAM)[0], {}, role)
        self.assertIn("x", who(x=rep("Founder", 50.0), **TEAM)[1])     # and says the founder was counted

    def test_a_seller_with_a_blank_quota_stays(self):
        for role in ("Account Executive", "AE", "Field seller", "Account Director", "Territory manager", "Regional Vice Presidente", "CSM"):
            self.assertEqual(who(x=rep(role), **TEAM)[0], {}, role)
        self.assertEqual(who(x=rep("CEO", unreadable=True), **TEAM)[0], {})

    def test_a_title_shared_with_quota_carriers_is_a_sellers_title(self):
        self.assertEqual(who(x=rep("Sales Director"), y=rep("Sales Director", 90.0))[0], {})

    def test_no_role_in_the_files(self):
        out, _, status = who(x=rep(), a=rep("", 100.0), b=rep("", 100.0))
        self.assertEqual(out, {})
        self.assertIn("nobody could be left out", status)

    def test_owner_missing_from_the_roster_is_kept_and_named(self):
        out, kept, _ = who(x=rep(roster=False), **TEAM)
        self.assertEqual(out, {})
        self.assertIn("not in the roster", kept["x"])

    def test_no_quotas_in_the_files(self):
        sellers = {"a": rep("Field seller"), "b": rep("Field seller")}
        self.assertEqual(list(who(x=rep("CEO"), **sellers)[0]), ["x"])
        self.assertEqual(who(x=rep("CEO", segment="Enterprise"), **sellers)[0], {})     # works a segment
        self.assertEqual(who(x=rep("VP Sales"), **sellers)[0], {})                      # can't tell

    def test_founders_who_are_the_whole_team_stay(self):
        self.assertEqual(who(x=rep("Founder"), y=rep("Co-founder"))[0], {})


class EndToEnd(Run):
    ACC = [ACC_HEAD] + book("R1", 10, 100) + book("R2", 10, 130) + book("R3", 10, 70) + book("Zed", 3, 100)

    def run_roster(self, last, **kw):
        self.run_main(self.ACC, [HEAD] + SELLERS + [last], **kw)
        return ({r["rep"]: r for r in self.out("balance_scorecard.csv")}, self.out("territories_summary.json")["balance"],
                self.out("report.md"))

    def test_a_small_leaders_book_does_not_move_the_average(self):
        card, b, report = self.run_roster("Zed,Founder,,")
        self.assertEqual((b["before"]["Mid-market"]["reps"], b["before"]["Mid-market"]["mean"]), (3, 1000))
        self.assertEqual(card["R1"]["in_band"], "yes")       # with Zed in the mean R1 would be +21% and flagged
        self.assertEqual([(x["rep"], x["companies"]) for x in b["left_out"]], [("Zed", 3)])
        self.assertEqual(card["Zed"]["not_a_seller"], "role Founder, no quota")
        self.assertIn("Left out of the peer means and balance moves", report)
        self.assertFalse([x for x in self.out("moves.csv") if x["type"] == "balance" and "Zed" in (x["from_rep"], x["to_rep"])])

    def test_a_quota_carrying_founder_is_a_rep(self):
        _, b, report = self.run_roster("Zed,Founder,,60000")
        self.assertEqual(b["before"]["Mid-market"]["reps"], 4)
        self.assertEqual(b["left_out"], [])
        self.assertIn("Zed (Founder with a quota", report)

    def test_the_setting_counts_them_as_reps(self):
        _, b, report = self.run_roster("Zed,Founder,,", cfg={"exclude_house_owners": False})
        self.assertEqual(b["before"]["Mid-market"]["reps"], 4)
        self.assertEqual((b["left_out_applied"], len(b["left_out"])), (False, 1))
        self.assertIn("counted as reps, as the settings", report)

    def test_no_role_column_says_nobody_could_be_left_out(self):
        self.run_main(self.ACC, ["rep,segment,quota"] + [",".join(x.split(",")[i] for i in (0, 2, 3)) for x in SELLERS] + ["Zed,,"])
        self.assertEqual(self.out("territories_summary.json")["balance"]["before"]["Mid-market"]["reps"], 4)
        self.assertIn("nobody could be left out by role", self.out("report.md"))


if __name__ == "__main__":
    unittest.main()
