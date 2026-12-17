#!/usr/bin/env python3
"""Tests for territories.py. Run: python3 -m unittest -q (from this folder)."""

import contextlib
import csv
import datetime as dt
import io
import json
import os
import math
import random
import statistics
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import territories as m  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
CFG = m.DEFAULTS


def units_from(rows, cfg=CFG):
    p = m.Parse()
    accts, _ = m.clean_accounts([m.canon(r) for r in rows], p, set())
    fams, _ = m.roll_up(accts)
    m.potentials(accts, cfg)
    return accts, m.build_units(fams, cfg)


def acct(aid, owner, potential, **kw):
    r = {"account_id": aid, "owner": owner, "potential": str(potential), "employees": "200", "engagement": "low"}
    r.update({k: str(v) for k, v in kw.items()})
    return r


def reps_for(accts, ids, peer="G", ramp=None):
    reps = {r: {"rep": r, "active": True, "peer": peer, "peer_primary": peer, "segment": peer, "ramp": (ramp or {}).get(r, 1.0)} for r in ids}
    return reps, {aid: a["owner"] for aid, a in accts.items()}


def moves_of(accts, units, reps, owners, cfg=CFG):
    return m.propose_moves(accts, units, reps, owners, {u: "G" for u in units}, cfg)


class Parsing(unittest.TestCase):
    def test_numbers_bands_and_failures(self):
        p = m.Parse()
        self.assertEqual(p.num("51-200", "employees"), 125.5)
        self.assertEqual(p.num("10k", "employees"), 10000)
        self.assertEqual(p.num("$1,200", "quota"), 1200)
        self.assertEqual(p.num("1,000+", "employees"), 1000)
        self.assertIsNone(p.num("lots", "employees"))
        self.assertEqual(p.fail["employees"], 1)

    def test_prefixed_dollar_amounts(self):
        # A$, C$, US$ ... as non-US CRM exports write them; an unknown prefix stays unreadable
        p = m.Parse()
        for v, x in (("A$339,608.62", 339608.62), ("AU$1,200", 1200), ("C$5", 5), ("CA$5", 5), ("US$2.5M", 2.5e6),
                     ("NZ$10", 10), ("HK$10", 10), ("S$10", 10), ("SG$10", 10), ("MX$10", 10), ("R$10", 10),
                     ("a$7", 7), ("$1,200", 1200)):
            self.assertEqual(p.num(v, "revenue"), x, v)
        for v in ("ZZ$5", "X$5"):
            self.assertIsNone(p.num(v, "arr"), v)
        self.assertEqual(p.fail["arr"], 2)
        self.assertEqual(p.fail["revenue"], 0)

    def test_dates_in_common_formats(self):
        p = m.Parse()
        want = dt.date(2026, 3, 10)
        for s in ("2026-03-10", "03/10/2026", "Mar 10, 2026", "10 Mar 2026", "2026-03-10T09:00:00"):
            self.assertEqual(p.date(s, "d"), want, s)
        self.assertIsNone(p.date("someday", "d"))
        self.assertEqual(p.fail["d"], 1)

    def test_mixed_day_first_and_month_first_is_flagged(self):
        p = m.Parse()
        p.date("25/03/2026", "start_date")   # day-first
        p.date("03/25/2026", "start_date")   # month-first
        self.assertEqual(p.mixed_dates(), ["start_date"])

    def test_status_normalisation(self):
        p = m.Parse()
        for s in ("Closed Won", "Closed-Won", "closed_won", "WON"):
            self.assertEqual(m.outcome(s, p), "won", s)
        self.assertEqual(m.outcome("Closed Lost", p), "lost")
        self.assertEqual(m.outcome("Cancelled", p), "churned")
        self.assertEqual(m.outcome("Negotiation", p), "open")
        self.assertEqual(p.unknown_status["Negotiation"], 1)

    def test_percent_or_fraction(self):
        self.assertAlmostEqual(m.frac(15), 0.15)
        self.assertAlmostEqual(m.frac(0.15), 0.15)
        self.assertAlmostEqual(m.frac(1), 0.01)

    def test_revenue_suffixes(self):
        p = m.Parse()
        self.assertEqual(p.num("$2.5B", "revenue"), 2.5e9)
        self.assertEqual(p.num("40M", "revenue"), 4e7)

    def test_file_date_order_decided_once_and_ambiguity_flagged(self):
        p = m.Parse()
        rows = [{"close_date": "04/03/2026"}, {"close_date": "25/03/2026"}]
        p.prescan(rows, ["close_date"])
        self.assertEqual(p.date("04/03/2026", "close_date"), dt.date(2026, 3, 4))   # whatever the row order
        q = m.Parse()
        q.prescan([{"start_date": "04/03/2026"}, {"start_date": "05/06/2026"}], ["start_date"])
        self.assertEqual((q.checks[0]["basis"], q.checks[0]["dates_affected"]), ("assumed", 2))

    def test_one_odd_date_does_not_flip_a_file(self):
        def read(*vals):
            p = m.Parse()
            p.prescan([{"close_date": v} for v in vals], ["close_date"])
            return [p.date(v, "close_date") for v in vals], p.mixed_dates()
        got, mixed = read("31/02/2026", "03/25/2026", "04/05/2026")       # an impossible first row
        self.assertEqual((got, mixed), ([None, dt.date(2026, 3, 25), dt.date(2026, 4, 5)], []))
        for vals in (("25/03/2026", "03/25/2026", "03/26/2026", "04/05/2026"), ("03/26/2026", "03/25/2026", "25/03/2026", "04/05/2026")):      # 2 against 1
            got, mixed = read(*vals)
            self.assertEqual((got[-1], mixed), (dt.date(2026, 4, 5), ["close_date"]))     # the majority, in any row order
        self.assertEqual(read("25/03/2026", "26/03/2026", "04/05/2026")[0][-1], dt.date(2026, 5, 4))

    def test_lock_values_and_rep_status(self):
        for v in ("yes", "house", "partner", "1", "x"):
            self.assertTrue(m.truthy(v), v)
        for v in ("", "no", "False", "0"):
            self.assertFalse(m.truthy(v), v)
        for v in ("Resigned", "On leave", "Terminated", "Inactive", "Leaving", "no"):
            self.assertFalse(m.is_active(v), v)
        self.assertTrue(m.is_active("Active"))

    def test_country_names_and_us_zip(self):
        rows = [{"account_id": "A", "owner": "R", "country": "United States", "zip": "2139"},
                {"account_id": "B", "owner": "R", "country": "usa", "zip": "94105"},
                {"account_id": "C", "owner": "R", "country": "Narnia"}]
        accts, _ = m.clean_accounts(rows, m.Parse(), set())
        self.assertEqual([accts[x]["raw"]["country"] for x in "ABC"], ["US", "US", "NARNIA"])
        self.assertEqual(accts["A"]["raw"]["zip"], "02139")


