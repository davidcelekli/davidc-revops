#!/usr/bin/env python3
"""What the report tells its reader: what is still to be settled before anyone acts, and no skill name, skill file, flag or
setting name (the wiki pages it cites stay). Run: python3 -m unittest test_reader_text (from this folder)."""

import json
import os
import re
import shutil
import tempfile
import unittest

import run_audit
from test_skill_evidence import EX, read, run, write

SKILL_WORDS = re.compile(r"\brevops-(?!os\b)[a-z][a-z-]+|SKILL\.md|\breferences/(?!wiki/)[\w./-]*|(?<!wiki/)\b(?:templates|scripts)/[\w./-]*|(?<![\w-])--[a-z][a-z-]+"
                         r"|\bconfig(?:uration file)?\b|\b(?:the|this|pipeline|sibling) skill\b|\bskill's\b|\b\w+\.py\b")


def reader_leaks(text, settings=()):
    """What a reader of the report can't act on: skill names, the skills' own files, flags and setting names."""
    text = re.sub(r"references/wiki/[\w./-]+", "", text)         # the pages the audit cites are its sources
    keys = [k for k in settings if "_" in k and re.search(r"(?<![A-Za-z_])" + re.escape(k) + r"(?![A-Za-z_]|\.(?:json|csv)\b)", text)]
    return sorted(set(SKILL_WORDS.findall(text))) + keys

HEAD = "## Before anyone acts: what is still to be settled"


class Report(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)

    def report(self, answers=None, *args):
        path = os.path.join(EX, "answers.json")
        if answers is not None:
            path = os.path.join(self.d, "answers.json")
            write(path, json.dumps({"company": "Acme", "answers": answers}))
        code, res = run(["--profile", os.path.join(EX, "profile.json"), "--answers", path, "--out", os.path.join(self.d, "o"),
                         "--as-of", "2026-12-11", *args])
        self.assertEqual(code, 0, res)
        self.json = json.loads(read(os.path.join(self.d, "o", "report.json")))
        return read(os.path.join(self.d, "o", "report.md"))

    def part(self, text):
        self.assertIn(HEAD, text)
        return text.split(HEAD)[1].split("\n## ")[0]


class ToSettle(Report):
    def test_it_comes_before_the_findings(self):
        text = self.report()
        self.assertLess(text.index("## Summary"), text.index(HEAD))
        self.assertLess(text.index(HEAD), text.index("## Maturity by stage"))

    def test_one_person_first_deliverable_and_date(self):
        part = self.part(self.report())
        self.assertIn("one person", part)
        self.assertIn("first deliverable", part)
        shared = [f["rank"] for f in self.json["findings"] if run_audit.shared_owner(f["owner"])]
        self.assertIn(1, shared)                                        # "RevOps and sales managers."
        self.assertIn(f"{len(shared)} of {len(self.json['findings'])} name more than one role", part)
        self.assertFalse(run_audit.shared_owner("RevOps.[operator: operator]"))
        self.assertFalse(run_audit.shared_owner("Head of sales operations."))
        self.assertTrue(run_audit.shared_owner("RevOps or the CRM administrator builds it; the renewal owner checks"))

    def test_the_order_leaves_exposure_out(self):
        part = self.part(self.report())
        self.assertIn("severity and effort only", part)
        # a medium finding that is quick starts before high ones that take longer: the report must say so
        windows = {s["rank"]: i for i, p in enumerate(self.json["plan_30_60_90"]) for s in p["steps"] if "finding" in s}
        sev = {f["rank"]: f["severity"] for f in self.json["findings"]}
        early = [r for r, w in windows.items() if w == 0 and sev[r] != "high"]
        late = [r for r, w in windows.items() if w > 0 and sev[r] == "high"]
        self.assertEqual(bool(early and late), "while" in part)
        only = self.part(self.report({"SAL-Q04": {"answer": "A third are past due.", "heard": ["stale-pipeline"]}}))
        self.assertNotIn("while", only)

    def test_baseline_and_check_date_for_each_proof_metric(self):
        text = self.report()
        part = self.part(text)
        proof = []
        for f in self.json["findings"]:
            proof += [m["title"] for m in f["proof_metrics"] if m["title"] not in proof]
        self.assertIn(f"{len(proof)} metrics prove the fixes", part)
        base = next(x for x in text.splitlines() if x.startswith("- Take a baseline"))
        for m in proof:                                                  # read against a day-30 baseline on day 90
            self.assertIn(m, base)

    def test_how_few_answers(self):
        part = self.part(self.report())
        one = [f["rank"] for f in self.json["findings"] if len(f["heard_in"]) == 1]
        self.assertIn(f"{len(one)} of {len(self.json['findings'])} findings rest on a single answer", part)
        self.assertIn("15 of 282 planned questions were answered", part)

    def test_rows_in_the_data_are_counted(self):
        ev = os.path.join(self.d, "ev")
        write(os.path.join(ev, "revops-onboarding-support", "findings.csv"),
              "severity,code,subject\nhigh,won_without_provisioning,D-9\nhigh,won_without_provisioning,D-10\n")
        part = self.part(self.report(None, "--evidence", ev))
        self.assertRegex(part, r"\| Manual provisioning after close \|.*\| 1 answer, 2 rows in your data \|")

    def test_nothing_found(self):
        text = self.report({"LLC-Q01": {"answer": "Written and signed.", "heard": []}})
        self.assertNotIn(HEAD, text)

    def test_json_keeps_it(self):
        self.report()
        self.assertEqual(len(self.json["to_settle"]["actions"]), len(self.json["findings"]))


