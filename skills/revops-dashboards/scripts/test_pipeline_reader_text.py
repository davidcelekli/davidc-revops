#!/usr/bin/env python3
"""The pipeline dashboard's words match its own tables and the pipeline run, and carry no operator instructions.

Each test copies examples/pipeline-forecast to a temp folder and changes the one input that shows the case
(competitor-split loss rows, a forecast inside or above the reps' range, a next quarter with no target, reps with
fewer than 4 tracked quarters, a currency without a sign).
Run: python3 -m unittest test_pipeline_reader_text.py (from this folder)."""

import csv
import html as htmllib
import json
import os
import re
import shutil
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_presets import EXAMPLES, FOLDERS, Base, have, load, save  # noqa: E402


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def page_text(html):
    """What a reader sees: tags, scripts and styles out, entities decoded, whitespace collapsed."""
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    t = htmllib.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t)


@unittest.skipUnless(have("pipeline"), "examples/pipeline-forecast missing")
class PipelineReaderText(Base):
    def copy(self):
        folder = os.path.join(self.dir, "pf")
        if not os.path.isdir(folder):
            shutil.copytree(os.path.join(EXAMPLES, FOLDERS["pipeline"]), folder)
        return folder

    def summary(self, change):
        path = os.path.join(self.copy(), "pipeline_summary.json")
        s = load(path)
        change(s)
        save(path, s)

    def forecast(self, change):
        path = os.path.join(self.copy(), "forecast.csv")
        rows = read_csv(path)
        cols = list(rows[0].keys())
        for r in rows:
            change(r)
        write_csv(path, rows, cols)

    def build(self):
        spec, _, html = self.preset("pipeline", self.copy())
        return spec, html, os.path.join(self.dir, "pipeline")

    def w(self, spec, wid):
        return [x for x in spec["widgets"] if x.get("id") == wid][0]

    # 1. the loss headline and its table count the same thing
    def add_loss_rows(self, extra):
        path = os.path.join(self.copy(), "losses_by_reason.csv")
        rows = read_csv(path)
        cols = list(rows[0].keys())
        for reason, comp, n, amt in extra:
            r = {k: "" for k in cols}
            r.update(group_by="all", group="all", reason=reason, competitor=comp, lost_count=n, lost_amount=amt,
                     share_text=f"{n} of 1188", tested="False", stands_out="False")
            rows.append(r)
        write_csv(path, rows, cols)

    def test_loss_headline_counts_each_reason_across_its_competitor_rows(self):
        # Timing 180 alone; split by competitor it reaches 180 + 150 + 30 = 360, above No decision's 353
        self.add_loss_rows([("Timing", "Acme", 150, 9000000.0), ("Timing", "Brightco", 30, 15000000.0)])
        spec, html, out = self.build()
        w = self.w(spec, "losses-by-reason")
        self.assertTrue(w["title"].startswith("Timing is the commonest loss reason: 360 of 1188"), w["title"])
        rows = read_csv(os.path.join(out, w["data"]))
        self.assertEqual([r["reason"] for r in rows].count("Timing"), 1)
        self.assertEqual(float([r for r in rows if r["reason"] == "Timing"][0]["lost_count"]), 360)
        self.assertEqual([r for r in rows if r["reason"] == "Timing"][0]["share_text"], "360 of 1188")
        # by amount on the same rows: Timing 10.67m + 9m + 15m = 34.7m, ahead of Lost to competitor 19.9m
        self.assertIn("By amount, Timing leads", w["so_what"])
        self.assertIn("competitor", w["subtitle"].lower())

    def test_tied_loss_reasons_are_named_together(self):
        self.add_loss_rows([("Lost to competitor", "Acme", 10, 100.0)])   # 343 + 10 = 353, level with No decision
        spec, _, _ = self.build()
        title = self.w(spec, "losses-by-reason")["title"]
        self.assertIn("No decision", title)
        self.assertIn("Lost to competitor", title)
        self.assertNotIn("is the commonest", title)
        self.assertIn("353", title)

    # 2. "agree within" only when the gap is the call against the model
    def test_inside_range_states_the_call_to_model_gap(self):
        self.forecast(lambda r: r.update(amount="4500000.0") if (r["period"], r["method"]) == ("2026-Q4", "point estimate") else None)
        spec, _, _ = self.build()
        so = self.w(spec, "forecast-range")["so_what"]
        self.assertIn("$308.3k", so)        # rep call 4,191,700 vs model 4,500,000
        self.assertIn("$4.2m", so)
        self.assertNotIn("$1.4m", so)       # the commit-to-best-case width is not a gap between call and model

    def test_above_range_never_says_agree(self):
        self.forecast(lambda r: r.update(amount="6000000.0") if (r["period"], r["method"]) == ("2026-Q4", "point estimate") else None)
        spec, _, _ = self.build()
        so = self.w(spec, "forecast-range")["so_what"]
        self.assertNotIn("agree", so)
        self.assertIn("$354.1k above", so)  # 6,000,000 - 5,645,900 best case
        self.assertIn("$1.8m", so)          # rep call 4,191,700 vs model 6,000,000

    def test_inside_range_without_a_rep_call(self):
        def ch(r):
            if (r["period"], r["method"]) == ("2026-Q4", "point estimate"):
                r["amount"] = "4500000.0"
            if r["method"] == "rep call":
                r["amount"] = ""
        self.forecast(ch)
        spec, _, _ = self.build()
        so = self.w(spec, "forecast-range")["so_what"]
        self.assertNotIn("agree", so)
        self.assertNotIn("not assessed", so)
        self.assertIn("inside", so)

    # 3. a quarter with no coverage figure is not 0.0x
    def test_next_quarter_without_a_target_is_not_zero(self):
        self.summary(lambda s: s["coverage"]["next"].update(target=None, total=None, to_go=None, won_plus_open=None))
        spec, html, _ = self.build()
        words = " ".join(spec["takeaways"] + [x.get("title", "") + " " + str(x.get("so_what") or "") for x in spec["widgets"]])
        self.assertNotIn("2027-Q1 has 0.0x", words)
        self.assertNotIn("0.0x", page_text(html).split("Coverage is open pipeline")[0].split("2027-Q1")[-1][:40])
        self.assertIn("2027-Q1 has no target", words)

    def test_current_quarter_without_a_target_is_not_zero(self):
        self.summary(lambda s: s["coverage"]["current"].update(target=None, total=None, to_go=None, won_plus_open=None,
                                                               late=False))
        spec, html, _ = self.build()
        words = " ".join(spec["takeaways"] + [x.get("title", "") for x in spec["widgets"]]
                         + [x.get("text", "") for x in spec.get("sections") or []])
        self.assertNotIn("covers 0.0x", words)
        self.assertNotIn("covers 0.0x", page_text(html))
        self.assertIn("2026-Q4 has no target", words)

    def test_a_real_zero_still_reads_zero(self):
        self.summary(lambda s: s["coverage"]["next"].update(total=0.0, open_pipeline=0.0))
        spec, _, _ = self.build()
        self.assertIn("2027-Q1 has 0.0x", " ".join(spec["takeaways"]))

    # 4. the coverage column says which coverage it is
    def test_coverage_column_is_open_coverage_and_won_plus_open_is_added(self):
        spec, html, out = self.build()
        self.assertNotIn('<th scope="col" class=num>Total</th>', html)
        self.assertIn('<th scope="col" class=num>Open coverage</th>', html)
        w = self.w(spec, "coverage")
        rows = read_csv(os.path.join(out, w["data"]))
        self.assertIn("total", rows[0])     # the old key stays
        s = load(os.path.join(EXAMPLES, FOLDERS["pipeline"], "pipeline_summary.json"))
        self.assertAlmostEqual(float(rows[0]["won_plus_open"]), s["coverage"]["current"]["won_plus_open"], places=4)
        self.assertIn("Won + open coverage", w["note"])
        self.assertIn("2.1x", w["note"])    # 2026-Q4 won_plus_open 2.094

    # 5. the bias chart states the quarters it covers
    def reps_periods(self, periods):
        def ch(s):
            for r, p in zip(s["accuracy"]["reps"], periods):
                r["periods"] = p
        self.summary(ch)

    def test_bias_subtitle_uses_the_quarters_tracked(self):
        self.reps_periods([2] * 50)
        spec, _, _ = self.build()
        sub = self.w(spec, "rep-bias")["subtitle"]
        self.assertNotIn("last 4 quarters", sub)
        self.assertIn("last 2 quarters", sub)

    def test_bias_subtitle_with_uneven_history(self):
        self.reps_periods([1, 4, 2] + [4] * 50)
        spec, _, _ = self.build()
        sub = self.w(spec, "rep-bias")["subtitle"]
        self.assertNotIn("last 4 quarters", sub)
        self.assertIn("1 to 4 quarters", sub)

    def test_bias_takeaway_says_one_quarter_not_one_quarters(self):
        def ch(s):
            for r in s["accuracy"]["reps"]:
                r.update(bias=0.5, periods=1, verdict="no clear bias yet", over_optimistic=False, under_calling=False)
        self.summary(ch)
        spec, _, _ = self.build()
        hit = [t for t in spec["takeaways"] if "clear bias" in t]
        self.assertTrue(hit, spec["takeaways"])
        self.assertIn("over 1 quarter,", hit[0])

    # 6. no operator instructions on the page
    def test_no_cli_flags_or_file_pointers_for_the_reader(self):
        spec, html, _ = self.build()
        text = page_text(html)
        self.assertIsNone(re.search(r"(?<![\w-])--[a-z]", text), re.search(r".{60}(?<![\w-])--[a-z].{40}", text))
        self.assertNotIn("skill's file", text)
        self.assertNotIn("skill's seeded", text)
        b = [x for x in spec["widgets"] if x.get("id") == "kpi-bookings" or (x["type"] == "kpi" and "Bookings" in x["title"])][0]
        self.assertIn("No pacing chart", b["detail"])
        self.assertNotIn(".csv", b["detail"])

    # 7. table amounts carry the run's currency
    def test_deal_table_names_a_code_currency(self):
        self.summary(lambda s: s.update(currency="CAD", currency_check={"code": "CAD", "mixed": False, "found": ["CAD"]}))
        _, html, _ = self.build()
        self.assertIn(">Amount (CAD)</th>", html)

    def test_deal_table_with_a_sign_keeps_a_plain_header(self):
        self.summary(lambda s: s.update(currency="EUR", currency_check={"code": "EUR", "mixed": False, "found": ["EUR"]}))
        _, html, _ = self.build()
        self.assertIn(">Amount</th>", html)
        self.assertNotIn("Amount (EUR)", html)


if __name__ == "__main__":
    unittest.main()
