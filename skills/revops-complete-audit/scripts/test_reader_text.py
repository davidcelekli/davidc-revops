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
            self.assertRegex(line, r"Answers for it: the [\w' ]+(?: \((?:the wiki's split|the wiki names nobody for this fix; its area has): .*\))?\. Due 20\d\d-\d\d-\d\d \(day (?:30|60|90)\)\. "
                                   r"Proof: the share .* measured on .*, against the baseline, on 20\d\d-\d\d-\d\d \(day (?:60|90|120)\)\. It should (?:rise|fall)\.")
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
        self.assertIn("needs one written definition of win rate (this fix)", text)
        text = self.report({"PIP-Q06": {"answer": "x", "heard": ["undefined-win-rate"]}, "SAL-Q03": {"answer": "x", "heard": ["early-discounting"]}})
        rank = {f["title"]: f["rank"] for f in self.json["findings"]}                     # judged on a rate nobody has defined yet
        self.assertIn("it needs one written definition of win rate (#%d)." % rank["Win rate without a definition"], text)
        self.report({"SAL-Q04": {"answer": "x", "heard": ["stale-pipeline"]}})
        self.assertNotIn("why_lower_first", self.json["plan_30_60_90"][0])

    def test_every_owner_gives_one_role_and_every_proof_metric_a_group(self):
        kit = json.loads(read(run_audit.DEFAULT_KIT))
        for f in kit["failure_modes"]:
            text = re.sub(r"^\s*Owners?(?: and snags?)?:\s*", "", f["owner"]["text"]) if f["owner"] else None
            role = run_audit.accountable_role(text, [r["title"] for r in f["owner_roles_from_areas"]])
            self.assertTrue(role, f["path"])
            self.assertFalse(run_audit.shared_owner(role), role)
            self.assertNotRegex(role, r"'s |\b(?:each|every|owners|managers|leaders)\b")   # never a role many people hold at once
            for m in f["fix_verified_by"]:
                self.assertIn(run_audit.slug(m["path"]), run_audit.METRIC_GROUP)
        role = run_audit.accountable_role
        self.assertEqual(role("the SDR and sales leaders, with RevOps building the fields."), "SDR leader")
        self.assertEqual(role("RevOps or the CRM administrator builds it; the renewal owner checks."), "RevOps leader")
        self.assertEqual(role("the partner manager with RevOps."), "partner manager")
        self.assertEqual(role(None, ["Business systems analyst"]), "business systems analyst")
        self.assertIsNone(role(None))
        self.assertEqual(role("the meeting's chair for actions; RevOps for tracking."), "RevOps leader")
        self.assertEqual(role("each team's manager; finance checks."), "finance leader")
        self.assertEqual(role("the review's chair.", ["Head of sales"]), "head of sales")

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
    def clashes(self, answers, maturity):
        path = os.path.join(self.d, "a.json")
        write(path, json.dumps({"answers": {q: {"answer": a, "heard": h} for q, (a, h) in answers.items()}, "maturity": maturity}))
        code, res = run(["--profile", os.path.join(EX, "profile.json"), "--answers", path, "--out", os.path.join(self.d, "c")])
        self.assertEqual(code, 0, res)
        self.text = read(os.path.join(self.d, "c", "report.md"))
        self.json = json.loads(read(os.path.join(self.d, "c", "report.json")))
        return [(x["area"], x["says_level"], [a.get("rank", a["question"]) for a in x["against"]]) for x in self.json["level_conflicts"]]

    def test_a_level_whose_words_clash_with_a_finding_is_listed(self):
        for answers, maturity, want in (
                ({"REN-Q05": ("We open it by hand a few weeks before.", ["renewal-not-created-at-close"])}, {"renewals-expansion": 0}, "No renewal opportunities"),
                ({"BIL-Q08": ("No one in particular.", ["overdue-invoices-not-chased"])}, {"billing-collections": 2}, "An ageing report and DSO are reviewed monthly"),
                ({"BIL-Q08": ("No one in particular.", ["overdue-invoices-not-chased"])}, {"billing-collections": 4}, "An ageing report and DSO are reviewed monthly"),
                ({"HND-Q11": ("All in one queue, two days.", ["slow-untiered-lead-response"])}, {"sdr-bdr": 2}, "tiered response targets"),
                ({"RTD-Q07": ("Ten of them, nobody owns them.", ["agent-workflows-without-an-owner"])}, {"sdr-bdr": 4}, "is reviewed by a named person")):
            self.assertEqual(len(self.clashes(answers, maturity)), 1, want)
            self.assertIn("### Levels and answers to check", self.text)
            self.assertIn(want, self.text.split("### Levels and answers to check")[1])
            self.assertIn("To settle it, count the share", self.text)

    def test_a_low_level_clashes_with_a_clean_answer(self):
        clean = {"BIL-Q08": ("The collections clerk calls every late payer each Monday.", [])}
        self.assertEqual(self.clashes(clean, {"billing-collections": 1}), [("Billing and collections", 1, ["BIL-Q08"])])
        self.assertEqual(self.clashes(clean, {"billing-collections": 2}), [])
        self.assertEqual(self.clashes(clean, {"billing-collections": 0}), [("Billing and collections", 1, ["BIL-Q08"])])
        self.assertEqual(self.clashes({"BIL-Q08": ("We don't know.", [])}, {"billing-collections": 1}), [])

    def test_an_answer_that_repeats_the_levels_words_is_no_clash(self):
        self.assertEqual(self.clashes({"SUP-Q02": ("A single queue, the top plan first.", [])}, {"customer-support": 1}), [])
        self.assertEqual(len(self.clashes({"SUP-Q02": ("Two hours for the top plan, a day for others.", [])}, {"customer-support": 1})), 1)

    def test_a_level_silent_on_the_practice_is_not_listed(self):
        self.assertEqual(self.clashes({"PLN-Q02": ("No ramp in it.", ["unplanned-ramp-and-attrition"])}, {"sdr-bdr": 2}), [])
        self.assertEqual(self.clashes({"FCS-Q01": ("Gut feel.", ["forecast-without-category-rules"])}, {"sales": 3}), [])
        self.assertNotIn("Levels and answers to check", self.text)
        self.assertIn("found nothing that speaks against what comes first (#1).", self.text)

    def test_two_answers_about_one_practice_that_disagree(self):
        self.clashes({"CWH-Q02": ("Amounts are often changed later.", ["booked-deal-differs-from-contract"]), "FIN-Q08": ("They always match.", [])}, {})
        part = self.text.split(HEAD)[1].split("\n## ")[0]
        self.assertIn("Where the evidence disagrees on what comes first (#1)", part)
        for words in ("Amounts are often changed later.", "They always match.", "To settle it, count the share where amount, products and dates match"):
            self.assertIn(words, part)

    def test_a_clean_data_check_is_not_an_answer_that_disagrees(self):
        kit = run_audit.Kit(json.loads(read(run_audit.DEFAULT_KIT)))
        mode = "failure-modes/booked-deal-differs-from-contract.md"
        for said, n in (("From the data: billing check X ran and found nothing.", 0), ("They always match.", 1)):
            answers, _ = run_audit.read_answers(kit, {"answers": {"CWH-Q02": {"answer": "From the data: deal check Y found 3.", "heard": [mode]},
                                                                  "FIN-Q08": {"answer": said, "heard": []}}})
            rep = run_audit.build_report(kit, *run_audit.read_profile(kit, {"segments": {"size": "smb"}}), answers, {})
            self.assertEqual(len(rep["answer_conflicts"]), n)
            self.assertNotIn("already hold a number", run_audit.render_report_md(rep))

    def test_every_rule_quotes_the_rubric_and_names_real_pages(self):
        kit = json.loads(read(run_audit.DEFAULT_KIT))
        modes = {run_audit.slug(f["path"]) for f in kit["failure_modes"]}
        rubric = {(t["code"], r["level"]): r["text"] for t in kit["topics"] if t["kind"] == "area" for r in t["rubric"]}
        questions = {q["id"] for q in kit["questions"]}
        metrics = {run_audit.slug(m["path"]) for f in kit["failure_modes"] for m in f["fix_verified_by"] + f["signalled_by"]}
        rules = run_audit.rules
        self.assertEqual(set(rules.FIRST_PROOF), modes)
        self.assertEqual(set(rules.PRACTICE), modes)
        self.assertLessEqual(set(rules.FIT) | rules.FALLS | {f for fs, _, _ in rules.NEEDS_FIRST.values() for f in fs}, modes)
        self.assertLessEqual(set(rules.NEEDS_FIRST), metrics)
        self.assertLessEqual({q for qs in rules.PRACTICE.values() for q in qs}, questions)
        for code, level, words, _, failures, _, asked in rules.LEVEL_CLAIMS:
            self.assertIn(words, rubric[code, level])
            self.assertLessEqual(set(failures), modes)
            self.assertLessEqual(set(asked), questions)

    def test_no_as_of_date_gives_days_only(self):
        self.clashes({"REN-Q05": ("It is created by hand when someone remembers.", ["renewal-not-created-at-close"])}, {"renewals-expansion": 2})
        text = self.text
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
        self.assertIn(f"for {len(shared)} of {len(self.json['findings'])} the wiki names more than one role for the fix (or for its area, where it names none for the fix), so the plan picks one", part)
        self.assertFalse(run_audit.shared_owner("RevOps.[operator: operator]"))
        self.assertFalse(run_audit.shared_owner("Head of sales operations."))
        self.assertTrue(run_audit.shared_owner("RevOps or the CRM administrator builds it; the renewal owner checks"))

    def test_the_order_leaves_exposure_out(self):
        part = self.part(self.report())
        self.assertIn("The order comes from severity and effort, not from what a finding costs", part)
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
        wait = {x["metric"] for x in self.json["plan_30_60_90"][0]["steps"][1]["starts_later"]}
        for m in proof:                                                  # read against this baseline on day 90, or named as starting later
            self.assertIn(m, base)
            self.assertEqual(m in base.split(" No agreed figure yet: ")[0], m not in wait)

    def test_how_few_answers(self):
        part = self.part(self.report())
        one = [f["rank"] for f in self.json["findings"] if len(f["heard_in"]) == 1]
        self.assertIn(f"{len(one)} of {len(self.json['findings'])} findings rest on a single answer", part)
        self.assertIn("15 of 292 planned questions were answered", part)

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


