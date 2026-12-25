#!/usr/bin/env python3
"""Audit CRM data quality from exports: score it, list every issue, rank the fixes, and propose
rules that stop the issues coming back. Read-only: reads files, writes a report folder.

Standard library only (openpyxl for .xlsx if installed). No network. Never writes to a CRM;
merges come out as proposals with a rollback file.

    python3 data_audit.py --opportunities opps.csv [--accounts accounts.csv] \
        [--contacts contacts.csv] [--fields fields.csv] [--users users.csv] [--stages stages.csv] \
        [--contact-roles roles.csv] [--field-owners owners.csv] [--trusted trusted_accounts.csv] \
        [--config config.json] [--previous earlier-audit/] [--as-of 2026-11-30] \
        [--automations automations.csv] [--automation-runs runs.csv] [--stage-requirements stage_reqs.csv] \
        --out data-audit/

The last three, and description / last_used columns on the field list and parent_name on accounts, are
optional governance inputs; without them every output is exactly what it was before they existed.

Writes to --out:
  report.md                 scorecard, top issues, fix plan, prevention rules, recommendation candidates
  issues.csv                one row per issue: record, object, check, severity, amount at risk, owner
  fix_plan.csv              fixes ranked by open amount x stage weight / effort
  prevention_rules.md       validation rules, required-at-stage fields, scheduled sweeps, field owners
  data_dictionary_draft.csv one row per field, to finish by hand
  merge_proposals.csv       duplicate groups: survivor, records to merge, reason (proposals only)
  merge_rollback.csv        original values of every record a merge would touch
  archive_proposals.csv     contacts with no activity for a year (proposals only)
  audit_summary.json        the numbers behind the report

Any check whose input is missing is reported as "not assessed", never guessed. Email addresses
are masked to their domain in every output. Exit codes: 0 ok, 1 bad input.
"""

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its sibling, also under python -I
import date_order as dates_rule  # noqa: E402
import close_export  # noqa: E402
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

ALIASES = {
    # names are matched after normalising headers (lowercase, non-alphanumerics to "_"), so "OwnerId" is
    # "ownerid" and "Deal owner" is "deal_owner". Salesforce and HubSpot export names are included.
    "opportunity": {
        "id": ["opportunity_id", "opp_id", "deal_id", "id", "record_id", "opportunityid", "hs_object_id"],
        "name": ["opportunity_name", "deal_name", "name", "dealname"],
        "account_id": ["account_id", "accountid", "company_id", "associated_company_id", "associated_company_ids",
                       "associated_company", "lead_id"],
        "owner": ["owner", "owner_id", "ownerid", "opportunity_owner", "owner_name", "deal_owner", "hubspot_owner",
                  "hubspot_owner_id", "rep", "user_name"],
        "stage": ["stage", "stage_name", "deal_stage", "stagename", "dealstage", "status_label"],
        "amount": ["amount", "opportunity_amount", "deal_amount", "value"],
        "close_date": ["close_date", "closedate", "expected_close_date", "date_won"],
        "created_date": ["created_date", "createddate", "created_at", "create_date", "createdate",
                         "date_created"],
        "last_activity": ["last_activity_date", "last_activity", "lastactivitydate", "last_contacted",
                          "notes_last_updated"],
        "last_modified": ["last_modified_date", "last_modified", "lastmodifieddate", "updated_at",
                          "systemmodstamp", "date_updated"],
        "stage_entered": ["stage_entered_date", "last_stage_change_date", "stage_change_date",
                          "laststagechangedate"],
        "next_step": ["next_step", "nextstep", "next_steps", "hs_next_step"],
        "next_step_date": ["next_step_date", "next_step_due"],
        "is_closed": ["is_closed", "closed", "isclosed", "is_closed_won_or_lost"],
        "is_won": ["is_won", "won", "iswon", "is_closed_won"],
        "status": ["status", "outcome", "deal_status", "status_type"],
        "probability": ["probability", "probability_pct", "win_probability", "deal_probability"],
        "push_count": ["push_count", "close_date_push_count", "push_counter", "pushes", "pushcount"],
        "loss_reason": ["loss_reason", "lost_reason", "closed_lost_reason", "reason_lost", "loss_reason_c",
                        "closedlostreason"],
    },
    "account": {
        "id": ["account_id", "id", "company_id", "record_id", "accountid"],
        "name": ["account_name", "company_name", "company", "name"],
        "domain": ["domain", "website", "company_domain", "company_domain_name", "website_url", "url"],
        "parent_id": ["parent_id", "parent_account_id", "parentid", "parent_company", "parent_company_id"],
        "owner": ["owner", "owner_id", "ownerid", "account_owner", "owner_name", "company_owner", "hubspot_owner",
                  "hubspot_owner_id"],
        "country": ["country", "billing_country", "billingcountry", "hq_country", "country_region"],
        "created_date": ["created_date", "createddate", "created_at", "create_date", "createdate"],
        "lifecycle": ["lifecycle_stage", "lifecyclestage", "type", "account_type", "customer_status",
                      "customer_type", "relationship", "status"],
        "size_band": ["size_band", "employee_band", "company_size", "employee_range", "size"],
        "employees": ["employees", "numberofemployees", "number_of_employees", "employee_count", "headcount"],
        "revenue": ["annual_revenue", "annualrevenue", "revenue"],
        # a parent named in text with no parent link (governance; only checked when the column exists)
        "parent_name": ["parent_name", "parent_account_name", "parent_account", "ultimate_parent",
                        "ultimate_parent_name", "ultimate_parent_account", "parent_company_name",
                        "global_ultimate_parent"],
    },
    "contact": {
        "id": ["contact_id", "lead_id", "id", "record_id", "contactid"],
        "email": ["email", "email_address"],
        "account_id": ["account_id", "accountid", "company_id", "associated_company_id", "associated_company_ids",
                       "associated_company"],
        "owner": ["owner", "owner_id", "ownerid", "contact_owner", "owner_name", "hubspot_owner",
                  "hubspot_owner_id"],
        "created_date": ["created_date", "createddate", "created_at", "create_date", "createdate"],
        "first_name": ["first_name", "firstname", "given_name"],
        "last_name": ["last_name", "lastname", "surname", "family_name"],
        "name": ["name", "full_name", "contact_name"],
        "email_status": ["email_status", "bounce_status", "email_bounce_status", "email_deliverability",
                         "email_bounced", "hasbounced", "is_email_bounced"],
        "last_activity": ["last_activity_date", "lastactivitydate", "last_activity", "last_engagement_date",
                          "last_contacted", "notes_last_contacted"],
        "lead_source": ["lead_source", "leadsource", "original_source", "hs_analytics_source", "signup_source",
                        "acquisition_source", "source"],
        "signup_date": ["signup_date", "signed_up_at", "sign_up_date", "signup_at", "trial_start_date", "workspace_created_at"],
    },
    "field": {
        "object": ["object", "entity", "sobject", "object_name"],
        "field": ["field", "field_name", "api_name", "name"],
        "label": ["label", "field_label"],
        "type": ["type", "field_type", "data_type"],
        "required": ["required", "is_required"],
        "created_date": ["created_date", "createddate", "created_at"],
        "picklist_values": ["picklist_values", "allowed_values", "values"],
        "fill_count": ["fill_count", "filled_count", "populated_count"],
        "fill_rate": ["fill_rate", "fill_pct", "populated_pct"],
        "owner": ["owner", "field_owner"],
        "source_system": ["source_system", "source", "system_of_record"],
        "used_in": ["used_in_reports", "report_count", "usage_count", "used_in"],
        "definition": ["definition", "description", "help_text"],
        "last_used": ["last_used", "last_used_date", "last_populated", "last_populated_date", "last_value_change",
                      "last_written"],
    },
    "user": {
        "id": ["user_id", "id", "owner_id", "ownerid"],
        "name": ["name", "user_name", "full_name", "user", "owner_name"],
        "active": ["active", "is_active", "isactive", "status", "user_status"],
        "role": ["role", "title"],
    },
    "stage": {
        "stage": ["stage", "stage_name", "name", "masterlabel", "label"],
        "order": ["order", "sort_order", "position", "stage_order", "sortorder", "display_order"],
        "probability": ["probability", "probability_pct", "win_probability", "defaultprobability"],
        "is_closed": ["is_closed", "closed", "isclosed"],
        "is_won": ["is_won", "won", "iswon"],
        "required_fields": ["required_fields", "fields_required", "required"],
    },
    "role": {
        "opportunity_id": ["opportunity_id", "opp_id", "deal_id", "opportunityid"],
        "contact_id": ["contact_id", "lead_id", "contactid"],
        "role": ["role", "contact_role"],
    },
    "owner_note": {
        "object": ["object", "entity"],
        "field": ["field", "field_name", "api_name"],
        "owner": ["owner", "field_owner"],
        "source_system": ["source_system", "source", "system_of_record"],
    },
    # governance inputs (optional): validation rules and automations, their run log, stage requirements
    "automation": {
        "name": ["name", "automation", "automation_name", "rule_name", "flow_name", "workflow_name", "api_name",
                 "developer_name", "label"],
        "object": ["object", "sobject", "entity", "object_name", "trigger_object"],
        "type": ["type", "automation_type", "kind", "process_type"],
        "active": ["active", "is_active", "isactive", "status", "enabled"],
        "last_modified": ["last_modified", "last_modified_date", "lastmodifieddate", "modified_at", "updated_at",
                          "changed_at"],
        "modified_by": ["modified_by", "last_modified_by", "lastmodifiedby", "lastmodifiedbyid", "updated_by",
                        "changed_by"],
        "owner": ["owner", "automation_owner", "business_owner"],
        "tested": ["tested", "is_tested", "test_passed", "sandbox_tested", "tested_in_sandbox"],
        "change_record": ["change_record", "change_record_id", "change_id", "change_ticket", "ticket", "ticket_id",
                          "change_request"],
    },
    "automation_run": {
        "automation": ["automation", "automation_name", "name", "flow", "flow_name", "workflow", "rule"],
        "run_at": ["run_at", "ran_at", "started_at", "start_time", "timestamp", "run_date", "date", "created_date"],
        "status": ["status", "result", "outcome", "run_status"],
    },
    "stage_req": {
        "stage": ["stage", "stage_name", "name"],
        "required_fields": ["required_fields", "fields_required", "required"],
        "exit_criteria": ["exit_criteria", "exit_criterion", "criteria_to_exit", "exit_rule"],
        "control": ["control", "control_level", "enforcement", "enforced", "tier"],
    },
    # optional: one row per deal per stage visit, for won deals' time in each stage
    "stage_history": {
        "opportunity_id": ["opportunity_id", "opp_id", "deal_id", "opportunityid"],
        "stage": ["stage", "stage_name", "to_stage", "new_stage", "stagename"],
        "entered": ["entered_date", "entered", "entered_at", "stage_entered", "start_date", "from_date",
                    "created_date"],
        "exited": ["exited_date", "exited", "exited_at", "exit_date", "left_date", "end_date", "to_date"],
    },
    "trusted": {
        "account_id": ["account_id", "id"],
        "domain": ["domain", "website"],
        "industry": ["industry"],
        "employees": ["employees", "headcount", "employee_count"],
        "country": ["country", "billing_country"],
    },
}

FREE_MAIL = ["gmail.com", "googlemail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com", "msn.com",
             "aol.com", "icloud.com", "me.com", "proton.me", "protonmail.com", "gmx.com", "gmx.de", "web.de",
             "mail.com", "yandex.com", "zoho.com"]
LEGAL_SUFFIXES = ["inc", "incorporated", "ltd", "limited", "llc", "llp", "lp", "plc", "gmbh", "ag", "sa", "sas",
                  "sarl", "bv", "nv", "pty", "corp", "corporation", "co", "company"]
# second-level labels under a two-letter country code (x.co.uk, x.ne.jp, x.nhs.uk). Not the full public
# suffix list: rarer registries (some .us localities, private suffixes) can still be cut too short.
SECOND_LEVEL = {"co", "com", "org", "net", "ac", "gov", "edu", "ltd", "plc", "ne", "or", "go", "govt", "nhs", "mil",
                "sch", "gob", "gouv", "nic"}
# hosts shared by many companies: a profile or shop page on one of these is not the company's own domain
PLATFORM_DOMAINS = ["linkedin.com", "facebook.com", "fb.com", "instagram.com", "twitter.com", "x.com", "youtube.com",
                    "tiktok.com", "pinterest.com", "myshopify.com", "shopify.com", "github.io", "github.com",
                    "gitlab.io", "sites.google.com", "business.site", "wordpress.com", "blogspot.com", "blogger.com",
                    "wixsite.com", "wix.com", "squarespace.com", "notion.site", "notion.so", "webflow.io",
                    "carrd.co", "netlify.app", "vercel.app", "herokuapp.com", "weebly.com", "medium.com",
                    "substack.com", "linktr.ee", "godaddysites.com", "yolasite.com", "jimdosite.com",
                    "strikingly.com", "bigcartel.com", "etsy.com", "amazon.com", "ebay.com", "yelp.com",
                    "crunchbase.com", "glassdoor.com", "angel.co", "wellfound.com", "bit.ly"]
SELLER_ACTIVITY = re.compile(r"\b(sent|called|emailed|contacted|scheduled|booked|delivered|given|done|held|"
                             r"completed|follow[- ]?up)\b", re.I)
CORE_FIELDS = {"amount", "stage", "close_date", "next_step", "owner", "account_id", "email", "domain"}

DEFAULTS = {
    "free_mail_domains": FREE_MAIL,
    "legal_suffixes": LEGAL_SUFFIXES,
    "platform_domains": PLATFORM_DOMAINS,
    "name_similarity": 0.92,          # Jaro-Winkler, picklist spelling variants only [pack default]
    "name_similarity_no_domain": 0.97,  # accounts with no domain on either side [pack default]
    "stale_days": 30,                 # HG Insights [vendor]; sources ranged 14-45
    "stage_median_multiple": 2.0,     # "aged (flag)": [pack default], same label as revops-pipeline-health-forecast
    "min_deals_for_stage_median": 5,  # [pack default]
    "push_flag": 3,                   # [pack default]
    "default_required": {"close_date": 1, "amount": 2, "next_step": 2},  # field -> from open-stage rank
    "won_required": ["account_id", "owner", "amount", "close_date"],      # on closed-won deals [pack default]
    "account_required": ["name", "domain", "owner"],                      # [pack default]
    "contact_required": ["email", "account_id"],                          # [pack default]
    "late_stage_probability": 50,     # [pack default]
    "min_contact_roles": 2,           # HG Insights [vendor]
    "max_open_stages": 8,             # [pack default]
    "min_stage_share": 0.02,          # [pack default]
    "stage_window_days": 365,         # [pack default]
    "min_deals_for_stage_share": 50,  # [pack default]
    "placeholder_share": 0.20,        # [pack default]
    # dates a system or an import writes when the real one is missing; any date before the first or after the
    # last year below is treated the same way [pack default]
    "placeholder_dates": ["1900-01-01", "1970-01-01", "2099-12-31", "9999-12-31"],
    "placeholder_date_years": [1901, 2098],
    "placeholder_values": ["other", "unknown", "n/a", "na", "none", "-", "tbd", "not specified"],
    "underused_fill": 0.05,           # [pack default]
    "new_field_days": 183,            # Salesforce cleanup module [company]
    "auto_close_days": 90,            # [pack default], after Rework's 90-day "not updated" signal
    "accuracy_number_tolerance": 0.10,  # [pack default]
    "duplicate_deal_amount_pct": 0.01,  # [pack default]
    "duplicate_deal_days": 30,        # [pack default]
    "indicative_checks_share": 0.5,   # score "indicative only" below this share of checks run [pack default]
    "indicative_min_records": 30,     # ... or below this many records [pack default]
    "decimal_separator": "",          # "," or "." to override detection
    "loss_reason_placeholders": ["other", "others", "n/a", "na", "-", "--", "unknown", "none", "tbd", ".",
                                 "not specified", "no reason", "misc"],
    "loss_reason_share": 0.20,        # recommend a fix above this share of lost deals [pack default]
    "merge_size_ratio": 3.0,          # employees or revenue differing by more: review, don't merge [pack default]
    "role_mailboxes": ["info", "sales", "support", "admin", "administrator", "office", "contact", "hello", "hi",
                       "enquiries", "inquiries", "enquiry", "billing", "accounts", "accounting", "finance", "hr",
                       "jobs", "careers", "recruiting", "marketing", "team", "help", "helpdesk", "noreply",
                       "no-reply", "donotreply", "webmaster", "postmaster", "hostmaster", "abuse", "security",
                       "press", "media", "service", "orders", "reception", "legal", "privacy", "procurement",
                       "purchasing", "ops", "operations", "general", "mail", "all", "everyone"],
    "junk_words": ["test", "testing", "tester", "asdf", "qwerty", "dummy", "fake", "sample", "placeholder",
                   "xxx", "xxxx", "aaa", "zzz", "foo", "bar", "noname", "nobody"],
    "junk_domains": ["example.com", "example.org", "example.net", "test.com", "domain.com", "email.com",
                     "mailinator.com", "invalid"],
    "inactive_contact_days": 365,     # archive candidates [pack default]
    "never_lose_fields": ["opt_out", "optout", "optedout", "opted_out", "do_not_call", "donotcall",
                          "do_not_email", "donotemail", "consent", "unsubscribed", "unsubscribe", "gdpr"],
    "stage_order": [],
    # A child account may have its own owner (RevOps wiki, connective/data-model.md). Set true only if your
    # policy is that children follow the parent's owner; then a differing owner is flagged.
    "child_owner_follows_parent": False,
    # Values that fill a required field without answering it (RevOps wiki, metrics/stage-field-completeness.md,
    # after Kellogg [practitioner]); a required field holding one counts as blank.
    "required_placeholders": ["tbd", "tba", "n/a", "na", "-", "--", "?", ".", "x", "unknown", "none", "todo",
                              "pending", "not specified"],
    # Open deals older (as-of minus created) than this multiple of the median won cycle (created to close) are
    # aged: "older than twice the usual sales cycle" (RevOps wiki, failure-modes/stale-pipeline.md, after
    # Salesloft [vendor]; templates/validation-rule-catalogue.md OPP-R02 "times the median cycle"; median per
    # metrics/sales-cycle-length.md). Needs min_won_for_age won deals with both dates.
    "won_cycle_multiple": 2.0,
    # Days in the current stage past this percentile of won deals' time in that stage are aged (wiki
    # stale-pipeline.md, after Revspire [vendor]). A time-in-stage rule: runs only with a stage-history export
    # (--stage-history) and min_won_for_age won deals per stage; never applied to whole-deal age.
    "won_stage_percentile": 75,
    "min_won_for_age": 5,
    "duplicate_new_days": 30,          # window for the new-record duplicate rate (wiki duplicate-record-rate.md)
    # Product-led: sign-up contacts not yet matched to a company stay unlinked and aren't orphans
    # (RevOps wiki, connective/data-model.md, after Salesforce Trailhead and PostHog).
    "unmatched_contacts_expected": False,
    # "" (detect from contact sources), "plg", "hybrid" or "sales-led". Product-led: contacts with no account are a
    # matching backlog, not orphans (RevOps wiki, connective/data-model.md, segments/plg.md). Detected as plg when
    # at least plg_signup_share of contacts come from self-serve sign-ups [pack default].
    "motion": "",
    "plg_signup_share": 0.5,
    # One account holding more child records than this is a catch-all (Salesforce data skew; Trailhead [company]).
    "catch_all_children": 10000,
    # "" (none), "smb", "early-stage", "mid-market" or "enterprise": sets max_open_stages unless you set it.
    "segment": "",
}

# RevOps wiki: early-stage about five stages (First Round), enterprise 6-8 (GitLab, Gong); SMB short cycles.
SEGMENT_MAX_STAGES = {"smb": 5, "early-stage": 5, "mid-market": 8, "enterprise": 8}

# check -> (label, dimension or None for field/config level, effort S/M/L, fix owner)
CHECKS = {
    "duplicate_account": ("Duplicate accounts", "uniqueness", "M", "RevOps"),
    "duplicate_contact": ("Duplicate contacts", "uniqueness", "S", "RevOps"),
    "duplicate_id": ("Duplicate record IDs", "uniqueness", "M", "CRM admin"),
    "duplicate_deal": ("Likely duplicate deals", "uniqueness", "S", "sales managers"),
    "required_field_blank": ("Required fields left blank", "completeness", "S", "reps, chased by sales managers"),
    "no_next_step": ("No next step where one is required", "completeness", "S", "reps, chased by sales managers"),
    "zero_amount": ("Zero or blank amount where one is required", "completeness", "S",
                    "reps, chased by sales managers"),
    "past_close_date": ("Open deals with a past close date", "timeliness", "S", "reps, chased by sales managers"),
    "stale_deal": ("Stale deals", "timeliness", "S", "sales managers"),
    "repeat_pushes": ("Close date pushed repeatedly", "timeliness", "S", "sales managers"),
    "picklist_sprawl": ("Picklist values outside the list or misspelt", "validity", "M", "CRM admin"),
    "single_threaded": ("Single-threaded late-stage deals", "integrity", "M", "reps, chased by sales managers"),
    "orphan": ("Orphan records and inactive owners", "integrity", "S", "sales managers and RevOps"),
    "account_hierarchy": ("Account hierarchy gaps", "integrity", "M", "RevOps"),
    "stage_design": ("Too many, unused or activity-named stages", None, "L", "RevOps and sales leader"),
    "unused_field": ("Unused and underused fields", None, "M", "CRM admin"),
    "field_ownership": ("Fields with no owner or source system", None, "S", "RevOps lead"),
    "unreadable_value": ("Dates and amounts that can't be read", "validity", "S", "CRM admin"),
    "placeholder_date": ("Placeholder dates standing in for a missing one", "validity", "S", "CRM admin"),
    "lost_without_reason": ("Closed-lost deals with no real loss reason", "completeness", "S",
                            "reps, chased by sales managers"),
    "invalid_email": ("Malformed contact emails", "validity", "S", "RevOps"),
    "role_mailbox": ("Role mailboxes stored as contacts", "validity", "S", "RevOps"),
    "junk_record": ("Test or junk contact records", "validity", "S", "RevOps"),
    "email_domain_mismatch": ("Contact email domain differs from the account's", "integrity", "S", "RevOps"),
    "bounced_email": ("Hard-bounced contact emails", "validity", "S", "marketing ops"),
    "inactive_contact": ("Contacts with no activity in a year or more", "timeliness", "S", "RevOps"),
    # governance checks: field, automation and stage set-up; each runs only on its own optional file or column
    "undocumented_field": ("Fields with no description", None, "M", "RevOps lead"),
    "duplicate_meaning_field": ("Fields that repeat another field's meaning", None, "M", "CRM admin"),
    "catch_all_picklist": ("Picklists that offer a catch-all value", None, "S", "CRM admin"),
    "untested_automation_change": ("Automation changes with no change record or test", None, "M", "RevOps"),
    "automation_departed_owner": ("Automations owned by departed or unknown users", None, "S", "RevOps"),
    "automation_failure": ("Automations failing or idle", None, "M", "RevOps"),
    "stage_requirements": ("Stages with no requirements or exit criteria, unenforced, or named as a status",
                           None, "L", "RevOps and sales leader"),
}
# Checks that need governance metadata. When their input is absent they are silent: not "not assessed", so a run
# without the new files writes exactly what it wrote before.
GOVERNANCE_CHECKS = ("undocumented_field", "duplicate_meaning_field", "catch_all_picklist", "untested_automation_change",
                     "automation_departed_owner", "automation_failure", "stage_requirements")
# Their thresholds. Kept out of DEFAULTS so the summary's config is unchanged; set any of them in the config.
GOV_DEFAULTS = {
    "field_governance": False,        # run the label-based field checks on a field list without new columns
    "stage_governance": False,        # check stage names for statuses without a stage-requirements file
    "field_unused_days": 365,         # a field not written for this long is unused [pack default]
    "automation_change_days": 90,     # changes in the last quarter (RevOps wiki: "pull the change history for the
                                      # last quarter", untested-automation-changes.md)
    "automation_error_days": 7,       # HubSpot's "errors in the last 7 days" filter [vendor product window]
    "automation_idle_days": 90,       # HubSpot's "idle for 90 days" filter [vendor product window]
    "catch_all_values": ["other", "others", "misc", "miscellaneous", "unknown", "n/a", "na", "none", "tbd",
                         "general", "not specified", "various", "-"],
}
# A stage value that is a working state, not buyer progress (RevOps wiki, stage-and-status-mixed.md, after HubSpot's
# lead status values) [pack default list]
STATUS_STAGE = re.compile(r"\b(on[\s_-]?hold|hold|paused?|stalled|parked|dormant|nurtur\w*|recycl\w*|"
                          r"attempt\w*|connected|no[\s_-]?response|unresponsive|bad[\s_-]?timing|waiting|"
                          r"inactive|cold|re-?engage\w*)\b", re.I)
# automation run status: an error, a run stopped on purpose (a condition or rule working as designed), or success
FAILED_RUN = re.compile(r"\b(error\w*|fail\w*|fault\w*|exception|abort\w*|crash\w*)", re.I)
SKIPPED_RUN = re.compile(r"\b(skip\w*|stopped|filtered|condition\w*|not met|cancel\w*|blocked|no action)", re.I)
OK_RUN = re.compile(r"\b(success\w*|succeeded|complete\w*|ok|done|finished|passed|ran)\b", re.I)


def enforced(control):
    """A stage requirement's control level that the CRM enforces: a hard block or a warning (validation rule,
    pipeline rule). 'Shown', 'guidance', 'report', 'none' or blank only display it."""
    c = (control or "").strip().lower()
    if not c or re.search(r"\b(not|no|none|shown|show|display\w*|guid\w*|optional|report\w*|path|false)\b", c):
        return False
    return bool(re.search(r"hard|block|required|validation|warn|rule|enforc|^(yes|y|true)$", c))


# seller activities the older stage-name rule misses (Kellogg: demo is not a stage) [pack default list]
MORE_ACTIVITY = re.compile(r"\b(demo|demos|presentation|meeting|call|trial started)\b", re.I)
# a field label with these words removed names the same thing ("Segment", "Segment 2", "Legacy Segment")
FIELD_QUALIFIERS = re.compile(r"\b(old|new|legacy|deprecated|copy|backup|temp|tmp|dnu|do not use|v\d+|\d+|c)\b")
DIMENSIONS = ["completeness", "uniqueness", "validity", "timeliness", "integrity"]
# deal checks that examine open deals only (scores use open deals as their denominator)
OPEN_ONLY = {"required_field_blank", "no_next_step", "zero_amount", "past_close_date", "stale_deal",
             "repeat_pushes", "single_threaded", "orphan"}
