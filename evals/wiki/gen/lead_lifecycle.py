"""revops-lead-lifecycle cases (round 2), keyed to the RevOps wiki: first touch, unassigned leads,
owned-account routing, product sign-ups (PLG lens), MQL acceptance, clean control."""
from _lib import write_case

PREFIX = "LL"
SKILL = "revops-lead-lifecycle"
AS_OF = "2026-12-01"

LH = ["lead_id", "email", "company", "domain", "account_id", "region", "created_at", "mql_at", "hand_raise", "tier",
      "source", "sourced_by", "intent", "lifecycle_stage", "lead_status", "owner", "assigned_at", "routing_rule",
      "first_touch_at", "first_touch_type", "accepted_at", "rejected_at", "reject_reason", "sql_at", "sqo_at",
      "disposition", "disposition_at", "disposition_reason", "return_date", "requalified_at", "notes"]
OH = ["owner", "role", "team", "active", "start_date", "end_date", "weight", "away"]
AH = ["account_id", "account", "domain", "owner", "csm", "customer", "opportunity_owner"]

OWNERS = [OH,
          ["Ava Stone", "SDR", "SDR", "true", "2024-01-08", "", "1", ""],
          ["Ben Ortiz", "SDR", "SDR", "true", "2024-02-05", "", "1", ""],
          ["Cara Lim", "SDR", "SDR", "true", "2024-03-04", "", "1", ""],
          ["Finn Hale", "SDR", "SDR", "false", "2023-05-01", "2026-09-30", "1", ""],
          ["Dana Wu", "AE", "AE", "true", "2023-01-09", "", "1", ""],
          ["Eli Park", "CSM", "CS", "true", "2023-04-03", "", "1", ""],
          ["Inbound Queue", "Queue", "", "true", "", "", "", ""]]
ACCOUNTS = [AH,
            ["A-100", "Kestrel Labs", "kestrel.example", "Dana Wu", "Eli Park", "true", ""],
            ["A-200", "Moorfield Tools", "moorfield.example", "", "", "false", ""]]
CONFIG = {"timezone": "UTC", "personal_domains": ["freemail.example"]}

SDRS = ["Ava Stone", "Ben Ortiz", "Cara Lim"]


def lead(lid, day, hour, owner, *, company=None, hand=False, source="Webinar", intent="", touch_min=45,
         touch_type="call", accepted=True, rejected=False, reason="", sql=True, mql=True, account_id=""):
    """day: date in Nov 2026 (int); hour: hour of the MQL / hand-raise (UTC)."""
    company = company or f"Firm {lid}"
    dom = company.split()[0].lower() + lid.lower().replace("-", "") + ".example"
    if company.startswith("Kestrel"):
        dom = "kestrel.example"
    t0 = f"2026-11-{day:02d}T{hour:02d}:00:00Z"
    mql_at = t0 if mql else ""
    assigned = f"2026-11-{day:02d}T{hour:02d}:01:00Z"
    tm = hour * 60 + (touch_min or 0)
    touch = f"2026-11-{day:02d}T{tm // 60:02d}:{tm % 60:02d}:00Z" if touch_min is not None else ""
    acc = f"2026-11-{day:02d}T{min(hour + 2, 23):02d}:00:00Z" if accepted else ""
    rej = f"2026-11-{day:02d}T{min(hour + 2, 23):02d}:00:00Z" if rejected else ""
    sql_at = f"2026-11-{day + 3:02d}T12:00:00Z" if (accepted and sql) else ""
    stage = "SQL" if sql_at else ("SAL" if accepted else ("MQL" if mql else "Lead"))
    tier = "hand_raiser" if hand else ("MQL" if mql else "")
    return [lid, f"pat@{dom}", company, dom, account_id, "East", f"2026-11-{max(day - 5, 1):02d}T09:00:00Z", mql_at,
            "yes" if hand else "no", tier, "Demo request" if hand else source, "marketing", intent, stage, "",
            owner, assigned, "", touch, touch_type if touch else "", acc, rej, reason, sql_at, "", "", "", "", "", "",
            ""]


