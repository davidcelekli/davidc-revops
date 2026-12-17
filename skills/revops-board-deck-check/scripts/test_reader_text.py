#!/usr/bin/env python3
"""What the pack, the deck and the check report tell their reader: no skill name, skill file, flag or setting name. The
command that repeats the check sits under a heading for whoever rebuilds the pack. Run: python3 -m unittest test_reader_text."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import check_claims as cc
from test_build_pack import CHECK, COMMENTARY, HAVE, inputs, read, run

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\b(?:references|templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys

REBUILD = "### For whoever rebuilds this pack"


class Reader(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)

    @unittest.skipUnless(HAVE, "installed on its own: no sibling example outputs")
    def test_packs_with_and_without_commentary(self):
        thin = {k: None for k in ("--deal-desk", "--data-audit", "--icp", "--territories", "--revenue")}
        for n, args in enumerate(([*inputs(), "--commentary", COMMENTARY], inputs(), inputs(**thin))):
            out = os.path.join(self.d, str(n))
            code, _, p = run("--kind", "qbr", *args, "--out", out)
            self.assertEqual(code, 0, p.stdout + p.stderr)
            pack = read(out, "pack.md")
            body, rebuild = pack.split(REBUILD)
            self.assertIn("check_claims.py --doc pack.md", rebuild)
            self.assertNotIn("\n|", rebuild)                     # nothing a reader needs comes after it
            for text in (body, re.sub(r"<(?:style|script)[^>]*>.*?</(?:style|script)>", " ", read(out, "deck.html"), flags=re.S),
                         read(out, "claim_check.md")):
                text = re.sub(r"\.json: [\w.]+", ".json", text)    # the source cell names the exact field a number came from
                self.assertEqual(reader_leaks(text), [], n)
            self.assertNotIn("commentary.json", body)

    def test_check_report(self):
        doc = os.path.join(self.d, "doc.md")
        with open(doc, "w") as fh:
            fh.write("# Q\n\nCAC payback was 14 months. NRR was 108%. Magic number was 0.9.\n")
        claims = [{"id": f"c{i}", "text": q, "value": v, "metric": m} for i, (q, v, m) in enumerate((
            ("CAC payback was 14 months.", "14", "CAC payback"), ("CAC payback was 14 months.", "14", "CAC payback (new-customer ARR)"),
            ("NRR was 108%.", "108%", "NRR"), ("Magic number was 0.9.", "0.9", "Magic number")))]
        with open(os.path.join(self.d, "claims.json"), "w") as fh:
            json.dump({"claims": claims}, fh)
        p = subprocess.run([sys.executable, CHECK, "--doc", doc, "--claims", os.path.join(self.d, "claims.json"), "--data", self.d,
                            "--out", os.path.join(self.d, "o")], capture_output=True, text=True)
        text = read(self.d, "o", "claim_check.md")
        self.assertIn("no source", text, p.stdout)
        self.assertEqual(reader_leaks(text), [])

    def test_money_is_shown_in_the_currency_it_is_stated_in(self):
        os.makedirs(os.path.join(self.d, "data"))
        with open(os.path.join(self.d, "data", "deals.csv"), "w") as fh:
            fh.write("segment,amount\nEnterprise,1500000\nSmall,415000\n")
        with open(os.path.join(self.d, "doc.md"), "w") as fh:
            fh.write("# Q\n\nBookings were SEK 1.92M.\n\n| Segment | Bookings |\n|---|---|\n| Enterprise | 1.50M |\n"
                     "| Small | 0.42M |\n| Total | 2.14M |\n")
        src = {"file": "deals.csv", "agg": "sum", "measure": "amount"}
        claims = [{"id": "all", "text": "Bookings were SEK 1.92M.", "value": "SEK 1.92M", "unit": "currency", "metric": "bookings", "source": src},
                  {"id": "ent", "text": "| Enterprise | 1.50M |", "value": "1.50M", "unit": "currency", "metric": "bookings",
                   "source": dict(src, filter={"segment": "Enterprise"})}]
        with open(os.path.join(self.d, "claims.json"), "w") as fh:
            json.dump({"claims": claims}, fh)
        subprocess.run([sys.executable, CHECK, "--doc", os.path.join(self.d, "doc.md"), "--claims", os.path.join(self.d, "claims.json"),
                        "--data", os.path.join(self.d, "data"), "--out", os.path.join(self.d, "o")], capture_output=True, text=True)
        text = read(self.d, "o", "claim_check.md")
        self.assertIn("| SEK 1,915,000 | +SEK 5,000 |", text)
        self.assertIn("| SEK 1,500,000 | +SEK 0 |", text)   # the table's own cells name no currency
        self.assertIn("total 2,140,000", text)
        self.assertNotRegex(text, r"\de\+\d")

    def test_every_built_in_definition(self):
        d = cc.Definitions()
        self.assertEqual(reader_leaks(json.dumps([x for x in vars(d).values()], default=str)), [])


if __name__ == "__main__":
    unittest.main()
