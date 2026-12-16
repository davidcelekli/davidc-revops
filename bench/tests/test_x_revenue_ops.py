"""bench/gen/ext/revenue_ops.py: the oracles on cases worked out by hand, the module contract and determinism.
Run: python3 -m unittest bench.tests.test_x_revenue_ops -v"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "bench" / "gen"), str(ROOT / "bench")]
from ext import revenue_ops as ro  # noqa: E402

D, T = dt.date, dt.datetime
WORLDS = ROOT / "bench" / "worlds"


def lead(i, **kw):
    base = dict(id=i, hand=False, mql=T(2026, 6, 2, 10, 0), touch=None, ttype="", owner="Ana", assigned=T(2026, 6, 2, 10, 1), accepted=None, rejected=None, reject_reason="",
                sql=None, disp="", disp_at=None, disp_reason="", ret=None, requal=None, domain="", email="a@b.example", intent="")
    return {**base, **kw}


class Clock(unittest.TestCase):
    def setUp(self):
        self.cal = ro.Cal("America/New_York", "09:00", "17:00", (0, 1, 2, 3, 4), ["2026-05-25"])

    def test_business_minutes(self):
        # Friday 16:50 to Monday 09:20: 10 minutes on Friday, 20 on Monday
        self.assertEqual(self.cal.between(T(2026, 6, 5, 16, 50), T(2026, 6, 8, 9, 20)), 30)
        # Saturday arrival: the clock starts on Monday
        self.assertEqual(self.cal.between(T(2026, 6, 6, 11, 0), T(2026, 6, 8, 9, 25)), 25)
        # Monday 25 May is a holiday
        self.assertEqual(self.cal.between(T(2026, 5, 22, 17, 0), T(2026, 5, 26, 9, 5)), 5)

    def test_add_is_the_inverse(self):
        for start in (T(2026, 6, 5, 16, 50), T(2026, 6, 6, 3, 0), T(2026, 5, 24, 23, 0)):
            for m in (1, 10, 11, 480, 700):
                self.assertEqual(self.cal.between(start, self.cal.add(start, m)), m)

    def test_wall_clock_sees_the_clock_change(self):
        # 1 November 2026, 02:00: one hour twice
        self.assertEqual(self.cal.wall(T(2026, 11, 1, 0, 0), T(2026, 11, 1, 6, 0)), 420)


class Leads(unittest.TestCase):
    SLA = {"assign": 5, "hand": 60, "mql": 120}

    def ask(self, leads, **kw):
        return ro.oracle_leads(leads, ro.Cal("UTC"), self.SLA, T(2026, 6, 30), **kw)

    def test_touch_and_decision(self):
        r = self.ask([lead("a", touch=T(2026, 6, 2, 12, 0), ttype="Call", accepted=T(2026, 6, 2, 13, 0)),       # 120 minutes: inside
                      lead("b", touch=T(2026, 6, 2, 12, 1), ttype="Call", rejected=T(2026, 6, 2, 13, 0)),       # 121: late, and no reason
                      lead("c", hand=True, touch=T(2026, 6, 2, 10, 1), ttype="Automated email"),                 # nobody touched it
                      lead("d", touch=T(2026, 6, 2, 10, 30), ttype="Manual email", rejected=T(2026, 6, 2, 11, 0), reject_reason="No budget"),
                      lead("e", mql=T(2026, 6, 29, 16, 0))])                                                     # 60 minutes old: open
        self.assertEqual(sorted(r["sets"]["slow_first_touch"]), ["b", "c"])
        self.assertEqual(r["row"]["e"]["touch"], "Open")
        self.assertEqual((r["mql"]["ok"], r["mql"]["den"], r["mql"]["median"]), (2, 3, 120))
        self.assertEqual(r["sets"]["rejected_without_reason"], ["b"])
        self.assertEqual(r["sets"]["mql_no_decision"], ["c"])  # e is 8 hours old, inside the 24
        self.assertEqual(r["accept"], (1, 3))

    def test_disposition_day_ten(self):
        took = T(2026, 6, 3, 10, 0)
        r = self.ask([lead("nine", accepted=took, disp="Disqualified", disp_reason="Not a fit", disp_at=T(2026, 6, 12, 9, 0)),
                      lead("twelve", accepted=took, disp="Disqualified", disp_reason="Not a fit", disp_at=T(2026, 6, 15, 9, 0)),
                      lead("young", accepted=T(2026, 6, 25, 9, 0))])
        self.assertEqual(r["disp"], (1, 2))
        self.assertEqual(r["sets"]["no_disposition_by_day_n"], ["twelve"])

    def test_owned_accounts(self):
        book = [{"account_id": "A", "account": "Acme", "domain": "acme.example", "owner": "Eve", "csm": "Cy", "customer": "yes", "opportunity_owner": ""}]
        sdr = [{"name": "Ana", "team": "SDR", "start": D(2024, 1, 1), "end": None, "weight": 1, "away": []}]
        r = self.ask([lead("sdr", domain="eu.acme.example"), lead("ae", domain="acme.example", owner="Eve"), lead("ae-exp", domain="acme.example", owner="Eve", intent="Expansion"),
                      lead("csm-exp", domain="acme.example", owner="Cy", intent="Expansion"), lead("free", domain="", email="x@gmail.com")], book=book, sdrs=sdr)
        self.assertEqual(r["sets"]["owned_account_misrouted"], ["sdr", "ae-exp"])

    def test_ramp_explains_a_small_share(self):
        sdr = [{"name": n, "team": "S", "start": s, "end": None, "weight": 1, "away": []} for n, s in (("Ana", D(2024, 1, 1)), ("New", D(2026, 5, 1)))]
        leads = [lead(f"a{i}", owner="Ana") for i in range(30)] + [lead(f"n{i}", owner="New") for i in range(15)]
        v = {b["rep"]: (b["verdict"], round(b["expected"], 1)) for b in self.ask(leads, sdrs=sdr)["balance"]}
        # June has 22 working days; the new hire's average ramp is about 0.5, so about a third of 45
        self.assertEqual(v["New"][0], "in band")
        self.assertAlmostEqual(v["New"][1], 14.9, delta=0.5)


    def test_meetings_agent_and_pipeline(self):
        sdr = [{"name": n, "team": "S", "start": s, "end": None, "weight": 1, "away": []} for n, s in (("Ana", D(2024, 1, 1)), ("New", D(2026, 6, 1)))]
        meet = lambda i, who, d, ok, amount=1000.0, by="SDR": {"id": i, "lead": "", "sdr": who, "ae": "Eve", "held": T(2026, 6, d, 11, 0), "outcome": "Held", "accepted": T(2026, 6, d, 12, 0) if ok else None,
                                                              "rejected": None if ok else T(2026, 6, d, 12, 0), "reason": "" if ok else "No fit", "amount": amount if ok else None, "currency": "USD", "by": by}
        r = self.ask([lead("a")], sdrs=sdr, meetings=[meet("1", "Ana", 1, True), meet("2", "Ana", 3, False), meet("3", "New", 10, True, 3000.0), meet("4", "Bot", 8, True, 9.0, "AI agent"), meet("5", "Bot", 9, False, 0, "AI agent")])
        self.assertEqual(r["meet"], (2, 3))  # the agent's two stay out of the people's rate
        self.assertEqual(r["agent"], {"n": 2, "x": 1, "before": (1, 2)})
        # 1 to 10 June, 10 days; the hire's ramp runs 0 to 9 days of 91.3: 45 / 91.3125 / 10
        self.assertAlmostEqual(r["fte"]["New"], 45 / 91.3125 / 10)
        self.assertAlmostEqual(r["pipeline"]["USD"], 4000 * 365 / 10 / (1 + 45 / 913.125))

    def test_ramped_share_matches_the_published_example(self):
        # example page: 7 September to 27 November, hired 1 October, 0.22 ramped
        one = [{"name": "Casey", "team": "S", "start": D(2026, 10, 1), "end": None, "weight": 1, "away": []}]
        m = [{"id": str(d), "lead": "", "sdr": "Casey", "ae": "Eve", "held": T.combine(d, dt.time(11)), "outcome": "Held", "accepted": T.combine(d, dt.time(13)), "rejected": None, "reason": "", "amount": 1.0, "currency": "USD", "by": "SDR"}
             for d in (D(2026, 9, 7), D(2026, 11, 27))]
        r = ro.oracle_leads([lead("a")], ro.Cal("UTC"), self.SLA, T(2026, 12, 1), sdrs=one, meetings=m)
        self.assertEqual(round(r["fte"]["Casey"], 2), 0.22)

    def test_stage_conversion_by_closed_cohort(self):
        jan = lambda i, **kw: lead(i, mql=T(2026, 1, 5, 9, 0), **kw)
        r = self.ask([jan("in", accepted=T(2026, 1, 6, 9, 0), sql=T(2026, 2, 1, 9, 0)), jan("late", accepted=T(2026, 4, 6, 9, 0)), jan("no"), lead("open", accepted=T(2026, 6, 3, 9, 0))])
        self.assertEqual(r["steps"][("MQL->SAL", "all")], [1, 3])  # day 91 is too late; the June lead's 90 days are still running
        self.assertEqual(r["steps"][("SAL->SQL", "all")], [1, 1])


class WinLoss(unittest.TestCase):
    @staticmethod
    def deal(i, out, why=(), comp=(), close=D(2026, 2, 10), stage="Negotiation", **kw):
        return {"id": i, "outcome": out, "reasons": list(why), "comp": list(comp), "close": close, "created": D(2025, 12, 1), "segment": "SMB", "type": "New business", "owner": "Eve",
                "amount": 100.0, "detail": "", "win_reason": "", "stage_lost": stage, **kw}

    def ask(self, rows, **kw):
        return ro.oracle_winloss(rows, D(2025, 10, 1), D(2026, 10, 1), D(2026, 4, 1), D(2026, 11, 30), ["Discovery", "Qualified", "Proposal", "Negotiation"], **kw)

    def test_rates(self):
        d = self.deal
        r = self.ask([d("w1", "won"), d("w2", "won", amount=300.0), d("l", "lost", ["Status quo"]), d("n", "nd", ["No decision"]), d("z", "excluded"),
                      d("old", "won", close=D(2025, 9, 30)), d("w1", "lost", ["Price"])])
        self.assertEqual(dict(r["count"]), {"won": 2, "lost": 1, "nd": 1})  # the repeated w1, the junk row and September stay out
        self.assertEqual(r["used"], (2, 4))
        self.assertEqual(r["quality"]["no_decision_reason"], 2)  # status quo is a no-decision reason, yet an ordinary loss
        self.assertAlmostEqual(r["value"]["broad"], 400 / 600)
        self.assertEqual(self.ask([d("w", "won"), d("l", "lost"), d("n", "nd")], basis="narrow")["used"], (1, 2))

    def test_stage_fit(self):
        d = self.deal
        r = self.ask([d("a", "lost", ["Too expensive"], stage="Discovery"), d("b", "lost", ["Too expensive"], stage="Proposal"), d("c", "lost", ["Legal terms"], stage="Proposal"),
                      d("e", "lost", ["No budget"], stage="Discovery")])
        self.assertEqual(r["misfit"], ["a", "c"])
        self.assertEqual(r["quality"]["stage_checkable"], 3)

    def test_falling_rate_needs_numbers(self):
        d, rows = self.deal, []
        rows += [d(f"a{i}", "won" if i < 8 else "lost", comp=["X"]) for i in range(12)]
        rows += [d(f"b{i}", "won" if i < 1 else "lost", comp=["X"], close=D(2026, 5, 1)) for i in range(12)]
        rows += [d(f"c{i}", "won" if i < 3 else "lost", comp=["Y"], close=D(2026, 2 if i < 4 else 5, 1)) for i in range(8)]
        r = self.ask(rows)
        self.assertEqual(r["comp"]["X"]["trend"], "fell")  # 8 of 12 to 1 of 12
        self.assertEqual(r["comp"]["Y"]["trend"], "not tested: too few")

    def test_statistics(self):
        lo, hi = ro.wilson(118, 356)  # published in the skill's own example: 0.2846 to 0.3819
        self.assertAlmostEqual(lo, 0.2846, places=4)
        self.assertAlmostEqual(hi, 0.3819, places=4)
        self.assertAlmostEqual(ro.two_prop_p(8, 24, 4, 70), 0.0005, places=4)
        self.assertEqual(ro.fiscal_name(D(2026, 2, 1), 2), "2027-Q1")
        self.assertEqual(ro.fiscal_name(D(2025, 10, 1), 10), "2026-Q1")
        self.assertEqual(ro.fiscal_name(D(2026, 7, 1), 1), "2026-Q3")


class Marketing(unittest.TestCase):
    @staticmethod
    def opp(i, **kw):
        return {"id": i, "acc": i, "created": D(2026, 3, 1), "close": D(2026, 4, 1), "status": "won", "amount": 100.0, "cur": "USD", "seg": "SMB", "type": "New business", "src": "Marketing",
                "orig": "", "hist": [], "ch": "Events", **kw}

    def ask(self, rows, **kw):
        return ro.oracle_marketing(rows, D(2025, 11, 1), D(2026, 11, 1), D(2026, 11, 30), {"EUR": 1.1}, {"inbound": "marketing"}, **kw)

    def test_value_at_creation(self):
        o = self.opp
        r = self.ask([o("late", hist=[(20, "SDR", "Marketing")]), o("fixed", hist=[(0, "SDR", "Marketing")]), o("blank", hist=[(9, "", "Marketing")]),
                      o("renamed", src="Inbound", hist=[(30, "Marketing", "Inbound")]), o("column", orig="AE"), o("renewal", type="Renewal"), o("mix", src="Webinar")])
        self.assertEqual(r["changed"], ["late", "column"])
        self.assertEqual(r["late"], ["blank"])
        self.assertEqual({k: v[0] for k, v in r["source"].items()}, {"sdr": 1, "marketing": 2, "not recorded": 1, "ae": 1, "not mapped": 1})
        self.assertEqual(r["renewals"], 1)

    def test_conflicting_ids_and_currency(self):
        r = self.ask([self.opp("a", cur="EUR"), self.opp("b"), self.opp("b"), self.opp("c"), self.opp("c", amount=5.0)])
        self.assertEqual((r["n"], r["conflict"]), (2, ["c"]))
        self.assertAlmostEqual(r["total"], 210)

    def test_credit_models(self):
        t = [{"acc": "a", "opp": "", "channel": c, "day": d} for c, d in (("Paid", D(2025, 8, 1)), ("Events", D(2026, 1, 5)), ("Web", D(2026, 2, 5)), ("Paid", D(2026, 3, 20)))]
        i = self.ask([self.opp("a")], touches=t)["influence"]
        self.assertEqual((i["opps"], dict(i["first"]), dict(i["last"])), (1, {"Events": 100}, {"Web": 100}))  # August is over 180 days back; 20 March is after creation
        self.assertEqual(dict(i["linear"]), {"Events": 50, "Web": 50})
        self.assertEqual(set(i["ch"]), {"Events", "Web", "Paid"})

    def test_payback(self):
        # calendar year: trailing quarters Oct 2025 to Sep 2026, spend three months earlier; 12 x 10 spend, 100 ARR at 80%: 120 / 80 x 12 = 18
        spend = [{"month": ro.add_months(D(2025, 7, 1), k), "seg": "SMB", "amount": 10.0, "cur": "USD", "ch": "", "fn": "Sales"} for k in range(16)]
        rows = [self.opp("a"), self.opp("again", acc="a", close=D(2026, 6, 1)), self.opp("exp", type="Expansion")]
        r = self.ask(rows, spend=spend, margin=0.8)
        self.assertEqual(r["trailing"]["n"], 1)  # a second win and an expansion are not new customers
        self.assertAlmostEqual(r["seg"]["SMB"]["payback"], 18)


class Quota(unittest.TestCase):
    @staticmethod
    def rep(n, start=D(2022, 1, 1), end=None, quota=100.0, **kw):
        return {"rep": n, "role": "AE", "seg": "SMB", "start": start, "end": end, "leave": "voluntary" if end else "", "quota": quota, "prior": 0.0, "ote": quota / 3, **kw}

    def test_capacity_matches_the_published_example(self):
        # five Enterprise sellers, 884,300 each, 15.06% attrition, curve 0 / 58.34% / 100%: the skill's example page says 4,155,205
        one = ro.seat_capacity(D(2020, 1, 1), None, D(2027, 1, 1), 0.1506, curve=[0, 0.5834, 1])
        self.assertAlmostEqual(5 * 884300 * one / 4155205.5, 1, delta=0.0005)
        self.assertEqual(ro.seat_capacity(D(2020, 1, 1), None, D(2027, 1, 1), 0), 1)

    def test_attainment_base(self):
        ps = D(2027, 1, 1)
        team = [self.rep("A"), self.rep("B"), self.rep("C"), self.rep("new", D(2026, 5, 1)), self.rep("left", end=D(2026, 5, 20))]
        sale = lambda i, r, a, t="new", d=D(2026, 3, 3): {"deal": i, "rep": r, "day": d, "amount": a, "type": t}
        book = [sale("1", "A", 120.0), sale("1", "A", 120.0), sale("2", "B", 50.0), sale("3", "B", 30.0, "expansion"), sale("4", "B", 500.0, "auto_renewal"), sale("5", "C", 60.0), sale("6", "C", -60.0), sale("7", "new", 90.0)]
        r = ro.oracle_quota(team, book, ps, D(2026, 11, 30))
        self.assertEqual(r["att"], {"A": 1.2, "B": 0.8, "C": 0.0})  # the repeated row counts once, the renewal earns no credit, the reversal nets out
        self.assertAlmostEqual(r["dist"]["share_at_quota"], 1 / 3)
        self.assertEqual(r["prod"]["SMB"], 80)
        # headcount at month starts: 3 x 12 + 5 (the leaver, Jan to May) + 8 (the hire, May to Dec) = 49 / 12
        self.assertAlmostEqual(r["attrition"], 1 / (49 / 12))
        self.assertEqual(r["quota_sum"], 400)

    def test_ramp_relief(self):
        team = [self.rep("A"), self.rep("B"), self.rep("full", D(2026, 10, 1)), self.rep("half", D(2026, 10, 1), quota=50.0)]
        r = ro.oracle_quota(team, [], D(2027, 1, 1), D(2026, 11, 30), expected=0.8)
        self.assertEqual((r["full"], r["relieved"]), (["full"], ["half"]))


class Module(unittest.TestCase):
    SLUGS = ("oddfathom", "fernhollow")  # micro: one product-led in two currencies, one services

    def build(self, slug):
        world = json.loads((WORLDS / slug / "world.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            res = ro.build(world, Path(tmp))
            files = {str(p.relative_to(tmp)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(tmp).rglob("*")) if p.is_file()}
            size = sum(p.stat().st_size for p in Path(tmp).rglob("*") if p.is_file())
        return res, files, size

    def test_contract_and_determinism(self):
        for slug in self.SLUGS:
            with self.subTest(slug):
                res, files, size = self.build(slug)
                again, files2, _ = self.build(slug)
                self.assertEqual(files, files2)
                self.assertEqual(json.dumps(res, sort_keys=True), json.dumps(again, sort_keys=True))
                self.assertLess(size, 2_500_000)
                runs = {(j["skill"], j["run"]) for j in res["jobs"]}
                ids = [c["id"] for c in res["checks"]]
                self.assertEqual(len(ids), len(set(ids)))
                for c in res["checks"]:
                    self.assertTrue(c["run"] == "main" or (c["skill"], c["run"]) in runs, c["id"])
                    if c["expect"].get("hit") is False:
                        self.assertIn("requires", c, c["id"])
                    if c["class"] == "numeric":
                        self.assertEqual(c["expect"]["rel_tol"], 0.005)
                for skill in {c["skill"] for c in res["checks"]}:
                    mine = [c for c in res["checks"] if c["skill"] == skill]
                    self.assertGreaterEqual(len({c["finding_type"] for c in mine}), 10, skill)
                    self.assertTrue({"recall", "decoy", "numeric", "robust"} <= {c["class"] for c in mine}, skill)

    def test_same_bytes_whatever_the_hash_seed(self):
        code = ("import sys,json,hashlib;from pathlib import Path;sys.path[:0]=sys.argv[3:5];from ext import revenue_ops as ro;d=Path(sys.argv[2]);"
                "r=ro.build(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')),d);h=hashlib.sha256(json.dumps(r).encode());"
                "[h.update(str(p.relative_to(d)).encode()+p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file()];print(h.hexdigest())")
        for slug in self.SLUGS:
            seen = set()
            for seed in ("1", "2"):
                with tempfile.TemporaryDirectory() as tmp:
                    r = subprocess.run([sys.executable, "-c", code, str(WORLDS / slug / "world.json"), tmp, str(ROOT / "bench" / "gen"), str(ROOT / "bench")],
                                       capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": seed})
                    self.assertEqual(r.returncode, 0, r.stderr[-800:])
                    seen.add(r.stdout)
            self.assertEqual(len(seen), 1, slug)

    def test_wiki_map(self):
        wiki = ROOT / "skills" / "revops-complete-audit" / "references" / "wiki"
        for page, kinds in ro.WIKI_COVERED.items():
            self.assertTrue((wiki / page).is_file(), page)
            self.assertTrue(kinds, page)

    def test_leads_point_at_real_opportunities(self):
        world = json.loads((WORLDS / self.SLUGS[0] / "world.json").read_text(encoding="utf-8"))
        core, opps = ro.Core(world), {o["id"]: o for o in world["opportunities"]}
        linked = [l for l in core.pool if l["opp"]]
        self.assertTrue(200 <= len(core.pool) <= 1500 and linked)
        for l in linked:
            o = opps[l["opp"]]
            self.assertEqual((o["type"], o["account_id"]), ("new", l["acc"]))
            self.assertEqual(l["sql"].date().isoformat(), o["created_date"])


if __name__ == "__main__":
    unittest.main()
