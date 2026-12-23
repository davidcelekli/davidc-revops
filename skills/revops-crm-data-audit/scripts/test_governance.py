#!/usr/bin/env python3
"""CRM governance checks from optional metadata (RevOps wiki, 2026-12): field descriptions, duplicate-meaning
fields, catch-all picklist values, fields not used lately, automation changes and failures, automations owned by
departed users, parent signals with no parent link, and stage requirements. Each needs its own file or column;
without them every output is byte-identical to before. Run: python3 -m unittest -q"""

import csv
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_audit as m  # noqa: E402
from test_data_audit import STAGES, opp, rows, run, flagged  # noqa: E402


def cfg(**kw):
    c = m.load_config(None)
    c.update(kw)
    return c


def details(audit, check):
    return {str(i["record_id"]): i["detail"] for i in audit.issues if i["check"] == check}


# ---------- byte-identical without the new inputs ----------

def write(path, header, body):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(body)


def fixture(d):
    """Existing inputs only, with content the new checks would react to if they weren't gated: labels that
    look alike (Segment, Legacy Segment), a picklist offering Other, stages with no required fields, a status-
    like stage name (On hold), and accounts that share a domain."""
    write(os.path.join(d, "opps.csv"),
          ["opportunity_id", "account_id", "owner", "stage", "amount", "close_date", "created_date",
           "last_activity_date", "next_step", "lead_source", "push_count"],
          [["O1", "A1", "U1", "Discovery", "1000", "2026-12-20", "2026-10-01", "2026-11-25", "call", "Inbound", "0"],
           ["O2", "A2", "U2", "On hold", "5000", "2026-11-01", "2026-06-01", "2026-08-01", "", "Other", "4"],
           ["O3", "A3", "U1", "Proposal", "", "2026-12-15", "2026-09-01", "2026-11-28", "", "other", "0"],
           ["O4", "A1", "U9", "Demo", "2000", "2027-01-10", "2026-11-01", "2026-11-20", "demo", "Partner", "1"],
           ["O5", "A4", "U1", "Closed Won", "7000", "2026-10-15", "2026-07-01", "2026-10-15", "", "Event", "0"]])
    write(os.path.join(d, "accounts.csv"),
          ["account_id", "account_name", "website", "parent_id", "owner", "country"],
          [["A1", "Corfen", "corfen.example", "", "U1", "US"], ["A2", "Corfen GmbH", "corfen.example", "", "U2", "DE"],
           ["A3", "Belmar", "belmar.example", "", "U1", "US"], ["A4", "Belmar Labs", "belmar.example", "A3", "U1", "US"]])
    write(os.path.join(d, "fields.csv"),
          ["object", "field", "label", "type", "required", "created_date", "picklist_values", "owner",
           "source_system", "used_in_reports"],
          [["Opportunity", "lead_source", "Lead Source", "picklist", "false", "2022-01-01",
            "Inbound;Partner;Event;Other", "Marketing Ops", "CRM", "3"],
           ["Account", "segment", "Segment", "picklist", "false", "2022-01-01", "SMB;MM;ENT", "RevOps", "CRM", "1"],
           ["Account", "legacy_segment", "Legacy Segment", "picklist", "false", "2021-01-01", "Startups;MM", "", "", "0"]])
    write(os.path.join(d, "users.csv"), ["user_id", "name", "active"],
          [["U1", "Ari", "true"], ["U2", "Bex", "false"]])
    write(os.path.join(d, "stages.csv"), ["stage", "order", "probability", "is_closed", "is_won", "required_fields"],
          [["Discovery", "1", "10", "false", "false", ""], ["Demo", "2", "20", "false", "false", ""],
           ["On hold", "3", "20", "false", "false", ""], ["Proposal", "4", "50", "false", "false", "amount"],
           ["Closed Won", "5", "100", "true", "true", ""], ["Closed Lost", "6", "0", "true", "false", ""]])


