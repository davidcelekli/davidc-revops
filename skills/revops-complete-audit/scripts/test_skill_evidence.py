"""Tests for using the sibling skills: locates, answers from data, backward compatibility, and an
end-to-end run of real skills on a tiny invented dataset.

The end-to-end test reads the skills root from $REVOPS_SKILLS_ROOT and skips when it is absent.
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_audit  # noqa: E402
import skill_evidence as se  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, ".."))
EX = os.path.join(ROOT, "examples")
KIT = run_audit.Kit(run_audit.load_json(run_audit.DEFAULT_KIT, "kit"))


def run(args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = run_audit.main(args)
    return code, json.loads(buf.getvalue())


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


TINY_REGISTRY = {
    "skills": [{
        "name": "revops-onboarding-support", "entrypoint": "scripts/onboarding_support.py",
        "runtime": "python3", "stages": [3, 4], "inputs": [], "command": None, "notes": "test",
        "outputs": ["findings.csv", "summary.json"],
        "crosswalk": [
            {"check": "won_without_provisioning",
             "locate": {"file": "findings.csv", "kind": "csv", "match": {"code": "won_without_provisioning"}},
             "failure_modes": ["manual-provisioning-after-close"], "metrics": [], "questions": ["CWH-Q05"]},
            {"check": "no_handoff_record",
             "locate": {"file": "findings.csv", "kind": "csv", "match": {"code": ["no_handoff_record", "x"]}},
             "ran": {"file": "summary.json", "kind": "json", "path": "handoff.rate"},
             "failure_modes": ["context-lost-at-cs-handoff"], "metrics": [], "questions": ["ONB-Q01"]},
            {"check": "QC-*",
             "locate": {"file": "summary.json", "kind": "json_list", "path": "findings", "match": {"id": "QC-*"}},
             "failure_modes": ["quota-without-capacity"], "metrics": [], "questions": []},
        ]}],
    "interview_only": [],
}


class Locate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        d = os.path.join(self.tmp, "revops-onboarding-support")
        write(os.path.join(d, "findings.csv"),
              "code,subject,deal_id\nwon_without_provisioning,D-2,D-2\nother,D-3,D-3\n"
              "won_without_provisioning,D-4,D-4\n")
        write(os.path.join(d, "summary.json"), json.dumps(
            {"handoff": {"rate": 1.0}, "findings": [{"id": "QC-1"}, {"id": "ZZ"}, {"id": "QC-2"}]}))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_csv_json_and_list_locates(self):
        c = se.collect(TINY_REGISTRY, self.tmp)
        hits = {e["check"]: e for e in c["entries"]}
        self.assertEqual([h["row"] for h in hits["won_without_provisioning"]["hits"]], [1, 3])
        self.assertEqual(hits["won_without_provisioning"]["hits"][0]["file"],
                         "revops-onboarding-support/findings.csv")
        self.assertEqual(hits["won_without_provisioning"]["hits"][0]["ref"], "D-2")
        self.assertEqual(hits["no_handoff_record"]["hits"], [])
        self.assertTrue(hits["no_handoff_record"]["ran"])
        self.assertEqual([h["row"] for h in hits["QC-*"]["hits"]], ["$.findings[0]", "$.findings[2]"])

    def test_answers_from_data(self):
        c = se.collect(TINY_REGISTRY, self.tmp)
        ans, cov = se.answers_from_evidence(KIT.q, c)
        self.assertEqual(ans["CWH-Q05"]["heard"], ["/failure-modes/manual-provisioning-after-close.md"])
        self.assertIn("findings.csv row 1", ans["CWH-Q05"]["answer"])
        # ONB-Q01 listens for more than the one clean check covers: stays in the interview
        listen = KIT.q["ONB-Q01"]["listen_for"]
        if len(listen) > 1:
            self.assertNotIn("ONB-Q01", ans)
        self.assertIn("ONB-Q01", cov)

    def test_measures_read_values_and_skip_not_assessed(self):
        folder = os.path.join(self.tmp, "revops-renewals")
        os.makedirs(folder)
        write(os.path.join(folder, "renewals_summary.json"), json.dumps(
            {"retention": {"headline": {"nrr_pct": 104.2, "grr_pct": "not assessed: under 12 months"}},
             "usage": {"status": "not assessed: no usage file", "rows": []}}))
        write(os.path.join(folder, "retention.csv"), "period,nrr_pct\n2026-Q3,104.2\n")
        reg = {"skills": [{"name": "revops-renewals", "outputs": ["renewals_summary.json", "retention.csv"], "crosswalk": [],
                           "measures": [{"metric": "net-revenue-retention", "file": "renewals_summary.json", "kind": "json",
                                         "path": "retention.headline.nrr_pct"},
                                        {"metric": "gross-revenue-retention", "file": "renewals_summary.json", "kind": "json",
                                         "path": "retention.headline.grr_pct"},
                                        {"metric": "commitment-burn-rate", "file": "renewals_summary.json", "kind": "json",
                                         "path": "usage"},
                                        {"metric": "logo-churn-rate", "file": "retention.csv", "kind": "csv"},
                                        {"metric": "product-adoption-depth", "file": "adoption_depth.csv", "kind": "csv"}]}]}
        got = {m["metric"]: m for m in se.collect(reg, self.tmp)["skills"][0]["measures"]}
        self.assertEqual((got["net-revenue-retention"]["value"], got["net-revenue-retention"]["found"]), (104.2, True))
        self.assertEqual((got["gross-revenue-retention"]["value"], got["gross-revenue-retention"]["found"]), (None, False))
        self.assertEqual((got["logo-churn-rate"]["value"], got["logo-churn-rate"]["found"]), (1, True))
        self.assertFalse(got["product-adoption-depth"]["found"])
        self.assertFalse(got["commitment-burn-rate"]["found"])        # a block whose status says not assessed

    def test_no_ran_signal_means_not_settled(self):
        os.remove(os.path.join(self.tmp, "revops-onboarding-support", "summary.json"))
        c = se.collect(TINY_REGISTRY, self.tmp)
        e = [x for x in c["entries"] if x["check"] == "no_handoff_record"][0]
        self.assertFalse(e["ran"])

    def _clean_registry(self):
        return {"skills": [{
            "name": "revops-billing-collections", "outputs": ["findings.csv", "first_invoice.csv"],
            "crosswalk": [{"check": "Won, not invoiced",
                           "locate": {"file": "findings.csv", "kind": "csv", "match": {"kind": "Won, not invoiced"}},
                           "ran": {"file": "first_invoice.csv", "kind": "csv"},
                           "failure_modes": ["overdue-invoices-not-chased"], "questions": ["BIL-Q02"]}]}],
            "interview_only": []}

    def _billing(self, first_invoice_rows):
        d = os.path.join(self.tmp, "revops-billing-collections")
        write(os.path.join(d, "findings.csv"), "id,kind,subject\n")
        write(os.path.join(d, "first_invoice.csv"), "deal_id,flag\n" + first_invoice_rows)

    def test_clean_answer_when_every_row_was_judged(self):
        self._billing("D-1,On time\nD-2,On time\n")
        ans, _ = se.answers_from_evidence(KIT.q, se.collect(self._clean_registry(), self.tmp))
        self.assertEqual(ans["BIL-Q02"]["heard"], [])
        self.assertIn("found nothing", ans["BIL-Q02"]["answer"])

    def test_not_clean_when_a_row_was_not_assessed(self):
        self._billing("D-1,On time\nD-3,not assessed: no deal or contract id links this deal to invoices\n")
        ans, _ = se.answers_from_evidence(KIT.q, se.collect(self._clean_registry(), self.tmp))
        self.assertNotIn("BIL-Q02", ans)

    def test_not_assessed_row_does_not_suppress_other_assessed_rows_in_same_csv(self):
        d = os.path.join(self.tmp, "revops-quota-capacity")
        write(os.path.join(d, "comp_audit.csv"),
              "check,role,status,finding,evidence,source\n"
              "credit:auto_renewal,AE,ok,,,\n"
              "double_credit_measured,AE,not assessed,no bookings,,\n")
        reg = {"skills": [{
            "name": "revops-quota-capacity", "outputs": ["comp_audit.csv"],
            "crosswalk": [
                {"check": "credit:auto_renewal",
                 "locate": {"file": "comp_audit.csv", "kind": "csv",
                            "match": {"check": "credit:auto_renewal", "status": ["flag", "review"]}},
                 "ran": {"file": "comp_audit.csv", "kind": "csv", "match": {"check": "credit:auto_renewal"}},
                 "failure_modes": ["comp-pays-wrong-behaviour"], "questions": ["PLN-Q07"]},
                {"check": "double_credit_measured",
                 "locate": {"file": "comp_audit.csv", "kind": "csv",
                            "match": {"check": "double_credit_measured", "status": ["flag", "review"]}},
                 "ran": {"file": "comp_audit.csv", "kind": "csv", "match": {"check": "double_credit_measured"}},
                 "failure_modes": ["comp-pays-wrong-behaviour"], "questions": ["PLN-Q10"]},
            ]}], "interview_only": []}
        c = se.collect(reg, self.tmp)
        by_check = {e["check"]: e for e in c["entries"]}
        self.assertTrue(by_check["credit:auto_renewal"]["ran"])
        self.assertFalse(by_check["double_credit_measured"]["ran"])

    def test_json_name_based_list_lookup_for_contract_extract(self):
        d = os.path.join(self.tmp, "revops-contract-extract")
        # Deliberately put non_standard_clauses at index 1 (not 20) to prove name-based lookup
        write(os.path.join(d, "fields.json"), json.dumps({"fields": [
            {"name": "customer_name", "status": "found", "matches": [{"value": "Acme"}]},
            {"name": "non_standard_clauses", "status": "found", "matches": [{"phrase": "most favoured"}]},
        ]}))
        reg = {"skills": [{
            "name": "revops-contract-extract", "outputs": ["fields.json"],
            "crosswalk": [{
                "check": "non_standard_clauses",
                "locate": {"file": "fields.json", "kind": "json",
                           "path": "fields[name=non_standard_clauses].matches"},
                "ran": {"file": "fields.json", "kind": "json",
                        "path": "fields[name=non_standard_clauses].status"},
                "failure_modes": ["side-terms-outside-deal-desk"], "questions": ["DDK-Q03"]
            }]}], "interview_only": []}
        c = se.collect(reg, self.tmp)
        e = c["entries"][0]
        self.assertTrue(e["ran"])
        self.assertEqual(len(e["hits"]), 1)
        self.assertEqual(e["hits"][0]["row"], "$.fields[name=non_standard_clauses].matches")

    def test_not_clean_when_nothing_was_judged(self):
        self._billing("")
        ans, _ = se.answers_from_evidence(KIT.q, se.collect(self._clean_registry(), self.tmp))
        self.assertNotIn("BIL-Q02", ans)

    def test_only_questions_the_profile_asks(self):
        self._billing("D-1,On time\n")
        c = se.collect(self._clean_registry(), self.tmp)
        ans, _ = se.answers_from_evidence(KIT.q, c, asked={"CWH-Q05"})
        self.assertNotIn("BIL-Q02", ans)

    def test_missing_skill_output(self):
        c = se.collect(TINY_REGISTRY, os.path.join(self.tmp, "nowhere"))
        self.assertFalse(c["skills"][0]["present"])
        self.assertEqual(c["entries"], [])


class Commands(unittest.TestCase):
    def test_build_argv_optional_groups(self):
        t = "python3 {skill_dir}/s.py --a {a} [--b {b}] [--as-of {as_of}] --out {out}"
        self.assertEqual(se.build_argv(t, {"skill_dir": "D", "a": "x y", "out": "O", "as_of": ""}),
                         ["python3", "D/s.py", "--a", "x y", "--out", "O"])
        self.assertEqual(se.build_argv(t, {"skill_dir": "D", "a": "1", "b": "2", "out": "O", "as_of": "2026-01-01"}),
                         ["python3", "D/s.py", "--a", "1", "--b", "2", "--as-of", "2026-01-01", "--out", "O"])
        with self.assertRaises(KeyError):
            se.build_argv(t, {"skill_dir": "D", "out": "O"})

    def test_resolve_by_entrypoint_and_missing(self):
        tmp = tempfile.mkdtemp()
        try:
            write(os.path.join(tmp, "older-folder", "scripts", "onboarding_support.py"), "")
            s = TINY_REGISTRY["skills"][0]
            d, note = se.resolve_skill_dir(tmp, s)
            self.assertEqual(os.path.basename(d), "older-folder")
            self.assertIn("entrypoint", note)
            d, note = se.resolve_skill_dir(tmp, dict(s, entrypoint="scripts/none.py"))
            self.assertIsNone(d)
            self.assertIn("not installed", note)
        finally:
            shutil.rmtree(tmp)

    def test_plan_says_missing_skill_falls_back_to_interview(self):
        tmp = tempfile.mkdtemp()
        try:
            reg = se.load_registry()
            plan = se.plan_skills(reg, os.path.join(tmp, "no-skills"), tmp)
            self.assertTrue(all(e["status"] == "skip" for e in plan))
            self.assertTrue(any("skill missing" in r and "interview" in r for r in plan[0]["reasons"]))
        finally:
            shutil.rmtree(tmp)

    def test_skill_not_needed_when_profile_asks_none_of_its_questions(self):
        reg = {"skills": [dict(TINY_REGISTRY["skills"][0], crosswalk=[{
            "check": "x", "locate": {"file": "findings.csv", "kind": "csv"},
            "failure_modes": ["comp-pays-wrong-behaviour"], "questions": ["SAL-Q11"]}])], "interview_only": []}
        plan = se.plan_skills(reg, None, None, asked={"CWH-Q05"})
        self.assertTrue(any("not needed" in r for r in plan[0]["reasons"]))

    def test_evidence_for_a_question_the_profile_skips_is_not_an_answer(self):
        # the example profile (mid-market, simple deals) skips PSC-Q02, which a pipeline check maps to
        tmp = tempfile.mkdtemp()
        try:
            ev = os.path.join(tmp, "ev")
            write(os.path.join(ev, "revops-pipeline-health-forecast", "category_rule_breaks.csv"),
                  "opportunity_id,rule\nO-1,no next step\n")
            code, res = run(["--profile", os.path.join(EX, "profile.json"), "--plan", "--evidence", ev,
                             "--out", os.path.join(tmp, "out")])
            self.assertEqual(code, 0)
            plan = json.loads(read(os.path.join(tmp, "out", "plan.json")))
            q = {x["id"]: x for x in plan["questions"]}
            self.assertEqual(q["PSC-Q02"]["status"], "skip")
            self.assertNotIn("answered_from_data", q["PSC-Q02"])
            self.assertNotIn("PSC-Q02", plan["skills"]["coverage"])
        finally:
            shutil.rmtree(tmp)


class BackwardCompatible(unittest.TestCase):
    """Without the new flags the outputs are byte-identical to the committed examples."""

    def test_examples_unchanged(self):
        tmp = tempfile.mkdtemp()
        try:
            code, _ = run(["--profile", os.path.join(EX, "profile.json"), "--plan", "--out", tmp])
            self.assertEqual(code, 0)
            code, _ = run(["--profile", os.path.join(EX, "profile.json"), "--answers",
                           os.path.join(EX, "answers.json"), "--out", tmp, "--as-of", "2026-12-11"])
            self.assertEqual(code, 0)
            for f in ("plan.md", "plan.json", "report.md", "report.json"):
                self.assertEqual(read(os.path.join(tmp, f)), read(os.path.join(EX, f)), f)
        finally:
            shutil.rmtree(tmp)

    def test_evidence_mode_adds_keys_only(self):
        tmp = tempfile.mkdtemp()
        try:
            ev = os.path.join(tmp, "ev")
            write(os.path.join(ev, "revops-onboarding-support", "findings.csv"),
                  "severity,code,subject\nhigh,won_without_provisioning,D-9\n")
            out = os.path.join(tmp, "out")
            code, res = run(["--profile", os.path.join(EX, "profile.json"), "--answers",
                             os.path.join(EX, "answers.json"), "--evidence", ev, "--out", out,
                             "--as-of", "2026-12-11"])
            self.assertEqual(code, 0)
            new = json.loads(read(os.path.join(out, "report.json")))
            old = json.loads(read(os.path.join(EX, "report.json")))
            self.assertLessEqual(set(old), set(new))
            self.assertIn("skill_evidence", new)
            fd = [f for f in new["findings"] if f["path"].endswith("manual-provisioning-after-close.md")][0]
            self.assertEqual(fd["skill_evidence"][0]["file"], "revops-onboarding-support/findings.csv")
            md = read(os.path.join(out, "report.md"))
            self.assertIn("In your data: onboarding and support `findings.csv` row 1", md)
            self.assertIn("## Evidence from your data", md)
            self.assertIn("references/wiki/failure-modes/manual-provisioning-after-close.md", md)
        finally:
            shutil.rmtree(tmp)

    def test_skill_evidence_not_dropped_when_finding_lacks_fix_lines(self):
        report = {
            "findings": [
                {"rank": 1, "title": "First finding", "fix": [], "skill_evidence": [
                    {"skill": "revops-test", "file": "revops-test/findings.csv", "check": "c1", "row": 1, "ref": "R1"}]},
                {"rank": 2, "title": "Second finding", "fix": [{"text": "Do Y"}], "skill_evidence": []},
            ]
        }
        base_md = (
            "## Findings, ranked\n\n"
            "### 1. First finding\n\nSeverity high.\n\n- Owner: RevOps\n\n"
            "### 2. Second finding\n\nSeverity medium.\n\n- Fix: Do Y\n- Owner: Sales\n\n"
            "## 30/60/90-day plan\n"
        )
        block = {"registry": "references/skill-registry.json", "skills": [], "interview_only": []}
        out = run_audit.add_evidence_to_report_md(base_md, report, block)
        pos1 = out.index("### 1. First finding")
        pos2 = out.index("### 2. Second finding")
        ev_pos = out.index("- In your data: revops-test `revops-test/findings.csv` row 1 (R1) (check c1)")
        self.assertGreater(ev_pos, pos1)
        self.assertLess(ev_pos, pos2)

    def test_plan_with_evidence_propagates_skip_if_cascade(self):
        # tickets_without_account settles SUP-Q01 with skip_condition_met=True, which must cascade Skip if to SUP-Q03
        tmp = tempfile.mkdtemp()
        try:
            ev = os.path.join(tmp, "ev")
            write(os.path.join(ev, "revops-onboarding-support", "findings.csv"),
                  "severity,code,subject\nmedium,tickets_without_account,all tickets\n")
            write(os.path.join(ev, "revops-onboarding-support", "support_tiers.csv"),
                  "tier,tickets\nEnterprise,10\n")
            out = os.path.join(tmp, "out")
            code, res = run(["--profile", os.path.join(EX, "profile.json"), "--plan", "--evidence", ev, "--out", out])
            self.assertEqual(code, 0, res)
            plan = json.loads(read(os.path.join(out, "plan.json")))
            q = {x["id"]: x for x in plan["questions"]}
            self.assertIn("answered_from_data", q["SUP-Q01"])
            self.assertEqual(q["SUP-Q03"]["status"], "skip")
            self.assertTrue(any("SUP-Q01" in r for r in q["SUP-Q03"]["reasons"]))
            self.assertNotIn("SUP-Q03", plan["skills"]["answered_from_data"])
        finally:
            shutil.rmtree(tmp)


TINY_DATA = {
    "revops-billing-collections/invoices.csv":
        "invoice_id,account,contract_id,invoice_date,due_date,period_start,period_end,amount,currency,type,"
        "charge_type,status,owner\n"
        "INV-1,Acme Kites,C-1,2026-07-01,2026-07-31,2026-07-01,2027-06-30,12000.00,USD,invoice,subscription,open,Finance A\n"
        "INV-2,Bramble Tea,C-2,2026-10-01,2026-10-31,2026-10-01,2026-12-31,3000.00,USD,invoice,subscription,paid,Finance A\n",
    "revops-billing-collections/payments.csv":
        "payment_id,invoice_id,payment_date,amount,currency\nPAY-1,INV-2,2026-10-20,3000.00,USD\n",
    "revops-billing-collections/contracts.csv":
        "contract_id,account,deal_id,start_date,end_date,term_months,annual_value,billing_frequency,payment_terms,currency\n"
        "C-1,Acme Kites,D-1,2026-07-01,2027-06-30,12,12000,annual,Net 30,USD\n"
        "C-2,Bramble Tea,D-2,2026-10-01,2027-09-30,12,24000,quarterly,Net 30,USD\n",
    "revops-billing-collections/deals.csv":
        "deal_id,account,close_date,amount,currency,stage\n"
        "D-1,Acme Kites,2026-06-25,12000,USD,Closed Won\nD-2,Bramble Tea,2026-09-25,24000,USD,Closed Won\n"
        "D-3,Cinder Labs,2026-09-01,9000,USD,Closed Won\n",
    "revops-onboarding-support/deals.csv":
        "deal_id,account,close_date,start_date,product,tier,arr,currency,status,owner\n"
        "D-1,Acme Kites,2026-06-25,2026-07-01,Seats,Standard,12000,USD,Closed Won,Rep A\n"
        "D-2,Bramble Tea,2026-09-25,2026-10-01,Seats,Premium,24000,USD,Closed Won,Rep B\n",
    "revops-onboarding-support/provisioning.csv":
        "deal_id,account,provisioned_at,method,status\nD-1,Acme Kites,2026-07-01,automatic,complete\n",
}


def _skills_root():
    r = os.environ.get(se.SKILLS_ROOT_ENV)
    return r if r and os.path.isdir(r) else None


@unittest.skipUnless(_skills_root(), "set %s to run real skills end to end" % se.SKILLS_ROOT_ENV)
class EndToEnd(unittest.TestCase):
    """Invented two-customer company run through billing-collections and onboarding-support."""

    def test_run_skills_and_report(self):
        root = _skills_root()
        tmp = tempfile.mkdtemp()
        try:
            data, out = os.path.join(tmp, "data"), os.path.join(tmp, "out")
            for rel, text in TINY_DATA.items():
                write(os.path.join(data, rel), text)
            profile = os.path.join(tmp, "profile.json")
            write(profile, json.dumps({"company": "Tiny Example Co", "segments": {
                "size": "smb", "motion": "inside-sales", "model": "seat-subscription"}}))
            before = _snapshot(root)
            code, res = run(["--profile", profile, "--plan", "--skills-root", root, "--data", data,
                             "--out", out])
            self.assertEqual(code, 0)
            self.assertEqual(res["skills_to_run"], ["revops-billing-collections", "revops-onboarding-support"])
            self.assertIn("## Skills to run", read(os.path.join(out, "plan.md")))
            code, res = run(["--profile", profile, "--run-skills", "--skills-root", root, "--data", data,
                             "--out", out, "--as-of", "2026-12-01"])
            self.assertEqual(code, 0, res)
            self.assertEqual(res["skills_failed"], [])
            self.assertEqual(sorted(res["skills_ran"]), ["revops-billing-collections", "revops-onboarding-support"])
            rep = json.loads(read(os.path.join(out, "report.json")))
            found = {os.path.basename(f["path"])[:-3]: f for f in rep["findings"]}
            # D-2 was won with no provisioning record; C-2 is billed quarterly but only one quarter invoiced
            self.assertIn("manual-provisioning-after-close", found)
            ev = found["manual-provisioning-after-close"]["skill_evidence"]
            self.assertTrue(any(e["skill"] == "revops-onboarding-support" and e["check"] == "won_without_provisioning"
                                and e["file"] == "skill-runs/revops-onboarding-support/findings.csv" for e in ev))
            self.assertIn("booked-deal-differs-from-contract", found)
            self.assertIn("CWH-Q05", rep["skill_evidence"]["answered_from_data"])
            # D-3 has no contract link, so the skill marks it "not assessed": BIL-Q02 is not settled clean
            self.assertNotIn("BIL-Q02", rep["skill_evidence"]["answered_from_data"])
            heard = [h for h in found["manual-provisioning-after-close"]["heard_in"] if h["id"] == "CWH-Q05"]
            self.assertTrue(heard and heard[0]["answer"].startswith("From the data:"))
            md = read(os.path.join(out, "report.md"))
            self.assertIn("references/wiki/failure-modes/manual-provisioning-after-close.md", md)
            self.assertIn("In your data: onboarding and support", md)
            self.assertNotIn(tmp, md)
            self.assertNotIn(tmp, read(os.path.join(out, "report.json")))
            # interview plan after the run: data-settled questions leave the ask list
            code, res = run(["--profile", profile, "--run-skills", "--plan", "--skills-root", root,
                             "--data", data, "--out", out, "--as-of", "2026-12-01"])
            self.assertEqual(code, 0)
            self.assertGreater(res["answered_from_data"], 0)
            self.assertIn("## Answered from data", read(os.path.join(out, "plan.md")))
            self.assertEqual(_snapshot(root), before, "a skill run wrote into the skills root")
        finally:
            shutil.rmtree(tmp)


NEW_MODES = {"outbound-without-consent-check": {"MKT-Q12", "SDR-Q12"}, "opt-outs-not-honoured": {"MKT-Q13"},
             "bulk-sender-rules-unmet": {"MKT-Q14"}, "partner-registration-rules-not-enforced": {"DDK-Q12"}}
NEW_SKILLS = {"revops-outbound-compliance": "outbound_compliance_summary.json",
              "revops-partner-deals": "partner_deals_summary.json"}


class OutboundAndPartnerModes(unittest.TestCase):
    """The outbound-compliance and partner-deals findings reach their wiki failure modes through the registry.

    Uses each skill's committed example output, so it needs no skills root."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ev = os.path.join(self.tmp, "ev")
        for name in NEW_SKILLS:
            shutil.copytree(os.path.join(ROOT, "..", name, "examples"), os.path.join(self.ev, name))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _report(self):
        out = os.path.join(self.tmp, "out")
        code, _ = run(["--profile", os.path.join(EX, "profile.json"), "--evidence", self.ev, "--out", out,
                       "--as-of", "2026-12-11"])
        self.assertEqual(code, 0)
        return json.loads(read(os.path.join(out, "report.json"))), read(os.path.join(out, "report.md"))

    def test_example_outputs_raise_each_mode_at_its_questions(self):
        rep, md = self._report()
        found = {os.path.basename(f["path"])[:-3]: f for f in rep["findings"]}
        for mode, questions in NEW_MODES.items():
            self.assertIn(mode, found)
            self.assertEqual({h["id"] for h in found[mode]["heard_in"]}, questions, mode)
            self.assertTrue(found[mode]["skill_evidence"], mode)
            self.assertIn("references/wiki/failure-modes/%s.md" % mode, md)
        self.assertLessEqual(set().union(*NEW_MODES.values()), set(rep["skill_evidence"]["answered_from_data"]))
        # sending without consent or past an opt-out ranks above sender setup and partner rules
        sev = {m: found[m]["severity"] for m in NEW_MODES}
        self.assertEqual((sev["outbound-without-consent-check"], sev["opt-outs-not-honoured"]), ("high", "high"))

    def test_each_mode_is_raised_only_by_its_own_checks(self):
        reg = run_audit.load_json(se.DEFAULT_REGISTRY, "registry")
        hits = se.hits_by_failure_mode(se.collect(reg, self.ev))
        prefixes = {"outbound-without-consent-check": ("OC-CON", "OC-PRV", "OC-JUR", "OC-SMS", "OC-CAL"),
                    "opt-outs-not-honoured": ("OC-SUP",), "bulk-sender-rules-unmet": ("OC-BLK", "OC-TPL"),
                    "partner-registration-rules-not-enforced": ("PD-EXP", "PD-TND", "PD-INC", "PD-REL", "PD-CRD", "PD-REC")}
        for mode, pre in prefixes.items():
            self.assertTrue(hits.get(mode), mode)
            self.assertTrue(all(h["check"].startswith(pre) for h in hits[mode]), mode)

    def test_clean_outputs_settle_the_questions_with_nothing_heard(self):
        for name, summary in NEW_SKILLS.items():
            path = os.path.join(self.ev, name, summary)
            data = json.loads(read(path))
            data["findings"] = []
            write(path, json.dumps(data))
        rep, _ = self._report()
        found = {os.path.basename(f["path"])[:-3] for f in rep["findings"]}
        self.assertFalse(found & set(NEW_MODES))
        reg = run_audit.load_json(se.DEFAULT_REGISTRY, "registry")
        ans, _ = se.answers_from_evidence(KIT.q, se.collect(reg, self.ev))
        for q in set().union(*NEW_MODES.values()):
            self.assertIn(q, ans)
            self.assertEqual(ans[q]["heard"], [], q)


