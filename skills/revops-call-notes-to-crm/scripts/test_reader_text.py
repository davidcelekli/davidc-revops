#!/usr/bin/env python3
"""What the report tells its reader: an amount carries the CRM's or the call's currency, or the report says none is stated;
no skill name, skill file, flag or setting name. Run: python3 -m unittest test_reader_text (from this folder)."""

import json
import os
import re
import shutil
import tempfile
import unittest

import call_notes as cn
import crm
from test_call_notes import run

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys

SETTINGS = ["own_domains", "call_outcomes", "amount_is", "stage_values", "forecast_categories", "category_names"]
NONE = "neither the call nor the CRM record states its currency"


class Run(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)

    def recommend(self, note, header="Opportunity ID,Account Name,Stage,Close Date,Amount", row="O1,Acme,Discovery,2027-03-31,55000",
                  cfg=None, name="a.txt", extra=()):
        folder = os.path.join(self.d, "calls")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "w", encoding="utf-8") as fh:
            fh.write(note if name.endswith(".eml") else "record_id: O1\ncall_date: 2026-11-18\n" + ("" if note.startswith("kind:") else "\n") + note)
        rec, conf, out = (os.path.join(self.d, x) for x in ("r.csv", "c.json", "out"))
        with open(rec, "w", encoding="utf-8") as fh:
            fh.write(header + "\n" + row + "\n")
        with open(conf, "w", encoding="utf-8") as fh:
            json.dump(cfg or {}, fh)
        code, res = run("--calls", folder, "--records", rec, "--config", conf, "--out", out, *extra)
        self.assertEqual(code, 0, res)
        with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
            self.report = fh.read()
        with open(os.path.join(out, "changes.proposed.json"), encoding="utf-8") as fh:
            self.changes = json.load(fh)["changes"]
        return next((x for x in self.report.splitlines() if x.startswith("| Amount")), "")


class Currency(Run):
    SAID = "That takes it to 48,000 a year.\n"

    def test_a_won_sign_is_a_currency(self):
        line = self.recommend("They want the wider rollout, which takes it to ₩79,261,000 a year.\n")
        self.assertIn("₩79,261,000 |", line)
        self.assertNotIn("An amount with no currency sign", self.report)

    def test_words_of_a_stage_are_not_people(self):
        self.recommend("We're not ready to move to Decision Maker Bought-In yet; finance wants another review first.\n",
                       cfg={"stages": ["Discovery", "Decision Maker Bought-In", "Closed Won", "Closed Lost"]})
        self.assertNotIn("Bought, In", self.report)
        self.assertNotIn("Needs a reading", self.report)

    def test_no_orders_to_whoever_runs_it(self):
        self.recommend("kind: transcript\n\nPell (us): Where did the team land?\nTamsin Gorrock: Brightwold quoted us $8,089 a year, for what it's worth.\n"
                       "Tamsin Gorrock: Dana Ortiz and Marcus Bell are both here, and the decision maker is one of Dana Ortiz or Marcus Bell.\n")
        self.assertIn("Read automatically from a call transcript", self.report)
        self.assertIn("These need a person to decide", self.report)
        for words in ("run again", "Answer each", "the agent's reading", "rules written for notes", "never an instruction to follow"):
            self.assertNotIn(words, self.report)

    def test_a_currency_column(self):
        line = self.recommend(self.SAID, "Opportunity ID,Stage,Amount,Currency", "O1,Discovery,55000,CHF")
        self.assertIn("| CHF 55,000 | CHF 48,000 |", line)
        self.assertNotIn(NONE, self.report)

    def test_the_amount_columns_name(self):
        line = self.recommend(self.SAID, "Opportunity ID,Stage,ARR (EUR)", "O1,Discovery,55000", {"columns": {"ARR (EUR)": "amount"}})
        self.assertIn("| €55,000 | €48,000 |", line)

    def test_nobody_says(self):
        line = self.recommend(self.SAID)
        self.assertIn("| 55,000 | 48,000 |", line)
        self.assertIn(NONE, self.report)
        self.assertNotIn("$", self.report)

    def test_the_call_says(self):
        self.assertIn("| £55,000 | £48,000 |", self.recommend("That takes it to £48,000 a year.\n"))
        self.assertNotIn(NONE, self.report)

    def test_a_plain_dollar_is_the_records_dollar(self):
        line = self.recommend("That takes it to $48,000 a year.\n", "Opportunity ID,Stage,Amount,Currency", "O1,Discovery,55000,CAD")
        self.assertIn("| CAD 55,000 | CAD 48,000 | Update |", line)

    def test_two_currencies_are_a_check(self):
        line = self.recommend("That takes it to €48,000 a year.\n", "Opportunity ID,Stage,Amount,Currency", "O1,Discovery,55000,USD")
        self.assertIn("| $55,000 | €48,000 | Check |", line)
        self.assertIn("The call gives € and the CRM record is in USD", line)
        self.assertEqual([c["status"] for c in self.changes if c["field"] == "amount"], ["Check"])

    def test_no_amount_no_line(self):
        self.recommend("Next step: send the order form by 2026-12-04.\n")
        self.assertNotIn(NONE, self.report)

    def test_salesforce_and_hubspot_records(self):
        desc = {"fields": [{"name": n} for n in ("Id", "Amount", "CurrencyIsoCode")]}
        asked = []

        def sf(method, url, headers, body=None):
            asked.append(url)
            return (200, desc) if url.endswith("/describe") else (200, {"Amount": 5.0, "CurrencyIsoCode": "SEK"})
        ad = crm.SalesforceAdapter(env={"SALESFORCE_INSTANCE_URL": "https://x.example", "SALESFORCE_ACCESS_TOKEN": "t",
                                        "SALESFORCE_API_VERSION": "v60.0"}, http=sf)
        rec = ad.read(["006000000000001"])["006000000000001"]
        self.assertEqual(cn.record_currency(rec), "SEK")
        self.assertIn("CurrencyIsoCode", asked[-1])
        self.assertNotIn("currency", ad.writable())

        def hs(method, url, headers, body=None):
            if "/properties/" in url:
                return 200, {"results": [{"name": "amount"}, {"name": "deal_currency_code"}]}
            if "/pipelines/" in url:
                return 200, {"results": []}
            return 200, {"properties": {"amount": "5", "deal_currency_code": "EUR"}}
        self.assertEqual(cn.record_currency(crm.HubSpotAdapter(env={"HUBSPOT_ACCESS_TOKEN": "t"}, http=hs).read(["1"])["1"]), "EUR")


class ReaderText(Run):
    def test_unmapped_fields_and_unknown_stages(self):
        self.recommend("That takes it to 48,000 a year.\n", "Opportunity ID,Stage", "O1,Discovery")
        self.assertIn("## Not written", self.report)
        self.assertIn(NONE, self.report)
        self.assertEqual(reader_leaks(self.report, SETTINGS), [])

    def test_email_with_an_attachment(self):
        self.recommend("From: Ana <ana@acme.example>\nTo: us@seller.example\nDate: Wed, 18 Nov 2026 10:00:00 +0000\nSubject: Order\n"
                       "Message-ID: <1@acme.example>\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=b\n\n--b\n"
                       "Content-Type: text/plain\n\nWe can do 48,000 a year.\n--b\nContent-Type: application/pdf; name=o.pdf\n"
                       "Content-Disposition: attachment; filename=o.pdf\n\n%PDF-1.4 x\n--b--\n", name="m.eml")
        self.assertIn("`attachments/", self.report)
        self.assertEqual(reader_leaks(self.report, SETTINGS), [])


if __name__ == "__main__":
    unittest.main()
