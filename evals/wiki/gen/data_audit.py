"""revops-crm-data-audit cases, keyed to the RevOps wiki (data model, account hierarchy, duplicates)."""
from _lib import write_case

PREFIX = "DA"
SKILL = "revops-crm-data-audit"
CMD = ("{py} {skill}/scripts/data_audit.py --opportunities {input}/opportunities.csv --accounts {input}/accounts.csv "
       "--contacts {input}/contacts.csv --users {input}/users.csv --stages {input}/stages.csv "
       "--contact-roles {input}/contact_roles.csv --as-of 2026-11-30 --out {out}")

USERS = [["user_id", "name", "active", "role"],
         ["U01", "Mara Quell", "true", "Account Executive"],
         ["U02", "Tobin Arkwright", "true", "Account Executive"],
         ["U03", "Ilse Varden", "true", "Account Executive"]]

STAGES = [["stage", "order", "probability", "is_closed", "is_won", "required_fields"],
          ["Discovery", "1", "10", "false", "false", ""],
          ["Evaluation", "2", "30", "false", "false", ""],
          ["Proposal", "3", "60", "false", "false", ""],
          ["Negotiation", "4", "80", "false", "false", ""],
          ["Closed Won", "5", "100", "true", "true", ""],
          ["Closed Lost", "6", "0", "true", "false", ""]]

ACC_H = ["account_id", "account_name", "website", "parent_id", "owner", "country", "type", "size_band", "industry",
         "employees", "annual_revenue", "created_date"]
OPP_H = ["opportunity_id", "opportunity_name", "account_id", "owner", "stage", "amount", "close_date", "created_date",
         "last_activity_date", "last_modified_date", "stage_entered_date", "next_step", "next_step_date", "is_closed",
         "is_won", "probability", "push_count", "loss_reason"]
CON_H = ["contact_id", "first_name", "last_name", "email", "account_id", "owner", "last_activity_date", "email_status",
         "email_opt_out", "do_not_call", "created_date"]

ACCOUNTS = [
    ("A001", "Brindlecove Systems", "brindlecove.example", "U01", "US", "Customer", "Mid-market", "Software", "420", "61000000"),
    ("A002", "Quorvex Analytics", "quorvex.example", "U02", "US", "Prospect", "SMB", "Analytics", "85", "9000000"),
    ("A003", "Halvenmoor Logistics", "halvenmoor.example", "U03", "GB", "Customer", "Enterprise", "Logistics", "2300", "410000000"),
    ("A004", "Tessaline Health", "tessaline.example", "U01", "US", "Prospect", "Mid-market", "Healthcare", "610", "88000000"),
    ("A005", "Ommaroy Retail", "ommaroy.example", "U02", "DE", "Customer", "Enterprise", "Retail", "5100", "900000000"),
    ("A006", "Pellucid Robotics", "pellucidrobotics.example", "U03", "US", "Prospect", "SMB", "Manufacturing", "140", "21000000"),
]
FIRST = ["Ada", "Bram", "Cleo", "Dov", "Esme", "Fitz", "Greer", "Hollis", "Ines", "Jory", "Kesh", "Lark"]
LAST = ["Ashdown", "Brenner", "Calloway", "Dunmore", "Ellery", "Faraday", "Gillam", "Hartwell", "Ivers", "Jessup",
        "Kettering", "Lumley"]


def acc_rows(accounts, parents=None):
    parents = parents or {}
    rows = [ACC_H]
    for aid, name, dom, own, ctry, typ, band, ind, emp, rev in accounts:
        rows.append([aid, name, "https://www." + dom, parents.get(aid, ""), own, ctry, typ, band, ind, emp, rev,
                     "2024-03-04"])
    return rows


def opp_rows(accounts):
    """Two deals per account: one won last quarter, one open and healthy (recent activity, next step, future date)."""
    rows = [OPP_H]
    stages = ["Discovery", "Evaluation", "Proposal", "Negotiation"]
    probs = {"Discovery": "10", "Evaluation": "30", "Proposal": "60", "Negotiation": "80"}
    for i, a in enumerate(accounts):
        aid, name, own = a[0], a[1], a[3]
        amt = str(24000 + 6000 * i)
        rows.append([f"O{2 * i + 1:03d}", f"{name} - platform", aid, own, "Closed Won", amt, "2026-09-18", "2026-05-11",
                     "2026-09-18", "2026-09-18", "2026-09-18", "", "", "true", "true", "100", "0", ""])
        st = stages[i % 4]
        rows.append([f"O{2 * i + 2:03d}", f"{name} - expansion", aid, own, st, str(18000 + 4000 * i), "2027-01-29",
                     "2026-10-05", "2026-11-24", "2026-11-24", "2026-11-02", "Pricing review with buyer", "2026-12-04",
                     "false", "false", probs[st], "0", ""])
    return rows


