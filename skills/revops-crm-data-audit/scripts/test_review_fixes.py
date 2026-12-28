#!/usr/bin/env python3
"""Regression tests for the independent review of data_audit.py (2026-12-05).

ReviewerDefects holds the reviewer's own failing tests, ported to this folder. The other classes
cover each fix decided after the review. Run: python3 -m unittest -q (from this folder)."""

import atexit
import csv
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_audit as da  # noqa: E402
from test_data_audit import FULL_EMAIL, flagged, opp, rows, run  # noqa: E402

SCRIPT = os.path.join(HERE, "data_audit.py")
TEMPLATES = os.path.join(HERE, "..", "templates")


def run_files(files, extra=()):
    """Write each (header, rows) to CSV, run the script, return (issues, merge proposals, out dir)."""
    d = tempfile.mkdtemp()
    atexit.register(shutil.rmtree, d, ignore_errors=True)
    args = []
    for flag, (head, data) in files.items():
        p = os.path.join(d, flag + ".csv")
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(head)
            w.writerows(data)
        args += ["--" + flag, p]
    out = os.path.join(d, "out")
    subprocess.run([sys.executable, SCRIPT, *args, *extra, "--as-of", "2026-11-30", "--out", out], check=True,
                   capture_output=True)

    def read(f):
        with open(os.path.join(out, f), newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    return read("issues.csv"), read("merge_proposals.csv"), out


def text(out, name):
    with open(os.path.join(out, name), encoding="utf-8") as fh:
        return fh.read()


def summary(out):
    return json.loads(text(out, "audit_summary.json"))


def cfg_file(obj):
    fd, p = tempfile.mkstemp(suffix=".json")
    atexit.register(os.remove, p)
    with os.fdopen(fd, "w") as fh:
        json.dump(obj, fh)
    return p


def groups(mp, obj="account"):
    return [{g["survivor_id"], *g["merge_ids"].split("; ")} for g in mp if g["object"] == obj]


OPPS = (["opportunity_id", "account_id", "stage"], [["O1", "A1", "Discovery"]])


class ReviewerDefects(unittest.TestCase):
    """The reviewer's tests, unchanged apart from the helper names."""

    def test_regional_pair_not_merged_through_blank_domain_bridge(self):
        _, mp, _ = run_files({"opportunities": OPPS, "accounts": (["account_id", "account_name", "website", "country"], [
            ["A1", "Acme", "acme.com", "US"], ["A2", "Acme", "acme.com", "DE"], ["A3", "Acme", "", ""]])})
        for g in mp:
            ids = {g["survivor_id"], *g["merge_ids"].split("; ")}
            self.assertFalse({"A1", "A2"} <= ids, "pair flagged 'link rather than merge' ends up in one merge group")

    def test_social_profile_url_is_not_a_company_domain(self):
        _, mp, _ = run_files({"opportunities": OPPS, "accounts": (["account_id", "account_name", "website"], [
            ["A1", "Brightwave Coffee", "https://www.linkedin.com/company/brightwave"],
            ["A2", "Zenith Robotics", "https://linkedin.com/company/zenith"]])})
        self.assertEqual(mp, [])

    def test_fraction_probability_marks_late_stage(self):
        iss, _, _ = run_files({"opportunities": (["opportunity_id", "account_id", "stage", "probability"],
                                                 [["O1", "A1", "Negotiation", "0.8"], ["O2", "A1", "Discovery", "0.1"]]),
                               "contact-roles": (["opportunity_id", "contact_id"], [["O1", "K1"], ["O2", "K2"]])})
        self.assertIn(("O1", "single_threaded"), {(i["record_id"], i["check"]) for i in iss})

    def test_config_stage_order_used_when_stage_settings_have_no_order(self):
        iss, _, _ = run_files({"opportunities": (["opportunity_id", "account_id", "stage", "amount"],
                                                 [["O1", "A1", "Negotiation", "0"]]),
                               "stages": (["stage", "is_closed", "is_won"], [["Discovery", "false", "false"],
                                          ["Negotiation", "false", "false"], ["Closed Won", "true", "true"]])},
                              extra=["--config", cfg_file({"stage_order": ["Discovery", "Negotiation"]})])
        self.assertIn("zero_amount", {i["check"] for i in iss})

    def test_percent_fill_rate_below_one_percent(self):
        fr = da.num("1%")
        self.assertLess(fr / 100 if fr > 1 else fr, 0.05, "'1%' fill rate is read as 100%")

    def test_european_amount(self):
        self.assertEqual(da.num("€ 12.500"), 12500.0)

    def test_hubspot_and_salesforce_owner_columns(self):
        self.assertIn("owner", da.map_row({"deal_owner": "Jane"}, "opportunity"))
        self.assertIn("owner", da.map_row({"ownerid": "005x"}, "opportunity"))
        self.assertIn("active", da.map_row({"isactive": "true"}, "user"))

    def test_enabled_user_is_active(self):
        self.assertTrue(da.truthy("Enabled"))


class MergeGroups(unittest.TestCase):
    ACC = ["account_id", "account_name", "website", "country"]

    def test_chain_through_blank_domain_is_split(self):
        _, mp, _ = run_files({"opportunities": OPPS, "accounts": (self.ACC, [
            ["A1", "Acme", "acme.com", "US"], ["A2", "Acme", "acme.com", "DE"], ["A3", "Acme", "", ""],
            ["A7", "Acme Corp", "acme-industries.de", "DE"]])})
        for g in groups(mp):
            self.assertFalse({"A1", "A2"} <= g)
            self.assertFalse({"A1", "A7"} <= g or {"A2", "A7"} <= g, "two real domains in one group")
        self.assertNotIn("A3", {p["survivor_id"] for p in mp}, "a record with no domain must not survive")

    def test_ambiguous_blank_domain_record_is_not_merged(self):
        # A3 matches two separate companies by name; it joins neither
        a = run([opp(1)], account=rows("account", *[dict(zip(self.ACC, r)) for r in [
            ["A1", "Acme", "acme.com", "US"], ["A2", "Acme", "acme-shop.com", "US"], ["A3", "Acme", "", "US"]]]))
        self.assertEqual([m for m in a.merges if m["object"] == "account"], [])
        self.assertIn("A3", flagged(a, "duplicate_account"))

    def test_blank_domain_joins_only_on_exact_name(self):
        for a_name, b_name in (("Acme East", "Acme West"), ("Unit 4", "Unit 5"),
                               ("Summit Health", "Summit Healthcare")):
            for b_site in ("", "x"):  # second account with no domain, then both without
                a_site = "" if b_site == "x" else a_name.lower().replace(" ", "") + ".com"
                a = run([opp(1)], account=rows("account", {"account_id": "A1", "account_name": a_name,
                                                          "website": a_site},
                                               {"account_id": "A2", "account_name": b_name, "website": ""}))
                self.assertEqual(a.merges, [], f"{a_name} / {b_name}")
        a = run([opp(1)], account=rows("account", {"account_id": "A1", "account_name": "Acme Inc", "website": "acme.com"},
                                       {"account_id": "A2", "account_name": "ACME, Ltd.", "website": ""}))
        self.assertEqual(len(a.merges), 1)

    def test_survivor_prefers_domain_then_completeness_then_oldest(self):
        # no account holds open pipeline here (that would win first; see test_additions)
        a = run([opp(1, account_id="A9")], account=rows(
            "account",
            {"account_id": "A1", "account_name": "Acme", "website": "", "owner": "U1", "industry": "SaaS",
             "created_date": "2020-01-01"},
            {"account_id": "A2", "account_name": "Acme", "website": "acme.com", "created_date": "2024-01-01"},
            {"account_id": "A3", "account_name": "Acme", "website": "acme.com", "owner": "U1", "industry": "SaaS",
             "created_date": "2025-01-01"},
            {"account_id": "A4", "account_name": "Acme", "website": "acme.com", "owner": "U2", "industry": "SaaS",
             "created_date": "2023-01-01"}))
        self.assertEqual(a.merges[0]["survivor"]["id"], "A4")


class Domains(unittest.TestCase):
    def test_platform_domains_are_no_domain(self):
        for url in ("https://brightwave.myshopify.com", "https://sites.google.com/view/acme", "acme.github.io",
                    "acme.wordpress.com", "acme.blogspot.com", "acme.wixsite.com/site", "acme.squarespace.com",
                    "acme.notion.site", "https://www.facebook.com/acme"):
            self.assertEqual(da.company_domain(url, da.DEFAULTS), "", url)
        self.assertEqual(da.company_domain("https://www.acme.com/about", da.DEFAULTS), "acme.com")
        self.assertEqual(da.company_domain("me@gmail.com", da.DEFAULTS), "")

    def test_multi_part_suffixes(self):
        self.assertEqual(da.registrable("www.example.ne.jp"), "example.ne.jp")
        self.assertEqual(da.registrable("shop.example.or.jp"), "example.or.jp")
        self.assertEqual(da.registrable("trust.example.nhs.uk"), "example.nhs.uk")
        self.assertEqual(da.registrable("www.district.k12.ca.us"), "district.k12.ca.us")
        self.assertEqual(da.registrable("dept.example.gov.au"), "example.gov.au")
        self.assertEqual(da.registrable("example.ac.nz"), "example.ac.nz")


class Fractions(unittest.TestCase):
    def test_stage_settings_probability_fractions(self):
        st = rows("stage", {"stage": "Discovery", "order": 1, "probability": "0.1"},
                  {"stage": "Negotiation", "order": 2, "probability": "0.8"})
        a = run([opp(1, stage="Negotiation")], stage=st,
                role=rows("role", {"opportunity_id": "O1", "contact_id": "K1"}))
        self.assertEqual(flagged(a, "single_threaded"), ["O1"])
        self.assertTrue(any("fractions" in n for n in a.notes))

    def test_percent_and_fraction_fill_rates(self):
        meta = rows("field", {"object": "Opportunity", "field": "a", "fill_rate": "1%", "created_date": "2020-01-01"},
                    {"object": "Opportunity", "field": "b", "fill_rate": "0.5%", "created_date": "2020-01-01"},
                    {"object": "Opportunity", "field": "c", "fill_rate": "60%", "created_date": "2020-01-01"})
        a = run([opp(1)], field=meta)
        self.assertEqual(flagged(a, "unused_field"), ["opportunity.a", "opportunity.b"])
        meta = rows("field", {"object": "Opportunity", "field": "a", "fill_rate": "0.03", "created_date": "2020-01-01"},
                    {"object": "Opportunity", "field": "b", "fill_rate": "0.9", "created_date": "2020-01-01"})
        a = run([opp(1)], field=meta)
        self.assertEqual(flagged(a, "unused_field"), ["opportunity.a"])
        self.assertTrue(any("fractions" in n for n in a.notes))

    def test_percent_sign_is_read_as_percent(self):
        self.assertAlmostEqual(da.num("1%"), 0.01)
        self.assertAlmostEqual(da.num("60 %"), 0.6)


class ThreeDecimals(unittest.TestCase):
    def test_percent_values_are_never_grouping(self):
        vals, frac = da.percent_values(["2.857", "60", "33.333", "12,5"])
        self.assertEqual(vals, [2.857, 60.0, 33.333, 12.5])
        self.assertFalse(frac)

    def test_grouping_needs_a_short_head(self):
        self.assertAlmostEqual(da.num("1234.567"), 1234.567)
        self.assertEqual(da.num("12.500"), 12500.0)

    def test_fill_rate_with_three_decimals_is_underused(self):
        meta = rows("field", {"object": "Opportunity", "field": "a", "fill_rate": "2.857", "created_date": "2020-01-01"},
                    {"object": "Opportunity", "field": "b", "fill_rate": "60", "created_date": "2020-01-01"})
        self.assertEqual(flagged(run([opp(1)], field=meta), "unused_field"), ["opportunity.a"])

    def test_numeric_ranges_are_not_phones(self):
        for v in ("1001-5000", "5001-10000", "100000-500000", "employees 1001-5000"):
            self.assertEqual(da.mask_text(v), v)
        for v in ("555-0142", "07700 900456", "+44 7700 900123", "(555) 123-4567", "555.123.4567"):
            self.assertNotEqual(da.mask_text(v), v, v)


class AsOfFallback(unittest.TestCase):
    def test_as_of_uses_one_date_order_per_file(self):
        # created 25/10 proves day-first, so last activity 01/11/2026 is 1 November and the latest date
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        p = os.path.join(d, "o.csv")
        with open(p, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["opportunity_id", "stage", "created_date", "last_activity_date"])
            w.writerow(["O1", "Discovery", "25/10/2026", "01/11/2026"])
        out = os.path.join(d, "out")
        subprocess.run([sys.executable, SCRIPT, "--opportunities", p, "--out", out], check=True, capture_output=True)
        self.assertEqual(summary(out)["as_of"], "2026-11-01")


class ExportColumnNames(unittest.TestCase):
    SF = (["Id", "Name", "AccountId", "OwnerId", "StageName", "Amount", "CloseDate", "CreatedDate",
           "LastActivityDate", "NextStep", "IsClosed", "IsWon", "Probability"],
          [["0061", "Alpha", "0011", "0051", "Prospecting", "5000", "2026-12-01", "2026-01-05T10:00:00.000Z",
            "2026-11-20", "Call", "false", "false", "10"],
           ["0062", "Beta", "0012", "0052", "Negotiation/Review", "9000", "2027-01-01", "2026-02-05T10:00:00.000Z",
            "2026-11-25", "Send terms", "false", "false", "90"],
           ["0063", "Gamma", "0013", "0051", "Closed Won", "7000", "2026-05-01", "2026-01-05T10:00:00.000Z",
            "2026-05-01", "", "true", "true", "100"]])

    def test_salesforce_export_finds_inactive_owner(self):
        iss, _, out = run_files({"opportunities": self.SF,
                                 "users": (["Id", "Name", "IsActive"], [["0051", "Jane Doe", "true"],
                                                                       ["0052", "Bob Old", "false"]])})
        self.assertIn(("0062", "orphan"), {(i["record_id"], i["check"]) for i in iss})
        self.assertNotIn(("0063", "orphan"), {(i["record_id"], i["check"]) for i in iss})

    def test_hubspot_export(self):
        deals = (["Record ID", "Deal Name", "Deal Stage", "Amount", "Close Date", "Create Date", "Deal owner",
                  "Associated Company IDs", "Last Activity Date", "Next Step", "Pipeline"],
                 [["101", "Alpha", "Qualified To Buy", "5000", "2027-01-01", "2026-01-05", "Jane Doe", "9001",
                   "2026-11-20", "Call", "Sales Pipeline"],
                  ["102", "Beta", "Contract Sent", "4000", "2027-01-01", "2026-02-05", "Bob Old", "9002",
                   "2026-11-25", "Call Tuesday", "Sales Pipeline"],
                  ["103", "Gamma", "Closed won", "7000", "2026-05-01", "2026-01-05", "Jane Doe", "9003",
                   "2026-05-01", "", "Sales Pipeline"]])
        iss, _, out = run_files({"opportunities": deals, "users": (["Name", "Status"], [["Jane Doe", "Active"],
                                                                                     ["Bob Old", "Deactivated"]])})
        got = {(i["record_id"], i["check"], i["detail"]) for i in iss}
        self.assertIn(("102", "orphan", "owned by an inactive user"), got)
        self.assertFalse(any(r == "101" and c == "orphan" for r, c, _ in got))
        report = text(out, "report.md")
        self.assertIn("pipeline", report.split("## Scorecard")[0].lower())  # the unmatched column is named

    def test_salesforce_and_hubspot_aliases(self):
        sf = {"ownerid": "u", "owner_name": "u", "stagename": "s", "closedate": "2026-01-01", "amount": "1",
              "nextstep": "n", "lastactivitydate": "2026-01-01", "accountid": "a", "isclosed": "true",
              "iswon": "true", "createddate": "2026-01-01", "lastmodifieddate": "2026-01-01"}
        rec = da.map_row(sf, "opportunity")
        for k in ("owner", "stage", "close_date", "amount", "next_step", "last_activity", "account_id",
                  "is_closed", "is_won", "created_date", "last_modified"):
            self.assertIn(k, rec)
        hs = da.map_row({"record_id": "1", "deal_stage": "x", "deal_owner": "y", "associated_company_id": "9",
                         "create_date": "2026-01-01"}, "opportunity")
        for k in ("id", "stage", "owner", "account_id", "created_date"):
            self.assertIn(k, hs)
        self.assertIn("active", da.map_row({"isactive": "true"}, "user"))
        self.assertIn("domain", da.map_row({"company_domain_name": "x.com"}, "account"))
        self.assertIn("parent_id", da.map_row({"parentid": "1"}, "account"))
        self.assertIn("email", da.map_row({"email": "x"}, "contact"))
        self.assertIn("account_id", da.map_row({"associated_company_id": "9"}, "contact"))

    def test_users_given_but_no_owner_column_is_noted(self):
        a = run([{"opportunity_id": "O1", "stage": "Proposal"}], user=rows("user", {"user_id": "U1", "active": "true"}))
        self.assertTrue(any("no owner column" in n for n in a.notes))

    def test_unmatched_columns_listed_in_readiness(self):
        ready = da.readiness({"opportunity": rows("opportunity", {"opportunity_id": "O1", "stage": "x",
                                                                  "Mystery Col": "1"})})
        self.assertIn("mystery_col", ready[0]["columns_not_recognised"])


class Masking(unittest.TestCase):
    def test_prevention_rules_are_masked(self):
        _, _, out = run_files({"opportunities": OPPS, "field-owners": (["object", "field", "owner", "source_system"],
                                                                       [["Opportunity", "amount", "jane.doe@acme.com",
                                                                         "CRM"]])})
        self.assertNotIn("jane.doe@acme.com", text(out, "prevention_rules.md"))

    def test_phone_numbers_masked_by_value_everywhere(self):
        _, _, out = run_files({
            "opportunities": (["opportunity_id", "stage", "owner"], [["O1", "Discovery", "ann.lee@acme.com"]]),
            "contacts": (["contact_id", "email", "account_id", "owner", "Cell", "Mobile Phone", "Notes"],
                         [["K1", "Ann.Lee@Acme.com", "A1", "U1", "+44 7700 900123", "07700 900456",
                           "call ann.lee@acme.com or +44 7700 900123"],
                          ["K2", "ann.lee@acme.com", "A1", "U1", "+44 7700 900123", "07700 900456", ""]])})
        for f in glob.glob(os.path.join(out, "*")):
            t = text(out, os.path.basename(f))
            self.assertFalse(FULL_EMAIL.search(t), f)
            for digits in ("900123", "900456"):
                self.assertNotIn(digits, t, f)

    def test_mask_text_keeps_dates_and_amounts(self):
        s = "2026-11-30, 25/12/2026, 20760000.0, $3,255,500, 0.908, O0075"
        self.assertEqual(da.mask_text(s), s)
        self.assertEqual(da.mask_text("call +1-555-0142 now"), "call ***42 now")


class InputFiles(unittest.TestCase):
    def test_accounts_without_id_are_not_supplied(self):
        iss, _, out = run_files({"opportunities": (["opportunity_id", "account_id", "stage", "amount"],
                                                   [["O1", "A1", "Discovery", "100"], ["O2", "A2", "Discovery", "200"]]),
                                 "accounts": (["Account Record Id", "account_name", "website"],
                                              [["A1", "Acme", "acme.com"], ["A2", "Beta", "beta.com"]])})
        self.assertFalse([i for i in iss if i["check"] == "orphan"])
        s = summary(out)
        self.assertIn("duplicate_account", s["not_assessed"])
        self.assertTrue(any("no ID column" in n for n in s["notes"]))


class Formats(unittest.TestCase):
    def test_european_amounts_per_file(self):
        a = run([opp(1, amount="12,50"), opp(2, amount="1.234,56"), opp(3, amount="€ 12.500"), opp(4, amount="1 234,56")])
        self.assertEqual([a.amount(o) for o in a.opps], [12.5, 1234.56, 12500.0, 1234.56])
        self.assertTrue(any("decimal comma" in n for n in a.notes))

    def test_us_amounts_per_file(self):
        a = run([opp(1, amount="1,234.50"), opp(2, amount="12,500"), opp(3, amount="$7")])
        self.assertEqual([a.amount(o) for o in a.opps], [1234.5, 12500.0, 7.0])

    def test_prefixed_dollar_amounts(self):
        # A$, C$, US$ ... as non-US CRM exports write them; an unknown prefix stays unreadable
        for v, x in (("A$339,608.62", 339608.62), ("AU$1,200", 1200.0), ("C$5", 5.0), ("CA$ 5", 5.0),
                     ("US$1,200.50", 1200.5), ("NZ$10", 10.0), ("HK$10", 10.0), ("S$10", 10.0), ("SG$10", 10.0),
                     ("MX$10", 10.0), ("R$10", 10.0), ("a$7", 7.0)):
            self.assertEqual(da.num(v), x, v)
        for v in ("ZZ$5", "X$5"):
            self.assertIsNone(da.num(v), v)
        a = run([opp(1, amount="A$339,608.62"), opp(2, amount="C$12,500"), opp(3, amount="ZZ$7")])
        self.assertEqual([a.amount(o) for o in a.opps], [339608.62, 12500.0, None])

    def test_ambiguous_amounts_are_parse_failures(self):
        a = run([opp(1, amount="1,234.50"), opp(2, amount="1.234,50"), opp(3, amount="12,500"), opp(4, amount="900")])
        self.assertEqual(flagged(a, "unreadable_value"), ["O1", "O2", "O3"])
        self.assertEqual(a.amount(a.opps[3]), 900.0)
        self.assertTrue(any("mixes" in n for n in a.notes))

    def test_decimal_separator_config(self):
        cfg = da.load_config(None)
        cfg["decimal_separator"] = ","
        a = run([opp(1, amount="12.500"), opp(2, amount="7,5")], cfg=cfg)
        self.assertEqual([a.amount(o) for o in a.opps], [12500.0, 7.5])

    def test_user_status_words(self):
        for v in ("Enabled", "Active", "Yes", "true", "1"):
            self.assertTrue(da.user_active(v), v)
        for v in ("Deactivated", "Inactive", "Disabled", "No", "false", "0", "Frozen"):
            self.assertFalse(da.user_active(v), v)

    def test_closed_word_is_closed(self):
        self.assertEqual(da.outcome({"stage": "Proposal", "is_closed": "Closed"}, {})[0], "lost")
        self.assertEqual(da.outcome({"stage": "Proposal", "is_closed": "Open"}, {})[0], "open")

    def test_date_order_detected_once_per_file(self):
        # close dates prove day-first, so 01/11/2026 in last activity is 1 November, not 11 January
        a = run([opp(1, close_date="25/12/2026", last_activity_date="01/11/2026"), opp(2, close_date="20/12/2026")])
        self.assertEqual(flagged(a, "stale_deal"), [])
        self.assertEqual(a.opps[0]["last_activity"], "2026-11-01")

    def test_mixed_date_order_in_one_file_warns(self):
        a = run([opp(1, close_date="25/12/2026", last_activity_date="11/25/2026")])
        self.assertTrue(any("day-first and month-first" in n for n in a.notes))


class RequiredFields(unittest.TestCase):
    def test_closed_won_deals_checked(self):
        a = run([opp(1, stage="Closed Won", is_closed="true", is_won="true", account_id="", owner="", amount="",
                     close_date=""),
                 opp(2, stage="Closed Won", is_closed="true", is_won="true"),
                 opp(3, stage="Closed Lost", is_closed="true", is_won="false", account_id="", amount="")])
        details = [i["detail"] for i in a.issues if i["check"] == "required_field_blank" and i["record_id"] == "O1"]
        self.assertEqual(len(details), 4)
        self.assertTrue(all("closed-won" in d for d in details))
        self.assertNotIn("O2", flagged(a, "required_field_blank"))
        self.assertNotIn("O3", flagged(a, "required_field_blank"))

    def test_closed_won_list_is_configurable(self):
        cfg = da.load_config(None)
        cfg["won_required"] = ["amount"]
        a = run([opp(1, stage="Closed Won", is_closed="true", is_won="true", account_id="", amount="")], cfg=cfg)
        self.assertEqual(len([i for i in a.issues if i["check"] == "required_field_blank"]), 1)

    def test_account_and_contact_defaults_and_field_list(self):
        accs = rows("account", {"account_id": "A1", "account_name": "Acme", "website": "acme.com", "owner": "U1",
                                "industry": ""},
                    {"account_id": "A2", "account_name": "", "website": "", "owner": "U1", "industry": "SaaS"})
        cons = rows("contact", {"contact_id": "K1", "email": "", "account_id": "A1"},
                    {"contact_id": "K2", "email": "x@acme.com", "account_id": "A1"})
        meta = rows("field", {"object": "Account", "field": "industry", "required": "true"})
        a = run([opp(1)], account=accs, contact=cons, field=meta)
        got = sorted((i["record_id"], i["detail"].split("'")[1]) for i in a.issues if i["check"] == "required_field_blank")
        self.assertEqual(got, [("A1", "industry"), ("A2", "domain"), ("A2", "name"), ("K1", "email")])

    def test_required_field_never_filled_is_not_retired(self):
        meta = rows("field", {"object": "Opportunity", "field": "region", "required": "true",
                              "created_date": "2020-01-01", "owner": "R", "source_system": "CRM"})
        a = run([opp(1, region=""), opp(2, region="")], field=meta)
        self.assertNotIn("opportunity.region", flagged(a, "unused_field"))
        self.assertIn("never filled", [i["detail"] for i in a.issues if i["record_id"] == "opportunity.region"][0])

    def test_a_field_the_audit_asks_people_to_fill_is_never_on_the_retire_list(self):
        # next step is asked for from a stage, the loss reason on every lost deal, and a stage setting asks for budget
        new = "2020-01-01"
        meta = rows("field", *[{"object": o, "field": f, "fill_rate": r, "created_date": new, "last_used": u} for o, f, r, u in (
            ("Opportunity", "Next_Step__c", "3%", ""), ("Opportunity", "Closed_Lost_Reason", "0%", ""),
            ("Opportunity", "budget", "1%", ""), ("Opportunity", "amount", "90%", "2020-02-01"),
            ("Account", "website", "2%", ""), ("Opportunity", "old_code", "1%", ""), ("Account", "fax", "0%", ""))])
        stages = rows("stage", {"stage": "Qualified", "order": "1", "probability": "10", "required_fields": ""},
                      {"stage": "Proposal", "order": "2", "probability": "50", "required_fields": "budget"})
        a = run([opp(1, stage="Proposal", budget="", next_step="")], field=meta, stage=stages)
        self.assertEqual(flagged(a, "unused_field"), ["account.fax", "opportunity.old_code"])
        note = next(n for n in a.notes if "not on the list of fields to retire" in n)
        for part in ("opportunity.Next_Step__c (3% filled", "opportunity.budget (1% filled", "account.website (2% filled",
                     "opportunity.amount (last used 2020-02-01"):
            self.assertIn(part, note)
        status = {r["field"]: r["status"] for r in a.field_rows}
        self.assertEqual(status["Next_Step__c"], "little used, but this audit asks for it")
        self.assertEqual(status["old_code"], "underused")

    def test_the_fields_to_retire_are_named(self):
        meta = rows("field", *[{"object": "Account", "field": f"old_{i:02d}", "fill_rate": "0%", "created_date": "2020-01-01"}
                               for i in range(12)])
        a = run([opp(1)], field=meta)
        plan = da.fix_plan(a)
        rec = next(r["what"] for r in da.recommendations(a, plan, da.score(a)) if "etire" in r["what"])
        self.assertIn("12 unused and underused fields: account.old_00, account.old_01", rec)
        self.assertIn("account.old_09 and 2 more (all in issues.csv)", rec)
        self.assertNotIn("old_10", rec)
        self.assertIn("account.old_00", da.fix_text(a, "unused_field"))
        one = run([opp(1)], field=meta[:1])
        rec = next(r["what"] for r in da.recommendations(one, da.fix_plan(one), da.score(one)) if "etire" in r["what"])
        self.assertIn("Retire or repurpose 1 unused or underused field: account.old_00", rec)

    def test_check_labels_match_the_rule(self):
        self.assertNotIn("discovery", da.CHECKS["no_next_step"][0].lower())
        self.assertNotIn("qualification", da.CHECKS["zero_amount"][0].lower())


class ScoreHonesty(unittest.TestCase):
    def test_checks_run_share_and_indicative_label(self):
        _, _, out = run_files({"opportunities": OPPS})
        s = summary(out)
        self.assertIn("opportunity", s["scores"]["checks_run"])
        self.assertLess(s["scores"]["checks_run"]["opportunity"]["share"], 1)
        self.assertTrue(s["scores"]["overall"]["indicative"])
        self.assertIn("indicative only", text(out, "report.md"))

    def test_not_indicative_with_enough_records_and_checks(self):
        a = run([opp(i, stage="Proposal") for i in range(40)], stage=[r for r in rows("stage",
                {"stage": "Proposal", "order": 1, "probability": 40})],
                role=rows("role", {"opportunity_id": "O1", "contact_id": "K1"}),
                user=rows("user", {"user_id": "U1", "active": "true"}))
        sc = da.score(a)
        self.assertGreaterEqual(sc["checks_run"]["opportunity"]["share"], 0.5)
        self.assertFalse(sc["overall"]["indicative"])


class DuplicateDeals(unittest.TestCase):
    def test_likely_duplicate_deals(self):
        a = run([opp(1, amount=10000, close_date="2026-12-20"),
                 opp(2, amount=10050, close_date="2027-01-10"),               # within 1% and 30 days
                 opp(3, amount=10300, close_date="2026-12-21"),               # 3% off
                 opp(4, amount=10000, close_date="2027-02-15"),               # 57 days off
                 opp(5, amount=10000, close_date="2026-12-20", account_id="A2"),
                 opp(6, amount=10000, close_date="2026-12-20", stage="Closed Lost")])
        self.assertEqual(flagged(a, "duplicate_deal"), ["O1", "O2"])

    def test_blank_amounts_are_not_duplicates(self):
        a = run([opp(1, amount=""), opp(2, amount="")])
        self.assertEqual(flagged(a, "duplicate_deal"), [])


class Docs(unittest.TestCase):
    def test_templates_have_headers_the_script_recognises(self):
        expect = {"opportunities.csv": ("opportunity", {"id", "stage", "amount", "close_date", "owner", "loss_reason"}),
                  "accounts.csv": ("account", {"id", "name", "domain", "parent_id", "lifecycle", "employees"}),
                  "contacts.csv": ("contact", {"id", "email", "account_id", "first_name", "last_name", "email_status",
                                         "last_activity"}),
                  "fields.csv": ("field", {"object", "field", "picklist_values"}),
                  "users.csv": ("user", {"id", "active"}),
                  "stages.csv": ("stage", {"stage", "order", "required_fields"}),
                  "contact_roles.csv": ("role", {"opportunity_id", "contact_id"}),
                  "field_owners.csv": ("owner_note", {"field", "owner"}),
                  "trusted_accounts.csv": ("trusted", {"account_id"})}
        for name, (kind, need) in expect.items():
            with open(os.path.join(TEMPLATES, name), newline="", encoding="utf-8") as fh:
                lines = fh.read().splitlines()
            self.assertEqual(len(lines), 1, f"{name} should be header-only")
            head = next(csv.reader(lines))
            found = da.columns([da.map_row({da.norm_header(h): "x" for h in head}, kind)], kind)
            self.assertTrue(need <= found, f"{name}: {need - found}")

    def test_prevention_rules_label_auto_close_as_pack_default(self):
        _, _, out = run_files({"opportunities": OPPS})
        line = [ln for ln in text(out, "prevention_rules.md").splitlines() if "Auto-close" in ln][0]
        self.assertIn("[pack default]", line)


if __name__ == "__main__":
    unittest.main()