class Proof(Report):
    """A fix is proved by something that can be counted before it starts, and no baseline rests on a definition nobody has written."""

    def test_no_baseline_on_a_metric_another_finding_says_is_undefined(self):
        kit = json.loads(read(run_audit.DEFAULT_KIT))
        heard_in = {}
        for q in kit["questions"]:
            for f in q["listen_for"]:
                heard_in.setdefault(run_audit.slug(f), q["id"])
        for metric, (definers, needs, _) in run_audit.rules.NEEDS_FIRST.items():
            users = [run_audit.slug(f["path"]) for f in kit["failure_modes"] if metric in [run_audit.slug(m["path"]) for m in f["fix_verified_by"]]]
            for definer in definers:
                answers = {}
                for f in [definer] + users:
                    answers.setdefault(heard_in[f], {"answer": "x", "heard": []})["heard"].append(f)
                self.report({q: dict(a, heard=list(dict.fromkeys(a["heard"]))) for q, a in answers.items()})
                steps = [st for ph in self.json["plan_30_60_90"] for st in ph["steps"]]
                title = next(m["title"] for f in kit["failure_modes"] for m in f["fix_verified_by"] + f["signalled_by"] if run_audit.slug(m["path"]) == metric)
                self.assertNotIn(title, [m["title"] for st in steps if "starts_later" in st for m in st["metrics"]])
                for st in steps:
                    if title in st.get("done_when", []):
                        self.assertIn(title, [m["metric"] for m in st["not_yet_measurable"]])
                        self.assertIn("There is no agreed figure for %s yet: it needs %s" % (title, needs), run_audit.proof_text(st))

    def test_the_definition_comes_before_the_fix_that_needs_it(self):
        self.report({"PIP-Q06": {"answer": "x", "heard": ["undefined-win-rate"]}, "SAL-Q03": {"answer": "x", "heard": ["early-discounting"]},
                     "SAL-Q04": {"answer": "x", "heard": ["stale-pipeline"]}, "CAD-Q01": {"answer": "x", "heard": ["reviews-without-actions"]}})
        order = [run_audit.slug(st["page"]) for ph in self.json["plan_30_60_90"] for st in ph["steps"] if "finding" in st]
        self.assertLess(order.index("undefined-win-rate"), order.index("early-discounting"))

    def test_the_share_tests_the_fix_itself(self):
        text = self.report({"SAL-Q04": {"answer": "x", "heard": ["stale-pipeline"]}, "CAD-Q01": {"answer": "x", "heard": ["reviews-without-actions"]}})
        self.assertIn("Proof: the share with a close date in the past, measured on open deals,", text)
        self.assertIn("written actions, each with one owner, all closed by their due date, measured on review meetings", text)


