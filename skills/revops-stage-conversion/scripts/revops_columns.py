"""A company's own column names, read without renaming. Standard library only.

Shared by copy: every Python skill that reads tables carries an identical copy (tools/check_shared_copies.py
fails when one drifts; revops-complete-audit owns it). Each script keeps its own alias table and calls

    revops_columns.widen(ALIASES)                    # nested {table: {field: [names]}}
    revops_columns.widen(ALIASES, table="opportunities")   # flat {field: [names]}

once, right after the table is defined. widen() changes the lists in place, in two ways:

1. Shared synonyms. Each field is placed in a concept (deal id, close date, amount...) by its key or its first
   (primary) name only, never by a secondary alias (a contact's "left" field may also accept "status", but it
   is not a deal status). The concept's other everyday names are added at the END of its list. A
   script's own names therefore always win, and a file that read before reads exactly as before. A synonym is
   added only when no other field of the same table already claims it, and only to one field.
2. A mapping file. If the environment names a company profile (REVOPS_PROFILE=path) or the working folder has
   .revops/profile.json, each `data[]` entry's `columns` {canonical field: "Their header"} is put right after
   the field's first name, ahead of every alias, for the tables that entry's `role` feeds. The intake
   (revops-complete-audit/scripts/intake.py) writes this file; a person can write it by hand. Canonical names
   are the concept names below or the script's own field name.

Nothing is guessed from spelling here: --prep's suggestions (revops_labels.suggest) stay suggestions.
"""

import json
import os
import re

SCHEMA_VERSION = "1"
PROFILE_ENV = "REVOPS_PROFILE"
PROFILE_PATH = os.path.join(".revops", "profile.json")


def norm(h):
    """The normalised form every skill matches headers in: lowercase, other characters to "_"."""
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