FT_MODES = {"feature-requests-ranked-by-mentions": ("FT-1-3", "FT-3-1"),
            "gated-or-shipped-features-logged-as-gaps": ("FT-4-1", "FT-4-2")}


class FeedbackThemeModes(unittest.TestCase):
    """The feedback-themes findings reach their two wiki failure modes, heard at SUP-Q11, from the committed example."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ev = os.path.join(self.tmp, "ev")
        shutil.copytree(os.path.join(ROOT, "..", "revops-feedback-themes", "examples"),
                        os.path.join(self.ev, "revops-feedback-themes"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _report(self):
        out = os.path.join(self.tmp, "out")
        code, _ = run(["--profile", os.path.join(EX, "profile.json"), "--evidence", self.ev, "--out", out,
                       "--as-of", "2026-12-31"])
        self.assertEqual(code, 0)
        return json.loads(read(os.path.join(out, "report.json")))

    def test_example_output_raises_each_mode_at_sup_q11(self):
        found = {os.path.basename(f["path"])[:-3]: f for f in self._report()["findings"]}
        for mode in FT_MODES:
            self.assertIn(mode, found)
            self.assertEqual({h["id"] for h in found[mode]["heard_in"]}, {"SUP-Q11"}, mode)
            self.assertTrue(found[mode]["skill_evidence"], mode)

    def test_each_mode_is_raised_only_by_its_own_checks(self):
        reg = run_audit.load_json(se.DEFAULT_REGISTRY, "registry")
        hits = se.hits_by_failure_mode(se.collect(reg, self.ev))
        for mode, checks in FT_MODES.items():
            self.assertTrue(hits.get(mode), mode)
            self.assertEqual({h["check"] for h in hits[mode]}, set(checks), mode)

    def test_clean_output_settles_the_question_with_nothing_heard(self):
        path = os.path.join(self.ev, "revops-feedback-themes", "feedback_themes_summary.json")
        data = json.loads(read(path))
        data["findings"] = []
        write(path, json.dumps(data))
        found = {os.path.basename(f["path"])[:-3] for f in self._report()["findings"]}
        self.assertFalse(found & set(FT_MODES))
        reg = run_audit.load_json(se.DEFAULT_REGISTRY, "registry")
        ans, _ = se.answers_from_evidence(KIT.q, se.collect(reg, self.ev))
        self.assertIn("SUP-Q11", ans)
        self.assertEqual(ans["SUP-Q11"]["heard"], [])


def _snapshot(root):
    out = []
    for name in ("revops-billing-collections", "revops-onboarding-support"):
        d, _ = se.resolve_skill_dir(root, {"name": name, "entrypoint": "scripts/%s.py" % name[len("revops-"):].replace("-", "_")})
        for base, dirs, files in os.walk(d):
            out += [os.path.relpath(os.path.join(base, f), d) for f in files]
    return sorted(out)


if __name__ == "__main__":
    unittest.main()
