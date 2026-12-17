"""Cohort 3 CPQ lane: the pricing oracle against hand-worked sums, and the module's inputs, jobs and checks.

No skill runs here: the oracle is checked by arithmetic written out in each test."""
import hashlib
import json
import random
import sys
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BENCH / "gen"), str(BENCH)]
import ext_jobs  # noqa: E402
from ext import cpq, cpq_oracle as O, cpq_tool  # noqa: E402

D = Decimal


def product(sku, price, family="platform", billing="recurring", cost="", currency="USD"):
    return {"sku": sku, "list_price": str(price), "family": family, "billing": billing, "cost": cost, "currency": currency}


BOOK = [product("P", 12000, cost="3000"), product("S", 100, "seats", cost="20"), product("H", 4000, "support", cost="1800"),
        product("O", 5000, "services", "one_time", "4000"), product("U", "0.002", "usage", "usage"),
        product("P", 1500000, currency="JPY")]


def quote(**over):
    return {"currency": "USD", "term_months": 12, "start_on": "2027-01-01", "customer": {"name": "X"}, **over}


def lines(*rows):
    return [dict(zip(("sku", "quantity", "discount_percent"), r)) for r in rows]


class Money(unittest.TestCase):
    def test_documented_uplift_figures(self):
        self.assertEqual(O._price(315, 1, "7", 1, "USD"), D("337.05"))
        self.assertEqual(O._price(315, 2, "7", 1, "USD"), D("360.6435"))
        self.assertEqual(O._price("0.0015", 1, "7", 1, "USD"), D("0.001605"))

    def test_documented_derived_percentages(self):
        self.assertEqual(O.derive_percent([D(47250)], D(40000), "USD"), D("15.34392"))
        self.assertEqual(O.derive_percent([D("0.5")], D("0.3"), "USD"), D(40))

    def test_a_total_out_of_reach_has_no_percentage(self):
        # one millionth of a percent of 3 billion won is 30 won, so a total 7 won off a step cannot be hit
        self.assertIsNone(O.derive_percent([D(3_000_000_000)], D(2_800_000_007), "KRW"))
        self.assertEqual(O.derive_percent([D(3_000_000_000)], D(2_775_000_000), "KRW"), D("7.5"))

    def test_half_away_from_zero_and_minor_units(self):
        self.assertEqual(O.rnd("2.675", 2), D("2.68"))
        self.assertEqual(O.rnd("-2.675", 2), D("-2.68"))
        self.assertEqual([O.digits(c) for c in ("JPY", "KRW", "KWD", "SEK")], [0, 0, 3, 2])
        self.assertEqual(O.minor(D("1235"), "JPY"), "1235")


