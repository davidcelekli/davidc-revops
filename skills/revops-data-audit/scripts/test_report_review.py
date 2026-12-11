"""Report review fixes: report.md is for the human reader and never contradicts its own files.
Each class is one finding from an independent review of report.md."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, "..", "..", "..")
EXAMPLES = os.path.join(ROOT, "examples", "data-audit")

OPPS = [{"opportunity_id": "O1", "account_id": "A1", "owner": "U1", "stage": "Proposal", "amount": "5000",
         "close_date": "2026-12-20", "created_date": "2026-10-01", "last_activity_date": "2026-11-25",
         "next_step": "call", "push_count": "0"}]
# Same domain, name and country, but one is a customer and one a prospect: review, don't merge.
ACCOUNTS = [{"account_id": "A1", "account_name": "Acme", "website": "acme.com", "country": "US", "type": "Customer"},
            {"account_id": "A2", "account_name": "Acme", "website": "acme.com", "country": "US", "type": "Prospect"}]
# K2 appears twice in the export (a repeated ID); K1, K2 and K3 have had no activity for over a year.
CONTACTS = [{"contact_id": f"K{i}", "first_name": f"F{i}", "last_name": f"L{i}", "email": f"p{i}@acme.com",
             "account_id": "A1", "owner": "U1", "last_activity_date": "2024-01-10"} for i in (1, 2, 2, 3)]


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def audit(d, accounts=ACCOUNTS, contacts=CONTACTS):
    files = {"opportunities": OPPS, "accounts": accounts, "contacts": contacts}
    args = [sys.executable, os.path.join(HERE, "data_audit.py"), "--as-of", "2026-11-30", "--out", os.path.join(d, "o")]
    for k, v in files.items():
        write(os.path.join(d, f"{k}.csv"), v)
        args += [f"--{k}", os.path.join(d, f"{k}.csv")]
    p = subprocess.run(args, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    out = os.path.join(d, "o")
    with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
        text = fh.read()
    with open(os.path.join(out, "audit_summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)
    return out, text, summary


def section(text, heading):
    return text.split(heading)[1].split("\n## ")[0]


class NoAgentText(unittest.TestCase):
    """1. Text meant for the agent stays out of the report (it lives in SKILL.md)."""

    def test_no_agent_instructions(self):
        with tempfile.TemporaryDirectory() as d:
            texts = [audit(d)[1]]
        with open(os.path.join(EXAMPLES, "report.md"), encoding="utf-8") as fh:
            texts.append(fh.read())
        for text in texts:
            self.assertNotIn("SKILL.md", text)
            self.assertNotIn("The agent turns", text)
            self.assertIn("## Recommendation candidates", text)


class IssuesAndRecords(unittest.TestCase):
    """3a. Top issues and the fix plan count the same thing, or say what each counts: a repeated contact ID
    gives two issue rows for one record."""

    def test_top_issues_show_records_beside_issues(self):
        with tempfile.TemporaryDirectory() as d:
            out, text, _ = audit(d)
            with open(os.path.join(out, "fix_plan.csv"), newline="", encoding="utf-8") as fh:
                plan = {r["check"]: r for r in csv.DictReader(fh)}
        top = section(text, "## Top issues")
        self.assertIn("| Check | Records | Issues | Open amount affected | Worst severity |", top)
        row = next(x for x in top.splitlines() if x.startswith("| Contacts with no activity"))
        cells = [c.strip() for c in row.strip("|").split("|")]
        self.assertEqual(cells[1], plan["inactive_contact"]["records"])
        self.assertEqual((cells[1], cells[2]), ("3", "4"))
        self.assertIn("one record can carry more than one issue", top)
        fix = section(text, "## Fix plan")
        self.assertIn("| 3 | $0 |", next(x for x in fix.splitlines() if "no activity in a year" in x))


class ReviewGroups(unittest.TestCase):
    """3b. A group marked "review, don't merge" is never listed or recommended as a merge."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out, cls.text, cls.summary = audit(cls.tmp.name)
        with open(os.path.join(cls.out, "merge_proposals.csv"), newline="", encoding="utf-8") as fh:
            cls.groups = list(csv.DictReader(fh))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_shape(self):
        self.assertEqual([(g["group_id"], g["verdict"]) for g in self.groups], [("A001", "review")])

    def test_listed_as_review_not_as_a_merge(self):
        dup = section(self.text, "## Duplicates")
        self.assertNotIn("A001: keep", dup)
        self.assertIn("A001 (review, don't merge", dup)
        self.assertIn("Proposed for merging in `merge_proposals.csv`: 0 account groups,", dup)
        self.assertIn("1 account group is marked **review, don't merge**", dup)

    def test_not_recommended_or_planned_as_a_merge(self):
        recs = section(self.text, "## Recommendation candidates")
        self.assertNotIn("apply the", recs)
        self.assertIn("Review the 1 account group marked review, don't merge", recs)
        fix = next(r for r in self.summary["fix_plan"] if r["check"] == "duplicate_account")
        self.assertNotIn("merge in the CRM", fix["fix"])
        self.assertIn("review, don't merge", fix["fix"])

    def test_summary_counts_by_verdict(self):
        self.assertEqual(self.summary["merge_groups"], {"account": 1, "contact": 0, "opportunity": 0})
        self.assertEqual(self.summary["merge_verdicts"]["account"], {"merge": 0, "review": 1})


