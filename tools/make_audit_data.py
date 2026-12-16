#!/usr/bin/env python3
"""Generate simulated CRM exports for the revops-crm-data-audit skill. Every person, company, email and
number is invented; domains end in .example.

Writes only sample-data/crm_*.csv: opportunities, accounts, contacts, fields, users, stages,
contact_roles, plus the optional governance exports (below). Planted issues, so the audit has something real to find (record IDs are fixed):
  - duplicate accounts by domain (A0121) and by "Inc"/"Ltd" names (A0123, A0124); a same-domain
    record with a different name, a possible subsidiary (A0122); a same-domain, same-name record
    that is a Customer where the original is a Prospect, so "review, don't merge" (A0128);
  - closed-lost deals with blank or placeholder loss reasons (about a third of them);
  - contact hygiene: a malformed email (K0961), a role mailbox (K0962), a test record (K0963), an
    email at another company's domain (K0964), a hard bounce (K0965), a contact with no activity
    for 500 days (K0966); an email opt-out on duplicate contact K0902;
  - a stage whose probability is lower than the stage before it (Security Review);
  - duplicate contacts by email, with case differences (K0901-K0903);
  - open deals with no next step (O0010-O0015), past close dates (O0020-O0027), stale deals
    (O0030-O0037), repeat pushes (O0040-O0043), zero or blank amounts (O0045-O0048);
  - single-threaded late-stage deals (O0050-O0056); O0060 is late-stage with 2 roles (clean);
  - a deal entered twice (O0198 copies O0166's account, name and amount, close date 25 days later);
  - an inactive owner (U09) on deals O0065-O0067 and accounts A0060-A0062;
  - a deal with no account (O0070), contacts with no account (K0951-K0955);
  - lead_source with case and spelling variants and a high "Other" share;
  - unused fields (partner_region, legacy_segment), an underused one (competitor_notes) and a new
    empty field that must be skipped (renewal_owner);
  - 10 open stages, one barely used (Security Review), one named for a seller activity;
  - account hierarchy: a child with its own owner (A0125, a decoy: a child account may have its own
    owner, so it is flagged only when the config sets child_owner_follows_parent), a same-domain
    regional entity with no parent (A0126), and a clean child (A0127).

Governance exports, in their own files so the files above (and examples/data-audit, built from them) don't
change. Pass crm_fields_governance.csv as --fields and crm_accounts_governance.csv as --accounts:
  - crm_fields_governance.csv: the field list plus description and last_used. Planted: no description on
    economic_buyer, partner_region and forecast_category; Segment repeats Legacy Segment, Competitor 2 repeats
    Competitor; lead_source offers "Other"; type not written since 2025-06-30. Decoys: Billing / Shipping
    Country, Competitor Notes, a "Other Partner" tier value, title last written 319 days ago, a new field;
  - crm_accounts_governance.csv: the accounts plus parent_name. Planted: A0070 names A0001 as parent with no
    link; A0071 names a parent that isn't in the export. Decoys: A0127 (linked), A0005 (names itself);
  - crm_automations.csv: planted untested changes (Renewal opportunity on close, Route web leads, Old stage
    alert, switched off), departed owners (U09, U10) and an owner not in the user list; decoys with a change
    record or a test, and Legacy territory sync, whose last change is older than 90 days;
  - crm_automation_runs.csv (2026-08-15 to 2026-11-30): Renewal opportunity on close fails 4 of 6 runs in the
    last 7 days; Account enrichment and Legacy territory sync are idle. Decoys: Push counter's error is older
    than 7 days; validation blocks and "condition not met" skips aren't failures; Old stage alert is off;
  - crm_stage_requirements.csv: Technical Evaluation and Negotiation have no required fields or exit criteria;
    Business Case's requirement is only shown; On hold is a status; Demo is a seller activity. Decoys:
    Proposal Sent (already flagged by stage design), Awaiting Signature (not a status).

Standard library only. Deterministic: same seed, same files.

    python3 tools/make_audit_data.py [--out sample-data] [--seed 11]
"""

