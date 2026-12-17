"""Lane A phase 2: generator determinism, schema validity, plant margins, plan files, event traces.

Builds one micro company (oddfathom, ~3 s) once per run and reuses it.
"""
import json
import os
import re
import sys
import unittest

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BENCH, "gen"))

import content as CT  # noqa: E402
import plan_plants  # noqa: E402
import plants as PL  # noqa: E402
import validate as V  # noqa: E402
import world as W  # noqa: E402
from common import canon, day, sha  # noqa: E402

SLUG = "oddfathom"
_CACHE = {}


def load(name):
    with open(os.path.join(BENCH, name), encoding="utf-8") as f:
        return json.load(f)


def build(slug=SLUG):
    if slug not in _CACHE:
        roster, arch = load("roster.json"), load("archetypes.json")
        entry = next(c for c in roster["companies"] if c["slug"] == slug)
        _CACHE[slug] = W.build_world(entry, arch, roster["master_seed"], roster)
    return _CACHE[slug]


class TestMargins(unittest.TestCase):
    def m(self, value, threshold, direction):
        return PL.margin("x", value, threshold, direction, "src")

    def test_above_needs_13(self):
        PL.assert_margin(self.m(13, 10, "above"), "recall", "p")
        with self.assertRaises(AssertionError):
            PL.assert_margin(self.m(12.9, 10, "above"), "recall", "p")

    def test_below_needs_08(self):
        PL.assert_margin(self.m(8, 10, "below"), "decoy", "p")
        with self.assertRaises(AssertionError):
            PL.assert_margin(self.m(8.1, 10, "below"), "decoy", "p")

    def test_at_only_on_decoys(self):
        PL.assert_margin(self.m(5, 5, "at"), "decoy", "p")
        with self.assertRaises(AssertionError):
            PL.assert_margin(self.m(5, 5, "at"), "recall", "p")

    def test_categorical_has_no_ratio(self):
        m = self.m(None, None, "categorical")
        PL.assert_margin(m, "recall", "p")
        self.assertIsNone(m["ratio"])


class TestNames(unittest.TestCase):
    def test_duplicate_variants_carry_no_group_words(self):
        import random
        import events as EV
        rng = random.Random(1)
        for _ in range(200):
            v = EV.variant_name("Moustack plc", rng)
            self.assertNotRegex(v.lower(), r"group|holding")
            self.assertEqual(v.lower().replace(" ", "").replace(",", "").rstrip("."), "moustackplc")

    def test_brand_words_redrawn(self):
        import random
        import common
        self.assertTrue(common.blocked("Visa") and common.blocked("zoho") and common.blocked("GUSTO"))
        rng = random.Random(7)
        for _ in range(3000):
            self.assertFalse(common.blocked(common.surname(rng)))
            self.assertFalse(common.blocked(common.company_name(rng)))