def clean_book(start=1, n=6, day0=3):
    """n clean MQLs spread evenly over the three SDRs, weekdays in early November."""
    rows = []
    weekdays = [3, 4, 5, 6, 10, 11, 12, 13, 17, 18, 19, 20]
    for i in range(n):
        rows.append(lead(f"LD-{start + i:03d}", weekdays[i % len(weekdays)], 10, SDRS[i % 3]))
    return rows


def cmd():
    return ("{py} {skill}/scripts/lead_lifecycle.py --leads {input}/leads.csv --owners {input}/owners.csv "
            "--accounts {input}/accounts.csv --config {input}/config.json --as-of " + AS_OF + " --out {out}")


def files(leads):
    return {"leads.csv": [LH] + leads, "owners.csv": OWNERS, "accounts.csv": ACCOUNTS, "config.json": CONFIG}


def line(*parts):
    """Regex: one line of a CSV that contains every part (case-insensitive)."""
    return "(?m)^" + "".join(f"(?=[^\\n]*{p})" for p in parts) + "[^\\n]*$"


TFT = {"page": "metrics/time-to-first-touch.md", "sources": ["shoutex", "hbr"]}
LLC = {"page": "connective/lead-lifecycle.md", "sources": ["shoutex", "pedguide", "gitsla"]}
UNA = {"page": "metrics/unassigned-lead-rate.md", "sources": ["sfassign", "leandata"]}
TTA = {"page": "metrics/time-to-assignment.md", "sources": ["sfassign", "leandata", "hsrotate"]}
OWN = {"page": "failure-modes/owned-account-leads-misrouted.md", "sources": ["operator", "pocus"]}
MQL = {"page": "metrics/mql-acceptance-rate.md", "sources": ["operator", "pedguide", "rework"]}