import argparse
import csv
import datetime as dt
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True   # don't leave a cache in the skill folder
sys.path.insert(0, os.path.join(HERE, "..", "skills", "revops-crm-data-audit", "scripts"))
from data_audit import jaro_winkler, norm_name  # noqa: E402

AS_OF = dt.date(2026, 11, 30)
SYL = ["bram", "cor", "dell", "fen", "gar", "hol", "isk", "jun", "kel", "lum", "mar", "nor", "orb", "pel",
       "quin", "ros", "sal", "tor", "ulm", "ver", "wex", "yar", "zan", "ash", "bel", "cal", "dov", "eth"]
END = ["ly", "io", "ware", "labs", "base", "flow", "stack", "hq", "works", "grid", "point", "path"]
FIRST = ["Ari", "Bex", "Cato", "Dara", "Elin", "Fenn", "Galo", "Hale", "Ines", "Joro", "Kiva", "Lark", "Mio",
         "Nell", "Oro", "Pim", "Quil", "Rue", "Sol", "Tam", "Uma", "Vey", "Wren", "Yeso", "Zuri"]
STAGES = [  # name, order, probability, required fields from this stage
    ("Discovery", 1, 10, ""), ("Qualification", 2, 20, "amount"), ("Needs Analysis", 3, 30, "next_step"),
    ("Technical Evaluation", 4, 40, ""), ("Business Case", 5, 50, "economic_buyer"),
    ("Proposal Sent", 6, 60, ""), ("Security Review", 7, 55, ""), ("Negotiation", 8, 75, ""),
    ("Legal Review", 9, 85, ""), ("Awaiting Signature", 10, 90, "")]
LEAD_SOURCES = ["Inbound", "Outbound", "Partner", "Event", "Webinar", "Other"]
INDUSTRIES = ["Fintech", "Healthtech", "SaaS", "Logistics", "Manufacturing", "E-commerce"]
COUNTRIES = ["US", "US", "US", "GB", "DE", "CA"]
SUFFIX = ["", "", " Inc", " Ltd", " GmbH", " LLC"]


def stems(rng, n):
    out, cleaned = [], []
    while len(out) < n:
        s = rng.choice(SYL).capitalize() + rng.choice(SYL) + rng.choice(END)
        c = norm_name(s)
        if all(jaro_winkler(c, x) < 0.88 for x in cleaned):
            out.append(s)
            cleaned.append(c)
    return out


def person(rng, used):
    while True:
        f, l = rng.choice(FIRST), rng.choice(SYL).capitalize() + rng.choice(["by", "den", "ford", "ley", "ton"])
        if (f, l) not in used:
            used.add((f, l))
            return f, l


def day(offset):
    return (AS_OF + dt.timedelta(days=offset)).isoformat()


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def users():
    rows = []
    for i in range(1, 11):
        rows.append({"user_id": f"U{i:02d}", "name": f"Rep {SYL[i].capitalize()}{SYL[i + 10]}",
                     "role": "Account Executive" if i <= 8 else "Former AE", "active": "true" if i <= 8 else "false"})
    return rows


