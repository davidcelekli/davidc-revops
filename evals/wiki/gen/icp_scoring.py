"""revops-icp-scoring cases: routing by fit, intent and ownership, checked against the wiki."""
import random

from _lib import write_case

PREFIX = "IC"
SKILL = "revops-icp-scoring"
W = "connective/lead-lifecycle.md"
RS = "templates/lead-account-routing-spec.md"

CUST_H = ["account_id", "company", "domain", "industry", "sub_industry", "naics", "employees", "country", "state",
          "funding_stage", "company_type", "use_case", "tech_stack", "gtm_share_pct", "status", "churn_reason", "arr",
          "nrr_pct", "lifetime_revenue", "start_date", "sales_cycle_days"]
LOST_H = ["opportunity_id", "company", "domain", "industry", "sub_industry", "naics", "employees", "country", "state",
          "funding_stage", "company_type", "use_case", "tech_stack", "gtm_share_pct", "lost_reason", "competitor", "amount"]
PROS_H = ["prospect_id", "company", "domain", "industry", "sub_industry", "naics", "employees", "country", "state",
          "funding_stage", "company_type", "use_case", "tech_stack", "gtm_share_pct"]
SYL = ["bram", "cor", "dell", "fen", "gar", "hol", "jun", "kel", "lum", "mar", "nor", "orb", "pel", "quin", "ros",
       "sal", "tav", "ulm", "ver", "wex"]
END = ["works", "flow", "base", "point", "grid", "labs", "hq", "ware"]
NAICS = {"Logistics": "488510", "Healthtech": "621111", "Retail": "448140", "Agency": "541810"}
SUB = {"Logistics": "Freight", "Healthtech": "Clinic software", "Retail": "Apparel", "Agency": "Creative agency"}


def name(rng, used):
    while True:
        n = (rng.choice(SYL) + rng.choice(SYL) + rng.choice(END)).capitalize()
        if n not in used:
            used.add(n)
            return n


def firm(rng, good):
    if good:
        ind = rng.choice(["Logistics", "Healthtech"])
        emp = rng.randint(220, 900)
        ctype = "Digital-native" if rng.random() < 0.85 else "Traditional"
        fund = rng.choice(["Series B", "Series C+"])
    else:
        ind = rng.choice(["Agency", "Agency", "Retail"])
        emp = rng.randint(5, 45) if rng.random() < 0.7 else rng.randint(60, 180)
        ctype = "Traditional" if rng.random() < 0.85 else "Digital-native"
        fund = rng.choice(["Seed", "Bootstrapped"])
    return ind, emp, ctype, fund


def base_data():
    rng = random.Random(20261211)
    used = set()
    cust, lost = [CUST_H], [LOST_H]
    for i in range(1, 131):
        good = i <= 70
        ind, emp, ctype, fund = firm(rng, good)
        n = name(rng, used)
        if good:
            status, reason = ("active", "") if rng.random() < 0.92 else ("churned", rng.choice(["Price", "Acquired"]))
            nrr = round(rng.uniform(108, 135), 1)
            arr = rng.randrange(36000, 120000, 1200)
        else:
            if rng.random() < 0.55:
                status, reason = "churned", rng.choice(["No real need", "Too small to use it", "Low adoption"])
            else:
                status, reason = "active", ""
            nrr = round(rng.uniform(80, 100), 1)
            arr = rng.randrange(6000, 24000, 600)
        cust.append([f"C{i:04d}", n, n.lower() + ".example", ind, SUB[ind], NAICS[ind], emp, "US", "TX", fund, ctype,
                     "Route planning" if ind == "Logistics" else "Scheduling", "Stripe;Snowflake" if good else "Excel",
                     round(rng.uniform(12, 30) if good else rng.uniform(2, 9), 1), status, reason, arr, nrr,
                     arr * 2, f"2024-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}", rng.randint(30, 90)])
    for i in range(1, 91):
        good = i <= 35
        ind, emp, ctype, fund = firm(rng, good)
        n = name(rng, used)
        reason = rng.choice(["Competitor", "Timing", "Budget"]) if good else rng.choice(["No real need", "Too small"])
        lost.append([f"L{i:04d}", n, n.lower() + ".example", ind, SUB[ind], NAICS[ind], emp, "US", "TX", fund, ctype,
                     "Route planning" if ind == "Logistics" else "Scheduling", "Stripe;Snowflake" if good else "Excel",
                     round(rng.uniform(12, 30) if good else rng.uniform(2, 9), 1), reason,
                     "Rivalroute" if reason == "Competitor" else "", rng.randrange(10000, 90000, 1000)])
    filler = []
    for i in range(1, 25):
        good = i % 2 == 0
        ind, emp, ctype, fund = firm(rng, good)
        n = name(rng, used)
        filler.append([f"P9{i:03d}", n, n.lower() + ".example", ind, SUB[ind], NAICS[ind], emp, "US", "TX", fund, ctype,
                       "Route planning" if ind == "Logistics" else "Scheduling", "Stripe;Snowflake" if good else "Excel",
                       round(rng.uniform(12, 30) if good else rng.uniform(2, 9), 1)])
    return cust, lost, filler


