#!/usr/bin/env python3
"""Rules the deal desk's metrics must obey on any valid input, checked on random inputs (stdlib only).

- Business hours: counted against a brute-force count of 15-minute slots, split anywhere they add up, and the due
  time for N business hours is the first moment N hours have passed.
- SLA compliance rate: within <= due; a request decided in time counts in both, one decided late or open past its due
  time only in the base, and an open request not yet due in neither (the wiki excludes items_not_yet_due).
- Average discount by band: the value-weighted figure equals 1 - sum(net) / sum(list), sits between the smallest and
  largest deal discount, leaves out 100% deals and is never computed across two currencies.

A failure prints the seed; rerun one with REVOPS_RULE_SEED=<seed>. REVOPS_RULE_TRIALS sets the number of trials.
"""

import csv
import datetime as dt
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deal_check as m  # noqa: E402
import deal_process as dp  # noqa: E402

TRIALS = int(os.environ.get("REVOPS_RULE_TRIALS", "200"))
SEEDS = [int(os.environ["REVOPS_RULE_SEED"])] if os.environ.get("REVOPS_RULE_SEED") else range(TRIALS)
HOURS = (9, 17)
SLOT = dt.timedelta(minutes=15)
T0 = dt.datetime(2026, 6, 1)          # a Monday


def moment(rnd, days=20):
    return T0 + rnd.randint(0, days * 96) * SLOT


def slots(a, b):
    """Brute force: business hours from a to b, counted in 15-minute slots (Monday to Friday, 9:00 to 17:00)."""
    n, t = 0, a
    while t < b:
        if t.weekday() < 5 and HOURS[0] <= t.hour < HOURS[1]:
            n += 1
        t += SLOT
    return n / 4