class Fit(Report):
    """The fix in words for the kind of company the profile describes."""
    METERED = re.compile(r"\bAPI\b|credit balance|data (?:slice|product)|field bundle|consumption|\bmeter|\bseats?\b|licen[cs]es? in use|\bsign-?ups?\b"
                         r"|entitlement|log-?ins?\b|free trial|\bARR\b|usage revenue", re.I)

    def fixes(self, segments):
        kit = run_audit.Kit(json.loads(read(run_audit.DEFAULT_KIT)))
        segs, _, _ = run_audit.read_profile(kit, {"segments": segments})
        slugs = {run_audit.slug(x) for x in segs}
        for f in kit.fm.values():
            yield run_audit.slug(f["path"]), run_audit.fit_steps(run_audit.evidence_lines(f["fix_summary"]), run_audit.slug(f["path"]), slugs)

    def test_no_software_words_for_firms_that_sell_services_or_goods(self):
        for seg in ({"offering": "professional-services"}, {"offering": "physical-product"}, {"offering": "physical-product", "pricing_model": "hybrid-pricing"}):
            for failure, steps in self.fixes(seg):
                for st in steps:
                    self.assertNotRegex(st["text"], self.METERED, "%s %s" % (seg, failure))

        for share, group in run_audit.rules.FIRST_PROOF.values():
            self.assertNotRegex(share + " " + group, self.METERED)

    def test_the_wikis_own_words_stay_where_they_fit(self):
        step = lambda seg, f: dict(self.fixes(seg))[f][0]                                # noqa: E731
        self.assertIn("rate limits", step({"offering": "api-product"}, "manual-provisioning-after-close")["text"])
        self.assertIn("variable consumption", step({"pricing_model": "usage-based"}, "rpo-read-as-forecast")["text"])
        self.assertNotIn("consumption", step({"offering": "software-platform", "pricing_model": "seat-subscription"}, "rpo-read-as-forecast")["text"])
        self.assertEqual(step({"offering": "physical-product"}, "manual-provisioning-after-close")["adapted"], "in words for a firm that sells goods")

    def test_no_case_about_usage_credits_for_a_goods_firm(self):
        write(os.path.join(self.d, "p.json"), json.dumps({"segments": {"offering": "physical-product"}}))
        write(os.path.join(self.d, "a.json"), json.dumps({"answers": {"LLC-Q18": {"answer": "x", "heard": ["self-serve-and-sales-split"]}}}))
        for args, want in ((["--profile", os.path.join(self.d, "p.json")], False), (["--profile", os.path.join(EX, "profile.json")], True)):
            code, res = run(args + ["--answers", os.path.join(self.d, "a.json"), "--out", os.path.join(self.d, "g")])
            self.assertEqual(code, 0, res)
            self.assertEqual("prepaid credits" in read(os.path.join(self.d, "g", "report.md")), want)

    def test_the_revenue_unit_and_the_partners(self):
        units = run_audit.rules.unit_examples
        self.assertEqual(units({"physical-product"}), "order value or units sold")
        self.assertEqual(units({"professional-services"}), "fees billed or value of signed work")
        self.assertIn("partner deals and direct deals apart", " ".join(run_audit.calendar_lines({}, None, {"partner-channel"})))