def accounts(rng):
    names = stems(rng, 125)
    rows = []
    for i in range(1, 121):
        stem = names[i - 1]
        dom = stem.lower() + ".example"
        site = rng.choice([dom, "https://" + dom, "https://www." + dom + "/", "www." + dom])
        suffix = rng.choice(SUFFIX)
        if i in (7, 20):
            suffix = " Inc" if i == 7 else " Ltd"
        rows.append({"account_id": f"A{i:04d}", "account_name": stem + suffix, "website": site, "parent_id": "",
                     "owner": f"U0{rng.randint(1, 8)}", "country": rng.choice(COUNTRIES),
                     "industry": rng.choice(INDUSTRIES), "employees": rng.randint(20, 3000), "legacy_segment": "",
                     "created_date": day(-rng.randint(200, 1500))})
    by = {r["account_id"]: r for r in rows}
    for k in (60, 61, 62):
        by[f"A{k:04d}"]["owner"] = "U09"
    by["A0040"]["country"] = "US"
    for child, parent in ((81, 80), (83, 82), (85, 84), (87, 86), (89, 88), (91, 90), (93, 92), (95, 94)):
        by[f"A{child:04d}"]["parent_id"] = f"A{parent:04d}"   # clean children: same owner as the parent
        by[f"A{child:04d}"]["owner"] = by[f"A{parent:04d}"]["owner"]

    def extra(i, **kw):
        base = {"account_id": f"A{i:04d}", "account_name": "", "website": "", "parent_id": "", "owner": "U01",
                "country": "US", "industry": rng.choice(INDUSTRIES), "employees": rng.randint(20, 3000),
                "legacy_segment": "", "created_date": day(-rng.randint(30, 300))}
        base.update(kw)
        rows.append(base)

    def dom(i):
        return names[i - 1].lower() + ".example"

    a5, a12 = by["A0005"], by["A0012"]
    extra(121, account_name=names[4], website="https://www." + dom(5) + "/about", owner=a5["owner"],
          country=a5["country"])
    extra(122, account_name=names[11] + " Payments", website="http://" + dom(12) + "/contact", owner=a12["owner"],
          country=a12["country"])
    extra(123, account_name=names[6] + " Ltd", website="", owner=by["A0007"]["owner"])
    extra(124, account_name=names[19] + " Limited", website="", owner=by["A0020"]["owner"])
    other = "U02" if by["A0030"]["owner"] != "U02" else "U03"
    extra(125, account_name=names[120] + " Europe", website=names[120].lower() + ".example", parent_id="A0030",
          owner=other, country="DE")
    extra(126, account_name=names[39] + " GmbH", website="https://de." + dom(40), owner=by["A0040"]["owner"],
          country="DE")
    extra(127, account_name=names[121] + " Asia", website=names[121].lower() + ".example", parent_id="A0050",
          owner=by["A0050"]["owner"], country="CA")
    a10 = by["A0010"]   # built by hand: extra() would draw from the main random stream
    rows.append({**a10, "account_id": "A0128", "account_name": names[9], "website": "https://" + dom(10),
                 "parent_id": "", "created_date": day(-90)})
    # account type, from a separate generator so the main random stream is unchanged
    side = random.Random(7001)
    for r in rows:
        r["type"] = side.choice(["Customer", "Prospect", "Prospect"])
    for dup, src in (("A0121", "A0005"), ("A0122", "A0012"), ("A0123", "A0007"), ("A0124", "A0020"),
                     ("A0128", "A0010")):
        d, o = next(r for r in rows if r["account_id"] == dup), by[src]
        d["employees"], d["type"] = o["employees"], o["type"]
    by["A0010"]["type"] = "Prospect"
    next(r for r in rows if r["account_id"] == "A0128")["type"] = "Customer"
    return rows, names