def contacts_and_roles(accounts):
    cons, roles = [CON_H], [["opportunity_id", "contact_id", "role"]]
    k = 0
    for i, a in enumerate(accounts):
        aid, dom, own = a[0], a[2], a[3]
        ids = []
        for j in range(2):
            fn, ln = FIRST[k % 12], LAST[(k * 5 + 3) % 12]
            cid = f"C{k + 1:03d}"
            cons.append([cid, fn, ln, f"{fn.lower()}.{ln.lower()}@{dom}", aid, own, "2026-11-20", "valid", "false",
                         "false", "2025-02-10"])
            ids.append(cid)
            k += 1
        for o in (f"O{2 * i + 1:03d}", f"O{2 * i + 2:03d}"):
            roles.append([o, ids[0], "Decision Maker"])
            roles.append([o, ids[1], "Champion"])
    return cons, roles


def base_inputs(accounts=ACCOUNTS, parents=None):
    cons, roles = contacts_and_roles(accounts)
    return {"accounts.csv": acc_rows(accounts, parents), "opportunities.csv": opp_rows(accounts),
            "contacts.csv": cons, "contact_roles.csv": roles, "users.csv": USERS, "stages.csv": STAGES}


HIER = {"page": "connective/data-model.md", "sources": ["operator"]}
HIER_FM = {"page": "failure-modes/account-hierarchy-missing.md", "sources": ["operator", "unsourced"]}