class CleanAndRollUp(unittest.TestCase):
    def test_duplicates_by_id_and_domain(self):
        rows = [acct("A1", "R1", 10, domain="a.example"), acct("A1", "R1", 10, domain="a.example"),
                acct("A2", "", 10, domain="www.a.example"), acct("A3", "R2", 10, domain="b.example")]
        accts, dq = m.clean_accounts([m.canon(r) for r in rows], m.Parse(), set())
        self.assertEqual(sorted(accts), ["A1", "A3"])
        self.assertEqual((dq["duplicate_ids"], dq["duplicate_domains"]), (1, 1))

    def test_grandchild_rolls_to_top_parent_and_loops_are_reported(self):
        rows = [acct("P", "R1", 100), acct("C", "R2", 10, parent_account_id="P"),
                acct("G", "R3", 5, parent_account_id="C"), acct("X", "R1", 5, parent_account_id="NOPE"),
                acct("L1", "R1", 5, parent_account_id="L2"), acct("L2", "R1", 5, parent_account_id="L1")]
        accts, _ = m.clean_accounts([m.canon(r) for r in rows], m.Parse(), set())
        fams, info = m.roll_up(accts)
        self.assertEqual(sorted(a["id"] for a in fams["P"]), ["C", "G", "P"])
        self.assertEqual(info["parent_not_in_file"], 1)
        self.assertGreaterEqual(info["parent_loops"], 1)

    def test_duplicate_survivor_prefers_owner_and_flags_conflicts(self):
        rows = [{"account_id": "X1", "domain": "x.example"}, {"account_id": "X2", "domain": "x.example", "owner": "R1"},
                {"account_id": "Y1", "domain": "y.example", "owner": "R1"},
                {"account_id": "Y2", "domain": "y.example", "owner": "R2", "industry": "SaaS"}]
        for order in (rows, rows[::-1]):
            accts, dq = m.clean_accounts(order, m.Parse(), set())
            self.assertEqual(sorted(accts), ["X2", "Y2"])      # owner first, then the most complete row
            self.assertEqual(dq["owner_conflicts"][0]["owners"], ["R1", "R2"])

    def test_subsidiary_sharing_parent_domain_is_kept_and_merged_row_keeps_its_lock(self):
        rows = [acct("P", "R1", 100, domain="p.example"), acct("C", "R1", 10, domain="p.example", parent_account_id="P"),
                acct("D1", "R1", 10, domain="d.example", open_pipeline=0),
                acct("D2", "", 10, domain="d.example", open_pipeline=5000)]
        accts, dq = m.clean_accounts([m.canon(r) for r in rows], m.Parse(), {"D2"})
        self.assertEqual(sorted(accts), ["C", "D1", "P"])
        self.assertEqual(dq["merged_ids"], {"D2": "D1"})
        self.assertEqual(accts["D1"]["pipeline"], 5000)
        self.assertTrue(accts["D1"]["locked"])

    def test_scores_on_a_0_to_1_scale_are_rescaled(self):
        p = m.Parse()
        rows = [acct("A1", "R1", 10, fit_score=0.8, engagement=0.9), acct("A2", "R1", 10, fit_score=0.2, engagement=0.1)]
        accts, _ = m.clean_accounts([m.canon(r) for r in rows], p, set())
        self.assertEqual(accts["A1"]["fit"], 80)
        self.assertEqual((accts["A1"]["eng"], accts["A2"]["eng"]), ("high", "low"))
        self.assertEqual(len(p.notes), 2)

    def test_potential_proxy_is_scaled_and_labelled(self):
        rows = [acct("A1", "R1", 2000, employees=100), acct("A2", "R1", 4000, employees=200),
                {"account_id": "A3", "owner": "R1", "employees": "300"}]
        accts, _ = m.clean_accounts([m.canon(r) for r in rows], m.Parse(), set())
        m.potentials(accts, CFG)
        self.assertEqual(accts["A3"]["potential"], 6000)   # 20 per employee, from the supplied rows
        self.assertTrue(accts["A3"]["pot_src"].startswith("proxy"))
        self.assertEqual(accts["A1"]["pot_src"], "supplied")


class Balance(unittest.TestCase):
    def test_group_stats_worked_example(self):
        s = m.group_stats([100, 100, 100, 140], CFG)
        self.assertEqual(s["outside_band"], 1)          # 140 / 110 = +27%
        self.assertAlmostEqual(s["cv"], 0.157, places=3)
        self.assertEqual(s["max_min"], 1.4)
        self.assertTrue(s["indicative"])
        self.assertEqual(s["verdict"], "rebalance")    # outside the band, though CV is fine

    def test_verdict_uses_band_and_max_min_not_only_cv(self):
        s = m.group_stats([100] * 9 + [145], CFG)       # CV is low, but one rep is far outside the band
        self.assertLess(s["cv"], CFG["cv_ok"])
        self.assertEqual(s["verdict"], "rebalance")

    def test_single_rep_group_is_not_assessed(self):
        self.assertEqual(m.group_stats([5], CFG)["verdict"], "not assessed (one rep)")

    def test_ramp_factor(self):
        start = dt.date(2026, 1, 1)
        self.assertEqual(m.ramp_factor(start, start, 6), 0.0)
        self.assertAlmostEqual(m.ramp_factor(start, start + dt.timedelta(days=91), 6), 0.498, places=2)
        self.assertEqual(m.ramp_factor(start, dt.date(2027, 1, 1), 6), 1.0)
        self.assertEqual(m.ramp_factor(None, start, 6), 1.0)


class Moves(unittest.TestCase):
    def book(self):
        rows = [acct("B1", "R2", 100)]
        for i in range(10):   # R1 holds twice R2's potential, in small accounts
            rows.append(acct(f"A{i:02d}", "R1", 20))
        rows[1]["open_pipeline"] = "5000"     # the smallest R1 account has an open deal
        rows[2]["locked"] = "yes"
        return rows

    def test_locked_and_pipeline_accounts_never_move_and_moves_stop_in_band(self):
        accts, units = units_from(self.book())
        reps, owners = reps_for(accts, ["R1", "R2"])
        cfg = dict(CFG, disruption_accounts_pct=50, disruption_potential_pct=50)
        moves, holds, stop, _, _ = moves_of(accts, units, reps, owners, cfg)
        moved = {x["account_id"] for x in moves}
        self.assertNotIn("A00", moved)
        self.assertNotIn("A01", moved)
        self.assertEqual(len(moves), 2)   # 200 vs 100 -> 160 vs 140 is inside the band
        self.assertEqual(stop["G"], "thresholds met")

    def test_disruption_budget_stops_moves(self):
        accts, units = units_from(self.book())
        reps, owners = reps_for(accts, ["R1", "R2"])
        moves, _, stop, _, _ = moves_of(accts, units, reps, owners)
        self.assertEqual(len(moves), 1)   # 10% of 11 companies = 1
        self.assertIn("disruption budget", stop["G"])

    def test_parent_and_child_move_together_with_handover_note(self):
        rows = [acct("B1", "R2", 100), acct("P", "R1", 40, arr=60000, engagement="low"),
                acct("C", "R1", 10, parent_account_id="P")] + [acct(f"A{i}", "R1", 50, open_pipeline=1) for i in range(3)]
        accts, units = units_from(rows)
        reps, owners = reps_for(accts, ["R1", "R2"])
        cfg = dict(CFG, disruption_accounts_pct=100, disruption_potential_pct=100)
        moves, _, _, _, _ = moves_of(accts, units, reps, owners, cfg)
        self.assertEqual(sorted((x["account_id"], x["company_id"]) for x in moves), [("C", "P"), ("P", "P")])
        self.assertEqual(moves[0]["handover_note"], "yes")
        self.assertIn("2 account(s) move together", moves[0]["reason"])

    def test_engaged_large_customer_is_locked(self):
        accts, units = units_from([acct("P", "R1", 40, arr=60000, engagement="high")])
        self.assertEqual(units["P"]["lock_reason"], "large customer with an active relationship")

    def test_split_subsidiary_rolls_up_unless_a_deal_is_open(self):
        rows = [acct("P", "R1", 100), acct("C1", "R2", 10, parent_account_id="P"),
                acct("C2", "R2", 10, parent_account_id="P", open_pipeline=900)]
        accts, units = units_from(rows)
        reps, owners = reps_for(accts, ["R1", "R2"])
        moves, holds, _, _, _ = moves_of(accts, units, reps, owners)
        self.assertEqual([(x["account_id"], x["to_rep"]) for x in moves if x["type"] == "roll-up"], [("C1", "R1")])
        self.assertEqual([x["account_id"] for x in holds], ["C2"])
        self.assertIn("hand over after the deal closes", holds[0]["reason"])