class Pricing(unittest.TestCase):
    def test_three_years_by_hand(self):
        rules = [cpq.rule("Up", "year_uplift", {"percent": "5"}),
                 cpq.rule("Three", "term_discount", {"min_months": 36, "discount_percent": "10"}, families=["platform"]),
                 cpq.rule("Two", "term_discount", {"min_months": 24, "discount_percent": "4"}, families=["platform"]),
                 cpq.rule("Seats", "volume_tier", {"tiers": [{"from": "1", "unit_price": "100"}, {"from": "50", "unit_price": "90"}]},
                          skus=["S"])]
        first = lines(("P", "1"), ("S", "50"), ("O", "1"))
        q = quote(term_months=36, years=[{"key": str(i), "label": f"Year {i + 1}", "lines": first[:2 + (i == 0)]} for i in range(3)],
                  billing={"frequency": "annual", "net_days": 30})
        p = O.price_quote(BOOK, rules, q)
        # P: 12000, 12600, 13230 less 10%. S: 50 x 90, 94.5, 99.225. O once.
        self.assertEqual([y["net"] for y in p["years"]], [D(10800 + 4500 + 5000), D(11340 + 4725), D("11907") + D("4961.25")])
        self.assertEqual(p["tcv"], D("53233.25"))
        self.assertEqual(p["acv"], D("16077.75"))          # (53233.25 - 5000) / 3 = 16077.75
        self.assertEqual(p["effective"], "5.43")           # 1 - 48233.25 / (3 x 17000)
        self.assertEqual([(x["on"].isoformat(), x["amount"]) for x in p["schedule"]],
                         [("2027-01-01", D(20300)), ("2028-01-01", D(16065)), ("2029-01-01", D("16868.25"))])
        # cost: 3 x 3000 + 3 x 50 x 20 + 4000 = 16000
        self.assertEqual(p["margin"]["percent"], "69.94")

    def test_graduated_bands(self):
        r = cpq.rule("Bands", "volume_tier", {"mode": "graduated", "tiers": [
            {"from": "1", "unit_price": "0.002"}, {"from": "1000001", "unit_price": "0.0015"}]}, skus=["U"])
        ln = {"sku": "U", "quantity": "2500000", "overage_unit_price": "0.0025", "unused_commitment": "expires"}
        self.assertEqual(O.price_quote(BOOK, [r], quote(lines=[ln]))["tcv"], D(2000 + 2250))
        bare = O.price_quote(BOOK, [r], quote(lines=lines(("U", "10"))))
        self.assertEqual((bare["status"], len(bare["missing"])), ("missing_values", 2))

    def test_part_years_by_month_and_by_day(self):
        year = [{"key": "1", "label": "Year 1", "lines": lines(("P", "1"))}, {"key": "2", "label": "Year 2", "lines": lines(("P", "1"))}]
        q = quote(term_months=18, start_on="2027-06-01", years=year)
        self.assertIn(("part_year", "P"), O.price_quote(BOOK, [], q)["problems"])
        self.assertEqual(O.price_quote(BOOK, [], {**q, "proration": "monthly"})["tcv"], D(18000))
        # year 2 is 2028-06-01 to 2028-11-30: 183 of 365 days; 12000 x 183 / 365 = 6016.4384
        self.assertEqual(O.price_quote(BOOK, [], {**q, "proration": "daily"})["years"][1]["net"], D("6016.44"))
        # the first contract year holds 29 February 2028: 366 days; 100 days left from 2028-02-22
        late = quote(start_on="2027-06-01", proration="daily", lines=[{"sku": "P", "quantity": "1", "starts_on": "2028-02-22"}])
        self.assertEqual(O.price_quote(BOOK, [], late)["tcv"], D("3278.69"))

    def test_mid_year_seats_reach_the_tier_of_all_seats(self):
        r = cpq.rule("Seats", "volume_tier", {"tiers": [{"from": "1", "unit_price": "100"}, {"from": "50", "unit_price": "90"}]}, skus=["S"])
        q = quote(proration="monthly", billing={"frequency": "quarterly"},
                  lines=lines(("S", "40")) + [{"sku": "S", "quantity": "10", "starts_on": "2027-07-01"}])
        p = O.price_quote(BOOK, [r], q)
        self.assertEqual(p["tcv"], D(4000 + 450))          # 10 x 90 x 6/12
        self.assertEqual([x["amount"] for x in p["schedule"]], [D(1000), D(1000), D(1225), D(1225)])

    def test_stack_and_bundle_item(self):
        rules = [cpq.rule("Spend", "spend_discount", {"tiers": [{"from": "16000", "discount_percent": "5"}]}),
                 cpq.rule("Pair", "bundle", {"skus": ["P", "H"], "discount_percent": "10", "includes": [{"sku": "O", "quantity": "1"}]}),
                 cpq.rule("Limit", "discount_limit", {"max_percent": "15"})]
        p = O.price_quote(BOOK, rules, quote(lines=lines(("P", "1"), ("H", "1"))))
        self.assertEqual((p["tcv"], p["status"]), (D(13600), "ready"))        # 16000 x 0.85, exactly at the limit

    def test_upgrade_credit(self):
        line = {"sku": "H", "quantity": "1", "unit_price": "9000", "upgrade_from": {"sku": "P", "remaining_months": 8}}
        q = quote(term_months=8, lines=[line])
        self.assertEqual(O.price_quote(BOOK, [], q)["status"], "problems")
        r = cpq.rule("Move", "upgrade", {"from_sku": "P", "to_sku": "H", "credit_percent": "90"})
        self.assertEqual(O.price_quote(BOOK, [r], q)["tcv"], D(1800))         # 9000 - 12000 x 8/12 x 90%

    def test_zero_decimal_currency(self):
        p = O.price_quote(BOOK, [], quote(currency="JPY", lines=lines(("P", "1", "7.55")), billing={"frequency": "monthly"}))
        self.assertEqual(p["tcv"], D(1386750))
        self.assertEqual((p["schedule"][0]["minor"], p["schedule"][-1]["minor"]), ("115562", "115568"))


