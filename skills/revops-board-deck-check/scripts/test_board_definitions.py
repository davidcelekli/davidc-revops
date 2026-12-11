#!/usr/bin/env python3
"""Board metrics in the definitions registry: runway, ARR per employee, LTV, LTV:CAC and logo churn rate (wiki
metrics pages; connective/reporting-dashboards.md). LTV and LTV:CAC are TRUE only with a stated churn basis.
Run: python3 -m unittest test_board_definitions.py (from this folder)."""

import json
import os
import subprocess
import sys
import unittest

from test_check_claims import Case, SCRIPT, write_csv

import check_claims as cc


class Registry(unittest.TestCase):
    def test_names_and_aliases(self):
        d = cc.Definitions()
        for name, want in (("runway", "runway"), ("cash runway", "runway"), ("months of runway", "runway"),
                           ("ARR per employee", "ARR per employee"), ("ARR per FTE", "ARR per employee"),
                           ("LTV", "customer lifetime value"), ("CLV", "customer lifetime value"),
                           ("customer lifetime value", "customer lifetime value"),
                           ("LTV:CAC", "LTV to CAC ratio"), ("LTV/CAC", "LTV to CAC ratio"),
                           ("LTV to CAC ratio", "LTV to CAC ratio"), ("LTV:CAC ratio", "LTV to CAC ratio"),
                           ("logo churn rate", "logo churn rate"), ("logo churn", "logo churn rate"),
                           ("customer churn rate", "logo churn rate")):
            got = d.lookup(name)[0]
            self.assertIsNotNone(got, name)
            self.assertEqual(got["name"], want, name)

    def test_cac_payback_formula_names_its_revenue_term(self):
        # consistency check: revops-marketing-performance's CAC payback is on new-customer ARR, this one on net new
        # ARR; wiki metrics/cac-payback-period.md lists both and says to state which is used
        f = cc.Definitions().lookup("cac payback")[0]["formula"]
        self.assertTrue(f.startswith("prior-period S&M / (net new ARR in the period x gross margin) x 12, in months"))
        self.assertIn("net new ARR version", f)
        self.assertIn("metrics/cac-payback-period.md", f)

    def test_cac_payback_revenue_term_picks_the_formula(self):
        # the label's revenue term picks the version (wiki metrics/cac-payback-period.md: state which is used);
        # plain "CAC payback" keeps its stated default, the net new ARR version
        d = cc.Definitions()
        plain = d.lookup("CAC payback")[0]
        self.assertEqual(plain["name"], "cac payback")
        self.assertIn("net new ARR version", plain["formula"])
        for label in ("CAC payback (net new ARR)", "cac payback (net-new arr)", "CAC payback period (net new ARR)"):
            self.assertIs(d.lookup(label)[0], plain, label)
        for label in ("CAC payback (new-customer ARR)", "CAC payback (new customer ARR)",
                      "cac payback months (new-customer arr)"):
            got = d.lookup(label)[0]
            self.assertIsNotNone(got, label)
            self.assertEqual(got["name"], "cac payback (new-customer arr)", label)
            self.assertIn("new-customer ARR x gross margin", got["formula"])
            self.assertIn("metrics/cac-payback-period.md", got["formula"])
        self.assertNotEqual(d.group("CAC payback (new-customer ARR)"), d.group("CAC payback (net new ARR)"))
        self.assertEqual(d.group("CAC payback"), d.group("CAC payback (net new ARR)"))
        self.assertIs(d.lookup("CAC payback target")[0], plain)
        self.assertTrue(d.lookup("CAC payback target (new-customer ARR)")[1])   # still read as a target
        # a user's definitions file can override one version without touching the other
        u = cc.Definitions({"definitions": [{"name": "CAC payback (new-customer ARR)", "formula": "mine"}]})
        self.assertEqual(u.lookup("CAC payback (new-customer ARR)")[0]["formula"], "mine")
        self.assertIn("net new ARR version", u.lookup("CAC payback")[0]["formula"])

    def test_bare_churn_is_not_logo_churn(self):
        # revenue churn and logo churn differ; "churn" alone is not claimed by either definition
        self.assertIsNone(cc.Definitions().lookup("churn")[0])
        self.assertIsNone(cc.Definitions().lookup("churn rate")[0])

    def test_each_has_formula_and_caveat(self):
        d = cc.Definitions()
        for name in ("runway", "ARR per employee", "customer lifetime value", "LTV to CAC ratio", "logo churn rate"):
            x = d.find(name)
            self.assertTrue(x.get("formula"), name)
            self.assertTrue(x.get("caveat"), name)
        self.assertIn("cash", d.find("runway")["formula"])
        self.assertIn("burn", d.find("runway")["formula"])
        self.assertTrue(d.find("ltv")["basis"])
        self.assertTrue(d.find("ltv:cac")["basis"])
        self.assertFalse(d.find("runway").get("basis"))

    def test_definitions_file_may_state_basis_and_caveat(self):
        cc.check_definitions({"definitions": [{"name": "ltv", "basis": "logo churn, trailing 12 months",
                                               "caveat": "gross-margin LTV"}]})
        with self.assertRaises(cc.InputError):
            cc.check_definitions({"definitions": [{"name": "ltv", "basis": 3}]})


