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


class Plan(Report):
    """The plan a team can act on: size first, one role, a date, a measured group, and why a lesser finding goes first."""

    def steps(self, i=0):
        return self.json["plan_30_60_90"][i]["steps"]

    def test_the_first_step_sizes_the_findings(self):
        text = self.report()
        first = self.steps()[0]
        self.assertEqual((first["accountable"], first["due"]), ("RevOps leader", "2026-12-17 (day 7)"))
        self.assertEqual(sorted(first["sizes"]), [f["rank"] for f in self.json["findings"]])
        plan = text.split("### Days 1-30\n")[1]
        self.assertLess(plan.index("- Size the findings before fixing them"), plan.index("- Take a baseline"))
        self.assertLess(plan.index("- Take a baseline"), plan.index("- **#1 "))
        self.report({"LLC-Q01": {"answer": "Written and signed.", "heard": []}})
        self.assertEqual(self.steps(), [])

    def test_each_fix_has_one_role_a_group_and_dates(self):
        text = self.report()
        for line in (x for x in text.split("## 30/60/90-day plan")[1].splitlines() if x.startswith("- **#")):
            self.assertRegex(line, r"Answers for it: the [\w' ]+(?: \(the wiki's split: .*\))?\. Due 20\d\d-\d\d-\d\d \(day (?:30|60|90)\)\. "
                                   r"Proof: .* measured on .*, against the baseline, on 20\d\d-\d\d-\d\d \(day (?:60|90|120)\)\.")
        self.assertNotIn("moves as the page says", text)
        fix = next(s for s in self.steps() if s.get("rank") == 1)
        self.assertEqual((fix["due"], fix["check_on"]), ("2027-01-09 (day 30)", "2027-02-08 (day 60)"))

    def test_a_lesser_finding_goes_first_only_with_its_reason(self):
        text = self.report({"SAL-Q04": {"answer": "x", "heard": ["stale-pipeline"]}, "MKT-Q10": {"answer": "x", "heard": ["slow-untiered-lead-response"]},
                            "SAL-Q09": {"answer": "x", "heard": ["undefined-win-rate"]}})
        why = self.json["plan_30_60_90"][0]["why_lower_first"]
        sev = {f["rank"]: f["severity"] for f in self.json["findings"]}
        self.assertEqual([sev[x] for x in why["lower"]], ["medium"])
        self.assertEqual([sev[x] for x in why["high_later"]], ["high"])
        self.assertIn("takes longer (effort M)", text)
        self.assertNotIn("Agree how the win rate is counted first", text)
        text = self.report({"PIP-Q06": {"answer": "x", "heard": ["undefined-win-rate"]}, "SAL-Q03": {"answer": "x", "heard": ["early-discounting"]}})
        rank = {f["title"]: f["rank"] for f in self.json["findings"]}                     # judged on a rate nobody has defined yet
        self.assertIn("Agree how the win rate is counted first (#%d)." % rank["Win rate without a definition"], text)
        self.report({"SAL-Q04": {"answer": "x", "heard": ["stale-pipeline"]}})
        self.assertNotIn("why_lower_first", self.json["plan_30_60_90"][0])

    def test_every_owner_gives_one_role_and_every_proof_metric_a_group(self):
        kit = json.loads(read(run_audit.DEFAULT_KIT))
        for f in kit["failure_modes"]:
            text = re.sub(r"^\s*Owners?(?: and snags?)?:\s*", "", f["owner"]["text"]) if f["owner"] else None
            role = run_audit.accountable_role(text, [r["title"] for r in f["owner_roles_from_areas"]])
            self.assertTrue(role, f["path"])
            self.assertFalse(run_audit.shared_owner(role), role)
            for m in f["fix_verified_by"]:
                self.assertIn(run_audit.slug(m["path"]), run_audit.METRIC_GROUP)
        role = run_audit.accountable_role
        self.assertEqual(role("the SDR and sales leaders, with RevOps building the fields."), "SDR leader")
        self.assertEqual(role("RevOps or the CRM administrator builds it; the renewal owner checks."), "RevOps leader")
        self.assertEqual(role("the partner manager with RevOps."), "partner manager")
        self.assertEqual(role(None, ["Business systems analyst"]), "business systems analyst")
        self.assertIsNone(role(None))

    def test_the_company_calendar_and_unit_are_used_or_said_to_be_missing(self):
        text = self.report()
        self.assertIn("The company profile doesn't say when the fiscal year starts or the unit revenue is counted in", text)
        prof = dict(json.loads(read(os.path.join(EX, "profile.json"))), fiscal_year_start_month=2, revenue_unit="ARR")
        write(os.path.join(self.d, "p.json"), json.dumps(prof))
        code, res = run(["--profile", os.path.join(self.d, "p.json"), "--answers", os.path.join(EX, "answers.json"), "--out",
                         os.path.join(self.d, "o2"), "--as-of", "2026-12-11"])
        self.assertEqual(code, 0, res)
        text = read(os.path.join(self.d, "o2", "report.md"))
        self.assertIn("The plan starts in fiscal Q4, which ends on 2027-01-31: day 52 of the plan.", text)
        self.assertIn("write what it is worth in ARR", text)
        self.assertNotIn("profile doesn't say", text)
        write(os.path.join(self.d, "p.json"), json.dumps(dict(prof, fiscal_year_start_month=13)))
        self.assertEqual(run(["--profile", os.path.join(self.d, "p.json"), "--plan", "--out", os.path.join(self.d, "o3")])[0], 2)