class Approvals(unittest.TestCase):
    LIMIT = cpq.rule("Limit", "discount_limit", {"max_percent": "20", "approvers": [
        {"up_to": "25", "approver": "Sales manager"}, {"up_to": "40", "approver": "VP Sales"}, {"up_to": "100", "approver": "CFO"}]})

    def off(self, pct=None, price=None, rules=None, **over):
        ln = {"sku": "P", "quantity": "1", **({"discount_percent": pct} if pct else {"unit_price": price})}
        return O.price_quote(BOOK, rules or [self.LIMIT], quote(lines=[ln], **over))["approvals"]

    def test_bands_are_inclusive(self):
        self.assertEqual(self.off("20"), [])
        self.assertEqual(self.off(price="9600"), [])
        self.assertEqual([self.off(x)[0]["approver"] for x in ("20.01", "25", "25.01", "40", "40.5")],
                         ["Sales manager", "Sales manager", "VP Sales", "VP Sales", "CFO"])
        self.assertEqual(self.off(price="9000")[0]["shown"], "25.00")

    def test_flat_price_meets_the_uplifted_list(self):
        up = cpq.rule("Up", "year_uplift", {"percent": "7"})
        q = quote(term_months=24, lines=[{"sku": "P", "quantity": "1", "unit_price": "10200"}])
        got = O.price_quote(BOOK, [self.LIMIT, up], q)["approvals"]           # 15% off, then 10200 / 12840
        self.assertEqual([(a["year"], a["shown"]) for a in got], [("Year 2", "20.56")])

    def test_margin_floor_edge(self):
        floor = cpq.rule("Floor", "margin_floor", {"min_percent": "50", "approver": "CFO"})
        at = quote(lines=lines(("H", "1", "10")))                              # 3600 net, 1800 cost
        self.assertEqual(O.price_quote(BOOK, [floor], at)["approvals"], [])
        under = O.price_quote(BOOK, [floor], quote(lines=lines(("H", "1", "20"))))["approvals"]   # 3200: 43.75%
        self.assertEqual((under[0]["sku"], under[0]["shown"]), ("margin:H", "6.25"))

    def test_conditions_when_the_quote_is_silent(self):
        limit = cpq.rule("SMB", "discount_limit", {"max_percent": "5", "applies_when": {"customer": {"segment": ["smb"]}}})
        gift = cpq.rule("Ent", "term_discount", {"min_months": 12, "discount_percent": "4",
                                                 "applies_when": {"customer": {"segment": ["enterprise"]}}})
        for segment, waits, net in ((None, 1, 12000), ("SMB", 1, 12000), ("Enterprise", 0, 11520)):
            c = {"name": "X", **({"segment": segment} if segment else {})}
            self.assertEqual(len(self.off("10", rules=[limit], customer=c)), waits, segment)
            self.assertEqual(O.price_quote(BOOK, [gift], quote(lines=lines(("P", "1")), customer=c))["tcv"], D(net))

    def test_who_may_approve(self):
        q = quote(lines=lines(("P", "1", "45")))
        p = O.price_quote(BOOK, [self.LIMIT], q)
        ok = {"year": "Year 1", "sku": "P", "role": "CFO"}
        self.assertEqual(O.after_approvals(p, q, [ok]), [])
        for wrong in ({"role": "VP Sales"}, {"role": "Solutions lead"}, {"stale": True}, {"expires_on": "2026-12-31"}):
            self.assertEqual(len(O.after_approvals(p, q, [{**ok, **wrong}])), 1, wrong)
        self.assertEqual(O.after_approvals(p, q, [{**ok, "expires_on": "2027-01-01"}]), [])

    def test_desk_hours(self):
        # Thursday 15:00 to Monday 10:00: 2 h + Friday 8 h + 1 h, and Friday off when it is a listed holiday
        self.assertEqual(O.business_hours("2026-12-24T15:00:00", "2026-12-28T10:00:00"), D("11.00"))
        self.assertEqual(O.business_hours("2026-12-24T15:00:00", "2026-12-28T10:00:00", ["2026-12-25"]), D("3.00"))
        self.assertEqual(O.business_hours("2026-12-28T09:00:00+01:00", "2026-12-28T10:30:00+00:00"), D("2.50"))


