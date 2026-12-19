#!/usr/bin/env python3
"""The renewals preset, on the revops-renewals example output and on edited copies of it.
Run: python3 -m unittest test_renewals_preset.py (from this folder)."""

import csv
import json
import os
import shutil
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_presets import EXAMPLES, FOLDERS, Base, have, load, save  # noqa: E402

SRC = os.path.join(EXAMPLES, "renewals")


def read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@unittest.skipUnless(os.path.isfile(os.path.join(SRC, "renewals_summary.json")), "examples/renewals missing")
class Renewals(Base):
    def copy(self, edit=None, drop=()):
        folder = os.path.join(self.dir, "src")
        shutil.copytree(SRC, folder)
        for name in drop:
            os.remove(os.path.join(folder, name))
        if edit:
            p = os.path.join(folder, "renewals_summary.json")
            s = load(p)
            edit(s)
            save(p, s)
        return folder

    def build(self, folder=SRC):
        spec, _, html = self.preset("renewals", folder)
        self.common(spec, html)
        return spec, html

    def data(self, name):
        return read(os.path.join(self.dir, "renewals", "data", name))

    def by_id(self, spec):
        return {w["id"]: w for w in spec["widgets"] if w.get("id")}

    def tiles(self):
        return {r["metric"]: r["value"] for r in self.data("kpis.csv")}

    def test_tiles_match_the_skills_summary(self):
        self.build()
        s, t = load(os.path.join(SRC, "renewals_summary.json")), self.tiles()
        self.assertEqual(float(t["due_90"]), sum(s["buckets"][b] for b in ("T-30", "T-60", "T-90")))
        self.assertEqual(float(t["missed"]), len(s["missed_notice_windows"]))
        self.assertEqual(float(t["at_risk"]), len(s["at_risk_action"]))
        # NRR and GRR lead with the trailing 12 months, the annual convention; the quarter follows under its own name
        self.assertEqual(float(t["nrr"]), s["retention"]["headline"]["nrr_pct"])
        self.assertEqual(float(t["grr"]), s["retention"]["headline"]["grr_pct"])
        spec, _ = self.build()
        q = s["retention"]["latest_quarter"]
        self.assertIn(f"Quarterly NRR {q['nrr_pct']:.1f}% ({q['period']}, one quarter)", json.dumps(spec))
        self.assertIn(f"Quarterly GRR {q['grr_pct']:.1f}% ({q['period']}, one quarter)", json.dumps(spec))
        self.assertNotEqual(float(t["nrr"]), q["nrr_pct"])

    def test_a_summary_without_the_annual_figure_keeps_the_quarter(self):
        spec, _ = self.build(self.copy(lambda s: s["retention"].pop("headline"), ()))
        s, t = load(os.path.join(SRC, "renewals_summary.json")), self.tiles()
        self.assertEqual(float(t["nrr"]), s["retention"]["latest_quarter"]["nrr_pct"])
        self.assertNotIn("Quarterly NRR", json.dumps(spec))

    def test_charts_cover_deadlines_risk_uplift_and_retention(self):
        spec, html = self.build()
        w = self.by_id(spec)
        for x in ("value-by-bucket", "deadlines-by-month", "at-risk-value", "uplift-check", "retention-trend", "notice-calendar"):
            self.assertIn(x, w)
        ahead = [r for r in read(os.path.join(SRC, "renewal_calendar.csv")) if r["status"] == "open" and r["days_to_deadline"]
                 and int(r["days_to_deadline"]) >= 0]
        self.assertEqual(sum(int(float(r["contracts"])) for r in self.data("notice_deadlines_by_month.csv")), len(ahead))
        days = [r["notice_deadline"] for r in self.data("notice_calendar.csv") if r["notice_deadline"]]
        self.assertEqual(days, sorted(days))
        self.assertNotIn("Window not stated", html)      # the tiles say these are single quarters

    def test_currencies_are_never_added(self):
        spec, _ = self.build()
        s = load(os.path.join(SRC, "renewals_summary.json"))
        usd = {r["bucket"]: r["annual_value"] for r in s["arr_at_stake"] if r["currency"] == "USD"}
        self.assertEqual({r["bucket"]: float(r["annual_value"]) for r in self.data("renewal_value.csv")}, usd)
        self.assertIn("EUR, USD", spec["notes"])

    def test_missing_parts_say_not_assessed_not_zero(self):
        def edit(s):
            for k in ("arr_movements", "signals", "contacts"):
                s["inputs"].pop(k, None)
            s["at_risk"], s["at_risk_action"], s["missed_notice_windows"] = [], [], []
            s["health"]["accounts_scored"] = 0
            s["deadlines"]["computed"] = 0
            s["retention"].update(latest_quarter=None, latest_month=None, headline=None)
        spec, html = self.build(self.copy(edit, ("at_risk.csv", "retention.csv", "uplift.csv")))
        t = self.tiles()
        self.assertEqual([t[k] for k in ("missed", "at_risk", "nrr", "grr")], ["", "", "", ""])
        text = self.by_id(spec)["not-assessed"]["text"]
        for part in ("At-risk", "NRR and GRR", "Uplift"):
            self.assertIn(part, text)
        self.assertNotIn("0 accounts need action", json.dumps(spec))

    def test_a_run_with_no_one_at_risk_shows_zero(self):
        spec, _ = self.build(self.copy(lambda s: s.update(at_risk=[], at_risk_action=[]), ("at_risk.csv",)))
        self.assertEqual(float(self.tiles()["at_risk"]), 0)
        self.assertIn("0 accounts need action", spec["takeaways"][1])

    def test_summary_alone_still_builds(self):
        names = [n for n in os.listdir(SRC) if n.endswith(".csv")]
        spec, _ = self.build(self.copy(None, names))
        self.assertIn("not-assessed", self.by_id(spec))