EFFORT_N = {"S": 1, "M": 2, "L": 3}
SEV_RANK = {"high": 0, "medium": 1, "low": 2}
# record-level checks that apply to each object, for the "checks run" share
OBJECT_CHECKS = {
    "opportunity": ["duplicate_id", "duplicate_deal", "required_field_blank", "no_next_step", "zero_amount",
                    "past_close_date", "stale_deal", "repeat_pushes", "picklist_sprawl", "single_threaded", "orphan",
                    "unreadable_value", "placeholder_date", "lost_without_reason"],
    "account": ["duplicate_account", "duplicate_id", "required_field_blank", "picklist_sprawl", "orphan",
                "account_hierarchy", "unreadable_value"],
    "contact": ["duplicate_contact", "duplicate_id", "required_field_blank", "picklist_sprawl", "orphan",
                "unreadable_value", "placeholder_date", "invalid_email", "role_mailbox", "junk_record", "email_domain_mismatch",
                "bounced_email", "inactive_contact"],
}
KEY_COLUMNS = {n for kind in ALIASES.values() for canon, names in kind.items()
               if canon == "id" or canon.endswith("_id") for n in names} | {
    "record_id", "survivor_id", "merge_ids", "group_id", "fingerprint", "linked_key"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+'-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")


# ---------- input ----------

def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def read_csv_rows(path, heads=None):
    """Rows as {normalised header: text}. Each line is read as UTF-8 (a BOM is fine), and only a line that
    isn't UTF-8 falls back to Windows-1252, as Excel saves it; the count is noted. `heads` collects the
    export's own header for each normalised one."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    if b"\x00" in raw[:4096]:   # Python 3.13's csv reads NUL bytes without an error
        raise InputError(f"{os.path.basename(path)}: has NUL bytes, so it is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
    lines, fallback = [], 0
    for b in raw.splitlines(keepends=True):
        try:
            lines.append(b.decode("utf-8"))
        except UnicodeDecodeError:
            try:
                lines.append(b.decode("cp1252"))
            except UnicodeDecodeError:
                raise InputError(f"{os.path.basename(path)} is not UTF-8 or Windows-1252 text; save it as CSV UTF-8 "
                                 "and re-run")
            fallback += 1
    reader = csv.DictReader(io.StringIO("".join(lines), newline=""))
    try:
        data = [{norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
    except csv.Error as e:
        raise InputError(f"{os.path.basename(path)}: not a readable CSV ({e}); a file with NUL bytes is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
    if heads is not None:
        heads.update({norm_header(h): h for h in reader.fieldnames or [] if h})
    if fallback:
        READ_NOTES.append(f"{os.path.basename(path)}: {fallback} of {len(lines)} lines were read as Windows-1252 "
                          "(they aren't UTF-8). Check that accented names on those lines look right; saving the "
                          "export as CSV UTF-8 avoids this.")
    return data


def read_table(path, kind):
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            sys.exit(f"{path}: reading .xlsx needs openpyxl (pip install openpyxl), or save as CSV")
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        head = [norm_header(str(h)) for h in rows[0]]
        HEADERS.setdefault(kind, {}).update({norm_header(str(h)): str(h) for h in rows[0] if h is not None})
        data = [{head[i]: ("" if v is None else str(v)).strip() for i, v in enumerate(r)} for r in rows[1:]]
    else:
        data = read_csv_rows(path, HEADERS.setdefault(kind, {}))
    written = {norm_header(h): h for h in (LABELS.get("columns") or {})}
    ren = {h: ALIASES[kind][f][0] for h, f in rl.column_map(LABELS).items() if f in ALIASES[kind]}
    read = data
    if kind == "opportunity" and data:
        head = list(data[0])
        try:
            read, notes = close_export.convert(head, data, rl.pick_columns(head, ALIASES[kind], LABELS),
                                               rl.column_map(LABELS))
        except close_export.CloseExportError as e:
            raise InputError(f"{os.path.basename(path)}: {e}")
        READ_NOTES.extend(notes)
    if ren and data:   # the team's header is read as the standard one everywhere, in its own position
        head = set(data[0])
        ren = {h: std for h, std in ren.items() if h in head and std not in head}
        data, read = ([{ren.get(k, k): v for k, v in r.items()} for r in rows] for rows in (data, read))
        RENAMED.update({(kind, std): written.get(h, h) for h, std in ren.items()})
    recs = [map_row(r, kind) for r in read]
    for rec, r in zip(recs, data):
        rec["_raw"] = r   # the export's own cells: a rollback restores what the CRM held, cents included
    return recs


class InputError(Exception):
    """An input file the audit can't read; reported as a JSON error, not a traceback."""


READ_NOTES = []   # per-file reading notes (encoding fallback), cleared each run
HEADERS = {}      # kind -> {normalised header: the export's own header}, cleared each run


def export_header(kind, key):
    """The export's own header for a field as the audit holds it, so a rollback applies to the export."""
    return RENAMED.get((kind, key)) or HEADERS.get(kind, {}).get(key, key)


# The team's own column names and stage values (config "columns" and "stage_values"). Kept out of the
# config the summary records, so a run without them writes exactly what it always wrote.
LABELS = {}
STAGE_VALUES = {}
RENAMED = {}   # (kind, standard header) -> the team's own header, for the data dictionary


def map_row(raw, kind):
    rec = {}
    for canon, names in ALIASES[kind].items():
        for n in names:
            if raw.get(n, "") != "":
                rec[canon] = raw[n]
                break
    rec["_raw"] = raw
    return rec


def columns(rows, kind):
    """Canonical columns present in the file header (even if every value is blank)."""
    head = set()
    for r in rows:
        head.update(r["_raw"])
    return {c for c, names in ALIASES[kind].items() if any(n in head for n in names)}


CURRENCY_RE = re.compile(r"(?i)^\s*(usd|eur|gbp|cad|aud|chf|nzd|sek|nok|dkk|jpy)\s*|"
                         r"\s*(usd|eur|gbp|cad|aud|chf|nzd|sek|nok|dkk|jpy)\s*$")


# A$, C$, US$ ...: the prefixed dollar signs the renewals skill reads; other letters before $ stay and fail to read
PREFIXED_DOLLAR_RE = re.compile(r"(?i)(?<![A-Za-z])(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$")


def number_text(v):
    """The bare number text: currency codes and symbols (A$ and the other prefixed dollars too), spaces and
    apostrophe grouping removed."""
    s = PREFIXED_DOLLAR_RE.sub("$", CURRENCY_RE.sub("", str(v)))
    return re.sub(r"[\s\u00a0\u202f'’$€£¥₩]", "", s)


def amount_style(s):
    """'eu' (decimal comma), 'us' (decimal point) or None, from one bare number's own evidence."""
    if "," in s and "." in s:
        return "eu" if s.rfind(",") > s.rfind(".") else "us"
    if re.fullmatch(r"-?\d+,(\d{1,2}|\d{4,})", s) or re.fullmatch(r"-?\d{1,3}(\.\d{3}){2,}", s):
        return "eu"
    if re.fullmatch(r"-?\d+\.(\d{1,2}|\d{4,})", s) or re.fullmatch(r"-?\d{1,3}(,\d{3}){2,}", s):
        return "us"
    return None


def parse_number(s, style=None):
    """Read a bare number given the file's decimal style ('us', 'eu', 'mixed' or None for no evidence).
    Returns (value, ambiguous). A value that could be read two ways under the style gives (None, True)."""
    if not s:
        return None, False
    dec_for = {"us": ".", "eu": ","}
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        if style == "mixed" or (style in dec_for and dec_for[style] != dec):
            return None, True
        t = s.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in s or "." in s:
        sep = "," if "," in s else "."
        head, *tail = s.split(sep)
        if style == "mixed":
            return None, True
        if len(tail) > 1:   # 1.234.567 or 1,234,567: grouping
            if style in dec_for and dec_for[style] == sep:
                return None, True
            t = s.replace(sep, "")
        else:
            grouping = len(tail[0]) == 3 and re.fullmatch(r"-?[1-9]\d{0,2}", head) is not None
            if style in dec_for:
                if dec_for[style] == sep and grouping:
                    return None, True      # 12,500 in a decimal-comma file: 12.5 or 12500?
                if dec_for[style] != sep and not grouping:
                    return None, True      # 12.5 in a decimal-comma file
                grouping = dec_for[style] != sep
            t = s.replace(sep, "") if grouping else s.replace(sep, ".")
    else:
        t = s
    try:
        x = float(t)
    except ValueError:
        return None, False
    return (x if math.isfinite(x) else None), False   # 'NaN', 'inf' and '1e309' are unreadable, not numbers


def num(v, default=None):
    """A number from '50,000', '$50,000', '€ 12.500', 'EUR 50000' or '1 234,56'. A percent sign means
    percent, so '25%' is 0.25. A single separator before exactly three digits is read as grouping."""
    if v is None:
        return default
    raw = str(v)
    pct = "%" in raw
    x, _ = parse_number(number_text(raw.replace("%", "")))
    if x is None:
        return default
    return x / 100 if pct else x


def file_amount_style(values, forced=""):
    """Decimal style for a column of amounts: ('us'|'eu'|'mixed'|None, evidence counts)."""
    if forced in (",", "."):
        return ("eu" if forced == "," else "us"), {}
    c = Counter(amount_style(number_text(v)) for v in values if v)
    c.pop(None, None)
    if c.get("eu") and c.get("us"):
        return "mixed", dict(c)
    return (next(iter(c)) if c else None), dict(c)


def decimal(v):
    """A probability or rate: never above 100, so a lone separator is always the decimal mark."""
    s = number_text(str(v).replace("%", ""))
    if "," in s and "." in s:
        return parse_number(s)[0]
    try:
        x = float(s.replace(",", "."))
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def percent_values(values):
    """Read probability-like values as percents (0-100). Values with '%' are percents. If every other
    value is 1 or less, they are fractions and are multiplied by 100. Returns (list, read_as_fractions)."""
    plain = [decimal(v) for v in values if v not in (None, "") and "%" not in str(v)]
    plain = [x for x in plain if x is not None]
    frac = bool(plain) and all(0 <= x <= 1 for x in plain)
    out = []
    for v in values:
        x = None if v in (None, "") else decimal(v)
        if x is None:
            out.append(None)
        elif "%" in str(v):
            out.append(x)
        else:
            out.append(x * 100 if frac else x)
    return out, frac


TEXT_DATE_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y",
                     "%d-%b-%y", "%b %d, %y")
NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2}|\d{4})$")
DATE_COLUMNS = {"opportunity": ["close_date", "created_date", "last_activity", "last_modified", "stage_entered",
                                "next_step_date"],
                "account": ["created_date"], "contact": ["created_date", "last_activity"],
                "field": ["created_date", "last_used"], "automation": ["last_modified"], "automation_run": ["run_at"],
                "stage_history": ["entered", "exited"]}


def parse_date(v, order="mdy"):
    """ISO (with or without time), numeric day/month/year in the given order, or text like 'Mar 10, 2026'."""
    if v is None or isinstance(v, Unread):
        return None
    s = str(v).strip()
    if not s:
        return None
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T].*)?$", s)
    try:
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = NUMERIC_DATE.match(s.split(" ")[0])
        if m:
            a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            y += 2000 if y < 100 else 0
            d, mo = (a, b) if order == "dmy" else (b, a)
            return dt.date(y, mo, d)
    except ValueError:
        return None
    t = re.sub(r"\s+", " ", s.replace(".", ""))
    for fmt in TEXT_DATE_FORMATS:
        try:
            return dt.datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    return None


def date(v):
    return parse_date(v)


class Unread(str):
    """A date cell that can't be read in its file's day/month order: kept as written, never read again."""


def prepare_dates(rows, kind, stated="auto", others=None):
    """Rewrite each date column to ISO in place. Day/month order is decided once per file from every date
    column together, else from the run's other files (the rule is in date_order.py). Values that can't be read are kept
    as-is and listed in rec['_unreadable_values']. When nothing settles the order and more than 5% of the rows have a date
    with two readings, none of the file's numeric dates are used ("withhold").
    Returns per-column stats (parsed, failed) plus '_file': the order used, whether evidence was mixed, the check."""
    stats = {}
    cols = [c for c in DATE_COLUMNS.get(kind, []) if any(r.get(c) for r in rows)]
    check = dates_rule.check(rows, cols, kind.replace("_", " "), stated, others=others)
    undecided = check["withhold"] and check["basis"] == "undecided"
    order = None if undecided else check["order"]
    if not undecided:
        dates_rule.settle(rows, check)
    held = cols if undecided else check["columns_withheld"]     # an order that was set can fit one column and not another
    for col in cols:
        ok = bad = 0
        for r in rows:
            if not r.get(col):
                continue
            v = str(r[col]).strip()
            if dates_rule.NUMERIC.match(v):
                d = dates_rule.reading(v, order)
                if col in held:
                    d = d or dates_rule.reading(v, None)
                    r[col] = Unread(r[col])
                    if d or dates_rule.two_ways(v):      # a real date, so no format issue
                        continue
            else:
                d = parse_date(v)
            if d:
                r[col] = d.isoformat()
                ok += 1
            else:
                r.setdefault("_unreadable_values", []).append((col, r[col]))
                r[col] = Unread(r[col])
                bad += 1
        stats[col] = {"parsed": ok, "failed": bad, "order": order}
    if cols:
        stats["_file"] = {"order": order, "mixed": bool(check["day_votes"] and check["month_votes"]), "check": check,
                          "held": held}
    return stats


def says_won(text):
    """A stage or status that ends in won ("Closed Won", "closedwon"), but not "Closed - Not Won", "closednotwon" or "Unwon"."""
    t = " ".join(re.sub(r"[^a-z]+", " ", (text or "").lower()).split())
    return t.endswith("won") and not re.search(r"\b((closed)?(not|un)|not |never |no )won$", t)


def outcome(o, settings):
    """won / lost / open, and which signal decided it."""
    s = (o.get("stage") or "").strip().lower()
    if s in STAGE_VALUES:
        return STAGE_VALUES[s], "your stage_values"
    st = settings.get(s)
    if st and (st.get("is_closed") or "") != "":
        if not closed_flag(st["is_closed"]):
            return "open", "stage settings"
        won = truthy(st.get("is_won")) if (st.get("is_won") or "") != "" else says_won(s)
        return ("won" if won else "lost"), "stage settings"
    if o.get("is_won") and truthy(o["is_won"]):
        return "won", "won flag"
    if o.get("is_closed"):
        if not closed_flag(o["is_closed"]):
            return "open", "closed flag"
        return ("won" if says_won(s) else "lost"), "closed flag"
    for v, src in ((o.get("status"), "status column"), (o.get("stage"), "stage name")):
        k = re.sub(r"[^a-z]", "", (v or "").lower())
        if not k:
            continue
        if says_won(v) or k == "booked":
            return "won", src
        if "lost" in k or k.endswith("won") or k in ("closed", "dead", "disqualified"):
            return "lost", src
        if src == "status column" and k in ("open", "active", "inprogress", "pipeline"):
            return "open", src
    return "open", "assumed open (no closed signal)"


def truthy(v):
    return str(v or "").strip().lower() in ("1", "true", "yes", "y", "t", "x", "active", "enabled", "on")


def closed_flag(v):
    return truthy(v) or str(v or "").strip().lower() == "closed"


INACTIVE_WORDS = {"0", "false", "no", "n", "f", "off", "inactive", "deactivated", "disabled", "frozen", "suspended",
                  "locked", "archived", "removed", "deleted", "former"}


def user_active(v):
    """A user is active unless the value says otherwise ('Deactivated', 'false', 'Frozen'); blank is active."""
    return str(v or "").strip().lower() not in INACTIVE_WORDS


# The run's currency, set once from the config, a currency column or the signs on the amounts (resolve_currency),
# as in pipeline-forecast and icp-scoring. With none stated, amounts are plain numbers and the report says so.
CURRENCY = {"code": None, "mixed": False, "bare_dollar": False}
SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£"}
# a sign in front of an amount that names one currency; a bare $ names no country, so it states no currency
SIGN_CURRENCY = {"€": "EUR", "£": "GBP", "¥": "JPY", "₩": "KRW", "US$": "USD", "AU$": "AUD", "A$": "AUD", "CA$": "CAD",
                 "C$": "CAD", "NZ$": "NZD", "HK$": "HKD", "SG$": "SGD", "S$": "SGD", "MX$": "MXN", "R$": "BRL"}
CURRENCY_COLUMNS = ("currency", "currency_code", "currencyisocode", "currency_iso_code", "deal_currency_code",
                    "deal_currency", "amount_currency", "account_currency", "value_currency")


def norm_currency(v):
    """A three-letter code from 'eur' or '€'; None when the text is not a currency."""
    v = str(v or "").strip().upper()
    return SIGN_CURRENCY.get(v) or (v if re.fullmatch(r"[A-Z]{3}", v) else None)


def cell_currency(v):
    """The currency an amount cell names by its sign or code ('€1,200', 'MX$900', '1200 EUR'), or None."""
    s = str(v or "").strip().strip("()").strip()
    if num(s) is None:
        return None
    mm = re.match(r"-?\s*((?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$|[€£¥₩])", s, re.I)
    if mm:
        return SIGN_CURRENCY.get(mm.group(1).upper())
    mm = re.match(r"([A-Za-z]{3})\s*-?[\d.]", s) or re.search(r"[\d.]\s*([A-Za-z]{3})$", s)
    return mm.group(1).upper() if mm else None


def resolve_currency(opps, accounts, stated=""):
    """The run's currency: the config's first, else the one the deals state (column or signs), else the one the accounts
    state. Two or more are 'mixed': the audit adds amounts as written, so they get no sign and the report says so."""
    def column(rows):
        return {norm_currency(r["_raw"].get(c)) for r in rows or () for c in CURRENCY_COLUMNS} - {None}
    own = column(opps)
    signs = {cell_currency(o.get("amount")) for o in opps} - {None}
    found, source = sorted(own | signs), "currency column" if own else "signs on the amounts"
    if not found:
        found, source = sorted(column(accounts)), "currency on the accounts"
    bare = not found and any(re.match(r"\(?-?\s*\$", str(o.get("amount") or "").strip()) for o in opps)
    code = norm_currency(stated)
    if code:
        return {"code": code, "source": "currency you gave", "found": found, "mixed": False, "bare_dollar": False}
    return {"code": found[0] if len(found) == 1 else None, "source": source if found else "not stated", "found": found,
            "mixed": len(found) > 1, "bare_dollar": bare}


def currency_note(cur):
    """The report line that says what currency the amounts are in and where that came from."""
    others = [c for c in cur["found"] if c != cur["code"]]
    if cur["code"]:
        return f"Amounts are in {cur['code']} (from the {cur['source']})." + (
            f" The export also states {', '.join(others)}: check that every amount is in {cur['code']}." if others else "")
    if cur["mixed"]:
        return (f"Amounts in {len(others)} currencies ({', '.join(others)}) are added as written, not converted, and shown with no "
                "sign. Convert them to one currency before comparing amounts.")
    if cur["bare_dollar"]:
        return "Amounts are shown with $, as the export writes them; it does not say which dollar."
    return "The export states no currency, so amounts are plain numbers."


def money(x):
    """Whole units: $, € or £ as a sign, any other code before the figure, a plain number when no currency is stated."""
    code = CURRENCY["code"]
    if code and code not in SYMBOL:
        return f"{code} {x:,.0f}"
    return f"{SYMBOL.get(code) or ('$' if CURRENCY['bare_dollar'] else '')}{x:,.0f}"


def mask_email(v):
    """Show only the domain of any email address in a string."""
    return EMAIL_RE.sub(lambda m: "***@" + m.group(1).lower(), "" if v is None else str(v))


PHONE_CANDIDATE = re.compile(r"(?<![\w.,/:-])\+?\(?\d[\d ().\-\u00a0]{5,}\d(?![\w,/:]|[.-]\d)")
NOT_PHONE = [re.compile(p) for p in (
    r"\d{4}[-.]\d{1,2}[-.]\d{1,2}",          # ISO date
    r"\d{1,2}[-.]\d{1,2}[-.]\d{2,4}",        # day/month/year
    r"-?\d+(\.\d+)?",                         # a plain number or decimal
    r"\d{1,3}( \d{3})+([.,]\d+)?",            # 1 234 567 (space-grouped amount)
)]


def _phone(m):
    s = m.group(0)
    digits = re.sub(r"\D", "", s)
    if not 7 <= len(digits) <= 15 or any(p.fullmatch(s) for p in NOT_PHONE):
        return s
    if not (s.startswith(("+", "(")) or re.search(r"[ \u00a0()-]", s) or s.count(".") >= 2):
        return s
    m = re.fullmatch(r"([1-9]\d*)-([1-9]\d*)", s)
    if m and int(m.group(1)) < int(m.group(2)):
        return s       # a numeric range such as 1001-5000 (employee or revenue bands)
    return "***" + digits[-2:]


def mask_text(v):
    """Mask email addresses (domain kept) and phone numbers (last two digits kept) anywhere in a string.
    Only for free text (notes, comments): in other columns a phone-like pattern is usually an ID or a code."""
    return PHONE_CANDIDATE.sub(_phone, mask_email(v))


PHONE_COLUMN = re.compile(r"phone|mobile|fax|(^|_)(cell|tel|gsm)(_|$)")
FREE_TEXT_COLUMN = re.compile(r"note|comment|description|memo|message|remark|(^|_)body(_|$)")


def is_key_column(field):
    """IDs and keys are never masked: they are how a person finds the record again."""
    f = norm_header(field)
    return f in KEY_COLUMNS or f == "id" or f.endswith(("_id", "_ids"))


def mask_value(field, v):
    """Mask a value for output by its column: phone columns keep the last two digits, free-text columns are
    masked by pattern, every other column only has email addresses masked. IDs and keys are never masked."""
    v = "" if v is None else str(v)
    f = norm_header(field)
    if is_key_column(f):
        return v
    if PHONE_COLUMN.search(f) and re.search(r"\d", v) and "@" not in v:
        digits = re.sub(r"\D", "", v)
        return "***" + digits[-2:] if len(digits) > 2 else "***"
    if FREE_TEXT_COLUMN.search(f):
        return mask_text(v)
    return mask_email(v)


VALID_EMAIL = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")


def canonical_email(v):
    """Email for duplicate matching: trimmed, lowercase, '+tag' removed, googlemail.com read as gmail.com."""
    e = str(v or "").strip().lower()
    if e.count("@") != 1:
        return e
    local, dom = e.split("@")
    local = local.split("+", 1)[0]
    if dom == "googlemail.com":
        dom = "gmail.com"
    return f"{local}@{dom}"


# ---------- matching ----------

def jaro(a, b):
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if not la or not lb:
        return 0.0
    win = max(0, max(la, lb) // 2 - 1)
    ma, mb = [False] * la, [False] * lb
    m = 0
    for i, c in enumerate(a):
        for j in range(max(0, i - win), min(lb, i + win + 1)):
            if not mb[j] and b[j] == c:
                ma[i] = mb[j] = True
                m += 1
                break
    if not m:
        return 0.0
    t, k = 0, 0
    for i in range(la):
        if ma[i]:
            while not mb[k]:
                k += 1
            if a[i] != b[k]:
                t += 1
            k += 1
    return (m / la + m / lb + (m - t / 2) / m) / 3


def jaro_winkler(a, b, p=0.1):
    j = jaro(a, b)
    prefix = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        prefix += 1
    return j + prefix * p * (1 - j)


def norm_domain(v):
    """Lowercase host with scheme, www., port and path removed; '' if it isn't a domain."""
    s = str(v or "").strip().lower()
    if "@" in s:
        s = s.rsplit("@", 1)[1]
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s)
    s = re.split(r"[/?#]", s, 1)[0].split(":")[0].strip(".")
    s = re.sub(r"^www\d*\.", "", s)
    return s if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", s) else ""


def registrable(host):
    """The registrable part of a host: norlabs.example from eu.norlabs.example, x.co.uk from a.x.co.uk,
    x.k12.ca.us from www.x.k12.ca.us. A short built-in list, not the full public suffix list."""
    parts = host.split(".")
    if len(parts) >= 4 and parts[-1] == "us" and parts[-3] == "k12":
        return ".".join(parts[-4:])
    if len(parts) >= 3 and len(parts[-1]) == 2 and (parts[-2] in SECOND_LEVEL or parts[-2] == "k12" or
                                                    (parts[-1] == "us" and len(parts[-2]) == 2)):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def company_domain(v, cfg=None):
    """The company's own registrable domain from a website, URL or email; '' for free-mail and shared
    platform hosts (social profiles, shop and site builders), which say nothing about the company."""
    cfg = cfg or DEFAULTS
    host = norm_domain(v)
    if not host:
        return ""
    for p in list(cfg.get("platform_domains", [])) + list(cfg.get("free_mail_domains", [])):
        if host == p or host.endswith("." + p):
            return ""
    return registrable(host)


def norm_name(v, suffixes=LEGAL_SUFFIXES):
    s = str(v or "").lower().replace("&", " and ")
    toks = re.sub(r"[^a-z0-9 ]+", " ", s).split()
    if toks and toks[0] == "the":
        toks = toks[1:]
    while len(toks) > 1 and toks[-1] in suffixes:
        toks = toks[:-1]
    return "".join(toks)


# Words that make two near-identical names two companies: "Summit Partners East" vs "West", "Fund I" vs "Fund II",
# "Pharma UK" vs "Pharma US". A string score sees one or two changed letters; the words say a different entity.
MARKER_WORDS = {"north", "south", "east", "west", "northeast", "northwest", "southeast", "southwest", "central",
                "upper", "lower", "greater", "new", "old"}
ROMAN = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"}
# Single letters are not stopwords: "Fund A" vs "Fund B" (or vs "Fund") are different funds.
NAME_STOPWORDS = {"of", "and", "the", "de", "la", "le", "du", "der", "und", "et", "an"}
GLUED_TAIL = re.compile(r"^(?P<stem>[a-z]+?)(?P<tail>\d+|(?:x{0,3})(?:ix|iv|v?i{0,3}))$")


def glued_marker(x, y):
    """'health1' vs 'health2', 'fundi' vs 'fundii', 'site12' vs 'site': the same word with a different number
    glued on. A string score sees one changed character; the number says a different entity."""
    mx, my = GLUED_TAIL.match(x), GLUED_TAIL.match(y)
    stems = {m.group("stem") for m in (mx, my) if m and m.group("tail")}
    for m, other in ((mx, y), (my, x)):
        if m and m.group("tail") and m.group("stem") == other and len(other) >= 3:
            return True            # 'site12' vs 'site'
    return bool(mx and my and len(stems) == 1 and mx.group("tail") != my.group("tail")
                and mx.group("stem") == my.group("stem") and len(mx.group("stem")) >= 3)


def name_tokens(v, suffixes=LEGAL_SUFFIXES):
    """The words of a company name, normalised like norm_name but kept apart."""
    s = str(v or "").lower().replace("&", " and ")
    toks = re.sub(r"[^a-z0-9 ]+", " ", s).split()
    if toks and toks[0] == "the":
        toks = toks[1:]
    while len(toks) > 1 and toks[-1] in suffixes:
        toks = toks[:-1]
    return [x for x in toks if x not in NAME_STOPWORDS]


def distinguishing_words(ta, tb):
    """Why two names that read alike still name different companies, or None when they differ only in spelling.

    Words in one name and not the other must pair up as spelling variants (same first letter, Jaro-Winkler 0.9+,
    neither a number, a Roman numeral, a two-letter code or a direction/entity word). Anything left over, such as
    'east' vs 'west', '1' vs '2', 'uk' vs 'us' or an extra word, keeps the records apart."""
    ua = sorted(x for x in ta if x not in tb)
    ub = sorted(x for x in tb if x not in ta)

    def marker(x):
        return x.isdigit() or x in ROMAN or len(x) <= 2 or x in MARKER_WORDS

    for x in ua + ub:
        if marker(x):
            other = ub if x in ua else ua
            return f"'{x}'" + (f" vs '{other[0]}'" if other else " in one name only")
    for x in ua:
        for y in ub:
            if glued_marker(x, y):
                return f"'{x}' vs '{y}'"
    left = list(ub)
    for x in ua:
        match = max((y for y in left if y[0] == x[0] and jaro_winkler(x, y) >= 0.9),
                    key=lambda y: jaro_winkler(x, y), default=None)
        if match is None:
            return f"'{x}'" + (f" vs '{left[0]}'" if left else " in one name only")
        left.remove(match)
    if left:
        return f"'{left[0]}' in one name only"
    return None


class UnionFind:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


# ---------- the audit ----------

def full_num(x):
    """A number written out in full, never in e-notation: 1234567 and 12.5, not 1.23457e+06."""
    s = f"{float(x):.10f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


