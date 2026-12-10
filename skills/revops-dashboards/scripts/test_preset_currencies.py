#!/usr/bin/env python3
"""The deal-desk preset on a run in several currencies: amounts are never added or compared across currencies.

The fixture is real revops-deal-desk output (fixtures/deal_desk_currencies/): won deals in USD (3), EUR (2), JPY (1)
and one with no currency written; leakage USD 6,900, EUR 3,000, unstated 4,800; JPY billed in full; a USD double
billing of 27,000; approvals below policy in USD and EUR.
Run: python3 -m unittest test_preset_currencies.py (from this folder)."""

import csv
import json
import os
import shutil
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import presets  # noqa: E402
import story  # noqa: E402
from test_presets import EXAMPLES, FOLDERS, Base, have, load, save  # noqa: E402

FIXTURE = os.path.join(HERE, "fixtures", "deal_desk_currencies")
# totals that only exist if two currencies were added: leakage EUR+USD, all leakage, list and net over all deals,
# leakage plus double billing in USD+EUR
CROSS_SUMS = ("9900", "14700", "120000", "91200", "36900", "9.9k", "14.7k", "120.0k", "91.2k")


def rows(out, data):
    with open(os.path.join(out, data), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class MultiCurrency(Base):
    def build(self, folder=FIXTURE):
        spec, _, html = self.preset("deal_desk", folder)
        return spec, html, os.path.join(self.dir, "deal_desk")

    def tile(self, spec, frag):
        return [w for w in spec["widgets"] if w["type"] == "kpi" and frag in w["title"].lower()][0]

    def kpi_value(self, out, key):
        return {r["metric"]: r["value"] for r in rows(out, "data/kpis.csv")}[key]

    def test_page_says_amounts_are_not_added(self):
        spec, html, _ = self.build()
        self.assertIn("Amounts in 4 currencies are not added", spec["notes"])
        self.assertIn("USD, EUR, JPY and no currency stated", spec["notes"])
        self.assertIn("Amounts in 4 currencies are not added", html)

    def test_leakage_tile_shows_the_currency_with_most_deals(self):
        spec, html, out = self.build()
        t = self.tile(spec, "leakage")
        self.assertIn("USD", t["title"])
        self.assertEqual(float(self.kpi_value(out, "leakage")), 6900)
        self.assertEqual(t["format"], "$0.0a")  # one currency per tile, so its own symbol
        for part in ("EUR 3.0k", "JPY 0", "4.8k"):
            self.assertIn(part, t["detail"])

    def test_average_discount_tile_shows_the_currency_with_most_deals(self):
        spec, _, out = self.build()
        t = self.tile(spec, "average discount")
        self.assertIn("USD", t["title"])
        self.assertEqual(float(self.kpi_value(out, "avg_discount")), 25.7)
        self.assertIn("EUR 24.0%", t["detail"])

    def test_no_amount_is_added_across_currencies(self):
        spec, html, out = self.build()
        for fn in os.listdir(os.path.join(out, "data")):
            with open(os.path.join(out, "data", fn), encoding="utf-8") as fh:
                text = fh.read()
            for x in CROSS_SUMS[:6]:
                self.assertNotIn(x, text, fn)
        for t in spec["takeaways"] + [s["claim"] for s in spec["sections"]] + [w["title"] for w in spec["widgets"]]:
            for x in CROSS_SUMS:
                self.assertNotIn(x, t.replace(",", ""))

    def test_exceptions_and_waterfall_are_drawn_per_currency(self):
        spec, _, out = self.build()
        ids = {w.get("id"): w for w in spec["widgets"]}
        usd = {r["exception"]: float(r["amount_at_stake"]) for r in rows(out, ids["billing-exceptions"]["data"])}
        self.assertEqual(usd, {"Possible leakage": 6900, "Possible double billing": 27000})
        self.assertIn("USD", ids["billing-exceptions"]["title"])
        eur = {r["exception"]: float(r["amount_at_stake"]) for r in rows(out, ids["billing-exceptions-eur"]["data"])}
        self.assertEqual(eur, {"Possible leakage": 3000})
        wf = [float(r["amount"]) for r in rows(out, ids["leakage-waterfall"]["data"])]
        self.assertEqual(wf, [70000, -18000, 52000])
        wf_eur = [float(r["amount"]) for r in rows(out, ids["leakage-waterfall-eur"]["data"])]
        self.assertEqual(wf_eur, [20000, -4800, 15200])
        self.assertTrue(ids["leakage-waterfall-eur"]["format"].startswith("€"))
        more = [s for s in spec["sections"] if s.get("more")][0]["widgets"]
        for x in ("billing-exceptions-eur", "leakage-waterfall-eur", "leakage-waterfall-jpy"):
            self.assertIn(x, more)

    def test_realization_is_one_series_per_currency(self):
        spec, _, out = self.build()
        rz = [w for w in spec["widgets"] if w.get("id") == "realization"][0]
        self.assertEqual(rz.get("series"), "currency")
        self.assertNotIn("Across all won deals", rz["so_what"])
        got = {(r["quarter"], r["currency"]): float(r["realization_pct"]) for r in rows(out, rz["data"])}
        self.assertEqual(got[("2026-Q1", "EUR")], 76.0)
        self.assertEqual(len(got), 4)

    def test_tables_name_the_currency_and_show_no_dollar(self):
        spec, _, out = self.build()
        for wid in ("approvals-below", "exceptions-list", "realization-detail"):
            w = [x for x in spec["widgets"] if x.get("id") == wid][0]
            fields = [c["field"] if isinstance(c, dict) else c for c in w["columns"]]
            self.assertIn("currency", fields, wid)
            for c in w["columns"]:
                if isinstance(c, dict):
                    self.assertFalse(c.get("format", "").startswith("$"), (wid, c))
        ap = rows(out, [x for x in spec["widgets"] if x.get("id") == "approvals-below"][0]["data"])
        self.assertEqual([r["currency"] for r in ap], ["USD", "EUR", "EUR"])  # most-deals currency first
        self.assertEqual([r["deal_id"] for r in ap][1:], ["D1", "D6"])  # largest first within EUR

    def test_story_budget_holds(self):
        spec, html, _ = self.build()
        self.common(spec, html)
        b = story.budget(spec)
        for k in ("kpi", "charts", "tables"):
            self.assertLessEqual(b[k], story.BUDGET[k], k)

    def test_null_totals_without_figures_are_not_assessed(self):
        src = os.path.join(self.dir, "src")
        shutil.copytree(FIXTURE, src)
        p = os.path.join(src, "deal_desk_summary.json")
        s = load(p)
        s["reconciliation"].pop("by_currency")
        s["discounts"].pop("weighted_discount_by_currency")
        save(p, s)
        spec, html, out = self.build(src)
        for frag in ("leakage", "average discount"):
            t = self.tile(spec, frag)
            self.assertIn("Not assessed", t["missing"])
            self.assertIn("currenc", t["missing"])
        self.assertEqual(self.kpi_value(out, "leakage"), "")
        for t in spec["takeaways"]:
            self.assertNotIn("$0", t)
            self.assertNotIn(" 0.0%", t)


class OneCurrencyBilledShort(Base):
    """Two currencies, but only EUR has anything billed short: the skill then writes one total (EUR 3,000) and no
    per-currency figures."""

    def test_the_total_is_named_as_the_currency_it_came_from(self):
        spec, _, html = self.preset("deal_desk", os.path.join(HERE, "fixtures", "deal_desk_one_currency_billed_short"))
        leak = [w for w in spec["widgets"] if w["type"] == "kpi" and "leakage" in w["title"].lower()][0]
        self.assertIn("USD", leak["title"])   # USD has the most won deals and nothing billed short
        self.assertIn("EUR 3.0k", leak["detail"])
        ex = [w for w in spec["widgets"] if str(w.get("id")).startswith("billing-exceptions")][0]
        self.assertIn("€3.0k", ex["title"])
        self.assertNotIn("not assessed", " ".join(spec["takeaways"]))

    def test_realization_falls_back_when_the_lead_currency_has_no_quarters(self):
        src = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(HERE, "fixtures", "deal_desk_one_currency_billed_short"), src)
        p = os.path.join(src, "realization.csv")
        with open(p, newline="", encoding="utf-8") as fh:
            keep = [r for r in csv.DictReader(fh) if not (r["dimension"] == "quarter" and r["currency"] == "USD")]
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(keep[0]))
            w.writeheader()
            w.writerows(keep)
        spec, _, _ = self.preset("deal_desk", src)
        rz = [w for w in spec["widgets"] if w.get("id") == "realization"][0]
        self.assertIn("In EUR", rz["title"])