class MoreMeasures(Base):
    """Figures with no tile: a row only when the run assessed them."""
    def rows(self, kind, name, edit):
        folder = os.path.join(self.dir, "src")
        shutil.copytree(os.path.join(EXAMPLES, FOLDERS[kind]), folder)
        p = os.path.join(folder, name)
        s = load(p)
        edit(s)
        save(p, s)
        spec, _, html = self.preset(kind, folder)
        self.common(spec, html)
        p = os.path.join(self.dir, kind, "data", "more_measures.csv")
        return {r["measure"]: (r["value"], r["basis"]) for r in read(p)} if os.path.isfile(p) else None

    @unittest.skipUnless(have("deal_desk"), "examples/deal-desk missing")
    def test_deal_desk(self):
        na = {"not_assessed": "needs quotes"}

        def edit(s):
            s["quote_turnaround"] = {"all": {"n": 4, "median": 6.5, "p90": 20.0}}
            s["booking_accuracy"] = {"all": {"k": 0, "n": 8, "share": 0.0, "small_sample": True}}
            s["non_standard_share"], s["quote_data_integrity"] = na, na
        self.assertEqual(self.rows("deal_desk", "deal_desk_summary.json", edit), {
            "Quote turnaround, created to ready to send": ("6.5 business hours median, 20 at the 90th percentile", "4 sent quotes"),
            "Bookings right first time": ("0.0%", "0 of 8, small sample")})

    @unittest.skipUnless(have("deal_desk"), "examples/deal-desk missing")
    def test_nothing_assessed_means_no_table(self):
        def edit(s):
            for k in ("quote_turnaround", "booking_accuracy", "non_standard_share", "quote_data_integrity"):
                s.pop(k, None)
        self.assertIsNone(self.rows("deal_desk", "deal_desk_summary.json", edit))

    @unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
    def test_pipeline(self):
        def edit(s):
            s["slippage"]["push_rate"] = {"open_deals": 8, "pushed_later_period": 2, "push_rate": 0.25}
            s.pop("sales_cycle", None)
        self.assertEqual(self.rows("pipeline", "pipeline_summary.json", edit),
                         {"Open deals pushed to a later month or quarter": ("25.0%", "2 of 8")})


if __name__ == "__main__":
    unittest.main()
