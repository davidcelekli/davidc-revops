#!/usr/bin/env python3
"""Tests for crm.py: the CSV round trip, and Salesforce and HubSpot through a fake transport (no network)."""

import csv
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crm  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "..", "..", "sample-data", "call_notes_records.csv")
COLS = {"Amount (ARR)": "amount", "Economic Buyer Name": "economic_buyer", "Competitor (main)": "competitor"}
TOKEN = "00Dtest!SECRET-token-value"


def text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.reader(fh))


class Csv(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_columns_from_aliases_and_config(self):
        cols = crm.CsvAdapter(SAMPLE, COLS).columns()
        self.assertEqual(cols["id"], "Opportunity ID")
        self.assertEqual(cols["amount"], "Amount (ARR)")
        self.assertEqual(cols["economic_buyer"], "Economic Buyer Name")
        self.assertNotIn("economic_buyer", crm.CsvAdapter(SAMPLE).columns())

    def test_round_trip(self):
        """Write, read back, and undo: changed cells change, everything else is identical, the export is untouched."""
        before = text(SAMPLE)
        ad = crm.CsvAdapter(SAMPLE, COLS)
        orig = ad.read()
        changes = [{"id": "OPP-1001", "field": "stage", "value": "Proposal"},
                   {"id": "OPP-1001", "field": "amount", "value": 48000},
                   {"id": "OPP-1003", "field": "economic_buyer", "value": "Martin Albrecht"}]
        res = ad.write(changes, os.path.join(self.tmp, "a"))
        self.assertEqual(len(res["written"]), 3)
        self.assertEqual(text(SAMPLE), before, "the export itself must never change")
        updated = os.path.join(self.tmp, "a", "records.updated.csv")
        back = crm.CsvAdapter(updated, COLS).read()
        self.assertEqual(back["OPP-1001"]["stage"], "Proposal")
        self.assertEqual(back["OPP-1001"]["amount"], "48000")
        self.assertEqual(back["OPP-1003"]["economic_buyer"], "Martin Albrecht")
        a, b = rows(SAMPLE), rows(updated)
        self.assertEqual(a[0], b[0])
        diff = [(i, j) for i in range(len(a)) for j in range(len(a[i])) if a[i][j] != b[i][j]]
        self.assertEqual(len(diff), 3)
        # The import file: ID plus the changed columns, in the CRM's own names, only the changed records.
        imp = rows(os.path.join(self.tmp, "a", "crm_import.csv"))
        self.assertEqual(imp[0], ["Opportunity ID", "Stage", "Amount (ARR)", "Economic Buyer Name"])
        self.assertEqual([r[0] for r in imp[1:]], ["OPP-1001", "OPP-1003"])
        # Undo from the updated file restores every value.
        undo = [{"id": c["id"], "field": c["field"], "value": orig[c["id"]][c["field"]]} for c in changes]
        crm.CsvAdapter(updated, COLS).write(undo, os.path.join(self.tmp, "b"))
        self.assertEqual(rows(os.path.join(self.tmp, "b", "records.updated.csv")), a)

    def test_profile_lists_picklist_values(self):
        prof = crm.CsvAdapter(SAMPLE, COLS).profile()
        self.assertEqual(prof["values"]["stage"]["Negotiation"], 3)
        self.assertIn("Commit", prof["values"]["forecast_category"])

    def test_missing_id_column(self):
        p = os.path.join(self.tmp, "x.csv")
        with open(p, "w") as fh:
            fh.write("Stage,Amount\nDemo,1\n")
        with self.assertRaises(crm.CRMError):
            crm.CsvAdapter(p).read()


class FakeHttp:
    """Records every call; answers from a table of (method, path prefix) -> (status, body)."""

    def __init__(self, table):
        self.table, self.calls = table, []

    def __call__(self, method, url, headers, body=None):
        self.calls.append((method, url, headers, body))
        for (m, prefix), resp in self.table.items():
            if m == method and prefix in url:
                return resp
        return 404, {"message": "not found"}


SF_DESCRIBE = {"fields": [
    {"name": "Id", "label": "Opportunity ID", "type": "id", "updateable": False},
    {"name": "Name", "label": "Name", "type": "string", "updateable": True},
    {"name": "StageName", "label": "Stage", "type": "picklist", "updateable": True, "picklistValues": [
        {"value": "Prospecting", "active": True}, {"value": "Proposal/Price Quote", "active": True},
        {"value": "Negotiation/Review", "active": True}, {"value": "Closed Won", "active": True},
        {"value": "Closed Lost", "active": True}, {"value": "Old", "active": False}]},
    {"name": "CloseDate", "label": "Close Date", "type": "date", "updateable": True},
    {"name": "Amount", "label": "Amount", "type": "currency", "updateable": True},
    {"name": "NextStep", "label": "Next Step", "type": "string", "updateable": True},
    {"name": "ForecastCategoryName", "label": "Forecast Category", "type": "picklist", "updateable": True,
     "picklistValues": [{"value": "Pipeline", "active": True}, {"value": "Commit", "active": True}, {"value": "Closed", "active": True},
                        {"value": "Omitted", "active": True}]},
    {"name": "Economic_Buyer__c", "label": "Economic Buyer", "type": "string", "custom": True, "updateable": True},
    {"name": "Champion__c", "label": "Champion", "type": "reference", "custom": True, "updateable": True},
    {"name": "Competitor_Rollup__c", "label": "Primary Competitor", "type": "string", "custom": True, "updateable": False, "calculated": True},
]}
SF_ID = "006000000000001AAA"
SF_ID2 = "006000000000002AAA"


class FakeSalesforce:
    """A tiny stateful Salesforce: versions, describe, GET and PATCH on Opportunity. `fail_on` makes one PATCH fail."""

    def __init__(self, records, fail_on=None):
        self.records, self.fail_on, self.calls = records, fail_on, []

    def __call__(self, method, url, headers, body=None):
        self.calls.append((method, url, headers, body))
        path = url.split(".com", 1)[1]
        if method == "GET" and path == "/services/data/":
            return 200, [{"version": "67.0"}, {"version": "68.0"}]
        if path.endswith("/sobjects/Opportunity/describe"):
            return 200, SF_DESCRIBE
        rid = path.split("/sobjects/Opportunity/", 1)[1].split("?")[0]
        if rid not in self.records:
            return 404, [{"message": "not found"}]
        if method == "GET":
            return 200, {"Id": rid, **self.records[rid]}
        if method == "PATCH":
            if rid == self.fail_on:
                return 400, [{"message": "FIELD_CUSTOM_VALIDATION_EXCEPTION"}]
            self.records[rid].update(body)
            return 204, None
        return 405, None


def sf_records():
    return {SF_ID: {"StageName": "Prospecting", "Amount": 40000.0, "CloseDate": "2026-12-31", "Economic_Buyer__c": None,
                    "NextStep": None, "ForecastCategoryName": "Pipeline", "Champion__c": None, "Competitor_Rollup__c": None},
            SF_ID2: {"StageName": "Negotiation/Review", "Amount": 90000.0, "CloseDate": "2026-12-15", "Economic_Buyer__c": "Rhea Mills",
                     "NextStep": "Legal review", "ForecastCategoryName": "Commit", "Champion__c": None, "Competitor_Rollup__c": None}}


class Salesforce(unittest.TestCase):
    ENV = {"SALESFORCE_INSTANCE_URL": "https://example.my.salesforce.com", "SALESFORCE_ACCESS_TOKEN": TOKEN}

    def test_reads_latest_version_describe_and_record(self):
        h = FakeSalesforce(sf_records())
        ad = crm.SalesforceAdapter({"Economic_Buyer__c": "economic_buyer"}, env=self.ENV, http=h)
        prof = ad.profile()
        self.assertEqual(prof["stages"], ["Prospecting", "Proposal/Price Quote", "Negotiation/Review", "Closed Won", "Closed Lost"])
        rec = ad.read([SF_ID])[SF_ID]
        self.assertEqual((rec["stage"], rec["amount"], rec["economic_buyer"]), ("Prospecting", "40000", ""))
        self.assertTrue(any("/services/data/v68.0/sobjects/Opportunity/describe" in c[1] for c in h.calls))
        self.assertTrue(all(c[2]["Authorization"] == "Bearer " + TOKEN for c in h.calls))

    def test_write_patches_writable_mapped_fields_only(self):
        h = FakeSalesforce(sf_records())
        ad = crm.SalesforceAdapter({"Champion__c": "champion", "Competitor_Rollup__c": "competitor"},
                                   env={**self.ENV, "SALESFORCE_API_VERSION": "v68.0"}, http=h)
        self.assertNotIn("champion", ad.writable())    # a lookup
        self.assertNotIn("competitor", ad.writable())  # a formula
        res = ad.write([{"id": SF_ID, "field": "stage", "value": "Closed Won"},
                        {"id": SF_ID, "field": "champion", "value": "Dana"},
                        {"id": SF_ID, "field": "competitor", "value": "Northwind"}])
        patch = [c for c in h.calls if c[0] == "PATCH"]
        self.assertEqual([c[3] for c in patch], [{"StageName": "Closed Won"}])
        self.assertEqual(len(res["written"]), 1)

    def test_a_failed_patch_reports_what_was_written(self):
        h = FakeSalesforce(sf_records(), fail_on=SF_ID2)
        ad = crm.SalesforceAdapter(env={**self.ENV, "SALESFORCE_API_VERSION": "v68.0"}, http=h)
        with self.assertRaises(crm.PartialWrite) as e:
            ad.write([{"id": SF_ID, "field": "stage", "value": "Closed Won"}, {"id": SF_ID2, "field": "stage", "value": "Closed Lost"}])
        self.assertEqual([c["id"] for c in e.exception.written], [SF_ID])

    def test_errors_are_reported_without_the_token(self):
        h = FakeHttp({("GET", "/sobjects/Opportunity/describe"): (401, [{"message": "Session expired or invalid"}])})
        ad = crm.SalesforceAdapter(env={**self.ENV, "SALESFORCE_API_VERSION": "v68.0"}, http=h)
        with self.assertRaises(crm.CRMError) as e:
            ad.profile()
        self.assertIn("401", str(e.exception))
        self.assertNotIn(TOKEN, str(e.exception))

    def test_needs_env_and_https(self):
        with self.assertRaises(crm.CRMError) as e:
            crm.SalesforceAdapter(env={})
        self.assertIn("SALESFORCE_INSTANCE_URL", str(e.exception))
        with self.assertRaises(crm.CRMError):
            crm.SalesforceAdapter(env={**self.ENV, "SALESFORCE_INSTANCE_URL": "http://example.com"})

    def test_rejects_ids_that_are_not_salesforce_ids(self):
        ad = crm.SalesforceAdapter(env={**self.ENV, "SALESFORCE_API_VERSION": "v68.0"}, http=FakeSalesforce(sf_records()))
        with self.assertRaises(crm.CRMError):
            ad.read(["../../sobjects/User"])


HS_PROPS = {"results": [
    {"name": "dealstage", "label": "Deal Stage", "type": "enumeration", "hubspotDefined": True},
    {"name": "pipeline", "label": "Pipeline", "type": "enumeration", "hubspotDefined": True},
    {"name": "closedate", "label": "Close Date", "type": "datetime", "hubspotDefined": True},
    {"name": "amount", "label": "Amount", "type": "number", "hubspotDefined": True},
    {"name": "hs_next_step", "label": "Next step", "type": "string", "hubspotDefined": True},
    {"name": "hs_manual_forecast_category", "label": "Forecast category", "type": "enumeration", "hubspotDefined": True,
     "options": [{"label": "Pipeline", "value": "PIPELINE"}, {"label": "Commit", "value": "COMMIT"},
                 {"label": "Closed won", "value": "CLOSED"}, {"label": "Omitted", "value": "OMIT"}]},
    {"name": "champion_name", "label": "Champion", "type": "string"},
    {"name": "economic_buyer", "label": "Economic buyer", "type": "string"},
    {"name": "hs_deal_score", "label": "Deal score", "type": "number", "hubspotDefined": True,
     "modificationMetadata": {"readOnlyValue": True}},
]}
HS_PIPES = {"results": [
    {"id": "default", "label": "Sales Pipeline", "stages": [
        {"id": "appointmentscheduled", "label": "Discovery", "displayOrder": 0, "metadata": {"isClosed": "false", "probability": "0.2"}},
        {"id": "contractsent", "label": "Negotiation", "displayOrder": 3, "metadata": {"isClosed": "false", "probability": "0.8"}},
        {"id": "closedwon", "label": "Closed Won", "displayOrder": 5, "metadata": {"isClosed": "true", "probability": "1.0"}},
        {"id": "closedlost", "label": "Closed Lost", "displayOrder": 6, "metadata": {"isClosed": "true", "probability": "0.0"}}]},
    {"id": "renewals", "label": "Renewals", "stages": [
        {"id": "991", "label": "Negotiation", "displayOrder": 0, "metadata": {"isClosed": "false", "probability": "0.6"}},
        {"id": "992", "label": "Closed Won", "displayOrder": 1, "metadata": {"isClosed": "true", "probability": "1.0"}}]}]}


class FakeHubSpot:
    """A tiny stateful HubSpot on the 2026-09 paths: properties, pipelines, GET and PATCH on deals (0-3)."""

    def __init__(self, records, fail_on=None):
        self.records, self.fail_on, self.calls = records, fail_on, []

    def __call__(self, method, url, headers, body=None):
        self.calls.append((method, url, headers, body))
        path = url.replace("https://api.hubapi.com", "")
        if path == "/crm/properties/2026-09/0-3":
            return 200, HS_PROPS
        if path == "/crm/pipelines/2026-09/0-3":
            return 200, HS_PIPES
        if path.startswith("/crm/objects/2026-09/0-3/"):
            rid = path.split("/0-3/", 1)[1].split("?")[0]
            if rid not in self.records:
                return 404, {"message": "not found"}
            if method == "GET":
                return 200, {"id": rid, "properties": dict(self.records[rid])}
            if method == "PATCH":
                if rid == self.fail_on:
                    return 400, {"message": "Property values were not valid"}
                self.records[rid].update(body["properties"])
                return 200, {"id": rid}
        return 404, {"message": "not found"}


def hs_records():
    return {"123": {"dealstage": "appointmentscheduled", "pipeline": "default", "closedate": "2026-12-31T00:00:00Z", "amount": "40000",
                    "champion_name": None, "economic_buyer": None, "hs_next_step": None, "hs_manual_forecast_category": "PIPELINE"},
            "456": {"dealstage": "991", "pipeline": "renewals", "closedate": "2026-12-15T00:00:00Z", "amount": "90000",
                    "champion_name": None, "economic_buyer": "Rhea Mills", "hs_next_step": "Legal review",
                    "hs_manual_forecast_category": "COMMIT"}}


class HubSpot(unittest.TestCase):
    ENV = {"HUBSPOT_ACCESS_TOKEN": TOKEN}

    def test_reads_labels_and_writes_internal_values(self):
        h = FakeHubSpot(hs_records())
        ad = crm.HubSpotAdapter({"champion_name": "champion"}, env=self.ENV, http=h)
        rec = ad.read(["123"])["123"]
        self.assertEqual((rec["stage"], rec["close_date"], rec["champion"], rec["forecast_category"]),
                         ("Discovery", "2026-12-31", "", "Pipeline"))
        ad.write([{"id": "123", "field": "stage", "value": "Closed Won"}, {"id": "123", "field": "close_date", "value": "2027-01-15"},
                  {"id": "123", "field": "champion", "value": "Dana Ortiz"},
                  {"id": "123", "field": "forecast_category", "value": "Closed won"}])
        body = [c for c in h.calls if c[0] == "PATCH"][0][3]
        self.assertEqual(body, {"properties": {"dealstage": "closedwon", "closedate": "2027-01-15T00:00:00.000Z",
                                               "champion_name": "Dana Ortiz", "hs_manual_forecast_category": "CLOSED"}})
        self.assertTrue(all("/2026-09/" in c[1] for c in h.calls))

    def test_stage_is_written_in_the_deals_own_pipeline(self):
        h = FakeHubSpot(hs_records())
        ad = crm.HubSpotAdapter(env=self.ENV, http=h)
        self.assertEqual(ad.read(["456"])["456"]["stage"], "Negotiation")
        ad.write([{"id": "456", "field": "stage", "value": "Closed Won"}])
        self.assertEqual(h.records["456"]["dealstage"], "992")  # the Renewals pipeline's Closed Won, not the default one

    def test_read_only_property_is_not_writable(self):
        ad = crm.HubSpotAdapter({"hs_deal_score": "amount"}, env=self.ENV, http=FakeHubSpot(hs_records()))
        self.assertNotIn("amount", ad.writable())

    def test_profile_lists_stages_and_forecast_categories(self):
        prof = crm.HubSpotAdapter(env=self.ENV, http=FakeHubSpot(hs_records())).profile()
        self.assertEqual(prof["stages"], ["Discovery", "Negotiation", "Closed Won", "Closed Lost"])
        self.assertEqual(list(prof["values"]["forecast_category"]), ["Pipeline", "Commit", "Closed won", "Omitted"])

    def test_unknown_stage_or_option_is_refused(self):
        ad = crm.HubSpotAdapter(env=self.ENV, http=FakeHubSpot(hs_records()))
        with self.assertRaises(crm.CRMError):
            ad.write([{"id": "123", "field": "stage", "value": "Won-ish"}])
        with self.assertRaises(crm.CRMError):
            ad.write([{"id": "123", "field": "forecast_category", "value": "Maybe"}])

    def test_needs_token_from_env(self):
        with self.assertRaises(crm.CRMError) as e:
            crm.HubSpotAdapter(env={})
        self.assertIn("HUBSPOT_ACCESS_TOKEN", str(e.exception))


if __name__ == "__main__":
    unittest.main()