# sha256 of each output file from the audit as it was before the governance checks (2026-12-11), on fixture()
PINNED = {
    "archive_proposals.csv": "8778995bed6e3978d5c2ce9fc00eb270e50b97ffd642a0eda19f77fb226fdb37",
    # re-pinned 2026-12-11: won_cycle_multiple / won_stage_percentile config and the won_deal_age basis; again
    # for consistency check D3 (the basis now says "over every won deal in the file, no window"; wording only:
    # with the old basis string the new output hashes to the previous pin 16a20660...)
    # re-pinned 2026-12-22: the placeholder_date check runs on deals, so the summary lists it and its
    # settings, and "Checks run" reads 12 of 14 (81%) for deals; no finding or figure changed.
    "audit_summary.json": "23fef10f6160e0e3839cc95196f38ed8cfe4c099ad465359cb2d270a89927535",
    "data_dictionary_draft.csv": "e5f7fbaaa8aa58bdf3de6a44756b5c43444fa24622a20db4268fe3b9ac046753",
    "fix_plan.csv": "0ec269363591696f18d73edcdbdd0c3ac65be561d9f8486f8844f80058ed3d9b",
    "issues.csv": "2ef5443ba77470e2ba9f3c4c7e4fbabf48811f9f52a20a5cbd5d10589384129c",
    "merge_proposals.csv": "07b68bfaba67286359497eedfa3c1823bd6aec7d12d96a6443123334ce379def",
    "merge_rollback.csv": "72cd7c9d3f339feab72aa1a6a9f0d203ceb5c0367e5418b1ff0ac7247461e3a8",
    "prevention_rules.md": "02d8e619a7fde8006af7f246c8c86e050b74511a7577282076b6c2b4ca50e6fd",
    # re-pinned 2026-12-16: one added sentence over the Stages table saying which open deals it counts (nothing else
    # changed; the report before it hashes to 959a26eb...). Again the same day, with the summary above: no dollar sign
    # when no currency is stated, one sentence and a "currency" key saying so, and a stale reason that names only what
    # was found (every figure is the same).
    # re-pinned 2026-12-22: the placeholder_date check runs on deals, so the summary lists it and its
    # settings, and "Checks run" reads 12 of 14 (81%) for deals; no finding or figure changed.
    "report.md": "66ea1ee6ccd4084115c479d80733dded845252e3dd79d3e343388ed4ee6c2ea7",
}


def run_cli(d, out, *extra):
    argv = ["--opportunities", os.path.join(d, "opps.csv"), "--accounts", os.path.join(d, "accounts.csv"),
            "--fields", os.path.join(d, "fields.csv"), "--users", os.path.join(d, "users.csv"),
            "--stages", os.path.join(d, "stages.csv"), "--as-of", "2026-11-30", "--out", out, *extra]
    with redirect_stdout(io.StringIO()) as buf:
        code = m.main(argv)
    return code, buf.getvalue()


def digests(out):
    res = {}
    for name in sorted(os.listdir(out)):
        with open(os.path.join(out, name), "rb") as fh:
            res[name] = hashlib.sha256(fh.read()).hexdigest()
    return res


class WithoutNewInputsNothingChanges(unittest.TestCase):
    def test_outputs_match_the_pinned_pre_change_run(self):
        with tempfile.TemporaryDirectory() as d:
            fixture(d)
            out = os.path.join(d, "out")
            code, _ = run_cli(d, out)
            self.assertEqual(code, 0)
            self.assertEqual(digests(out), PINNED)

    def test_no_governance_keys_in_summary_or_config(self):
        with tempfile.TemporaryDirectory() as d:
            fixture(d)
            out = os.path.join(d, "out")
            run_cli(d, out)
            with open(os.path.join(out, "audit_summary.json"), encoding="utf-8") as fh:
                s = json.load(fh)
            for k in ("automation_health", "field_governance", "stage_requirements"):
                self.assertNotIn(k, s)
            self.assertNotIn("automation_change_days", s["config"])
            for c in m.GOVERNANCE_CHECKS:
                self.assertNotIn(c, s["not_assessed"])


# ---------- 1. field metadata ----------