class BusinessHours(unittest.TestCase):
    def test_matches_a_slot_count(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            a, b = sorted((moment(rnd), moment(rnd)))
            self.assertEqual(dp.business_hours(a, b, HOURS), slots(a, b), f"seed {seed}: {a} to {b}")

    def test_splits_add_up_and_never_exceed_the_clock(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            a, b, c = sorted((moment(rnd), moment(rnd), moment(rnd)))
            ab, bc, ac = (dp.business_hours(x, y, HOURS) for x, y in ((a, b), (b, c), (a, c)))
            self.assertAlmostEqual(ab + bc, ac, places=2, msg=f"seed {seed}")
            self.assertLessEqual(ac, (c - a).total_seconds() / 3600, f"seed {seed}")

    def test_due_time_is_the_first_moment_the_hours_have_passed(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            a, h = moment(rnd), rnd.randint(1, 160) / 4
            due = dp.add_business_hours(a, h, HOURS)
            self.assertEqual(dp.business_hours(a, due, HOURS), h, f"seed {seed}: {a} + {h}")
            self.assertLess(dp.business_hours(a, due - SLOT, HOURS), h, f"seed {seed}: {a} + {h}")


class SlaCompliance(unittest.TestCase):
    LEVELS = {"Manager": 8, "VP Sales": 16, "CFO": 16}   # the policy's default hours by level

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.policy = m.load_policy(None)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def run_rows(self, rows, as_of):
        path = os.path.join(self.d, "a.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["request_id", "level", "requested_at", "decided_at"])
            w.writerows(rows)
        res, out = dp.turnaround(m, path, self.policy, as_of=as_of)
        return res, {r["request_id"]: r for r in out}

    def requests(self, rnd, as_of):
        """Random requests before the as-of date, with the test's own verdict: within, late, past_due or pending."""
        end = dt.datetime.combine(as_of + dt.timedelta(days=1), dt.time())
        rows, verdict = [], {}
        for i in range(rnd.randint(1, 25)):
            level = rnd.choice(sorted(self.LEVELS))
            req = moment(rnd, days=(as_of - T0.date()).days)
            if rnd.random() < 0.6:
                dec = min(req + rnd.randint(1, 4 * 24 * 4) * SLOT, end - SLOT)
                rows.append([f"R{i}", level, req.isoformat(timespec="minutes"), dec.isoformat(timespec="minutes")])
                verdict[f"R{i}"] = "within" if slots(req, dec) <= self.LEVELS[level] else "late"
            else:
                rows.append([f"R{i}", level, req.isoformat(timespec="minutes"), ""])
                # at exactly its service level an open request is not yet a miss (decided then, it is within)
                verdict[f"R{i}"] = "past_due" if slots(req, end) > self.LEVELS[level] else "pending"
        return rows, verdict

    def test_rate_counts_what_fell_due_and_leaves_out_what_did_not(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            as_of = (T0 + dt.timedelta(days=rnd.randint(3, 25))).date()
            rows, verdict = self.requests(rnd, as_of)
            res, out = self.run_rows(rows, as_of)
            n = {v: sum(1 for x in verdict.values() if x == v) for v in ("within", "late", "past_due", "pending")}
            sla = res["sla_compliance"]
            self.assertEqual((sla["k"], sla["n"]), (n["within"], n["within"] + n["late"] + n["past_due"]),
                             f"seed {seed}: {verdict}")
            self.assertEqual(res["pending"], n["pending"], f"seed {seed}")
            self.assertLessEqual(sla["k"], sla["n"], f"seed {seed}")
            for rid, v in verdict.items():
                want = {"within": "within", "past_due": "open past due", "pending": "open, not yet due"}.get(v)
                if want:
                    self.assertEqual(out[rid]["status"], want, f"seed {seed}: {rid}")

    def test_an_open_request_not_yet_due_changes_nothing(self):
        for seed in SEEDS[:60]:
            rnd = random.Random(seed)
            as_of = (T0 + dt.timedelta(days=rnd.randint(3, 25))).date()
            rows, _ = self.requests(rnd, as_of)
            base = self.run_rows(rows, as_of)[0]["sla_compliance"]
            fresh = dt.datetime.combine(as_of, dt.time(16, 45))   # 15 minutes before the end of the as-of day
            plus = self.run_rows(rows + [["NEW", "CFO", fresh.isoformat(timespec="minutes"), ""]], as_of)[0]
            self.assertEqual((plus["sla_compliance"]["k"], plus["sla_compliance"]["n"]), (base["k"], base["n"]),
                             f"seed {seed}")


class WeightedDiscount(unittest.TestCase):
    @staticmethod
    def deals(rnd, currencies=("USD",)):
        out = []
        for _ in range(rnd.randint(1, 15)):
            lst = rnd.randint(1, 200) * 500
            disc = rnd.choice([0, 0, 5, 10, 15, 20, 30, 45, 100]) if rnd.random() < 0.9 else rnd.randint(0, 60)
            net = round(lst * (1 - disc / 100), 2)
            out.append({"list_total": lst, "net_total": net, "net_annual": net, "discount": float(disc),
                        "currency": rnd.choice(currencies)})
        return out

    @staticmethod
    def cur(d):
        return d["currency"]

    def test_equals_one_minus_net_over_list_and_sits_inside_the_range(self):
        for seed in SEEDS:
            ds = self.deals(random.Random(seed))
            got = m.weighted_cut(ds, self.cur)
            base = [d for d in ds if d["discount"] < 100]
            self.assertEqual(got["deals"], len(base), f"seed {seed}")
            if not base:
                self.assertIsNone(got["weighted_discount"], f"seed {seed}")
                continue
            want = round(100 * (1 - sum(d["net_total"] for d in base) / sum(d["list_total"] for d in base)), 1)
            self.assertEqual(got["weighted_discount"], want, f"seed {seed}")
            lo, hi = min(d["discount"] for d in base), max(d["discount"] for d in base)
            self.assertTrue(lo - 0.05 <= got["weighted_discount"] <= hi + 0.05, f"seed {seed}")
            self.assertTrue(lo <= got["median_discount"] <= hi, f"seed {seed}")

    def test_order_and_full_discounts_change_nothing(self):
        for seed in SEEDS:
            rnd = random.Random(seed)
            ds = self.deals(rnd)
            shuffled = ds[:]
            rnd.shuffle(shuffled)
            free = {"list_total": 9000, "net_total": 0.0, "net_annual": 0.0, "discount": 100.0, "currency": "USD"}
            self.assertEqual(m.weighted_cut(ds, self.cur), m.weighted_cut(shuffled, self.cur), f"seed {seed}")
            self.assertEqual(m.weighted_cut(ds, self.cur), m.weighted_cut(ds + [free], self.cur), f"seed {seed}")

    def test_two_currencies_are_never_added(self):
        for seed in SEEDS:
            ds = self.deals(random.Random(seed), currencies=("USD", "EUR"))
            if len({d["currency"] for d in ds if d["discount"] < 100}) > 1:
                self.assertIsNone(m.weighted_cut(ds, self.cur)["weighted_discount"], f"seed {seed}")


if __name__ == "__main__":
    unittest.main()