class Wording(Report):
    """Nothing in a report that only makes sense to someone reading the wiki page or keeping the wiki."""
    PAGE_WORDS = re.compile(r"\bthis page\b|\bthe pack's\b|\bmaintainer\b|company above|\(inference|[A-Z]{3}-H\d\d|\$\d|: - ", re.I)

    def test_every_fix_owner_and_snag(self):
        kit = json.loads(read(run_audit.DEFAULT_KIT))
        for f in kit["failure_modes"]:
            for text in [x["text"] for x in f["fix_summary"]] + [x["text"] for x in (f["owner"], f["snag"]) if x]:
                self.assertNotRegex(text, self.PAGE_WORDS, f["path"])
                self.assertFalse(text.rstrip().endswith(":"), text)
                self.assertTrue("USD " not in text or "those companies' own" in text, text)
                if re.search(r"\d+%[^.;]*\bvendor survey\b|\bvendor's (?:customer )?data\b[^.;]*\d|\d{4} [^.;]*\bsurvey\b", text):
                    self.assertIn("The figure comes from: ", text)
            self.assertNotIn("Common snag", f["owner"]["text"] if f["owner"] else "")

    def test_the_whole_report(self):
        text = self.report({"ENB-Q02": {"answer": "x", "heard": ["stale-playbooks-and-battlecards"]}, "SAL-Q04": {
            "answer": "x", "heard": ["stale-pipeline"], "evidence": "interview, and the deals export it named"}})
        self.assertNotRegex(text, r"not in wiki|not stated|failure-mode page|[Pp]ack default:")
        self.assertIn("the deals export it named (as named in the interview; not supplied or checked for this report)", text)
        self.assertNotRegex(text, r"[A-Z]{3}-Q\d\d, [A-Z]{3}-Q\d\d")
        self.assertRegex(text, r"\| Sales \| \d+ \|")

    def test_statements_about_the_answers_are_true(self):
        text = self.report({"BIL-Q06": {"answer": "Nobody told them; thirty asked for money back.", "heard": ["pricing-change-surprises-customers"]},
                            "FCS-Q04": {"answer": "We were too high four quarters in a row.", "heard": ["forecast-bias"]}})
        self.assertNotIn("no answer", text.lower())
        self.assertIn("already hold a number to start from", text)
        for answer, figure in (("Set up in 2023, never since.", False), ("We have 12 of them.", True), ("In May 2024 we lost two.", True), ("See Q3.", False)):
            self.assertEqual(bool(run_audit.FIGURE.search(answer)), figure, answer)
        self.assertNotIn("nobody measures the bias", text)
        self.assertIn("nobody measures the bias", self.report({"FCS-Q04": {"answer": "We have no idea.", "heard": ["forecast-bias"]}}))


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