FIELDS = rows("field",
              {"object": "Opportunity", "field": "lead_source", "label": "Lead Source", "type": "picklist",
               "picklist_values": "Inbound;Partner;Other", "description": "First-touch channel", "last_used": "2026-11-20",
               "created_date": "2022-01-01"},
              {"object": "Opportunity", "field": "competitor", "label": "Competitor", "type": "text",
               "description": "", "last_used": "2026-11-01", "created_date": "2022-01-01"},
              {"object": "Opportunity", "field": "competitor_2", "label": "Competitor 2", "type": "text",
               "description": "Second competitor", "last_used": "2026-10-01", "created_date": "2022-01-01"},
              {"object": "Account", "field": "segment", "label": "Segment", "type": "picklist",
               "picklist_values": "SMB;MM;ENT", "description": "Size band from the ultimate parent",
               "last_used": "2026-11-28", "created_date": "2022-01-01"},
              {"object": "Account", "field": "legacy_segment", "label": "Legacy Segment", "type": "picklist",
               "picklist_values": "Startups;MM", "description": "Old size band", "last_used": "2024-06-01",
               "created_date": "2021-01-01"},
              {"object": "Account", "field": "billing_country", "label": "Billing Country", "type": "text",
               "description": "Country of the billing address", "last_used": "2026-11-29", "created_date": "2022-01-01"},
              {"object": "Account", "field": "shipping_country", "label": "Shipping Country", "type": "text",
               "description": "Country of the shipping address", "last_used": "2026-11-29",
               "created_date": "2022-01-01"},
              {"object": "Account", "field": "tier", "label": "Tier", "type": "picklist",
               "picklist_values": "Gold;Silver;Other Partner", "description": "Partner tier", "last_used": "2026-11-29",
               "created_date": "2022-01-01"},
              {"object": "Account", "field": "renewal_flag", "label": "Renewal Flag", "type": "checkbox",
               "description": "Set by the renewal flow", "last_used": "", "created_date": "2026-10-01"})


class FieldMetadata(unittest.TestCase):
    def test_field_with_no_description_is_flagged(self):
        a = run([opp(1)], field=FIELDS)
        self.assertEqual(flagged(a, "undocumented_field"), ["opportunity.competitor"])

    def test_no_description_column_means_not_assessed_not_flagged(self):
        meta = rows("field", {"object": "Opportunity", "field": "competitor", "label": "Competitor", "type": "text"})
        a = run([opp(1)], field=meta)
        self.assertEqual(flagged(a, "undocumented_field"), [])
        self.assertNotIn("undocumented_field", a.not_assessed)

    def test_field_not_used_for_a_year_is_unused(self):
        a = run([opp(1)], field=FIELDS)
        d = details(a, "unused_field")
        self.assertIn("account.legacy_segment", d)
        self.assertIn("last used 2024-06-01", d["account.legacy_segment"])
        self.assertNotIn("account.segment", d)
        self.assertNotIn("account.renewal_flag", d)    # created in the last 183 days: skipped

    def test_duplicate_meaning_fields(self):
        a = run([opp(1)], field=FIELDS)
        self.assertEqual(flagged(a, "duplicate_meaning_field"),
                         ["account.legacy_segment", "account.segment", "opportunity.competitor",
                          "opportunity.competitor_2"])

    def test_numbered_siblings_are_not_copies(self):
        meta = rows("field", {"object": "Account", "field": "address_line_1", "label": "Address Line 1", "description": "x"},
                    {"object": "Account", "field": "address_line_2", "label": "Address Line 2", "description": "y"})
        a = run([opp(1)], field=meta)
        self.assertEqual(flagged(a, "duplicate_meaning_field"), [])

    def test_catch_all_picklist_value(self):
        a = run([opp(1)], field=FIELDS)
        self.assertEqual(flagged(a, "catch_all_picklist"), ["opportunity.lead_source"])   # "Other Partner" isn't one

    def test_labels_alone_do_not_trigger_the_new_field_checks(self):
        meta = rows("field", {"object": "Account", "field": "segment", "label": "Segment", "picklist_values": "A;Other"},
                    {"object": "Account", "field": "legacy_segment", "label": "Legacy Segment"})
        a = run([opp(1)], field=meta)
        self.assertEqual(flagged(a, "duplicate_meaning_field"), [])
        self.assertEqual(flagged(a, "catch_all_picklist"), [])

    def test_config_switch_runs_them_on_labels(self):
        meta = rows("field", {"object": "Account", "field": "segment", "label": "Segment", "picklist_values": "A;Other"},
                    {"object": "Account", "field": "legacy_segment", "label": "Legacy Segment"})
        a = run([opp(1)], cfg(field_governance=True), field=meta)
        self.assertEqual(flagged(a, "duplicate_meaning_field"), ["account.legacy_segment", "account.segment"])
        self.assertEqual(flagged(a, "catch_all_picklist"), ["account.segment"])