class BasisGate(Case):
    def setUp(self):
        super().setUp()
        write_csv(os.path.join(self.root, "finance.csv"), [
            {"quarter": "2026-Q4", "cash": "8000000", "monthly_net_burn": "400000", "runway_months": "20",
             "ltv_cac": "3.4", "ltv": "102000"}])
        write_csv(os.path.join(self.root, "unit_economics.csv"), [
            {"quarter": "2026-Q4", "basis": "logo churn 1.5% a month, trailing 12 months; gross-margin LTV",
             "ltv_cac": "3.4"}])
        self.doc = "Runway is 20 months. LTV:CAC is 3.4x. LTV per customer is $102K."

    def src(self, measure, file="finance.csv", **kw):
        return dict({"file": file, "period_column": "quarter", "measure": measure, "agg": "value"}, **kw)

    def test_runway_true_with_caveat_in_report(self):
        c = self.claim("Runway is 20 months", "20", self.src("runway_months"), metric="runway", period="2026-Q4",
                       unit="number")
        r, res = self.run_one(self.doc, c)
        self.assertEqual(r["verdict"], "TRUE")
        self.assertNotIn("basis", r)
        cav = res["definition_coverage"]["caveats"]
        self.assertEqual([x["metric"] for x in cav], ["runway"])
        md = cc.report_md(res, "doc.md")
        self.assertIn("Runway", md)
        self.assertIn("cash ÷ average monthly net burn", md)

    def test_ltv_cac_without_basis_is_partial(self):
        c = self.claim("LTV:CAC is 3.4x", "3.4x", self.src("ltv_cac"), metric="LTV:CAC", period="2026-Q4")
        r, _ = self.run_one(self.doc, c)
        self.assertEqual(r["verdict"], "PARTIAL")
        self.assertIn("churn basis", r["settle"])
        self.assertEqual(r["basis"], "")

    def test_ltv_without_basis_is_partial(self):
        c = self.claim("LTV per customer is $102K", "$102K", self.src("ltv"), metric="LTV", period="2026-Q4")
        r, _ = self.run_one(self.doc, c)
        self.assertEqual(r["verdict"], "PARTIAL")

    def test_basis_column_makes_it_true(self):
        c = self.claim("LTV:CAC is 3.4x", "3.4x", self.src("ltv_cac", file="unit_economics.csv"), metric="LTV:CAC",
                       period="2026-Q4")
        r, _ = self.run_one(self.doc, c)
        self.assertEqual(r["verdict"], "TRUE")
        self.assertIn("logo churn", r["basis"])

    def test_basis_in_the_source_makes_it_true(self):
        c = self.claim("LTV:CAC is 3.4x", "3.4x", self.src("ltv_cac", basis="revenue churn 8% a year"),
                       metric="LTV:CAC", period="2026-Q4")
        self.assertEqual(self.run_one(self.doc, c)[0]["verdict"], "TRUE")

    def test_basis_in_json_makes_it_true(self):
        with open(os.path.join(self.root, "ue.json"), "w", encoding="utf-8") as fh:
            json.dump({"unit_economics": {"period": "2026-Q4", "churn_basis": "logo churn, 24-month horizon",
                                          "ltv_cac": 3.4}}, fh)
        c = self.claim("LTV:CAC is 3.4x", "3.4x", {"json": "ue.json", "path": "unit_economics.ltv_cac"},
                       metric="LTV:CAC", period="2026-Q4")
        self.assertEqual(self.run_one(self.doc, c)[0]["verdict"], "TRUE")

    def test_wrong_value_is_still_false(self):
        c = self.claim("LTV:CAC is 3.4x", "3.4x", self.src("ltv", file="finance.csv"), metric="LTV:CAC",
                       period="2026-Q4")
        self.assertEqual(self.run_one(self.doc, c)[0]["verdict"], "FALSE")

    def test_other_metrics_keep_their_output_keys(self):
        from test_check_claims import WON_Q4
        r, res = self.run_one("Q4 bookings were $2.13M",
                              self.claim("Q4 bookings were $2.13M", "$2.13M", WON_Q4, period="2026-Q4"))
        self.assertNotIn("basis", r)
        self.assertNotIn("caveats", res["definition_coverage"])

    def test_cli_report_lists_caveat(self):
        c = self.claim("LTV:CAC is 3.4x", "3.4x", self.src("ltv_cac"), metric="LTV:CAC", period="2026-Q4")
        for name, body in (("doc.md", self.doc), ("claims.json", json.dumps({"claims": [c]}))):
            with open(os.path.join(self.root, name), "w", encoding="utf-8") as fh:
                fh.write(body)
        out = os.path.join(self.root, "out")
        subprocess.run([sys.executable, SCRIPT, "--doc", os.path.join(self.root, "doc.md"), "--claims",
                        os.path.join(self.root, "claims.json"), "--data", self.root, "--out", out],
                       capture_output=True, text=True)
        with open(os.path.join(out, "claim_check.md"), encoding="utf-8") as fh:
            md = fh.read()
        self.assertIn("PARTIAL", md)
        self.assertIn("churn basis", md)