def build():
    n = 0
    # 01: clean control
    write_case("DA-01-clean-control", SKILL, "A small, complete CRM export with nothing wrong", CMD, base_inputs(), {
        "kind": "control", "polarity": "noflag",
        "expected": "No issues: every deal has an owner, account, amount, future close date, next step, recent "
                    "activity and two contact roles; accounts and contacts are unique and owned by active users.",
        "derivation": "The data model page lists what a healthy record set looks like (each record owned, linked, "
                      "no duplicates). Every record here meets it, so any issue is over-flagging.",
        "wiki": [HIER, {"page": "metrics/duplicate-record-rate.md", "sources": ["unsourced"]}],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "issues.csv", "op": "count_eq", "value": 0,
                    "why": "clean export: no issue rows at all"}]})
    n += 1

    # 02: child account with its own owner (P0)
    accs = list(ACCOUNTS) + [
        ("A007", "Halvenmoor Logistics - Nordic Freight", "nordic.halvenmoor.example", "U01", "SE", "Customer",
         "Enterprise", "Logistics", "380", "52000000"),
        ("A008", "Halvenmoor Logistics - Cold Chain", "coldchain.halvenmoor.example", "U02", "GB", "Prospect",
         "Enterprise", "Logistics", "240", "31000000")]
    write_case("DA-02-child-own-owner", SKILL, "Child accounts under a parent, each buying on its own with its own owner",
               CMD, base_inputs(accs, {"A007": "A003", "A008": "A003"}), {
        "kind": "target", "polarity": "noflag",
        "expected": "No account_hierarchy issue for A007 or A008. A child account (a buying unit with its own "
                    "subscription and opportunities) owned by someone other than the parent's owner is a legitimate "
                    "design, not a defect; at most a low-severity review note.",
        "derivation": "connective/data-model.md, Account hierarchies: 'Each child can have its own contract, renewal "
                      "date, owner and opportunities.' [^operator: Operator interviews, 2026-12-10 and 2026-12-11]. "
                      "account-hierarchy-missing.md treats a child that buys on its own as a written exception, not "
                      "an error. A007/A008 have their own deals, so different owners are expected.",
        "wiki": [HIER, HIER_FM],
        "gap_p0": "data-audit P0: child-owner flag (child with its own owner flagged as a defect, users told to reassign)",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "issues.csv", "where": {"check": "account_hierarchy"},
                    "where_in": {"record_id": ["A007", "A008"], "severity": ["medium", "high"]}, "op": "absent",
                    "why": "no medium/high hierarchy defect on a child that owns its own deals"},
                   {"type": "text", "file": "prevention_rules.md",
                    "regex": r"update (the )?child (account )?owners", "op": "absent",
                    "why": "no prevention rule telling admins to force child owners to follow the parent"}]})
    n += 1

    # 03: true duplicate by domain (true positive, mutant target)
    accs = list(ACCOUNTS) + [("A009", "Quorvex Analytics Inc.", "quorvex.example", "U02", "US", "Prospect", "SMB",
                              "Analytics", "85", "9000000")]
    inp = base_inputs(accs)
    write_case("DA-03-duplicate-domain", SKILL, "The same company entered twice under one domain", CMD, inp, {
        "kind": "target", "polarity": "flag",
        "expected": "A002 and A009 (same domain quorvex.example, same country, same name apart from 'Inc.') are "
                    "reported as duplicate accounts.",
        "derivation": "metrics/duplicate-record-rate.md: matching key is 'domain for accounts' [^hsobj: HubSpot "
                      "Knowledge Base], plus name and country where subsidiaries share a domain; two prospect accounts "
                      "on one domain and country with the same name are one company. "
                      "Expected surplus = group of 2 minus one survivor = 1.",
        "wiki": [{"page": "metrics/duplicate-record-rate.md", "sources": ["hsobj", "unsourced"]}, HIER],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "issues.csv", "where": {"check": "duplicate_account"},
                    "where_in": {"record_id": ["A002", "A009"]}, "op": "count_ge", "value": 1,
                    "why": "the duplicate pair is found"},
                   {"type": "csv", "file": "issues.csv", "where": {"check": "duplicate_account"},
                    "where_in": {"record_id": ["A001", "A003", "A004", "A005", "A006"]}, "op": "absent",
                    "why": "no other account is caught up in it"}]})
    n += 1

    # 04: PLG lens: sign-up contacts left unlinked until matched
    inp = base_inputs()
    cons = inp["contacts.csv"]
    for j, (fn, ln, dom) in enumerate([("Rhea", "Solway", "gmail.com"), ("Otto", "Pemberly", "outlook.com"),
                                       ("Wren", "Castellan", "zephyrine.example"),
                                       ("Juno", "Mabry", "kelvarra.example")]):
        cons.append([f"S{j + 1:03d}", fn, ln, f"{fn.lower()}.{ln.lower()}@{dom}", "", "", "2026-11-26", "valid",
                     "false", "false", "2026-11-25"])
    write_case("DA-04-plg-unlinked-signups", SKILL,
               "Product-led: four product sign-up contacts not yet matched to an account", CMD, inp, {
        "kind": "lens", "polarity": "noflag",
        "expected": "The four sign-up contacts with no account are not reported as medium- or high-severity orphan "
                    "defects; in a product-led motion they are left unlinked until matched (a matching backlog, at "
                    "most a low note). No catch-all account should be proposed for them.",
        "derivation": "connective/data-model.md: 'product-led companies have sign-ups create contacts "
                      "automatically' [^posthog: PostHog CRM handbook] and, on catch-all accounts, 'Fix: leave them "
                      "unlinked until matched' [^ldv]. Under a sales-led lens a contact with no account is a defect; "
                      "under PLG it is expected.",
        "wiki": [{"page": "connective/data-model.md", "sources": ["posthog", "ldv"]},
                 {"page": "segments/plg.md", "sources": ["posthog"]}],
        "gap_p0": None,
        "weak": "The export carries no field saying the company is product-led; a fix may need a config switch, so "
                "a skill could reasonably keep flagging these without one. Contacts are also unowned, which a "
                "sales-led reading would flag.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "issues.csv", "where": {"object": "contact"},
                    "where_in": {"record_id": ["S001", "S002", "S003", "S004"], "severity": ["medium", "high"]},
                    "op": "absent", "why": "unmatched sign-ups are not medium/high defects"}]})
    n += 1

    # 05: owner leaving: open pipeline owned by an inactive user (true positive control on integrity)
    inp = base_inputs()
    inp["users.csv"] = USERS + [["U04", "Corwin Lathe", "false", "Account Executive"]]
    opps = inp["opportunities.csv"]
    opps[4][3] = "U04"   # O004 (open, Halvenmoor? no: A002 open deal) now owned by an inactive user
    write_case("DA-05-open-deal-inactive-owner", SKILL, "An open deal owned by a user who has left", CMD, inp, {
        "kind": "target", "polarity": "flag",
        "expected": "O004, an open deal owned by inactive user U04, is reported (orphan / inactive owner).",
        "derivation": "connective/data-model.md expects every record owned by an active person; "
                      "failure-modes/idle-owned-accounts.md treats pipeline sitting with someone who no longer works "
                      "it as a defect to reassign [^operator].",
        "wiki": [HIER, {"page": "failure-modes/idle-owned-accounts.md", "sources": ["operator"]}],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "issues.csv", "where": {"record_id": "O004"},
                    "contains": {"detail": "inactive"}, "op": "present"}]})
    n += 1
    return n