class MoveProperties(unittest.TestCase):
    """Seeded random books with held subsidiaries, locks and ramping reps."""

    def test_moves_only_ever_improve_balance(self):
        for seed in range(25):
            rng = random.Random(seed)
            reps_ids = [f"R{i}" for i in range(rng.randint(2, 6))]
            rows = []
            for i in range(rng.randint(15, 60)):
                o = rng.choice(reps_ids[:2]) if rng.random() < 0.5 else rng.choice(reps_ids)
                rows.append(acct(f"A{i:03d}", o, rng.randint(1, 50) * 10, engagement=rng.choice(["low", "medium", "high"]),
                                 open_pipeline=rng.choice([0, 0, 0, 500]), locked=rng.choice(["", "", "", "", "yes"]),
                                 arr=rng.choice([0, 0, 60000])))
            for j in range(rng.randint(0, 4)):   # subsidiaries owned by another rep, some with open deals
                rows.append(acct(f"S{j}", rng.choice(reps_ids), rng.randint(1, 80) * 10, parent_account_id=f"A00{j}",
                                 open_pipeline=rng.choice([0, 900])))
            accts, units = units_from(rows)
            ramp = {r: rng.choice([1.0, 1.0, 0.4]) for r in reps_ids}
            reps, owners = reps_for(accts, reps_ids, ramp=ramp)
            cfg = dict(CFG, disruption_accounts_pct=rng.choice([10, 30, 100]))
            moves, holds, stop, mid, final = moves_of(accts, units, reps, owners, cfg)

            def cv(own):
                vals = [m.book_accounts(r, accts, units, own)["potential"] for r in reps_ids]
                mean = sum(vals) / len(vals)
                return statistics.pstdev(vals) / mean if mean else 0
            self.assertLessEqual(cv(final), cv(mid) + 1e-9, seed)
            bal = [x for x in moves if x["type"] == "balance"]
            for x in bal:
                self.assertGreater(x["from_vs_mean"], 0, seed)
                self.assertLess(x["to_vs_mean"], 0, seed)
            locked = {a for a, v in accts.items() if v["locked"] or v["pipeline"] > 0}
            self.assertEqual({x["account_id"] for x in moves} & locked, set(), seed)
            ids = [x["account_id"] for x in moves if x["action"] == "move"]
            self.assertEqual(len(ids), len(set(ids)), seed)
            total = lambda own: sum(m.book_accounts(r, accts, units, own)["potential"] for r in reps_ids)
            self.assertAlmostEqual(total(final), total(owners), places=6)
            n_comp = len({accts[a]["root"] for a in accts if owners[a] in reps_ids})
            self.assertLessEqual(len({x["company_id"] for x in bal}), math.floor(n_comp * m.frac(cfg["disruption_accounts_pct"])) or 0)

    def test_ramping_rep_above_their_share_receives_nothing(self):
        rows = [acct(f"A{i}", "R1", 100) for i in range(10)] + [acct(f"B{i}", "R2", 100) for i in range(5)]
        accts, units = units_from(rows)
        reps, owners = reps_for(accts, ["R1", "R2"], ramp={"R2": 0.3})
        moves, _, stop, _, _ = moves_of(accts, units, reps, owners, dict(CFG, disruption_accounts_pct=100))
        self.assertEqual(moves, [])
        self.assertIn("ramp-adjusted share", stop["G"])

    def test_other_donors_are_tried(self):
        # R1 is the top donor but everything it holds is locked; R2 can still give to R3
        rows = ([acct(f"A{i}", "R1", 100, open_pipeline=1) for i in range(12)]
                + [acct(f"B{i}", "R2", 100) for i in range(11)] + [acct(f"C{i}", "R3", 100) for i in range(4)])
        accts, units = units_from(rows)
        reps, owners = reps_for(accts, ["R1", "R2", "R3"])
        moves, _, _, _, _ = moves_of(accts, units, reps, owners, dict(CFG, disruption_accounts_pct=100))
        self.assertTrue(moves)
        self.assertEqual({(x["from_rep"], x["to_rep"]) for x in moves}, {("R2", "R3")})


class Segments(unittest.TestCase):
    def test_naics_rolls_up_until_groups_carry_a_book(self):
        rows = [acct("A1", "R1", 60, naics="522320"), acct("A2", "R1", 50, naics="522291"),
                acct("A3", "R1", 30, naics="523920"), acct("A4", "R1", 30, naics="523999"),
                acct("A5", "R1", 5, naics="111110")]
        accts, units = units_from(rows)
        keys, raw = m.group_units(units, "naics", CFG, one_book=100)
        self.assertEqual(keys["A1"], "NAICS 522")      # 5223 + 5222 = 110, a full book at 3 digits
        self.assertEqual(keys["A3"], "Other")          # 5239 and 523 are only 60
        self.assertEqual(keys["A5"], "Other")
        self.assertEqual(raw["A5"], "NAICS 11")        # outcomes still see the group before it merges

    def deals(self, rate_a, rate_b, n=200, size=None):
        rng = random.Random(3)
        out = []
        for i in range(n):
            g = "a" if i % 2 else "b"
            out.append({"unit": f"u{i}", "won": rng.random() < (rate_a if g == "a" else rate_b),
                        "amount": size(g) if size else 100, "cycle": 30})
        return out

    def verdict(self, keys, deals, strata, measure="win_rate"):
        """One test through the real path: company records, prepare, permutation p-value, BH."""
        recs = m.company_records(deals, set())
        t = m.prepare_test(keys, recs, strata, measure, CFG)
        row = {"scope": "s", "dimension": "d", "tests": {measure: t}}
        m.score_tests([row], CFG)
        return row["outcomes"][measure]

    def test_strong_win_rate_gap_separates_and_noise_does_not(self):
        keys = {f"u{i}": ("a" if i % 2 else "b") for i in range(200)}
        self.assertEqual(self.verdict(keys, self.deals(0.6, 0.2), {})["verdict"], "separates")
        self.assertEqual(self.verdict(keys, self.deals(0.3, 0.3), {})["verdict"], "no clear difference")

    def test_size_composition_alone_does_not_separate_when_stratified(self):
        # group "a" is mostly big companies, so its deals are bigger; within each size stratum there's no gap
        keys, strata, deals = {}, {}, []
        rng = random.Random(5)
        for i in range(200):
            big = i < 100
            g = ("a" if i % 10 < 8 else "b") if big else ("b" if i % 10 < 8 else "a")
            keys[f"u{i}"], strata[f"u{i}"] = g, "big" if big else "small"
            deals.append({"unit": f"u{i}", "won": True, "amount": (1000 if big else 100) * rng.uniform(0.9, 1.1), "cycle": 30})
        self.assertEqual(self.verdict(keys, deals, {}, "deal_size")["verdict"], "separates")
        self.assertEqual(self.verdict(keys, deals, strata, "deal_size")["verdict"], "no clear difference")

    def test_tiny_groups_are_not_assessed(self):
        keys = {f"u{i}": ("a" if i % 2 else "b") for i in range(20)}
        self.assertEqual(self.verdict(keys, self.deals(0.9, 0.1, n=20), {})["verdict"], "not assessed")

    def test_one_label_per_company_so_its_deals_move_together(self):
        # 10 companies per group, 30 deals each: a deal-level shuffle would call this gap certain;
        # at company level 10 v 10 with mixed rates it must not be overstated
        keys, deals = {}, []
        rng = random.Random(2)
        for c in range(20):
            g = "a" if c % 2 else "b"
            keys[f"c{c}"] = g
            rate = rng.choice([0.1, 0.5])
            deals += [{"unit": f"c{c}", "won": rng.random() < rate, "amount": 100, "cycle": 30} for _ in range(30)]
        t = m.prepare_test(keys, m.company_records(deals, set()), {}, "win_rate", CFG)
        self.assertEqual(len(t["labels"]), 20)     # one label per company, not per deal

    def test_bh_worked_examples(self):
        self.assertEqual(m.bh_reject([0.04, 0.04, 0.04, 0.04, 0.045], 0.05), {0, 1, 2, 3, 4})
        p = [.001, .008, .039, .041, .042, .06, .074, .205, .212, .216]
        self.assertEqual(m.bh_reject(p, 0.05), {0, 1})
        self.assertEqual(m.bh_reject([0.5, 0.9], 0.05), set())
        self.assertEqual(m.bh_reject([], 0.05), set())

    def test_effect_under_the_floor_never_separates(self):
        keys = {f"u{i}": ("a" if i % 2 else "b") for i in range(4000)}
        rng = random.Random(9)
        deals = [{"unit": f"u{i}", "won": rng.random() < (0.36 if i % 2 else 0.30), "amount": 1, "cycle": 1} for i in range(4000)]
        v = self.verdict(keys, deals, {})
        self.assertLess(v["effect"], 0.10)
        self.assertEqual(v["verdict"], "no clear difference")

    def test_permutation_p_stops_early_and_is_never_zero(self):
        keys = {f"u{i}": ("a" if i % 2 else "b") for i in range(200)}
        t = m.prepare_test(keys, m.company_records(self.deals(0.3, 0.3), set()), {}, "win_rate", CFG)
        p = m.perm_p(t, random.Random(1), 1000, 10)
        self.assertGreater(p, 0)
        self.assertGreater(p, 10 / 1001)      # stopped at 10 hits, well before 1000 shuffles


