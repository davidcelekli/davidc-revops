#!/usr/bin/env python3
"""Third review: with a fiscal year that doesn't start in January, a source's plain "2025-Q3" doesn't prove a claim about
FY2025-Q3. Run: python3 -m unittest test_review5 (from this folder)."""

import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

import check_claims as cc

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE = os.path.normpath(os.path.join(HERE, "..", "..", "..", "examples", "pipeline-forecast", "pipeline_summary.json"))


class PlainQuarters(unittest.TestCase):
    def verdict(self, period, cell, value="$36,000", start=2, text=None, js=False, **source):
        with tempfile.TemporaryDirectory() as d:
            if js:
                with open(os.path.join(d, "s.json"), "w") as fh:
                    json.dump({"billings": {"period": cell, "amount": 36000}}, fh)
                spec = {"json": "s.json", "path": "billings.amount", **source}
            else:
                with open(os.path.join(d, "b.csv"), "w") as fh:
                    fh.write(f"quarter,billings\n{cell},36000\n2020-Q1,1\n")
                spec = {"file": "b.csv", "period_column": "quarter", "measure": "billings", "agg": "sum", **source}
            text = text or f"Billings in {period} were {value}."
            cfg = dict(cc.DEFAULTS, fiscal_year_start_month=start)
            out = cc.check_claim({"id": "1", "text": text, "value": value, "period": period, "source": spec},
                                 cc.normalise(text)[0], cc.Sources(d, {}), cfg)
            return out["verdict"], out["settle"]

    def test_a_calendar_quarter_does_not_prove_a_fiscal_one(self):
        for js in (False, True):
            v, why = self.verdict("FY2025-Q3", "2025-Q3", js=js)
            self.assertEqual(v, "PARTIAL")
            self.assertIn("2025-Q3 with no FY", why)

    def test_nor_does_it_disprove_it(self):
        self.assertEqual(self.verdict("FY2025-Q3", "2025-Q3", value="$40,000")[0], "UNVERIFIED")

    def test_the_fy_in_the_sentence_counts(self):
        self.assertEqual(self.verdict("2025-Q3", "2025-Q3", text="FY25 Q3 billings were $36,000.")[0], "PARTIAL")

    def test_near_misses_stay_true(self):
        for args, kw in ((("FY2025-Q3", "FY2025-Q3"), {}), (("FY2025-Q3", "2025-Q3"), {"start": 1}), (("2025-Q3", "2025-Q3"), {}),
                         (("FY2025-Q3", "2024-08-15"), {}), (("FY2025-Q3", "2025-Q3"), {"quarters": "fiscal"}),
                         (("FY2025-Q3", "FY2025-Q3"), {"js": True})):
            self.assertEqual(self.verdict(*args, **kw)[0], "TRUE", (args, kw))


@unittest.skipUnless(os.path.exists(PIPELINE), "installed on its own: no sibling example outputs")
class PackFromFiscalFiles(unittest.TestCase):
    """The pipeline output names its quarter FY2026-Q4; the revenue files write the same fiscal quarter as 2026-Q4."""

    def build(self, window_end=None, start=8):
        with tempfile.TemporaryDirectory() as d:
            def table(name, *rows):
                with open(os.path.join(d, name), "w", newline="") as fh:
                    w = csv.DictWriter(fh, list(rows[0]))
                    w.writeheader()
                    w.writerows(rows)
            kept = {"quarter": "2026-Q4", "window": "trailing 12 months", "nrr_pct": 104.0, "grr_pct": 91.0,
                    "logos_start": 80, "logos_churned": 2}
            table("revenue_retention.csv", dict(kept, window_end=window_end) if window_end else kept)
            table("revenue_targets.csv", *[{"metric": m, "period": "2026-Q4", "window": w, "target": t} for m, w, t in (
                ("nrr_pct", "trailing 12 months", 105), ("grr_pct", "trailing 12 months", 90),
                ("arr", "quarter", 2000000), ("net_new_arr", "quarter", 100000))])
            table("revenue_arr_bridge.csv", {"quarter": "2026-Q4", "start": 1800000, "new": 120000, "expansion": 40000,
                                             "contraction": 10000, "churn": 50000, "end": 1900000, "net_new": 100000})
            table("revenue_at_risk.csv", {"month": "2026-06", "account": "Acme", "arr_lost": 50000})
            with open(PIPELINE) as fh:
                pipeline = json.loads(re.sub(r'"(\d{4}-Q[1-4])"', r'"FY\1"', fh.read()))
            for name, body in (("pipeline_summary.json", pipeline),
                               ("cfg.json", {"fiscal_year_start_month": start})):
                with open(os.path.join(d, name), "w") as fh:
                    json.dump(body, fh)
            out = os.path.join(d, "out")
            p = subprocess.run([sys.executable, os.path.join(HERE, "build_pack.py"),
                                "--kind", "qbr", "--pipeline", d, "--revenue", d, "--config", os.path.join(d, "cfg.json"),
                                "--out", out], capture_output=True, text=True)
            pack = os.path.join(out, "pack.md")
            text = ""
            if os.path.exists(pack):
                with open(pack) as fh:
                    text = fh.read()
            return p.returncode, text, p.stdout + p.stderr

    def test_the_documented_revenue_files_build(self):
        for window_end in (None, "2026-07", "2026-07-31"):
            code, pack, log = self.build(window_end)
            self.assertEqual(code, 0, log)
            for shown in ("$1.90M", "95%", "100%", "104.0%", "ARR lost or contracting so far in FY2026-Q4: $50k"):
                self.assertIn(shown, pack)

    def test_files_dated_by_the_calendar_still_do_not_prove_a_fiscal_quarter(self):
        code, pack, log = self.build("2026-12")
        self.assertEqual((code, pack), (1, ""), log)
        self.assertIn("2026-Q4 with no FY", log)

    def test_a_january_year_is_unchanged(self):
        self.assertEqual(self.build("2026-12", start=1)[0], 0)


if __name__ == "__main__":
    unittest.main()