class Schedules(unittest.TestCase):
    def test_invoices_always_add_up(self):
        rng = random.Random(11)
        for _ in range(150):
            term = rng.choice([12, 15, 18, 24, 30, 36])
            q = quote(term_months=term, start_on=rng.choice(["2027-01-31", "2027-02-28", "2027-08-31", "2027-03-15"]), proration="monthly",
                      currency=rng.choice(["USD", "JPY"]), lines=lines(("P", str(rng.randrange(1, 9)), str(rng.randrange(0, 1999) / 100))),
                      billing={"frequency": rng.choice(["monthly", "quarterly", "semiannual", "annual", "upfront"]),
                               "timing": rng.choice(["advance", "arrears"]), "net_days": 30})
            p = O.price_quote(BOOK, [cpq.rule("Up", "year_uplift", {"percent": "3"})], q)
            self.assertEqual(sum(x["amount"] for x in p["schedule"]), p["tcv"])
            self.assertTrue(all(x["amount"] > 0 for x in p["schedule"]))

    def test_month_ends(self):
        q = quote(start_on="2027-01-31", lines=lines(("P", "1")), billing={"frequency": "monthly", "net_days": 10})
        got = [x["on"] for x in O.price_quote(BOOK, [], q)["schedule"]]
        self.assertEqual(got[:3], [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31)])
        self.assertEqual(len(got), 12)

    def test_a_part_year_from_the_31st_ends_in_february(self):
        q = quote(term_months=18, start_on="2027-08-31", proration="monthly", billing={"frequency": "quarterly", "timing": "arrears"},
                  years=[{"key": str(i), "label": f"Year {i}", "lines": lines(("P", "1"))} for i in (1, 2)])
        last = O.price_quote(BOOK, [], q)["schedule"][-1]
        self.assertEqual((last["on"], last["on_alt"], last["amount"]), (date(2029, 2, 27), date(2029, 2, 28), D(3000)))

    def test_a_line_inside_a_period_is_billed_when_it_starts(self):
        q = quote(proration="daily", billing={"frequency": "quarterly"},
                  lines=[{"sku": "P", "quantity": "1"}, {"sku": "S", "quantity": "73", "starts_on": "2027-11-16"}])
        got = O.price_quote(BOOK, [], q)["schedule"]                           # 46 days of 365: 7300 x 46/365 = 920
        self.assertEqual([(x["on"].isoformat(), x["amount"]) for x in got][-2:], [("2027-10-01", D(3000)), ("2027-11-16", D(920))])


class Module(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.slugs = ["glasswen", "tavishmere", "corbelite"]
        cls.built = {}
        cls.tmp = tempfile.TemporaryDirectory()
        for slug in cls.slugs:
            world = json.loads((BENCH / "worlds" / slug / "world.json").read_text(encoding="utf-8"))
            cls.built[slug] = [cls.once(world, Path(cls.tmp.name) / f"{slug}-{i}") for i in (1, 2)]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @staticmethod
    def once(world, folder):
        res = cpq.build(world, folder)
        files = {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}
        return res, files, folder

    def test_same_bytes_twice(self):
        for slug, (a, b) in self.built.items():
            self.assertEqual(a[:2], b[:2], slug)

    def test_jobs_and_checks_are_well_formed(self):
        for slug, ((res, files, folder), _) in self.built.items():
            self.assertEqual(ext_jobs.validate(res["jobs"]), [])
            runs = {(j["skill"], j["run"]) for j in res["jobs"]}
            ids = [c["id"] for c in res["checks"]]
            self.assertEqual(len(ids), len(set(ids)))
            for c in res["checks"]:
                self.assertIn((c["skill"], c["run"]), runs)
                self.assertTrue(c["output_file"], c["id"])
                if c["expect"].get("hit") is False:
                    self.assertIn("requires", c, c["id"])
            for j in res["jobs"]:
                for s in j["steps"]:
                    for arg in s["argv"]:
                        if arg.startswith("{data}/") and "not_there" not in arg:
                            self.assertIn(arg[len("{data}/"):], files, (slug, j["run"]))
            classes = {c["class"] for c in res["checks"]}
            self.assertTrue({"recall", "decoy", "numeric", "robust"} <= classes)
            self.assertLess(sum((folder / f).stat().st_size for f in files), 400_000)

    def test_checks_fit_the_key_schema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        schema = json.loads((BENCH / "schema" / "key.v1.json").read_text(encoding="utf-8"))
        one = jsonschema.Draft202012Validator({"$defs": schema["$defs"], **schema["$defs"]["check"]})
        for slug, ((res, _, _), _) in self.built.items():
            for c in res["checks"]:
                full = {**c, "id": f"{slug}-Xcpq-{c['id']}", "plant_id": None, "tags": {}}
                bad = [e for e in one.iter_errors(full) if list(e.absolute_path)[:1] != ["tags"]]
                self.assertEqual([e.message for e in bad], [], c["id"])

    def test_invented_addresses_only(self):
        for (_, _, folder), _ in self.built.values():
            for p in folder.glob("cpq/x/quotes/*.json"):
                for s in json.loads(p.read_text(encoding="utf-8"))["signatories"]:
                    self.assertTrue(s["email"].endswith(".example"), s["email"])

    def test_edited_order_changes_one_amount(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "a.md", Path(tmp) / "b.md"
            src.write_text("| List | 1,200.00 |\n| **Net total** | **CA$1,100.50** |\n| again | 1,100.50 |\n", encoding="utf-8")
            argv, sys.argv = sys.argv, ["x", "edit-total", "--doc", str(src), "--old", "110050", "--new", "99045", "--out", str(dst)]
            try:
                cpq_tool.main()
            finally:
                sys.argv = argv
            self.assertEqual(dst.read_text(encoding="utf-8").split("\n")[1:3], ["| **Net total** | **CA$990.45** |", "| again | 1,100.50 |"])


if __name__ == "__main__":
    unittest.main()
