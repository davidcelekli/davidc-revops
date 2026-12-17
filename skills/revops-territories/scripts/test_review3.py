#!/usr/bin/env python3
"""Second review: seller titles the check doesn't know, leaders in files with no quotas, refused renewals and deals
"not won", and dates whose day/month order can't be decided. Run: python3 -m unittest test_review3 (from this folder)."""

import unittest

import territories as T
from test_not_sellers import TEAM, rep, who
from test_review_round2 import ACC_HEAD, Run, book

QUOTA = ["rep,role,segment,quota", "R1,Field seller,Mid-market,100000", "R2,Field seller,Mid-market,100000",
         "R3,Field seller,Mid-market,100000"]


class Titles(unittest.TestCase):
    def test_an_unknown_title_is_a_question(self):
        for role in ("BDM", "KAM", "BD", "Hunter", "Growth", "New Business", "Vendedor", "Kundenbetreuer", "Vertriebsmitarbeiter",
                     "Chargé d'affaires", "Ejecutivo de cuentas", "Ingénieur commercial", "Closer"):
            out, kept, _ = who(x=rep(role), **TEAM)
            self.assertEqual((out, list(kept)), ({}, ["x"]), role)

        self.assertEqual(who(x=rep("Sales engineer"), **TEAM)[0], {})      # a known role: never left out

    def test_other_functions_and_leaders_are_still_left_out(self):
        for role in ("Finance manager", "Accountant", "Operations", "RevOps", "Software engineer", "HR", "Marketing manager",
                     "Comptable", "Contrôleur financier", "Geschäftsführer", "Gründerin", "Fondateur", "VP Sales"):
            self.assertEqual(list(who(x=rep(role), **TEAM)[0]), ["x"], role)

    def test_a_leader_in_files_without_quotas_goes_by_the_book(self):
        team = {"x": rep("Founder"), "a": rep("Sales"), "b": rep("Sales")}
        for n, gone in ((8, False), (4, False), (3, True), (1, True)):
            out, kept, _ = T.not_sellers(team, {"x": n, "a": 8, "b": 8})
            self.assertEqual(("x" in out, "x" in kept), (gone, not gone), n)

    def test_only_leaders_own_accounts(self):
        for a, b in (("CEO", "VP Sales"), ("CEO", "Co-Founder"), ("Founder", "Head of Sales")):
            team = {"x": rep(a), "y": rep(b), "idle": rep("Sales")}
            out, kept, _ = T.not_sellers(team, {"x": 2, "y": 9})
            self.assertEqual((out, sorted(kept)), ({}, ["x", "y"]), (a, b))
        self.assertEqual(list(T.not_sellers({"x": rep("CEO"), "y": rep("VP Sales"), "z": rep("Sales")}, {"x": 2, "y": 9, "z": 9})[0]), ["x"])

    def test_outcomes(self):
        p = T.Parse()
        for s, want in (("Closed - Not Won", "lost"), ("Unwon", "lost"), ("Non-Renewed", "churned"), ("Did not renew", "churned"),
                        ("Closed Won", "won"), ("Open", "open")):
            self.assertEqual(T.outcome(s, p), want, s)
        self.assertFalse(p.unknown_status)


class EndToEnd(Run):
    ACC = [ACC_HEAD] + book("R1", 10, 100) + book("R2", 10, 130) + book("R3", 10, 70) + book("Zed", 4, 100)

    def test_the_imbalance_shows(self):
        self.run_main(self.ACC, QUOTA + ["Zed,Vendedor,,"])
        b = self.out("territories_summary.json")["balance"]
        self.assertEqual((b["before"]["Mid-market"]["reps"], b["left_out"]), (4, []))
        self.assertIn("Zed (no quota, but the role (Vendedor) may sell)", self.out("report.md"))

    def test_two_owners_no_quotas(self):
        self.run_main([ACC_HEAD] + book("Ida", 8, 100) + book("Bo", 8, 100), ["rep,role", "Ida,Founder", "Bo,Sales"])
        b = self.out("territories_summary.json")["balance"]
        self.assertEqual((b["before"]["Mid-market"]["reps"], b["left_out"]), (2, []))
        self.assertIn("Counted as reps, to confirm: Ida (role Founder", self.out("report.md"))


class Dates(Run):
    ACC = EndToEnd.ACC[:31]

    def starts(self, *days, **kw):
        self.run_main(self.ACC, ["rep,role,segment,quota,start_date"] + [
            f"R{i + 1},AE,Mid-market,100000,{d}" for i, d in enumerate(days)], **kw)
        return self.out("territories_summary.json"), self.out("report.md")

    def test_undecided_start_dates_withhold_capacity(self):
        s, report = self.starts("25/03/2024", "03/26/2024", "03/04/2026", cfg={"expected_attainment": 80})
        self.assertIn("can't be decided", s["capacity"]["status"])
        self.assertTrue(s["data"]["date_check"][0]["withhold"])
        self.assertIn("Say which comes first, the day or the month", report)

    def test_the_setting_settles_it(self):
        s, report = self.starts("25/03/2024", "26/03/2024", "03/04/2024", cfg={"expected_attainment": 80, "date_order": "dmy"})
        self.assertNotIn("can't be decided", s["capacity"].get("status", ""))

    def test_time_of_day_and_one_odd_date(self):
        p = T.Parse()
        rows = [{"d": v} for v in ("25/03/2026 09:00", "26/03/2026", "27/03/2026", "03/28/2026", "03/04/2026")]
        p.prescan(rows, ["d"], "history")
        self.assertEqual([str(p.date(r["d"], "d")) for r in rows], ["2026-03-25", "2026-03-26", "2026-03-27", "None", "2026-04-03"])
        self.assertIn("03/28/2026 (d, row 5)", p.checks[0]["note"])


if __name__ == "__main__":
    unittest.main()