def contacts(rng, accs):
    used, rows, n = set(), [], 0
    by_acc = {}
    for a in accs:
        dom = a["website"].replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
        if not dom or a["account_id"] > "A0127":   # later additions get no contacts (keeps the stream stable)
            continue
        for _ in range(3):
            n += 1
            f, l = person(rng, used)
            cid = f"K{n:04d}"
            rows.append({"contact_id": cid, "first_name": f, "last_name": l,
                         "email": f"{f.lower()}.{l.lower()}@{dom}", "phone": f"+1-555-01{rng.randint(0, 99):02d}",
                         "account_id": a["account_id"], "owner": a["owner"], "title": rng.choice(
                             ["Finance Lead", "Controller", "Ops Manager", "VP Finance", "Analyst"]),
                         "created_date": day(-rng.randint(20, 900))})
            by_acc.setdefault(a["account_id"], []).append(cid)
    by_id = {r["contact_id"]: r for r in rows}
    for k, src in zip((901, 902, 903), ("K0004", "K0031", "K0077")):
        s = by_id[src]
        rows.append({**s, "contact_id": f"K{k:04d}", "email": s["email"].upper() if k == 901 else
                     s["email"].capitalize(), "created_date": day(-rng.randint(5, 60))})
    for k in range(951, 956):
        f, l = person(rng, used)
        rows.append({"contact_id": f"K{k:04d}", "first_name": f, "last_name": l,
                     "email": f"{f.lower()}.{l.lower()}@unattached.example", "phone": "", "account_id": "",
                     "owner": "U03", "title": "Analyst", "created_date": day(-rng.randint(5, 200))})
    # activity, email status and opt-out from a separate generator (main stream unchanged)
    side = random.Random(7002)
    for r in rows:
        r["last_activity_date"] = day(-side.randint(1, 300))
        r["email_status"] = "Valid"
        r["email_opt_out"] = "false"
    next(r for r in rows if r["contact_id"] == "K0902")["email_opt_out"] = "true"

    def site(aid):
        w = next(a for a in accs if a["account_id"] == aid)["website"]
        return w.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
    d10, d11 = site("A0010"), site("A0011")
    plants = [("K0961", "Oro", "Quinby", "oro.quinby." + d10, {}),            # no @
              ("K0962", "", "", "info@" + d10, {}),                          # role mailbox
              ("K0963", "Test", "Contact", "test.contact@" + d10, {}),       # junk
              ("K0964", "Pim", "Ashley", "pim.ashley@" + d11, {}),           # another account's domain
              ("K0965", "Rue", "Calden", "rue.calden@" + d10, {"email_status": "Hard bounce"}),
              ("K0966", "Sol", "Dovford", "sol.dovford@" + d10, {"last_activity_date": day(-500)})]
    for cid, f, l, e, kw in plants:
        rows.append({"contact_id": cid, "first_name": f, "last_name": l, "email": e, "phone": "",
                     "account_id": "A0010", "owner": "U01", "title": "Analyst", "created_date": day(-400),
                     "last_activity_date": day(-30), "email_status": "Valid", "email_opt_out": "false", **kw})
    return rows, by_acc