class JudgePass4(Report):
    """Found by the judges on 17 December 2026: sentences of one report that did not agree with each other."""

    def plan(self):
        return {run_audit.slug(st["page"]): st for ph in self.json["plan_30_60_90"] for st in ph["steps"] if "finding" in st}

    def profile(self, segments, answers):
        path, ans = os.path.join(self.d, "p.json"), os.path.join(self.d, "a.json")
        write(path, json.dumps(dict(json.loads(read(os.path.join(EX, "profile.json"))), **segments)))
        write(ans, json.dumps({"company": "Acme", "answers": answers}))
        code, res = run(["--profile", path, "--answers", ans, "--out", os.path.join(self.d, "q"), "--as-of", "2026-12-11"])
        self.assertEqual(code, 0, res)
        return read(os.path.join(self.d, "q", "report.md"))

    def test_booking_accuracy_is_read_with_its_own_first_proof(self):
        text = self.report({"CWH-Q02": {"answer": "Two of 140 differ.", "heard": ["booked-deal-differs-from-contract"]}})
        step = self.plan()["booked-deal-differs-from-contract"]
        self.assertNotIn("not_yet_measurable", step)
        self.assertIn("Booking accuracy measured on won deals in the period, each checked against the signed paper", text)

    def test_no_metric_is_called_unreadable_when_people_quote_figures_for_it(self):
        text = self.report({"FCS-Q01": {"answer": "Commit was a quarter too high in each of the last four quarters.",
                                        "heard": ["forecast-without-category-rules"]}})
        self.assertNotIn("can't be read yet", text)
        self.assertIn("There is no agreed figure for Forecast accuracy yet", text)
        self.assertIn("treat any number for it, heard or counted, as an estimate", text)

    def test_the_last_window_reads_only_the_proofs_that_are_due(self):
        self.report()
        last = self.json["plan_30_60_90"][2]["steps"]
        score, late = last[-1], sorted(st["rank"] for st in last if "finding" in st)
        self.assertEqual(score["read_later"], late)
        text = self.report({"CPQ-Q01": {"answer": "x", "heard": ["quotes-outside-the-crm"]}, "SAL-Q04": {"answer": "x", "heard": ["stale-pipeline"]}})
        n = self.plan()["quotes-outside-the-crm"]["rank"]
        self.assertIn("#%d is due at the end of this window, so its proof is read on 2027-04-09 (day 120)." % n, text)
        self.assertNotIn("Quote data integrity", next(x for x in text.splitlines() if x.startswith("- Re-score")))

    def test_the_area_roles_are_not_called_the_wikis_split(self):
        text = self.report({"ENB-Q02": {"answer": "x", "heard": ["stale-playbooks-and-battlecards"]}})
        self.assertIn("Owner: the wiki names none for this fix", text)
        self.assertNotIn("the wiki's split", text)
        self.assertIn("(the wiki names nobody for this fix; its area has: Enablement manager, RevOps leader)", text)

    def test_a_fix_names_the_record_it_waits_for(self):
        heard = {"CWH-Q04": {"answer": "x", "heard": ["manual-provisioning-after-close"]}}
        self.assertNotIn("It works on", self.report(heard))
        text = self.report(dict(heard, **{"CPQ-Q01": {"answer": "x", "heard": ["quotes-outside-the-crm"]}}))
        n = self.plan()["quotes-outside-the-crm"]["rank"]
        self.assertIn("It works on quotes in the CRM, which #%d only puts in place by 2027-03-10 (day 90): until then, capture the same "
                      "details in fields on the opportunity." % n, text)

    def test_every_rule_about_order_names_known_failures(self):
        kit = {run_audit.slug(f["path"]) for f in json.loads(read(os.path.join(os.path.dirname(EX), "references", "audit-kit.json")))["failure_modes"]}
        for f, (other, _, _) in run_audit.rules.WORKS_ON.items():
            self.assertTrue({f, other} <= kit)

    def test_the_top_level_over_a_high_finding_is_flagged(self):
        fd = {"rank": 1, "title": "Context lost at the CS handoff", "severity": "high", "path": "references/wiki/failure-modes/context-lost-at-cs-handoff.md",
              "areas": [{"path": "references/wiki/areas/closed-won-handoff.md"}], "heard_in": [{"id": "ONB-Q01", "answer": "A name and a start date."}]}
        kit = run_audit.Kit(json.loads(read(run_audit.DEFAULT_KIT)))
        area = next(t for t in kit.data["topics"] if t["code"] == "CWH")
        at = lambda n, f=fd: run_audit.level_conflicts(kit, {area["path"]: {"level": n}}, {}, [f], {area["stage"]})  # noqa: E731
        self.assertEqual([a["rank"] for x in at(4) for a in x["against"]], [1])
        self.assertEqual((at(3), at(4, dict(fd, severity="medium"))), ([], []))
        line = run_audit.conflict_lines({"level_conflicts": at(4)})[0]
        self.assertEqual(line[0], [1])
        self.assertIn("yet #1 Context lost at the CS handoff (high) sits in the same area", line[1])

    def test_a_goods_firm_with_subscriptions_forecasts_both(self):
        s = run_audit.rules.second_stream
        self.assertIn("subscription fees and charges that vary with use", s("rpo-read-as-forecast", {"physical-product", "hybrid-pricing"}))
        self.assertIn("goods apart", s("usage-forecast-as-bookings", {"physical-product", "software-platform"}))
        self.assertIsNone(s("rpo-read-as-forecast", {"physical-product", "transactional"}))
        self.assertIsNone(s("rpo-read-as-forecast", {"software-platform", "hybrid-pricing"}))
        self.assertIsNone(s("stale-pipeline", {"physical-product", "hybrid-pricing"}))
        step = {"text": "Forecast it.", "unsourced": False, "evidence": []}
        self.assertIn("Forecast subscription fees and charges", run_audit.fit_steps([step] * 3, "rpo-read-as-forecast", {"physical-product", "vertical-saas"})[0]["text"])

    def test_no_level_is_explained_by_a_norm_for_another_kind_of_company(self):
        kit = json.loads(read(os.path.join(os.path.dirname(EX), "references", "audit-kit.json")))
        for t in kit["topics"]:
            for r in t.get("rubric") or []:
                self.assertNotRegex(r["text"], r"[$€£]\s?\d|the norm for")
        for f in kit["failure_modes"]:
            self.assertNotIn("relatively common", (f["owner"] or {}).get("text", ""))