@unittest.skipUnless(have("deal_desk"), "deal desk example missing")
class SingleCurrency(Base):
    def test_a_currency_without_a_symbol_is_named_on_the_tile(self):
        src = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["deal_desk"]), src)
        p = os.path.join(src, "deal_desk_summary.json")
        s = load(p)
        s["reconciliation"]["currency"] = "JPY"
        save(p, s)
        spec, _, _ = self.preset("deal_desk", src)
        leak = [w for w in spec["widgets"] if w["type"] == "kpi" and "leakage" in w["title"].lower()][0]
        self.assertEqual((leak["title"], leak["format"]), ("Possible leakage (JPY)", "0.0a"))

    def test_one_stated_currency_uses_its_symbol(self):
        src = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["deal_desk"]), src)
        p = os.path.join(src, "deal_desk_summary.json")
        s = load(p)
        s["reconciliation"]["currency"] = "EUR"
        save(p, s)
        spec, _, _ = self.preset("deal_desk", src)
        leak = [w for w in spec["widgets"] if w["type"] == "kpi" and "leakage" in w["title"].lower()][0]
        self.assertEqual(leak["format"], "€0.0a")
        wf = [w for w in spec["widgets"] if w.get("id") == "leakage-waterfall"][0]
        self.assertEqual(wf["format"], "€0.0a")
        self.assertNotIn("$", json.dumps(spec["takeaways"]) + wf["title"] + wf["y_label"])
        self.assertNotIn("notes", spec)

    def test_unstated_single_currency_page_is_unchanged(self):
        spec, _, _ = self.preset("deal_desk")
        self.assertNotIn("notes", spec)
        leak = [w for w in spec["widgets"] if w["type"] == "kpi" and "leakage" in w["title"].lower()][0]
        self.assertEqual((leak["title"], leak["format"]), ("Possible leakage", "$0.0a"))