class ReaderText(Report):
    def test_answers_only(self):
        self.assertEqual(reader_leaks(self.report()), [])

    def test_with_evidence_missing_and_failed_runs(self):
        ev = os.path.join(self.d, "ev")
        write(os.path.join(ev, "revops-onboarding-support", "findings.csv"),
              "severity,code,subject\nhigh,won_without_provisioning,D-9\nmedium,tickets_without_account,all tickets\n")
        text = self.report({"SAL-Q04": {"answer": "A third are past due.", "heard": ["stale-pipeline"]}}, "--evidence", ev)
        self.assertIn("`findings.csv` row 1", text)
        self.assertIn("onboarding and support", text)
        self.assertRegex(text, r"ICP scoring \|.*not supplied")
        self.assertIn("references/wiki/failure-modes/manual-provisioning-after-close.md", text)
        self.assertEqual(reader_leaks(text), [])

    def test_run_by_the_audit(self):
        data = os.path.join(self.d, "data")
        write(os.path.join(data, "deals.csv"), "a,b\n1,2\n")
        text = self.report(None, "--run-skills", "--skills-root", os.path.join(self.d, "none"), "--data", data)
        self.assertIn("stay in the interview", text)
        self.assertEqual(reader_leaks(text), [])

    def test_every_reason_a_report_can_show(self):
        for r in ("skill missing: no --skills-root given; its questions go to the interview",
                  "no unattended analysis command (Never pass --prep; see scripts/x.py)",
                  "not run unattended: needs claims.json first; pass its output with --evidence",
                  "required file missing: opportunities (opportunities.csv or deals.csv)", "runtime node not installed",
                  "usage: icp_score.py: error: argument --out: expected", "outside the audit scope"):
            self.assertEqual(reader_leaks(run_audit.reader_text(run_audit.reader_reason(r))), [], r)
        self.assertIn("opportunities.csv", run_audit.reader_reason("required file missing: opportunities (opportunities.csv or deals.csv)"))

    def test_a_long_answer_is_cut_after_its_names_are_plain(self):
        for pad in range(150, 200):
            text = run_audit.short_answer("x" * pad + " revops-pipeline-health-forecast found 3 rows and a good deal more besides")
            self.assertNotIn("revops-", text)
            self.assertLessEqual(len(text), 200)
        self.assertEqual(run_audit.short_answer("we use Excel"), "we use Excel")

    def test_names_inside_words_and_the_companys_own_files_stay(self):
        self.assertEqual(run_audit.reader_text("see revops-team-notes.docx and renewals_summary.json"),
                         "see revops-team-notes.docx and renewals_summary.json")


if __name__ == "__main__":
    unittest.main()