class Audit:
    def __init__(self, data, cfg, as_of):
        self.cfg, self.as_of = cfg, as_of
        self.issues = []
        self.assessed = {}       # check -> set of objects it examined
        self.not_assessed = {}   # check -> reason
        self.notes = []
        self.merges = []         # merge groups
        self.won_checked = False
        self.scope = {}              # check -> {object: rows examined}, when not the default rows
        self.archive = []            # contacts proposed for archiving
        self.loss_reason_stats = None
        self.owner_checked = set()   # objects whose blank owners the orphan check reports
        self.motion = (cfg.get("motion") or "sales-led", "as you set it" if cfg.get("motion") else "not detected yet")
        self.matching_backlog = 0    # sign-up contacts with no company yet (product-led), left unlinked
        self.backlog_ids = set()     # their IDs: no rep owns an unmatched sign-up yet, so no owner isn't flagged
        data = dict(data)
        for kind, label in (("account", "account"), ("contact", "contact")):
            rows = data.get(kind)
            if rows and "id" not in columns(rows, kind):
                data[kind] = None
                self.notes.append(f"The {label} export has no ID column the audit recognises (headers: "
                                  f"{', '.join(sorted(rows[0]['_raw'])[:8])}), so it was treated as not supplied. "
                                  f"Rename the ID column to {label}_id and re-run.")
        self.d = data
        self.opps = data["opportunity"]
        self.accounts = data.get("account") or []
        self.contacts = data.get("contact") or []
        self.cols = {k: columns(v, k) for k, v in data.items() if v is not None}
        others = dates_rule.agreed({k: [{c: r.get(c) for c in DATE_COLUMNS.get(k, [])} for r in v] for k, v in data.items() if v})
        self.date_stats = {k: prepare_dates(v, k, self.cfg.get("date_order") or "auto", others) for k, v in data.items() if v}
        self.no_dates = [k for k, s in self.date_stats.items() if s.get("_file", {}).get("check", {}).get("withhold")]
        for k in self.no_dates:         # what rests on these dates is "not assessed", with the reason, not a small number
            self.cols[k] = self.cols[k] - set(self.date_stats[k]["_file"]["held"] if self.date_stats[k]["_file"]["check"]["basis"] == "stated"
                                              else DATE_COLUMNS[k])
        self.acc_by_id = {a["id"]: a for a in self.accounts if a.get("id")}
        # an ID that appears twice can't be merged or rolled back by ID: those records stay out of merge groups
        self.dup_ids = {k: {i for i, n in Counter(r.get("id") for r in rows if r.get("id")).items() if n > 1}
                        for k, rows in (("opportunity", self.opps), ("account", self.accounts),
                                        ("contact", self.contacts))}
        self._prepare_amounts()
        self._stage_setup()
        self._open_pipeline()

    def _prepare_amounts(self):
        """Read every amount once, with the decimal style detected for the whole file."""
        vals = [o.get("amount") for o in self.opps if o.get("amount")]
        style, counts = file_amount_style(vals, self.cfg.get("decimal_separator") or "")
        self.amount_style = style
        n_bad = 0
        for o in self.opps:
            v = o.get("amount")
            x, ambiguous = parse_number(number_text(v), style) if v else (None, False)
            o["_amount"] = x
            o["_amount_bad"] = "ambiguous" if ambiguous else ("unreadable" if v and x is None else "")
            n_bad += bool(ambiguous)
        if style == "eu":
            self.notes.append("Amounts use a decimal comma (1.234,56), detected from the file"
                              + (" (as you set it)." if self.cfg.get("decimal_separator")
                                 else "; say so if that's wrong."))
        if style == "mixed":
            self.notes.append(f"The amount column mixes decimal-comma and decimal-point formats ({counts.get('eu', 0)} "
                              f"look like 1.234,56 and {counts.get('us', 0)} like 1,234.56), so {n_bad} amounts with a "
                              "separator couldn't be read safely and are listed as unreadable. Say which format "
                              "is right to read them one way.")

    def amount(self, o):
        """The parsed amount, or None if blank or unreadable."""
        return o.get("_amount")

    # ----- helpers -----
    def add(self, rec_id, obj, check, severity, amount, owner, detail, members=None, key=""):
        self.issues.append({"record_id": rec_id, "object": obj, "check": check,
                            "dimension": CHECKS[check][1] or "field and stage setup", "severity": severity,
                            "amount_at_risk": round(amount or 0.0, 2), "owner": owner or "",
                            "detail": mask_email(detail), "_members": members, "_key": key})

    def ran(self, check, objects):
        self.assessed.setdefault(check, set()).update(objects)

    def skip(self, check, reason):
        if check not in self.assessed:
            if self.no_dates and re.search(r"\bdate|activity|last.modified|push", reason):
                reason = (f"the day/month order of the dates in the {', '.join(k.replace('_', ' ') for k in self.no_dates)} "
                          "export " + ("doesn't fit the order you set" if self.date_stats[self.no_dates[0]]["_file"]["check"]["basis"]
                                       == "stated" else "can't be decided"))
            self.not_assessed.setdefault(check, reason)

    def has(self, kind, col):
        return col in self.cols.get(kind, set())

    def g(self, key):
        """A governance setting: the config's value, else its default (kept out of the recorded config)."""
        return self.cfg.get(key, GOV_DEFAULTS[key])

    def blank_kind(self, v):
        """'' when the value answers the field; 'blank', or "a placeholder ('TBD')" when it doesn't."""
        t = str(v or "").strip()
        if not t:
            return "blank"
        if t.lower() in {str(x).lower() for x in self.cfg.get("required_placeholders") or []}:
            return f"a placeholder ('{t}')"
        return ""

    # ----- stages -----
    def _stage_setup(self):
        st = self.d.get("stage") or []
        self.stage_settings = {s["stage"].strip().lower(): s for s in st if s.get("stage")}
        open_names, order_src = [], None
        if st:
            rows = [s for s in st if s.get("stage") and outcome({"stage": s["stage"]}, self.stage_settings)[0] == "open"]
            if any(s.get("order") for s in rows):
                rows.sort(key=lambda s: num(s.get("order"), 1e9))
                order_src = "stage settings (order)"
            elif any(s.get("probability") for s in rows):
                rows.sort(key=lambda s: num(s.get("probability"), 1e9))
                order_src = "stage settings (probability)"
            open_names = [s["stage"].strip() for s in rows]
        # probabilities as percents; all values of 1 or less are fractions (0.8 = 80%)
        st_named = [s for s in st if s.get("stage")]
        pv, frac = percent_values([s.get("probability") for s in st_named])
        settings_prob = {s["stage"].strip().lower(): p for s, p in zip(st_named, pv) if p is not None}
        if frac:
            self.notes.append("Stage-settings probabilities are all 1 or less, so they were read as fractions "
                              "(0.8 = 80%).")
        pv, frac = percent_values([o.get("probability") for o in self.opps])
        for o, p in zip(self.opps, pv):
            o["_prob"] = p
        if frac:
            self.notes.append("Opportunity probabilities are all 1 or less, so they were read as fractions "
                              "(0.8 = 80%).")
        self.outcome_sources = Counter()
        self.assumed_open = Counter()
        for o in self.opps:
            o["_outcome"], src = outcome(o, self.stage_settings)
            o["_closed"] = o["_outcome"] != "open"
            self.outcome_sources[src] += 1
            if src.startswith("assumed"):
                self.assumed_open[(o.get("stage") or "(blank)").strip()] += 1
        if order_src is None:
            seen = sorted({o["stage"].strip() for o in self.opps if o.get("stage") and not o["_closed"]})
            probs = defaultdict(list)
            for o in self.opps:
                if o.get("stage") and o["_prob"] is not None and not o["_closed"]:
                    probs[o["stage"].strip()].append(o["_prob"])
            if seen and all(probs.get(s) for s in seen):
                open_names = sorted(seen, key=lambda s: statistics.median(probs[s]))
                order_src = "median probability on the opportunities"
            elif self.cfg["stage_order"]:
                open_names = list(self.cfg["stage_order"])
                order_src = "the stage order in your settings"
            elif not open_names:
                open_names = seen
        self.open_stages = open_names
        self.order_src = order_src
        self.rank = {s.lower(): i + 1 for i, s in enumerate(open_names)} if order_src else {}
        self.stage_prob = {}
        for s in open_names:
            p = settings_prob.get(s.lower())
            if p is None:
                vals = [o["_prob"] for o in self.opps
                        if (o.get("stage") or "").strip().lower() == s.lower() and o["_prob"] is not None]
                p = statistics.median(vals) if vals else None
            if p is not None:
                self.stage_prob[s.lower()] = p
        # required-at-stage map: a field listed in stage settings uses the earliest stage that lists it;
        # other fields keep the default map
        from_settings = {}
        for name, s in self.stage_settings.items():
            r = self.rank.get(name)
            for f in re.split(r"[;,|]", s.get("required_fields") or ""):
                f = norm_header(f)
                if f and r:
                    from_settings[f] = min(from_settings.get(f, r), r)
        # a stage-requirements file (--stage-requirements) adds its required fields the same way
        for s in self.d.get("stage_req") or []:
            r = self.rank.get((s.get("stage") or "").strip().lower())
            for f in re.split(r"[;,|]", s.get("required_fields") or ""):
                f = norm_header(f)
                if f and r:
                    from_settings[f] = min(from_settings.get(f, r), r)
        self.required_from_settings = from_settings
        self.required = {**{k: int(v) for k, v in self.cfg["default_required"].items()}, **from_settings}

    def _from_settings(self):
        return set(self.required_from_settings)

    def stage_rank(self, o):
        return self.rank.get((o.get("stage") or "").strip().lower())

    def stage_weight(self, o):
        s = (o.get("stage") or "").strip().lower()
        if s in self.stage_prob:
            return max(0.0, min(1.0, self.stage_prob[s] / 100))
        r = self.rank.get(s)
        return r / (len(self.open_stages) + 1) if r else 0.5

    def early_stage_text(self):
        """' (Discovery, Qualification)': the open stages before the late ones, for sweep text."""
        early = [s for s in self.open_stages if not self.is_late({"stage": s})] if self.rank else []
        return f" ({', '.join(early)})" if early else ""

    def is_late(self, o):
        s = (o.get("stage") or "").strip().lower()
        if s in self.stage_prob:
            return self.stage_prob[s] >= self.cfg["late_stage_probability"]
        r = self.rank.get(s)
        return bool(r and r > len(self.open_stages) / 2)

    def _open_pipeline(self):
        self.open_opps = [o for o in self.opps if not o["_closed"]]
        self.acc_pipeline = defaultdict(float)
        self.acc_weighted = defaultdict(float)
        for o in self.open_opps:
            amt = self.amount(o) or 0.0
            if o.get("account_id"):
                self.acc_pipeline[o["account_id"]] += amt
                self.acc_weighted[o["account_id"]] = max(self.acc_weighted[o["account_id"]], self.stage_weight(o))

    def amt(self, o):
        return 0.0 if o.get("_closed", True) else (o.get("_amount") or 0.0)

    # ----- uniqueness -----
    def check_duplicate_ids(self):
        for kind, rows in (("opportunity", self.opps), ("account", self.accounts), ("contact", self.contacts)):
            if not rows:
                continue
            if not self.has(kind, "id"):
                continue
            self.ran("duplicate_id", [kind])
            c = Counter(r.get("id") for r in rows if r.get("id"))
            for rid, n in sorted(c.items()):
                if n > 1:
                    self.add(rid, kind, "duplicate_id", "high", 0, "",
                             f"ID appears {n} times in the {kind} export")

    def related(self, a, b):
        pa, pb = a.get("parent_id"), b.get("parent_id")
        return pa == b.get("id") or pb == a.get("id") or (pa and pa == pb)

    def check_duplicate_accounts(self):
        """Group accounts that are the same company. Records with a company domain group by (domain,
        country); a record with no country joins its domain's group only if that domain has one country.
        A record with no domain joins a group only on an exact normalised name match with exactly one
        group. Two records with different real domains, or the same domain in different countries, are
        never in one group: no chaining through a record that has no domain."""
        if not self.accounts:
            return self.skip("duplicate_account", "no account export")
        if not (self.has("account", "domain") or self.has("account", "name")):
            return self.skip("duplicate_account", "account export has no domain or name column")
        self.ran("duplicate_account", ["account"])
        if self.has("account", "domain") and self.has("account", "country"):
            self.ran("account_hierarchy", ["account"])   # same domain, different country, no parent
        cfg = self.cfg
        accs = [a for a in self.accounts if a.get("id") and a["id"] not in self.dup_ids["account"]]
        by_dom = defaultdict(list)
        for a in accs:
            a["_dom"] = company_domain(a.get("domain"), cfg)
            a["_name"] = norm_name(a.get("name"), cfg["legal_suffixes"])
            a["_toks"] = name_tokens(a.get("name"), cfg["legal_suffixes"])
            a["_country"] = (a.get("country") or "").strip().lower()
            if a["_dom"]:
                by_dom[a["_dom"]].append(a)
        # same domain, different country, neither the other's parent: a regional entity, link don't merge
        for dom, group in sorted(by_dom.items()):
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    if a["_country"] and b["_country"] and a["_country"] != b["_country"] and not self.related(a, b):
                        for x, y in ((a, b), (b, a)):
                            self.add(x["id"], "account", "account_hierarchy", "medium", self.acc_pipeline[x["id"]],
                                     x.get("owner"), f"shares domain {dom} with {y['id']} ({y.get('country')}) but "
                                     "neither is the other's parent; link them rather than merge", key="regional:" + y["id"])
        clusters = defaultdict(list)    # key -> members
        reasons = defaultdict(set)
        for dom, group in sorted(by_dom.items()):
            countries = sorted({a["_country"] for a in group if a["_country"]})
            for a in group:
                c = a["_country"] or (countries[0] if len(countries) == 1 else "" if not countries else None)
                if c is None:
                    self.add(a["id"], "account", "duplicate_account", "low", self.acc_pipeline[a["id"]], a.get("owner"),
                             f"shares domain {dom} with accounts in {len(countries)} countries but has no country; "
                             "review by hand")
                    continue
                clusters[("d", dom, c)].append(a)
        # parent-child and sibling records share a domain on purpose
        for key, members in list(clusters.items()):
            ids = {m["id"] for m in members}
            keep = [m for m in members if not (m.get("parent_id") in ids or any(
                m is not x and m.get("parent_id") and m.get("parent_id") == x.get("parent_id") for x in members))]
            del clusters[key]
            # same domain and country but clearly different names: a possible subsidiary, not a duplicate
            nf = UnionFind()
            named = [m for m in keep if m["_name"]]
            for i, a in enumerate(named):
                nf.find(a["id"])
                for b in named[i + 1:]:
                    if a["_name"] == b["_name"] or jaro_winkler(a["_name"], b["_name"]) >= cfg["name_similarity"]:
                        nf.union(a["id"], b["id"])
            sub = defaultdict(list)
            for m in named:
                sub[nf.find(m["id"])].append(m)
            subs = sorted(sub.values(), key=lambda g: (-len(g), min(x["id"] for x in g)))
            if subs:
                subs[0] += [m for m in keep if not m["_name"]]   # an unnamed record joins the main group
            elif keep:
                subs = [keep]
            if len(subs) > 1:
                self.ran("account_hierarchy", ["account"])
                for gi, g in enumerate(subs):
                    others = [x for gj, h in enumerate(subs) if gj != gi for x in h]
                    for m in g:
                        self.add(m["id"], "account", "account_hierarchy", "low", self.acc_pipeline[m["id"]],
                                 m.get("owner"), f"shares domain {key[1]}" + (f" and country {key[2].upper()}"
                                 if key[2] else "") + " with " + ", ".join(sorted(x["id"] for x in others)[:5])
                                 + " but the names differ: possible subsidiary or related company; review and "
                                 "link rather than merge", key="subsidiary")
            for gi, g in enumerate(subs):
                k = key + (gi,)
                clusters[k] = g
                if len(g) > 1:
                    reasons[k].add(f"same domain {key[1]}" + (f" and country {key[2].upper()}" if key[2] else "")
                                   + " and matching names")
        by_name = defaultdict(set)      # exact normalised name -> domain cluster keys
        for key, members in clusters.items():
            for m in members:
                if m["_name"]:
                    by_name[m["_name"]].add(key)
        no_dom = [a for a in accs if not a["_dom"] and a["_name"]]
        pool = []
        for a in no_dom:
            keys = sorted(by_name.get(a["_name"], ()))
            keys = [k for k in keys if not any(self.related(a, m) for m in clusters[k])]
            if len(keys) == 1:
                clusters[keys[0]].append(a)
                reasons[keys[0]].add("same name after removing legal suffixes (one record has no domain)")
            elif len(keys) > 1:
                others = sorted({m["id"] for k in keys for m in clusters[k] if m["_name"] == a["_name"]})
                self.add(a["id"], "account", "duplicate_account", "low", self.acc_pipeline[a["id"]], a.get("owner"),
                         f"has no domain and its name matches {len(keys)} separate companies ({', '.join(others[:5])}); "
                         "add its domain, then review by hand")
            else:
                pool.append(a)
        # records with no domain on either side: exact name, or near-identical names at a high threshold
        uf, sims = UnionFind(), {}
        kept_apart = []
        blocks = defaultdict(list)
        for a in pool:
            blocks[a["_name"][:2]].append(a)
        for _, group in sorted(blocks.items()):
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    if self.related(a, b):
                        continue
                    sim = 1.0 if a["_name"] == b["_name"] else jaro_winkler(a["_name"], b["_name"])
                    if sim >= cfg["name_similarity_no_domain"]:
                        apart = distinguishing_words(a["_toks"], b["_toks"]) if sim < 1.0 else None
                        if apart:
                            kept_apart.append((a, b, sim, apart))
                            continue
                        uf.union(a["id"], b["id"])
                        sims[(a["id"], b["id"])] = sim
        if kept_apart:
            shown = "; ".join(f"{a.get('name')} ({a['id']}) and {b.get('name')} ({b['id']}): {why}"
                              for a, b, _, why in kept_apart[:5])
            more = f", and {len(kept_apart) - 5} more" if len(kept_apart) > 5 else ""
            self.notes.append(f"{len(kept_apart)} pair(s) of accounts with no domain have near-identical names but a "
                              f"word that marks a different company, so they were not proposed as duplicates: "
                              f"{shown}{more}. Check them by hand if they are the same company.")
            self.names_kept_apart = [{"a": a["id"], "b": b["id"], "similarity": round(s, 3), "differs_on": why}
                                     for a, b, s, why in kept_apart]
        pool_groups = defaultdict(list)
        for a in pool:
            if a["id"] in uf.p:
                pool_groups[uf.find(a["id"])].append(a)
        for root, members in pool_groups.items():
            key = ("n", root, "")
            clusters[key] = members
            ids = {m["id"] for m in members}
            sim = min((v for k, v in sims.items() if k[0] in ids), default=1.0)
            reasons[key].add("same name after removing legal suffixes (no domain on either record)" if sim == 1.0 else
                             f"near-identical names ({sim:.2f}) and no domain on either record")
        groups = sorted(((sorted(m, key=lambda a: a["id"]), k) for k, m in clusters.items() if len(m) > 1),
                        key=lambda g: g[0][0]["id"])
        for n, (members, key) in enumerate(groups, 1):
            members.sort(key=lambda a: (not self.acc_pipeline[a["id"]], not a["_dom"],
                                        -sum(1 for v in a["_raw"].values() if v),
                                        date(a.get("created_date")) or dt.date.max, a["id"]))
            surv, rest = members[0], members[1:]
            why = sorted(reasons[key])
            pipe = sum(self.acc_pipeline[m["id"]] for m in members)
            gid = f"A{n:03d}"
            conflicts = self.merge_conflicts(members)
            verdict = "review" if conflicts else "merge"
            self.merges.append({"group_id": gid, "object": "account", "survivor": surv, "merge": rest,
                                "reason": "; ".join(why), "open_pipeline": pipe, "verdict": verdict,
                                "conflicts": conflicts})
            tail = (f"; records disagree on {'; '.join(conflicts)}: review, don't merge" if conflicts else
                    f"; proposed survivor {surv['id']}")
            for m in members:
                self.add(m["id"], "account", "duplicate_account", "high" if pipe else "medium",
                         self.acc_pipeline[m["id"]], m.get("owner"), f"group {gid}: {'; '.join(why)}{tail}",
                         [x["id"] for x in members])

    def merge_conflicts(self, members):
        """Reasons a duplicate group needs a person: customer vs prospect status, or a size clash."""
        out = []
        for field, label in (("lifecycle", "status or type"), ("size_band", "size band")):
            vals = sorted({(m.get(field) or "").strip().lower() for m in members} - {""})
            if len(vals) > 1:
                out.append(f"{label} ({' vs '.join(vals)})")
        for field, label in (("employees", "employees"), ("revenue", "revenue")):
            nums = [num(m.get(field)) for m in members if m.get(field)]
            nums = [x for x in nums if x and x > 0]
            if len(nums) > 1 and max(nums) / min(nums) > self.cfg["merge_size_ratio"]:
                out.append(f"{label} ({full_num(min(nums))} vs {full_num(max(nums))})")
        return out

    def check_duplicate_contacts(self):
        if not self.contacts:
            return self.skip("duplicate_contact", "no contact export")
        if not self.has("contact", "email"):
            return self.skip("duplicate_contact", "contact export has no email column (never matched on name alone)")
        self.ran("duplicate_contact", ["contact"])
        by_email = defaultdict(list)
        for c in self.contacts:
            e = canonical_email(c.get("email"))
            if c.get("id") and e and "@" in e and c["id"] not in self.dup_ids["contact"]:
                by_email[e].append(c)
        n = 0
        for e, members in sorted(by_email.items()):
            if len(members) < 2:
                continue
            n += 1
            members.sort(key=lambda c: (not c.get("account_id"), date(c.get("created_date")) or dt.date.max, c["id"]))
            gid = f"C{n:03d}"
            dom = e.split("@", 1)[1]
            self.merges.append({"group_id": gid, "object": "contact", "survivor": members[0], "merge": members[1:],
                                "reason": f"same email address after normalising (***@{dom})", "open_pipeline": 0.0,
                                "verdict": "merge", "conflicts": []})
            for c in members:
                self.add(c["id"], "contact", "duplicate_contact", "medium", 0, c.get("owner"),
                         f"group {gid}: same email address (***@{dom}); proposed survivor {members[0]['id']}",
                         [x["id"] for x in members])

    def check_duplicate_deals(self):
        """Likely the same deal entered twice: same account, amounts within 1%, close dates within 30 days,
        different IDs. Lost deals are left out."""
        need = [c for c in ("id", "account_id", "amount", "close_date") if not self.has("opportunity", c)]
        if need:
            return self.skip("duplicate_deal", "opportunity export has no " + ", ".join(c.replace("_", " ") for c in need)
                             + " column")
        self.ran("duplicate_deal", ["opportunity"])
        pct, days = self.cfg["duplicate_deal_amount_pct"], self.cfg["duplicate_deal_days"]
        by_acc = defaultdict(list)
        for o in self.opps:
            if o.get("id") and o.get("account_id") and o["_outcome"] != "lost" and (o.get("_amount") or 0) > 0 \
                    and date(o.get("close_date")) and o["id"] not in self.dup_ids["opportunity"]:
                by_acc[o["account_id"]].append(o)
        uf = UnionFind()
        for _, group in sorted(by_acc.items()):
            group.sort(key=lambda o: o["id"])
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    if a["id"] == b["id"]:
                        continue   # reported as a duplicate ID
                    x, y = a["_amount"], b["_amount"]
                    if abs(x - y) <= pct * max(x, y) and \
                            abs((date(a["close_date"]) - date(b["close_date"])).days) <= days:
                        uf.union(a["id"], b["id"])
        groups = defaultdict(list)
        for o in self.opps:
            if o.get("id") in uf.p and not any(o is m for m in groups[uf.find(o["id"])]):
                groups[uf.find(o["id"])].append(o)
        for n, (_, members) in enumerate(sorted(groups.items()), 1):
            members.sort(key=lambda o: (date(o.get("created_date")) or dt.date.max,
                                        -sum(1 for v in o["_raw"].values() if v), o["id"]))
            surv = members[0]
            gid = f"D{n:03d}"
            why = (f"same account {surv['account_id']}, amounts within {pct:.0%}, close dates within {days} days")
            pipe = sum(self.amt(m) for m in members)
            self.merges.append({"group_id": gid, "object": "opportunity", "survivor": surv, "merge": members[1:],
                                "reason": why, "open_pipeline": pipe, "verdict": "merge", "conflicts": []})
            for m in members:
                self.add(m["id"], "opportunity", "duplicate_deal", "high" if self.amt(m) else "medium", self.amt(m),
                         m.get("owner"), f"group {gid}: likely the same deal entered twice ({why}); "
                         f"proposed survivor {surv['id']}", [x["id"] for x in members])

    def check_loss_reasons(self):
        """Closed-lost deals whose loss reason is blank or a placeholder: win/loss and ICP work need it."""
        lost = [o for o in self.opps if o["_outcome"] == "lost"]
        if not self.has("opportunity", "loss_reason"):
            return self.skip("lost_without_reason", "no loss reason column in the opportunity export")
        if not lost:
            return self.skip("lost_without_reason", "no closed-lost deals in the export")
        self.ran("lost_without_reason", ["opportunity"])
        self.scope["lost_without_reason"] = {"opportunity": lost}
        ph = {p.lower() for p in self.cfg["loss_reason_placeholders"]}
        bad = 0
        for o in lost:
            v = (o.get("loss_reason") or "").strip()
            if not v or v.lower() in ph:
                bad += 1
                self.add(o.get("id"), "opportunity", "lost_without_reason", "medium", 0, o.get("owner"),
                         "loss reason is blank" if not v else f"loss reason '{v}' is a placeholder")
        share = bad / len(lost)
        self.loss_reason_stats = {"without_reason": bad, "lost": len(lost), "share": round(share, 3)}
        self.notes.append(f"{bad} of {len(lost)} closed-lost deals ({share:.0%}) have no real loss reason (blank or "
                          "a placeholder such as Other or N/A). Win/loss analysis and ICP scoring depend on these.")

    def check_contact_hygiene(self):
        """Malformed emails, role mailboxes, test or junk records, email domain vs account domain, hard
        bounces, and contacts with no activity for a year (archive candidates). Details never show an
        address in full."""
        checks = ("invalid_email", "role_mailbox", "junk_record", "email_domain_mismatch", "bounced_email",
                  "inactive_contact")
        if not self.contacts:
            for c in checks:
                self.skip(c, "no contact export")
            return
        cfg = self.cfg
        has_email = self.has("contact", "email")
        roles = {r.lower() for r in cfg["role_mailboxes"]}
        junk = {w.lower() for w in cfg["junk_words"]}
        junk_dom = [d.lower() for d in cfg["junk_domains"]]
        bounce_cols = [h for h in self.contacts[0]["_raw"] if "bounce" in h]
        has_bounce = self.has("contact", "email_status") or bool(bounce_cols)
        can_match = has_email and self.has("contact", "account_id") and self.has("account", "domain")
        has_activity = self.has("contact", "last_activity")
        if has_email:
            self.ran("invalid_email", ["contact"])
            self.ran("role_mailbox", ["contact"])
        else:
            for c in ("invalid_email", "role_mailbox"):
                self.skip(c, "contact export has no email column")
        if has_email or {"first_name", "last_name", "name"} & self.cols.get("contact", set()):
            self.ran("junk_record", ["contact"])
        else:
            self.skip("junk_record", "contact export has no email or name column")
        if can_match:
            self.ran("email_domain_mismatch", ["contact"])
        else:
            self.skip("email_domain_mismatch", "needs contact email and account ID, and an account export with domains")
        if has_bounce:
            self.ran("bounced_email", ["contact"])
        else:
            self.skip("bounced_email", "no email status or bounce column on contacts")
        if has_activity:
            self.ran("inactive_contact", ["contact"])
        else:
            self.skip("inactive_contact", "no last activity column on contacts")
        hard = {"bounced", "hard bounce", "hard_bounce", "hardbounce", "hard bounced", "hard-bounced",
                "undeliverable", "invalid"}
        for c in self.contacts:
            cid, own = c.get("id"), c.get("owner")
            e = (c.get("email") or "").strip()
            bad_form = bool(e) and not VALID_EMAIL.fullmatch(e)
            host = e.rsplit("@", 1)[1].lower() if not bad_form and "@" in e else ""
            if bad_form:
                self.add(cid, "contact", "invalid_email", "medium", 0, own,
                         "email isn't a valid address (needs one @ and a domain such as name.com)")
            local = e.split("@")[0].split("+")[0].lower() if e and not bad_form else ""
            if local in roles:
                self.add(cid, "contact", "role_mailbox", "low", 0, own,
                         f"a shared role mailbox ({local}@...) rather than a person")
            toks = set()
            for f in ("first_name", "last_name", "name"):
                toks.update(t for t in re.split(r"[^a-z0-9]+", (c.get(f) or "").lower()) if t)
            toks.update(t for t in re.split(r"[^a-z0-9]+", local) if t)
            is_junk = bool(toks & junk) or any(re.fullmatch(r"test\d+", t) for t in toks) or \
                any(host == d or host.endswith("." + d) for d in junk_dom if host)
            if is_junk:
                self.add(cid, "contact", "junk_record", "medium", 0, own,
                         "looks like a test or junk record (test words in the name or email, or a placeholder "
                         "domain)")
            if can_match and not bad_form and not is_junk and c.get("account_id") in self.acc_by_id:
                cd = company_domain(e, cfg)
                ad = company_domain(self.acc_by_id[c["account_id"]].get("domain"), cfg)
                if cd and ad and cd != ad:
                    self.add(cid, "contact", "email_domain_mismatch", "low", 0, own,
                             f"email domain {cd} differs from account {c['account_id']}'s domain {ad}: a job change "
                             "or the wrong account?")
            if has_bounce:
                st = (c.get("email_status") or "").strip().lower()
                flag_col = any(truthy(c["_raw"].get(h)) for h in bounce_cols)
                if st in hard or ("hard" in st and "bounc" in st) or flag_col:
                    self.add(cid, "contact", "bounced_email", "medium", 0, own,
                             "email hard-bounced; find a current address or archive the contact")
            if has_activity:
                last = date(c.get("last_activity"))
                if last and (self.as_of - last).days >= cfg["inactive_contact_days"]:
                    days = (self.as_of - last).days
                    self.add(cid, "contact", "inactive_contact", "low", 0, own,
                             f"no activity for {days} days: archive candidate")
                    self.archive.append({"contact_id": cid, "account_id": c.get("account_id") or "",
                                         "email": e, "owner": own or "", "last_activity": last.isoformat(),
                                         "days_inactive": days})

    # ----- completeness -----
    def check_won_required(self):
        """Closed-won deals feed bookings and commission: check the fields they must carry."""
        fields = [f for f in self.cfg.get("won_required") or []]
        won = [o for o in self.opps if o["_outcome"] == "won"]
        if not fields or not won:
            return
        present = [f for f in fields if self.has("opportunity", f) or f in self.opps[0]["_raw"]]
        missing = [f for f in fields if f not in present]
        if missing:
            self.notes.append("Closed-won deals weren't checked for " + ", ".join(missing)
                              + ": the column isn't in the opportunity export.")
        if not present:
            return
        self.ran("required_field_blank", ["opportunity"])
        self.won_checked = True
        for o in won:
            for f in present:
                v = o.get(f) if f in ALIASES["opportunity"] else o["_raw"].get(f)
                if f == "amount":
                    blank = "zero" if o.get("amount") and o.get("_amount") == 0 else "" if o.get("amount") else "blank"
                else:
                    blank = self.blank_kind(v)
                if blank:
                    self.add(o.get("id"), "opportunity", "required_field_blank", "medium", 0, o.get("owner"),
                             f"'{f}' is {blank} on a closed-won deal", key=f)

    def check_object_required(self):
        """Required fields on accounts and contacts: the configured defaults plus any field the field list
        marks required. A blank the orphan check already reports isn't reported twice."""
        meta = self.d.get("field") or []
        for kind, rows, key in (("account", self.accounts, "account_required"),
                                ("contact", self.contacts, "contact_required")):
            if not rows:
                continue
            want = list(self.cfg.get(key) or [])
            for f in meta:
                if truthy(f.get("required")) and obj_of(f.get("object")) == kind:
                    want.append(canonical(kind, f.get("field")))
            skip = {"id"}
            if kind in self.owner_checked:
                skip.add("owner")
            if kind == "contact" and self.has("contact", "account_id"):
                skip.add("account_id")    # the orphan check reports contacts with no account
            checkable, seen = [], set()
            for f in want:
                if f in seen or f in skip:
                    continue
                seen.add(f)
                if self.has(kind, f) or f in rows[0]["_raw"]:
                    checkable.append(f)
                else:
                    self.notes.append(f"Required {kind} field '{f}' isn't in the {kind} export, so it wasn't checked.")
            if not checkable:
                continue
            self.ran("required_field_blank", [kind])
            for r in rows:
                for f in checkable:
                    v = r.get(f) if f in ALIASES[kind] else r["_raw"].get(f)
                    blank = self.blank_kind(v)
                    if blank:
                        amount = self.acc_pipeline.get(r.get("id"), 0.0) if kind == "account" else 0
                        self.add(r.get("id"), kind, "required_field_blank", "medium" if amount else "low", amount,
                                 r.get("owner"), f"'{f}' is {blank} on the {kind}", key=f)

    def check_required(self):
        rq = self.required
        dedicated = {"amount": "zero_amount", "next_step": "no_next_step"}
        if not self.has("opportunity", "stage"):
            for c in ("required_field_blank", "no_next_step", "zero_amount"):
                self.skip(c, "no stage column")
            return
        for f, check in dedicated.items():
            if not self.has("opportunity", f):
                self.skip(check, f"no {f.replace('_', ' ')} column in the opportunity export")
            elif rq.get(f, 99) > 1 and not self.rank:
                self.skip(check, "stage order unknown: add stage settings with an order or probability, "
                                 "a probability column, or a stage order in your settings")
        # amount and next step have their own checks; account and owner are covered by the orphan check;
        # ID and stage can't be blank in a usable export. Each blank is counted once.
        own_check = set(dedicated) | {"account_id", "owner", "opportunity_id", "id", "stage"}
        other = {f: r for f, r in rq.items() if f not in own_check}
        fields_meta = self.d.get("field") or []
        always = {canonical("opportunity", f.get("field")) for f in fields_meta
                  if truthy(f.get("required")) and obj_of(f.get("object")) == "opportunity"} - own_check
        for f in always:
            other[f] = 1
        checkable = {}
        for f, r in other.items():
            canon = f if f in ALIASES["opportunity"] else None
            present = (canon and self.has("opportunity", canon)) or any(f in o["_raw"] for o in self.opps[:1])
            if not present:
                self.notes.append(f"Required field '{f}' isn't in the opportunity export, so it wasn't checked.")
                continue
            if r > 1 and not self.rank:
                continue
            checkable[f] = (r, canon)
        if checkable:
            self.ran("required_field_blank", ["opportunity"])
        elif "required_field_blank" not in self.assessed:
            self.skip("required_field_blank", "no required field could be checked against the export")
        for o in self.open_opps:
            r = self.stage_rank(o)
            for f, (frm, canon) in sorted(checkable.items()):
                if frm > 1 and (r is None or r < frm):
                    continue
                v = o.get(canon) if canon else o["_raw"].get(f)
                blank = self.blank_kind(v)
                if blank:
                    self.add(o.get("id"), "opportunity", "required_field_blank", "medium", self.amt(o), o.get("owner"),
                             f"'{f}' is {blank} at stage {o.get('stage')}", key=f)
        if self.has("opportunity", "next_step") and (rq.get("next_step", 99) <= 1 or self.rank):
            self.ran("no_next_step", ["opportunity"])
            for o in self.open_opps:
                r = self.stage_rank(o) or (1 if rq.get("next_step", 99) <= 1 else None)
                ns = self.blank_kind(o.get("next_step"))
                if r and r >= rq.get("next_step", 99) and ns and not o.get("next_step_date"):
                    self.add(o.get("id"), "opportunity", "no_next_step", "high" if self.is_late(o) else "medium",
                             self.amt(o), o.get("owner"), f"no next step or next-step date at stage {o.get('stage')}"
                             + (f" (next step is {ns})" if ns != "blank" else ""))
        if self.has("opportunity", "amount") and (rq.get("amount", 99) <= 1 or self.rank):
            self.ran("zero_amount", ["opportunity"])
            for o in self.open_opps:
                r = self.stage_rank(o) or (1 if rq.get("amount", 99) <= 1 else None)
                if o["_amount_bad"]:
                    continue  # unreadable, reported as a format problem
                if r and r >= rq.get("amount", 99) and not o["_amount"]:
                    self.add(o.get("id"), "opportunity", "zero_amount", "high", 0, o.get("owner"),
                             f"amount is {'blank' if not o.get('amount') else 'zero'} at stage {o.get('stage')}")

    # ----- timeliness -----
    def won_stage_times(self):
        """{stage (lowercase): (percentile days, won deals)} of won deals' time in each stage, from the stage-history
        export; stages with fewer than min_won_for_age won deals are left out."""
        won = {o.get("id") for o in self.opps if o["_outcome"] == "won" and o.get("id")}
        days = defaultdict(list)
        for r in self.d.get("stage_history") or []:
            en, ex = date(r.get("entered")), date(r.get("exited"))
            if r.get("opportunity_id") in won and r.get("stage") and en and ex and ex >= en:
                days[r["stage"].strip().lower()].append((ex - en).days)
        out = {}
        for st, v in days.items():
            if len(v) >= self.cfg["min_won_for_age"]:
                v.sort()
                q = self.cfg["won_stage_percentile"] / 100 * (len(v) - 1)   # linear interpolation between ranks
                lo = int(q)
                out[st] = (v[lo] + (v[min(lo + 1, len(v) - 1)] - v[lo]) * (q - lo), len(v))
        return out

    def stage_entry_from_history(self):
        """{deal id: date it entered its latest stage} from the stage-history export, only when that stage is the one on
        the opportunity row and the visit has no exit date: otherwise the two files disagree and neither date is used."""
        now = {o["id"]: (o.get("stage") or "").strip().lower() for o in self.open_opps if o.get("id")}
        visits = defaultdict(list)
        for r in self.d.get("stage_history") or []:
            en = date(r.get("entered"))
            if r.get("opportunity_id") in now and en and en <= self.as_of:
                visits[r["opportunity_id"]].append((en, (r.get("stage") or "").strip().lower(), bool(r.get("exited"))))
        out = {}
        for oid, v in visits.items():
            last = max(x[0] for x in v)
            if now[oid] and (last, now[oid], False) in v:
                out[oid] = last
        return out

    def check_timeliness(self):
        if self.has("opportunity", "close_date"):
            self.ran("past_close_date", ["opportunity"])
            for o in self.open_opps:
                cd = date(o.get("close_date"))
                if cd and cd < self.as_of:
                    self.add(o.get("id"), "opportunity", "past_close_date", "high", self.amt(o), o.get("owner"),
                             f"close date {cd} is {(self.as_of - cd).days} days before {self.as_of}")
        else:
            self.skip("past_close_date", "no close date column")
        act_col = "last_activity" if self.has("opportunity", "last_activity") else (
            "last_modified" if self.has("opportunity", "last_modified") else None)
        if act_col == "last_modified":
            self.notes.append("No last-activity column, so staleness uses last modified date. Edits that aren't "
                              "sales activity (imports, automation) can hide stale deals.")
        med, hist = {}, self.d.get("stage_history") is not None
        entry = {"opportunity row": 0, "stage history": 0, "neither": 0}
        if self.has("opportunity", "stage_entered") or hist:
            days, from_hist = defaultdict(list), self.stage_entry_from_history()
            for o in self.open_opps:
                se = date(o.get("stage_entered"))
                src = "opportunity row" if se else "stage history" if o.get("id") in from_hist else "neither"
                entry[src] += 1
                se = se or from_hist.get(o.get("id"))
                if se:
                    o["_dis"], o["_dis_from"] = (self.as_of - se).days, src
                    days[(o.get("stage") or "").strip().lower()].append(o["_dis"])
            med = {s: statistics.median(v) for s, v in days.items() if len(v) >= self.cfg["min_deals_for_stage_median"]}
        won_med, won_n, won_lim = None, 0, None
        if self.has("opportunity", "created_date") and self.has("opportunity", "close_date"):
            cyc = sorted((date(o.get("close_date")) - date(o.get("created_date"))).days for o in self.opps
                         if o["_outcome"] == "won" and date(o.get("close_date")) and date(o.get("created_date"))
                         and date(o.get("close_date")) >= date(o.get("created_date")))
            won_n = len(cyc)
            if won_n >= self.cfg["min_won_for_age"]:
                won_med = statistics.median(cyc)
                won_lim = self.cfg["won_cycle_multiple"] * won_med
            elif won_n:
                self.notes.append(f"Only {won_n} won deals have created and close dates (under "
                                  f"{self.cfg['min_won_for_age']}), so open deals weren't aged against won deals.")
        stage_p = self.won_stage_times()
        if hist and self.open_opps:
            n = len(self.open_opps)
            self.notes.append(f"Time in the current stage: the entry date comes from the opportunity export for {entry['opportunity row']} "
                              f"of {n} open deals and from the stage history for {entry['stage history']}."
                              + (f" {entry['neither']} have no entry date in either file (or the files name different stages), "
                                 "so their time in stage wasn't checked." if entry["neither"] else ""))
        if not hist and med is not None and any(o.get("_dis") is not None for o in self.open_opps):
            self.notes.append(f"No stage history export, so time in stage wasn't compared with the "
                              f"{self.cfg['won_stage_percentile']:g}th percentile of won deals' time in that stage "
                              "(RevOps wiki, stale pipeline). Add a stage history export to check it. Stale deals here are "
                              "judged on last activity, on days in stage against other open deals at that stage, and "
                              "on the deal's whole age against how long won deals took to close, whichever the "
                              "export allows.")
        if hist:
            short = sorted({o.get("stage") for o in self.open_opps if o.get("stage")
                            and o["stage"].lower() not in stage_p})
            if short:
                self.notes.append(f"Fewer than {self.cfg['min_won_for_age']} won deals in the stage history for "
                                  f"{', '.join(short)}, so time in those stages wasn't compared with won deals.")
        # every won deal in the file, no window (pipeline-forecast and deal-journeys use 4 full quarters): said so
        self.won_age = {"basis": "median won cycle (created to close) over every won deal in the file, no window", "multiple": self.cfg["won_cycle_multiple"],
                        "median_days": won_med, "days": won_lim, "won_deals": won_n,
                        "stage_percentile": self.cfg["won_stage_percentile"], "stage_history": hist,
                        "stage_days": {s: v[0] for s, v in sorted(stage_p.items())}}
        if hist:  # only with the export, so a run without one gives the same summary as before
            self.won_age["stage_entry_from"] = entry
        if act_col or med or won_lim is not None or stage_p:
            self.ran("stale_deal", ["opportunity"])
            for o in self.open_opps:
                why = []
                last = date(o.get(act_col)) if act_col else None
                unreadable = act_col and o.get(act_col) and last is None   # reported as a format problem
                if act_col and not unreadable and (last is None or (self.as_of - last).days >= self.cfg["stale_days"]):
                    why.append(f"no activity for {(self.as_of - last).days} days" if last else "no activity recorded")
                st = (o.get("stage") or "").strip().lower()
                m = med.get(st)
                by_hist = " (entry date from the stage history)" if o.get("_dis_from") == "stage history" else ""
                if m and o.get("_dis") is not None and o["_dis"] >= self.cfg["stage_median_multiple"] * m:
                    why.append(f"aged: {o['_dis']} days in stage, at or over {self.cfg['stage_median_multiple']:g}x "
                               f"the stage median of {m:g} days{by_hist}")
                sp = stage_p.get(st)
                if sp and o.get("_dis") is not None and o["_dis"] > sp[0]:
                    why.append(f"aged: {o['_dis']} days in stage, past the {self.cfg['won_stage_percentile']:g}th "
                               f"percentile of won deals' time in {o.get('stage')} ({sp[0]:g} days, {sp[1]} won deals){by_hist}")
                cr = date(o.get("created_date"))
                if won_lim is not None and cr and (self.as_of - cr).days > won_lim:
                    why.append(f"aged: open {(self.as_of - cr).days} days, over "
                               f"{self.cfg['won_cycle_multiple']:g}x the median won cycle ({won_med:g} days, "
                               f"{won_n} won deals: every won deal in the file, no window)")
                if why:
                    self.add(o.get("id"), "opportunity", "stale_deal", "medium", self.amt(o), o.get("owner"),
                             "; ".join(why))
        else:
            self.skip("stale_deal", "no last activity, last modified or stage-entered date column")
        if self.has("opportunity", "push_count"):
            self.ran("repeat_pushes", ["opportunity"])
            for o in self.open_opps:
                n = num(o.get("push_count"), 0) or 0
                if n >= self.cfg["push_flag"]:
                    self.add(o.get("id"), "opportunity", "repeat_pushes", "medium", self.amt(o), o.get("owner"),
                             f"close date pushed {n:g} times")
        else:
            self.skip("repeat_pushes", "no close-date push history (push count column)")

    # ----- integrity -----
    def check_contact_roles(self):
        roles = self.d.get("role")
        if roles is None:
            self.skip("single_threaded", "no opportunity contact roles export")
            self.notes.append("Without contact roles, deals with no contact can't be found.")
            return
        if not {"opportunity_id", "contact_id"} <= self.cols.get("role", set()):
            self.skip("single_threaded", "contact roles export needs opportunity ID and contact ID columns")
            return
        if not self.rank and not self.stage_prob:
            self.skip("single_threaded", "stage order unknown, so late stages can't be told apart")
        n_roles = defaultdict(set)
        for r in roles:
            if r.get("opportunity_id") and r.get("contact_id"):
                n_roles[r["opportunity_id"]].add(r["contact_id"])
        self.ran("orphan", ["opportunity"])
        if self.rank or self.stage_prob:
            self.ran("single_threaded", ["opportunity"])
        for o in self.open_opps:
            k = len(n_roles.get(o.get("id"), ()))
            late = (self.rank or self.stage_prob) and self.is_late(o)
            if late and k < self.cfg["min_contact_roles"]:
                self.add(o.get("id"), "opportunity", "single_threaded", "high", self.amt(o), o.get("owner"),
                         f"{k} contact role{'s' if k != 1 else ''} at late stage {o.get('stage')}")
            elif k == 0:
                self.add(o.get("id"), "opportunity", "orphan", "medium", self.amt(o), o.get("owner"),
                         "open deal with no contact", key="no_contact")

    def signup_contact(self, c):
        """A self-serve sign-up: a sign-up source (sign-up, self-service, free trial, in-app, PLG) or a sign-up date."""
        return bool(SIGNUP_SOURCE.search(str(c.get("lead_source") or "")) or str(c.get("signup_date") or "").strip())

    def detect_motion(self):
        """(motion, how it was set). A self-serve sign-up source on contacts (sign-up, free trial, self-serve,
        in-app) marks product-led sign-ups; plg when they are at least plg_signup_share of contacts."""
        if self.cfg.get("motion"):
            return self.cfg["motion"], "as you set it"
        if self.cfg.get("unmatched_contacts_expected"):
            return "plg", "you said contacts without an account are expected"
        if not self.contacts or not (self.has("contact", "lead_source") or self.has("contact", "signup_date")):
            return "sales-led", "assumed: no contact source or sign-up date column to detect sign-ups from"
        n = sum(1 for c in self.contacts if self.signup_contact(c))
        share = n / len(self.contacts)
        why = f"detected: {n} of {len(self.contacts)} contacts come from self-serve sign-ups"
        cut = float(self.cfg["plg_signup_share"])
        if share >= (cut / 100 if cut > 1 else cut):
            return "plg", why
        return ("hybrid" if n else "sales-led"), why

    def check_orphans(self):
        if self.has("opportunity", "account_id"):
            self.ran("orphan", ["opportunity"])
            for o in self.open_opps:
                a = o.get("account_id")
                if not a:
                    self.add(o.get("id"), "opportunity", "orphan", "high", self.amt(o), o.get("owner"), "deal with no account", key="no_account")
                elif self.accounts and a not in self.acc_by_id:
                    self.add(o.get("id"), "opportunity", "orphan", "high", self.amt(o), o.get("owner"),
                             f"account {a} isn't in the account export", key="account_missing")
        else:
            self.skip("orphan", "no account ID column on opportunities")
        if self.contacts:
            if self.has("contact", "account_id"):
                self.ran("orphan", ["contact"])
                unlinked = 0
                plg = self.motion[0] == "plg"
                for c in self.contacts:
                    a = c.get("account_id")
                    if not a and (plg or self.signup_contact(c)):
                        unlinked += 1
                        self.backlog_ids.add(c.get("id"))
                    elif not a:
                        self.add(c.get("id"), "contact", "orphan", "medium", 0, c.get("owner"), "contact with no account", key="no_account")
                    elif self.accounts and a not in self.acc_by_id:
                        self.add(c.get("id"), "contact", "orphan", "medium", 0, c.get("owner"),
                                 f"account {a} isn't in the account export", key="account_missing")
                if unlinked:
                    self.matching_backlog = unlinked
                    self.notes.append(
                        f"Matching backlog, not a defect: {unlinked} sign-up contact{'' if unlinked == 1 else 's'} "
                        f"with no company yet ({'product-led motion, ' + self.motion[1] if plg else 'self-serve sign-up source'}). "
                        "They were left unlinked and not flagged as orphans (left unlinked on purpose). Match them to companies "
                        "automatically (email domain, workspace) before sales works them; never park them under one "
                        "catch-all account.")
        users = self.d.get("user")
        if users is None:
            self.notes.append("No user list, so records owned by inactive users weren't checked.")
            return
        if not {"id", "name"} & self.cols.get("user", set()):
            self.notes.append("The user list has no user ID or name column, so owners weren't checked.")
            return
        if "active" not in self.cols.get("user", set()):
            self.notes.append("The user list has no active column, so every listed user was treated as active.")
        status = {}
        for u in users:
            act = user_active(u.get("active"))
            for k in (u.get("id"), u.get("name")):
                if k:
                    status[k.strip().lower()] = act
        for kind, rows in (("opportunity", self.open_opps), ("account", self.accounts), ("contact", self.contacts)):
            if not rows:
                continue
            if not self.has(kind, "owner"):
                self.notes.append(f"A user list was supplied but the {kind} export has no owner column, so "
                                  f"{kind} owners weren't checked for inactive users.")
                continue
            self.ran("orphan", [kind])
            self.owner_checked.add(kind)
            for r in rows:
                own = (r.get("owner") or "").strip().lower()
                amount = self.amt(r) if kind == "opportunity" else self.acc_pipeline.get(r.get("id"), 0.0) if kind == "account" else 0
                if not own:
                    if kind == "contact" and r.get("id") in self.backlog_ids:
                        continue    # an unmatched sign-up has no rep yet (product-led: sales works it once matched)
                    self.add(r.get("id"), kind, "orphan", "medium", amount, "", "no owner", key="no_owner")
                elif own not in status:
                    self.add(r.get("id"), kind, "orphan", "low", amount, r.get("owner"), "owner isn't in the user list",
                             key="owner_not_listed")
                elif not status[own]:
                    self.add(r.get("id"), kind, "orphan", "high" if amount else "medium", amount, r.get("owner"),
                             "owned by an inactive user", key="owner_inactive")

    def check_hierarchy(self):
        if not self.accounts:
            return self.skip("account_hierarchy", "no account export")
        children = Counter()
        for kind, rows, col in (("contact", self.contacts, "account_id"), ("opportunity", self.opps, "account_id"),
                                ("account", self.accounts, "parent_id")):
            for r in rows or []:
                if r.get(col):
                    children[r[col]] += 1
        limit = self.cfg["catch_all_children"]
        for acc_id, n in sorted(children.items()):
            if n > limit and acc_id in self.acc_by_id:
                self.ran("account_hierarchy", ["account"])
                self.add(acc_id, "account", "account_hierarchy", "high", self.acc_pipeline.get(acc_id, 0),
                         self.acc_by_id[acc_id].get("owner"),
                         f"catch-all account: {n} contacts, deals and child accounts under it, over {limit}; one "
                         "parent with that many children causes record-lock and sharing problems (data skew). Leave "
                         "unmatched records unlinked until they are matched", key="catch_all")
        if self.has("account", "parent_name"):
            self.check_parent_signals()
        if not self.has("account", "parent_id"):
            if "account_hierarchy" not in self.assessed:
                self.skip("account_hierarchy", "no parent ID column on accounts")
            return
        self.ran("account_hierarchy", ["account"])
        for a in self.accounts:
            p = a.get("parent_id")
            if not p:
                continue
            parent = self.acc_by_id.get(p)
            if parent is None:
                self.add(a.get("id"), "account", "account_hierarchy", "medium", self.acc_pipeline.get(a.get("id"), 0),
                         a.get("owner"), f"parent {p} isn't in the account export", key="parent")
            elif (self.cfg.get("child_owner_follows_parent") and a.get("owner") and parent.get("owner")
                  and a["owner"] != parent["owner"]):
                self.add(a.get("id"), "account", "account_hierarchy", "medium", self.acc_pipeline.get(a.get("id"), 0),
                         a.get("owner"), f"owner differs from parent {p}'s owner ({parent['owner']}); "
                         "reparenting doesn't update child owners", key="parent_owner")

    def check_parent_signals(self):
        """An account that names its parent in text (parent name, ultimate parent) but has no parent link
        (RevOps wiki, account-hierarchy-missing.md). Only with a parent-name column."""
        self.ran("account_hierarchy", ["account"])
        sfx = self.cfg["legal_suffixes"]
        by_name, by_dom = defaultdict(set), defaultdict(set)
        for a in self.accounts:
            if a.get("id"):
                n = norm_name(a.get("name"), sfx)
                if n:
                    by_name[n].add(a["id"])
                d = company_domain(a.get("domain"), self.cfg)
                if d:
                    by_dom[d].add(a["id"])
        for a in self.accounts:
            pn = (a.get("parent_name") or "").strip()
            if not pn or a.get("parent_id") or not a.get("id"):
                continue
            key = norm_name(pn, sfx)
            dom = company_domain(pn, self.cfg) if "." in pn else ""
            if key and key == norm_name(a.get("name"), sfx) or dom and dom == company_domain(a.get("domain"), self.cfg):
                continue    # names itself: the top of its own tree
            hits = sorted((by_name.get(key, set()) | (by_dom.get(dom, set()) if dom else set())) - {a["id"]})
            if hits:
                self.add(a["id"], "account", "account_hierarchy", "medium", self.acc_pipeline.get(a["id"], 0),
                         a.get("owner"), f"names its parent '{pn}' ({', '.join(hits[:3])}) but has no parent link; "
                         "set the parent so pipeline, renewals and customer counts roll up", key="parent_signal")
            else:
                self.add(a["id"], "account", "account_hierarchy", "low", self.acc_pipeline.get(a["id"], 0),
                         a.get("owner"), f"names a parent ('{pn}') that isn't in the account export, and has no "
                         "parent link; add the parent account and link it", key="parent_signal")

    # ----- validity: picklists and stages -----
    def check_picklists(self):
        cfg = self.cfg
        ph = set(cfg["placeholder_values"])
        targets = []   # (object, column, allowed list or None)
        fields_meta = self.d.get("field")
        rows_by = {"opportunity": self.opps, "account": self.accounts, "contact": self.contacts}
        if fields_meta:
            for f in fields_meta:
                vals = [v.strip() for v in re.split(r"[;|]", f.get("picklist_values") or "") if v.strip()]
                if not vals and "picklist" not in (f.get("type") or "").lower():
                    continue
                obj = obj_of(f.get("object"))
                col = find_column(rows_by.get(obj) or [], f.get("field"), f.get("label"))
                if col:
                    targets.append((obj, col, vals or None))
        else:
            self.notes.append("No field list, so picklists were checked only for case variants and placeholder "
                              "share on common fields, not against an allowed list.")
            for obj, cols in (("opportunity", ["lead_source", "type", "forecast_category", "lost_reason",
                                               "loss_reason"]), ("account", ["industry", "type"]),
                              ("contact", ["lead_source", "status"])):
                for c in cols:
                    if rows_by.get(obj) and c in rows_by[obj][0]["_raw"]:
                        targets.append((obj, c, None))
        if self.stage_settings and self.has("opportunity", "stage"):
            targets.append(("opportunity", "_stage", [s["stage"].strip() for s in self.stage_settings.values()]))
        if not targets:
            return self.skip("picklist_sprawl", "no picklist fields found (add a field list with picklist values)")
        self.field_stats = getattr(self, "field_stats", {})
        for obj, col, allowed in targets:
            rows = rows_by.get(obj) or []
            self.ran("picklist_sprawl", [obj])
            get = (lambda r: (r.get("stage") or "").strip()) if col == "_stage" else (lambda r: r["_raw"].get(col, "").strip())
            label = "stage" if col == "_stage" else col
            observed = Counter(get(r) for r in rows if get(r))
            canon = {}
            if allowed:
                low = {v.lower(): v for v in allowed}
                for v in observed:
                    if v in allowed:
                        continue
                    if v.lower() in low:
                        canon[v] = (low[v.lower()], "case variant of")
                    else:
                        best = max(allowed, key=lambda a: jaro_winkler(v.lower(), a.lower()))
                        if jaro_winkler(v.lower(), best.lower()) >= cfg["name_similarity"]:
                            canon[v] = (best, "spelling variant of")
                        else:
                            canon[v] = (None, "not in the allowed list")
            else:
                groups = defaultdict(list)
                for v, n in observed.items():
                    groups[v.lower()].append((n, v))
                for _, vs in groups.items():
                    if len(vs) > 1:
                        top = sorted(vs, key=lambda x: (-x[0], x[1]))[0][1]
                        for _, v in vs:
                            if v != top:
                                canon[v] = (top, "case variant of")
            for r in rows:
                v = get(r)
                if v in canon:
                    target, how = canon[v]
                    amount = self.amt(r) if obj == "opportunity" else 0
                    self.add(r.get("id"), obj, "picklist_sprawl", "medium" if col == "_stage" else "low", amount,
                             r.get("owner"), f"{label} '{v}' is {how}" + (f" '{target}'" if target else ""), key=label)
            filled = sum(observed.values())
            placeholders = sum(n for v, n in observed.items() if v.lower() in ph)
            share = placeholders / filled if filled else 0
            if col != "_stage" and filled and share > cfg["placeholder_share"]:
                self.add(f"{obj}.{label}", "field", "picklist_sprawl", "medium", 0, "",
                         f"{share:.0%} of filled values are placeholders (Other/Unknown); flag above "
                         f"{cfg['placeholder_share']:.0%}", key="placeholders")
            if canon and col != "_stage":
                self.add(f"{obj}.{label}", "field", "picklist_sprawl", "low", 0, "",
                         f"{len(canon)} values outside the list or misspelt: " + ", ".join(sorted(canon)[:6]), key="values")
            self.field_stats[(obj, label)] = {"variants": sorted(canon), "placeholder_share": round(share, 3),
                                              "values": len(observed)}

    def check_stage_design(self):
        if not self.has("opportunity", "stage"):
            return self.skip("stage_design", "no stage column")
        self.ran("stage_design", ["stage"])
        cfg = self.cfg
        stages = self.open_stages
        self.stage_stats = {}
        if len(stages) > cfg["max_open_stages"]:
            self.add("pipeline", "stage", "stage_design", "medium", 0, "",
                     f"{len(stages)} open stages; flag above {cfg['max_open_stages']}")
        window = [o for o in self.open_opps if not self.has("opportunity", "created_date") or (
            date(o.get("created_date")) and (self.as_of - date(o["created_date"])).days <= cfg["stage_window_days"])]
        counts = Counter((o.get("stage") or "").strip().lower() for o in window)
        total = sum(counts.values())
        self.stage_deals = (total, len(self.open_opps), self.has("opportunity", "created_date"))
        indicative = total < cfg["min_deals_for_stage_share"]
        top = None   # highest probability so far, in stage order
        for s in stages:
            n = counts.get(s.lower(), 0)
            share = n / total if total else 0
            self.stage_stats[s] = {"rank": self.rank.get(s.lower()), "open_deals": n, "share": round(share, 3),
                                   "probability": self.stage_prob.get(s.lower())}
            if total and share < cfg["min_stage_share"]:
                self.add(s, "stage", "stage_design", "low", 0, "",
                         f"holds {n} of {total} open deals created in the last {cfg['stage_window_days']} days ({share:.1%}); flag under "
                         f"{cfg['min_stage_share']:.0%}" + (" (indicative only: few deals)" if indicative else ""), key="unused")
            p = self.stage_prob.get(s.lower())
            if p is not None and self.order_src not in ("stage settings (probability)",
                                                        "median probability on the opportunities"):
                if top is not None and p < top[1]:
                    self.add(s, "stage", "stage_design", "low", 0, "",
                             f"probability {p:g}% is lower than an earlier stage's ({top[0]} at {top[1]:g}%); "
                             "probabilities should rise with stage order", key="probability")
                if top is None or p > top[1]:
                    top = (s, p)
            if SELLER_ACTIVITY.search(s):
                self.add(s, "stage", "stage_design", "low", 0, "",
                         "named for a seller activity; name stages for what the buyer has verified", key="activity")
        if not self.has("opportunity", "created_date"):
            self.notes.append(f"No created date, so stage use counts every open deal, not just the last "
                          f"{cfg['stage_window_days']} days.")
        self.notes.append("Stage use is measured from each deal's current stage. Stage history would show stages "
                          "deals skip, which current stage can't.")

    # ----- fields -----
    def asked_for(self, obj, name):
        """Where this audit asks people to fill a field ('from Proposal', 'on won deals'), or ''. Such a field is
        never put on the list to retire: the same report would tell people to fill it."""
        if obj not in ALIASES:
            return ""
        key = re.sub(r"_c$", "", norm_header(name))
        names = {key, canonical(obj, key), canonical(obj, name)}
        if obj == "opportunity":
            hit = next((k for k in sorted(names) if k in self.required), None)
            if hit:
                return self.required_label(hit, {})
            if names & set(self.cfg.get("won_required") or []):
                return "on won deals"
            return {"loss_reason": "on lost deals", "next_step_date": "with every next step"}.get(canonical(obj, key), "")
        return f"on every {obj}" if names & set(self.cfg.get(f"{obj}_required") or []) else ""

    def check_fields(self):
        meta = [f for f in (self.d.get("field") or []) if f.get("field")]
        notes = {(obj_of(n.get("object")), norm_header(n.get("field"))): n
                 for n in (self.d.get("owner_note") or []) if n.get("field")}
        self.field_rows = []
        if not meta:
            self.skip("unused_field", "no field list (metadata), or no field-name column in it")
            if not notes:
                self.skip("field_ownership", "no field list or field-owner notes")
                return
        rows_by = {"opportunity": self.opps, "account": self.accounts, "contact": self.contacts}
        has_owner_info = bool(notes) or any(f.get("owner") or f.get("source_system") for f in meta) or \
            bool({"owner", "source_system"} & self.cols.get("field", set()))
        stage_fields = self._from_settings() | set(self.required)
        unmeasured, kept = [], []
        # fields named only in the owner notes are checked for ownership too
        listed = {(obj_of(f.get("object")), norm_header(f.get("field"))) for f in meta}
        extra = [{"object": n.get("object"), "field": n.get("field"), "_notes_only": True}
                 for k, n in sorted(notes.items()) if k not in listed]
        # fill rates: '1%' is a percent; plain values are fractions if every one is 1 or less
        rates, frac = percent_values([f.get("fill_rate") for f in meta])
        for f, r in zip(meta, rates):
            f["_fill_rate"] = None if r is None else r / 100
        if frac:
            self.notes.append("Fill rates in the field list are all 1 or less, so they were read as fractions "
                              "(0.6 = 60%).")
        for f in meta + extra:
            obj, name = obj_of(f.get("object")), f.get("field") or ""
            key = norm_header(name)
            rows = rows_by.get(obj) or []
            fill = None
            if f.get("_notes_only"):
                pass   # not in the field list: ownership only
            elif f.get("_fill_rate") is not None:
                fill = f["_fill_rate"]
            elif f.get("fill_count") and rows:
                fill = (num(f["fill_count"], 0) or 0) / len(rows)
            else:
                col = find_column(rows, name, f.get("label"))
                if col:
                    fill = sum(1 for r in rows if r["_raw"].get(col)) / len(rows)
            created = date(f.get("created_date"))
            new = bool(created and (self.as_of - created).days < self.cfg["new_field_days"])
            status = "new (skipped)" if new else "not measured" if fill is None else "unused" if fill == 0 else \
                "underused" if fill < self.cfg["underused_fill"] else "in use"
            if truthy(f.get("required")) and status in ("unused", "underused"):
                status = "required but never filled" if fill == 0 else "required but rarely filled"
            # last written (a governance column): a field nobody has written for field_unused_days is unused too
            last_used = date(f.get("last_used")) if f.get("last_used") else None
            idle_days = (self.as_of - last_used).days if last_used else None
            if (idle_days is not None and idle_days > self.g("field_unused_days") and not new
                    and not truthy(f.get("required")) and status in ("in use", "not measured")):
                status = "not used lately"
            asked = self.asked_for(obj, name) if status in ("unused", "underused", "not used lately") else ""
            if asked:
                kept.append(f"{obj}.{name} (" + (f"last used {last_used}" if status == "not used lately" else
                                                 f"{fill:.0%} filled") + f", asked for {asked})")
                status = "little used, but this audit asks for it"
            note = notes.get((obj, key)) or {}
            owner = note.get("owner") or f.get("owner") or ""
            source = note.get("source_system") or f.get("source_system") or ""
            important = truthy(f.get("required")) or bool(f.get("picklist_values")) or key in stage_fields or \
                key.replace("_c", "") in CORE_FIELDS or key in CORE_FIELDS
            self.field_rows.append({"object": obj, "field": name, "label": f.get("label") or "",
                                    "type": f.get("type") or "", "definition": f.get("definition") or "",
                                    "owner": owner, "allowed_values": "; ".join(
                                        v.strip() for v in re.split(r"[;|]", f.get("picklist_values") or "") if v.strip()),
                                    "required_at_stage": self.required_label(key, f), "source_system": source,
                                    "update_rule": "", "fill_rate": "" if fill is None else round(fill, 3),
                                    "status": status, "_important": important, "_used": f.get("used_in")})
            if fill is None and not new and not f.get("_notes_only") and last_used is None:
                unmeasured.append(name)
            if status in ("unused", "underused"):
                self.add(f"{obj}.{name}", "field", "unused_field", "low", 0, owner,
                         f"{fill:.0%} filled ({status}); created {created or 'date unknown'}")
            elif status == "not used lately":
                self.add(f"{obj}.{name}", "field", "unused_field", "low", 0, owner,
                         f"last used {last_used} ({idle_days} days ago; flag after {self.g('field_unused_days')} "
                         f"days without a write); created {created or 'date unknown'}", key="last_used")
            elif status.startswith("required but"):
                self.ran("required_field_blank", ["field"])
                self.add(f"{obj}.{name}", "field", "required_field_blank", "medium", 0, owner,
                         f"{status}: fix the form (is the field on the layout, and can reps know the value "
                         f"when it's required?); {fill:.1%} filled. Don't retire a required field.")
            if has_owner_info and (not owner or not source):
                gap = " and ".join(x for x, v in (("owner", owner), ("source system", source)) if not v)
                self.add(f"{obj}.{name}", "field", "field_ownership", "medium" if important else "low", 0, "",
                         f"no {gap}" + (" on an important field" if important else ""))
        if meta:
            self.ran("unused_field", ["field"])
        if kept:
            self.notes.append("Little used, but not on the list of fields to retire, because this audit asks people to "
                              "fill them: " + "; ".join(sorted(kept)) + ".")
        if unmeasured:
            self.notes.append(f"Fill rate couldn't be measured for {len(unmeasured)} fields (not in the exports and "
                              "no fill counts): " + ", ".join(sorted(unmeasured)[:8]) + ".")
        if has_owner_info:
            self.ran("field_ownership", ["field"])
        else:
            self.skip("field_ownership", "no field owner or source-system information")

    def required_label(self, key, f):
        r = self.required.get(key)
        if truthy(f.get("required")):
            return "always"
        if r is None:
            return ""
        if r <= 1:
            return "every open stage"
        st = self.open_stages[r - 1] if self.rank and r - 1 < len(self.open_stages) else f"stage {r}"
        return f"from {st}"

    # ----- governance: fields, automations, stage requirements (each only with its own input) -----
    def check_field_governance(self):
        """Fields with no description, fields that repeat another's meaning, picklists offering a catch-all value.
        Runs when the field list carries a description or last-used column, or with field_governance set."""
        meta = [f for f in (self.d.get("field") or []) if f.get("field")]
        has_def, has_used = self.has("field", "definition"), self.has("field", "last_used")
        if not meta or not (has_def or has_used or self.g("field_governance")):
            return
        rows = {(r["object"], r["field"]): r for r in getattr(self, "field_rows", [])}
        listed = [f for f in meta if (f.get("type") or "").strip().lower() != "id"]
        stats = {"fields": len(listed)}
        if has_def:
            self.ran("undocumented_field", ["field"])
            missing = 0
            for f in listed:
                obj, name = obj_of(f.get("object")), f["field"]
                if self.blank_kind(f.get("definition")):
                    missing += 1
                    r = rows.get((obj, name)) or {}
                    self.add(f"{obj}.{name}", "field", "undocumented_field", "medium" if r.get("_important") else "low",
                             0, r.get("owner") or f.get("owner"), "no description: write what it means, its allowed "
                             "values, who fills it in and which reports and automations use it")
            stats["with_description"] = len(listed) - missing
            stats["description_coverage"] = round((len(listed) - missing) / len(listed), 3) if listed else None
        else:
            self.skip("undocumented_field", "the field list has no description column")
        # the same meaning twice: labels equal once qualifiers (old, legacy, 2, copy...) are removed, or one description
        self.ran("duplicate_meaning_field", ["field"])
        groups = defaultdict(set)
        bare = set()   # (object, label) where one field carries the plain label
        for f in listed:
            obj = obj_of(f.get("object"))
            label = re.sub(r"[^a-z0-9]+", " ", (f.get("label") or f["field"]).lower())
            key = " ".join(FIELD_QUALIFIERS.sub(" ", label).split())
            if key:
                groups[(obj, "label", key)].add(f["field"])
                if " ".join(label.split()) == key:
                    bare.add((obj, key))
            d = " ".join(re.sub(r"[^a-z0-9]+", " ", (f.get("definition") or "").lower()).split())
            if len(d.split()) >= 3:
                groups[(obj, "description", d)].add(f["field"])
        pairs = defaultdict(set)   # (object, field) -> the fields it repeats
        for (obj, how, key), names in groups.items():
            # a label group needs the plain label itself ("Segment" with "Segment 2"), so numbered siblings such as
            # "Address Line 1" and "Address Line 2" aren't read as copies
            if len(names) > 1 and (how == "description" or (obj, key) in bare):
                for n in names:
                    pairs[(obj, n)].update(names - {n})
        for (obj, n), others in sorted(pairs.items()):
            r = rows.get((obj, n)) or {}
            self.add(f"{obj}.{n}", "field", "duplicate_meaning_field", "medium", 0, r.get("owner"),
                     "repeats the meaning of " + ", ".join(sorted(others)[:4]) + " (same name once 'old', 'legacy', "
                     "numbers and the like are removed, or the same description); keep one, map the other's values "
                     "into it and retire it")
        stats["duplicate_meaning_fields"] = len(pairs)
        self.ran("catch_all_picklist", ["field"])
        catch = {str(v).lower() for v in self.g("catch_all_values")}
        n_catch = 0
        for f in listed:
            vals = [v.strip() for v in re.split(r"[;|]", f.get("picklist_values") or "") if v.strip()]
            hit = [v for v in vals if v.lower() in catch]
            if hit:
                n_catch += 1
                obj = obj_of(f.get("object"))
                r = rows.get((obj, f["field"])) or {}
                self.add(f"{obj}.{f['field']}", "field", "catch_all_picklist", "low", 0, r.get("owner"),
                         f"the picklist offers {', '.join(repr(v) for v in hit)}: a value that answers nothing. Replace "
                         "it with specific values, or require a short reason when it is picked")
        stats["catch_all_picklists"] = n_catch
        if has_used:
            stats["not_used_days"] = self.g("field_unused_days")
            stats["not_used_lately"] = sum(1 for r in getattr(self, "field_rows", []) if r["status"] == "not used lately")
        self.field_governance = stats

    def _user_status(self):
        users = self.d.get("user")
        if users is None or not {"id", "name"} & self.cols.get("user", set()):
            return None
        status = {}
        for u in users:
            for k in (u.get("id"), u.get("name")):
                if k:
                    status[k.strip().lower()] = user_active(u.get("active"))
        return status

    def check_automations(self):
        """Automation changes with no change record or test, automations owned by departed users, and the run
        failure rate with failing and idle automations (RevOps wiki, untested-automation-changes.md and
        metrics/automation-failure-rate.md)."""
        autos = [a for a in (self.d.get("automation") or []) if a.get("name")]
        runs = [r for r in (self.d.get("automation_run") or []) if r.get("automation")]
        if not autos and not runs:
            return
        self.automation_count = len(autos)
        by_name = {a["name"].strip().lower(): a for a in autos}
        if not autos:
            self.skip("untested_automation_change", "no automation list")
            self.skip("automation_departed_owner", "no automation list")
        else:
            self._automation_changes(autos)
            self._automation_owners(autos)
        if not runs:
            self.skip("automation_failure", "no automation run log")
        else:
            self._automation_runs(runs, autos, by_name)

    def _automation_changes(self, autos):
        if not (self.has("automation", "tested") or self.has("automation", "change_record")):
            return self.skip("untested_automation_change", "the automation list has no tested or change-record column")
        self.ran("untested_automation_change", ["automation"])
        window = self.g("automation_change_days")
        dated = self.has("automation", "last_modified")
        undated = 0
        for a in autos:
            changed = date(a.get("last_modified")) if a.get("last_modified") else None
            if dated:
                if changed is None:
                    undated += 1
                    continue
                if not 0 <= (self.as_of - changed).days <= window:
                    continue
            if truthy(a.get("tested")) or not self.blank_kind(a.get("change_record")):
                continue
            active = user_active(a.get("active"))
            who = a.get("modified_by") or ""
            self.add(a["name"], "automation", "untested_automation_change", "medium" if active else "low", 0,
                     a.get("owner") or who,
                     (f"changed {changed}" if changed else "changed") + (f" by {who}" if who else "")
                     + " with no change record and no test recorded" + ("" if active else " (switched off)")
                     + "; every change needs a ticket, a sandbox test and the business owner's sign-off")
        if not dated:
            self.notes.append("The automation list has no last-modified date, so every automation was checked for a "
                              f"change record or test, not only changes in the last {window} days.")
        if undated:
            self.notes.append(f"{undated} automations have no readable last-modified date, so their latest change "
                              "wasn't checked for a change record or test.")

    def _automation_owners(self, autos):
        status = self._user_status()
        if status is None:
            return self.skip("automation_departed_owner", "no user list to tell who has left")
        col = "owner" if self.has("automation", "owner") else "modified_by" if self.has("automation", "modified_by") \
            else None
        if col is None:
            return self.skip("automation_departed_owner", "the automation list has no owner or modified-by column")
        self.ran("automation_departed_owner", ["automation"])
        for a in autos:
            who = (a.get(col) or "").strip()
            active = user_active(a.get("active"))
            role = "owned" if col == "owner" else "last changed"
            if not who:
                if col == "owner":
                    self.add(a["name"], "automation", "automation_departed_owner", "low", 0, "",
                             "no owner named: every automation needs a purpose and an owner")
            elif who.lower() not in status:
                self.add(a["name"], "automation", "automation_departed_owner", "low", 0, who,
                         f"{role} by {who}, who isn't in the user list (left, or a system user to add)")
            elif not status[who.lower()]:
                self.add(a["name"], "automation", "automation_departed_owner", "medium" if active else "low", 0, who,
                         f"{role} by {who}, an inactive user; name a current owner before the next change"
                         + ("" if active else " (switched off)"))

    def _automation_runs(self, runs, autos, by_name):
        self.ran("automation_failure", ["automation"])
        win, idle = self.g("automation_error_days"), self.g("automation_idle_days")
        per = {}
        unread = other = 0
        first = last = None
        for r in runs:
            d = date(r.get("run_at"))
            if d is None:
                unread += 1
                continue
            first, last = min(first or d, d), max(last or d, d)
            key = r["automation"].strip().lower()
            p = per.setdefault(key, {"automation": (by_name.get(key) or {}).get("name") or r["automation"].strip(),
                                     "runs": 0, "errors": 0, "skipped": 0, "runs_7d": 0, "errors_7d": 0,
                                     "skipped_7d": 0, "last_run": None, "last_error": None})
            st = r.get("status") or ""
            kind = "error" if FAILED_RUN.search(st) else "skipped" if SKIPPED_RUN.search(st) else "ok"
            if kind == "ok" and not OK_RUN.search(st):
                other += 1
            recent = 0 <= (self.as_of - d).days < win
            if kind == "skipped":
                p["skipped"] += 1
                p["skipped_7d"] += recent
            else:
                p["runs"] += 1
                p["runs_7d"] += recent
                if kind == "error":
                    p["errors"] += 1
                    p["errors_7d"] += recent
                    p["last_error"] = max(p["last_error"] or d, d)
            if d <= self.as_of:
                p["last_run"] = max(p["last_run"] or d, d)
        rows = []
        for key, p in sorted(per.items(), key=lambda kv: kv[1]["automation"].lower()):
            p["failure_rate"] = round(p["errors"] / p["runs"], 4) if p["runs"] else None
            p["failure_rate_7d"] = round(p["errors_7d"] / p["runs_7d"], 4) if p["runs_7d"] else None
            rows.append(p)
            if p["errors_7d"]:
                a = by_name.get(key) or {}
                self.add(p["automation"], "automation", "automation_failure", "medium", 0,
                         a.get("owner") or a.get("modified_by"),
                         f"{p['errors_7d']} of {p['runs_7d']} runs failed in the last {win} days "
                         f"({p['failure_rate_7d']:.0%}); last error {p['last_error']}. Find the cause and give the "
                         "automation a fault path to one shared error handler", key="errors")
        idle_list = []
        if autos:
            if first is not None and (self.as_of - first).days >= idle:
                for a in autos:
                    if not user_active(a.get("active")):
                        continue
                    p = per.get(a["name"].strip().lower())
                    lr = p["last_run"] if p else None
                    if lr is None or (self.as_of - lr).days > idle:
                        idle_list.append(a["name"])
                        self.add(a["name"], "automation", "automation_failure", "low", 0,
                                 a.get("owner") or a.get("modified_by"),
                                 f"idle: switched on but no run in the last {idle} days "
                                 + (f"(last run {lr})" if lr else "(no run in the log)")
                                 + "; switch it off or write down why it stays on", key="idle")
            else:
                self.notes.append(f"Idle automations weren't checked: the run log starts "
                                  f"{first or 'on no readable date'}, less than {idle} days before the as-of date.")
        else:
            self.notes.append("No automation list, so idle automations (switched on, no runs) weren't checked.")
        if unread:
            self.notes.append(f"{unread} automation runs have no readable run date and were left out.")
        if other:
            self.notes.append(f"{other} automation runs have a status the audit doesn't recognise as success, error "
                              "or skipped; they were counted as runs without an error.")
        tot = {k: sum(p[k] for p in rows) for k in ("runs", "errors", "skipped", "runs_7d", "errors_7d", "skipped_7d")}
        self.automation_health = {
            "window_days": win, "idle_days": idle, "log_from": first, "log_to": last, **tot,
            "failure_rate": round(tot["errors"] / tot["runs"], 4) if tot["runs"] else None,
            "failure_rate_7d": round(tot["errors_7d"] / tot["runs_7d"], 4) if tot["runs_7d"] else None,
            "with_errors_7d": sum(1 for p in rows if p["errors_7d"]), "idle": idle_list, "automations": rows}

    def check_stage_requirements(self):
        """Stages with no required fields or exit criteria, requirements listed but not enforced, and stage values
        that are statuses or seller activities. Needs a stage-requirements file, or stage_governance for names."""
        reqs = [r for r in (self.d.get("stage_req") or []) if r.get("stage")]
        if not reqs and not self.g("stage_governance"):
            return
        stages = list(self.open_stages) or sorted({(o.get("stage") or "").strip() for o in self.open_opps} - {""})
        seen = {s.lower() for s in stages}
        for r in reqs:
            name = r["stage"].strip()
            if name.lower() not in seen and outcome({"stage": name}, self.stage_settings)[0] == "open":
                stages.append(name)
                seen.add(name.lower())
        if not stages:
            return self.skip("stage_requirements", "no open stages found")
        self.ran("stage_requirements", ["stage"])
        by = {r["stage"].strip().lower(): r for r in reqs}
        has_control = self.has("stage_req", "control")
        stats = {"stages": len(stages), "with_requirements": 0, "status_named": 0}
        for s in stages:
            low = s.lower()
            if reqs:
                r = by.get(low) or {}
                fields = [f.strip() for src in (r.get("required_fields"), (self.stage_settings.get(low) or {})
                                                .get("required_fields")) for f in re.split(r"[;,|]", src or "")
                          if f.strip()]
                exit_ = "" if self.blank_kind(r.get("exit_criteria")) else r.get("exit_criteria")
                if not fields and not exit_:
                    self.add(s, "stage", "stage_requirements", "medium", 0, "",
                             "no required fields or exit criteria" + ("" if r else " (not in the stage-requirements "
                             "file)") + "; write what the buyer has confirmed to leave it and the fields that prove it",
                             key="no_requirements")
                else:
                    stats["with_requirements"] += 1
                    ctl = (r.get("control") or "").strip()
                    if has_control and r and fields and not enforced(ctl):
                        self.add(s, "stage", "stage_requirements", "medium", 0, "",
                                 f"requires {', '.join(fields)} but the control is '{ctl or 'blank'}': listed, not "
                                 "enforced. Make it a hard block at stage exit, or a warning", key="unenforced")
            if STATUS_STAGE.search(s):
                stats["status_named"] += 1
                self.add(s, "stage", "stage_requirements", "medium", 0, "",
                         "named as a status, not buyer progress; keep working states (on hold, nurture, recycled) "
                         "in a status field with a reason, and the stage forward-only", key="status")
            elif MORE_ACTIVITY.search(s) and not SELLER_ACTIVITY.search(s):
                self.add(s, "stage", "stage_requirements", "low", 0, "",
                         "named for a seller activity; name it for what the buyer has confirmed", key="activity")
        self.stage_requirements = stats

    # ----- accuracy and usage -----
    def accuracy(self):
        trusted = self.d.get("trusted")
        if not trusted or not self.accounts:
            return None
        by_id = {t["account_id"]: t for t in trusted if t.get("account_id")}
        by_dom = {registrable(norm_domain(t.get("domain"))): t for t in trusted if norm_domain(t.get("domain"))}
        compared = passed = 0
        tol = self.cfg["accuracy_number_tolerance"]
        for a in self.accounts:
            t = by_id.get(a.get("id")) or by_dom.get(registrable(norm_domain(a.get("domain"))) if norm_domain(a.get("domain")) else None)
            if not t:
                continue
            ok, any_field = True, False
            for f in ("industry", "employees", "country"):
                mine = a["_raw"].get(f) or a.get(f)
                if not t.get(f) or not mine:
                    continue
                any_field = True
                x, y = num(mine), num(t[f])
                if x is not None and y is not None:
                    ok &= abs(x - y) <= tol * max(abs(y), 1)
                else:
                    ok &= str(mine).strip().lower() == str(t[f]).strip().lower()
            if any_field:
                compared += 1
                passed += ok
        return {"score": round(passed / compared, 3), "records": compared, "passed": passed} if compared else None

    def usage(self):
        rows = [r for r in getattr(self, "field_rows", []) if r["_used"] not in (None, "")]
        if not rows:
            return None
        used = sum(1 for r in rows if (num(r["_used"]) or 0) > 0 or truthy(r["_used"]))
        return {"score": round(used / len(rows), 3), "records": len(rows), "passed": used}

    def check_placeholder_dates(self, kind, rows, cols):
        """Dates that read cleanly but stand in for a missing one (1900-01-01, 9999-12-31): every age, staleness
        and close-date figure built on them is wrong, and an open deal closing in 9999 never looks overdue."""
        self.ran("placeholder_date", [kind])
        listed = {str(d)[:10] for d in self.cfg.get("placeholder_dates") or []}
        lo, hi = (list(self.cfg.get("placeholder_date_years") or [1901, 2098]) + [None, None])[:2]
        for r in rows:
            for col in cols:
                v = r.get(col)
                if isinstance(v, Unread) or not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                    continue
                year = int(v[:4])
                if v in listed or (lo and year < lo) or (hi and year > hi):
                    amount = self.amt(r) if kind == "opportunity" else 0
                    self.add(r.get("id"), kind, "placeholder_date", "medium", amount, r.get("owner"),
                             f"{col} is {v}, a placeholder for a missing date: figures that use it are wrong "
                             f"until the real date is entered", key=col)

    def check_dates(self):
        any_dates = False
        self.date_notes = []
        if self.has("opportunity", "amount"):
            any_dates = True
            self.ran("unreadable_value", ["opportunity"])
            bad = [o for o in self.opps if o["_amount_bad"]]
            for o in bad:
                why = ("is ambiguous: the file mixes decimal formats" if o["_amount_bad"] == "ambiguous" and
                       self.amount_style == "mixed" else "could be read two ways under the file's decimal format"
                       if o["_amount_bad"] == "ambiguous" else "can't be read as a number")
                self.add(o.get("id"), "opportunity", "unreadable_value", "medium", 0, o.get("owner"),
                         f"amount '{o['amount']}' {why} (a format problem, not a missing value)", key="amount")
            if bad:
                self.notes.append(f"{len(bad)} amounts couldn't be read safely as numbers, so they carry no "
                                  "pipeline weight.")
        for kind, rows in (("opportunity", self.opps), ("account", self.accounts), ("contact", self.contacts)):
            stats = self.date_stats.get(kind) or {}
            if not stats:
                continue
            if kind != "account":   # an account's only date is its created date, which no figure here uses
                self.check_placeholder_dates(kind, rows, [c for c in stats if not c.startswith("_")])
            any_dates = True
            self.ran("unreadable_value", [kind])
            for r in rows:
                for col, v in r.get("_unreadable_values", []):
                    amount = self.amt(r) if kind == "opportunity" else 0
                    self.add(r.get("id"), kind, "unreadable_value", "medium", amount, r.get("owner"),
                             f"{col} '{v}' can't be read as a date (a format problem, not a missing value)", key=col)
            f = stats.get("_file")
            if f and f["mixed"]:
                way = {"dmy": "were read day-first", "mdy": "were read month-first"}.get(f["order"], "were left unread")
                self.add(f"{kind}.dates", "field", "unreadable_value", "medium", 0, "",
                         f"the {kind} export mixes day-first and month-first dates; dates like 03/04 are ambiguous "
                         f"and {way}")
                self.date_notes.append(f"The {kind} export mixes day-first and month-first dates. " + f["check"]["note"]
                                       + (" No numeric date of this export was used, so what rests on them is not assessed."
                                          if f["check"]["withhold"] and f["check"]["basis"] == "undecided" else ""))
            elif f and f["check"]["note"] and (f["check"]["dates_affected"] or f["check"]["withhold"]):
                self.date_notes.append(f"The {kind} export's dates: " + f["check"]["note"])
            for col, s in sorted(stats.items()):
                if col == "_file":
                    continue
                if s["failed"]:
                    self.notes.append(f"{kind} {col}: {s['failed']} of {s['parsed'] + s['failed']} values couldn't be "
                                      "read as dates.")
        self.notes[:0] = self.date_notes       # the first thing to settle
        if not any_dates:
            self.skip("unreadable_value", "no date or amount columns found")

    # ----- run -----
    def run(self):
        self.check_dates()
        self.check_duplicate_ids()
        self.check_duplicate_accounts()
        self.check_duplicate_contacts()
        self.check_duplicate_deals()
        self.check_required()
        self.check_won_required()
        self.check_loss_reasons()
        self.check_timeliness()
        self.check_contact_roles()
        self.motion = self.detect_motion()
        self.check_orphans()
        self.check_object_required()
        self.check_contact_hygiene()
        self.check_hierarchy()
        self.check_picklists()
        self.check_stage_design()
        self.check_fields()
        self.check_field_governance()
        self.check_automations()
        self.check_stage_requirements()
        n_dup = sum(len(v) for v in self.dup_ids.values())
        if n_dup:
            self.notes.append(f"{n_dup} record IDs appear more than once, so those records were left out of duplicate "
                              "matching and merge proposals: a merge or rollback by ID would be ambiguous. Fix the "
                              "IDs and re-run.")
        if self.assumed_open:
            n = sum(self.assumed_open.values())
            self.notes.append(f"{n} deals had no won or lost signal (stage settings, closed flag, status or stage "
                              "name), so they were treated as open. Their stages: "
                              + ", ".join(sorted(self.assumed_open)[:10]) + ".")
        for c in CHECKS:
            if c in self.assessed:
                self.not_assessed.pop(c, None)
            elif c not in self.not_assessed and c not in GOVERNANCE_CHECKS:
                self.not_assessed[c] = "input missing"
        self.fingerprint_all()
        return self

    def fingerprint_all(self):
        """A stable ID per finding: the check plus its records. A duplicate group's rows and its merge proposal
        share one. Where one record can fail a check in several ways (two blank required fields, a picklist
        problem in two columns), a short fixed key (the field, or the kind of problem) keeps them apart."""
        for g in self.merges:
            g["fingerprint"] = fingerprint(GROUP_CHECK[g["object"]], g["object"],
                                           [g["survivor"]["id"]] + [m["id"] for m in g["merge"]])
        for i in self.issues:
            i["fingerprint"] = fingerprint(i["check"], i["object"], i["_members"] or [i["record_id"]], i["_key"])