def opportunities(rng, accs, names, by_acc):
    acc_ids = [a["account_id"] for a in accs if a["account_id"] <= "A0120" and a["owner"] != "U09"]
    common = [s for s in STAGES if s[0] != "Security Review"]
    rows, roles = [], []
    for i in range(1, 401):
        oid = f"O{i:04d}"
        acc = rng.choice(acc_ids)
        is_open = i <= 260
        if is_open:
            st = rng.choice(common)
        else:
            st = (("Closed Won", 11, 100, "") if rng.random() < 0.4 else ("Closed Lost", 12, 0, ""))
        o = {"opportunity_id": oid, "opportunity_name": f"{names[int(acc[1:]) - 1]} - "
             + rng.choice(["New business", "Expansion", "Renewal"]),
             "account_id": acc, "owner": f"U0{rng.randint(1, 8)}", "stage": st[0],
             "amount": rng.randrange(5000, 150000, 500), "close_date": day(rng.randint(5, 120)),
             "created_date": day(-rng.randint(10, 200)), "last_activity_date": day(-rng.randint(0, 20)),
             "stage_entered_date": day(-rng.randint(8, 24)), "next_step": rng.choice(
                 ["Demo with finance team", "Send security pack", "Pricing call", "Pilot kickoff", "Exec sponsor call"]),
             "next_step_date": day(rng.randint(1, 14)), "is_closed": "false", "is_won": "false", "push_count":
             rng.randint(0, 2), "lead_source": rng.choice(LEAD_SOURCES[:5]) if rng.random() > 0.3 else "Other",
             "type": rng.choice(["New business", "Expansion", "Renewal"]),
             "forecast_category": rng.choice(["Pipeline", "Best case", "Commit"]),
             "economic_buyer": rng.choice(["CFO", "VP Finance", "Controller"]), "partner_region": "",
             "competitor_notes": "", "renewal_owner": ""}
        if not is_open:
            o.update({"close_date": day(-rng.randint(5, 700)), "created_date": day(-rng.randint(400, 900)),
                      "is_closed": "true", "is_won": "true" if st[0] == "Closed Won" else "false",
                      "next_step": "", "next_step_date": "", "last_activity_date": day(-rng.randint(5, 700))})
        rows.append(o)
    by = {r["opportunity_id"]: r for r in rows}

    def setp(k, **kw):
        by[f"O{k:04d}"].update(kw)

    def stage(name):
        return name

    for k in range(10, 16):
        setp(k, stage=rng.choice(["Needs Analysis", "Technical Evaluation", "Negotiation"]), next_step="",
             next_step_date="")
    for k in range(20, 28):
        setp(k, close_date=day(-rng.randint(10, 90)))
    for k in range(30, 37):
        setp(k, last_activity_date=day(-rng.randint(45, 120)))
    setp(37, stage="Technical Evaluation", stage_entered_date=day(-300))
    for k in range(40, 44):
        setp(k, push_count=rng.randint(3, 5))
    for k in range(45, 49):
        setp(k, stage=rng.choice(["Qualification", "Business Case"]), amount=0 if k % 2 else "")
    for k in range(50, 57):
        setp(k, stage=rng.choice(["Business Case", "Negotiation", "Legal Review", "Awaiting Signature"]))
    setp(60, stage="Negotiation")
    for k in range(65, 68):
        setp(k, owner="U09")
    setp(70, account_id="")
    for k in range(75, 78):
        setp(k, stage="Business Case", economic_buyer="")
    setp(80, stage=stage("Security Review"))
    for k, v in zip(range(90, 97), ["webinar", "WEBINAR", "inbound", "Outbund", "Partner ", "Unknown", "Event"]):
        setp(k, lead_source=v.strip() if k == 94 else v)
    setp(94, lead_source="partner")
    for k in range(300, 312):  # a few rows fill competitor_notes: 12 of 400 = 3%, underused
        setp(k, competitor_notes=rng.choice(["Evaluating a spreadsheet build", "Incumbent tool renewal due"]))
    setp(100, stage="Negotiation", lead_source="Inbound")
    src = by["O0166"]   # the same deal entered twice, under a second ID
    setp(198, account_id=src["account_id"], opportunity_name=src["opportunity_name"], amount=src["amount"],
         close_date=(dt.date.fromisoformat(src["close_date"]) + dt.timedelta(days=25)).isoformat())
    # contact roles: 2-3 per open deal, fewer on the planted single-threaded ones
    all_contacts = [c for cs in by_acc.values() for c in cs]
    for o in rows:
        k = int(o["opportunity_id"][1:])
        pool = by_acc.get(o["account_id"]) or all_contacts
        if o["is_closed"] == "true":
            n = rng.randint(1, 2)
        elif 50 <= k <= 55:
            n = 1
        elif k == 56:
            n = 0
        else:
            n = rng.choice([2, 2, 3])
        for c in rng.sample(pool, min(n, len(pool))):
            roles.append({"opportunity_id": o["opportunity_id"], "contact_id": c,
                          "role": rng.choice(["Champion", "Economic Buyer", "Evaluator", "User"])})
    return rows, roles


