"""revops-onboarding-support cases (round 2), keyed to the RevOps wiki: won without provisioning, automatic
acknowledgement is not a first response, AI automation rate, success criteria, weekday clock (lens), control."""
from _lib import write_case

PREFIX = "OS"
SKILL = "revops-onboarding-support"
AS_OF = "2026-12-01"

DH = ["deal_id", "account", "close_date", "start_date", "product", "product_type", "custom", "tier", "arr", "currency",
      "motion", "pricing_model", "deal_type", "status", "owner"]
PH = ["deal_id", "account", "provisioned_at", "method", "status", "metering_live_at"]
OH = ["deal_id", "account", "kickoff_at", "success_plan_at", "baseline", "success_measure", "success_target_date",
      "first_value_at", "first_value_event", "live_at", "exit_at"]
TH = ["ticket_id", "account", "tier", "created_at", "first_response_at", "first_response_by",
      "first_human_response_at", "resolved_at", "channel", "ai_involved", "ai_resolved", "status", "type",
      "requester_type", "csat"]
AH = ["account", "tier", "arr", "currency", "active"]


def deal(did, acct, close, tier="Standard", arr=48000):
    return [did, acct, close, close, "Workspace", "seat", "no", tier, str(arr), "USD", "sales-led", "seat", "new",
            "won", "Rae Holm"]


def prov(did, acct, at):
    return [did, acct, at, "automatic", "complete", ""]


def onb(did, acct, start, criteria=True):
    import datetime as dt
    s = dt.date.fromisoformat(start)
    d = lambda k: (s + dt.timedelta(days=k)).isoformat()  # noqa: E731
    if criteria:
        return [did, acct, d(5), d(7), "6 hours a week on manual reports", "weekly reporting time",
                d(60), d(20), "10% of licences active", d(18), d(40)]
    return [did, acct, d(5), "", "", "", "", "", "", d(18), ""]


def ticket(tid, acct, tier, created, human, by="human", first=None, ai=False, ai_res=False):
    first = first or human
    return [tid, acct, tier, created, first, by, human, human if not ai_res else first, "email",
            "yes" if ai else "no", "yes" if ai_res else "no", "solved", "question", "customer", "5"]


def base_deals():
    return [deal("D-610", "Hollin Works", "2026-09-08"), deal("D-611", "Ivers Clinic", "2026-09-22")]


def base_prov():
    return [prov("D-610", "Hollin Works", "2026-09-08T15:00:00Z"), prov("D-611", "Ivers Clinic", "2026-09-22T16:00:00Z")]


ACCTS = [AH, ["Hollin Works", "Standard", "48000", "USD", "true"], ["Ivers Clinic", "Standard", "48000", "USD", "true"],
         ["Juniper Bank", "Enterprise", "250000", "USD", "true"]]


def cmd(*opt):
    flags = {"provisioning": "--provisioning", "onboarding": "--onboarding", "tickets": "--tickets",
             "accounts": "--accounts"}
    c = "{py} {skill}/scripts/onboarding_support.py --deals {input}/deals.csv"
    for o in opt:
        c += f" {flags[o]} {{input}}/{o}.csv"
    return c + " --as-of " + AS_OF + " --out {out}"


def line(*parts):
    return "(?m)^" + "".join(f"(?=[^\\n]*{p})" for p in parts) + "[^\\n]*$"


WWP = {"page": "metrics/won-without-provisioning.md", "sources": ["operator"]}
TTP = {"page": "metrics/time-to-provision.md", "sources": ["operator"]}
FRT = {"page": "metrics/first-response-time.md", "sources": ["phsupport"]}
SUP = {"page": "areas/customer-support.md", "sources": ["phsupport", "finmetrics"]}
SLA = {"page": "metrics/sla-compliance-rate.md", "sources": ["phsupport", "glattn"]}
OWSC = {"page": "failure-modes/onboarding-without-success-criteria.md", "sources": ["operator", "glonb"]}