# ---------- 2. validation rules, automations, run log ----------

USERS = rows("user", {"user_id": "U1", "name": "Ari", "active": "true"},
             {"user_id": "U2", "name": "Bex", "active": "false"},
             {"user_id": "INT", "name": "Integration User", "active": "true"})
AUTOS = rows("automation",
             {"name": "Renewal on close", "object": "Opportunity", "type": "flow", "active": "true",
              "last_modified": "2026-11-10", "modified_by": "U1", "tested": "false", "change_record": ""},
             {"name": "Route leads", "object": "Lead", "type": "flow", "active": "true",
              "last_modified": "2026-11-12", "modified_by": "U1", "tested": "true", "change_record": ""},
             {"name": "OPP-001 close date", "object": "Opportunity", "type": "validation rule", "active": "true",
              "last_modified": "2026-10-20", "modified_by": "INT", "tested": "", "change_record": "CHG-12"},
             {"name": "Old sync", "object": "Account", "type": "workflow", "active": "true",
              "last_modified": "2026-03-01", "modified_by": "U2", "tested": "", "change_record": ""},
             {"name": "Retired rule", "object": "Contact", "type": "validation rule", "active": "false",
              "last_modified": "2026-11-20", "modified_by": "U9", "tested": "", "change_record": ""})


def runs_log(*items):
    return rows("automation_run", *[{"automation": a, "run_at": t, "status": s} for a, t, s in items])


RUNS = runs_log(("Renewal on close", "2026-11-28 10:00", "Error"), ("Renewal on close", "2026-11-27", "Success"),
                ("Renewal on close", "2026-11-26", "Skipped"), ("Renewal on close", "2026-11-25", "Failed"),
                ("Route leads", "2026-11-29", "Success"), ("Route leads", "2026-11-01", "Error"),
                ("OPP-001 close date", "2026-08-01", "Success"), ("Route leads", "2026-08-15", "Success"))


class Automations(unittest.TestCase):
    def test_recent_change_without_record_or_test(self):
        a = run([opp(1)], automation=AUTOS, user=USERS)
        self.assertEqual(flagged(a, "untested_automation_change"), ["Renewal on close", "Retired rule"])
        sev = {i["record_id"]: i["severity"] for i in a.issues if i["check"] == "untested_automation_change"}
        self.assertEqual(sev, {"Renewal on close": "medium", "Retired rule": "low"})   # inactive: low

    def test_departed_or_unknown_owner(self):
        a = run([opp(1)], automation=AUTOS, user=USERS)
        d = details(a, "automation_departed_owner")
        self.assertEqual(sorted(d), ["Old sync", "Retired rule"])
        self.assertIn("inactive", d["Old sync"])
        self.assertIn("isn't in the user list", d["Retired rule"])

    def test_owner_column_wins_over_modified_by(self):
        autos = rows("automation", {"name": "X", "active": "true", "owner": "U1", "modified_by": "U2",
                                    "last_modified": "2026-01-01", "change_record": "C1"})
        a = run([opp(1)], automation=autos, user=USERS)
        self.assertEqual(flagged(a, "automation_departed_owner"), [])

    def test_departed_owner_needs_a_user_list(self):
        a = run([opp(1)], automation=AUTOS)
        self.assertIn("automation_departed_owner", a.not_assessed)

    def test_failure_rate_leaves_out_runs_stopped_on_purpose(self):
        a = run([opp(1)], automation=AUTOS, automation_run=RUNS)
        h = a.automation_health
        per = {r["automation"]: r for r in h["automations"]}
        self.assertEqual((per["Renewal on close"]["runs_7d"], per["Renewal on close"]["errors_7d"]), (3, 2))
        self.assertAlmostEqual(per["Renewal on close"]["failure_rate_7d"], 2 / 3, places=3)
        self.assertEqual((h["runs_7d"], h["errors_7d"]), (4, 2))
        self.assertEqual(h["skipped_7d"], 1)

    def test_errors_in_last_7_days_and_idle_automations(self):
        a = run([opp(1)], automation=AUTOS, automation_run=RUNS)
        d = details(a, "automation_failure")
        self.assertIn("Renewal on close", d)            # 2 errors this week
        self.assertNotIn("Route leads", d)               # its error is older than 7 days
        self.assertIn("Old sync", d)                     # active, no run in the 90-day log
        self.assertIn("idle", d["Old sync"])
        self.assertNotIn("Retired rule", d)              # switched off: not idle
        self.assertIn("OPP-001 close date", d)           # last run 2026-08-01: idle over 90 days

    def test_idle_needs_a_log_covering_90_days(self):
        short = runs_log(("Renewal on close", "2026-11-28", "Success"))
        a = run([opp(1)], automation=AUTOS, automation_run=short)
        self.assertNotIn("Old sync", details(a, "automation_failure"))
        self.assertTrue(any("idle" in n.lower() for n in a.notes))

    def test_run_log_alone_gives_a_failure_rate(self):
        a = run([opp(1)], automation_run=RUNS)
        self.assertIn("Renewal on close", flagged(a, "automation_failure"))
        self.assertIn("untested_automation_change", a.not_assessed)