def fields():
    F = []

    def add(obj, name, label, typ, req="false", created="2022-03-01", values="", owner="RevOps",
            source="CRM", used=3):
        F.append({"object": obj, "field": name, "label": label, "type": typ, "required": req, "created_date": created,
                  "picklist_values": values, "owner": owner, "source_system": source, "used_in_reports": used})

    add("Opportunity", "opportunity_id", "Opportunity ID", "id", "true")
    add("Opportunity", "opportunity_name", "Opportunity Name", "text", "true")
    add("Opportunity", "account_id", "Account", "lookup", "true")
    add("Opportunity", "owner", "Owner", "lookup", "true", owner="Sales Ops")
    add("Opportunity", "stage", "Stage", "stage", "true", owner="Sales Ops")
    add("Opportunity", "amount", "Amount", "currency", owner="Finance")
    add("Opportunity", "close_date", "Close Date", "date", "true", owner="Sales Ops")
    add("Opportunity", "created_date", "Created Date", "date", "true", source="CRM system")
    add("Opportunity", "last_activity_date", "Last Activity", "date", source="Email and calendar sync")
    add("Opportunity", "next_step", "Next Step", "text", owner="Sales Ops")
    add("Opportunity", "next_step_date", "Next Step Date", "date", owner="Sales Ops")
    add("Opportunity", "push_count", "Close Date Push Count", "number", source="Scheduled flow")
    add("Opportunity", "lead_source", "Lead Source", "picklist", values=";".join(LEAD_SOURCES), owner="Marketing Ops")
    add("Opportunity", "type", "Type", "picklist", values="New business;Expansion;Renewal")
    add("Opportunity", "forecast_category", "Forecast Category", "picklist", values="Pipeline;Best case;Commit;Omitted",
        owner="Sales Ops")
    add("Opportunity", "economic_buyer", "Economic Buyer", "text", owner="")
    add("Opportunity", "partner_region", "Partner Region", "text", created="2023-02-01", owner="", used=0)
    add("Opportunity", "competitor_notes", "Competitor Notes", "long text", created="2022-06-01", source="", used=0)
    add("Opportunity", "renewal_owner", "Renewal Owner", "lookup", created="2026-10-01", owner="CS Ops", used=0)
    add("Account", "account_id", "Account ID", "id", "true")
    add("Account", "account_name", "Account Name", "text", "true")
    add("Account", "website", "Website", "url", source="Enrichment provider")
    add("Account", "parent_id", "Parent Account", "lookup")
    add("Account", "owner", "Account Owner", "lookup", "true", owner="Sales Ops")
    add("Account", "country", "Billing Country", "text", source="Enrichment provider")
    add("Account", "industry", "Industry", "picklist", values=";".join(INDUSTRIES), source="Enrichment provider")
    add("Account", "employees", "Employees", "number", source="Enrichment provider")
    add("Account", "legacy_segment", "Legacy Segment", "picklist", created="2021-01-15", values="Startups;MM;ENT",
        owner="", source="", used=0)
    add("Contact", "contact_id", "Contact ID", "id", "true")
    add("Contact", "email", "Email", "email", "true", owner="Marketing Ops")
    add("Contact", "first_name", "First Name", "text")
    add("Contact", "last_name", "Last Name", "text", "true")
    add("Contact", "phone", "Phone", "phone")
    add("Contact", "account_id", "Account", "lookup")
    add("Contact", "owner", "Contact Owner", "lookup")
    add("Contact", "title", "Title", "text", source="Enrichment provider")
    return F


FIELD_DESCRIPTIONS = {  # blank: a planted gap
    "opportunity_id": "Unique opportunity ID", "opportunity_name": "Account name and deal type",
    "account_id": "The account the deal is with", "owner": "Rep who owns the deal", "stage": "Buyer milestone reached",
    "amount": "Annual recurring value of the deal", "close_date": "Expected signature date",
    "created_date": "Date the deal was created", "last_activity_date": "Last logged email, call or meeting",
    "next_step": "Next agreed action with the buyer", "next_step_date": "Date of the next step",
    "push_count": "Times the close date moved out", "lead_source": "First-touch channel",
    "type": "New business, expansion or renewal", "forecast_category": "", "economic_buyer": "",
    "partner_region": "", "competitor_notes": "Free-text notes on competitors in the deal",
    "renewal_owner": "Who owns the renewal", "account_name": "Legal or trading name",
    "website": "Primary web domain, used to match leads", "parent_id": "The next account up in the hierarchy",
    "country": "Country of the billing address", "industry": "Industry from the enrichment provider",
    "employees": "Employee count from the enrichment provider", "legacy_segment": "Size band before 2023",
    "contact_id": "Unique contact ID", "email": "Work email; unique key for the person", "first_name": "First name",
    "last_name": "Last name", "phone": "Direct phone", "title": "Job title"}


