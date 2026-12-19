#!/usr/bin/env python3
"""Rules NRR and GRR must obey on any valid input, checked on random ARR movement files (stdlib only).

Each trial builds a random book: accounts holding ARR at the start, accounts joining later, and monthly expansion,
contraction and churn that never take an account below zero. The test keeps its own ledger and checks the skill
against it, plus rules that hold whatever the numbers (GRR between 0 and 100, GRR never above NRR, accounts that join
inside the window never move the trailing 12-month figure, scaling every amount changes no percentage).

A failure prints the seed; rerun one with REVOPS_RULE_SEED=<seed>. REVOPS_RULE_TRIALS sets the number of trials.
"""

import csv
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import renewals as rn  # noqa: E402

TRIALS = int(os.environ.get("REVOPS_RULE_TRIALS", "60"))
SEEDS = [int(os.environ["REVOPS_RULE_SEED"])] if os.environ.get("REVOPS_RULE_SEED") else range(TRIALS)
MONTHS = [f"{2024 + i // 12}-{i % 12 + 1:02d}" for i in range(24)]
HEADER = ["account", "month", "starting", "new", "expansion", "contraction", "churn"]


def book(rnd, joiners=True, scale=1):
    """(movement rows, ledger). The ledger is {account: [(month index, start, expansion, losses, end)]} per month."""
    rows, ledger = [], {}
    n = rnd.randint(3, 14)
    for a in range(n):
        name = f"A{a}"
        joins = 0 if (a < 2 or not joiners or rnd.random() < 0.6) else rnd.randint(1, 20)
        bal = 0
        for i in range(joins, len(MONTHS)):
            start, mv = bal, {"new": 0, "expansion": 0, "contraction": 0, "churn": 0}
            cell = ["", "0", "0", "0", "0"]
            if i == joins:
                amount = rnd.randint(1, 50) * 100
                if joins == 0:
                    cell[0] = str(amount * scale)
                    start = bal = amount
                else:
                    mv["new"] = amount
            elif bal > 0:
                r = rnd.random()
                if r < 0.07 and a > 0:     # A0 never churns, so every file covers all 24 months
                    mv["churn"] = bal
                elif r < 0.25:
                    mv["expansion"] = rnd.randint(1, 20) * 100
                elif r < 0.4:
                    mv["contraction"] = rnd.randint(0, bal // 100 - 1) * 100   # to zero would be churn
            elif bal == 0 and i > joins:
                continue        # churned: no more rows
            bal = start + mv["new"] + mv["expansion"] - mv["contraction"] - mv["churn"]
            for j, k in enumerate(("new", "expansion", "contraction", "churn"), start=1):
                cell[j] = str(mv[k] * scale)
            rows.append([name, MONTHS[i]] + cell)
            ledger.setdefault(name, []).append((i, start, mv["expansion"] + mv["new"] * (i != joins),
                                                mv["contraction"] + mv["churn"], bal))
    return rows, ledger


def expected_trailing(ledger, end_index):
    """NRR and GRR (percent, one decimal) for the 12 months ending at month end_index, by the wiki's cohort method:
    accounts holding ARR at the window's start, followed to its end; GRR caps each account's losses at its start."""
    first = end_index - 11
    st = endv = kept = 0
    for name, cells in ledger.items():
        at = {i: c for i, c, in ((c[0], c) for c in cells)}
        if first not in at or at[first][1] <= 0:
            continue
        s0 = at[first][1]
        losses = sum(at[i][3] for i in range(first, end_index + 1) if i in at)
        last = max(i for i in at if i <= end_index)
        st += s0
        endv += at[last][4]
        kept += s0 - min(losses, s0)
    return round(endv / st * 100, 1), round(kept / st * 100, 1)


class RetentionRules(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def retention(self, rows, name="m.csv"):
        path = os.path.join(self.d, name)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(HEADER)
            w.writerows(rows)
        return rn.retention(rn.load_movements(path)[0], rn.config())["rows"]

    @staticmethod
    def pct(rows, grain="trailing_12m"):
        return {(r["grain"], r["cohort"], r["period"]): (r["nrr_pct"], r["grr_pct"]) for r in rows
                if r["grain"] == grain}

    def test_trailing_twelve_months_match_an_independent_ledger(self):
        for seed in SEEDS:
            rows, ledger = book(random.Random(seed))
            got = [r for r in self.retention(rows) if r["grain"] == "trailing_12m"]
            self.assertEqual([r["period"] for r in got], ["2024-Q4", "2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4"],
                             f"seed {seed}")
            for r in got:
                end_index = MONTHS.index(r["window_end"][:7])
                self.assertEqual((r["nrr_pct"], r["grr_pct"]), expected_trailing(ledger, end_index),
                                 f"seed {seed}, {r['period']}")

    def test_bounds_hold_on_every_assessed_row(self):
        for seed in SEEDS:
            for r in self.retention(book(random.Random(seed))[0]):
                if r["nrr_pct"] == "":
                    continue
                where = f"seed {seed}, {r['grain']} {r['cohort']} {r['period']}"
                self.assertTrue(0 <= r["grr_pct"] <= 100, where)
                self.assertLessEqual(r["grr_pct"], r["nrr_pct"], where)
                self.assertGreaterEqual(r["nrr_pct"], 0, where)
                self.assertTrue(0 <= r["logos_churned"] <= r["logos_start"], where)
                if r["logo_churn_pct"] != "":
                    self.assertTrue(r["logo_churn_low"] <= r["logo_churn_pct"] <= r["logo_churn_high"], where)
                if r["revenue_churn_pct"] != "":
                    self.assertLessEqual(r["revenue_churn_pct"], round(100 - r["grr_pct"], 1) + 0.1, where)

    def test_accounts_joining_inside_the_window_never_move_it(self):
        # the wiki's spec excludes new_customers_in_period: for each trailing window, drop the accounts that joined
        # inside it and the window's NRR and GRR must not change
        compared = 0
        for seed in SEEDS:
            rows, ledger = book(random.Random(seed))
            full = {r["period"]: r for r in self.retention(rows, "a.csv") if r["grain"] == "trailing_12m"}
            for period, r in full.items():
                first = MONTHS.index(r["window_end"][:7]) - 11
                inside = {n for n, cells in ledger.items() if cells[0][0] > first}
                if not inside:
                    continue
                rest = [x for x in rows if x[0] not in inside]
                cut = next(x for x in self.retention(rest, "b.csv")
                           if x["grain"] == "trailing_12m" and x["period"] == period)
                self.assertEqual((r["nrr_pct"], r["grr_pct"], r["start"]), (cut["nrr_pct"], cut["grr_pct"], cut["start"]),
                                 f"seed {seed}, {period}")
                compared += 1
        self.assertGreater(compared, len(SEEDS))

    def test_scaling_every_amount_changes_no_percentage(self):
        for seed in SEEDS[:20]:
            base = self.pct(self.retention(book(random.Random(seed))[0], "a.csv"), "quarter")
            scaled = self.pct(self.retention(book(random.Random(seed), scale=7)[0], "b.csv"), "quarter")
            self.assertEqual(base, scaled, f"seed {seed}")

    def test_row_order_changes_nothing(self):
        for seed in SEEDS[:20]:
            rows = book(random.Random(seed))[0]
            shuffled = rows[:]
            random.Random(seed + 1).shuffle(shuffled)
            self.assertEqual(self.retention(rows, "a.csv"), self.retention(shuffled, "b.csv"), f"seed {seed}")


if __name__ == "__main__":
    unittest.main()
