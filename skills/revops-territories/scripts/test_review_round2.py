#!/usr/bin/env python3
"""Regression tests from the second independent review (simulated companies, 2026-12-10).
Run: python3 -m unittest -q (from this folder).

1. Currency: the report printed "$" for a company whose amounts are in Canadian dollars.
2. Hiring: with quotas far under target the report recommended hundreds of hires for a small team.
3. House accounts: a no-quota, no-segment catch-all owner was balanced like an ordinary rep.
4. Disruption wording: "budget reached (10% of companies)" was printed when fewer had moved."""

import contextlib
import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import territories as T  # noqa: E402

DOLLAR_FIGURE = re.compile(r"\$\s?\d")


def quiet(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = T.main(argv)
    return code, buf.getvalue()


class Run(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def write(self, name, lines):
        path = os.path.join(self.d, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return path

    def run_main(self, accounts, reps=None, *args, code=0, cfg=None):
        argv = ["--accounts", self.write("accounts.csv", accounts), "--as-of", "2026-12-01",
                "--out", os.path.join(self.d, "out")]
        if reps:
            argv += ["--reps", self.write("reps.csv", reps)]
        if cfg is not None:
            path = os.path.join(self.d, "config.json")
            with open(path, "w") as fh:
                json.dump(cfg, fh)
            argv += ["--config", path]
        got, text = quiet(argv + list(args))
        self.assertEqual(got, code, text)
        return text

    def out(self, name):
        path = os.path.join(self.d, "out", name)
        if name.endswith(".json"):
            with open(path) as fh:
                return json.load(fh)
        if name.endswith(".csv"):
            with open(path, newline="") as fh:
                return list(csv.DictReader(fh))
        with open(path) as fh:
            return fh.read()


def book(owner, n, potential, arr=0):
    return [f"{owner}-{i},{owner},200,{potential},0,{arr}" for i in range(n)]


ACC_HEAD = "account_id,owner,employees,potential,open_pipeline,arr"
REPS = ["rep,segment,quota,start_date", "R1,Mid-market,100000,2020-01-01", "R2,Mid-market,100000,2020-01-01",
        "R3,Mid-market,100000,2020-01-01"]


# ---------- 1. currency ----------

class CurrencyHelpers(unittest.TestCase):
    def tearDown(self):
        T.CURRENCY.update(code=None, mixed=False)

    def test_cells_name_their_currency_by_sign_or_code(self):
        for v, want in (("CA$545,400", "CAD"), ("C$12", "CAD"), ("€1,200", "EUR"), ("£5", "GBP"),
                        ("CAD 545,400", "CAD"), ("1200 EUR", "EUR"), ("$1,200", None), ("1,200", None), ("", None)):
            self.assertEqual(T.cell_currency(v), want, v)

    def test_amounts_with_a_sign_or_code_are_read(self):
        p = T.Parse()
        for v, x in (("€1,200", 1200), ("£5", 5), ("CAD 545,400", 545400), ("1200 EUR", 1200), ("¥300", 300)):
            self.assertEqual(p.num(v, "arr"), x, v)
        self.assertEqual(p.fail["arr"], 0)
        self.assertIsNone(p.num("ZZ$5", "arr"))

    def test_resolve_order_flag_column_signs_mixed(self):
        rows = [{"arr": "CA$5", "currency": ""}, {"arr": "7"}]
        self.assertEqual(T.resolve_currency(rows)["code"], "CAD")
        self.assertEqual(T.resolve_currency(rows)["source"], "amount signs")
        self.assertEqual(T.resolve_currency([{"currency": "cad"}])["source"], "currency column")
        flag = T.resolve_currency(rows, "EUR")
        self.assertEqual((flag["code"], flag["source"], flag["conflict"]), ("EUR", "--currency", ["CAD"]))
        mixed = T.resolve_currency([{"currency": "CAD"}, {"currency": "USD"}])
        self.assertEqual((mixed["code"], mixed["mixed"], mixed["found"]), (None, True, ["CAD", "USD"]))
        none = T.resolve_currency([{"arr": "5"}])
        self.assertEqual((none["code"], none["mixed"], none["source"]), (None, False, "not stated"))

    def test_money_follows_the_pack_convention(self):
        for code, want in (("CAD", "CAD 545,400"), ("EUR", "€545,400"), ("GBP", "£545,400"), ("USD", "$545,400"),
                           (None, "$545,400")):
            T.CURRENCY.update(code=code, mixed=False)
            self.assertEqual(T.money(545400), want)
        T.CURRENCY.update(code=None, mixed=True)
        self.assertEqual(T.money(545400), "545,400")
        self.assertEqual(T.money(5, "index"), "5 pts")


class CurrencyRun(Run):
    ACC = [ACC_HEAD] + book("R1", 12, 100, arr=60000) + book("R2", 12, 100, arr=0) + book("R3", 12, 100)

    def test_currency_flag_reaches_every_figure_and_the_summary(self):
        self.run_main(self.ACC, REPS, "--currency", "CAD", "--target", "250000", cfg={"expected_attainment": 100})
        rep = self.out("report.md")
        self.assertIsNone(DOLLAR_FIGURE.search(rep), DOLLAR_FIGURE.findall(rep))
        self.assertIn("ARR of CAD 50,000 or more", rep)            # the large-customer threshold, in the run's currency
        self.assertIn("Target CAD 250,000", rep)
        self.assertIn("Amounts are in CAD (from the currency given for this run)", rep)
        self.assertEqual(reader_leaks(rep), [])
        self.assertIn("USD 875K", rep)               # the US reference figure keeps its own currency
        s = self.out("territories_summary.json")
        self.assertEqual(s["currency"], "CAD")
        self.assertEqual(s["currency_check"]["source"], "--currency")

    def test_currency_from_config_and_from_amount_signs(self):
        self.run_main(self.ACC, REPS, cfg={"currency": "EUR"})
        self.assertEqual(self.out("territories_summary.json")["currency"], "EUR")
        self.assertIn("ARR of €50,000 or more", self.out("report.md"))
        acc = [ACC_HEAD] + [r.replace(",60000", ",CA$60000") for r in self.ACC[1:]]
        self.run_main(acc, REPS)
        s = self.out("territories_summary.json")
        self.assertEqual((s["currency"], s["currency_check"]["source"]), ("CAD", "amount signs"))
        self.assertEqual(s["data"]["parse_failures"], {})
        self.assertIsNone(DOLLAR_FIGURE.search(self.out("report.md")))

    def test_mixed_currencies_print_no_sign_and_say_so_once(self):
        acc = [ACC_HEAD + ",currency"] + [r + (",CAD" if i % 2 else ",USD") for i, r in enumerate(self.ACC[1:])]
        self.run_main(acc, REPS, "--target", "250000", cfg={"expected_attainment": 100})
        rep = self.out("report.md")
        self.assertIsNone(DOLLAR_FIGURE.search(rep), DOLLAR_FIGURE.findall(rep))
        self.assertEqual(rep.count("totals mix currencies"), 1)
        self.assertIn("ARR of 50,000 (in the data's currency) or more", rep)
        s = self.out("territories_summary.json")
        self.assertIsNone(s["currency"])
        self.assertTrue(s["currency_check"]["mixed"])

    def test_no_currency_stated_keeps_dollars_and_says_so(self):
        self.run_main(self.ACC, REPS)
        rep = self.out("report.md")
        self.assertIn("No currency stated", rep)
        self.assertIn("ARR of $50,000 or more", rep)
        self.assertIsNone(self.out("territories_summary.json")["currency"])

    def test_bad_currency_flag_stops(self):
        text = self.run_main(self.ACC, REPS, "--currency", "dollars", code=1)
        self.assertIn("--currency", text)


# ---------- 2. hiring math when quotas are short ----------

class HiringRun(Run):
    ACC = [ACC_HEAD] + book("R1", 12, 100) + book("R2", 12, 100) + book("R3", 12, 100)

    def test_quota_shortfall_leads_and_hires_are_conditional(self):
        # 3 reps x 100,000 quota against a 3,000,000 target: quotas cover 0.1x
        self.run_main(self.ACC, REPS, "--target", "3000000", cfg={"expected_attainment": 100})
        cap = self.out("territories_summary.json")["capacity"]
        self.assertEqual(cap["status"], "gap")                     # the fields the benchmark reads are unchanged
        self.assertTrue(cap["quota_shortfall"])
        self.assertEqual(cap["max_plausible_hires"], 9)
        # a role opened at Q4 starts after the 3-month hiring lead, so it adds nothing this year (None)
        self.assertTrue(all(h["exceeds_team_multiple"] for h in cap["hires"]
                            if h["hires_needed"] is not None and h["hires_needed"] > 9))
        self.assertIsInstance(cap["hires"][0]["hires_needed"], int)
        rep = self.out("report.md")
        section = rep.split("## Capacity", 1)[1].split("\n## ", 1)[0]
        first = [ln for ln in section.splitlines() if ln.strip()][0]
        self.assertIn("quotas cover only 0.1x of target: set or raise quotas before hiring", first)
        self.assertIn("if quotas stay as they are", section)
        self.assertIn("more than 3x the current team of 3 active reps", section)
        recs = self.out("territories_summary.json")["recommendations"]
        whats = [r["what"] for r in recs]
        self.assertTrue(any(w.startswith("Set or raise quotas") for w in whats), whats)
        self.assertFalse(any(re.match(r"Hire \d+", w) for w in whats), whats)

    def test_quotas_near_target_keep_the_plain_hiring_advice(self):
        self.run_main(self.ACC, REPS, "--target", "330000", cfg={"expected_attainment": 100})
        cap = self.out("territories_summary.json")["capacity"]
        self.assertFalse(cap["quota_shortfall"])
        rep = self.out("report.md")
        self.assertNotIn("set or raise quotas before hiring", rep)
        whats = [r["what"] for r in self.out("territories_summary.json")["recommendations"]]
        self.assertTrue(any(re.match(r"Hire \d+ rep", w) for w in whats), whats)


# ---------- 3. house / catch-all owners ----------

HOUSE_REPS = REPS + ["CEO,,,2019-01-01"]


class HouseRun(Run):
    # three segment reps with 10 companies each; the CEO, with no quota and no segment, holds 30
    ACC = ([ACC_HEAD] + book("R1", 10, 100) + book("R2", 10, 130) + book("R3", 10, 70)
           + book("CEO", 30, 100))

    def card(self):
        return {r["rep"]: r for r in self.out("balance_scorecard.csv")}

    def test_house_owner_is_flagged_and_left_out_of_means_and_moves(self):
        self.run_main(self.ACC, HOUSE_REPS)
        card = self.card()
        self.assertEqual(card["CEO"]["house_account"], "likely")
        self.assertEqual({card[r]["house_account"] for r in ("R1", "R2", "R3")}, {""})
        # the peer mean is the three ordinary reps' (1,000 each on average), so R2 at 1,300 is +30%
        self.assertEqual(card["R2"]["potential_vs_peer_mean"], "+30%")
        self.assertEqual(card["R2"]["in_band"], "no")
        self.assertEqual(card["R1"]["in_band"], "yes")
        self.assertEqual(card["CEO"]["potential_vs_peer_mean"], "+200%")
        s = self.out("territories_summary.json")
        self.assertEqual(s["balance"]["before"]["Mid-market"]["reps"], 3)
        self.assertEqual(s["balance"]["house_owners"], ["CEO"])
        moves = [m for m in self.out("moves.csv") if m["type"] == "balance"]
        self.assertTrue(moves)
        self.assertFalse([m for m in moves if "CEO" in (m["from_rep"], m["to_rep"])])
        rep = self.out("report.md")
        self.assertIn("likely house or catch-all owner", rep)
        self.assertIn("left out of the peer means and balance moves", rep)

    def outside_listed(self):
        line = next(x for x in self.out("report.md").splitlines() if x.startswith("Reps outside the band: "))
        return re.findall(r"(?:^Reps outside the band: |, )([A-Za-z0-9]+) \(", line)

    def test_outside_band_list_matches_the_count_when_house_owner_is_excluded(self):
        self.run_main(self.ACC, HOUSE_REPS)
        counted = self.out("territories_summary.json")["balance"]["before"]["Mid-market"]["outside_band"]
        listed = self.outside_listed()
        self.assertNotIn("CEO", listed)
        self.assertEqual(sorted(listed), ["R2", "R3"])
        self.assertEqual(len(listed), counted)
        self.assertEqual(self.card()["CEO"]["in_band"], "no")   # the scorecard still says so

    def test_outside_band_list_includes_house_owner_when_balanced_like_any_rep(self):
        self.run_main(self.ACC, HOUSE_REPS, cfg={"exclude_house_owners": False})
        counted = self.out("territories_summary.json")["balance"]["before"]["Mid-market"]["outside_band"]
        listed = self.outside_listed()
        self.assertIn("CEO", listed)
        self.assertEqual(len(listed), counted)

    def test_report_has_no_note_for_the_agent(self):
        self.run_main(self.ACC, HOUSE_REPS)
        rep = self.out("report.md")
        self.assertNotIn("SKILL.md", rep)
        self.assertNotIn("The agent", rep)
        self.assertIn("## Recommendation candidates", rep)

    def test_setting_turns_the_exclusion_off(self):
        self.run_main(self.ACC, HOUSE_REPS, cfg={"exclude_house_owners": False})
        card = self.card()
        self.assertEqual(card["CEO"]["house_account"], "likely")      # still flagged
        s = self.out("territories_summary.json")
        self.assertEqual(s["balance"]["before"]["Mid-market"]["reps"], 4)
        moves = [m for m in self.out("moves.csv") if m["type"] == "balance"]
        self.assertTrue([m for m in moves if m["from_rep"] == "CEO"])

    def test_no_roster_flags_nobody(self):
        self.run_main(self.ACC)
        self.assertEqual({r["house_account"] for r in self.out("balance_scorecard.csv")}, {""})
        self.assertEqual(self.out("territories_summary.json")["balance"]["house_owners"], [])

    def test_a_small_no_quota_book_is_an_ordinary_rep(self):
        acc = [ACC_HEAD] + book("R1", 10, 100) + book("R2", 10, 130) + book("R3", 10, 70) + book("CEO", 4, 100)
        self.run_main(acc, HOUSE_REPS)
        self.assertEqual(self.card()["CEO"]["house_account"], "")
        self.assertEqual(self.out("territories_summary.json")["balance"]["before"]["Mid-market"]["reps"], 4)


# ---------- 4. disruption budget wording ----------

def units_from(rows, cfg=T.DEFAULTS):
    p = T.Parse()
    accts, _ = T.clean_accounts([T.canon(r) for r in rows], p, set())
    fams, _ = T.roll_up(accts)
    T.potentials(accts, cfg)
    return accts, T.build_units(fams, cfg)


def acct(aid, owner, potential):
    return {"account_id": aid, "owner": owner, "potential": str(potential), "employees": "200", "engagement": "low"}


def balance(rows):
    accts, units = units_from(rows)
    reps = {r: {"rep": r, "active": True, "peer": "G", "peer_primary": "G", "segment": "G", "ramp": 1.0}
            for r in ("R1", "R2")}
    owners = {aid: a["owner"] for aid, a in accts.items()}
    return T.propose_moves(accts, units, reps, owners, {u: "G" for u in units}, T.DEFAULTS)


class DisruptionWording(unittest.TestCase):
    def test_company_budget_states_what_moved(self):
        # 19 companies: the budget is floor(1.9) = 1 company, which is 5.3% of the group, not 10%
        rows = [acct(f"a{i}", "R1", 100) for i in range(18)] + [acct("b0", "R2", 100)]
        moves, _, stop, _, _ = balance(rows)
        self.assertEqual(len([m for m in moves if m["type"] == "balance"]), 1)
        self.assertIn("1 of 19 companies moved (5.3%)", stop["G"])
        self.assertIn("one more would pass the 10% cap", stop["G"])
        self.assertNotIn("(10% of companies)", stop["G"])

    def test_potential_budget_states_what_moved(self):
        # 9,300 potential: three moves of 300 are 9.7%; a fourth would pass 10%
        rows = [acct(f"a{i}", "R1", 300) for i in range(30)] + [acct(f"b{i}", "R2", 10) for i in range(30)]
        moves, _, stop, _, _ = balance(rows)
        self.assertEqual(len([m for m in moves if m["type"] == "balance"]), 3)
        self.assertIn("9.7% of the group's potential moved", stop["G"])
        self.assertIn("one more would pass the 10% cap", stop["G"])
        self.assertNotIn("(10% of potential)", stop["G"])


def reader_leaks(text):
    """What a business reader can't act on: the skill's config keys, its command-line flags and its own files."""
    keys = [k for k in T.DEFAULTS if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_])", text)]
    flags = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)))
    paths = re.findall(r"(?:references|templates|scripts)/[\w.-]+|SKILL\.md", text)
    return keys + flags + paths