def governance(accs):
    """The optional governance exports: richer field list and accounts, automations, their run log, stage
    requirements. Fixed rows, no randomness, so the main files are untouched."""
    F = fields()
    for f in F:
        f["description"] = FIELD_DESCRIPTIONS.get(f["field"], "")
        f["last_used"] = "2026-11-27"
    extra = [("Account", "segment", "Segment", "picklist", "SMB;Mid-market;Enterprise", "Size band from the ultimate parent"),
             ("Account", "shipping_country", "Shipping Country", "text", "", "Country of the shipping address"),
             ("Account", "tier", "Partner Tier", "picklist", "Gold;Silver;Other Partner", "Partner programme tier"),
             ("Opportunity", "competitor", "Competitor", "text", "", "Main competitor named by the buyer"),
             ("Opportunity", "competitor_2", "Competitor 2", "text", "", "Second competitor named by the buyer")]
    for obj, name, label, typ, values, desc in extra:
        F.append({"object": obj, "field": name, "label": label, "type": typ, "required": "false",
                  "created_date": "2023-04-01", "picklist_values": values, "owner": "RevOps", "source_system": "CRM",
                  "used_in_reports": 1, "description": desc, "last_used": "2026-11-20"})
    last = {"type": "2025-06-30", "title": "2026-01-15", "legacy_segment": "2024-05-02", "renewal_owner": "",
            "partner_region": "2023-03-10"}
    for f in F:
        if f["field"] in last and (f["object"], f["field"]) != ("Contact", "owner"):
            f["last_used"] = last[f["field"]]
    names = {a["account_id"]: a["account_name"] for a in accs}
    parents = {"A0070": names["A0001"], "A0071": "Holdfast Group Holdings", "A0127": names["A0050"],
               "A0005": "Roswexgrid"}
    acc_rows = [dict(a, parent_name=parents.get(a["account_id"], "")) for a in accs]
    autos = [  # name, object, type, active, last_modified, modified_by, owner, tested, change_record
        ("Renewal opportunity on close", "Opportunity", "flow", "true", "2026-11-12", "U02", "U02", "false", ""),
        ("Push counter", "Opportunity", "flow", "true", "2026-10-28", "U01", "U01", "true", "CHG-0412"),
        ("OPP-001 close date not in past", "Opportunity", "validation rule", "true", "2026-09-15", "U01", "U01",
         "true", "CHG-0398"),
        ("Lead source required on import", "Contact", "validation rule", "true", "2026-11-20", "U03", "U03", "",
         "CHG-0420"),
        ("Route web leads", "Lead", "flow", "true", "2026-11-25", "U04", "U04", "", ""),
        ("Legacy territory sync", "Account", "workflow", "true", "2025-12-01", "U09", "U09", "", ""),
        ("Old stage alert", "Opportunity", "workflow", "false", "2026-11-18", "U10", "U10", "", ""),
        ("Account enrichment", "Account", "flow", "true", "2026-06-10", "Integration User", "Integration User",
         "true", "CHG-0377")]
    auto_rows = [dict(zip(["name", "object", "type", "active", "last_modified", "modified_by", "owner", "tested",
                           "change_record"], a)) for a in autos]
    runs = []

    def ran(name, d, status):
        runs.append({"automation": name, "run_at": f"{d.isoformat()} 09:{len(runs) % 60:02d}", "status": status})
    start = dt.date(2026, 8, 15)
    for k in range((AS_OF - start).days + 1):
        d = start + dt.timedelta(days=k)
        recent = (AS_OF - d).days < 7
        if recent and d.weekday() < 6:
            ran("Renewal opportunity on close", d, "Error: required field missing" if k % 2 else "Success")
        elif d.weekday() == 2:
            ran("Renewal opportunity on close", d, "Success")
        if d.weekday() == 0:
            ran("Push counter", d, "Failed" if d == dt.date(2026, 10, 5) else "Success")
            ran("OPP-001 close date not in past", d, "Blocked by validation rule")
            ran("OPP-001 close date not in past", d, "Success")
        if d.weekday() in (1, 3):
            ran("Lead source required on import", d, "Success")
            ran("Route web leads", d, "Skipped: condition not met" if recent else "Success")
        if d.weekday() == 4 and recent is False:
            ran("Route web leads", d, "Completed")
        if d <= dt.date(2026, 8, 20):
            ran("Account enrichment", d, "Success")
    ran("Lead source required on import", dt.date(2026, 11, 29), "Success")
    reqs = [  # stage, required fields, exit criteria, control
        ("Discovery", "", "Buyer confirmed a problem worth solving and who owns it", ""),
        ("Qualification", "amount", "Budget range and decision process confirmed by the buyer", "hard block"),
        ("Needs Analysis", "next_step", "", "hard block"),
        ("Technical Evaluation", "", "", ""),
        ("Business Case", "economic_buyer", "Economic buyer agreed the business case", "shown on page"),
        ("Proposal Sent", "", "Buyer reviewed the proposal", ""),
        ("Security Review", "", "Security questionnaire approved", "warning"),
        ("Negotiation", "", "", ""),
        ("Legal Review", "", "Redlines agreed", ""),
        ("Awaiting Signature", "", "Signature date confirmed by the buyer", ""),
        ("On hold", "", "", ""),
        ("Demo", "", "", "")]
    req_rows = [dict(zip(["stage", "required_fields", "exit_criteria", "control"], r)) for r in reqs]
    return {"crm_fields_governance.csv": F, "crm_accounts_governance.csv": acc_rows, "crm_automations.csv": auto_rows,
            "crm_automation_runs.csv": runs, "crm_stage_requirements.csv": req_rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(HERE, "..", "sample-data"))
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    os.makedirs(a.out, exist_ok=True)
    accs, names = accounts(rng)
    cons, by_acc = contacts(rng, accs)
    opps, roles = opportunities(rng, accs, names, by_acc)
    side = random.Random(7003)   # loss reasons, separate from the main stream
    for o in opps:
        o["loss_reason"] = ""
        if o["stage"] == "Closed Lost":
            o["loss_reason"] = side.choice(["Price", "Timing", "Competitor", "No decision", "Missing feature",
                                            "", "Other", "n/a"])
    stages = [{"stage": s, "order": o, "probability": p, "is_closed": "false", "is_won": "false",
               "required_fields": r} for s, o, p, r in STAGES]
    stages += [{"stage": "Closed Won", "order": 11, "probability": 100, "is_closed": "true", "is_won": "true",
                "required_fields": ""},
               {"stage": "Closed Lost", "order": 12, "probability": 0, "is_closed": "true", "is_won": "false",
                "required_fields": ""}]
    files = {"crm_opportunities.csv": opps, "crm_accounts.csv": accs, "crm_contacts.csv": cons,
             "crm_fields.csv": fields(), "crm_users.csv": users(), "crm_stages.csv": stages,
             "crm_contact_roles.csv": roles}
    files.update(governance(accs))
    for name, rows in files.items():
        write(os.path.join(a.out, name), rows)
    print(json.dumps({"files": sorted(files), "rows": {k: len(v) for k, v in sorted(files.items())}}))


if __name__ == "__main__":
    main()