# ---------- 3. account hierarchy: parent signals ----------

class ParentSignals(unittest.TestCase):
    ACCS = rows("account",
                {"account_id": "A1", "account_name": "Corfen Group", "owner": "U1"},
                {"account_id": "A2", "account_name": "Corfen Retail", "parent_name": "Corfen Group", "owner": "U1"},
                {"account_id": "A3", "account_name": "Corfen Labs", "parent_name": "Corfen Group", "parent_id": "A1"},
                {"account_id": "A4", "account_name": "Belmar", "parent_name": "Belmar"},
                {"account_id": "A5", "account_name": "Quill Ltd", "parent_name": "Unlisted Holdings"})

    def test_named_parent_with_no_link(self):
        a = run([opp(1)], account=self.ACCS)
        d = details(a, "account_hierarchy")
        self.assertIn("A2", d)
        self.assertIn("A1", d["A2"])
        self.assertNotIn("A3", d)          # linked
        self.assertNotIn("A4", d)          # names itself
        self.assertIn("A5", d)             # names a parent that isn't in the export
        sev = {i["record_id"]: i["severity"] for i in a.issues if i["check"] == "account_hierarchy"}
        self.assertEqual((sev["A2"], sev["A5"]), ("medium", "low"))


# ---------- 4. stage design ----------

REQS = rows("stage_req",
            {"stage": "Discovery", "required_fields": "", "exit_criteria": "Pain and owner confirmed by the buyer"},
            {"stage": "Qualification", "required_fields": "amount", "exit_criteria": "", "control": "hard block"},
            {"stage": "Proposal", "required_fields": "economic_buyer", "exit_criteria": "", "control": "shown only"},
            {"stage": "Negotiation", "required_fields": "", "exit_criteria": ""})


