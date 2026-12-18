#!/usr/bin/env python3
"""What the report tells its reader: records are counted once, a table about a subset of the deals says which, and no skill
name, skill file, flag or setting name is shown. Run: python3 -m unittest test_reader_text (from this folder)."""

import os
import re
import subprocess
import sys
import tempfile
import unittest

import data_audit as A
from test_report_review import HERE, OPPS, SAMPLE, section, write

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys


def report(test, flags=(), **tables):
    """(report.md, prevention_rules.md) for these tables, each a list of rows."""
    d = tempfile.mkdtemp()
    test.addCleanup(__import__("shutil").rmtree, d)
    args = [sys.executable, os.path.join(HERE, "data_audit.py"), "--out", os.path.join(d, "o"), *flags]
    for k, v in tables.items():
        write(os.path.join(d, f"{k}.csv"), v)
        args += [f"--{k.replace('_', '-')}", os.path.join(d, f"{k}.csv")]
    p = subprocess.run(args, capture_output=True, text=True)
    test.assertEqual(p.returncode, 0, p.stdout + p.stderr)
    out = []
    for f in ("report.md", "prevention_rules.md"):
        with open(os.path.join(d, "o", f), encoding="utf-8") as fh:
            out.append(fh.read())
    return out


AS_OF = ("--as-of", "2026-11-30")
USERS = [{"user_id": "U1", "name": "Ann", "active": "true"}, {"user_id": "U2", "name": "Bo", "active": "false"}]


class OneCount(unittest.TestCase):
    def test_a_record_is_reassigned_once(self):
        """O3 is in the export twice: two issues, one record to reassign."""
        accounts = [{"account_id": "A1", "account_name": "Acme", "website": "acme.com", "owner": "U1"}]
        opps = [dict(OPPS[0]), dict(OPPS[0], opportunity_id="O2", owner="U2"), dict(OPPS[0], opportunity_id="O3", owner="U2"),
                dict(OPPS[0], opportunity_id="O3", owner="U2")]
        text, _ = report(self, AS_OF, opportunities=opps, accounts=accounts, users=USERS)
        self.assertIn("Reassign the 2 records owned by inactive users", text)

    def test_one_record(self):
        text, _ = report(self, AS_OF, opportunities=[dict(OPPS[0]), dict(OPPS[0], opportunity_id="O2", owner="U2")], users=USERS)
        self.assertIn("Reassign the 1 record owned by inactive users", text)


class WhichDeals(unittest.TestCase):
    def deals(self, *created):
        return [dict(OPPS[0], opportunity_id=f"O{i}", created_date=d) for i, d in enumerate(created)]

    def test_the_stage_table_says_it_leaves_old_deals_out(self):
        text, _ = report(self, AS_OF, opportunities=self.deals("2026-10-01", "2026-09-01", "2024-01-01"))
        part = section(text, "## Stages")
        self.assertIn("Counts the 2 of 3 open deals created in the last 365 days", part)
        self.assertIn("| Proposal | - | - | 2 | 100.0% |", part)

    def test_every_deal_is_recent(self):
        text, _ = report(self, AS_OF, opportunities=self.deals("2026-10-01", "2026-09-01"))
        self.assertIn("Counts all 2 open deals, each created in the last 365 days", section(text, "## Stages"))

    def test_no_created_dates(self):
        rows = [{k: v for k, v in r.items() if k != "created_date"} for r in self.deals("", "")]
        text, _ = report(self, AS_OF, opportunities=rows)
        self.assertIn("Counts all 2 open deals.", section(text, "## Stages"))


class ReaderText(unittest.TestCase):
    def clean(self, texts):
        for t in texts:
            self.assertEqual(reader_leaks(t, A.DEFAULTS), [])

    def test_thinnest_input(self):
        self.clean(report(self, opportunities=OPPS))

    def test_dates_nobody_can_place_and_mixed_amounts(self):
        opps = [dict(OPPS[0], opportunity_id=f"O{i}", close_date=d, amount=a) for i, (d, a) in enumerate(
            [("03/08/2026", "1.234,56"), ("04/08/2026", "1,234.56"), ("25/08/2026", "2.234,56"), ("08/26/2026", "900")])]
        texts = report(self, opportunities=opps)
        self.clean(texts)
        self.assertIn("mixes decimal-comma and decimal-point", texts[0])
        self.clean(report(self, opportunities=[dict(r, amount="1.234,56") for r in opps[:2]]))

    def test_sample_with_every_input(self):
        import csv
        tables = {}
        for n in ("opportunities", "accounts", "contacts", "fields", "users", "stages", "contact_roles"):
            with open(os.path.join(SAMPLE, f"crm_{n}.csv"), newline="", encoding="utf-8-sig") as fh:
                tables[n] = list(csv.DictReader(fh))
        self.clean(report(self, AS_OF, **tables))