class Capacity(unittest.TestCase):
    def reps(self):
        return {r: {"rep": r, "active": True, "quota": 1_000_000, "start": dt.date(2020, 1, 1), "ote": 220_000,
                    "ramp": 1.0} for r in ("R1", "R2")}

    def test_gap_and_hires(self):
        # hire_lead_months=0 reads each hiring line as a start date (the default 3 is tested in test_wiki_fixes)
        cfg = dict(CFG, expected_attainment=50, ramp_months=0, hire_lead_months=0)
        c = m.capacity(self.reps(), [], m.Parse(), cfg, dt.date(2026, 1, 1), 2_000_000)
        self.assertEqual(c["attainment"], 0.5)          # 50 read as 50%
        self.assertAlmostEqual(c["capacity"], 1_000_000, delta=1)
        self.assertEqual(c["gap"], 1_000_000)
        self.assertEqual(c["hires"][0]["hires_needed"], 2)    # 500K each from day one
        self.assertEqual(c["hires"][1]["hires_needed"], 3)    # 375K each from Q2
        self.assertEqual(c["quota_to_ote"], 4.55)
        self.assertEqual((c["hires"][0]["team_after"], c["hires"][0]["shows_gap_only"]), (4, True))   # 2 hires on 2 reps

    def test_attainment_one_or_more_is_a_percentage(self):
        # the percent rule: values of 1 or more are percentages (105 = 105%, 1 = 1%), under 1 fractions
        for given, read in ((105, 1.05), (1, 0.01), (0.85, 0.85)):
            cfg = dict(CFG, expected_attainment=given, ramp_months=0)
            self.assertEqual(m.capacity(self.reps(), [], m.Parse(), cfg, dt.date(2026, 1, 1), None)["attainment"], read)

    def test_wins_without_readable_amounts_leave_attainment_not_assessed(self):
        hist = [{"won": True, "rep": "R1", "amount": None, "date": dt.date(2025, 10, 1)}]
        c = m.capacity(self.reps(), hist, m.Parse(), dict(CFG, ramp_months=0), dt.date(2026, 1, 1), 2_000_000)
        self.assertTrue(c["status"].startswith("not assessed"))
        self.assertNotIn("capacity", c)

    def test_not_assessed_without_attainment_or_quota(self):
        c = m.capacity(self.reps(), [], m.Parse(), CFG, dt.date(2026, 1, 1), 2_000_000)
        self.assertTrue(c["status"].startswith("not assessed"))
        reps = {"R1": {"rep": "R1", "active": True, "quota": None, "start": None, "ote": None, "ramp": 1.0}}
        self.assertTrue(m.capacity(reps, [], m.Parse(), CFG, dt.date(2026, 1, 1), 1).get("status").startswith("not assessed"))

    def test_no_attrition_by_default(self):
        cfg = dict(CFG, expected_attainment=100, ramp_months=12)
        c = m.capacity(self.reps(), [], m.Parse(), cfg, dt.date(2026, 1, 1), 3_000_000)
        self.assertEqual(c["capacity"], 2_000_000)
        self.assertEqual(c["attrition"]["expected_departures"], 0)
        self.assertEqual(c["attrition"]["capacity_lost"], 0)
        self.assertEqual(c["hires"][0]["backfills"], 0)

    def test_attrition_removes_departed_share_and_backfill_ramp(self):
        # 2 reps, 50% a year leave: one departure spread evenly over 12 months; each backfill starts
        # the month its rep leaves and ramps linearly over 12 months. Worked by hand: $353,588 lost.
        # backfill_lead_months=0: the backfill starts the month the rep leaves (the default 3 is tested elsewhere)
        cfg = dict(CFG, expected_attainment=100, ramp_months=12, rep_attrition_pct=50, backfill_lead_months=0)
        c = m.capacity(self.reps(), [], m.Parse(), cfg, dt.date(2026, 1, 1), 3_000_000)
        self.assertEqual(c["attrition"]["expected_departures"], 1.0)
        self.assertAlmostEqual(c["attrition"]["capacity_lost"], 353_588, delta=50)   # whole-day dates
        self.assertAlmostEqual(c["capacity"], 2_000_000 - 353_588, delta=50)
        h = c["hires"][0]
        self.assertEqual(h["backfills"], 1)
        self.assertEqual(h["hires_needed"], h["hires_for_gap"] + 1)

    def test_backfills_counted_even_when_capacity_covers_the_target(self):
        cfg = dict(CFG, expected_attainment=100, ramp_months=0, rep_attrition_pct=50)
        c = m.capacity(self.reps(), [], m.Parse(), cfg, dt.date(2026, 1, 1), 1_000_000)
        self.assertEqual(c["status"], "covered")
        self.assertEqual(c["attrition"]["backfills"], 1)

    def test_quota_overassignment(self):
        cfg = dict(CFG, expected_attainment=100, ramp_months=0)
        c = m.capacity(self.reps(), [], m.Parse(), cfg, dt.date(2026, 1, 1), 1_600_000)
        self.assertEqual(c["quota_to_target"], 1.25)     # 2M of quota against a 1.6M target

    def test_attainment_from_trailing_wins(self):
        hist = [{"won": True, "rep": "R1", "amount": 800_000, "date": dt.date(2025, 10, 1)},
                {"won": True, "rep": "R2", "amount": 600_000, "date": dt.date(2025, 10, 1)},
                {"won": True, "rep": "R2", "amount": 900_000, "date": dt.date(2023, 1, 1)}]   # too old
        c = m.capacity(self.reps(), hist, m.Parse(), dict(CFG, ramp_months=0), dt.date(2026, 1, 1), None)
        self.assertEqual(c["attainment"], 0.7)
        self.assertIn("gap not assessed", c["status"])


