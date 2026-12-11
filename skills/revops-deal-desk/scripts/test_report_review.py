"""Report review fixes: report.md is for the human reader and never contradicts its own findings.
Each class is one finding from an independent review of report.md."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
SAMPLE = os.path.join(ROOT, "sample-data")
EXAMPLES = os.path.join(ROOT, "examples", "deal-desk")
BOOK = [{"product": "Retainer", "unit": "year", "list_price": "21000"},
        {"product": "Kickoff", "unit": "project", "list_price": "4000"}]


def write(path, rows):
    head = []
    for r in rows:
        head += [k for k in r if k not in head]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, head)
        w.writeheader()
        w.writerows(rows)


def line(deal_id, product, charge_type="", price="21000"):
    return {"deal_id": deal_id, "status": "won", "close_date": "2026-01-01", "product": product, "quantity": 1,
            "net_price": price, "contract_start": "2026-01-01", "term_months": 24, "uplift_pct": 5,
            "charge_type": charge_type}


def run(d, lines, *extra):
    deals, book, out = os.path.join(d, "deals.csv"), os.path.join(d, "book.csv"), os.path.join(d, "out")
    write(deals, lines)
    write(book, BOOK)
    p = subprocess.run([sys.executable, os.path.join(HERE, "deal_check.py"), "--deals", deals, "--price-book", book,
                        "--as-of", "2026-11-30", "--out", out, *extra], capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
        text = fh.read()
    with open(os.path.join(out, "deal_desk_summary.json"), encoding="utf-8") as fh:
        return text, json.load(fh)


class NoAgentText(unittest.TestCase):
    """1. Text meant for the agent stays out of the report (it lives in SKILL.md)."""

    def test_no_agent_instructions(self):
        with tempfile.TemporaryDirectory() as d:
            texts = [run(d, [line("D1", "Retainer", "recurring")])[0]]
        with open(os.path.join(EXAMPLES, "report.md"), encoding="utf-8") as fh:
            texts.append(fh.read())
        for text in texts:
            self.assertNotIn("SKILL.md", text)
            self.assertNotIn("The agent turns", text)
            self.assertIn("## Recommendation candidates", text)


class OneTimeLines(unittest.TestCase):
    """4. A product with a few one-time lines is not called one-time: the note gives the line counts, so a
    year-2 uplift check on its recurring lines doesn't contradict it."""

    def test_counts_per_product(self):
        lines = [line("D1", "Retainer", "recurring"), line("D2", "Retainer", "recurring"),
                 line("D3", "Retainer", "one_time"), line("D3", "Kickoff", "", "4000")]
        with tempfile.TemporaryDirectory() as d:
            text, summary = run(d, lines)
        note = next(x for x in text.splitlines() if "read as one-time" in x)
        self.assertIn("Retainer (1 of 3 lines)", note)
        self.assertIn("Kickoff (all 1 line)", note)
        self.assertIn("other lines are recurring and stay in the contract years", note)
        self.assertEqual(summary["data_notes"]["one_time_lines"],
                         {"Retainer": {"one_time": 1, "lines": 3}, "Kickoff": {"one_time": 1, "lines": 1}})
        self.assertEqual(summary["data_notes"]["one_time_products"], ["Retainer", "Kickoff"])   # kept as it was

    def test_only_whole_products(self):
        with tempfile.TemporaryDirectory() as d:
            text, _ = run(d, [line("D1", "Retainer", "recurring"), line("D1", "Kickoff", "", "4000"),
                              line("D2", "Kickoff", "", "4000")])
        note = next(x for x in text.splitlines() if "read as one-time" in x)
        self.assertIn("Kickoff (all 2 lines)", note)
        self.assertNotIn("Retainer", note)
        self.assertNotIn("other lines are recurring", note)


def reader_leaks(text):
    """What a business reader can't act on: the skill's policy keys, command-line flags and its own files."""
    import re
    sys.path.insert(0, HERE)
    import deal_check as m
    keys = [k for k in m.DEFAULT_POLICY if "_" in k
            and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_])", text)]
    flags = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)))
    files = re.findall(r"(?:references|templates|scripts)/[\w.-]+|SKILL\.md|in the policy", text)
    return keys + flags + files


class ReaderFacing(unittest.TestCase):
    """LLM judge (feldspire, brindlemoor): the report told the reader to "pass --date-order" or set date_order in
    the policy, and measured leakage in "dollars" for a GBP book."""

    def test_sample_report(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "out")
            p = subprocess.run([sys.executable, os.path.join(HERE, "deal_check.py"),
                                "--deals", os.path.join(SAMPLE, "deals.csv"),
                                "--price-book", os.path.join(SAMPLE, "price_book.csv"),
                                "--invoices", os.path.join(SAMPLE, "invoices.csv"),
                                "--as-of", "2026-11-30", "--out", out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                text = fh.read()
        self.assertIn("Finance to review the reconciliation exceptions", text)
        self.assertIn("Measure: amount confirmed and invoiced", text)
        self.assertNotIn("dollars", text)
        self.assertEqual(reader_leaks(text), [])

    def test_forced_date_order_unranked_approver_and_fx(self):
        lines = [dict(line("D1", "Retainer", "recurring"), close_date="05/03/2026", contract_start="05/03/2026",
                      discount_pct="20", list_price="26250", approver_role="Chief Wizard", currency="EUR"),
                 dict(line("D2", "Retainer", "recurring"), close_date="06/03/2026", contract_start="06/03/2026",
                      currency="USD")]
        with tempfile.TemporaryDirectory() as d:
            pol = os.path.join(d, "policy.json")
            with open(pol, "w") as fh:
                json.dump({"date_order": "dmy", "fx_rates": {"EUR": 1.08, "USD": 1}}, fh)
            text, s = run(d, lines, "--policy", pol)
        self.assertEqual(s["data_notes"]["date_order"]["deals"], "day first (set by date_order)")
        self.assertIn("deals day first (set for this run)", text)
        self.assertIn("Approver not recognised", text)
        self.assertIn("Amounts converted to USD", text)
        self.assertEqual(reader_leaks(text), [])

        with tempfile.TemporaryDirectory() as d:
            text, _ = run(d, lines[1:], "--date-order", "mdy")
        self.assertIn("month first (set for this run)", text)
        self.assertEqual(reader_leaks(text), [])


if __name__ == "__main__":
    unittest.main()