class MergeGroupsStillMerge(unittest.TestCase):
    """The other side of 3b: agreeing records are still listed and recommended as merges."""

    def test_agreeing_group(self):
        accs = [dict(a, type="Customer") for a in ACCOUNTS]
        with tempfile.TemporaryDirectory() as d:
            _, text, summary = audit(d, accounts=accs)
        dup = section(text, "## Duplicates")
        self.assertIn("A001: keep A1", dup)
        self.assertIn("Proposed for merging in `merge_proposals.csv`: 1 account group,", dup)
        self.assertIn("Review and apply the 1 account merge proposal", section(text, "## Recommendation candidates"))
        self.assertEqual(summary["merge_verdicts"]["account"], {"merge": 1, "review": 0})



SAMPLE = os.path.join(ROOT, "sample-data")


def reader_leaks(text):
    """What a business reader can't act on: the skill's command-line flags, config keys and its own files."""
    import re
    import data_audit as A
    flags = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)))
    keys = [k for k in A.DEFAULTS if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_])", text)]
    paths = re.findall(r"`(?:references|templates|scripts)/[\w./-]*`|SKILL\.md", text)
    return flags + keys + paths


class ReaderFacing(unittest.TestCase):
    """LLM judge (f50b): the report sent the reader to the skill's `templates/` folder and to command-line flags."""

    def test_minimal_run_without_as_of(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "opportunities.csv"), OPPS)
            p = subprocess.run([sys.executable, os.path.join(HERE, "data_audit.py"), "--opportunities",
                                os.path.join(d, "opportunities.csv"), "--out", os.path.join(d, "o")],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(d, "o", "report.md"), encoding="utf-8") as fh:
                text = fh.read()
        self.assertIn("Data as of", text)
        self.assertEqual(reader_leaks(text), [])

    def test_sample_run_with_every_input(self):
        names = ("opportunities", "accounts", "contacts", "fields", "users", "stages", "contact-roles")
        with tempfile.TemporaryDirectory() as d:
            args = [sys.executable, os.path.join(HERE, "data_audit.py"), "--as-of", "2026-11-30", "--out", d]
            for n in names:
                args += [f"--{n}", os.path.join(SAMPLE, f"crm_{n.replace('-', '_')}.csv")]
            p = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(d, "report.md"), encoding="utf-8") as fh:
                text = fh.read()
        self.assertIn("Columns not recognised", text)
        self.assertIn("| Accuracy | not assessed |", text)
        self.assertEqual(reader_leaks(text), [])


class ScoreRoundedOnce(unittest.TestCase):
    """LLM judge (tellwater): Uniqueness showed 100% with 7 of 1336 failing, Overall 84% for 1115 of 1336 (83.5%).
    The 3-decimal score was rounded again for display. The report now formats the share from the counts."""

    def test_report_never_shows_100_with_a_failing_record(self):
        rows = [dict(OPPS[0], opportunity_id=f"O{i}", account_id=f"A{i}", amount=str(5000 + i), owner=f"U{i % 7}")
                for i in range(300)]
        rows[5]["close_date"] = "2026-10-01"          # one open deal past its close date: 299 of 300 pass
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "o.csv"), rows)
            p = subprocess.run([sys.executable, os.path.join(HERE, "data_audit.py"), "--opportunities",
                                os.path.join(d, "o.csv"), "--as-of", "2026-11-30", "--out", os.path.join(d, "out")],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(d, "out", "report.md"), encoding="utf-8") as fh:
                text = fh.read()
        self.assertIn("| **Overall: records with no issues** | **99.7%** | 300 | 1 |", text)
        self.assertIn("| Timeliness | 99.7% | 300 | 1 |", text)

    def test_share_from_counts(self):
        import data_audit as A
        self.assertEqual(A.share_pct(1336 - 7, 1336), "99%")       # 99.48%: rounded once
        self.assertEqual(A.share_pct(1115, 1336), "83%")
        self.assertEqual(A.share_pct(999, 1000), "99.9%")
        self.assertEqual(A.share_pct(99999, 100000), "99.999%")
        self.assertEqual(A.share_pct(1, 1000), "0.1%")
        self.assertEqual(A.share_pct(1336, 1336), "100%")
        self.assertEqual(A.share_pct(0, 1336), "0%")
        self.assertEqual(A.share_pct(None, 0), "not assessed")


if __name__ == "__main__":
    unittest.main()