def canonical(kind, name):
    """The audit's name for a column: 'Website' on accounts is 'domain', 'OwnerId' is 'owner'."""
    n = norm_header(name)
    if n in ALIASES[kind]:
        return n
    for canon, names in ALIASES[kind].items():
        if n in names:
            return canon
    return n


def obj_of(v):
    s = (v or "").strip().lower()
    if s.startswith(("opp", "deal")):
        return "opportunity"
    if s.startswith(("acc", "comp", "org")):
        return "account"
    if s.startswith(("con", "lead", "person")):
        return "contact"
    return s


def find_column(rows, name, label=None):
    if not rows:
        return None
    raw = rows[0]["_raw"]
    for cand in (name, label):
        if not cand:
            continue
        n = norm_header(cand)
        for k in (n, re.sub(r"_c$", "", n)):
            if k in raw:
                return k
    return None


# ---------- scoring ----------

def score(audit):
    """Per-dimension and overall share of records passing, plus a pipeline-weighted score."""
    objs = {"opportunity": audit.opps, "account": audit.accounts, "contact": audit.contacts}
    bad = defaultdict(set)    # dimension -> {(object, id)}
    for i in audit.issues:
        if i["object"] in objs and CHECKS[i["check"]][1]:
            bad[CHECKS[i["check"]][1]].add((i["object"], i["record_id"]))
    # each dimension counts only the records its assessed checks examined: most deal checks look at
    # open deals only, so closed deals don't inflate those scores
    covered = defaultdict(set)    # dimension -> {(object, id)}
    for c, objects in audit.assessed.items():
        dim = CHECKS[c][1]
        if not dim:
            continue
        for o in objects:
            if o not in objs:
                continue
            rows = audit.open_opps if o == "opportunity" and c in OPEN_ONLY else objs[o]
            if o in audit.scope.get(c, {}):
                rows = audit.scope[c][o]
            if o == "opportunity" and c == "required_field_blank" and audit.won_checked:
                rows = rows + [x for x in audit.opps if x["_outcome"] == "won"]
            covered[dim].update((o, r.get("id")) for r in rows)
    dims = {}
    for d in DIMENSIONS:
        if not covered[d]:
            dims[d] = {"score": None, "records": 0, "status": "not assessed"}
            continue
        recs = sorted(covered[d], key=str)
        fails = sum(1 for k in recs if k in bad[d])
        dims[d] = {"score": round(1 - fails / len(recs), 3), "records": len(recs),
                   "failing": fails, "checks": sorted(c for c in audit.assessed if CHECKS[c][1] == d)}
    recs = sorted(set().union(*covered.values()), key=str) if covered else []
    any_bad = set().union(*bad.values()) if bad else set()
    clean = sum(1 for k in recs if k not in any_bad)
    total_open = sum(audit.amt(o) for o in audit.open_opps)
    clean_open = sum(audit.amt(o) for o in audit.open_opps if ("opportunity", o.get("id")) not in any_bad)
    # how much of the audit ran: record-level checks run per object, out of those that apply to it
    cfg = audit.cfg
    run_share, ran_n, all_n = {}, 0, 0
    for o, checks in OBJECT_CHECKS.items():
        if not objs[o]:
            continue
        ran = sorted(c for c in checks if o in audit.assessed.get(c, ()))
        run_share[o] = {"ran": len(ran), "of": len(checks), "share": round(len(ran) / len(checks), 3),
                        "not_run": sorted(set(checks) - set(ran))}
        ran_n += len(ran)
        all_n += len(checks)
    share = ran_n / all_n if all_n else 0.0
    indicative = share < cfg["indicative_checks_share"] or len(recs) < cfg["indicative_min_records"]
    for d in dims.values():
        if d.get("records"):
            d["indicative"] = indicative or d["records"] < cfg["indicative_min_records"]
    return {"dimensions": dims, "checks_run": run_share,
            "overall": {"score": round(clean / len(recs), 3) if recs else None, "records": len(recs), "clean": clean,
                        "checks_run_share": round(share, 3), "indicative": indicative},
            "pipeline_weighted": {"score": round(clean_open / total_open, 3) if total_open else None,
                                  "open_pipeline": round(total_open, 2), "clean_open_pipeline": round(clean_open, 2)},
            "accuracy": audit.accuracy(), "usage": audit.usage()}