class Currency(unittest.TestCase):
    """The sign in front of an amount comes from the data or the config, never from nowhere."""

    def said(self, opp=None, account=None, config=None):
        flags = AS_OF
        if config:
            d = tempfile.mkdtemp()
            self.addCleanup(__import__("shutil").rmtree, d)
            with open(os.path.join(d, "c.json"), "w", encoding="utf-8") as fh:
                fh.write(config)
            flags += ("--config", os.path.join(d, "c.json"))
        acc = {"account_id": "A1", "account_name": "Acme", "website": "acme.com", "owner": "U1", **(account or {})}
        rows = [{**OPPS[0], "account_id": "A1", "amount": "5000", **o} for o in (opp or [{}])]
        return report(self, flags, opportunities=[dict(r, opportunity_id=f"O{i}") for i, r in enumerate(rows)], accounts=[acc])[0]

    def test_none_stated(self):
        text = self.said()
        self.assertNotIn("$", text)
        self.assertIn("Of 5,000 open pipeline, ", text)
        self.assertEqual(text.count("The export states no currency, so amounts are plain numbers."), 1)

    def test_stated(self):
        for kw, shown, source in (({"opp": [{"currency": "KRW"}]}, "KRW 5,000", "currency column"),
                                  ({"opp": [{"amount": "€5000"}]}, "€5,000", "signs on the amounts"),
                                  ({"opp": [{"amount": "US$5,000"}]}, "$5,000", "signs on the amounts"),
                                  ({"account": {"currency": "SEK"}}, "SEK 5,000", "currency on the accounts"),
                                  ({"config": '{"currency": "GBP"}'}, "£5,000", "currency you gave")):
            text = self.said(**kw)
            self.assertIn(f"Of {shown} open pipeline, ", text)
            self.assertIn(f"(from the {source})", text)
        self.assertIn("| Opportunities | 1 |", self.said(opp=[{"currency": "KRW"}]))
        self.assertNotIn("currency |", self.said(opp=[{"currency": "KRW"}]).split("## Scorecard")[0])

    def test_a_bare_dollar_and_two_currencies(self):
        text = self.said(opp=[{"amount": "$5,000"}])
        self.assertIn("Of $5,000 open pipeline, ", text)
        self.assertIn("it does not say which dollar", text)
        text = self.said(opp=[{"currency": "EUR"}, {"currency": "USD"}])
        self.assertIn("Of 10,000 open pipeline, ", text)
        self.assertIn("Amounts in 2 currencies (EUR, USD) are added as written", text)


class Reasons(unittest.TestCase):
    """A recommendation's reason is about the records it names."""

    def test_groups_with_pipeline_are_all_counted(self):
        """One pair to merge with no pipeline, one pair to review that holds some: 1 group, not 0."""
        acc = [{"account_id": f"A{i}", "account_name": n, "website": w, "type": t, "owner": "U1"} for i, (n, w, t) in enumerate(
            [("Oakfern Ltd", "oakfern.com", "prospect"), ("Oakfern", "oakfern.com", "prospect"),
             ("Pinelow Ltd", "pinelow.com", "customer"), ("Pinelow", "pinelow.com", "prospect")])]
        text, _ = report(self, AS_OF, opportunities=[dict(OPPS[0], account_id="A2", amount="900")], accounts=acc)
        recs = section(text, "## Recommendation candidates")
        self.assertIn("Why: 1 duplicate group holds open pipeline (0 to merge, 1 marked review)", recs)
        text, _ = report(self, AS_OF, opportunities=[dict(OPPS[0], account_id="")], accounts=acc)
        self.assertNotIn("0 duplicate group", text)

    def test_stale_reason_names_what_was_found(self):
        """Deals stale on their whole age alone: the reason and the note both say so."""
        won = [dict(OPPS[0], opportunity_id=f"W{i}", stage_entered_date="", stage="Closed Won", created_date="2026-01-01", close_date="2026-01-11")
               for i in range(6)]
        live = [dict(OPPS[0], opportunity_id=f"O{i}", created_date="2026-06-01", last_activity_date="2026-11-29",
                     stage_entered_date="2026-11-20") for i in range(6)]
        text, _ = report(self, AS_OF, opportunities=won + live)
        self.assertIn("have been open far longer than won deals took to close", section(text, "## Recommendation candidates"))
        self.assertNotIn("longer than usual in their stage", text)
        self.assertNotIn("stand-in", text)
        self.assertIn("the deal's whole age against how long won deals took to close", text)


if __name__ == "__main__":
    unittest.main()