def build():
    n = 0
    # LL-01: hand-raiser touched only by an automated email
    leads = clean_book(1, 6) + [
        lead("LD-H01", 10, 14, "Ava Stone", hand=True, touch_min=0, touch_type="automated"),
        lead("LD-H02", 11, 14, "Ben Ortiz", hand=True, touch_min=20, touch_type="call")]
    write_case("LL-01-automated-send-not-a-touch", SKILL,
               "A demo request whose only 'touch' is an automated email", cmd(), files(leads), {
        "kind": "target", "polarity": "flag",
        "expected": "LD-H01 (hand-raiser, Tue 2026-11-10 14:00 UTC, only an automated email at 14:00) has no first "
                    "touch: it breaches the 1-business-hour hand-raiser target. LD-H02 (call after 20 minutes) is "
                    "inside the target and is not flagged.",
        "derivation": "metrics/time-to-first-touch.md, Definition: the first contact attempt by a person, 'not an "
                      "automated email'; Formula: 'Exclude automated sends.' Target per connective/lead-lifecycle.md: "
                      "a hand-raiser is 'touched within 1 business hour in one published template' [^shoutex: "
                      "ShoutEx, 'Marketing and sales SLA']; trying within an hour is where the gain is [^hbr].",
        "wiki": [TFT, LLC], "gap_p0": None,
        "weak": "The exclusion of automated sends is the wiki's working definition (no footnote on that sentence); "
                "the 1-business-hour target is sourced.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("LD-H01", "(touch|sla|breach)"),
                    "op": "present", "why": "LD-H01 reported as a first-touch breach"},
                   {"type": "text", "file": "findings.csv", "regex": line("LD-H02", "(touch|sla|breach)"),
                    "op": "absent", "missing_ok": True, "why": "LD-H02 touched by a person in 20 minutes"}]})
    n += 1

    # LL-02: a queue owner and a departed rep are unassigned
    leads = clean_book(1, 6) + [
        lead("LD-U01", 12, 10, "Inbound Queue", touch_min=None, accepted=False),
        lead("LD-U02", 12, 11, "Finn Hale", touch_min=None, accepted=False)]
    write_case("LL-02-queue-and-departed-owner-unassigned", SKILL,
               "One lead sits with a queue, one with a rep who left in September", cmd(), files(leads), {
        "kind": "target", "polarity": "flag",
        "expected": "LD-U01 (owner: Inbound Queue) and LD-U02 (owner: Finn Hale, inactive since 2026-09-30) are both "
                    "counted unassigned, not assigned.",
        "derivation": "metrics/unassigned-lead-rate.md, Formula: numerator = routable leads owned by 'a default owner, "
                      "a queue, an inactive user, or nobody'; Pitfall: 'Leads owned by deactivated users have a "
                      "non-blank owner field, so count them explicitly' [^leandata: LeanData, 'Reassigning records "
                      "owned by inactive users']. metrics/time-to-assignment.md: 'A catch-all queue or default owner "
                      "counts as unassigned'; unmatched records go to a default owner [^sfassign].",
        "wiki": [UNA, TTA], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("LD-U01", "unassign"), "op": "present"},
                   {"type": "text", "file": "findings.csv", "regex": line("LD-U02", "unassign"), "op": "present"}]})
    n += 1

    # LL-03: expansion lead at a customer routed to an SDR
    leads = clean_book(1, 6) + [
        lead("LD-O01", 17, 10, "Ben Ortiz", company="Kestrel Labs", intent="Expansion", account_id=""),
        lead("LD-O02", 18, 10, "Cara Lim", company="Moorfield Tools")]
    leads[-1][2:4] = ["Moorfield Tools", "moorfield.example"]
    leads[-1][1] = "sam@moorfield.example"
    write_case("LL-03-customer-expansion-lead-to-sdr", SKILL,
               "An expansion request from a customer's domain is worked by an SDR", cmd(), files(leads), {
        "kind": "target", "polarity": "flag",
        "expected": "LD-O01 (kestrel.example, a customer owned by AE Dana Wu with CSM Eli Park, intent Expansion) "
                    "sits with SDR Ben Ortiz: misrouted, high severity; it belongs with the CSM. LD-O02 (Moorfield, "
                    "not a customer, no owner) with an SDR is not misrouted.",
        "derivation": "failure-modes/owned-account-leads-misrouted.md: 'the same team expanding the current agreement "
                      "goes to the CSM' and 'No customer-account leads sit in the new-business or BDR queue' "
                      "[^operator]; in product-led companies a signal from an existing customer goes to customer "
                      "success [^pocus]. connective/lead-lifecycle.md: 'Owned accounts follow the deal, not the lead.'",
        "wiki": [OWN, {"page": "connective/lead-lifecycle.md", "sources": ["operator", "pocus"]}], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("LD-O01", "high"), "op": "present",
                    "why": "customer expansion lead at an SDR, high severity"},
                   {"type": "text", "file": "findings.csv", "regex": line("LD-O02", "(owned|misrout|account)"),
                    "op": "absent", "why": "prospect lead at an SDR is fine"}]})
    n += 1

    # LL-04 (lens: product-led): product sign-ups with no MQL or PQL handed to reps
    signups = []
    for i in range(4):
        r = lead(f"LD-P{i + 1:02d}", 4 + i, 10, SDRS[i % 3], source="Product signup", mql=False, touch_min=None,
                 accepted=False, sql=False)
        r[LH.index("lifecycle_stage")] = "Lead"
        signups.append(r)
    leads = clean_book(1, 6) + signups
    write_case("LL-04-lens-plg-signups-to-reps", SKILL,
               "Product-led: four sign-ups with no MQL or PQL are owned by SDRs", cmd(), files(leads), {
        "kind": "lens", "polarity": "flag",
        "expected": "The four 'Product signup' leads (LD-P01..P04) have no MQL or PQL time but are owned by SDRs: "
                    "they are listed as sign-ups sent to reps without passing the product-qualification tests.",
        "derivation": "connective/lead-lifecycle.md, Variants (product-led): a PQL passes three tests (fit, value, "
                      "intent) [^pql: ProductLed, 'How to define PQLs']; common issue 'Every signup sent to a rep. "
                      "Fix: only leads that pass the three tests' [^pql]; route accounts (PQAs), not signups "
                      "[^poyar]. In a sales-led book (the other cases) every lead here has an MQL time.",
        "notes": "Plumbing fix after the first run: the skill lists these sign-ups in report.md, not in findings.csv; the check now reads report.md.",
        "wiki": [{"page": "connective/lead-lifecycle.md", "sources": ["pql", "poyar"]},
                 {"page": "failure-modes/marketing-measured-on-lead-volume.md", "sources": ["pql"]}],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "report.md", "regex": line("LD-P01", "LD-P04"), "op": "present",
                    "why": "the four sign-ups are listed"}]})
    n += 1

    # LL-05: MQL acceptance leaves still-open windows out
    leads = []
    for i in range(6):
        leads.append(lead(f"LD-A{i + 1:02d}", [3, 4, 5, 6, 10, 11][i], 10, SDRS[i % 3]))
    for i in range(4):
        leads.append(lead(f"LD-R{i + 1:02d}", [12, 13, 17, 18][i], 10, SDRS[i % 3], accepted=False, rejected=True,
                          reason="Not a fit: student", touch_min=30))
    for i in range(2):
        r = lead(f"LD-W{i + 1:02d}", 30, 6 + i, SDRS[i], touch_min=20, accepted=False, sql=False)
        leads.append(r)
    write_case("LL-05-mql-acceptance-open-window-excluded", SKILL,
               "Six accepted, four rejected, two MQLs still inside the 24-hour window", cmd(), files(leads), {
        "kind": "target", "polarity": "value",
        "expected": "MQL acceptance = 6 / (6 + 4) = 60%, below the 70% target. The two MQLs from 2026-11-30 06:00 and "
                    "07:00 UTC (17-18 hours before the as-of time) are still inside the 24-hour window and are left "
                    "out (not 6 / 12 = 50%).",
        "derivation": "metrics/mql-acceptance-rate.md, Formula: denominator = MQLs accepted or rejected, 'exclude "
                      "those still inside the acceptance window'; window 24 hours [^pedguide]; target about 70% or "
                      "more [^operator][^pedguide].",
        "wiki": [MQL, {"page": "connective/lead-lifecycle.md", "sources": ["pedguide", "operator"]}], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "report.md", "regex": r"\b60(\.0)?\s?%", "op": "present",
                    "why": "acceptance 60%"},
                   {"type": "text", "file": "findings.csv", "regex": line("accept"), "op": "present",
                    "why": "below the 70% target"}]})
    n += 1

    # LL-06: clean control, with two look-alikes
    leads = clean_book(1, 9) + [
        lead("LD-S01", 7, 14, "Ava Stone", hand=True, touch_min=None),   # Saturday hand-raise
        lead("LD-C01", 19, 10, "Eli Park", company="Kestrel Labs", intent="Expansion")]
    leads[-2][LH.index("first_touch_at")] = "2026-11-09T09:40:00Z"     # Monday 09:40: 40 business minutes
    leads[-2][LH.index("first_touch_type")] = "call"
    leads[-2][LH.index("accepted_at")] = "2026-11-07T14:10:00Z"
    leads[-2][LH.index("sql_at")] = "2026-11-10T12:00:00Z"
    leads[-2][LH.index("lifecycle_stage")] = "SQL"
    write_case("LL-06-clean-control", SKILL,
               "Every lead routed, touched, decided and given an outcome; weekend hand-raise answered Monday 09:40",
               cmd(), files(leads), {
        "kind": "control", "polarity": "noflag",
        "expected": "Nothing at high or medium severity: nine MQLs spread 3/3/3 over three SDRs, assigned in a "
                    "minute, touched by a call in 45 minutes, accepted and SQL within days. The Saturday hand-raiser "
                    "answered Monday 09:40 is 40 business minutes (inside 1 business hour). The customer expansion "
                    "lead sits with the CSM, which is correct.",
        "derivation": "metrics/time-to-first-touch.md: count business hours when the SLA is written in business "
                      "hours; target 1 business hour [^shoutex]. failure-modes/owned-account-leads-misrouted.md: "
                      "expansion by the same team goes to the CSM [^operator]. Acceptance 100% of decided MQLs is "
                      "above the 70% floor [^operator].",
        "wiki": [TFT, OWN, MQL], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "findings.csv", "where_in": {"severity": ["high", "medium"]},
                    "op": "absent", "missing_ok": True}]})
    n += 1
    return n