# ---------- fix plan and recommendations ----------

def duplicate_rates(audit):
    """Surplus duplicate rate per object: records in a duplicate group minus one survivor per group, over all
    records of that object (RevOps wiki, metrics/duplicate-record-rate.md). The same rate among records created
    in the last duplicate_new_days days shows whether matching on entry works."""
    out = {}
    window = audit.cfg["duplicate_new_days"]
    for kind, rows in (("account", audit.accounts), ("contact", audit.contacts), ("opportunity", audit.opps)):
        if not rows:
            continue
        groups = [g for g in audit.merges if g["object"] == kind]
        surplus = [x for g in groups for x in g["merge"]]
        r = {"records": len(rows), "groups": len(groups), "surplus": len(surplus),
             "rate": round(len(surplus) / len(rows), 4), "new_records": None, "new_surplus": None, "new_rate": None,
             "new_window_days": window}
        if audit.has(kind, "created_date"):
            def new(x):
                d = date(x.get("created_date"))
                return d is not None and 0 <= (audit.as_of - d).days <= window
            nr = sum(1 for x in rows if new(x))
            ns = sum(1 for x in surplus if new(x))
            r.update(new_records=nr, new_surplus=ns, new_rate=round(ns / nr, 4) if nr else None)
        out[kind] = r
    return out