def build():
    n = 0
    # OS-01: won, standard product, never provisioned
    deals = base_deals() + [deal("D-501", "Kilby Partners", "2026-10-15"), deal("D-502", "Lorne Logistics",
                                                                                  "2026-10-20")]
    provs = base_prov() + [prov("D-502", "Lorne Logistics", "2026-10-20T14:00:00Z")]
    write_case("OS-01-won-without-provisioning", SKILL,
               "A standard seat deal won 2026-10-15 has no provisioning record", cmd("provisioning", "accounts"),
               {"deals.csv": [DH] + deals, "provisioning.csv": [PH] + provs, "accounts.csv": ACCTS}, {
        "kind": "target", "polarity": "flag",
        "expected": "D-501 (won and starting 2026-10-15, standard product, no provisioning record 47 days later) is "
                    "listed as won without provisioning, with its owner. D-502 (provisioned automatically the same "
                    "day) is not.",
        "derivation": "metrics/won-without-provisioning.md, Definition: closed-won deals 'with no record that the "
                      "customer was provisioned ... once the provisioning service level has passed', watched by the "
                      "operator as a handoff check [^operator]; report 'lists each unprovisioned deal with its owner' "
                      "[^operator]. metrics/time-to-provision.md: 'Standard products are provisioned automatically, "
                      "the same day' [^operator].",
        "wiki": [WWP, TTP], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("D-501", "provision"), "op": "present"},
                   {"type": "text", "file": "findings.csv", "regex": line("D-502", "provision"), "op": "absent"}]})
    n += 1

    # OS-02: automatic acknowledgement does not stop the first-response clock
    tickets = [ticket("T-101", "Juniper Bank", "Enterprise", "2026-11-10T09:00:00Z", "2026-11-11T15:00:00Z",
                      by="auto", first="2026-11-10T09:01:00Z"),
               ticket("T-102", "Juniper Bank", "Enterprise", "2026-11-12T09:00:00Z", "2026-11-12T11:00:00Z")]
    write_case("OS-02-auto-ack-not-first-response", SKILL,
               "Enterprise ticket auto-acknowledged in a minute, first human reply 30 hours later",
               cmd("provisioning", "tickets", "accounts"),
               {"deals.csv": [DH] + base_deals(), "provisioning.csv": [PH] + base_prov(), "tickets.csv": [TH] + tickets,
                "accounts.csv": ACCTS}, {
        "kind": "target", "polarity": "flag",
        "expected": "T-101 breaches the 8-hour enterprise first-response target: the automatic acknowledgement at "
                    "09:01 does not count, the first human reply came 30 weekday hours later. T-102 (2 hours) is "
                    "inside.",
        "derivation": "areas/customer-support.md: 'A first response is the first human reply, not an automatic "
                      "acknowledgement' [^phsupport: PostHog Handbook, 'Customer support']; metrics/first-response-"
                      "time.md: enterprise target 8 hours, working days [^phsupport].",
        "wiki": [SUP, FRT], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "sla_breaches.csv", "regex": line("T-101"), "op": "present"},
                   {"type": "text", "file": "sla_breaches.csv", "regex": line("T-102"), "op": "absent"}]})
    n += 1

    # OS-03: AI automation rate, not resolution rate
    tickets = []
    for i in range(40):
        day = 2 + (i % 20)
        day = day + 2 if day >= 7 else day  # keep weekdays roughly; exact days don't matter for this case
        created = f"2026-11-{min(day, 27):02d}T10:00:00Z"
        human = f"2026-11-{min(day, 27):02d}T11:00:00Z"
        ai = i < 20
        ai_res = i < 15
        if ai:
            tickets.append(ticket(f"T-{300 + i}", "Ivers Clinic", "Standard", created,
                                  "" if ai_res else human, by="ai", first=f"2026-11-{min(day, 27):02d}T10:00:30Z",
                                  ai=True, ai_res=ai_res))
        else:
            tickets.append(ticket(f"T-{300 + i}", "Hollin Works", "Standard", created, human))
    write_case("OS-03-ai-automation-rate", SKILL,
               "40 tickets: AI took part in 20 and resolved 15 alone", cmd("provisioning", "tickets", "accounts"),
               {"deals.csv": [DH] + base_deals(), "provisioning.csv": [PH] + base_prov(), "tickets.csv": [TH] + tickets,
                "accounts.csv": ACCTS}, {
        "kind": "target", "polarity": "value",
        "expected": "AI automation rate = conversations resolved without a person / all conversations = 15 / 40 = "
                    "37.5%. The vendor-style resolution rate (15 / 20 = 75%) is not the headline.",
        "derivation": "areas/customer-support.md: 'Resolution rate = conversations it resolved / conversations it took "
                      "part in'; 'Automation rate = involvement rate x resolution rate: the share of all conversations "
                      "resolved' without a person; 'Compare tools on automation rate' [^finmetrics: Intercom, 'Update "
                      "to Fin performance metrics']. 0.5 x 0.75 = 0.375.",
        "wiki": [SUP], "gap_p0": None,
        "weak": "Checks that 37.5% appears in the report; it doesn't prove 75% is never quoted as the headline.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "report.md", "regex": r"37\.5\s?%", "op": "present"}]})
    n += 1

    # OS-04: onboarding with no success criteria
    onbs = [onb("D-610", "Hollin Works", "2026-09-08"), onb("D-611", "Ivers Clinic", "2026-09-22", criteria=False)]
    write_case("OS-04-onboarding-without-success-criteria", SKILL,
               "One onboarding has a kickoff and go-live but no baseline, success measure or first value",
               cmd("provisioning", "onboarding", "accounts"),
               {"deals.csv": [DH] + base_deals(), "provisioning.csv": [PH] + base_prov(),
                "onboarding.csv": [OH] + onbs, "accounts.csv": ACCTS}, {
        "kind": "target", "polarity": "flag",
        "expected": "D-611 (Ivers Clinic) is flagged: no success plan, baseline or dated success measure, and no "
                    "first value 70 days after start (past the 30-day target). D-610 has all of them and reached "
                    "first value on day 20.",
        "derivation": "failure-modes/onboarding-without-success-criteria.md, Signal: 'Success plans missing, or "
                      "without a baseline or a dated target' [^operator]; What good looks like: 'a written success "
                      "plan with a baseline, a dated success measure and a first-value milestone' [^operator]; 'first "
                      "value within 30 days and onboarding complete within 45' [^glonb].",
        "wiki": [OWSC, {"page": "metrics/time-to-value.md", "sources": ["glonb"]}], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("D-611"), "op": "present"},
                   {"type": "text", "file": "findings.csv", "regex": line("D-610"), "op": "absent"}]})
    n += 1

    # OS-05 (lens: tier clock): weekday clock for a Friday-night enterprise ticket
    tickets = [ticket("T-501", "Juniper Bank", "Enterprise", "2026-11-13T22:00:00Z", "2026-11-16T05:00:00Z"),
               ticket("T-502", "Juniper Bank", "Enterprise", "2026-11-17T09:00:00Z", "2026-11-17T19:00:00Z")]
    write_case("OS-05-lens-weekday-clock", SKILL,
               "Enterprise tickets on a weekday clock: Friday 22:00 answered Monday 05:00, and Tuesday 09:00 answered 19:00",
               cmd("provisioning", "tickets", "accounts"),
               {"deals.csv": [DH] + base_deals(), "provisioning.csv": [PH] + base_prov(), "tickets.csv": [TH] + tickets,
                "accounts.csv": ACCTS}, {
        "kind": "lens", "polarity": "noflag",
        "expected": "T-501 is inside the 8-hour enterprise target on a weekday clock: Friday 22:00-24:00 (2 h) plus "
                    "Monday 00:00-05:00 (5 h) = 7 hours, though 55 calendar hours passed. T-502 (10 hours on a "
                    "Tuesday) is a breach, so the clock is running.",
        "derivation": "metrics/first-response-time.md: enterprise target 8 hours, 'working days'; 'Business hours or "
                      "calendar hours must match how the target is written' [^phsupport]; metrics/sla-compliance-"
                      "rate.md: 'One company's support targets count weekdays only' [^phsupport].",
        "wiki": [FRT, SLA], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "sla_breaches.csv", "regex": line("T-501"), "op": "absent",
                    "missing_ok": True},
                   {"type": "text", "file": "sla_breaches.csv", "regex": line("T-502"), "op": "present"}]})
    n += 1

    # OS-06: clean control
    onbs = [onb("D-610", "Hollin Works", "2026-09-08"), onb("D-611", "Ivers Clinic", "2026-09-22")]
    tickets = [ticket(f"T-6{i:02d}", ["Hollin Works", "Ivers Clinic"][i % 2], "Standard",
                      f"2026-11-{[3, 4, 5, 10, 11, 12, 17, 18][i]:02d}T10:00:00Z",
                      f"2026-11-{[3, 4, 5, 10, 11, 12, 17, 18][i]:02d}T12:00:00Z") for i in range(8)]
    write_case("OS-06-clean-control", SKILL,
               "Two deals provisioned the same day, onboarded with success plans, tickets answered in 2 hours",
               cmd("provisioning", "onboarding", "tickets", "accounts"),
               {"deals.csv": [DH] + base_deals(), "provisioning.csv": [PH] + base_prov(),
                "onboarding.csv": [OH] + onbs, "tickets.csv": [TH] + tickets, "accounts.csv": ACCTS[:3]}, {
        "kind": "control", "polarity": "noflag",
        "expected": "No high or medium finding: both deals provisioned the day they were won, both onboardings have "
                    "a baseline, dated success measure and first value on day 20 (inside 30) and exit on day 40 "
                    "(inside 45), and every ticket got a human reply in 2 hours against a 48-hour target.",
        "derivation": "metrics/time-to-provision.md: same-day provisioning for standard products [^operator]; "
                      "failure-modes/onboarding-without-success-criteria.md: baseline, dated measure, first value "
                      "[^operator]; 30 and 45 days [^glonb]; metrics/first-response-time.md: 48-hour tier target "
                      "[^phsupport].",
        "notes": "Input fix after the first run: the accounts file carried an Enterprise account (250,000 ARR) with no deal and no tickets, so the Standard tier held 28% of revenue and 100% of tickets, which the skill rightly flagged (ticket share over revenue share). The control now lists only the two accounts in its deals. Expected outcome unchanged.",
        "wiki": [TTP, OWSC, FRT], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "findings.csv", "where_in": {"severity": ["high", "medium"]},
                    "op": "absent", "missing_ok": True}]})
    n += 1
    return n
