#!/usr/bin/env python3
"""Tests for CSV formula safety and Wilson intervals on outcome rates. Run: python3 -m unittest -q (from this folder)."""

import csv
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import territories as m  # noqa: E402
from test_territories import SAMPLE, acct, run  # noqa: E402


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class FormulaSafety(unittest.TestCase):
    def test_rule(self):
        for bad in ('=HYPERLINK("x")', "+cmd", "-2+3", "@SUM(A1)", "\tx", "\rx"):
            self.assertEqual(m.csv_safe(bad), "'" + bad, repr(bad))
        for ok in ("-12%", "+15%", "-1,234.5", "-", "Acme", "", "a=b"):
            self.assertEqual(m.csv_safe(ok), ok, repr(ok))
        self.assertEqual(m.csv_safe(-3.5), -3.5)

    def test_moves_neutralise_a_formula_account_name(self):
        rows = [acct("P1", "R1", 100, name="Parent"), acct("C1", "R2", 10, parent_id="P1", name='=HYPERLINK("x")'),
                acct("A2", "R2", 100, name="Other")]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.csv")
            with open(path, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
                w.writeheader()
                w.writerows(rows)
            out = os.path.join(d, "o")
            code, msg = run("--accounts", path, "--as-of", "2026-12-01", "--out", out)
            self.assertEqual(code, 0, msg)
            mv = {r["account_id"]: r for r in read_csv(os.path.join(out, "moves.csv"))}
            self.assertEqual(mv["C1"]["account_name"], "'=HYPERLINK(\"x\")")
            float(mv["C1"]["potential"])


class WilsonOnRates(unittest.TestCase):
    def test_worked_values(self):
        lo, hi = m.wilson(15, 20)
        self.assertEqual((round(lo, 3), round(hi, 3)), (0.531, 0.888))
        self.assertIsNone(m.wilson(0, 0))

    def test_rate_tests_carry_n_and_interval(self):
        recs = {f"A{i}": {"win_rate": [1 if i < 15 else 0]} for i in range(20)}
        recs.update({f"B{i}": {"win_rate": [1 if i < 5 else 0]} for i in range(20)})
        keys = {u: u[0] for u in recs}
        t = m.prepare_test(keys, recs, {}, "win_rate", m.DEFAULTS)
        self.assertEqual(t["n"], {"A": 20, "B": 20})
        self.assertEqual(t["interval_95"], {"A": [0.531, 0.888], "B": [0.112, 0.469]})
        size = m.prepare_test(keys, {u: {"deal_size": [10.0] * 10} for u in recs}, {}, "deal_size", m.DEFAULTS)
        self.assertNotIn("interval_95", size)   # medians, not rates


@unittest.skipUnless(os.path.exists(os.path.join(SAMPLE, "territory_accounts.csv")), "sample data not generated")
class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "r")
        code, msg = run("--accounts", os.path.join(SAMPLE, "territory_accounts.csv"),
                        "--reps", os.path.join(SAMPLE, "territory_reps.csv"),
                        "--history", os.path.join(SAMPLE, "territory_history.csv"),
                        "--target", "30000000", "--as-of", "2026-12-01", "--out", cls.out)
        assert code == 0, msg

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_segment_options_end_with_rates_by_group(self):
        with open(os.path.join(self.out, "segment_options.csv"), newline="") as fh:
            head = next(csv.reader(fh))
        # the rates by group, then the separation status appended after them (test_separation_status)
        self.assertEqual(head[-3:], ["win_rate_by_group", "retention_by_group", "separation"])
        rows = read_csv(os.path.join(self.out, "segment_options.csv"))
        cells = [r["win_rate_by_group"] for r in rows if r["win_rate"].startswith(("separates", "no clear"))]
        self.assertTrue(cells)
        for c in cells:
            self.assertRegex(c, r"^[^;]+ \d+% \(n=\d+, 95% \d+%-\d+%(, small sample)?\)")

    def test_summary_and_report_show_intervals(self):
        with open(os.path.join(self.out, "territories_summary.json")) as fh:
            s = json.load(fh)
        rows = [r for r in s["segments"]["options"] if r.get("outcomes")]
        wr = next(r["outcomes"]["win_rate"] for r in rows if r["outcomes"]["win_rate"]["verdict"] != "not assessed")
        self.assertEqual(set(wr["interval_95"]), set(wr["by_group"]))
        with open(os.path.join(self.out, "report.md")) as fh:
            text = fh.read()
        line = next(x for x in text.splitlines() if "Win rate by group:" in x)
        self.assertRegex(line, r"\d+% \(n=\d+, 95% \d+%-\d+%(, small sample)?\)")


if __name__ == "__main__":
    unittest.main()