def stage_completeness(audit):
    """Per open stage: deals with every field required at that stage filled (no blank or placeholder required
    field, next step or amount), over open deals in the stage (RevOps wiki, metrics/stage-field-completeness.md)."""
    gaps = {i["record_id"] for i in audit.issues
            if i["object"] == "opportunity" and i["check"] in ("required_field_blank", "no_next_step", "zero_amount")}
    counts = defaultdict(lambda: [0, 0])
    for o in audit.open_opps:
        st = (o.get("stage") or "").strip()
        if st:
            counts[st][0] += 1
            counts[st][1] += o.get("id") not in gaps
    order = {s.lower(): i for i, s in enumerate(audit.open_stages)}
    return [{"stage": st, "order": audit.rank.get(st.lower()), "deals": n, "complete": ok,
             "share": round(ok / n, 4)}
            for st, (n, ok) in sorted(counts.items(), key=lambda kv: (order.get(kv[0].lower(), 1e9), kv[0]))]


def target_for(n):
    return 0 if n < 10 else int(math.ceil(n * 0.1 / 5.0) * 5)


def fix_plan(audit):
    by = defaultdict(list)
    for i in audit.issues:
        by[i["check"]].append(i)
    opp_by_id = {o.get("id"): o for o in audit.opps}
    rows = []
    for c, items in by.items():
        label, _dim, effort, owner = CHECKS[c]
        seen, amount, weighted = set(), 0.0, 0.0
        for i in items:
            key = (i["object"], i["record_id"])
            if key in seen:
                continue
            seen.add(key)
            a = i["amount_at_risk"] or 0.0
            if i["object"] == "opportunity" and i["record_id"] in opp_by_id:
                w = audit.stage_weight(opp_by_id[i["record_id"]])
            elif i["object"] == "account":
                w = audit.acc_weighted.get(i["record_id"], 0.0)
            else:
                w = 0.0
            amount += a
            weighted += a * w
        n = len(seen)
        rows.append({"check": c, "fix": fix_text(audit, c), "records": n, "open_amount": round(amount, 2),
                     "stage_weight": round(weighted / amount, 2) if amount else 0.0, "effort": effort,
                     "priority": round(weighted / EFFORT_N[effort], 2), "owner": owner,
                     "success_measure": f"{label.lower()}: {n} → {'0' if target_for(n) == 0 else 'under ' + str(target_for(n))}",
                     "_worst": min(SEV_RANK[i["severity"]] for i in items)})
    rows.sort(key=lambda r: (-r["priority"], r["_worst"], -r["records"], r["check"]))
    for k, r in enumerate(rows, 1):
        r["rank"] = k
    return rows


FIX_TEXT = {
    "duplicate_account": "Review the account merge proposals, largest open pipeline first, and merge in the CRM",
    "duplicate_contact": "Merge contacts that share an email address (see merge_proposals.csv)",
    "duplicate_id": "Find why the export repeats record IDs (join to a child object?) and re-export",
    "required_field_blank": "Fill the fields your stages require; then enforce them at stage entry",
    "no_next_step": "Add a next step and date to every open deal {next_from}",
    "zero_amount": "Put an amount on every open deal {amount_from}, or move it back a stage",
    "past_close_date": "Update the close date or close the deal, for every open deal with a past date",
    "stale_deal": "Managers review stale deals with each rep: re-engage, re-date or close",
    "repeat_pushes": "Review deals pushed {push_flag}+ times in the forecast call; close or re-qualify them",
    "picklist_sprawl": "Map variant values to the allowed list and restrict the picklists",
    "single_threaded": "Bring late-stage deals to {min_contact_roles}+ contacts, ideally including the economic buyer",
    "orphan": "Reassign records owned by inactive users; link deals and contacts to their real accounts (never a catch-all account)",
    "account_hierarchy": "Fix parent links and link related accounts under one parent{child_owner_fix}",
    "stage_design": "Merge or retire rarely used stages and rename activity-named stages for buyer outcomes",
    "unused_field": "Retire unused fields: hide from layouts, mark deprecated, stop writes, wait, then delete",
    "duplicate_deal": "Check each likely duplicate deal with its owner; close the copy and move its contacts and activity",
    "lost_without_reason": "Make the loss reason a required picklist when a deal is closed lost, and fill the gaps",
    "invalid_email": "Correct or remove malformed contact emails, then validate the email field on entry",
    "role_mailbox": "Replace role mailboxes with named people, or mark them as non-person records",
    "junk_record": "Delete test and junk contacts after checking they have no deals or activity",
    "email_domain_mismatch": "Check contacts whose email domain differs from their account's: moved jobs or wrong account",
    "bounced_email": "Find current addresses for hard-bounced contacts, or archive them",
    "inactive_contact": "Review the archive list of contacts with no activity in a year, then archive (see archive_proposals.csv)",
    "field_ownership": "Name one owner and a source system for every field, important fields first",
    "unreadable_value": "Fix dates and amounts that can't be read, then restrict the fields to one format",
    "placeholder_date": "Enter the real dates where a placeholder (1900-01-01, 9999-12-31) stands in, and stop the import or default that writes it",
    "undocumented_field": "Write a data dictionary entry (meaning, allowed values, owner, users) for each field, key fields first",
    "duplicate_meaning_field": "Keep one field per meaning: map the copy's values into it, then hide and retire the copy",
    "catch_all_picklist": "Replace catch-all picklist values (Other, Misc) with specific ones, or require a reason when picked",
    "untested_automation_change": "Put every automation change through one path: ticket, sandbox test, owner sign-off, release",
    "automation_departed_owner": "Name a current owner for each automation owned or last changed by someone who has left",
    "automation_failure": "Fix failing automations (fault path to one error handler) and switch off or document idle ones",
    "stage_requirements": "Write exit criteria and required fields for each stage, enforce them, and move statuses out of stage",
}


def fix_text(audit, check):
    if check == "duplicate_account":
        groups = [m for m in audit.merges if m["object"] == "account"]
        review = sum(1 for m in groups if m.get("verdict") == "review")
        if groups and review == len(groups):
            return ("Check the account groups marked review, don't merge in merge_proposals.csv; merge only those "
                    "that are one company")
        if review:
            return FIX_TEXT[check] + "; leave the groups marked review, don't merge until checked"
    if check == "unused_field":
        return FIX_TEXT[check].replace("unused fields:", f"{fields_to_retire(audit)}:", 1)
    return FIX_TEXT[check].format(**text_vars(audit))


def fields_to_retire(audit, cap=10):
    """The unused and underused fields by name; a long list is cut and points to issues.csv."""
    names = sorted({str(i["record_id"]) for i in audit.issues if i["check"] == "unused_field"})
    more = len(names) - cap
    return ", ".join(names[:cap]) + (f" and {more} more (all in issues.csv)" if more > 0 else "")


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def text_vars(audit):
    """Numbers and stage names for report text, from the config and stage setup, never hard-coded."""
    cfg = audit.cfg
    return {"push_flag": cfg["push_flag"], "min_contact_roles": cfg["min_contact_roles"],
            "placeholder_pct": f"{cfg['placeholder_share']:.0%}", "underused_pct": f"{cfg['underused_fill']:.0%}",
            "window_days": cfg["stage_window_days"],
            "next_from": audit.required_label("next_step", {}) or "where your process requires one",
            "amount_from": audit.required_label("amount", {}) or "where your process requires one",
            "child_owner_fix": ("; align child owners with the parent's owner (you said children follow "
                                "the parent)" if cfg.get("child_owner_follows_parent") else "")}


def stale_why(audit):
    """What makes the stale deals stale, from the reasons this run found: no activity, time in stage, the deal's age."""
    text = [i["detail"] for i in audit.issues if i["check"] == "stale_deal"]
    found = [words for words, test in (("show no recent activity", "no activity"),
                                       ("have sat far longer than usual in their stage", "days in stage"),
                                       ("have been open far longer than won deals took to close", "median won cycle"))
             if any(test in t for t in text)]
    return " or ".join(filter(None, [", ".join(found[:-1]), *found[-1:]]))


def recommendations(audit, plan, sc):
    cnt = {r["check"]: r for r in plan}
    tv = text_vars(audit)
    out = []

    def rec(check, when, what, why, measure, owner, effort, decision=False):
        if check in cnt:
            out.append({"check": check, "when": when, "what": what, "why": why, "measure": measure, "owner": owner,
                        "effort": effort, "decision": decision, "_p": cnt[check]["priority"]})

    def n(c):
        return cnt[c]["records"] if c in cnt else 0

    def amt(c):
        return money(cnt[c]["open_amount"] if c in cnt else 0)

    rec("past_close_date", "this week", f"Reps update or close the {n('past_close_date')} open deals with a past close date",
        f"they carry {amt('past_close_date')} of open pipeline that the forecast still counts",
        "open deals with a past close date, checked every Monday", "sales managers", "S")
    inactive = len({(i["object"], i["record_id"]) for i in audit.issues if i["check"] == "orphan" and "inactive" in i["detail"]})
    if inactive:
        rec("orphan", "this week", f"Reassign the {plural(inactive, 'record')} owned by inactive users",
            "nobody is working them, and open deals among them go unforecast", "records owned by inactive users: 0",
            "sales managers and RevOps", "S")
    acc_groups = [m for m in audit.merges if m["object"] == "account"]
    to_merge = [m for m in acc_groups if m.get("verdict") != "review"]
    to_review = len(acc_groups) - len(to_merge)
    if to_merge:
        with_pipe = sum(1 for m in acc_groups if m["open_pipeline"])
        holds = sum(1 for m in to_merge if m["open_pipeline"])
        split = "which splits activity and double-counts accounts"
        why = f"{plural(with_pipe, 'duplicate group')} {'holds' if with_pipe == 1 else 'hold'} open pipeline" + (
            f" ({holds} to merge, {with_pipe - holds} marked review)" if with_pipe > holds else "") + f", {split}"
        if not with_pipe:
            why = f"the CRM holds more than one record for {len(acc_groups)} of its companies, {split}"
        rec("duplicate_account", "this week", f"Review and apply the {plural(len(to_merge), 'account merge proposal')}, "
            "largest pipeline first" + (f"; leave the {to_review} marked review, don't merge until checked"
                                        if to_review else ""),
            why,
            f"duplicate account groups: {len(acc_groups)} → {target_for(len(acc_groups))}", "RevOps", "M")
    elif to_review:
        rec("duplicate_account", "this week", f"Review the {plural(to_review, 'account group')} marked review, "
            "don't merge, before any merge", "their records match on domain or name but disagree on customer "
            "status, type or size, so they may be different companies (a subsidiary, or a customer and a prospect)",
            f"groups marked review, don't merge: {to_review} → 0 (merged, or kept apart in decisions.csv)", "RevOps", "M")
    rec("no_next_step", "this quarter", f"Enforce a next step and next-step date {tv['next_from']}",
        f"{n('no_next_step')} open deals {tv['next_from']} have neither",
        f"share of open deals {tv['next_from']} with a dated next step",
        "RevOps", "S", True)
    rec("stale_deal", "this quarter", f"Schedule a weekly stale-deal sweep: auto-close early-stage deals inactive for "
        f"{audit.cfg['auto_close_days']} days, with a manager override, and warn on later stages first",
        f"{n('stale_deal')} open deals ({amt('stale_deal')}) {stale_why(audit)}",
        "stale open deals and their share of pipeline", "RevOps", "M", True)
    rec("repeat_pushes", "this quarter", f"Add a push counter that increments on each close-date push; review {tv['push_flag']}+ in the forecast call",
        f"{n('repeat_pushes')} deals have been pushed {audit.cfg['push_flag']} or more times",
        f"deals pushed {tv['push_flag']}+ times", "RevOps", "S")
    rec("zero_amount", "this quarter", f"Enforce a non-zero amount {tv['amount_from']}",
        f"{n('zero_amount')} open deals {tv['amount_from']} have no amount, so coverage is understated",
        f"open deals {tv['amount_from']} with no amount: 0", "RevOps", "S", True)
    rec("single_threaded", "this quarter", f"Require {tv['min_contact_roles']} contact roles before a deal enters a late stage",
        f"{n('single_threaded')} late-stage deals ({amt('single_threaded')}) rely on one contact or none",
        f"late-stage deals with {tv['min_contact_roles']}+ contacts", "sales leader", "M", True)
    stage_items = [i for i in audit.issues if i["check"] == "stage_design"]
    if stage_items:
        rec("stage_design", "this quarter", "Redesign stages: merge or retire rarely used ones and name each for a buyer outcome",
            "; ".join(sorted({i['record_id'] + ': ' + i['detail'].split(';')[0] for i in stage_items}))[:300],
            f"open stages at {audit.cfg['max_open_stages']} or fewer, each with written exit criteria",
            "RevOps and sales leader", "L", True)
    rec("picklist_sprawl", "this quarter", "Clean and restrict the picklists with variant or placeholder values",
        f"{n('picklist_sprawl')} records or fields use values outside the list, case variants or too many "
        "Other/Unknown values", f"values outside the allowed lists: 0; placeholder share under {tv['placeholder_pct']}", "CRM admin", "M")
    unused = sum(1 for i in audit.issues if i["check"] == "unused_field")
    if unused:
        rec("unused_field", "this quarter", "Retire or repurpose " + ("1 unused or underused field" if unused == 1 else
                                                             f"{unused} unused and underused fields") +
            f": {fields_to_retire(audit)}",
            "fields nobody fills clutter layouts and confuse reports",
            f"fields under {tv['underused_pct']} filled (excluding new fields)",
            "CRM admin", "M", True)
    rec("field_ownership", "this quarter", "Name an owner and source system for every important field",
        f"{n('field_ownership')} fields have no owner or source system", "important fields with a named owner: all",
        "RevOps lead", "S")
    if audit.cfg.get("child_owner_follows_parent"):
        rec("account_hierarchy", "this quarter", "Fix parent links and align child account owners",
            f"{n('account_hierarchy')} accounts have a broken parent link, a different owner from their parent, or "
            "a matching domain with no parent", "hierarchy issues: 0", "RevOps", "M", True)
    else:
        rec("account_hierarchy", "this quarter", "Fix parent links and link related accounts under one parent",
            f"{n('account_hierarchy')} accounts have a broken parent link, a matching domain with no parent, or "
            "too many records parked under them", "hierarchy issues: 0", "RevOps", "M", True)
    rec("duplicate_deal", "this quarter", f"Check the {n('duplicate_deal')} likely duplicate deals with their owners",
        f"they hold {amt('duplicate_deal')} of open pipeline that may be counted twice",
        "likely duplicate deals: 0", "sales managers", "S")
    ls = audit.loss_reason_stats
    if ls and ls["share"] > audit.cfg["loss_reason_share"]:
        rec("lost_without_reason", "this quarter", "Require a loss reason from a fixed list when a deal is closed lost",
            f"{ls['without_reason']} of {ls['lost']} closed-lost deals ({ls['share']:.0%}) have none or a placeholder, "
            f"above the {audit.cfg['loss_reason_share']:.0%} line; win/loss analysis and ICP scoring depend on them",
            "share of closed-lost deals with a real loss reason", "RevOps", "S", True)
    hyg = [c for c in ("invalid_email", "role_mailbox", "junk_record", "bounced_email", "email_domain_mismatch")
           if c in cnt]
    if hyg:
        rec(hyg[0], "this quarter", "Clean contact records: fix malformed and bounced emails, replace role mailboxes, "
            "delete test records, check contacts whose email domain differs from their account's",
            ", ".join(f"{n(c)} {CHECKS[c][0].lower()}" for c in hyg),
            "contact hygiene issues: 0", "RevOps", "S")
    rec("inactive_contact", "this quarter", f"Archive the {n('inactive_contact')} contacts with no activity in "
        f"{audit.cfg['inactive_contact_days']}+ days, after a review of archive_proposals.csv",
        "they clutter lists and campaigns and no one is working them", "contacts with no activity in a year",
        "RevOps", "S", True)
    rec("duplicate_contact", "this quarter", "Turn on a duplicate rule that matches contacts on exact email",
        f"{n('duplicate_contact')} contacts share an email with another contact", "contacts sharing an email: 0",
        "CRM admin", "S")
    rec("untested_automation_change", "this quarter", "Route every automation and validation-rule change through a "
        "ticket, a sandbox test and the business owner's sign-off",
        f"{n('untested_automation_change')} automations changed in the last {audit.g('automation_change_days')} days "
        "with no change record or test", "changes with a change record and a test: all", "RevOps", "M", True)
    rec("automation_failure", "this week" if any(i["check"] == "automation_failure" and i["_key"] == "errors"
                                                  for i in audit.issues) else "this quarter",
        "Fix the failing automations and review the idle ones",
        f"{n('automation_failure')} automations failed in the last {audit.g('automation_error_days')} days or ran "
        f"nothing in {audit.g('automation_idle_days')}", "automations with errors in the last week: 0", "RevOps", "M")
    rec("automation_departed_owner", "this quarter", "Name a current owner for every automation",
        f"{n('automation_departed_owner')} automations are owned or last changed by someone who has left or isn't "
        "listed", "automations with a current owner: all", "RevOps", "S")
    rec("stage_requirements", "this quarter", "Write exit criteria and required fields for every stage and enforce "
        "them; move statuses such as on hold out of the stage field",
        f"{n('stage_requirements')} stage findings: no requirements, requirements not enforced, or stage values "
        "that are statuses or seller activities", "stages with written, enforced exit criteria: all",
        "RevOps and sales leader", "L", True)
    rec("undocumented_field", "this quarter", "Write a data dictionary entry for every field used in reports or "
        "automations, key fields first", f"{n('undocumented_field')} fields have no description",
        "fields with a description: all key fields", "RevOps lead", "M")
    rec("duplicate_meaning_field", "this quarter", "Keep one field per meaning and retire the copies",
        f"{n('duplicate_meaning_field')} fields repeat another field's meaning, so reports built on them disagree",
        "fields that repeat another's meaning: 0", "CRM admin", "M", True)
    rec("catch_all_picklist", "this quarter", "Replace catch-all picklist values with specific ones",
        f"{n('catch_all_picklist')} picklists offer a value such as Other that answers nothing",
        "picklists offering a catch-all value: 0", "CRM admin", "S")
    # at most 3 "this week"; the rest move to this quarter
    out.sort(key=lambda r: (r["when"] != "this week", -r["_p"]))
    k = 0
    for r in out:
        if r["when"] == "this week":
            k += 1
            if k > 3:
                r["when"] = "this quarter"
    for r in out:
        r.pop("_p")
    if audit.not_assessed:
        out.append({"check": "", "when": "this quarter", "what": "Re-run with the missing exports or columns",
                    "why": f"{len(audit.not_assessed)} checks were not assessed: "
                    + ", ".join(CHECKS[c][0].lower() for c in sorted(audit.not_assessed)),
                    "measure": "checks assessed", "owner": "RevOps", "effort": "S", "decision": False})
    return out


# ---------- outputs ----------

def write_csv(path, rows, fields, safe=True):
    """Masked by column and formula-safe. safe=False writes the rows as they are: the rollback file is masked
    field by field when it is built and must keep every other original value exactly."""
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: cell_safe(mask_value(k, r.get(k, ""))) if safe else r.get(k, "") for k in fields})