if __name__ == "__main__":
    unittest.main()


class PipelineCurrency(Base):
    """The pipeline preset prints the pipeline run's currency (summary `currency`), not a fixed $."""

    def build(self, code=None, mixed=False):
        folder = os.path.join(self.dir, "pf")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS["pipeline"]), folder)
        path = os.path.join(folder, "pipeline_summary.json")
        s = load(path)
        s["currency"] = code
        s["currency_check"] = {"code": code, "mixed": mixed, "found": ["EUR", "GBP"] if mixed else ([code] if code else [])}
        save(path, s)
        spec, _, html = self.preset("pipeline", folder)
        return spec, html

    def money_formats(self, spec):
        return {w.get("format") for w in spec["widgets"] if "0.0a" in str(w.get("format") or "")}

    def tile(self, spec, key):
        return [w for w in spec["widgets"] if w["type"] == "kpi" and w.get("id", "").endswith(key)
                or w["type"] == "kpi" and key in w["title"].lower()][0]

    @unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
    def test_euro_run_uses_the_euro_sign(self):
        spec, html = self.build("EUR")
        self.assertEqual(self.money_formats(spec), {"€0.0a"})
        self.assertNotIn("($)", json.dumps(spec))
        self.assertIn('<p class="kpi-value">€', html)

    @unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
    def test_yen_run_names_the_code(self):
        spec, html = self.build("JPY")
        self.assertEqual(self.money_formats(spec), {"0.0a"})
        self.assertIn("(JPY)", self.tile(spec, "bookings")["title"])
        self.assertNotIn('<p class="kpi-value">$', html)
        self.assertIn("JPY ", json.dumps([w.get("title") for w in spec["widgets"]]))

    @unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
    def test_mixed_run_has_no_sign_and_says_why(self):
        spec, html = self.build(None, mixed=True)
        self.assertEqual(self.money_formats(spec), {"0.0a"})
        self.assertIn("several currencies (EUR, GBP)", spec["notes"])
        self.assertNotIn('<p class="kpi-value">$', html)

    @unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
    def test_no_currency_stated_keeps_the_dollar(self):
        spec, html = self.build(None)
        self.assertEqual(self.money_formats(spec), {"$0.0a"})
