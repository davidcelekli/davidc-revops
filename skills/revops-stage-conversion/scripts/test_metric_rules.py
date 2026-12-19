#!/usr/bin/env python3
"""Rules stage conversion by entry cohort must obey on any valid input, checked on random deal histories (stdlib only).

- Every deal that reached a stage either reached a later one, is still open there, or was won or lost there.
- With no window, what advanced from a stage is exactly what reached the next one, and fewer deals reach each later
  stage (a skipped stage counts as passed on the day of the later entry).
- Conversion by count and by value lie between 0 and 1, inside the count's confidence interval.
- The cohort is the deals that reached the stage inside the window (the wiki's entered_in_period): deals that reached
  it before or after the window never change it, whatever happened to them later.
- The rows match an independent count of the same histories.

A failure prints the seed; rerun one with REVOPS_RULE_SEED=<seed>. REVOPS_RULE_TRIALS sets the number of trials.
"""

import datetime as dt
import os
import random
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deal_journeys as m  # noqa: E402

TRIALS = int(os.environ.get("REVOPS_RULE_TRIALS", "300"))
SEEDS = [int(os.environ["REVOPS_RULE_SEED"])] if os.environ.get("REVOPS_RULE_SEED") else range(TRIALS)
CFG = dict(m.DEFAULTS)
ORDER = ["Discovery", "Qualified", "Proposal", "Negotiation", "Commit"]
D0 = dt.date(2025, 1, 1)


def deals_and_history(rnd, prefix="D", first_day=0, last_day=540):
    deals, hist = [], {}
    for i in range(rnd.randint(1, 30)):
        did = f"{prefix}{i}"
        top = rnd.randint(0, len(ORDER) - 1)
        reached = sorted(rnd.sample(range(top), rnd.randint(0, top))) + [top]   # stages skipped at random
        if rnd.random() < 0.7:
            reached = [0] + [s for s in reached if s]                       # most deals start at the first stage
        day = D0 + dt.timedelta(days=rnd.randint(first_day, last_day))
        steps = []
        for s in reached:
            steps.append((ORDER[s], day))
            day += dt.timedelta(days=rnd.randint(0, 40))
        hist[did] = steps
        status = rnd.choice(["won", "lost", "open"]) if top < len(ORDER) - 1 or rnd.random() < 0.5 else "won"
        deals.append({"id": did, "status": status, "amount": rnd.randint(0, 80) * 1000, "type": "New business",
                      "segment": "SMB"})
    return deals, hist


def by_stage(rows):
    return {r["stage"]: r for r in rows}


def independent(deals, hist, start, end):
    """Per stage index: (entered, advanced) by count, counted straight from the histories."""
    idx = {s: i for i, s in enumerate(ORDER)}
    out = [[0, 0] for _ in ORDER]
    for d in deals:
        got = hist.get(d["id"], [])
        if not got:
            continue
        top = max(idx[s] for s, _ in got)
        for i in range(top + 1):
            reached = min(day for s, day in got if idx[s] >= i)
            if (start and reached < start) or (end and reached > end):
                continue
            out[i][0] += 1
            out[i][1] += i < top
    return out


class EntryCohortRules(unittest.TestCase):
    def window(self, rnd):
        a = D0 + dt.timedelta(days=rnd.randint(0, 300))
        return a, a + dt.timedelta(days=rnd.randint(30, 240))

    def test_every_deal_that_reached_a_stage_is_accounted_for(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            deals, hist = deals_and_history(rnd)
            start, end = self.window(rnd)
            for r in m.entry_cohorts(hist, deals, ORDER, start, end, CFG)[:-1]:
                parts = r["advanced"] + r["open"] + r["won_without_advancing"] + r["lost_without_advancing"]
                self.assertEqual(parts, r["entered"], f"seed {seed}, {r['stage']}")

    def test_without_a_window_what_advanced_is_what_reached_the_next_stage(self):
        for seed in SEEDS:
            deals, hist = deals_and_history(random.Random(seed))
            rows = m.entry_cohorts(hist, deals, ORDER, None, None, CFG)
            for a, b in zip(rows, rows[1:]):
                self.assertEqual(a["advanced"], b["entered"], f"seed {seed}, {a['stage']}")
                self.assertGreaterEqual(a["entered"], b["entered"], f"seed {seed}, {a['stage']}")
                self.assertEqual(a["advanced_amount"], b["entered_amount"], f"seed {seed}, {a['stage']}")

    def test_conversion_is_a_share_inside_its_interval(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            deals, hist = deals_and_history(rnd)
            start, end = self.window(rnd)
            rows = m.entry_cohorts(hist, deals, ORDER, start, end, CFG)
            self.assertIsNone(rows[-1]["conversion"], f"seed {seed}: the last stage has nowhere to convert to")
            for r in rows[:-1]:
                if r["conversion"] is None:
                    self.assertEqual(r["entered"], 0, f"seed {seed}, {r['stage']}")
                    continue
                where = f"seed {seed}, {r['stage']}"
                self.assertTrue(0 <= r["conversion"] <= 1, where)
                self.assertTrue(r["conversion_low"] <= r["conversion"] <= r["conversion_high"], where)
                if r["conversion_value"] is not None:
                    self.assertTrue(0 <= r["conversion_value"] <= 1, where)

    def test_matches_an_independent_count(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            deals, hist = deals_and_history(rnd)
            start, end = self.window(rnd) if rnd.random() < 0.7 else (None, None)
            rows = m.entry_cohorts(hist, deals, ORDER, start, end, CFG)
            want = independent(deals, hist, start, end)
            for i, r in enumerate(rows):
                self.assertEqual(r["entered"], want[i][0], f"seed {seed}, {r['stage']}")
                if r["advanced"] is not None:
                    self.assertEqual(r["advanced"], want[i][1], f"seed {seed}, {r['stage']}")

    def test_deals_outside_the_window_never_change_its_cohort(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            deals, hist = deals_and_history(rnd, last_day=200)
            start, end = D0 + dt.timedelta(days=250), D0 + dt.timedelta(days=400)
            before = deals_and_history(rnd, prefix="B", first_day=0, last_day=60)       # reached every stage by day ~220
            before[1].update({k: [(s, min(day, start - dt.timedelta(days=1))) for s, day in v]
                              for k, v in before[1].items()})
            after = deals_and_history(rnd, prefix="F", first_day=401, last_day=500)
            base = m.entry_cohorts(hist, deals, ORDER, start, end, CFG)
            more = m.entry_cohorts({**hist, **before[1], **after[1]}, deals + before[0] + after[0], ORDER, start, end,
                                   CFG)
            self.assertEqual(base, more, f"seed {seed}")


if __name__ == "__main__":
    unittest.main()