def merge_files(audit):
    proposals, rollback = [], []
    opp_by_acc = defaultdict(list)
    for o in audit.opps:
        opp_by_acc[o.get("account_id")].append(o)
    con_by_acc = defaultdict(list)
    for c in audit.contacts:
        con_by_acc[c.get("account_id")].append(c)
    roles_by_con, roles_by_opp = defaultdict(list), defaultdict(list)
    for r in audit.d.get("role") or []:
        roles_by_con[r.get("contact_id")].append(r)
        roles_by_opp[r.get("opportunity_id")].append(r)
    for g in audit.merges:
        s = g["survivor"]
        moves = []
        if g["object"] == "account":
            for m in g["merge"]:
                moves += [("opportunity", o.get("id"), raw_header(o, "opportunity", "account_id"), m["id"], "")
                          for o in opp_by_acc[m["id"]]]
                moves += [("contact", c.get("id"), raw_header(c, "contact", "account_id"), m["id"], "")
                          for c in con_by_acc[m["id"]]]
                moves += [("account", a.get("id"), raw_header(a, "account", "parent_id"), m["id"], "")
                          for a in audit.accounts if a.get("parent_id") == m["id"]]
        elif g["object"] == "opportunity":
            for m in g["merge"]:
                moves += [("contact_role", r.get("contact_id"), raw_header(r, "role", "opportunity_id"), m["id"],
                           role_key(r, "opportunity_id")) for r in roles_by_opp[m["id"]]]
        else:
            for m in g["merge"]:
                moves += [("contact_role", r.get("opportunity_id"), raw_header(r, "role", "contact_id"), m["id"],
                           role_key(r, "contact_id")) for r in roles_by_con[m["id"]]]
        keep = never_lose(audit.cfg, [s] + g["merge"])
        review = g.get("verdict") == "review"
        evidence, confidence = merge_evidence(audit, g)
        proposals.append({"group_id": g["group_id"], "object": g["object"], "survivor_id": s["id"],
                          "verdict": g.get("verdict", "merge"), "conflicts": "; ".join(g.get("conflicts", [])),
                          "keep_fields": keep,
                          "survivor_name": s.get("name", "") if g["object"] != "contact" else "",
                          "merge_ids": "; ".join(m["id"] for m in g["merge"]), "reason": g["reason"],
                          "open_pipeline": round(g["open_pipeline"], 2), "linked_records_to_move": len(moves),
                          "status": ("review, don't merge: records disagree on " + "; ".join(g["conflicts"])
                                     if review else "proposal: review before applying"),
                          "fingerprint": g["fingerprint"], "match_evidence": evidence, "confidence": confidence})
        for role, rec in [("survivor", s)] + [("merged", m) for m in g["merge"]]:
            for field, value in sorted(rec["_raw"].items()):
                rollback.append({"group_id": g["group_id"], "object": g["object"], "record_id": rec["id"],
                                 "role": role, "field": export_header(g["object"], field),
                                 "original_value": mask_value(field, value),
                                 "masked": "yes" if mask_value(field, value) != value else ""})
        for obj, rid, field, value, key in moves:
            kind = "role" if obj == "contact_role" else obj
            rollback.append({"group_id": g["group_id"], "object": obj, "record_id": rid, "role": "linked",
                             "field": export_header(kind, field), "original_value": mask_value(field, value),
                             "linked_key": key, "masked": "yes" if mask_value(field, value) != value else ""})
    return proposals, rollback


GROUP_CHECK = {"account": "duplicate_account", "contact": "duplicate_contact", "opportunity": "duplicate_deal"}
VERDICTS = ("keep_apart", "accepted_exception", "fixed")


def fingerprint(check, obj, ids, key=""):
    """'f' and 11 hex characters from the check, the object, the sorted record IDs and a short fixed key, if any.
    The leading letter stops a spreadsheet reading it as a number (0123 or 1e5)."""
    text = "|".join([check, obj, "\x1f".join(sorted(str(i or "") for i in ids)), key])
    return "f" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:11]


def read_decisions(path):
    """fingerprint, verdict (keep_apart | accepted_exception | fixed), reason, date: earlier review decisions."""
    rows = read_csv_rows(path)
    if rows and "fingerprint" not in rows[0]:
        raise InputError(f"{os.path.basename(path)} needs a fingerprint column (template: templates/decisions.csv)")
    out = {}
    for r in rows:
        fp, verdict = r.get("fingerprint", ""), r.get("verdict", "").lower()
        if not fp:
            continue
        if verdict not in VERDICTS:
            raise InputError(f"{os.path.basename(path)}: verdict '{r.get('verdict', '')}' for {fp} must be one of "
                             + ", ".join(VERDICTS))
        out[fp] = {"verdict": verdict, "reason": r.get("reason", ""), "date": r.get("date", "")}
    return out


def apply_decisions(audit, decisions):
    """Keep-apart and accepted findings move to "Reviewed earlier" and stop counting. A finding marked fixed
    that is still found stays counted and is listed as back. New members mean a new fingerprint: it shows again."""
    found = {i["fingerprint"] for i in audit.issues} | {g["fingerprint"] for g in audit.merges}
    hide = {fp for fp, d in decisions.items() if d["verdict"] != "fixed"}
    audit.reviewed = [{**i, **decisions[i["fingerprint"]]} for i in audit.issues if i["fingerprint"] in hide]
    audit.reviewed_groups = [{**g, **decisions[g["fingerprint"]]} for g in audit.merges if g["fingerprint"] in hide]
    audit.issues = [i for i in audit.issues if i["fingerprint"] not in hide]
    kept = {i["record_id"] for i in audit.reviewed if i["check"] == "inactive_contact"}
    audit.archive = [r for r in audit.archive if r["contact_id"] not in kept]
    audit.merges = [g for g in audit.merges if g["fingerprint"] not in hide]
    audit.reopened = [{**i, **decisions[i["fingerprint"]]} for i in audit.issues
                      if decisions.get(i["fingerprint"], {}).get("verdict") == "fixed"]
    audit.not_found = sorted(fp for fp in decisions if fp not in found)


NICKNAMES = [{"william", "bill", "billy", "will", "liam"}, {"robert", "bob", "bobby", "rob", "robbie"},
             {"elizabeth", "liz", "beth", "betty", "eliza", "lizzie"}, {"richard", "rick", "rich", "dick"},
             {"james", "jim", "jimmy", "jamie"}, {"john", "jack", "johnny"}, {"margaret", "maggie", "peggy", "meg"},
             {"katherine", "catherine", "kathryn", "kate", "kathy", "katie", "cathy"}, {"michael", "mike", "mick"},
             {"thomas", "tom", "tommy"}, {"joseph", "joe", "joey"}, {"charles", "chuck", "charlie"},
             {"christopher", "chris"}, {"daniel", "dan", "danny"}, {"edward", "ed", "eddie", "ted"},
             {"jennifer", "jen", "jenny"}, {"patricia", "pat", "patty", "trish"}, {"susan", "sue", "susie"},
             {"anthony", "tony"}, {"steven", "stephen", "steve"}, {"alexander", "alex"}, {"andrew", "andy", "drew"},
             {"benjamin", "ben"}, {"matthew", "matt"}, {"nicholas", "nick"}, {"samuel", "sam"}, {"timothy", "tim"},
             {"deborah", "debbie", "deb"}, {"rebecca", "becky"}, {"david", "dave"}, {"jonathan", "jon"}]


def nickname_match(a, b):
    """Bill and William, Liz and Elizabeth: supporting evidence only, never a reason to merge."""
    a, b = str(a or "").strip().lower(), str(b or "").strip().lower()
    return a != b and any(a in g and b in g for g in NICKNAMES)


def _how(a, b, norm, fuzzy=None, nickname=False):
    """exact, normalised, nickname, fuzzy (similarity) or differs; None when either side is blank."""
    a, b = str(a or "").strip(), str(b or "").strip()
    if not a or not b:
        return None
    if a == b:
        return "exact"
    if norm(a) == norm(b):
        return "normalised"
    if nickname and nickname_match(a, b):
        return "nickname"
    if fuzzy is not None and norm(a) and norm(b) and jaro_winkler(norm(a), norm(b)) >= fuzzy:
        return "fuzzy"
    return "differs"


def merge_evidence(audit, g):
    """Which fields matched and how, per merged record, and a confidence label for the group."""
    cfg, obj, s = audit.cfg, g["object"], g["survivor"]
    fold = lambda v: " ".join(str(v).lower().split())   # noqa: E731
    parts, levels = [], []
    for m in g["merge"]:
        if obj == "account":
            doms = [company_domain(x.get("domain"), cfg) for x in (s, m)]   # free-mail and platform hosts: none
            ev = [("domain", _how(s.get("domain"), m.get("domain"), lambda v: company_domain(v, cfg))
                   if all(doms) else None),
                  ("country", _how(s.get("country"), m.get("country"), fold)),
                  ("name", _how(s.get("name"), m.get("name"), lambda v: norm_name(v, cfg["legal_suffixes"]),
                                cfg["name_similarity"]))]
            other, name = [h for f, h in ev[:2]], ev[2][1]
            if not ev[0][1]:   # a name alone: an exact name is medium at best, a near-identical one low
                name = {"exact": "fuzzy", "normalised": "fuzzy", "fuzzy": "differs"}.get(name, name)
        elif obj == "contact":
            ev = [("email", _how(s.get("email"), m.get("email"), canonical_email))]
            for f in ("first_name", "last_name") if (s.get("first_name") or s.get("last_name")) else ("name",):
                ev.append((f, _how(s.get(f), m.get(f), fold, cfg["name_similarity"], nickname=f != "last_name")))
            ev.append(("account", _how(s.get("account_id"), m.get("account_id"), fold)))
            other = [ev[-1][1]]
            names = [h for f, h in ev[1:-1] if h]
            name = "differs" if "differs" in names else "fuzzy" if "fuzzy" in names else "exact" if names else None
        else:
            ev = [("account", _how(s.get("account_id"), m.get("account_id"), fold)),
                  ("amount", "exact" if audit.amt(s) == audit.amt(m) else f"within {cfg['duplicate_deal_amount_pct']:.0%}"),
                  ("close_date", "exact" if date(s.get("close_date")) == date(m.get("close_date"))
                   else f"within {cfg['duplicate_deal_days']} days"),
                  ("name", _how(s.get("name"), m.get("name"), fold, cfg["name_similarity"]))]
            other, name = [], ev[3][1]
        # high: names agree and nothing else disagrees; medium: names close or missing, or (contacts) another
        # account; low: names differ, or an account's country differs
        if name == "differs" or (obj == "account" and "differs" in other):
            levels.append(0)
        elif name in ("exact", "normalised", "nickname") and "differs" not in other:
            levels.append(2)
        else:
            levels.append(1)
        parts.append(f"{m['id']}: " + "; ".join(f"{f} {h}" for f, h in ev if h))
    return " | ".join(parts), ["low", "medium", "high"][min(levels)] if levels else ""


PLAIN_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")


def cell_safe(v):
    """A text cell a spreadsheet would run as a formula gets a leading apostrophe; plain numbers stay as they are."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") and not PLAIN_NUMBER.fullmatch(v):
        return "'" + v
    return v


def raw_header(rec, kind, canon):
    """The export's own header that holds a field on this record (AccountId, account_id...)."""
    return next((n for n in ALIASES[kind][canon] if rec["_raw"].get(n, "") != ""), canon)


def role_key(r, moved):
    """A contact role row has no ID of its own: its other values, as JSON, say which row a rollback restores."""
    skip = raw_header(r, "role", moved)
    return json.dumps({export_header("role", h): mask_value(h, v) for h, v in sorted(r["_raw"].items()) if h != skip},
                      ensure_ascii=False)


def never_lose(cfg, records):
    """Consent and opt-out fields set on any record in a merge group: the merged record must keep them."""
    pats = [p.replace("_", "") for p in cfg["never_lose_fields"]]
    out = []
    for r in records:
        for h, v in sorted(r["_raw"].items()):
            key = h.replace("_", "")
            if v and any(p in key for p in pats) and (truthy(v) or "consent" in key or "gdpr" in key):
                out.append(f"{h}={v} on {r['id']}")
    return "; ".join(out)


def change_since(prev, now):
    """Headline scores and issue counts against an earlier run's audit_summary.json."""
    def pair(a, b):
        return {"previous": a, "now": b, "change": None if a is None or b is None else round(b - a, 3)}
    ps, ns = prev.get("scores", {}), now["scores"]
    out = {"previous_as_of": prev.get("as_of"),
           "overall": pair((ps.get("overall") or {}).get("score"), ns["overall"]["score"]),
           "pipeline_weighted": pair((ps.get("pipeline_weighted") or {}).get("score"),
                                     ns["pipeline_weighted"]["score"]),
           "dimensions": {d: pair(((ps.get("dimensions") or {}).get(d) or {}).get("score"),
                                  ns["dimensions"][d]["score"]) for d in DIMENSIONS}}
    pc_, nc = prev.get("issue_counts") or {}, now["issue_counts"]
    out["checks"] = {c: {"previous": pc_.get(c, 0), "now": nc.get(c, 0), "change": nc.get(c, 0) - pc_.get(c, 0)}
                     for c in sorted(set(pc_) | set(nc)) if c in CHECKS}
    return out


# governance columns on existing inputs: optional, so not listed as missing when absent
GOV_COLUMNS = {"account": {"parent_name"}, "field": {"last_used"}}
# governance inputs: listed in the readiness table only when supplied
GOV_INPUTS = (("automation", "Automations and validation rules"), ("automation_run", "Automation run log"),
              ("stage_req", "Stage requirements"), ("stage_history", "Stage history"))


def readiness(data, as_of=None, as_of_source=None):
    out = []
    for kind, label in (("opportunity", "Opportunities"), ("account", "Accounts"), ("contact", "Contacts"),
                        ("field", "Field list"), ("user", "Users"), ("stage", "Stage settings"),
                        ("role", "Contact roles"), ("owner_note", "Field-owner notes"),
                        ("trusted", "Trusted source")) + tuple(g for g in GOV_INPUTS if data.get(g[0]) is not None):
        rows = data.get(kind)
        if rows is None:
            out.append({"input": label, "rows": None})
            continue
        cols = columns(rows, kind)
        missing = sorted(set(ALIASES[kind]) - cols - GOV_COLUMNS.get(kind, set()))
        head = set()
        for r in rows:
            head.update(r["_raw"])
        known = {n for names in ALIASES[kind].values() for n in names}
        if kind in ("opportunity", "account"):
            known |= set(CURRENCY_COLUMNS)   # read by resolve_currency
        ids = Counter(r.get("id") for r in rows if r.get("id")) if "id" in ALIASES[kind] else Counter()
        dates = [date(r.get(c)) for r in rows for c in ("created_date", "close_date") if r.get(c)]
        dates = [d for d in dates if d]
        out.append({"input": label, "rows": len(rows), "columns_found": sorted(cols), "columns_missing": missing,
                    "columns_not_recognised": sorted(head - known),
                    "duplicate_ids": sum(1 for n in ids.values() if n > 1),
                    "date_range": f"{min(dates)} to {max(dates)}" if dates else ""})
    return out


def governance_summary(audit):
    """Summary keys for the governance inputs; empty when none was given, so the summary is unchanged."""
    out = {}
    if getattr(audit, "field_governance", None) is not None:
        out["field_governance"] = audit.field_governance
    if getattr(audit, "automation_health", None) is not None:
        out["automation_health"] = audit.automation_health
    if getattr(audit, "stage_requirements", None) is not None:
        out["stage_requirements"] = audit.stage_requirements
    return out


def governance_section(audit):
    """Report lines for the governance checks; none when no governance input was given."""
    fg, ah, sr = (getattr(audit, k, None) for k in ("field_governance", "automation_health", "stage_requirements"))
    autos = getattr(audit, "automation_count", None)
    if fg is None and ah is None and sr is None and autos is None:
        return []
    by = Counter(i["check"] for i in audit.issues)
    L = ["", "## CRM governance", "",
         "Field, automation and stage set-up, from the optional metadata exports. These findings are about the set-up, "
         "not records, so they don't change the scores.", "", "| Area | Measure | Value |", "|---|---|---|"]
    if fg is not None:
        if fg.get("description_coverage") is not None:
            L.append(f"| Fields | with a description | {fg['with_description']} of {fg['fields']} "
                     f"({fg['description_coverage']:.0%}) |")
        L.append(f"| Fields | repeating another field's meaning | {fg['duplicate_meaning_fields']} |")
        L.append(f"| Fields | picklists offering a catch-all value | {fg['catch_all_picklists']} |")
        if "not_used_lately" in fg:
            L.append(f"| Fields | not written in {fg['not_used_days']}+ days | {fg['not_used_lately']} |")
    if autos is not None:
        L.append(f"| Automations | listed | {autos} |")
        L.append(f"| Automations | changed in the last {audit.g('automation_change_days')} days with no change record "
                 f"or test | {by['untested_automation_change']} |")
        L.append(f"| Automations | owned or last changed by a departed or unknown user | "
                 f"{by['automation_departed_owner']} |")
    if ah is not None:
        def rate(e, r):
            return f"{e} of {r} runs ({e / r:.1%})" if r else "no runs"
        L.append(f"| Automations | Automation failure rate, last {ah['window_days']} days | "
                 f"{rate(ah['errors_7d'], ah['runs_7d'])} |")
        L.append(f"| Automations | failure rate, whole log ({ah['log_from']} to {ah['log_to']}) | "
                 f"{rate(ah['errors'], ah['runs'])} |")
        L.append(f"| Automations | with an error in the last {ah['window_days']} days | {ah['with_errors_7d']} |")
        L.append(f"| Automations | idle (on, no run in {ah['idle_days']} days) | {len(ah['idle'])} |")
    if sr is not None:
        L.append(f"| Stages | open stages with required fields or exit criteria | {sr['with_requirements']} of "
                 f"{sr['stages']} |")
        L.append(f"| Stages | named as a status | {sr['status_named']} |")
    if ah is not None:
        L += ["", "Runs stopped on purpose (a condition or a rule working as designed) are left out of the failure rate. "
              "No published benchmark exists for this rate, so read it over time and next to the change record. The "
              f"{ah['window_days']}-day and {ah['idle_days']}-day windows are one CRM vendor's product filters "
              "(HubSpot [vendor]), not targets.", "",
              f"| Automation | Runs (last {ah['window_days']} days) | Errors | Rate | Runs (log) | Errors | Last run | "
              "Last error |",
              "|---|---|---|---|---|---|---|---|"]
        for p in sorted(ah["automations"], key=lambda p: (-p["errors_7d"], -p["errors"], p["automation"].lower()))[:15]:
            r7 = "-" if p["failure_rate_7d"] is None else f"{p['failure_rate_7d']:.0%}"
            L.append(f"| {p['automation']} | {p['runs_7d']} | {p['errors_7d']} | {r7} | {p['runs']} | {p['errors']} | "
                     f"{p['last_run'] or '-'} | {p['last_error'] or '-'} |")
    return L


def write_prevention(path, audit, plan):
    found = {r["check"] for r in plan}
    cfg = audit.cfg
    L = ["# Prevention rules", "",
         "Proposed rules so the issues in this audit don't come back. Nothing here has been applied. "
         "Each rule is a default to adjust before you build it.", "",
         "Require a field only at the stage where the rep can know the answer. Required too early, it fills with "
         "junk (Rework [practitioner]).", "", "## Validation and duplicate rules", ""]
    rules = [
        ("past_close_date", "OPP-001: an open deal can't be saved with a close date in the past, checked only on a "
                            "new deal or a changed close date, so old records stay editable (Salesforce [company])."),
        ("zero_amount", f"Amount must be above zero from {audit.required_label('amount', {})[5:] or 'qualification'}."),
        ("no_next_step", f"Next step and next-step date are required from {audit.required_label('next_step', {})[5:] or 'the stage after discovery'}."),
        ("duplicate_account", "Duplicate rule on accounts: same company domain (lowercase, no www. or path; "
                              "free-mail and platform domains such as social profiles ignored) in the same country, "
                              "or the exact same name after removing legal suffixes when a record has no domain. "
                              "Alert first, then block once the backlog is merged. Report on bypassed alerts."),
        ("duplicate_deal", "Alert when a new deal has the same account, an amount within "
                           f"{cfg['duplicate_deal_amount_pct']:.0%} and a close date within "
                           f"{cfg['duplicate_deal_days']} days of an open deal."),
        ("duplicate_contact", "Duplicate rule on contacts: exact email match, case-insensitive. Never match on name alone."),
        ("picklist_sprawl", "Restrict picklists to their value lists, so free text and case variants can't be saved."),
        ("single_threaded", f"A deal can't enter a late stage with fewer than {cfg['min_contact_roles']} contact roles."),
        ("orphan", ("Deals must have an account; sign-up contacts are matched to companies automatically and stay "
                    "unlinked until matched, never under a catch-all account; deactivating a user requires "
                    "reassigning their records." if getattr(audit, "matching_backlog", 0) else
                    "Deals and contacts must have an account; deactivating a user requires reassigning their records.")),
    ]
    if cfg.get("child_owner_follows_parent"):
        rules.append(("account_hierarchy", "When a parent's owner changes, update child owners too (reparenting "
                                           "doesn't); you said children follow the parent's owner."))
    else:
        rules.append(("account_hierarchy", "Warn when a customer account has no ultimate parent set (ACC-001); a "
                                           "child account may keep its own owner, contract and renewal date."))
    for c, text in rules:
        L.append(f"- {text}" + ("" if c in found else " *(no issues found; still worth having)*"))
    gov = []
    if getattr(audit, "automation_count", None) is not None or getattr(audit, "automation_health", None) is not None:
        gov += [("untested_automation_change", "Every automation and validation-rule change has a change record "
                 "(ticket), a sandbox test as each type of user and the business owner's sign-off before release; "
                 "emergency fixes are labelled and reviewed afterwards (GitLab [company])."),
                ("automation_failure", "Every automation has a fault path to one shared error handler, and a weekly "
                 f"review of automations with errors in the last {audit.g('automation_error_days')} days and idle for "
                 f"{audit.g('automation_idle_days')} (Salesforce, HubSpot [vendor])."),
                ("automation_departed_owner", "Deactivating a user requires naming a new owner for their automations.")]
    if getattr(audit, "stage_requirements", None) is not None:
        gov.append(("stage_requirements", "Each stage has written exit criteria and the few required fields that prove "
                    "them, enforced as a hard block at exit or a warning (HubSpot, Salesforce [vendor]); working "
                    "states such as on hold live in a status field, and the stage moves forward only."))
    if getattr(audit, "field_governance", None) is not None:
        gov.append(("undocumented_field", "No new field without a data dictionary entry (meaning, allowed values, "
                    "owner, control level) in the same change."))
    for c, text in gov:
        L.append(f"- {text}" + ("" if c in found else " *(no issues found; still worth having)*"))
    L += ["", "## Fields required at each stage", "", "| Stage | Order | Fields required from here |", "|---|---|---|"]
    if audit.rank:
        for s in audit.open_stages:
            r = audit.rank[s.lower()]
            fields = sorted(f for f, frm in audit.required.items() if frm == r)
            L.append(f"| {s} | {r} | {', '.join(fields) or '-'} |")
        L.append("\nFields required at a stage stay required at every later stage.")
    else:
        L.append("| (stage order unknown) | - | close_date on every open deal |")
    L += ["", "## Scheduled sweeps", "",
          "| When | Sweep |", "|---|---|",
          "| Weekly | Push past-due close dates out 30 days and add one to a push counter; send deals with "
          f"{cfg['push_flag']}+ pushes to the manager (RevOps Co-op [practitioner]). |",
          f"| Weekly | Auto-close early-stage deals{audit.early_stage_text()} with no activity for "
          f"{cfg['auto_close_days']} days [pack default], unless a manager ticks an override box; for later stages, "
          "warn the owner and manager first instead of closing (RevOps Co-op [practitioner]). |",
          f"| Weekly | List open deals with no activity for {cfg['stale_days']}+ days for each manager. |",
          "| Weekly | List records owned by inactive users and reassign them. |",
          "| Monthly | Duplicate report: new account and contact duplicates, and bypassed duplicate alerts. |",
          "| Monthly | Alert when a field that used to be filled stops being filled (a likely broken integration; "
          "Salesforce [company]). |",
          "| Quarterly | Field and picklist review: fill rates, placeholder share, fields to retire, owners. |", "",
          "## Field owners", "",
          "One owner per field, accountable for its definition, values, quality, changes and retirement, even if "
          "others fill it in (Rework [practitioner]).", "", "| Field | Owner | Source system |", "|---|---|---|"]
    rows = [r for r in getattr(audit, "field_rows", []) if r["_important"]]
    for r in rows:
        L.append(f"| {r['object']}.{r['field']} | {r['owner'] or '**unassigned**'} | {r['source_system'] or '**unknown**'} |")
    if not rows:
        L.append("| (no field list supplied) | - | - |")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(mask_email("\n".join(L)) + "\n")


def dictionary_rows(audit):
    if audit.d.get("field"):
        return audit.field_rows
    notes = {(n["object"], norm_header(n["field"])): n for n in audit.field_rows}
    rows = []
    for kind, recs in (("opportunity", audit.opps), ("account", audit.accounts), ("contact", audit.contacts)):
        if not recs:
            continue
        for col in sorted(recs[0]["_raw"]):
            fill = sum(1 for r in recs if r["_raw"].get(col)) / len(recs)
            note = notes.pop((kind, col), {})
            rows.append({"object": kind, "field": col, "fill_rate": round(fill, 3), "owner": note.get("owner", ""),
                         "source_system": note.get("source_system", ""),
                         "required_at_stage": audit.required_label(col, {}), "status": "from export"})
            if (kind, col) in RENAMED:   # the team's own header, read as this field
                rows[-1]["label"] = RENAMED[(kind, col)]
    rows += [n for _, n in sorted(notes.items())]   # owner-note fields not in any export
    return rows


DICT_FIELDS = ["object", "field", "label", "type", "definition", "owner", "allowed_values", "required_at_stage",
               "source_system", "update_rule", "fill_rate", "status"]
ISSUE_FIELDS = ["record_id", "object", "check", "dimension", "severity", "amount_at_risk", "owner", "detail"]


def pc(v):
    """A share as a whole percent, rounded once; more decimals only where whole percent would read 100% or 0%
    for a share that is neither (a score of 100% means no record failed)."""
    if v is None:
        return "not assessed"
    for dp in range(6):
        s = f"{v * 100:.{dp}f}"
        if not ((v < 1 and float(s) >= 100) or (v > 0 and float(s) <= 0)):
            return s + "%"
    return f"{v * 100:g}%"


def share_pct(part, whole):
    """The share part / whole for the report, computed from the counts (the summary's 3-decimal score is not
    rounded a second time)."""
    return "not assessed" if part is None or not whole else pc(part / whole)


# where the as-of date came from, in the reader's words (the summary keeps the short source)
AS_OF_TEXT = {"--as-of": "the date given for this run",
              "latest date in the export; pass --as-of to set it": "the latest date in the export"}


def reviewed_section(audit):
    """Findings settled by the decisions file: not counted in the scores, issues or fix plan."""
    L = ["", "## Reviewed earlier", "",
         "Findings whose fingerprint is in the decisions file as keep_apart or accepted_exception. They are left out "
         "of the scores, `issues.csv`, the fix plan and the merge proposals (full list: `reviewed_earlier.csv`). A "
         "finding whose records change gets a new fingerprint and shows again.", ""]
    if audit.reviewed or audit.reviewed_groups:
        L += ["| Fingerprint | Check | Records | Verdict | Reason | Date |", "|---|---|---|---|---|---|"]
        rows = defaultdict(list)
        for i in audit.reviewed:
            rows[(i["fingerprint"], i["check"], i["verdict"], i["reason"], i["date"])].append(str(i["record_id"]))
        for g in audit.reviewed_groups:
            k = (g["fingerprint"], GROUP_CHECK[g["object"]], g["verdict"], g["reason"], g["date"])
            if k not in rows:
                rows[k] = [g["survivor"]["id"]] + [m["id"] for m in g["merge"]]
        for (fp, check, verdict, reason, when), ids in rows.items():
            L.append(f"| {fp} | {CHECKS[check][0]} | {', '.join(ids[:6])}{' …' if len(ids) > 6 else ''} | {verdict} | "
                     f"{reason or '-'} | {when or '-'} |")
    elif not audit.reopened:
        L.append("None of the decisions matched a finding in this run.")
    if audit.reopened:
        fps = sorted({i["fingerprint"] for i in audit.reopened})
        L += ["", f"Back after being marked fixed, so still counted: {', '.join(fps)}."]
    if audit.not_found:
        L += ["", "Decisions that matched nothing (fixed, or the records changed): " + ", ".join(audit.not_found) + "."]
    return L