class StageRequirements(unittest.TestCase):
    def test_stage_with_no_requirement_or_exit_criteria(self):
        a = run([opp(1)], stage=STAGES, stage_req=REQS)
        d = details(a, "stage_requirements")
        self.assertIn("Negotiation", d)
        self.assertIn("no required fields or exit criteria", d["Negotiation"])
        self.assertNotIn("Discovery", d)     # exit criteria written
        self.assertNotIn("Qualification", d)

    def test_requirement_listed_but_not_enforced(self):
        a = run([opp(1)], stage=STAGES, stage_req=REQS)
        self.assertIn("not enforced", details(a, "stage_requirements")["Proposal"])

    def test_requirements_file_fields_are_checked_on_deals(self):
        a = run([opp(1, stage="Proposal", economic_buyer=""), opp(2, stage="Proposal", economic_buyer="Dara")],
                stage=STAGES, stage_req=REQS)
        self.assertEqual(flagged(a, "required_field_blank"), ["O1"])

    def test_status_and_activity_stage_names(self):
        st = STAGES + rows("stage", {"stage": "On hold", "order": 7, "probability": 20, "is_closed": "false"},
                           {"stage": "Demo", "order": 8, "probability": 20, "is_closed": "false"},
                           {"stage": "Demo scheduled", "order": 9, "probability": 20, "is_closed": "false"})
        a = run([opp(1)], stage=st, stage_req=REQS)
        d = details(a, "stage_requirements")
        self.assertIn("status", d["On hold"])
        self.assertIn("seller activity", d["Demo"])
        activity = [i for i in a.issues if i["check"] == "stage_requirements" and "seller activity" in i["detail"]]
        self.assertEqual([i["record_id"] for i in activity], ["Demo"])   # Demo scheduled: the stage design check
        self.assertIn("Demo scheduled", flagged(a, "stage_design"))

    def test_nothing_without_the_file(self):
        st = STAGES + rows("stage", {"stage": "On hold", "order": 7, "probability": 20, "is_closed": "false"})
        a = run([opp(1)], stage=st)
        self.assertEqual(flagged(a, "stage_requirements"), [])
        self.assertNotIn("stage_requirements", a.not_assessed)

    def test_config_switch_checks_names_without_the_file(self):
        st = STAGES + rows("stage", {"stage": "On hold", "order": 7, "probability": 20, "is_closed": "false"})
        a = run([opp(1)], cfg(stage_governance=True), stage=st)
        self.assertEqual(flagged(a, "stage_requirements"), ["On hold"])


# ---------- the command line and the report ----------

class CommandLine(unittest.TestCase):
    def test_new_inputs_reach_the_report_and_summary(self):
        with tempfile.TemporaryDirectory() as d:
            fixture(d)
            write(os.path.join(d, "autos.csv"), ["name", "object", "active", "last_modified", "modified_by", "tested",
                                                 "change_record"],
                  [["Renewal on close", "Opportunity", "true", "2026-11-10", "U2", "false", ""]])
            write(os.path.join(d, "runs.csv"), ["automation", "run_at", "status"],
                  [["Renewal on close", "2026-11-28", "Error"], ["Renewal on close", "2026-11-27", "Success"]])
            write(os.path.join(d, "reqs.csv"), ["stage", "required_fields", "exit_criteria"],
                  [["Discovery", "", "Pain confirmed"], ["Proposal", "amount", ""]])
            out = os.path.join(d, "out")
            code, _ = run_cli(d, out, "--automations", os.path.join(d, "autos.csv"), "--automation-runs",
                              os.path.join(d, "runs.csv"), "--stage-requirements", os.path.join(d, "reqs.csv"))
            self.assertEqual(code, 0)
            with open(os.path.join(out, "report.md"), encoding="utf-8") as fh:
                rep = fh.read()
            self.assertIn("## CRM governance", rep)
            self.assertIn("Automation failure rate", rep)
            self.assertIn("| Automations |", rep)
            with open(os.path.join(out, "audit_summary.json"), encoding="utf-8") as fh:
                s = json.load(fh)
            self.assertEqual(s["automation_health"]["errors_7d"], 1)
            self.assertIn("untested_automation_change", s["issue_counts"])
            self.assertIn("automation_departed_owner", s["issue_counts"])
            self.assertIn("stage_requirements", s["issue_counts"])
            with open(os.path.join(out, "prevention_rules.md"), encoding="utf-8") as fh:
                self.assertIn("change record", fh.read())