# concept -> (anchors, synonyms). A field belongs to the concept of the first of its names found in any
# concept's anchors. Synonyms are names companies use that the scripts didn't list. Keep both lists to
# names that mean only this; a name that could mean two things in one export (status vs stage, week vs month,
# start vs created) stays out, so a wrong silent match can't replace a clear "no column" stop.
CONCEPTS = {
    "deal_id": (("opportunity_id", "opp_id", "deal_id", "opportunityid", "dealid"),
                ("deal", "deal_ref", "deal_number", "deal_no", "deal_key", "opportunity_number", "opp_number",
                 "opportunity_ref", "opportunity_key", "opp_ref")),
    "lead_id": (("lead_id", "leadid"),
                ("lead", "lead_ref", "lead_number", "lead_no", "lead_key", "prospect_id")),
    "account_id": (("account_id", "accountid", "company_id", "companyid"),
                   ("account_number", "account_no", "account_ref", "account_key", "client_id", "client_number",
                    "customer_number", "customer_ref")),
    "customer_id": (("customer_id", "customerid"),
                    ("customer", "customer_number", "customer_ref", "client_id", "client")),
    "contract_id": (("contract_id", "contractid", "agreement_id"),
                    ("contract_ref", "contract_no", "agreement", "agreement_number", "subscription_id")),
    "invoice_id": (("invoice_id", "invoiceid", "invoice_number"),
                   ("invoice", "invoice_no", "invoice_ref", "bill_id", "bill_number", "document_number")),
    "project_id": (("project_id", "projectid"), ("project", "project_ref", "project_number", "project_no", "job_id",
                                                 "job_no", "job_number", "job")),
    "account": (("account", "account_name", "company", "company_name"),
                ("customer_name", "client_name", "organisation", "organization", "organisation_name",
                 "organization_name", "org_name", "buyer")),
    "owner": (("owner", "opportunity_owner", "rep", "sales_rep", "owner_name", "deal_owner", "account_owner"),
              ("account_executive", "ae", "salesperson", "sales_person", "seller", "rep_name", "assigned_rep",
               "assigned_to", "owner_full_name", "sales_owner")),
    "amount": (("amount", "deal_value", "acv", "deal_amount"),
               ("deal_size", "contract_value", "total_value", "opportunity_amount", "opportunity_value",
                "net_amount", "booking_amount", "yearly_value", "annual_value", "value_eur", "value_usd",
                "amount_eur", "amount_usd")),
    "close_date": (("close_date", "closed_date", "closedate", "expected_close_date"),
                   ("closed", "closed_on", "close_on", "closing_date", "date_closed", "closed_at", "won_date",
                    "decision_date", "signed_date", "signed_on", "expected_close")),
    "created": (("created_date", "created", "create_date", "created_at", "createdate"),
                ("opened", "opened_on", "open_date", "opened_date", "date_opened", "created_on",
                 "creation_date", "opportunity_created")),
    "stage": (("stage", "stage_name", "deal_stage", "dealstage"),
              ("pipeline_stage", "sales_stage", "opportunity_stage", "current_stage", "deal_phase")),
    "status": (("status", "outcome", "status_type"),
               ("result", "deal_status", "opportunity_status", "won_lost", "win_loss", "closed_status",
                "deal_outcome")),
    "loss_reason": (("loss_reason", "lost_reason", "closed_lost_reason"),
                    ("reason_lost", "why_lost", "loss_cause", "lost_because")),
    "segment": (("segment", "market_segment", "customer_segment"),
                ("sales_segment", "segment_name", "size_segment", "customer_size")),
    "industry": (("industry", "vertical"), ("sector", "industry_name", "market_vertical", "industry_group")),
    "email": (("email", "email_address", "contact_email"), ("e_mail", "work_email", "mail", "business_email")),
    "title": (("title", "job_title"), ("role", "position", "job_role", "contact_title", "job")),
    "employees": (("employees", "headcount", "employee_count"),
                  ("staff", "staff_count", "fte", "ftes", "number_of_employees", "employee_number")),
    "seats": (("seats", "seat_count", "licenses", "quantity"),
              ("licences", "license_count", "licence_count", "users", "user_count", "units", "qty")),
    "renewal_date": (("renewal_date", "next_renewal", "next_renewal_date"),
                     ("renews_on", "renewal_due", "renewal_on", "next_renewal_on")),
    "start_date": (("start_date", "contract_start", "subscription_start"),
                   ("started_on", "start_on", "service_start", "begin_date", "commencement_date")),
    "end_date": (("end_date", "contract_end", "subscription_end", "expiry_date", "expiration_date"),
                 ("ends_on", "end_on", "expires_on", "expiry", "term_end", "service_end")),
    "invoice_date": (("invoice_date", "invoiced_date", "issue_date"),
                     ("invoiced", "invoiced_on", "billed_on", "bill_date", "date_invoiced", "issued_on")),
    "due_date": (("due_date", "payment_due_date"), ("due", "due_on", "payment_due", "date_due")),
    "paid_date": (("paid_date", "payment_date", "date_paid"), ("paid_on", "settled_on", "payment_received")),
    "discount": (("discount", "discount_pct", "discount_percent"),
                 ("discount_rate", "disc_pct", "discount_given", "discount_percentage")),
    "source": (("lead_source", "source", "original_source"),
               ("acquisition_channel", "marketing_channel", "lead_channel", "source_channel", "lead_origin")),
    "currency": (("currency", "currency_code"), ("ccy", "curr", "deal_currency_iso")),
    "month": (("month", "period_month", "usage_month"), ("billing_month", "month_start", "yyyy_mm", "period_start")),
}
ANCHOR = {}
for _c, (_anchors, _) in CONCEPTS.items():
    for _a in _anchors:
        ANCHOR.setdefault(_a, _c)

