#!/usr/bin/env python3
"""Tests for reading Windows-1252 exports, the merge rollback round trip, finding fingerprints and the
decisions file, merge evidence, and formula-safe CSVs (2026-12-09). Run: python3 -m unittest -q"""

import atexit
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_audit as da  # noqa: E402

SCRIPT = os.path.join(HERE, "data_audit.py")
SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data")
TEMPLATES = os.path.join(HERE, "..", "templates")
SAMPLE_FILES = {"opportunities": "opportunity", "accounts": "account", "contacts": "contact", "fields": "field",
                "users": "user", "stages": "stage", "contact-roles": "role"}


def sample_args():
    return [a for flag in SAMPLE_FILES for a in ("--" + flag, os.path.join(SAMPLE, f"crm_{flag.replace('-', '_')}.csv"))]


def cli(args, out=None):
    if out is None:
        d = tempfile.mkdtemp()
        atexit.register(shutil.rmtree, d, ignore_errors=True)
        out = os.path.join(d, "out")
    p = subprocess.run([sys.executable, SCRIPT, *args, "--as-of", "2026-11-30", "--out", out],
                       capture_output=True, text=True)
    return p, out


def table(out, name):
    with open(os.path.join(out, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def text(out, name):
    with open(os.path.join(out, name), encoding="utf-8") as fh:
        return fh.read()


def write_csv(d, name, head, data, encoding="utf-8"):
    p = os.path.join(d, name)
    with open(p, "w", newline="", encoding=encoding) as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(data)
    return p


OPP_HEAD = ["opportunity_id", "opportunity_name", "account_id", "owner", "stage", "amount", "close_date"]


# ---------- 1. encoding ----------

class Encoding(unittest.TestCase):
    def test_windows_1252_export_is_read_and_reported(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = write_csv(d, "opps.csv", OPP_HEAD, [["O1", "Café Inés - New", "A1", "U1", "Discovery", "1000",
                                                  "2026-12-20"]], encoding="cp1252")
        a = write_csv(d, "accts.csv", ["account_id", "account_name"], [["A1", "Señor Müller GmbH"]])
        p, out = cli(["--opportunities", o, "--accounts", a])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        report = text(out, "report.md")
        self.assertIn("opps.csv: 1 of 2 lines were read as Windows-1252", report)
        self.assertNotIn("accts.csv was read as Windows-1252", report)
        notes = json.loads(text(out, "audit_summary.json"))["notes"]
        self.assertTrue(any("opps.csv: 1 of 2 lines were read as Windows-1252" in n for n in notes))
        rb = da.read_table(o, "opportunity")
        self.assertEqual(rb[0]["name"], "Café Inés - New")

    def test_text_that_is_neither_encoding_gives_a_clear_error(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        p = os.path.join(d, "opps.csv")
        with open(p, "wb") as fh:
            fh.write(b"opportunity_id,stage\nO1,Disc\x81overy\n")   # 0x81: not UTF-8, undefined in cp1252
        r, _ = cli(["--opportunities", p])
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("opps.csv", json.loads(r.stdout)["error"])


# ---------- 2. merge rollback round trip ----------

REF = {"account_id", "parent_id", "opportunity_id", "contact_id"}


def load(paths):
    """{kind: [raw row]} as the audit reads them (normalised headers), from the files on disk."""
    out = {}
    for kind, p in paths.items():
        out[kind] = [dict(r["_raw"]) for r in da.read_table(p, kind)]
    return out


def ref_columns(kind, row):
    """Raw headers in this row that point at another record (account, parent, deal, contact)."""
    names = {n: canon for canon, ns in da.ALIASES[kind].items() if canon in REF for n in ns}
    own = set(da.ALIASES[kind].get("id", []))
    return [h for h in row if h in names and h not in own]


def snapshot(state):
    recs = {}
    for kind in ("opportunity", "account", "contact"):
        for r in state.get(kind, []):
            recs[(kind, da.map_row(r, kind).get("id"))] = dict(r)
    roles = Counter(tuple(sorted(r.items())) for r in state.get("role", []))
    return recs, roles


def apply_merges(state, proposals):
    """What a CRM merge does: the survivor keeps its values and takes blanks from the merged records; merged
    records are deleted; everything that pointed at a merged record points at the survivor."""
    kind_of = {"account": "account", "contact": "contact", "opportunity": "opportunity"}
    for g in proposals:
        if g["verdict"] != "merge":
            continue
        kind = kind_of[g["object"]]
        merged = g["merge_ids"].split("; ")
        rows = state[kind]
        surv = [r for r in rows if da.map_row(r, kind).get("id") == g["survivor_id"]][0]
        for r in [r for r in rows if da.map_row(r, kind).get("id") in merged]:
            for k, v in r.items():
                if not surv.get(k):
                    surv[k] = v
        state[kind] = [r for r in rows if da.map_row(r, kind).get("id") not in merged]
        for k2, rows2 in state.items():
            if k2 not in ("opportunity", "account", "contact", "role"):
                continue
            for r in rows2:
                for h in ref_columns(k2, r):
                    if r[h] in merged:
                        r[h] = g["survivor_id"]


def apply_rollback(state, rollback, survivor_of, current):
    """Recreate every survivor and merged record from the rollback file and put back each moved link. A
    linked row's field is the export's own header; a moved contact role now points at the group's survivor."""
    recs = {}
    for r in rollback:
        if r["role"] in ("survivor", "merged"):
            recs.setdefault((r["object"], r["record_id"]), {})[da.norm_header(r["field"])] = r["original_value"]
    for (kind, rid), vals in recs.items():
        rows = state[kind]
        rows[:] = [x for x in rows if da.map_row(x, kind).get("id") != rid]
        rows.append(vals)
    for r in rollback:
        if r["role"] != "linked":
            continue
        surv = survivor_of[r["group_id"]]
        if r["object"] == "contact_role":
            # IDs in the row's key are pre-merge values; another group may have moved them to its survivor
            def same(now, then):
                return now in (then, current.get(then))
            field = da.norm_header(r["field"])
            other = "contact_id" if da.canonical("role", field) == "opportunity_id" else "opportunity_id"
            key = {da.norm_header(k): v for k, v in json.loads(r["linked_key"]).items()}
            hit = [x for x in state["role"] if same(da.map_row(x, "role").get(other), r["record_id"])
                   and x.get(field) == surv and all(same(x.get(k), v) for k, v in key.items())]
            hit[0][field] = r["original_value"]
        else:
            hit = [x for x in state[r["object"]] if da.map_row(x, r["object"]).get("id") == r["record_id"]]
            field = da.norm_header(r["field"])
            assert hit and field in hit[0], (r["object"], r["record_id"], r["field"])
            hit[0][field] = r["original_value"]


class RollbackRoundTrip(unittest.TestCase):
    def round_trip(self, paths, extra=()):
        args = [a for k, p in paths.items() for a in ("--" + {"opportunity": "opportunities", "account": "accounts",
                                                               "contact": "contacts", "role": "contact-roles"}[k], p)]
        p, out = cli([*args, *extra])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        proposals, rollback = table(out, "merge_proposals.csv"), table(out, "merge_rollback.csv")
        heads = {}
        for k, p in paths.items():
            with open(p, newline="", encoding="utf-8") as fh:
                heads[{"role": "contact_role"}.get(k, k)] = next(csv.reader(fh))
        for r in rollback:   # the export's own headers, so the rollback applies to the export
            self.assertIn(r["field"], heads[r["object"]], r)
            if r["linked_key"]:
                self.assertTrue(set(json.loads(r["linked_key"])) <= set(heads[r["object"]]), r)
        before = load(paths)
        state = load(paths)
        apply_merges(state, proposals)
        self.assertNotEqual(snapshot(state), snapshot(before), "the merges changed nothing")
        apply_rollback(state, rollback, {g["group_id"]: g["survivor_id"] for g in proposals},
                       {i: g["survivor_id"] for g in proposals if g["verdict"] == "merge" for i in g["merge_ids"].split("; ")})
        got, want = snapshot(state), snapshot(before)
        # emails and phone numbers are masked in the rollback file by design: restore those from the export
        # emails and phones are masked by design; the masked column names every such cell
        for r in rollback:
            if r["masked"] == "yes":
                key, f = (r["object"], r["record_id"]), da.norm_header(r["field"])
                self.assertNotEqual(want[0][key][f], r["original_value"])
                got[0][key][f] = want[0][key][f]
        self.assertEqual(set(got[0]), set(want[0]), "records missing or extra after rollback")
        bad = [k for k in want[0] if got[0][k] != want[0][k]]
        self.assertEqual(bad, [], "records that don't round-trip")
        self.assertEqual(got[1], want[1], "contact roles don't round-trip")
        return proposals

    def no_record_in_two_groups(self, proposals):
        seen = Counter((g["object"], i) for g in proposals for i in [g["survivor_id"], *g["merge_ids"].split("; ")])
        self.assertEqual([k for k, n in seen.items() if n > 1], [])

    @unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
    def test_sample_export_round_trips(self):
        paths = {"opportunity": os.path.join(SAMPLE, "crm_opportunities.csv"),
                 "account": os.path.join(SAMPLE, "crm_accounts.csv"),
                 "contact": os.path.join(SAMPLE, "crm_contacts.csv"),
                 "role": os.path.join(SAMPLE, "crm_contact_roles.csv")}
        proposals = self.round_trip(paths)
        self.assertGreaterEqual(sum(g["verdict"] == "merge" for g in proposals), 3)
        self.no_record_in_two_groups(proposals)

    def test_salesforce_headers_round_trip(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        paths = {
            "account": write_csv(d, "a.csv", ["Id", "Name", "Website", "ParentId", "BillingCountry"],
                                 [["A1", "Acme Inc", "acme.example", "", "US"], ["A2", "Acme", "www.acme.example", "", "US"],
                                  ["A3", "Child Co", "child.example", "A2", "US"]]),
            "opportunity": write_csv(d, "o.csv", ["Id", "Name", "AccountId", "StageName", "Amount", "CloseDate"],
                                     [["O1", "Deal 1", "A1", "Discovery", "1000", "2026-12-20"],
                                      ["O2", "Deal 2", "A2", "Discovery", "5000", "2027-02-20"],
                                      ["O3", "Deal 2 again", "A2", "Discovery", "5000", "2027-02-25"]]),
            "contact": write_csv(d, "c.csv", ["Id", "FirstName", "LastName", "Email", "AccountId"],
                                 [["K1", "Ann", "Lee", "ann@acme.example", "A2"], ["K2", "Ann", "Lee", "Ann@acme.example", "A1"]]),
            "role": write_csv(d, "r.csv", ["OpportunityId", "ContactId", "Role"],
                              [["O2", "K1", "Champion"], ["O3", "K1", "Economic Buyer"], ["O3", "K2", "User"]]),
        }
        proposals = self.round_trip(paths)
        self.assertEqual(sorted(g["object"] for g in proposals), ["account", "contact", "opportunity"])
        self.no_record_in_two_groups(proposals)

    def test_duplicate_ids_never_put_a_record_in_two_groups(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = write_csv(d, "o.csv", OPP_HEAD, [["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-20"],
                                             ["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-21"],
                                             ["O2", "y", "A1", "U1", "Discovery", "1000", "2026-12-22"]])
        a = write_csv(d, "a.csv", ["account_id", "account_name", "website", "country"],
                      [["A5", "Acme", "acme.example", "US"], ["A6", "Acme", "acme.example", "US"],
                       ["A5", "Bolt", "bolt.example", "US"], ["A7", "Bolt", "bolt.example", "US"]])
        p, out = cli(["--opportunities", o, "--accounts", a])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        proposals = table(out, "merge_proposals.csv")
        self.no_record_in_two_groups(proposals)
        for g in proposals:
            self.assertNotIn(g["survivor_id"], g["merge_ids"].split("; "), "a record merged into itself")


# ---------- 3. fingerprints and decisions ----------

@unittest.skipUnless(os.path.isdir(SAMPLE), "needs the repo's sample-data")
class Fingerprints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p, cls.out = cli(sample_args())
        assert p.returncode == 0, p.stderr
        cls.issues = table(cls.out, "issues.csv")
        cls.proposals = table(cls.out, "merge_proposals.csv")

    def test_fingerprint_is_the_last_new_column_and_unique_per_finding(self):
        with open(os.path.join(self.out, "issues.csv"), newline="", encoding="utf-8") as fh:
            head = next(csv.reader(fh))
        self.assertEqual(head, da.ISSUE_FIELDS + ["fingerprint"])
        fps = [i["fingerprint"] for i in self.issues]
        self.assertTrue(all(len(f) == 12 and f[0] == "f" for f in fps))
        groups = {g["fingerprint"] for g in self.proposals}
        singles = [f for f in fps if f not in groups]
        self.assertEqual(len(singles), len(set(singles)), "two different findings share a fingerprint")

    def test_group_rows_share_the_proposal_fingerprint(self):
        a001 = [g for g in self.proposals if g["group_id"] == "A001"][0]
        self.assertEqual(a001["fingerprint"], da.fingerprint("duplicate_account", "account", ["A0005", "A0121"]))
        rows = [i for i in self.issues if i["detail"].startswith("group A001:")]
        self.assertEqual({i["fingerprint"] for i in rows}, {a001["fingerprint"]})

    def test_fingerprints_are_stable_across_runs(self):
        _, out2 = cli(sample_args())
        self.assertEqual([i["fingerprint"] for i in table(out2, "issues.csv")], [i["fingerprint"] for i in self.issues])

    def test_members_change_the_fingerprint(self):
        self.assertNotEqual(da.fingerprint("duplicate_account", "account", ["A1", "A2"]),
                            da.fingerprint("duplicate_account", "account", ["A1", "A2", "A3"]))
        self.assertEqual(da.fingerprint("duplicate_account", "account", ["A2", "A1"]),
                         da.fingerprint("duplicate_account", "account", ["A1", "A2"]))

    def decide(self, rows):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        return write_csv(d, "decisions.csv", ["fingerprint", "verdict", "reason", "date"], rows)

    def test_decisions_move_findings_to_reviewed_earlier(self):
        a001 = [g for g in self.proposals if g["group_id"] == "A001"][0]["fingerprint"]
        stale = [i for i in self.issues if i["check"] == "stale_deal"][0]
        dec = self.decide([[a001, "keep_apart", "two real companies, checked with owner", "2026-12-01"],
                           [stale["fingerprint"], "accepted_exception", "long legal review", "2026-12-01"],
                           ["000000000000", "keep_apart", "no longer found", "2026-11-01"]])
        p, out = cli(sample_args() + ["--decisions", dec])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        props = table(out, "merge_proposals.csv")
        self.assertNotIn("A001", [g["group_id"] for g in props])
        self.assertIn("A002", [g["group_id"] for g in props])   # group IDs keep their numbers
        self.assertNotIn("A001", {r["group_id"] for r in table(out, "merge_rollback.csv")})
        issues = table(out, "issues.csv")
        self.assertNotIn(a001, {i["fingerprint"] for i in issues})
        self.assertNotIn(stale["fingerprint"], {i["fingerprint"] for i in issues})
        s = json.loads(text(out, "audit_summary.json"))
        before = Counter(i["check"] for i in self.issues)
        self.assertEqual(s["issue_counts"]["stale_deal"], before["stale_deal"] - 1)
        self.assertEqual(s["issue_counts"]["duplicate_account"], before["duplicate_account"] - 2)
        self.assertEqual(len(s["reviewed_earlier"]), 3)   # 2 group rows + 1 stale deal
        report = text(out, "report.md")
        self.assertIn("## Reviewed earlier", report)
        self.assertIn("long legal review", report)
        self.assertIn("000000000000", report)   # a decision that matched nothing is listed as no longer found

    def test_fixed_but_still_found_stays_counted(self):
        stale = [i for i in self.issues if i["check"] == "stale_deal"][0]
        p, out = cli(sample_args() + ["--decisions", self.decide([[stale["fingerprint"], "fixed", "", "2026-12-01"]])])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        self.assertIn(stale["fingerprint"], {i["fingerprint"] for i in table(out, "issues.csv")})
        self.assertIn("marked fixed", text(out, "report.md"))

    def test_bad_verdict_is_an_error(self):
        p, _ = cli(sample_args() + ["--decisions", self.decide([["abc", "ignore", "", ""]])])
        self.assertEqual(p.returncode, 1)
        self.assertIn("verdict", json.loads(p.stdout)["error"])

    def test_template(self):
        with open(os.path.join(TEMPLATES, "decisions.csv"), encoding="utf-8") as fh:
            self.assertEqual(fh.read().splitlines(), ["fingerprint,verdict,reason,date"])


class DecisionResurfaces(unittest.TestCase):
    def test_a_decision_survives_when_a_sibling_finding_goes(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = write_csv(d, "o.csv", OPP_HEAD, [["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-20"]])
        f = write_csv(d, "f.csv", ["object", "field", "required"], [["account", "industry", "true"],
                                                                     ["account", "segment", "true"]])
        head = ["account_id", "account_name", "website", "owner", "industry", "segment"]
        p, out = cli(["--opportunities", o, "--fields", f,
                      "--accounts", write_csv(d, "a.csv", head, [["A1", "Acme", "acme.example", "U1", "", ""]])])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        blank = [i for i in table(out, "issues.csv") if i["check"] == "required_field_blank" and i["record_id"] == "A1"]
        self.assertEqual(len({i["fingerprint"] for i in blank}), 2)
        seg = [i for i in blank if "segment" in i["detail"]][0]["fingerprint"]
        dec = write_csv(d, "dec.csv", ["fingerprint", "verdict", "reason", "date"], [[seg, "accepted_exception", "", ""]])
        p, out = cli(["--opportunities", o, "--fields", f, "--decisions", dec,
                      "--accounts", write_csv(d, "a2.csv", head, [["A1", "Acme", "acme.example", "U1", "Retail", ""]])])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        reviewed = json.loads(text(out, "audit_summary.json"))["reviewed_earlier"]
        self.assertEqual([r["fingerprint"] for r in reviewed], [seg])
        self.assertNotIn("required_field_blank", {i["check"] for i in table(out, "issues.csv") if i["record_id"] == "A1"})

    def test_accepted_inactive_contact_leaves_the_archive_list(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = write_csv(d, "o.csv", OPP_HEAD, [["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-20"]])
        c = write_csv(d, "c.csv", ["contact_id", "email", "account_id", "last_activity_date"],
                      [["K1", "ann@acme.example", "A1", "2024-01-01"]])
        dec = write_csv(d, "dec.csv", ["fingerprint", "verdict", "reason", "date"],
                        [[da.fingerprint("inactive_contact", "contact", ["K1"]), "accepted_exception", "board member", ""]])
        p, out = cli(["--opportunities", o, "--contacts", c, "--decisions", dec])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        self.assertEqual(table(out, "archive_proposals.csv"), [])


    def test_new_member_resurfaces_a_kept_apart_group(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = write_csv(d, "o.csv", OPP_HEAD, [["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-20"]])
        two = [["A1", "Acme", "acme.example", "US"], ["A2", "Acme Inc", "acme.example", "US"]]
        head = ["account_id", "account_name", "website", "country"]
        dec = write_csv(d, "dec.csv", ["fingerprint", "verdict", "reason", "date"],
                        [[da.fingerprint("duplicate_account", "account", ["A1", "A2"]), "keep_apart", "", ""]])
        p, out = cli(["--opportunities", o, "--accounts", write_csv(d, "a.csv", head, two), "--decisions", dec])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        self.assertEqual(table(out, "merge_proposals.csv"), [])
        p, out = cli(["--opportunities", o, "--accounts", write_csv(d, "a3.csv", head, two + [["A3", "Acme", "acme.example", "US"]]),
                      "--decisions", dec])
        self.assertEqual([g["merge_ids"] for g in table(out, "merge_proposals.csv")], ["A2; A3"])


# ---------- review defects (2026-12-09) ----------

class ReviewDefects(unittest.TestCase):
    def test_ids_and_non_phone_values_are_never_masked(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        a = write_csv(d, "acc.csv", ["Account ID", "Account Name", "Website", "Billing Zip", "Owner", "Type"],
                      [["8100-2001", "Acme Corp", "acme.example", "94107-1234", "U1", "Customer"],
                       ["8100-1999", "Acme Corp", "www.acme.example", "94107-1234", "U1", "Customer"]])
        o = write_csv(d, "opp.csv", ["Opportunity ID", "Account ID", "Stage", "Amount", "Close Date"],
                      [["O1", "8100-1999", "Qualification", "5000", "2027-01-08"],
                       ["O2", "8100-2001", "Qualification", "4000", "2027-01-08"]])
        p, out = cli(["--opportunities", o, "--accounts", a])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        g = table(out, "merge_proposals.csv")[0]
        self.assertEqual({g["survivor_id"], g["merge_ids"]}, {"8100-2001", "8100-1999"})
        rb = table(out, "merge_rollback.csv")
        self.assertEqual({r["record_id"] for r in rb if r["object"] == "account"}, {"8100-2001", "8100-1999"})
        self.assertIn({"field": "Billing Zip", "original_value": "94107-1234"},
                      [{"field": r["field"], "original_value": r["original_value"]} for r in rb])
        self.assertIn("Account ID", {r["field"] for r in rb})
        linked = [r for r in rb if r["role"] == "linked"]
        self.assertEqual([(r["record_id"], r["field"]) for r in linked], [(next(
            x for x in ("O1", "O2") if x != ("O1" if g["survivor_id"] == "8100-1999" else "O2")), "Account ID")])
        self.assertNotIn("***", text(out, "report.md"))

    def test_masked_rollback_cells_are_marked_and_counted(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = write_csv(d, "o.csv", OPP_HEAD, [["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-20"]])
        c = write_csv(d, "c.csv", ["Contact ID", "Email", "Phone", "Account ID", "Notes"],
                      [["K1", "ann@acme.example", "+1-555-0101", "A1", "call +1 555 0101"],
                       ["K2", "Ann@acme.example", "", "A1", ""]])
        p, out = cli(["--opportunities", o, "--contacts", c])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        masked = sorted((r["record_id"], r["field"]) for r in table(out, "merge_rollback.csv") if r["masked"] == "yes")
        self.assertEqual(masked, [("K1", "Email"), ("K1", "Notes"), ("K1", "Phone"), ("K2", "Email")])
        report = text(out, "report.md")
        self.assertIn("4 cells in merge_rollback.csv are masked", report)
        self.assertIn("K1: Email, Notes, Phone", report)

    def owner_fp(self, acc_rows, opp_rows, check):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        u = write_csv(d, "u.csv", ["user_id", "active"], [["U1", "true"], ["U2", "false"]])
        a = write_csv(d, "a.csv", ["account_id", "account_name", "owner"], acc_rows)
        o = write_csv(d, "o.csv", OPP_HEAD, opp_rows)
        p, out = cli(["--opportunities", o, "--accounts", a, "--users", u])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        return {i["detail"]: i["fingerprint"] for i in table(out, "issues.csv") if i["check"] == check
                and i["record_id"] in ("A1", "O1")}

    def test_each_orphan_kind_has_its_own_fingerprint(self):
        deal = [["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-20"]]
        fps = {}
        for owner in ("", "ZZ", "U2"):
            fps.update(self.owner_fp([["A1", "Acme", owner]], deal, "orphan"))
        for acc in ("", "A9"):
            fps.update(self.owner_fp([["A1", "Acme", "U1"]], [["O1", "x", acc, "U1", "Discovery", "1000", "2026-12-20"]],
                                     "orphan"))
        kinds = {k: v for k, v in fps.items() if "contact" not in k}
        self.assertEqual(len(kinds), 5, kinds)
        self.assertEqual(len(set(kinds.values())), 5)

    def test_one_stray_byte_only_affects_its_line(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        p = os.path.join(d, "opps.csv")
        with open(p, "wb") as fh:
            fh.write("opportunity_id,opportunity_name,stage\nO1,Zoë Café,Discovery\n".encode("utf-8")
                     + "O2,Inés,Discovery\n".encode("cp1252") + "O3,Łódź,Discovery\n".encode("utf-8"))
        da.READ_NOTES.clear()
        names = [r["name"] for r in da.read_table(p, "opportunity")]
        self.assertEqual(names, ["Zoë Café", "Inés", "Łódź"])
        self.assertEqual(len(da.READ_NOTES), 1)
        self.assertIn("opps.csv: 1 of 4 lines were read as Windows-1252", da.READ_NOTES[0])


# ---------- 4. merge evidence ----------

class MergeEvidence(unittest.TestCase):
    def run_files(self, accounts=None, contacts=None):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        args = ["--opportunities", write_csv(d, "o.csv", OPP_HEAD, [["O1", "x", "A1", "U1", "Discovery", "1000", "2026-12-20"]])]
        if accounts:
            args += ["--accounts", write_csv(d, "a.csv", *accounts)]
        if contacts:
            args += ["--contacts", write_csv(d, "c.csv", *contacts)]
        p, out = cli(args)
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        return out

    def test_columns_at_the_end(self):
        out = self.run_files(accounts=(["account_id", "account_name", "website", "country"],
                                       [["A1", "Acme Inc", "acme.example", "US"], ["A2", "Acme", "www.acme.example", "US"]]))
        with open(os.path.join(out, "merge_proposals.csv"), newline="", encoding="utf-8") as fh:
            head = next(csv.reader(fh))
        self.assertEqual(head[-3:], ["fingerprint", "match_evidence", "confidence"])
        g = table(out, "merge_proposals.csv")[0]
        self.assertEqual(g["match_evidence"], "A2: domain normalised; country exact; name normalised")
        self.assertEqual(g["confidence"], "high")

    def test_fuzzy_account_name_is_medium(self):
        out = self.run_files(accounts=(["account_id", "account_name", "website", "country"],
                                       [["A1", "Northwind Traders", "nw.example", "US"],
                                        ["A2", "Northwind Trader", "nw.example", "US"]]))
        g = table(out, "merge_proposals.csv")[0]
        self.assertIn("name fuzzy", g["match_evidence"])
        self.assertEqual(g["confidence"], "medium")

    def test_name_only_matches_are_never_high(self):
        head = ["account_id", "account_name", "website", "country"]
        out = self.run_files(accounts=(head, [["A1", "Acme Inc", "acme.example", "US"], ["A2", "Acme Ltd", "", "US"]]))
        self.assertEqual(table(out, "merge_proposals.csv")[0]["confidence"], "medium")
        out = self.run_files(accounts=(head, [["A1", "Acme Inc", "acme.example", "CA"], ["A2", "Acme Ltd", "", "US"]]))
        g = table(out, "merge_proposals.csv")[0]
        self.assertEqual((g["match_evidence"], g["confidence"]), ("A2: country differs; name normalised", "low"))

    def test_shared_hosts_are_no_domain_evidence(self):
        out = self.run_files(accounts=(["account_id", "account_name", "website", "country"],
                                       [["A1", "Acme Inc", "gmail.com", "US"], ["A2", "Acme", "gmail.com", "US"]]))
        g = table(out, "merge_proposals.csv")[0]
        self.assertNotIn("domain", g["match_evidence"])
        self.assertEqual(g["confidence"], "medium")

    def test_nickname_supports_an_email_match(self):
        out = self.run_files(contacts=(["contact_id", "first_name", "last_name", "email", "account_id"],
                                       [["K1", "William", "Smith", "bill.smith@acme.example", "A1"],
                                        ["K2", "Bill", "Smith", "Bill.Smith+crm@acme.example", "A1"]]))
        g = table(out, "merge_proposals.csv")[0]
        self.assertEqual(g["match_evidence"], "K2: email normalised; first_name nickname; last_name exact; account exact")
        self.assertEqual(g["confidence"], "high")

    def test_names_alone_never_merge(self):
        out = self.run_files(contacts=(["contact_id", "first_name", "last_name", "email", "account_id"],
                                       [["K1", "William", "Smith", "w.smith@acme.example", "A1"],
                                        ["K2", "Bill", "Smith", "bill@acme.example", "A1"]]))
        self.assertEqual(table(out, "merge_proposals.csv"), [])

    def test_same_email_different_person_is_low(self):
        out = self.run_files(contacts=(["contact_id", "first_name", "last_name", "email", "account_id"],
                                       [["K1", "Ann", "Lee", "team@acme.example", "A1"],
                                        ["K2", "Raj", "Patel", "team@acme.example", "A1"]]))
        g = table(out, "merge_proposals.csv")[0]
        self.assertIn("first_name differs", g["match_evidence"])
        self.assertEqual(g["confidence"], "low")

    def test_nicknames_table(self):
        self.assertTrue(da.nickname_match("bill", "william"))
        self.assertTrue(da.nickname_match("Liz", "Elizabeth"))
        self.assertFalse(da.nickname_match("bill", "robert"))


# ---------- 5. formula-safe CSVs ----------

class FormulaSafety(unittest.TestCase):
    def test_cell_rule(self):
        for v, want in (("=1+1", "'=1+1"), ("+x", "'+x"), ("-x", "'-x"), ("@sum", "'@sum"), ("\tx", "'\tx"),
                        ("\rx", "'\rx"), ("-12.5", "-12.5"), ("+3", "+3"), ("-", "'-"), ("Acme", "Acme"), (12, 12)):
            self.assertEqual(da.cell_safe(v), want, repr(v))

    def test_review_csvs_are_neutralised_and_rollback_keeps_originals(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        o = write_csv(d, "o.csv", OPP_HEAD + ["=cmd"], [["O1", "x", "A1", "U1", "Discovery", "-500", "2026-12-20", "1"]])
        fl = write_csv(d, "f.csv", ["object", "field", "definition", "picklist_values"],
                       [["opportunity", "stage", "-2+3 @risk", "Discovery"], ["account", "region", "@SUM(A1)", ""]])
        bad = '=HYPERLINK("x")'
        a = write_csv(d, "a.csv", ["account_id", "account_name", "website", "country"],
                      [["A1", bad, "acme.example", "US"], ["A2", bad, "acme.example", "US"]])
        p, out = cli(["--opportunities", o, "--accounts", a, "--fields", fl])
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        g = table(out, "merge_proposals.csv")[0]
        self.assertEqual(g["survivor_name"], "'" + bad)
        rb = [r for r in table(out, "merge_rollback.csv") if r["field"] == "account_name"]
        self.assertEqual({r["masked"] for r in rb}, {""})
        self.assertEqual({r["original_value"] for r in rb}, {bad})
        for name in ("issues.csv", "merge_proposals.csv", "data_dictionary_draft.csv", "fix_plan.csv",
                     "archive_proposals.csv"):
            for r in table(out, name):
                for k, v in r.items():
                    self.assertFalse(v[:1] in "=+-@\t\r" and v[:1] != "" and not da.PLAIN_NUMBER.fullmatch(v),
                                     f"{name} {k}={v!r}")
        defs = {r["field"]: r["definition"] for r in table(out, "data_dictionary_draft.csv")}
        self.assertEqual((defs["stage"], defs["region"]), ("'-2+3 @risk", "'@SUM(A1)"))
        report = text(out, "report.md")
        self.assertIn("merge_rollback.csv holds 2 values a spreadsheet would read as a formula", report)
        self.assertIn("A1", report[report.index("merge_rollback.csv holds"):][:300])


if __name__ == "__main__":
    unittest.main()