def run(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = m.main(list(args))
    return code, buf.getvalue()


class EdgeCases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, rows):
        path = os.path.join(self.d, name)
        with open(path, "w", newline="") as fh:
            if rows:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            else:
                fh.write("account_id,owner\n")
        return path

    def test_empty_accounts_exit_1_with_json(self):
        code, out = run("--accounts", self.write("a.csv", []), "--out", os.path.join(self.d, "o"))
        self.assertEqual(code, 1)
        self.assertIn("error", json.loads(out))

    def test_missing_owner_column_exit_1(self):
        code, out = run("--accounts", self.write("a.csv", [{"account_id": "A1", "employees": "10"}]),
                        "--out", os.path.join(self.d, "o"))
        self.assertEqual(code, 1)
        self.assertIn("owner", json.loads(out)["error"])

    def test_bad_as_of_and_bad_segment_by(self):
        a = self.write("a.csv", [acct("A1", "R1", 10)])
        self.assertEqual(run("--accounts", a, "--as-of", "soon", "--out", os.path.join(self.d, "o"))[0], 1)
        self.assertEqual(run("--accounts", a, "--segment-by", "vibes", "--out", os.path.join(self.d, "o"))[0], 1)

    def test_minimal_file_runs_and_marks_not_assessed(self):
        rows = [{"Account ID": f"A{i}", "Account Owner": f"R{i % 3}", "Headcount": "51-200"} for i in range(12)]
        out = os.path.join(self.d, "o")
        code, _ = run("--accounts", self.write("a.csv", rows), "--as-of", "Dec 1, 2026", "--out", out)
        self.assertEqual(code, 0)
        with open(os.path.join(out, "report.md")) as fh:
            rep = fh.read()
        self.assertIn("Not assessed:", rep)
        self.assertIn("no history file", rep)
        self.assertIn("potential is an index, not money", rep)
        self.assertNotIn("None", rep)
        for f in ("segment_options.csv", "balance_scorecard.csv", "moves.csv", "before_after.csv", "territories_summary.json"):
            self.assertTrue(os.path.exists(os.path.join(out, f)), f)

    def test_parent_loop_does_not_crash(self):
        rows = [acct("L1", "R1", 10, parent_id="L2"), acct("L2", "R1", 10, parent_id="L1"), acct("A1", "R2", 10)]
        out = os.path.join(self.d, "o")
        self.assertEqual(run("--accounts", self.write("a.csv", rows), "--as-of", "2026-12-01", "--out", out)[0], 0)
        with open(os.path.join(out, "territories_summary.json")) as fh:
            s = json.load(fh)
        self.assertEqual((s["data"]["companies"], s["data"]["parent_loops"]), (3, 2))   # left unrolled

    def test_no_owners_exit_1(self):
        rows = [{"account_id": "A1", "owner": "", "employees": "10"}]
        code, out = run("--accounts", self.write("a.csv", rows), "--out", os.path.join(self.d, "o"))
        self.assertEqual(code, 1)
        self.assertIn("no active rep", json.loads(out)["error"])

    def test_history_status_column_and_missing_columns(self):
        accts = [acct(f"A{i}", "R1", 10) for i in range(4)]
        hist = [{"account_id": "A1", "status": "Closed Won"}, {"account_id": "A2", "status": "Closed-Lost"},
                {"account_id": "A3", "status": "Negotiation"}]
        reps = [{"rep": "R1", "quota": "100000", "active": "yes"}]
        out = os.path.join(self.d, "o")
        self.assertEqual(run("--accounts", self.write("a.csv", accts), "--history", self.write("h.csv", hist),
                             "--reps", self.write("r.csv", reps), "--as-of", "2026-12-01", "--out", out)[0], 0)
        with open(os.path.join(out, "territories_summary.json")) as fh:
            d = json.load(fh)["data"]
        self.assertEqual(d["closed_deals"], 2)
        self.assertEqual(d["unknown_statuses_as_open"], {"Negotiation": 1})
        joined = " ".join(d["not_assessed"])
        self.assertIn("no amount column", joined)
        self.assertIn("ramp for R1 (no start date", joined)

    def test_cp1252_file_is_read(self):
        path = os.path.join(self.d, "a.csv")
        with open(path, "w", encoding="cp1252") as fh:
            fh.write("account_id,account_name,owner,employees\nA1,Caf\u00e9 Ltd,R1,50\nA2,Other,R2,60\n")
        self.assertEqual(run("--accounts", path, "--as-of", "2026-12-01", "--out", os.path.join(self.d, "o"))[0], 0)

    def test_unmatched_lock_ids_are_reported(self):
        a = self.write("a.csv", [acct(f"A{i}", "R1" if i < 3 else "R2", 10) for i in range(6)])
        locks = os.path.join(self.d, "l.csv")
        with open(locks, "w") as fh:
            fh.write("AccountId\nA1\nNOPE\n")
        out = os.path.join(self.d, "o")
        self.assertEqual(run("--accounts", a, "--locks", locks, "--as-of", "2026-12-01", "--out", out)[0], 0)
        with open(os.path.join(out, "report.md")) as fh:
            rep = fh.read()
        self.assertIn("Locks applied: 1", rep)
        self.assertIn("NOPE", rep)

    def test_xlsx_input(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Account ID", "Account Owner", "Employees", "Potential"])
        for i in range(6):
            ws.append([f"A{i}", "R1" if i < 3 else "R2", 150, 1000 * (i + 1)])
        path = os.path.join(self.d, "a.xlsx")
        wb.save(path)
        out = os.path.join(self.d, "o")
        self.assertEqual(run("--accounts", path, "--as-of", "2026-12-01", "--out", out)[0], 0)
        with open(os.path.join(out, "territories_summary.json")) as fh:
            self.assertEqual(json.load(fh)["data"]["companies"], 6)

    def test_custom_config_band_as_fraction(self):
        rows = [acct(f"A{i}", "R1" if i < 7 else "R2", 10) for i in range(12)]   # 7 vs 5: +/-17%
        cfg = os.path.join(self.d, "c.json")
        with open(cfg, "w") as fh:
            json.dump({"band_pct": 0.25, "balance_on": "tier_weighted"}, fh)
        out = os.path.join(self.d, "o")
        self.assertEqual(run("--accounts", self.write("a.csv", rows), "--config", cfg, "--as-of", "2026-12-01", "--out", out)[0], 0)
        with open(os.path.join(out, "territories_summary.json")) as fh:
            s = json.load(fh)
        self.assertEqual(s["balance_on"], "tier_weighted")
        self.assertEqual(s["balance"]["before"]["Mid-market"]["outside_band"], 0)   # inside ±25%, outside ±15%
        self.assertEqual(s["moves"]["balance"], 0)

    def go(self, rows, *extra, cfg=None, reps=None):
        args = ["--accounts", self.write("a.csv", rows), "--as-of", "2026-12-01", "--out", os.path.join(self.d, "o")]
        if cfg is not None:
            path = os.path.join(self.d, "c.json")
            with open(path, "w") as fh:
                json.dump(cfg, fh)
            args += ["--config", path]
        if reps is not None:
            args += ["--reps", self.write("r.csv", reps)]
        code, out = run(*args, *extra)
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.d, "o", "territories_summary.json")) as fh:
            s = json.load(fh)
        with open(os.path.join(self.d, "o", "report.md")) as fh:
            return s, fh.read()

    def test_hires_past_one_and_a_half_teams_are_the_gap_not_a_plan(self):
        rows = [acct(f"A{i}", f"R{i % 4}", 100 + i) for i in range(40)]
        reps = [{"rep": f"R{i}", "role": "AE", "quota": 100000, "start_date": "2020-01-01"} for i in range(4)]
        cfg = {"target": 480000, "expected_attainment": 100, "ramp_months": 0, "hire_lead_months": 0}
        s, report = self.go(rows, cfg=cfg, reps=reps)                    # 1 hire closes it: an ordinary plan
        self.assertFalse(s["capacity"]["hires"][0]["shows_gap_only"])
        self.assertIn("Hire 1 rep", report)
        # 3 hires on 4 reps (7, past 6): with quotas at 0.8x of target or more
        s, report = self.go(rows, cfg={**cfg, "target": 500000, "expected_attainment": 50}, reps=reps)
        h = s["capacity"]["hires"][0]
        self.assertGreater(h["team_after"], 6)
        self.assertTrue(h["shows_gap_only"])
        self.assertFalse(h["exceeds_team_multiple"])
        self.assertNotRegex(report, r"\*\* Hire \d|Hire \d+ reps? ")
        self.assertIn("Check the target, the quotas and the ramp", report)
        self.assertIn(f"would take the team from 4 to {h['team_after']}", report)

    def test_a_group_left_outside_its_band_says_so_beside_the_reason(self):
        rows = [acct(f"A{i}", "R1" if i < 30 else "R2", 100) for i in range(40)]
        s, report = self.go(rows)
        left = next(iter(s["balance"]["after"].values()))["outside_band"]
        self.assertGreater(left, 0)
        line = next(x for x in report.splitlines() if "Where each group stopped" in x)
        self.assertIn(f"so {left} of 2 reps are still outside the band after these moves", line)

    def test_a_role_list_cut_short_says_how_many_more(self):
        rows = [acct(f"A{i}", f"R{i % 12}", 100 + i) for i in range(60)]
        reps = [{"rep": f"R{i}", "role": "Closer" if i else "AE", "quota": 100000, "start_date": "2020-01-01"} for i in range(12)]
        _, report = self.go(rows, cfg={"target": 1200000, "expected_attainment": 100}, reps=reps)
        line = next(x for x in report.splitlines() if "Capacity for the next 12 months" in x)
        self.assertIn("1 in a quota-carrying role (AE, AM) and 11 whose role is blank or not one of those", line)
        self.assertIn("and 3 more", line)

    def test_a_target_below_last_years_bookings_is_named(self):
        rows = [acct(f"A{i}", f"R{i % 3}", 100 + i) for i in range(30)]
        reps = [{"rep": f"R{i}", "role": "AE", "quota": 100000, "start_date": "2020-01-01"} for i in range(3)]
        hist = [{"deal_id": f"D{i}", "account_id": f"A{i}", "owner": f"R{i % 3}", "amount": 50000, "status": "won",
                 "close_date": "2026-06-01"} for i in range(9)]
        s, report = self.go(rows, "--history", self.write("h.csv", hist), cfg={"target": 400000, "expected_attainment": 50},
                            reps=reps)
        self.assertIn("The target is below the 450,000 these reps booked", report.replace("$", ""))

    def off_rows(self, cfg=None, house=False):
        """A Mid-market owner holding SMB companies, with four SMB reps to take them."""
        rows = [acct(f"S{i}", f"SMB{i % 4}", 20 + i % 5, employees=20, open_pipeline=0) for i in range(40)]
        rows += [acct(f"M{i}", f"MM{i % 2}", 400 + i) for i in range(20)]
        rows += [acct(f"X{i:02d}", "House" if house else "MM0", 20, employees=20, open_pipeline=5000 if i == 0 else 0) for i in range(12)]
        rows += [acct(f"H{i:02d}", "House", 400 + i) for i in range(30)] if house else []
        reps = [{"rep": r, "role": "AE", "quota": 100000, "segment": seg, "start_date": "2020-01-01"}
                for r, seg in [(f"SMB{i}", "SMB") for i in range(4)] + [("MM0", "Mid-market"), ("MM1", "Mid-market")]]
        if house:
            reps.append({"rep": "House", "role": "", "quota": "", "segment": "", "start_date": "2020-01-01"})
        s, report = self.go(rows, cfg=cfg, reps=reps)
        with open(os.path.join(self.d, "o", "moves.csv"), newline="") as fh:
            return s, report, [r for r in csv.DictReader(fh) if r["type"] == "off-segment" and r["account_id"][0] == "X"]

    def test_off_segment_suggestions_are_spread_and_locked_ones_wait(self):
        s, report, off = self.off_rows()
        self.assertEqual(len(off), 12)
        per = [sum(r["to_rep"] == f"SMB{i}" for r in off) for i in range(4)]
        self.assertLess(max(per), 12, per)                               # not all on one rep
        self.assertGreaterEqual(sum(n > 0 for n in per), 3, per)
        givers = {m["from_rep"] for m in s["moves"].get("list", []) if m.get("type") == "balance"}
        self.assertFalse(givers & {r["to_rep"] for r in off})
        self.assertIn("not while it is locked (open pipeline)", next(r for r in off if r["account_id"] == "X00")["reason"])
        rec = next(x for x in report.splitlines() if "off-segment compan" in x and x.startswith("- **"))
        self.assertIn("Move 11 off-segment companies", rec)
        self.assertIn("1 more waits until the open deal closes", rec)

    def test_a_house_owners_companies_wait_for_the_decision_on_that_owner(self):
        s, report, off = self.off_rows(house=True)
        self.assertEqual(s["balance"]["house_owners"] and [h if isinstance(h, str) else h["rep"] for h in s["balance"]["house_owners"]],
                         ["House"])
        self.assertTrue(all("only if House's companies are to change hands" in r["reason"] for r in off))
        self.assertNotRegex(report, r"Move \d+ off-segment")             # the decision item alone speaks for them
        self.assertIn("suggests a rep for the 12 outside the owner's segment", report)

    def test_share_keys_follow_the_percent_rule(self):
        rows = [acct(f"A{i}", f"R{i % 3}", 100 + i) for i in range(30)]
        s80, _ = self.go(rows, cfg={"min_coverage": 80, "staff_share": 70})
        s08, _ = self.go(rows, cfg={"min_coverage": 0.8, "staff_share": 0.7})
        self.assertEqual(s80["config"]["min_coverage"], 0.8)
        self.assertEqual(s80["segments"]["primary"], s08["segments"]["primary"])
        self.assertEqual(s80["segments"]["primary"], "size_band")

    def test_metro_and_time_zone_are_assessed_when_present(self):
        rows = [acct(f"A{i}", f"R{i % 3}", 100, msa=["Metro A", "Metro B"][i % 2], tz="UTC-5") for i in range(30)]
        s, report = self.go(rows)
        dims = {o["dimension"]: o for o in s["segments"]["options"]}
        self.assertEqual(dims["metro"]["coverage"], 1.0)
        self.assertEqual(dims["time_zone"]["coverage"], 1.0)
        self.assertNotIn("no metro column", report)
        self.assertIn("not assessed (no naics column)", report)

    def test_balance_on_pipeline_says_pipeline_accounts_are_locked(self):
        rows = [acct(f"A{i}", "R1" if i < 20 else "R2", 100, open_pipeline=1000 if i < 15 else 0) for i in range(30)]
        s, report = self.go(rows, cfg={"balance_on": "pipeline"})
        self.assertIn("accounts with open pipeline are locked by rule", report)
        self.assertEqual(s["moves"]["balance"], 0)

    def test_named_tier_needs_twenty_companies(self):
        rows = [acct(f"A{i}", f"R{i % 2}", 1000 if i == 0 else 10) for i in range(12)]
        s, report = self.go(rows)
        self.assertFalse(s["segments"]["named_tier_needed"])
        self.assertIn("Named tier: not assessed (fewer than 20 companies", report)

    def test_two_reps_with_no_accounts_are_still_assessed(self):
        rows = [acct(f"A{i}", "R1", 100) for i in range(10)]
        roster = [{"rep": r, "segment": "Mid-market", "active": "yes", "quota": "1000000", "start_date": "2020-01-01"}
                  for r in ("R1", "R2", "R3")]
        s, _ = self.go(rows, reps=roster)
        g = s["balance"]["before"]["Mid-market"]
        self.assertEqual(g["reps"], 3)
        self.assertEqual(g["verdict"], "rebalance")
        self.assertGreater(s["moves"]["balance"], 0)

    def test_customer_count_and_concentrated_book(self):
        rows = [acct("BIG", "R1", 900, arr=10), acct("S1", "R1", 100), acct("C1", "R2", 500, arr=5),
                acct("C2", "R2", 500, arr=5)]
        s, report = self.go(rows)
        with open(os.path.join(self.d, "o", "balance_scorecard.csv"), newline="") as fh:
            sc = {r["rep"]: r for r in csv.DictReader(fh)}
        self.assertEqual((sc["R1"]["customers"], sc["R2"]["customers"]), ("1", "2"))
        self.assertEqual((sc["R1"]["largest_company_share"], sc["R2"]["largest_company_share"]), ("90%", "50%"))
        self.assertEqual((sc["R1"]["concentrated"], sc["R2"]["concentrated"]), ("yes", "yes"))
        self.assertIn("named-account owner or a co-owner", report)
        rows.append(acct("C3", "R2", 500))   # R2: 500 / 1500 = 33%, under 40%
        s, _ = self.go(rows)
        with open(os.path.join(self.d, "o", "balance_scorecard.csv"), newline="") as fh:
            sc = {r["rep"]: r for r in csv.DictReader(fh)}
        self.assertEqual(sc["R2"]["concentrated"], "")

    def test_off_segment_without_a_rep_in_the_group_is_listed_separately(self):
        rows = [acct(f"A{i}", "R1" if i % 2 else "R2", 100) for i in range(20)] + [acct("BIG", "R1", 100, employees=5000)]
        s, report = self.go(rows)
        with open(os.path.join(self.d, "o", "moves.csv"), newline="") as fh:
            review = [r for r in csv.DictReader(fh) if r["action"] == "review"]
        self.assertEqual([(r["account_id"], r["type"]) for r in review], [("BIG", "off-segment, no rep in group")])
        self.assertNotIn("Move the 1 off-segment", report)


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "territory_accounts.csv")), "sample data not generated")
class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "r")
        args = ["--accounts", os.path.join(SAMPLE, "territory_accounts.csv"),
                "--reps", os.path.join(SAMPLE, "territory_reps.csv"),
                "--history", os.path.join(SAMPLE, "territory_history.csv"),
                "--target", "30000000", "--as-of", "2026-12-01"]
        p = subprocess.run([sys.executable, os.path.join(HERE, "territories.py")] + args + ["--out", cls.out],
                           capture_output=True, text=True)
        assert p.returncode == 0, p.stderr + p.stdout
        cls.out2 = os.path.join(cls.tmp.name, "r2")
        p = subprocess.run([sys.executable, os.path.join(HERE, "territories.py")] + args +
                           ["--segment-by", "region", "--out", cls.out2], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr + p.stdout
        with open(os.path.join(cls.out, "territories_summary.json")) as fh:
            cls.s = json.load(fh)
        with open(os.path.join(cls.out, "report.md")) as fh:
            cls.report = fh.read()
        with open(os.path.join(cls.out, "moves.csv"), newline="") as fh:
            cls.moves = list(csv.DictReader(fh))
        with open(os.path.join(cls.out, "balance_scorecard.csv"), newline="") as fh:
            cls.score = {r["rep"]: r for r in csv.DictReader(fh)}
        with open(os.path.join(SAMPLE, "territory_accounts.csv"), newline="") as fh:
            cls.accounts = list(csv.DictReader(fh))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_overloaded_rep_found_in_a_full_peer_group(self):
        r = self.score["R03"]
        self.assertEqual(r["in_band"], "no")
        self.assertGreaterEqual(int(r["potential_vs_peer_mean"].strip("%+")), 30)
        self.assertEqual(r["peer_group_indicative"], "")      # Mid-market has 10 active reps
        self.assertEqual(self.score["R11"]["peer_group_indicative"], "yes")
        self.assertTrue(self.s["balance"]["before"]["Mid-market"]["outside_band"] >= 1)
        self.assertEqual(self.s["balance"]["after"]["Mid-market"]["outside_band"], 0)

    def test_segmentation_finds_size_then_industry_in_enterprise(self):
        seg = self.s["segments"]
        self.assertEqual(seg["primary"], "size_band")
        self.assertEqual(seg["secondary"], {"scope": "size_band = Enterprise", "dimension": "industry"})
        row = next(o for o in seg["options"] if o["scope"] == "size_band = Enterprise" and o["dimension"] == "industry")
        wr = row["outcomes"]["win_rate"]["by_group"]
        self.assertEqual(max(wr, key=wr.get), "Fintech")
        for scope in ("size_band = Startups", "size_band = Mid-market"):
            row = next(o for o in seg["options"] if o["scope"] == scope and o["dimension"] == "industry")
            self.assertNotEqual(row["outcomes"]["win_rate"]["verdict"], "separates", scope)

    def test_open_pipeline_and_locked_accounts_never_move(self):
        pipe = {a["account_id"] for a in self.accounts if float(a["open_pipeline"] or 0) > 0 or a["locked"]}
        moved = {mv["account_id"] for mv in self.moves if mv["action"] == "move"}
        self.assertEqual(moved & pipe, set())
        self.assertTrue(any(mv["from_rep"] == "R03" for mv in self.moves if mv["type"] == "balance"))

    def test_before_after_conserves_potential_and_counts_roll_ups_once(self):
        with open(os.path.join(self.out, "before_after.csv"), newline="") as fh:
            ba = {r["rep"]: r for r in csv.DictReader(fh)}
        self.assertEqual(sum(int(r["potential_change"]) for r in ba.values()), 0)
        net = {}
        for mv in self.moves:
            if mv["action"] == "move":
                net[mv["from_rep"]] = net.get(mv["from_rep"], 0) - float(mv["potential"])
                net[mv["to_rep"]] = net.get(mv["to_rep"], 0) + float(mv["potential"])
        for rep, r in ba.items():   # each rep's change is exactly what moves.csv sends in and out
            self.assertAlmostEqual(int(r["potential_change"]), net.get(rep, 0), delta=2, msg=rep)
        moved = sum(1 for mv in self.moves if mv["action"] == "move")
        shift = sum(abs(int(r["accounts_after"]) - int(r["accounts_before"])) for r in ba.values())
        self.assertLessEqual(shift, 2 * moved)
        self.assertEqual(self.s["data"]["history_rows_unmatched"], 0)   # merged IDs still match

    def test_split_parent_child_is_rolled_up_or_held(self):
        rolls = [mv for mv in self.moves if mv["type"] == "roll-up"]
        self.assertGreaterEqual(sum(1 for mv in rolls if mv["action"] == "move"), 3)
        held = [mv for mv in rolls if mv["action"] == "hold"]
        self.assertEqual(len(held), 1)
        self.assertIn("open deal", held[0]["reason"])
        self.assertTrue(any(mv["handover_note"] == "yes" for mv in rolls))

    def test_data_checks_capacity_and_report_text(self):
        d = self.s["data"]
        self.assertEqual((d["duplicate_ids"], d["duplicate_domains"]), (3, 3))
        self.assertGreater(d["potential_proxy_accounts"], 0)
        # attainment counts only reps ramped for the whole trailing year (quota-attainment), which lifts the median
        # and closes the sample's thin gap; reps still ramping in the window are listed instead
        self.assertEqual(self.s["capacity"]["status"], "covered")
        self.assertIn("R10", self.s["capacity"]["ramping_in_window"])
        self.assertNotIn("R10", self.s["capacity"]["trailing_attainment"])
        self.assertIn("R23", self.s["rules_of_engagement"]["leaving_reps"])
        self.assertIn(m.NOT_WORKLOAD, self.report)
        self.assertNotIn("None", self.report)
        self.assertIsNone(re.search(r"\bnan\b|\binf\b", self.report))
        self.assertLessEqual(sum(1 for r in self.s["recommendations"] if r["when"] == "this week"), 3)

    def test_sample_coverage_uses_the_teams_own_win_rate(self):
        cov = self.s["pipeline_coverage"]
        self.assertEqual(cov["status"], "assessed")
        self.assertAlmostEqual(cov["required"], 1 / cov["win_rate"], delta=0.06)
        self.assertNotIn("3-5x", self.report)
        for r in self.score.values():
            if r["pipeline_coverage"] in ("low", "ok"):
                self.assertEqual(r["pipeline_coverage"] == "low",
                                 float(r["pipeline_x_remaining_target"]) < float(r["required_coverage"]), r["rep"])

    def test_segment_by_changes_peer_groups(self):
        with open(os.path.join(self.out2, "balance_scorecard.csv"), newline="") as fh:
            groups = {r["peer_group"] for r in csv.DictReader(fh)}
        self.assertTrue(groups <= {"NA", "EMEA", "APAC", "LATAM", "Other region"}, groups)
        self.assertNotIn("Mid-market", groups)

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([sys.executable, os.path.join(HERE, "territories.py"),
                            "--accounts", os.path.join(SAMPLE, "territory_accounts.csv"),
                            "--reps", os.path.join(SAMPLE, "territory_reps.csv"),
                            "--history", os.path.join(SAMPLE, "territory_history.csv"),
                            "--target", "30000000", "--as-of", "2026-12-01", "--out", t], capture_output=True, check=True)
            for f in ("moves.csv", "segment_options.csv", "report.md"):
                with open(os.path.join(t, f)) as a, open(os.path.join(self.out, f)) as b:
                    self.assertEqual(a.read(), b.read(), f)

    def sample_run(self, out, accounts=None, history=None, reps=None, *extra):
        args = ["--accounts", accounts or os.path.join(SAMPLE, "territory_accounts.csv"),
                "--reps", reps or os.path.join(SAMPLE, "territory_reps.csv"),
                "--history", history or os.path.join(SAMPLE, "territory_history.csv"),
                "--as-of", "2026-12-01", "--out", out, *extra]
        code, text = run(*args)
        self.assertEqual(code, 0, text)
        with open(os.path.join(out, "territories_summary.json")) as fh:
            return json.load(fh)

    def shuffled_copy(self, name, seed, path):
        with open(os.path.join(SAMPLE, name), newline="") as fh:
            rows = list(csv.DictReader(fh))
        cols = list(rows[0])
        random.Random(seed).shuffle(rows)
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        return path

    def test_row_order_never_changes_the_headline(self):
        with tempfile.TemporaryDirectory() as t:
            s = self.sample_run(os.path.join(t, "o"), self.shuffled_copy("territory_accounts.csv", 4, os.path.join(t, "a.csv")),
                                self.shuffled_copy("territory_history.csv", 5, os.path.join(t, "h.csv")),
                                self.shuffled_copy("territory_reps.csv", 6, os.path.join(t, "r.csv")), "--target", "30000000")
        for key in ("moves", "rules_of_engagement"):
            self.assertEqual(s[key], self.s[key], key)
        self.assertEqual(s["segments"]["primary"], self.s["segments"]["primary"])
        self.assertEqual(s["segments"]["secondary"], self.s["segments"]["secondary"])
        self.assertEqual(s["balance"], self.s["balance"])
        self.assertEqual(s["capacity"]["capacity"], self.s["capacity"]["capacity"])
        d0, d1 = self.s["data"], s["data"]
        self.assertEqual((d1["duplicate_ids"], d1["duplicate_domains"], d1["companies"]),
                         (d0["duplicate_ids"], d0["duplicate_domains"], d0["companies"]))

    def test_attributes_shuffled_within_size_bands_give_no_secondary(self):
        # the reviewer's attribute shuffle: geography and industry move across accounts of the same
        # size band, so no within-band dimension should separate win rate
        with open(os.path.join(SAMPLE, "territory_accounts.csv"), newline="") as fh:
            base = list(csv.DictReader(fh))
        cols = ["country", "state", "postal_code", "industry", "sub_industry", "naics", "use_case", "company_type"]

        def band(r):
            try:
                e = float(r["employees"])
            except ValueError:
                return "?"
            return 0 if e < 100 else 1 if e < 1000 else 2
        hits = 0
        with tempfile.TemporaryDirectory() as t:
            for seed in range(1, 11):
                rows = [dict(r) for r in base]
                rng = random.Random(seed)
                by = {}
                for i, r in enumerate(rows):
                    by.setdefault(band(r), []).append(i)
                for idx in by.values():
                    vals = [tuple(rows[i][c] for c in cols) for i in idx]
                    rng.shuffle(vals)
                    for i, v in zip(idx, vals):
                        rows[i].update(zip(cols, v))
                path = os.path.join(t, f"a{seed}.csv")
                with open(path, "w", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=list(base[0]))
                    w.writeheader()
                    w.writerows(rows)
                s = self.sample_run(os.path.join(t, f"o{seed}"), path)
                hits += bool(s["segments"]["secondary"])
        self.assertLessEqual(hits, 1, f"{hits}/10 attribute shuffles produced a secondary")

    def test_no_amount_column_leaves_capacity_not_assessed_and_no_hire_none(self):
        with open(os.path.join(SAMPLE, "territory_history.csv"), newline="") as fh:
            rows = list(csv.DictReader(fh))
        with tempfile.TemporaryDirectory() as t:
            h = os.path.join(t, "h.csv")
            cols = [c for c in rows[0] if c != "amount"]
            with open(h, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)
            out = os.path.join(t, "o")
            s = self.sample_run(out, None, h, None, "--target", "30000000")
            with open(os.path.join(out, "report.md")) as fh:
                report = fh.read()
        self.assertTrue(s["capacity"]["status"].startswith("not assessed"))
        self.assertNotIn("None", report)
        self.assertNotIn("$0 ", report.split("## Capacity")[1].split("##")[0])

    def test_secondary_builds_combined_peer_groups(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "o")
            s = self.sample_run(out, None, None, None, "--segment-by", "size_band,industry")
            with open(os.path.join(out, "balance_scorecard.csv"), newline="") as fh:
                groups = {r["peer_group"] for r in csv.DictReader(fh) if r["active"] == "yes"}
            with open(os.path.join(out, "report.md")) as fh:
                report = fh.read()
        combined = s["segments"]["combined_peer_groups"]
        self.assertTrue(combined)
        self.assertTrue(all(" / " in g for g in combined))
        self.assertTrue(set(combined) <= groups)
        self.assertIn("Combined peer groups", report)

    def test_off_segment_companies_are_listed_with_a_suggested_rep(self):
        review = [mv for mv in self.moves if mv["type"] == "off-segment"]
        total = sum(int(r["off_segment_companies"]) for r in self.score.values() if r["active"] == "yes")
        self.assertEqual(len({mv["company_id"] for mv in review}), total)
        self.assertTrue(all(mv["action"] == "review" and mv["to_rep"] for mv in review))

    def test_report_shows_history_range_labels_and_trailing_attainment(self):
        self.assertRegex(self.report, r"History used: 20\d\d-\d\d-\d\d to 20\d\d-\d\d-\d\d")
        self.assertIn("adapted from workload per capacity", self.report)
        self.assertIn("[pack default]", self.report)
        self.assertIn("not assessed (no metro column)", self.report)
        self.assertIn("Specialisation gain vs coverage cost", self.report)
        self.assertTrue(any(r["trailing_12m_bookings"] != "" for r in self.score.values()))

    def test_sample_shows_customers_concentration_attrition_and_quota_to_target(self):
        self.assertEqual(self.score["R15"]["concentrated"], "yes")
        self.assertTrue(all(r["customers"] != "" for r in self.score.values()))
        self.assertIn("Concentrated books", self.report)
        self.assertIn("no attrition assumed", self.report)
        self.assertIn("Quota assigned vs target", self.report)
        self.assertEqual(self.s["capacity"]["attrition"]["rate"], 0)

    def test_attrition_input_adds_backfills_to_the_hiring_lines(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = os.path.join(t, "c.json")
            with open(cfg, "w") as fh:
                json.dump({"rep_attrition_pct": 20}, fh)
            out = os.path.join(t, "o")
            s = self.sample_run(out, None, None, None, "--target", "30000000", "--config", cfg)
            with open(os.path.join(out, "report.md")) as fh:
                report = fh.read()
        at = s["capacity"]["attrition"]
        self.assertEqual((at["expected_departures"], at["backfills"]), (4.4, 5))   # 20% of 22 reps
        self.assertLess(s["capacity"]["capacity"], self.s["capacity"]["capacity"])
        self.assertIn("Attrition buffer: 20% of reps a year (your input", report)
        self.assertIn("+ 5 backfills", report)
        self.assertNotIn("None", report)


class Docs(unittest.TestCase):
    def test_every_default_is_documented_in_method(self):
        with open(os.path.join(HERE, "..", "references", "method.md"), encoding="utf-8") as fh:
            text = fh.read()
        missing = [k for k in m.DEFAULTS if f"`{k}`" not in text]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
