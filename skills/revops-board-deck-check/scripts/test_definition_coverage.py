#!/usr/bin/env python3
"""Metric definition coverage as the wiki defines it (metrics/metric-definition-coverage.md): of the distinct metrics
shown in the deck, the share with a company dictionary entry naming the formula, the source and an owner. The pack's
built-in definitions are suggestions, not the company's dictionary; interval bounds and sample sizes are not metrics.
Run: python3 -m unittest test_definition_coverage.py (from this folder)."""

import json
import os
import subprocess
import sys
import unittest

from test_check_claims import Case, SCRIPT, WON_Q4

import check_claims as cc

DOC = ("Q4 bookings were $2.13M. Win rate was 20% (95% CI 12% to 31%, n=40). Net revenue retention was 102%. "
       "Activation rate was 41%.")


def claims():
    def c(cid, text, metric, value, **kw):
        return dict({"id": cid, "text": text, "metric": metric, "value": value, "period": "2026-Q4"}, **kw)
    win = "Win rate was 20% (95% CI 12% to 31%, n=40)."
    return {"claims": [
        c("bookings", "Q4 bookings were $2.13M.", "bookings", "$2.13M", source=WON_Q4),
        c("win", win, "win rate", "20%"),
        c("win_low", win, "win rate interval low", "12%"),          # bound, recognised by its name
        c("win_high", win, "win rate upper", "31%", role="interval_high"),   # bound, recognised by its role
        c("win_n", win, "win rate deals", "40", unit="count", role="sample_size"),
        c("nrr", "Net revenue retention was 102%.", "net revenue retention", "102%"),
        c("act", "Activation rate was 41%.", "activation rate", "41%"),
        c("ghost", "Pipeline velocity was $9K a day.", "pipeline velocity", "$9K"),   # not in the document
    ]}


FULL = {"formula": "won amount of deals closed in the quarter", "owner": "RevOps", "source": "CRM opportunities"}


class Coverage(Case):
    def run_defs(self, definitions=None, doc=DOC, cl=None):
        return cc.evaluate(doc, cl or claims(), self.root, definitions=definitions)["definition_coverage"]

    def test_pack_definitions_are_not_the_company_dictionary(self):
        # old: NRR counted as defined because the pack ships a definition for it
        dc = self.run_defs()
        self.assertEqual((dc["defined"], dc["metrics"]), (0, 4))
        self.assertIn("net revenue retention", dc["pack_defined"])   # shown as a suggestion instead
        self.assertIn("net revenue retention", dc["undefined"])

    def test_bounds_sample_sizes_and_unshown_metrics_are_not_counted(self):
        dc = self.run_defs()
        self.assertEqual(sorted(dc["undefined"]), ["activation rate", "bookings", "net revenue retention", "win rate"])
        self.assertEqual(sorted(x["metric"] for x in dc["not_metrics"]),
                         ["win rate deals", "win rate interval low", "win rate upper"])
        self.assertEqual(dc["not_in_document"], ["pipeline velocity"])

    def test_a_company_entry_counts_only_with_formula_owner_and_source(self):
        defs = {"definitions": [
            dict(FULL, name="bookings"),                                           # complete: counts
            {"name": "activation rate", "formula": "activated ÷ signed up", "owner": "Growth"},   # no source
            dict(FULL, name="NRR"),                                                # complete, by an alias
        ]}
        dc = self.run_defs(defs)
        self.assertEqual((dc["defined"], dc["metrics"]), (2, 4))
        self.assertEqual(sorted(dc["undefined"]), ["activation rate", "win rate"])
        self.assertEqual(dc["incomplete"], [{"metric": "activation rate", "missing": ["source"]}])

    def test_an_owner_added_to_a_pack_definition_is_not_a_written_formula(self):
        # the pack has a formula for NRR; a company file that only names the owner and source hasn't written one
        dc = self.run_defs({"definitions": [{"name": "net revenue retention", "owner": "Finance",
                                             "source": "billing system"}]})
        self.assertEqual(dc["defined"], 0)
        self.assertEqual(dc["incomplete"], [{"metric": "net revenue retention", "missing": ["formula"]}])

    def test_report_states_the_rule_and_the_unchecked_parts(self):
        res = cc.evaluate(DOC, claims(), self.root, definitions={"definitions": [dict(FULL, name="bookings")]})
        md = cc.report_md(res, "doc.md")
        self.assertIn("1 of 4 metrics shown in the document have a company definition with a formula, an owner and "
                      "a source", md)
        self.assertIn("not counted as metrics", md)
        self.assertIn("inclusions and exclusions are not checked", md)

    def test_unknown_role_is_an_input_error(self):
        cl = claims()
        cl["claims"][0]["role"] = "denominator-ish"
        with self.assertRaises(cc.InputError):
            cc.evaluate(DOC, cl, self.root)

    def test_definitions_file_takes_a_source(self):
        cc.check_definitions({"definitions": [dict(FULL, name="bookings")]})
        with self.assertRaises(cc.InputError):
            cc.check_definitions({"definitions": [dict(FULL, name="bookings", source=3)]})

    def test_cli_with_definitions_file(self):
        for name, body in (("doc.md", DOC), ("claims.json", json.dumps(claims())),
                           ("defs.json", json.dumps({"definitions": [dict(FULL, name="bookings")]}))):
            with open(os.path.join(self.root, name), "w", encoding="utf-8") as fh:
                fh.write(body)
        out = os.path.join(self.root, "out")
        p = subprocess.run([sys.executable, SCRIPT, "--doc", os.path.join(self.root, "doc.md"), "--claims",
                            os.path.join(self.root, "claims.json"), "--definitions",
                            os.path.join(self.root, "defs.json"), "--data", self.root, "--out", out],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(out, "claim_check_summary.json"), encoding="utf-8") as fh:
            dc = json.load(fh)["definition_coverage"]
        self.assertEqual((dc["defined"], dc["metrics"]), (1, 4))


if __name__ == "__main__":
    unittest.main()