# role in the company profile -> the table names scripts use for that kind of file
ROLE_TABLES = {
    "pipeline": {"opportunities", "opportunity", "deals", "deal", "opps", "pipeline", "open_deals"},
    "closed_deals": {"opportunities", "opportunity", "deals", "deal", "opps", "closed_deals", "lost", "won",
                     "lost_deals", "bookings"},
    "leads": {"leads", "lead", "prospects"},
    "accounts": {"accounts", "account", "customers", "prospects"},
    "customers": {"customers", "customer", "accounts", "contracts"},
    "contracts": {"contracts", "contract"},
    "billing": {"invoices", "invoice", "billing", "payments"},
    "usage": {"usage", "signals", "adoption", "signals_long"},
    "tickets": {"tickets", "support"},
    "projects": {"projects", "project"},
    "quote_lines": {"quote_lines", "lines", "quotes"},
    "catalogue": {"catalogue", "catalog", "price_book", "book"},
    "calls": {"calls", "notes", "activities"},
}


def concept_of(names):
    """The concept of the first of these names some concept anchors, else None."""
    for n in names:
        c = ANCHOR.get(n)
        if c:
            return c
    return None


def field_concept(field, names):
    """A field's concept, from its key or its primary (first) name only."""
    return concept_of([field, *names[:1]])


def _is_table(d):
    return isinstance(d, dict) and d and all(isinstance(v, list) for v in d.values())


def _widen_table(table, name, mapping):
    claimed = set(table) | {n for names in table.values() for n in names}
    concepts = {field: field_concept(field, names) for field, names in table.items()}
    for field, names in table.items():
        c = concepts[field]
        if not c:
            continue
        for syn in CONCEPTS[c][1]:
            if syn not in claimed:
                names.append(syn)
                claimed.add(syn)
    for canon, header in mapping_for(mapping, name).items():
        h = norm(header)
        targets = [f for f in table if f == canon] or [f for f, c in concepts.items() if c == canon]
        if not h or len(targets) != 1:
            continue   # a canonical name no field of this table holds, or two that would both claim it
        for other, names in table.items():
            if other != targets[0] and h in names:
                names.remove(h)
        names = table[targets[0]]
        if h in names:
            names.remove(h)
        names.insert(1 if names else 0, h)


def widen(aliases, table=None, profile=None):
    """Add the shared synonyms and the mapping file to a script's alias table, in place; returns it.
    aliases is {field: [names]} (give table= its kind) or {kind: {field: [names]}}."""
    mapping = load_mapping(profile)
    if _is_table(aliases):
        _widen_table(aliases, table, mapping)
    else:
        for kind, sub in aliases.items():
            if _is_table(sub):
                _widen_table(sub, kind, mapping)
    return aliases


def profile_path(explicit=None):
    p = explicit or os.environ.get(PROFILE_ENV) or (PROFILE_PATH if os.path.isfile(PROFILE_PATH) else None)
    return p if p and os.path.isfile(p) else None


def load_mapping(profile=None):
    """[(role, {canonical: header})] from the company profile, or [] when there is none or it can't be read.
    A broken profile never stops a skill: the intake's own check reports it."""
    p = profile if isinstance(profile, dict) else None
    if p is None:
        path = profile_path(profile)
        if not path:
            return []
        try:
            with open(path, encoding="utf-8") as fh:
                p = json.load(fh)
        except (OSError, ValueError):
            return []
    out = []
    for entry in (p.get("data") or []) if isinstance(p, dict) else []:
        if isinstance(entry, dict) and isinstance(entry.get("columns"), dict):
            cols = {str(k): str(v) for k, v in entry["columns"].items() if isinstance(v, str) and v.strip()}
            out.append((str(entry.get("role") or ""), cols))
    return out


def mapping_for(mapping, table):
    """{canonical: header} for one script table. A flat table (no kind) takes every entry; an entry whose role
    doesn't feed this table is skipped, so a leads file's id mapping never lands on a deals table."""
    out = {}
    for role, cols in mapping:
        if table is None or not role or table in ROLE_TABLES.get(role, {table}):
            for k, v in cols.items():
                out.setdefault(k, v)
    return out