class JudgePass5(Report):
    """Found by the second round of judges on 17 December 2026."""

    def test_the_role_count_is_the_fixes_own(self):
        self.report()
        rows = run_audit.to_settle(self.json)["actions"]
        for fd, x in zip(self.json["findings"], rows):
            self.assertEqual(x["shared_owner"], run_audit.shared_owner(fd["owner"]) if fd["owner"] else len(fd["owner_roles"]) > 1)

    def test_a_note_to_the_auditor_is_not_part_of_the_question(self):
        self.assertEqual(run_audit.as_asked("Did it start from both? (Ask PLN-Q01 instead when auditing planning in full.)"), "Did it start from both?")
        self.assertEqual(run_audit.as_asked("Who owns it (a name)?"), "Who owns it (a name)?")
        text = self.report({"ICP-Q11": {"answer": "From the target.", "heard": ["quota-without-capacity"]}})
        self.assertNotIn("instead when auditing", text)

    def test_metrics_that_share_a_missing_definition_wait_together(self):
        needs = run_audit.rules.NEEDS_FIRST
        self.assertEqual(needs["forecast-category-conversion"][:2], needs["commit-slip-rate"][:2])
        self.assertIn("undefined-lifecycle-stages", needs["mql-acceptance-rate"][0])
        self.report({"FCS-Q01": {"answer": "Commit differs by team.", "heard": ["forecast-without-category-rules"]}})
        base = self.json["plan_30_60_90"][0]["steps"][1]
        self.assertNotIn("Forecast category conversion", [m["title"] for m in base["metrics"]])

    def test_the_renewal_fix_says_what_to_do_for_contracts_already_signed(self):
        self.assertIn("contracts already signed", run_audit.rules.NEEDS_FIRST["renewal-opportunity-lead-time"][1])

    def test_a_product_paid_by_use_gets_an_example_that_fits(self):
        step = {"text": "A share of licences in use.", "unsourced": False, "evidence": []}
        fit = lambda slugs: run_audit.fit_steps([step] * 3, "onboarding-without-success-criteria", slugs)  # noqa: E731
        self.assertIn("first live use", fit({"api-product", "usage-based", "plg"})[2]["text"])
        self.assertNotIn("first live use", fit({"horizontal-saas", "seat-subscription"})[2]["text"])
        self.assertIn("self-serve accounts", dict(run_audit.rules.COUNT_APART)["plg"])


if __name__ == "__main__":
    unittest.main()