class TestPlans(unittest.TestCase):
    def test_plan_files_current(self):
        roster = load("roster.json")
        for i, co in enumerate(roster["companies"]):
            with open(os.path.join(BENCH, "plants", f"{co['slug']}.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f), plan_plants.plan_for(i, co), co["slug"])

    def test_every_finding_type_has_a_planter(self):
        roster = load("roster.json")
        for i, co in enumerate(roster["companies"]):
            for e in plan_plants.plan_for(i, co)["plants"]:
                self.assertIn(e["finding_type"], PL.PLANTERS)


class TestCohort3(unittest.TestCase):
    """What the third cohort adds to the generator stays off for the first 50."""

    def ctx(self, slug):
        return W.Ctx(next(c for c in load("roster.json")["companies"] if c["slug"] == slug), load("archetypes.json"),
                     "seed")

    def test_first_50_keep_their_currency_and_time_zone_maps(self):
        old = self.ctx("corbelite")     # sells in JPY and KRW
        self.assertIs(old.country_cur, W.COUNTRY_CUR)
        self.assertIs(old.tz, W.TZ)
        self.assertEqual((old.country_cur["DK"], old.country_cur["IN"], old.unit_scale), ("EUR", "USD", 1))
        self.assertEqual(old.cents(1234.567, "JPY"), 1234.57)

    def test_cohort_3_currencies(self):
        new = self.ctx("tradozzle")
        self.assertEqual(new.cents(1234.567, "JPY"), 1235.0)
        self.assertEqual(new.unit_scale, 150)
        self.assertAlmostEqual(self.ctx("pixelorne").fx["INR"], 0.0119)   # two decimals would make it 0.01
        for cur in {x for c in load("roster.json")["companies"] for x in c["currencies"]}:
            self.assertIn(cur, W.FX_USD)
            self.assertTrue(CT.SYMBOL[cur].isascii() or cur in ("EUR", "GBP", "JPY", "KRW"), cur)

    def test_one_rep_company_has_one_seller(self):
        w = build("quillfen").w
        self.assertEqual(sum(1 for e in w["employees"] if e["role"] == "ae" and not e["departure_date"]), 1)

    def test_small_price_book_has_no_free_lines(self):
        for slug in ("notarille", "pixelorne"):
            c = self.ctx(slug)
            W.build_catalogue(c)
            self.assertTrue(all(p["list_price"] >= 1 for p in c.w["products"]), slug)

    def test_org_chart_has_the_layers_the_roster_states(self):
        for slug in ("tenderlox", "grantolio", "quillfen"):
            entry = next(c for c in load("roster.json")["companies"] if c["slug"] == slug)
            emps = {e["id"]: e for e in build(slug).w["employees"]}
            rep, depth = next(e for e in emps.values() if e["role"] == "ae" and not e["departure_date"]), 1
            while rep["manager_id"]:
                rep, depth = emps[rep["manager_id"]], depth + 1
                self.assertLess(depth, 10)
            self.assertEqual(rep["title"], entry["org_chart"]["chain"][0])
            self.assertEqual(depth, entry["org_chart"]["management_layers"], slug)

    def test_maturity_changes_the_mess_and_not_the_plants(self):
        roster, arch = load("roster.json"), load("archetypes.json")
        entry = next(c for c in roster["companies"] if c["slug"] == "tenderlox")
        got = {}
        for level in (1, 5):
            w = W.build_world(dict(entry, revops_maturity=level), arch, roster["master_seed"], roster).w
            busy = {r for p in w["plants"] for r in p["record_ids"]}
            lost = [o for o in w["opportunities"] if o["status"] == "lost" and o["id"] not in busy]
            got[level] = (sum(not o["loss_reason"] for o in lost), sum(not f["definition"] for f in w["crm_fields"]),
                          len(w["forecast_calls"]), len({(x["owner_id"], x["period"]) for x in w["forecast_calls"]}))
        self.assertGreater(got[1][0], got[5][0])
        self.assertEqual(got[5][0], 0)
        self.assertGreater(got[1][1], got[5][1])
        self.assertLess(got[1][2], got[5][2])
        self.assertEqual(got[1][3], got[5][3])      # every rep keeps a call in every quarter

    def test_yen_quote_total_has_no_hundredths(self):
        import plants as PL
        for home, cohort3, want in (("JPY", True, 900), ("USD", True, 90000), ("JPY", False, 90000)):
            c = type("C", (), {"cohort3": cohort3, "home": home, "w": {"products": [{"sku": "A", "list_price": 100.0}]}})
            self.assertEqual(PL.tcv_minor(c, [{"sku": "A", "quantity": "10", "discount_percent": "10"}]), want)

    def test_untidy_records_leave_the_key_alone(self):
        import cohort3 as C3
        import keys
        roster, arch = load("roster.json"), load("archetypes.json")
        entry = next(c for c in roster["companies"] if c["slug"] == "voxumi")
        untidy, got = C3.habits_after_plants, []
        try:
            for habits in (untidy, lambda c: None):
                C3.habits_after_plants = habits
                checks = keys.build_key(W.build_world(entry, arch, roster["master_seed"], roster).w)["checks"]
                # win-rate counts are read from the finished world, so blank loss reasons move them
                got.append({c["id"]: (c["locate"], c["expect"]) for c in checks
                            if c["finding_type"] != "pipeline_totals"})
        finally:
            C3.habits_after_plants = untidy
        self.assertEqual(*got)


class TestWorld(unittest.TestCase):
    def test_deterministic(self):
        c = build()
        roster, arch = load("roster.json"), load("archetypes.json")
        entry = next(x for x in roster["companies"] if x["slug"] == SLUG)
        again = W.build_world(entry, arch, roster["master_seed"], roster)
        self.assertEqual(sha(canon(c.w)), sha(canon(again.w)))

    def test_schema_and_refs(self):
        w = build().w
        schema = load("schema/world.v1.json")
        self.assertEqual(V.validate(w, schema), [])
        self.assertEqual(V.check_refs(w, schema), [])

    def test_plant_margins_hold(self):
        for pl in build().w["plants"]:
            m = dict(pl["margin"])
            PL.assert_margin(m, pl["class"], pl["id"])
            if m["direction"] == "categorical":
                self.assertIsNone(pl["margin"]["ratio"], pl["id"])

    def test_plant_ids_unique(self):
        ids = [p["id"] for p in build().w["plants"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_roster_event_leaves_traces(self):
        c = build()
        evs = {e["id"]: e for e in c.w["events"]}
        for e in c.e["events"]:
            self.assertIn(e["id"], evs)
            for t in evs[e["id"]]["expected_traces"]:
                self.assertTrue(t["record_ids"], f"{e['id']} {t['trace']} has no records")

    def test_open_deals_have_ordered_history(self):
        w = build().w
        by = {}
        for ev in w["stage_events"]:
            by.setdefault(ev["opportunity_id"], []).append(ev["entered_date"])
        for o in w["opportunities"]:
            dates = by.get(o["id"], [])
            self.assertTrue(dates, o["id"])
            self.assertLessEqual(o["created_date"], min(dates), o["id"])
            if o["status"] != "open":
                self.assertLessEqual(max(dates), o["close_date"], o["id"])

    def test_documents_match_contracts(self):
        w = build().w
        ks = {k["id"]: k for k in w["contracts"]}
        for d in w["documents"]:
            f = d["expected"]["fields"]
            if not f or d["kind"] != "order_form":
                continue
            k = ks[d["contract_id"]]
            self.assertEqual(f["start_date"]["value"], k["start_date"])
            self.assertEqual(f["end_date"]["value"], k["end_date"])
            self.assertEqual(f["arr"]["value"], k["annual_value"])

    def test_only_example_or_free_mail_domains(self):
        w = build().w
        free = set(w["company"]["free_mail_domains"])
        for x in w["contacts"]:
            dom = x["email"].split("@")[1]
            self.assertTrue(dom.endswith(".example") or dom in free, x["email"])

    def test_skips_are_logged_with_reasons(self):
        for s in build().skipped:
            self.assertTrue(s["reason"])

    def test_line_items_in_deal_currency(self):
        c = build()
        ks = {k["id"]: k for k in c.w["contracts"]}
        for o in c.w["opportunities"]:
            t = o["deal_terms"]
            if not t:
                continue
            total = sum(li["quantity"] * li["net_price"] for li in t["line_items"] if li["charge_type"] != "one_time")
            self.assertAlmostEqual(o["amount"], total, delta=max(0.02, 1e-6 * total), msg=o["id"])
            k = ks.get(o["contract_id"])
            if k and k["opportunity_id"] == o["id"]:
                self.assertEqual(k["currency"], o["currency"], o["id"])

    def test_no_unplanted_bunching(self):
        c = build()
        for line in c.approval_lines:
            u, v = PL._bunch_counts(c, float(line))
            planted = line == 20 and any(p["finding_type"] == "bunching" for p in c.w["plants"])
            if not planted:
                self.assertFalse(u >= 5 and u >= 3 * v, f"{line}% line: {u} under vs {v} over")

    def test_amendments_on_anniversaries_and_flat_contracts(self):
        import world as Wm
        c = build()
        ks = {k["id"]: k for k in c.w["contracts"]}
        for am in c.w["amendments"]:
            k = ks[am["contract_id"]]
            if am["annual_change"] == 0.0:
                continue
            self.assertEqual(Wm.anniversary_on_or_after(k, day(am["effective_date"])), day(am["effective_date"]),
                             am["id"])
            self.assertFalse(Wm.uplift_of(c, k), am["id"])

    def test_as_of_bound(self):
        w = build().w
        asof = w["company"]["as_of"]
        for ev in w["stage_events"]:
            self.assertLessEqual(ev["entered_date"], asof)
        for a in w["activities"]:
            self.assertLessEqual(a["date"], asof)

    def test_cp1252_company_has_non_ascii_people_and_one_encoding_per_skill(self):
        w = build().w   # oddfathom carries both bom and cp1252
        kinds = {m["kind"]: set(m["skills"]) for m in w["company"]["messy"]}
        self.assertIn("cp1252", kinds)
        self.assertFalse(kinds.get("bom", set()) & kinds["cp1252"])
        self.assertTrue(any(not c["first_name"].isascii() for c in w["contacts"]))
        self.assertTrue(any(not e["name"].isascii() for e in w["employees"] if e["role"] == "ae"))
        self.assertTrue(all(c["email"].isascii() for c in w["contacts"]))

    def test_two_rep_team_gets_two_territory_decoys(self):
        w = build().w
        self.assertGreaterEqual(sum(p["skill"] == "territories" and p["class"] == "decoy" for p in w["plants"]), 2)

    def test_underbilled_share_is_measured_and_clear_of_tolerance(self):
        for pl in build().w["plants"]:
            if pl["finding_type"] == "underbilled":
                self.assertLess(pl["margin"]["value"], 100.0)
                self.assertGreaterEqual(pl["margin"]["value"], 1.3 * pl["margin"]["threshold"])

    def test_skipped_stage_is_absent_from_the_path(self):
        w = build().w
        for pl in w["plants"]:
            if pl["finding_type"] == "skipped_stage" and pl["class"] == "recall":
                oid = pl["record_ids"][0]
                stage = pl["expected"]["handling"].rsplit(" skipped ", 1)[1]
                self.assertNotIn(stage, [e["stage"] for e in w["stage_events"] if e["opportunity_id"] == oid])

    def test_every_won_deal_is_billed_or_waits_for_its_contract(self):
        w = build().w
        asof = w["company"]["as_of"]
        billed = {i["opportunity_id"] for i in w["invoices"]} | {k["opportunity_id"] for k in w["contracts"]}
        for o in w["opportunities"]:
            if o["status"] == "won" and o["deal_terms"] and o["close_date"] <= asof and not o["contract_id"]:
                self.assertTrue(o["id"] in billed or (o["deal_terms"]["contract_start"] or "") > asof, o["id"])


def _stated(s):
    """(value, half-step) of a stated amount the way claim-check reads it: '$1.25M', 'EUR 44k', '13k', '$950'."""
    import re
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s*([kM]?)\s*$", s.strip())
    num, suf = m.group(1).replace(",", ""), m.group(2)
    dec = len(num.split(".")[1]) if "." in num else 0
    mult = {"k": 1e3, "M": 1e6, "": 1.0}[suf]
    return float(num) * mult, 0.5 * mult * 10 ** -dec


class TestFix6Plants(unittest.TestCase):
    """Bench faults found in run2: each plant must be decidable by the skill's documented method."""

    def test_footing_value_is_the_sum_of_the_stated_cells(self):
        # claim-check foots the cells as written (method.md: Footing), so the key's parts_sum is their sum
        for slug in ("oddfathom", "brushkettle"):
            w = build(slug).w
            sec = next(s for s in w["qbr"]["sections"] if s["heading"] == "Bookings by quarter")
            rows = [ln for ln in sec["lines"][2:] if not ln.startswith("| Total")]
            parts = sum(_stated(ln.strip().strip("|").split("|")[1])[0] for ln in rows)
            pl = next(p for p in w["plants"] if p["finding_type"] == "non_footing_total")
            self.assertAlmostEqual(pl["expected"]["value"], parts, places=2, msg=slug)

    def test_restated_bookings_cannot_agree_with_the_stated_figure(self):
        # method.md: claims conflict when their half-step intervals don't meet; touching intervals agree
        for slug in ("oddfathom", "brushkettle"):
            cl = {x["id"]: x for x in build(slug).w["qbr"]["claims"]}
            (a, sa), (b, sb) = _stated(cl["bookings_prev"]["value"]), _stated(cl["bookings_prev_restated"]["value"])
            self.assertGreater(abs(a - b), sa + sb, slug)

    def test_amendments_stay_on_flat_contracts_in_every_built_company(self):
        import world as Wm
        for slug in ("oddfathom", "kestrelane"):
            c = build(slug)
            ks = {k["id"]: k for k in c.w["contracts"]}
            for am in c.w["amendments"]:
                if am["annual_change"] != 0.0:
                    self.assertFalse(Wm.uplift_of(c, ks[am["contract_id"]]), f"{slug} {am['id']}")

    def test_credit_rebill_decoy_sits_on_a_contract_billed_as_sold(self):
        # a contract cut short (churn_largest) is billed for fewer months than the deal says: the decoy can't sit there
        c = build("fernhollow")
        ks = {k["opportunity_id"]: k for k in c.w["contracts"] if k["opportunity_id"]}
        opp = {o["id"]: o for o in c.w["opportunities"]}
        for pl in c.w["plants"]:
            if pl["finding_type"] == "billing_exception" and "credited and re-billed" in pl["expected"]["handling"]:
                oid = pl["record_ids"][0]
                self.assertEqual(ks[oid]["term_months"], opp[oid]["deal_terms"]["term_months"], pl["id"])

    def test_true_fit_plant_is_measured_and_keyed_in_the_skill_names(self):
        import keys as KY
        for slug in ("oddfathom", "corbelite"):
            w = build(slug).w
            pls = [p for p in w["plants"] if p["finding_type"] == "true_fit_attributes"]
            if slug == "corbelite":   # one segment, fit range straddles both size bands: no recoverable signal
                self.assertEqual(pls, [], slug)
                self.assertTrue(any(s["finding_type"] == "true_fit_attributes" for s in build(slug).skipped))
                continue
            self.assertEqual(len(pls), 1, slug)
            names = pls[0]["expected"]["value"].split("|")
            self.assertTrue(names, slug)
            for n in names:
                self.assertRegex(n, r"^(industry|size_band|tech:[a-z]+-[a-z])$")
            self.assertEqual(pls[0]["margin"]["direction"], "above")
            chk = next(x for x in KY.build_key(w)["checks"] if x["id"] == pls[0]["id"])
            self.assertEqual(chk["locate"]["regex"]["attr"], "^(" + "|".join(re.escape(n) for n in names) + ")$")


if __name__ == "__main__":
    unittest.main()


class TestDocumentCurrencies(unittest.TestCase):
    """Every currency a company sells in appears in at least one readable (hazard-free) document."""

    def test_each_contract_currency_has_a_readable_document(self):
        import glob
        paths = sorted(glob.glob(os.path.join(BENCH, "worlds", "*", "world.json")))
        if not paths:
            self.skipTest("no generated worlds (run bench/gen/world.py --all)")
        for path in paths:
            with open(path, encoding="utf-8") as fh:
                w = json.load(fh)
            kc = {k["id"]: k["currency"] for k in w["contracts"]}
            sold = {k["currency"] for k in w["contracts"] if k["opportunity_id"] and k["status"] in ("active", "renewed")}
            seen = {kc.get(d.get("contract_id")) for d in w["documents"] if d.get("hazard") in (None, "none")}
            self.assertLessEqual(sold, seen, f"{w['company']['slug']}: no readable document in {sorted(sold - seen)}")