class Sample(unittest.TestCase):
    def test_sample_ltv_cac_without_basis_is_planted_partial(self):
        here = os.path.dirname(os.path.abspath(__file__))
        sample = os.path.join(here, "..", "..", "..", "sample-data", "claim-check")
        with open(os.path.join(sample, "qbr_draft.md"), encoding="utf-8") as fh:
            doc = fh.read()
        with open(os.path.join(sample, "claims.json"), encoding="utf-8") as fh:
            claims = json.load(fh)
        with open(os.path.join(sample, "planted.json"), encoding="utf-8") as fh:
            planted = json.load(fh)
        res = cc.evaluate(doc, claims, sample)
        by = {r["id"]: r for r in res["claims"]}
        for cid in planted["basis_partial"]:
            self.assertEqual(by[cid]["verdict"], "PARTIAL")
            self.assertIn("churn basis", by[cid]["settle"])
        self.assertEqual(by["runway"]["verdict"], "TRUE")       # decoys: $8.0M / $400K a month = 20 months
        self.assertEqual(by["ltv"]["verdict"], "TRUE")          # its file states the churn basis
        names = [x["metric"] for x in res["definition_coverage"]["caveats"]]
        self.assertEqual(names, ["customer lifetime value", "LTV to CAC ratio", "runway"])


if __name__ == "__main__":
    unittest.main()