DATE_WORDS = (   # date_order's notes name the setting, for whoever runs this; a report's reader gets the question instead
    (r'Set "\w+" in the config to "dmy" \(day first\) or "mdy" \(month first\), or export', "Say which comes first, the day or the month, or export"),
    (r'If that is wrong, set "\w+" in the config\.', "If that is wrong, say which comes first, the day or the month."),
    (r"\(as set in the config\)", "(the order you gave)"),
    (r'The columns may be written in different orders: "\w+": "auto" reads each its own way\.',
     "The columns may be written in different orders: if so, ask for each to be read its own way."))


def plain_dates(text):
    for pattern, words in DATE_WORDS:
        text = re.sub(pattern, words, text)
    return text


def write_report(path, audit, sc, plan, recs, ready, as_of_source, change=None):
    L = ["# CRM data audit", "",
         f"Data as of {audit.as_of} ({AS_OF_TEXT.get(as_of_source, as_of_source)}). Read-only: nothing was changed in the CRM. Merges are "
         "proposals for you to review and apply.", "", "## Data readiness", "",
         "| Input | Rows | Duplicate IDs | Dates | Columns not found | Columns not recognised (ignored) |",
         "|---|---|---|---|---|---|"]

    def short(xs, k=8):
        return ", ".join(xs[:k]) + (" …" if len(xs) > k else "") or "-"
    for r in ready:
        if r["rows"] is None:
            L.append(f"| {r['input']} | not supplied | - | - | - | - |")
        else:
            L.append(f"| {r['input']} | {r['rows']} | {r['duplicate_ids']} | {r['date_range'] or '-'} | "
                     f"{short(r['columns_missing'])} | {short(r['columns_not_recognised'])} |")
    L.append("\nA column that isn't recognised is ignored. If it holds something the audit needs (an owner, a "
             "stage, an amount), rename it in the export to the standard name (owner, stage, amount, close_date and "
             "so on) and run the audit again.")
    L.append(f"\nStage order from: {audit.order_src or 'unknown, so stage-relative checks were not assessed'}.")
    ov = sc["overall"]
    runs = "; ".join(f"{o}: {v['ran']} of {v['of']}" for o, v in sc["checks_run"].items())
    L += ["", "## Scorecard", "",
          "Each score is the share of records that pass every check in that dimension. Scores are for "
          "tracking over time; there is no published standard to compare them with.", "",
          f"Checks run: {share_pct(sum(v['ran'] for v in sc['checks_run'].values()), sum(v['of'] for v in sc['checks_run'].values()))} of the record checks that apply ({runs})."
          + (f" **These scores are indicative only**: fewer than {audit.cfg['indicative_checks_share']:.0%} of "
             f"checks ran or fewer than {audit.cfg['indicative_min_records']} records were scored [pack default]. "
             "A record only counts as clean for the checks that ran on it." if ov["indicative"] else ""), "",
          "| Measure | Score | Records | Failing |", "|---|---|---|---|",
          f"| **Overall: records with no issues**{' (indicative only)' if ov['indicative'] else ''} | "
          f"**{share_pct(sc['overall']['clean'], sc['overall']['records'])}** | {sc['overall']['records']} | "
          f"{sc['overall']['records'] - sc['overall']['clean']} |",
          f"| **Pipeline-weighted: open pipeline on clean deals** | "
          f"**{share_pct(sc['pipeline_weighted']['clean_open_pipeline'], sc['pipeline_weighted']['open_pipeline'])}** | "
          "see below | see below |"]
    for d in DIMENSIONS:
        x = sc["dimensions"][d]
        sh = share_pct(x["records"] - x["failing"], x["records"]) if x.get("records") else pc(x["score"])
        L.append(f"| {d.capitalize()} | {sh} | {x['records'] or '-'} | {x.get('failing', '-')} |")
    for d in ("accuracy", "usage"):
        x = sc[d]
        why = ("needs a trusted source file to compare against" if d == "accuracy"
               else "needs report or automation usage in the field list")
        L.append(f"| {d.capitalize()} | {share_pct(x['passed'], x['records']) if x else 'not assessed'} | {x['records'] if x else '-'} | "
                 f"{'-' if x else why} |")
    L += ["", "The pipeline-weighted score counts open deals only. Deals with no amount carry no weight, so they "
          "show up in the overall score and the zero-amount check instead. "
          f"Of {money(sc['pipeline_weighted']['open_pipeline'])} open pipeline, "
          f"{money(sc['pipeline_weighted']['open_pipeline'] - sc['pipeline_weighted']['clean_open_pipeline'])} is on deals with at least one "
          "issue. " + currency_note(CURRENCY)]
    L += ["", "## Change since last run", ""]
    if not change:
        L.append("First run: no earlier audit was given to compare with, so there is nothing to compare.")
    else:
        def pts(x):
            return "-" if x is None else f"{x * 100:+.0f} pts"
        L += [f"Compared with the audit as of {change['previous_as_of'] or 'an unknown date'}. A change in the "
              "inputs supplied also moves these numbers.", "",
              "| Measure | Previous | Now | Change |", "|---|---|---|---|"]
        rows = [("Overall", change["overall"]), ("Pipeline-weighted", change["pipeline_weighted"])] + \
            [(d.capitalize(), change["dimensions"][d]) for d in DIMENSIONS]
        for label, v in rows:
            L.append(f"| {label} | {pc(v['previous'])} | {pc(v['now'])} | {pts(v['change'])} |")
        for c, v in change["checks"].items():
            if v["previous"] or v["now"]:
                L.append(f"| {CHECKS[c][0]} (issues) | {v['previous']} | {v['now']} | {v['change']:+d} |")
    if audit.not_assessed:
        L += ["", "### Not assessed", ""]
        for c, why in sorted(audit.not_assessed.items()):
            L.append(f"- {CHECKS[c][0]}: {why}.")
    if audit.notes:
        L += ["", "### Notes on the data", ""] + [f"- {n}" for n in audit.notes]
    by = Counter(i["check"] for i in audit.issues)
    L += ["", "## Top issues", "", "| Check | Records | Issues | Open amount affected | Worst severity |",
          "|---|---|---|---|---|"]
    top = sorted(plan, key=lambda r: (-r["open_amount"], -r["records"]))[:12]
    for r in top:
        L.append(f"| {CHECKS[r['check']][0]} | {r['records']} | {by[r['check']]} | {money(r['open_amount'])} | "
                 f"{['high', 'medium', 'low'][r['_worst']]} |")
    if any(by[r["check"]] != r["records"] for r in top):
        L.append("\nRecords counts each record once, as the fix plan does. Issues counts every issue, and one record "
                 "can carry more than one issue: two problems on one record, or a record ID repeated in the export.")
    L.append("\nEvery issue is in `issues.csv` (emails show the domain only).")
    acc = [m for m in audit.merges if m["object"] == "account"]
    con = [m for m in audit.merges if m["object"] == "contact"]
    deal = [m for m in audit.merges if m["object"] == "opportunity"]
    review = [m for m in audit.merges if m.get("verdict") == "review"]
    if acc or con or deal:
        def merging(groups):
            return sum(1 for m in groups if m.get("verdict") != "review")
        one = len(review) == 1
        L += ["", "## Duplicates", "",
              f"Proposed for merging in `merge_proposals.csv`: {plural(merging(acc), 'account group')}, "
              f"{plural(merging(con), 'contact group')} and {plural(merging(deal), 'likely duplicate deal group')}. "
              "`merge_rollback.csv` keeps every original value by record ID, including the "
              "deals and contacts a merge would move, so a merge can be undone. Its `field` column holds your "
              "export's own headers. Email addresses, phone numbers and contact details in notes are masked there: "
              "restore those cells from your original export by record ID and field. The file still holds "
              "personal data (names, titles), so keep it local and delete it once the merges are done.", "",
              f"{plural(len(review), 'account group')} {'is' if one else 'are'} marked **review, don't merge** "
              f"because {'its' if one else 'their'} records disagree on customer status, type or size: check "
              f"{'it' if one else 'them'} before any merge. The `keep_fields` column lists opt-out, do-not-call and "
              "consent values that "
              "the merged record must keep. `match_evidence` says which fields matched and how, and `confidence` "
              "rates the match (high, medium, low); read the low ones first.", ""]
        cells = getattr(audit, "rollback_masked", {})
        if cells:
            n_cells = sum(len(v) for v in cells.values())
            L += [f"{n_cells} cells in merge_rollback.csv are masked (marked `yes` in its `masked` column); take "
                  "these from your original export when you roll back: "
                  + "; ".join(f"{k}: {', '.join(v)}" for k, v in list(cells.items())[:20])
                  + (f"; and {len(cells) - 20} more records" if len(cells) > 20 else "") + ".", ""]
        n, ids = getattr(audit, "rollback_formulas", (0, []))
        if n:
            L += [f"**merge_rollback.csv holds {n} values a spreadsheet would read as a formula** (records "
                  f"{', '.join(ids[:8])}{' …' if len(ids) > 8 else ''}). They are kept exactly so a rollback "
                  "restores them. Import the file with every column as text; don't open it by double-clicking. "
                  "The other CSVs start such values with an apostrophe.", ""]
        for m in sorted(acc, key=lambda m: -m["open_pipeline"])[:5]:
            others = ", ".join(x["id"] for x in m["merge"])
            if m.get("verdict") == "review":
                L.append(f"- {m['group_id']} (review, don't merge: records disagree on {'; '.join(m['conflicts'])}): "
                         f"{m['survivor']['id']} ({m['survivor'].get('name', '')}) and {others}. "
                         f"{m['reason'].capitalize()}. Open pipeline {money(m['open_pipeline'])}.")
            else:
                L.append(f"- {m['group_id']}: keep {m['survivor']['id']} ({m['survivor'].get('name', '')}), merge "
                         f"{others}. {m['reason'].capitalize()}. Open pipeline {money(m['open_pipeline'])}.")
    rates = duplicate_rates(audit)
    if rates:
        L += ["", "## Duplicate record rate", "",
              "Surplus copies (records in a duplicate group, minus one survivor per group) as a share of records. "
              "The new-record rate shows whether matching on entry works.", "",
              "| Object | Records | Groups | Surplus copies | Rate | Created in the last "
              f"{audit.cfg['duplicate_new_days']} days | Surplus among them | New-record rate |",
              "|---|---|---|---|---|---|---|---|"]
        for k, r in rates.items():
            nr = "-" if r["new_records"] is None else r["new_records"]
            ns = "-" if r["new_surplus"] is None else r["new_surplus"]
            L.append(f"| {k} | {r['records']} | {r['groups']} | {r['surplus']} | {r['rate']:.1%} | {nr} | {ns} | "
                     f"{'-' if r['new_rate'] is None else format(r['new_rate'], '.1%')} |")
    if hasattr(audit, "reviewed"):
        L += reviewed_section(audit)
    comp = stage_completeness(audit)
    if comp:
        L += ["", "## Required fields by stage", "",
              "Open deals in each stage with every field required at that stage filled (a placeholder such as "
              "TBD counts as blank), next step and amount included.", "",
              "| Stage | Order | Open deals | Complete | Share |", "|---|---|---|---|---|"]
        for r in comp:
            L.append(f"| {r['stage']} | {r['order'] or '-'} | {r['deals']} | {r['complete']} | {r['share']:.0%} |")
    if getattr(audit, "stage_stats", None):
        n, every, dated = audit.stage_deals
        last = f"created in the last {audit.cfg['stage_window_days']} days"
        L += ["", "## Stages", "", (f"Counts all {plural(every, 'open deal')}" + (f", each {last}." if dated else ".") if n == every else
              f"Counts the {n} of {every} open deals {last}, so a stage nobody uses any more shows as empty. "
              "The other tables count every open deal."), "", "| Stage | Order | Probability | Open deals | Share |", "|---|---|---|---|---|"]
        for s, v in audit.stage_stats.items():
            p = "-" if v["probability"] is None else f"{v['probability']:g}%"
            L.append(f"| {s} | {v['rank'] or '-'} | {p} | {v['open_deals']} | {v['share']:.1%} |")
    L += governance_section(audit)
    L += ["", "## Fix plan", "",
          "Ranked by open amount affected × stage weight ÷ effort (S=1, M=2, L=3). Fixes with no open amount "
          "follow, worst severity first. Full list: `fix_plan.csv`.", "",
          "| # | Fix | Records | Open amount | Effort | Owner | Success measure |", "|---|---|---|---|---|---|---|"]
    for r in plan[:12]:
        L.append(f"| {r['rank']} | {r['fix']} | {r['records']} | {money(r['open_amount'])} | {r['effort']} | "
                 f"{r['owner']} | {r['success_measure']} |")
    L += ["", "## Prevention rules", "",
          "`prevention_rules.md` lists the validation rules, the fields to require at each stage, the scheduled "
          "sweeps and the field owners. `data_dictionary_draft.csv` has one row per field to finish by hand.", "",
          "## Recommendation candidates", ""]
    for r in recs:
        dec = " **(decision for you)**" if r.get("decision") else ""
        L.append(f"- **{r['when']}:** {r['what']}{dec}. Why: {r['why']}. Measure: {r['measure']}. "
                 f"Owner: {r['owner']}. Effort: {r['effort']}.")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(plain_dates(mask_email("\n".join(L))) + "\n")


# ---------- main ----------

def load_config(path):
    global LABELS, STAGE_VALUES

    cfg = json.loads(json.dumps(DEFAULTS))
    LABELS, STAGE_VALUES = {}, {}
    RENAMED.clear()
    READ_NOTES.clear()
    HEADERS.clear()
    if path:
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
        if not isinstance(user, dict):
            raise ValueError("the config must be a JSON object")
        user, LABELS = rl.split(user)
        problem = rl.check({k: v for k, v in LABELS.items() if k == "columns"},
                           {f for kind in ALIASES.values() for f in kind}, ())
        if problem or "names" in LABELS:
            raise ValueError(problem or "names is not used by this skill")
        sv = user.pop("stage_values", {})
        if not isinstance(sv, dict) or any(str(v).lower() not in ("won", "lost", "open") for v in sv.values()):
            raise ValueError("stage_values maps each of your stage names to won, lost or open")
        STAGE_VALUES = {str(k).strip().lower(): str(v).lower() for k, v in sv.items()}
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
        mo = re.sub(r"[\s_-]+", "-", str(cfg.get("motion") or "").strip().lower())
        mo = {"product-led": "plg", "productled": "plg", "self-serve": "plg", "sales-led": "sales-led",
              "salesled": "sales-led", "sales": "sales-led"}.get(mo, mo)
        if mo not in ("", "plg", "hybrid", "sales-led"):
            raise ValueError("motion must be plg, hybrid, sales-led or blank (detected from contact sources)")
        cfg["motion"] = mo
        if dates_rule.problem(cfg.get("date_order")):
            raise ValueError(dates_rule.problem(cfg["date_order"]))
        seg = str(cfg.get("segment") or "").strip().lower()
        if seg and seg not in SEGMENT_MAX_STAGES:
            raise ValueError("segment must be one of " + ", ".join(SEGMENT_MAX_STAGES))
        cfg["segment"] = seg
        if seg and "max_open_stages" not in user:
            cfg["max_open_stages"] = SEGMENT_MAX_STAGES[seg]
    return cfg


# A contact source that means a self-serve product sign-up (product-led), not a form lead or a list.
SIGNUP_SOURCE = re.compile(r"\b(?:sign(?:ed)?[\s_-]?ups?|signups?|self[\s_-]?serv(?:e|ice|ed)|free[\s_-]?(?:trial|plan|tier|account)|"
                           r"trial|freemium|in[\s_-]?app|product[\s_-]?(?:led|sign[\s_-]?up|qualified)|plg|pql|pqa)\b"
                           r"|^\s*(?:product|app|free)\s*$", re.I)


CLOSED_STAGE = re.compile(r"\b(closed|signed|booked|cancel+ed|dead|churned|disqualified|rejected|executed|"
                          r"won|lost|no decision|unqualified)\b")


# Usual words for a deal still being worked. Any other word that reads as open is put to the person in --prep.
OPEN_WORDS = re.compile(r"(?<![a-z])(?:open|active|progress|pipeline|\bnew\b|lead|prospect|qualif|discover|demo|meeting|contact|need|scop|"
                        r"evaluat|trial|pilot|\bpoc\b|proof|propos|quot|present|negotiat|commit|contract|legal|procure|review|"
                        r"verbal|decision|solution|validat|best case|upside|develop|appointment|stage ?\d)", re.I)


def prep(a, kinds):
    """Profile the files and propose columns and stage meanings in the team's words. Changes nothing."""
    files = {k: p for k, p in kinds.items() if p}
    for k, p in files.items():
        if not os.path.exists(p):
            print(json.dumps({"error": f"file not found: {os.path.basename(p)}"}))
            return 1
    prof, cols = {}, {}
    for k, p in files.items():
        try:
            pk, ck = rl.profile({k: p}, ALIASES[k], LABELS)
        except rl.PrepError as e:
            print(json.dumps({"error": str(e)}))
            return 1
        prof.update(pk)
        cols.update({h: f for h, f in ck.items() if h not in cols})
    proposal, confirm, sections = {}, [], []
    if cols or LABELS.get("columns"):
        proposal["columns"] = {**cols, **(LABELS.get("columns") or {})}
        confirm += [f"column '{h}' read as {f}" for h, f in cols.items()]
    stages = prof["opportunity"]["values"].get("stage") or {}
    if stages:
        settings = {}
        if "stage" in files:
            settings = {(r.get("stage") or "").strip().lower(): r for r in read_table(files["stage"], "stage")}
        lines, mine = [], {}
        for v, n in stages.items():
            how, why = outcome({"stage": v}, settings)
            lines.append(f"- {v} ({n} deals): {how} ({why})")
            if why.startswith("assumed") and CLOSED_STAGE.search(v.lower()):
                mine[v] = "lost" if re.search(r"cancel|dead|churn|disqual|reject|lost|no decision|unqualified",
                                              v.lower()) else "won"
                confirm.append(f"stage '{v}' would be assumed open; proposed {mine[v]}")
            elif why.startswith("assumed") and not OPEN_WORDS.search(v):
                confirm.append(f"stage '{v}' ({n} deals) is not a word the audit knows and is read as open: is it open, won or "
                               "lost? (stage_values)")
        if mine or STAGE_VALUES:
            proposal["stage_values"] = {**STAGE_VALUES, **mine}
        sections.append(("Stages", ["How each stage reads. Open deals get the pipeline checks (next step, "
                                    "close date, stale); closed ones don't.", "", *lines]))
    for v, n in (prof["opportunity"]["values"].get("status") or {}).items():
        if outcome({"status": v}, {})[1].startswith("assumed") and not OPEN_WORDS.search(v) and v not in stages:
            confirm.append(f"status '{v}' ({n} deals) is not a word the audit knows, so the stage decides and else the deal "
                           "is read as open: what does it mean?")
    result = rl.write_prep(a.out, "revops-crm-data-audit", prof, proposal, confirm, sections)
    print(json.dumps(result, indent=1))
    return 0


def _main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--opportunities", required=True)
    for f in ("accounts", "contacts", "fields", "users", "stages", "contact-roles", "field-owners", "trusted",
              "config", "as-of", "previous", "decisions", "automations", "automation-runs", "stage-requirements",
              "stage-history"):
        ap.add_argument("--" + f)
    ap.add_argument("--prep", action="store_true",
                    help="profile the files and propose a config in the team's own words, then stop")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    prev = None
    if a.previous:
        pp = os.path.join(a.previous, "audit_summary.json") if os.path.isdir(a.previous) else a.previous
        try:
            with open(pp, encoding="utf-8") as fh:
                prev = json.load(fh)
        except (OSError, ValueError):
            print(json.dumps({"error": "--previous needs an earlier audit folder with audit_summary.json"}))
            return 1
    try:
        cfg = load_config(a.config)
    except json.JSONDecodeError as exc:
        print(json.dumps({"error": f"config file can't be read: {type(exc).__name__}"}))
        return 1
    except (OSError, ValueError) as exc:
        msg = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        print(json.dumps({"error": f"config: {msg}" if isinstance(exc, ValueError) else f"config file can't be read: {msg}"}))
        return 1
    if not isinstance(cfg.get("default_required"), dict) or not isinstance(cfg.get("stage_order"), list):
        print(json.dumps({"error": "config: default_required must be an object and stage_order a list"}))
        return 1
    kinds = {"opportunity": a.opportunities, "account": a.accounts, "contact": a.contacts, "field": a.fields,
             "user": a.users, "stage": a.stages, "role": a.contact_roles, "owner_note": a.field_owners,
             "trusted": a.trusted}
    for k, p in (("automation", a.automations), ("automation_run", a.automation_runs),
                 ("stage_req", a.stage_requirements), ("stage_history", a.stage_history)):
        if p:   # governance inputs: added only when given, so prep and the readiness table are unchanged without them
            kinds[k] = p
    if a.prep:
        return prep(a, kinds)
    data, empty = {}, []
    for k, p in kinds.items():
        if p:
            if not os.path.exists(p):
                print(json.dumps({"error": f"file not found: {os.path.basename(p)}"}))
                return 1
            try:
                rows = read_table(p, k)
            except InputError as e:
                print(json.dumps({"error": str(e)}))
                return 1
            if rows or k == "opportunity":
                data[k] = rows
            else:
                empty.append(f"{os.path.basename(p)} has no rows, so it was treated as not supplied.")
    opps = data["opportunity"]
    if not opps:
        print(json.dumps({"error": "the opportunity export has no rows"}))
        return 1
    need = {"id", "stage"} - columns(opps, "opportunity")
    if need:
        print(json.dumps({"error": "opportunity export needs these columns: " + ", ".join(sorted(need))}))
        return 1
    if a.as_of:
        as_of = date(a.as_of)
        if not as_of:
            print(json.dumps({"error": "--as-of must be a date (YYYY-MM-DD)"}))
            return 1
        as_of_source = "--as-of"
    else:
        ds = []
        cols = ("last_modified", "last_activity", "created_date")
        seen = {k: [{c: r.get(c) for c in DATE_COLUMNS.get(k, [])} for r in v] for k, v in data.items() if v}   # copies
        check = dates_rule.check(seen["opportunity"], DATE_COLUMNS["opportunity"], "opportunity", cfg.get("date_order") or "auto",
                                 others=dates_rule.agreed(seen))
        dates_rule.settle(seen["opportunity"], check)
        order = None if check["withhold"] else check["order"]
        for c in cols:
            ds += [d for d in (dates_rule.reading(o.get(c), order) if dates_rule.NUMERIC.match(str(o.get(c) or "").strip())
                               else parse_date(o.get(c)) for o in seen["opportunity"]) if d]
        as_of = max(ds) if ds else dt.date.today()
        as_of_source = "latest date in the export; pass --as-of to set it"

    decisions = None
    if a.decisions:
        if not os.path.exists(a.decisions):
            print(json.dumps({"error": f"file not found: {os.path.basename(a.decisions)}"}))
            return 1
        try:
            decisions = read_decisions(a.decisions)
        except InputError as e:
            print(json.dumps({"error": str(e)}))
            return 1
    stated = cfg.pop("currency", "")
    if stated and not norm_currency(stated):
        print(json.dumps({"error": f"config: currency '{stated}' is not a three-letter code such as USD or EUR"}))
        return 1
    CURRENCY.update(resolve_currency(opps, data.get("account"), stated))
    audit = Audit(data, cfg, as_of)
    audit.notes.extend(READ_NOTES + empty)
    audit.run()
    if decisions is not None:
        apply_decisions(audit, decisions)
    sc = score(audit)
    plan = fix_plan(audit)
    recs = recommendations(audit, plan, sc)
    ready = readiness(data, as_of, as_of_source)

    os.makedirs(a.out, exist_ok=True)
    issues = sorted(audit.issues, key=lambda i: (SEV_RANK[i["severity"]], -i["amount_at_risk"], i["check"],
                                                 str(i["record_id"])))
    write_csv(os.path.join(a.out, "issues.csv"), issues, ISSUE_FIELDS + ["fingerprint"])
    write_csv(os.path.join(a.out, "fix_plan.csv"), plan,
              ["rank", "check", "fix", "records", "open_amount", "stage_weight", "effort", "priority", "owner",
               "success_measure"])
    proposals, rollback = merge_files(audit)
    write_csv(os.path.join(a.out, "merge_proposals.csv"), proposals,
              ["group_id", "object", "verdict", "survivor_id", "survivor_name", "merge_ids", "reason", "conflicts",
               "keep_fields", "open_pipeline", "linked_records_to_move", "status", "fingerprint", "match_evidence",
               "confidence"])
    write_csv(os.path.join(a.out, "merge_rollback.csv"), rollback,
              ["group_id", "object", "record_id", "role", "field", "original_value", "linked_key", "masked"],
              safe=False)
    risky = [r for r in rollback if cell_safe(r["original_value"]) != r["original_value"]]
    masked = defaultdict(list)
    for r in rollback:
        if r["masked"]:
            masked[str(r["record_id"])].append(r["field"])
    audit.rollback_masked = {k: sorted(set(v)) for k, v in sorted(masked.items())}
    audit.rollback_formulas = (len(risky), sorted({str(r["record_id"]) for r in risky}))
    if decisions is not None:
        write_csv(os.path.join(a.out, "reviewed_earlier.csv"), audit.reviewed,
                  ISSUE_FIELDS + ["fingerprint", "verdict", "reason", "date"])
    write_csv(os.path.join(a.out, "data_dictionary_draft.csv"), dictionary_rows(audit), DICT_FIELDS)
    write_prevention(os.path.join(a.out, "prevention_rules.md"), audit, plan)
    counts = dict(sorted(Counter(i["check"] for i in audit.issues).items()))
    change = change_since(prev, {"scores": sc, "issue_counts": counts}) if prev else None
    write_csv(os.path.join(a.out, "archive_proposals.csv"), audit.archive,
              ["contact_id", "account_id", "email", "owner", "last_activity", "days_inactive"])
    write_report(os.path.join(a.out, "report.md"), audit, sc, plan, recs, ready, as_of_source, change)
    summary = {"as_of": as_of.isoformat(), "as_of_source": as_of_source, "config": cfg, "readiness": ready,
               "stage_order": audit.open_stages if audit.rank else None, "stage_order_source": audit.order_src,
               "scores": sc, "not_assessed": audit.not_assessed, "notes": audit.notes,
               "motion": {"value": audit.motion[0], "source": audit.motion[1],
                          "matching_backlog_contacts": audit.matching_backlog},
               "currency": CURRENCY["code"],
               "issue_counts": counts, "change_since_last_run": change or "first run",
               "loss_reasons": audit.loss_reason_stats,
               "duplicate_rates": duplicate_rates(audit), "stage_completeness": stage_completeness(audit),
               "won_deal_age": getattr(audit, "won_age", None),
               **governance_summary(audit),
               "merge_groups": {k: sum(1 for m in audit.merges if m["object"] == k)
                                for k in ("account", "contact", "opportunity")},
               "merge_verdicts": {k: {v: sum(1 for m in audit.merges if m["object"] == k
                                             and (m.get("verdict") == "review") == (v == "review"))
                                      for v in ("merge", "review")} for k in ("account", "contact", "opportunity")},
               "fix_plan": [{k: v for k, v in r.items() if not k.startswith("_")} for r in plan],
               "recommendations": recs}
    if getattr(audit, "names_kept_apart", None):
        summary["names_kept_apart"] = audit.names_kept_apart
    if decisions is not None:
        summary["reviewed_earlier"] = [{k: i.get(k) for k in ("fingerprint", "check", "object", "record_id", "verdict",
                                                               "reason", "date")} for i in audit.reviewed]
        summary["decisions"] = {"merge_groups_reviewed": [g["group_id"] for g in audit.reviewed_groups],
                                "marked_fixed_but_found": sorted({i["fingerprint"] for i in audit.reopened}),
                                "no_longer_found": audit.not_found}
    with open(os.path.join(a.out, "audit_summary.json"), "w", encoding="utf-8") as fh:
        fh.write(mask_email(json.dumps(summary, indent=2, default=str)))
    print(json.dumps({"out": a.out, "overall": sc["overall"]["score"],
                      "pipeline_weighted": sc["pipeline_weighted"]["score"],
                      "issues": len(audit.issues), "not_assessed": sorted(audit.not_assessed)}, indent=1))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