class SampleData(unittest.TestCase):
    """sample-data/crm_*governance*, crm_automations*, crm_stage_requirements.csv (tools/make_audit_data.py):
    every planted problem is found and no decoy is."""
    SD = os.path.join(HERE, "..", "..", "..", "sample-data")

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        out = os.path.join(cls.tmp.name, "out")
        f = lambda n: os.path.join(cls.SD, n)   # noqa: E731
        with redirect_stdout(io.StringIO()):
            code = m.main(["--opportunities", f("crm_opportunities.csv"), "--accounts", f("crm_accounts_governance.csv"),
                           "--contacts", f("crm_contacts.csv"), "--fields", f("crm_fields_governance.csv"),
                           "--users", f("crm_users.csv"), "--stages", f("crm_stages.csv"),
                           "--contact-roles", f("crm_contact_roles.csv"), "--automations", f("crm_automations.csv"),
                           "--automation-runs", f("crm_automation_runs.csv"),
                           "--stage-requirements", f("crm_stage_requirements.csv"), "--as-of", "2026-11-30",
                           "--out", out])
        assert code == 0
        with open(os.path.join(out, "issues.csv"), newline="", encoding="utf-8") as fh:
            cls.issues = list(csv.DictReader(fh))
        with open(os.path.join(out, "audit_summary.json"), encoding="utf-8") as fh:
            cls.summary = json.load(fh)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def ids(self, check, word=""):
        return sorted({i["record_id"] for i in self.issues if i["check"] == check and word in i["detail"]})

    def test_fields(self):
        self.assertEqual(self.ids("undocumented_field"), ["opportunity.economic_buyer", "opportunity.forecast_category",
                                                          "opportunity.partner_region"])
        self.assertEqual(self.ids("duplicate_meaning_field"), ["account.legacy_segment", "account.segment",
                                                               "opportunity.competitor", "opportunity.competitor_2"])
        self.assertEqual(self.ids("catch_all_picklist"), ["opportunity.lead_source"])     # not "Other Partner"
        self.assertEqual(self.ids("unused_field", "last used"), ["opportunity.type"])       # not title (319 days)

    def test_parent_signals(self):
        self.assertEqual(self.ids("account_hierarchy", "no parent link"), ["A0070", "A0071"])     # not A0127, A0005

    def test_automations(self):
        self.assertEqual(self.ids("untested_automation_change"),
                         ["Old stage alert", "Renewal opportunity on close", "Route web leads"])   # not Legacy sync
        self.assertEqual(self.ids("automation_departed_owner"),
                         ["Account enrichment", "Legacy territory sync", "Old stage alert"])
        self.assertEqual(self.ids("automation_failure", "failed"), ["Renewal opportunity on close"])  # not Push counter
        self.assertEqual(self.ids("automation_failure", "idle"), ["Account enrichment", "Legacy territory sync"])
        h = self.summary["automation_health"]
        self.assertEqual((h["errors_7d"], h["runs_7d"]), (4, 11))   # validation blocks and skips left out

    def test_stages(self):
        self.assertEqual(self.ids("stage_requirements", "no required fields"),
                         ["Demo", "Negotiation", "On hold", "Technical Evaluation"])
        self.assertEqual(self.ids("stage_requirements", "not enforced"), ["Business Case"])
        self.assertEqual(self.ids("stage_requirements", "status"), ["On hold"])            # not Awaiting Signature
        self.assertEqual(self.ids("stage_requirements", "seller activity"), ["Demo"])      # not Proposal Sent


class Templates(unittest.TestCase):
    def test_governance_templates_have_headers_the_script_recognises(self):
        T = os.path.join(HERE, "..", "templates")
        expect = {"automations.csv": ("automation", {"name", "object", "active", "last_modified", "modified_by", "owner",
                                                     "tested", "change_record"}),
                  "automation_runs.csv": ("automation_run", {"automation", "run_at", "status"}),
                  "stage_requirements.csv": ("stage_req", {"stage", "required_fields", "exit_criteria", "control"}),
                  "fields.csv": ("field", {"definition", "last_used"}),
                  "accounts.csv": ("account", {"parent_name", "parent_id"})}
        for name, (kind, need) in expect.items():
            with open(os.path.join(T, name), newline="", encoding="utf-8") as fh:
                lines = fh.read().splitlines()
            self.assertEqual(len(lines), 1, f"{name} should be header-only")
            head = next(csv.reader(lines))
            found = m.columns([m.map_row({m.norm_header(h): "x" for h in head}, kind)], kind)
            self.assertTrue(need <= found, f"{name}: {need - found}")


if __name__ == "__main__":
    unittest.main()