class Conflicts(Report):
    def test_a_level_is_shown_against_a_high_finding_of_its_area(self):
        path = os.path.join(self.d, "a.json")
        for level, shown in ((2, True), (1, False)):
            write(path, json.dumps({"answers": {"REN-Q05": {"answer": "It is created by hand when someone remembers.",
                                                            "heard": ["renewal-not-created-at-close"]}},
                                    "maturity": {"renewals-expansion": level}}))
            code, res = run(["--profile", os.path.join(EX, "profile.json"), "--answers", path, "--out", os.path.join(self.d, "o")])
            self.assertEqual(code, 0, res)
            text = read(os.path.join(self.d, "o", "report.md"))
            self.assertEqual("### Levels to check against a high finding" in text, shown)
            self.assertEqual("- **Renewals and expansion**, level 2" in text, shown)
        self.assertNotRegex(text, r"20\d\d-\d\d-\d\d \(day")                    # no as-of date: days only, never today's date
        self.assertIn("Due day 7.", text)

    def test_no_notes_about_other_files(self):
        self.assertNotIn("no footnote on this sentence", self.report())

    def test_supplied_outputs_are_read_the_same_with_a_skills_root_set(self):
        ev = os.path.join(self.d, "ev")
        write(os.path.join(ev, "revops-onboarding-support", "findings.csv"), "severity,code,subject\nhigh,won_without_provisioning,D-9\n")
        saved = os.environ.pop("REVOPS_SKILLS_ROOT", None)
        try:
            plain = self.report(None, "--evidence", ev)
            os.environ["REVOPS_SKILLS_ROOT"] = os.path.normpath(os.path.join(run_audit.SKILL_ROOT, ".."))
            self.assertEqual(self.report(None, "--evidence", ev), plain)
        finally:
            os.environ.pop("REVOPS_SKILLS_ROOT", None)
            if saved is not None:
                os.environ["REVOPS_SKILLS_ROOT"] = saved
        self.assertIn("not supplied", plain)
        self.assertNotIn("required file missing", plain)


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
        self.assertIn(f"{len(shared)} of {len(self.json['findings'])} name more than one role, so the plan picks one", part)
        self.assertFalse(run_audit.shared_owner("RevOps.[operator: operator]"))
        self.assertFalse(run_audit.shared_owner("Head of sales operations."))
        self.assertTrue(run_audit.shared_owner("RevOps or the CRM administrator builds it; the renewal owner checks"))

    def test_the_order_leaves_exposure_out(self):
        part = self.part(self.report())
        self.assertIn("The order comes from severity and effort: no answer so far gives the money", part)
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
        for m in proof:                                                  # read against this baseline on day 90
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
