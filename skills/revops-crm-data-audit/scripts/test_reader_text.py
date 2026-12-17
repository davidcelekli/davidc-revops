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


if __name__ == "__main__":
    unittest.main()