class ReaderFacingReport(Run):
    """The report is read by a business reader: no config keys, flags or skill-internal paths (LLM judge, f50b)."""
    ACC = HouseRun.ACC

    def test_excluded_house_owner_without_attrition(self):
        self.run_main(self.ACC, HOUSE_REPS)
        rep = self.out("report.md")
        self.assertIn("## Rules of engagement", rep)
        self.assertIn("Flagged as a likely house or catch-all owner", rep)
        self.assertIn("Split credit", rep)
        self.assertEqual(reader_leaks(rep), [])

    def test_house_owner_balanced_with_attrition(self):
        self.run_main(self.ACC, HOUSE_REPS, cfg={"exclude_house_owners": False, "rep_attrition_pct": 20,
                                                 "expected_attainment": 100})
        rep = self.out("report.md")
        self.assertIn("Attrition buffer: 20%", rep)
        self.assertIn("balanced like any rep", rep)
        self.assertEqual(reader_leaks(rep), [])

    def test_no_attrition_line_says_what_to_supply(self):
        self.run_main(self.ACC, HOUSE_REPS, cfg={"expected_attainment": 100})
        rep = self.out("report.md")
        self.assertIn("no attrition assumed", rep)
        self.assertEqual(reader_leaks(rep), [])


if __name__ == "__main__":
    unittest.main()