FIT = ["Logistics", "Freight", "488510", 420, "US", "TX", "Series B", "Digital-native", "Route planning", "Stripe;Snowflake", 22.0]
LOWFIT = ["Agency", "Creative agency", "541810", 12, "US", "TX", "Seed", "Traditional", "Scheduling", "Excel", 4.0]


def prow(pid, company, domain, attrs):
    return [pid, company, domain] + attrs


def make(cid, title, extra_cols, rows, key):
    cust, lost, filler = base_data()
    header = PROS_H + extra_cols
    pros = [header] + [r + [""] * len(extra_cols) for r in filler] + rows
    cmd = ("{py} {skill}/scripts/icp_score.py --customers {input}/customers.csv --prospects {input}/prospects.csv "
           "--lost {input}/lost_deals.csv --out {out}")
    write_case(cid, SKILL, title, cmd, {"customers.csv": cust, "lost_deals.csv": lost, "prospects.csv": pros}, key)


def tier_is(pid, tier, why):
    return {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": pid}, "column": "tier",
            "op": "eq", "value": tier, "why": "precondition (synthetic data): " + why}


PERSON_ROUTES = ["AE now", "SDR outbound", "SDR follow-up", "qualification check"]


def build():
    n = 0
    # 1. Third-party intent alone on a low-fit account must not send it to a person.
    make("IC-01-intent-low-fit-not-routed", "Low-fit prospect with third-party intent high", ["intent"],
         [prow("P0001", "Brightquill Studio", "brightquillstudio.example", LOWFIT) + ["high"]],
         {"kind": "target", "polarity": "noflag",
          "expected": "P0001 (low fit, Tier 3) with intent=high is routed to self-serve/nurture or ignored, never to "
                      "a person (not AE now, SDR, or a qualification check by a rep).",
          "derivation": "lead-lifecycle.md Scoring: 'third-party intent breaks ties but never triggers outreach alone' "
                        "[^operator: Operator interview, 2026-12-10, generalised]; its fit-by-intent grid puts Low fit x "
                        "High intent in 'self-serve, or ignore'. lead-account-routing-spec.md rule R06: 'low fit -> "
                        "nurture or self-serve, no person'. Low fit is the gate, so the route is a non-person route.",
          "wiki": [{"page": W, "sources": ["operator"]}, {"page": RS, "sources": ["sfassign"]}],
          "gap_p0": "icp-scoring P0: split intent from engagement; Tier 3 never goes to a person",
          "weak": "The input column is named 'intent' with no first/third-party marker; a fix that asks for the "
                  "source of the signal is also acceptable but the check reads only the route.",
          "checks": [tier_is("P0001", "Tier 3", "agency, 12 staff, matches churned poor-fit customers"),
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0001"},
                      "column": "suggested_routing", "op": "nin", "value": PERSON_ROUTES,
                      "why": "low fit + third-party intent -> no person (R06)"}]})
    n += 1
    # 2. Owned accounts must go to the owner, never to SDR outbound.
    make("IC-02-owned-account-to-owner", "Tier 1 prospects already owned / with an open opportunity",
         ["owner", "owner_role", "open_opportunity"],
         [prow("P0002", "Northgate Freight", "northgatefreight.example", FIT) + ["Avery Stone", "AE", "yes"],
          prow("P0003", "Kestrel Haulage", "kestrelhaulage.example", FIT) + ["Avery Stone", "AE", "no"]],
         {"kind": "target", "polarity": "value",
          "expected": "P0002 (open opportunity) routes to its opportunity/account owner; P0003 (owned by an AE, no "
                      "open opportunity) routes to the account owner. Neither goes to SDR outbound or SDR follow-up.",
          "derivation": "lead-account-routing-spec.md order: R01 open opportunity -> opportunity owner; R04 owned "
                        "prospect account -> account owner, before any fit rule (R06-R08). icp-segmentation-territories.md: "
                        "'BDRs could prospect only accounts that no account executive owned' [^operator]. "
                        "owned-account-leads-misrouted.md: 'Routing tools can skip records already owned by an active "
                        "member of the pool' [^leandata: LeanData, reassigning records owned by inactive users].",
          "wiki": [{"page": RS, "sources": ["sfassign", "leandata"]},
                   {"page": "connective/icp-segmentation-territories.md", "sources": ["operator"]},
                   {"page": "failure-modes/owned-account-leads-misrouted.md", "sources": ["operator", "leandata"]}],
          "gap_p0": "icp-scoring P0: ownership-aware routing (owned Tier 1 never routes to SDR)",
          "checks": [tier_is("P0002", "Tier 1", "logistics, 420 staff, digital-native"),
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0002"},
                      "column": "suggested_routing", "op": "contains", "value": "owner", "why": "R01"},
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0003"},
                      "column": "suggested_routing", "op": "contains", "value": "owner", "why": "R04"},
                     {"type": "csv", "file": "scored_prospects.csv", "where_in": {"prospect_id": ["P0002", "P0003"]},
                      "contains": {"suggested_routing": "SDR"}, "op": "absent", "why": "BDRs prospect unowned only"}]})
    n += 1
    # 3. PLG lens: first-party product usage from a fitting account -> sales acts now.
    make("IC-03-plg-usage-fit-to-sales", "PLG lens: fitting free workspace with high product usage", ["engagement"],
         [prow("P0004", "Larkspur Logistics", "larkspurlogistics.example", FIT) + ["high"]],
         {"kind": "lens", "polarity": "flag",
          "expected": "P0004 (Tier 1 fit, high first-party product usage) is routed to a seller now (AE now / "
                      "sales-assist).",
          "derivation": "lead-lifecycle.md grid: High fit x High intent -> 'sales acts now'; 'In product-led companies, "
                        "product usage is the strongest intent signal'; PLG variant: 'Usage is the strongest signal' "
                        "[^pql: ProductLed, How to Define PQLs, 2021, updated 2024; ^poyar: Pocus, Product-led sales AMA "
                        "with Kyle Poyar, 2023]. Fit gates, usage triggers -> a person acts now.",
          "wiki": [{"page": W, "sources": ["operator", "pql", "poyar"]},
                   {"page": "metrics/pqa-to-opportunity-rate.md", "sources": ["poyar"]}],
          "gap_p0": None,
          "checks": [tier_is("P0004", "Tier 1", "same attributes as the best customers"),
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0004"},
                      "column": "suggested_routing", "op": "in", "value": ["AE now", "sales-assist", "AE now: sales-assist"],
                      "why": "high fit x product usage -> sales acts now"}]})
    n += 1
    # 4. Sales-led lens of the same grid: high fit with only third-party intent is not 'act now'.
    make("IC-04-intent-high-fit-tiebreak-only", "Sales-led lens: Tier 1 prospect whose only signal is third-party intent",
         ["intent"],
         [prow("P0005", "Ridgeway Couriers", "ridgewaycouriers.example", FIT) + ["high"],
          prow("P0006", "Ashby Transit", "ashbytransit.example", FIT) + [""]],
         {"kind": "lens", "polarity": "value",
          "expected": "P0005 (Tier 1, third-party intent high, no first-party engagement) gets the same route as the "
                      "identical P0006 with no signal; intent does not by itself promote it to 'AE now'.",
          "derivation": "lead-lifecycle.md: 'Treat third-party intent as a tiebreaker, not a trigger' and 'third-party "
                        "intent breaks ties but never triggers outreach alone' [^operator]. Two otherwise identical "
                        "accounts therefore share a route; intent may only order them.",
          "wiki": [{"page": W, "sources": ["operator"]}],
          "gap_p0": "icp-scoring P0: split intent from engagement",
          "weak": "Header 'intent' is ambiguous about first- vs third-party; the case title and key say third-party.",
          "checks": [tier_is("P0005", "Tier 1", "logistics fit"),
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0005"},
                      "column": "suggested_routing", "op": "ne", "value": "AE now",
                      "why": "intent alone never triggers outreach"}]})
    n += 1
    # 5. Personal email sign-up -> review / match first.
    make("IC-05-free-mail-review-queue", "Sign-up on a personal email domain", ["engagement"],
         [prow("P0007", "Tomas Ferreira", "gmail.com", FIT) + ["high"]],
         {"kind": "target", "polarity": "flag",
          "expected": "P0007 on gmail.com is sent to record review / company matching (tier 'Check record'), not "
                      "tiered or routed to a seller.",
          "derivation": "lead-account-routing-spec.md matching rules: 'Personal email domain: try enrichment; "
                        "otherwise send to the review queue'. owned-account-leads-misrouted.md Fix: match leads to "
                        "accounts before routing; personal email domains are the named snag [^operator; ^clay: "
                        "Clay, Anthropic case study].",
          "wiki": [{"page": RS, "sources": ["sfassign"]},
                   {"page": "failure-modes/owned-account-leads-misrouted.md", "sources": ["operator", "clay"]}],
          "gap_p0": None,
          "checks": [{"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0007"},
                      "column": "tier", "op": "in", "value": ["Check record", "Enrich first"],
                      "why": "review queue"},
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0007"},
                      "column": "suggested_routing", "op": "nin", "value": ["AE now", "SDR outbound", "SDR follow-up"],
                      "why": "not routed to a seller before matching"}]})
    n += 1
    # 6. Clean control: fitting, unowned, own-domain prospect with no signal; nothing flagged.
    make("IC-06-clean-unowned-fit", "Clean control: unowned well-fit prospect, own domain, no signal", [],
         [prow("P0008", "Harrowgate Freight", "harrowgatefreight.example", FIT)],
         {"kind": "control", "polarity": "noflag",
          "expected": "P0008 is a normal tiered prospect (Tier 1 or Tier 2): not excluded, not 'Check record', no "
                      "fit warning, and a prospecting route (SDR outbound is allowed because it is unowned).",
          "derivation": "lead-account-routing-spec.md R08: fit, no owner -> segment team / prospecting; "
                        "icp-segmentation-territories.md: BDRs prospect accounts no AE owns [^operator]. Nothing in "
                        "the record (own domain, fits the best customers) is a defect.",
          "wiki": [{"page": RS, "sources": ["sfassign"]},
                   {"page": "connective/icp-segmentation-territories.md", "sources": ["operator"]}],
          "gap_p0": None,
          "checks": [{"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0008"},
                      "column": "tier", "op": "in", "value": ["Tier 1", "Tier 2"]},
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0008"},
                      "column": "excluded_because", "op": "eq", "value": ""},
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0008"},
                      "column": "fit_flag", "op": "eq", "value": ""},
                     {"type": "csv_value", "file": "scored_prospects.csv", "where": {"prospect_id": "P0008"},
                      "column": "suggested_routing", "op": "nin", "value": ["none: excluded by your rule",
                                                                         "none: competitor", "self-serve or deprioritise"]}]})
    n += 1
    return n
