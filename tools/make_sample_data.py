#!/usr/bin/env python3
"""Generate the pack's made-up sample dataset. Every company, rep and number is invented.

The data describes a fictional B2B SaaS seller ("Ledgerline", a finance-ops product priced per
seat) with planted patterns so each skill has something real to find:
  - best customers: fintech and healthtech, 200-999 employees, modern data stack, AI-native or
    digital-native;
  - agencies and very small companies churn or lose for fit reasons ("no real need", "low adoption");
  - many good-fit deals are lost to a competitor or on timing (these must NOT lower fit);
  - deal desk: one rep discounts heavily, discounts spike in the last two weeks of the quarter,
    some deals lack the approval they needed, some contracts miss their year-2 uplift in billing,
    some start billing late. Contracts on monthly or quarterly payment terms are invoiced monthly
    or quarterly, so reconciliation sees sub-annual billing;
  - deal desk, second set: discounts that would have needed the CFO land just under the 30% line,
    Enterprise deals keep getting a "price_lock" exception, some discounts have no expiry date, and
    free months push some effective discounts into a higher approval tier;
  - ICP: a few prospects carry a free-mail domain, and a few a full URL instead of a bare domain.

The second set is drawn from its own random stream, so the first set's numbers don't move.

Standard library only. Deterministic: same seed, same files.

    python3 tools/make_sample_data.py [--out sample-data] [--seed 7]
"""

import argparse
import csv
import datetime as dt
import json
import os
import random

SYL = ["bram", "cor", "dell", "fen", "gar", "hol", "isk", "jun", "kel", "lum", "mar", "nor", "orb",
       "pel", "quin", "ros", "sal", "tor", "ulm", "ver", "wex", "yar", "zan", "ash", "bel", "cal"]
END = ["ly", "io", "ware", "labs", "base", "flow", "stack", "hq", "works", "grid", "point", "path"]

INDUSTRIES = {
    # industry: (sub-industries, NAICS 4-digit)
    "Fintech": (["Payments", "Lending", "Wealth tech"], "5223"),
    "Healthtech": (["Care delivery", "Health data", "Pharmacy tech"], "6211"),
    "E-commerce": (["Marketplaces", "DTC brands"], "4541"),
    "Logistics": (["Freight tech", "Warehousing"], "4885"),
    "Marketing agency": (["Digital agency", "Creative studio"], "5418"),
    "Manufacturing": (["Industrial equipment", "Components"], "3339"),
    "SaaS": (["Dev tools", "HR tech", "Security"], "5112"),
}
TECH_MODERN = ["Snowflake", "dbt", "Stripe", "Segment"]
TECH_OTHER = ["Excel", "QuickBooks", "Oracle EBS", "Google Sheets", "NetSuite", "SAP"]
COUNTRIES = [("US", ["CA", "NY", "TX", "WA", "MA", "IL", "GA"]), ("CA", ["ON", "BC"]), ("GB", ["ENG"]),
             ("DE", ["BE", "BY"])]
FUNDING = ["Seed", "Series A", "Series B", "Series C+", "Public", "Bootstrapped"]
USE_CASES = ["Close automation", "Revenue reconciliation", "Spend control", "Audit readiness"]
COMPETITORS = ["Competitor A", "Competitor B", "Competitor C"]


def name(rng, used):
    while True:
        n = rng.choice(SYL).capitalize() + rng.choice(SYL) + rng.choice(END)
        if n not in used:
            used.add(n)
            return n


def company(rng, used, good):
    """A company row. good=True draws from the planted ICP."""
    if good:
        ind = rng.choice(["Fintech", "Fintech", "Healthtech", "Healthtech", "SaaS"])
        emp = rng.randint(200, 999)
        tech = rng.sample(TECH_MODERN, rng.randint(2, 3)) + rng.sample(TECH_OTHER, rng.randint(0, 1))
        ctype = rng.choice(["AI-native", "Digital-native", "Digital-native"])
        fund = rng.choice(["Series B", "Series C+", "Series C+", "Public"])
    else:
        ind = rng.choice(list(INDUSTRIES))
        emp = rng.choice([rng.randint(5, 60), rng.randint(60, 199), rng.randint(200, 999),
                          rng.randint(1000, 8000)])
        tech = rng.sample(TECH_OTHER, rng.randint(1, 3)) + rng.sample(TECH_MODERN, rng.randint(0, 1))
        ctype = rng.choice(["Traditional", "Legacy-industrial", "Digital-native"])
        fund = rng.choice(FUNDING)
    if good and rng.random() < 0.3:  # real ICPs are fuzzy: some good accounts break the pattern
        noise = rng.choice(["ind", "emp", "type", "fund"])
        ind = rng.choice(list(INDUSTRIES)) if noise == "ind" else ind
        emp = rng.randint(60, 4000) if noise == "emp" else emp
        ctype = rng.choice(["Traditional", "Digital-native"]) if noise == "type" else ctype
        fund = rng.choice(FUNDING) if noise == "fund" else fund
    if not good and rng.random() < 0.2:
        ctype = rng.choice(["AI-native", "Digital-native"])
    country, states = rng.choice(COUNTRIES)
    n = name(rng, used)
    subs, naics = INDUSTRIES[ind]
    return {
        "company": n,
        "domain": n.lower() + ".example",
        "industry": ind,
        "sub_industry": rng.choice(subs),
        "naics": naics + str(rng.randint(10, 99)),
        "employees": emp,
        "country": country,
        "state": rng.choice(states),
        "funding_stage": fund,
        "company_type": ctype,
        "use_case": rng.choice(USE_CASES),
        "tech_stack": ";".join(sorted(set(tech))),
        "gtm_share_pct": round(rng.uniform(12, 30) if good else rng.uniform(3, 18), 1),
    }


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


FREE_MAIL_SAMPLES = ["gmail.com", "yahoo.co.uk", "outlook.com", "proton.me", "gmx.de", "qq.com"]


def icp_data(rng, out, extra=None):
    used = set()
    customers, lost, prospects = [], [], []
    for i in range(140):
        good = i < 60
        c = company(rng, used, good)
        seats = max(5, int(c["employees"] * rng.uniform(0.04, 0.12)))
        arr = seats * 1200
        churned = (not good and rng.random() < 0.35) or (good and rng.random() < 0.05)
        reason = ""
        if churned:
            if c["industry"] == "Marketing agency" or c["employees"] < 60:
                reason = rng.choice(["Low adoption", "No real need", "Too small to use it"])
            else:
                reason = rng.choice(["Acquired", "Price", "Missing feature", "Low adoption", ""])
        nrr = (rng.uniform(112, 145) if good else rng.uniform(80, 112)) if not churned else 0
        start = dt.date(2023, 1, 1) + dt.timedelta(days=rng.randint(0, 900))
        customers.append({**c, "account_id": f"C{i+1:04d}", "status": "churned" if churned else "active",
                          "churn_reason": reason, "arr": arr, "nrr_pct": round(nrr, 1),
                          "start_date": start.isoformat(),
                          "sales_cycle_days": rng.randint(25, 60) if good else rng.randint(40, 140)})
    for i in range(110):
        good = rng.random() < 0.45
        c = company(rng, used, good)
        if good:
            reason = rng.choice(["Lost to competitor", "Lost to competitor", "Timing", "Budget freeze",
                                 "No decision", "Champion left"])
        elif c["industry"] == "Marketing agency" or c["employees"] < 60:
            reason = rng.choice(["No real need", "Too small to use it", "Wrong buyer"])
        else:
            reason = rng.choice(["Missing feature", "Security review", "Price", "", "Other"])
        lost.append({**c, "opportunity_id": f"L{i+1:04d}", "lost_reason": reason,
                     "competitor": rng.choice(COMPETITORS) if reason == "Lost to competitor" else "",
                     "amount": max(5, int(c["employees"] * rng.uniform(0.04, 0.12))) * 1200})
    for i in range(200):
        c = company(rng, used, rng.random() < 0.3)
        # prospects have patchy data, like real lists
        for f, p in (("tech_stack", 0.55), ("funding_stage", 0.3), ("company_type", 0.5),
                     ("gtm_share_pct", 0.6), ("use_case", 0.7), ("sub_industry", 0.2)):
            if rng.random() < p:
                c[f] = ""
        c["engagement"] = rng.choice(["", "", "low", "low", "high"])
        prospects.append({"prospect_id": f"P{i+1:04d}", **c})
    if extra is not None:
        picks = extra.sample(range(len(prospects)), len(FREE_MAIL_SAMPLES) + 5)
        for idx, dom in zip(picks, FREE_MAIL_SAMPLES):
            prospects[idx]["domain"] = dom   # a record keyed on someone's personal email
        for idx in picks[len(FREE_MAIL_SAMPLES):]:
            prospects[idx]["domain"] = "https://www." + prospects[idx]["domain"] + "/"
    write(os.path.join(out, "customers.csv"), customers)
    write(os.path.join(out, "lost_deals.csv"), lost)
    write(os.path.join(out, "prospects.csv"), prospects)


PRICE_BOOK = [
    {"product": "Platform seat", "unit": "seat/year", "list_price": 1200},
    {"product": "Reconciliation add-on", "unit": "seat/year", "list_price": 400},
    {"product": "Premium support", "unit": "account/year", "list_price": 6000},
]


def quarter_end(d):
    q_end_month = ((d.month - 1) // 3 + 1) * 3
    nxt = dt.date(d.year + (q_end_month == 12), q_end_month % 12 + 1, 1)
    return nxt - dt.timedelta(days=1)


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year
    days = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return dt.date(y, m + 1, min(d.day, days[m]))


def deal_data(rng, out, extra=None):
    reps = [f"R{n:02d}" for n in range(1, 9)]
    approvers = ["", "Manager", "VP Sales", "CFO"]
    deals, invoices = [], []
    asof = dt.date(2026, 11, 30)
    inv_n = 0
    for i in range(160):
        rep = rng.choice(reps)
        close = dt.date(2025, 1, 1) + dt.timedelta(days=rng.randint(0, 640))
        late_q = (quarter_end(close) - close).days < 14
        base = rng.choice([0, 0, 5, 8, 10, 12, 15, 18, 20, 25])
        disc = base + (12 if rep == "R07" else 0) + (8 if late_q else 0) + rng.uniform(-1.5, 1.5) * (base > 0)
        if rng.random() < 0.35:
            disc = round(disc / 5) * 5  # round-number habit
        disc = max(0, min(55, round(disc, 1)))
        if extra is not None and 30 <= disc < 32:
            disc = round(extra.uniform(28.0, 29.9), 1)   # shaped to stay under the CFO line
        term = rng.choice([12, 12, 12, 24, 36, 36, 48])
        seats = rng.randint(10, 160)
        lines = [("Platform seat", seats)]
        if rng.random() < 0.4:
            lines.append(("Reconciliation add-on", seats))
        if rng.random() < 0.2:
            lines.append(("Premium support", 1))
        need = 0 if disc < 10 else 1 if disc < 20 else 2 if disc < 30 else 3
        appr_idx = need if rng.random() > 0.18 else max(0, need - 1)  # some under-approved
        terms = []
        if rng.random() < 0.12:
            terms.append(f"free_months:{rng.choice([1, 2, 3])}")
        if rng.random() < 0.06:
            terms.append("opt_out")
        if rng.random() < 0.05:
            terms.append("mfn")
        pay = rng.choice(["annual_upfront"] * 6 + ["net_60", "quarterly", "monthly"])
        segment = "Enterprise" if seats > 100 else "Mid-market" if seats > 40 else "Startups"
        if extra is not None and segment == "Enterprise" and extra.random() < 0.4:
            terms.append("price_lock")   # an exception granted so often it is really a standard term
        expiry = ""
        if extra is not None and disc > 0 and extra.random() >= 0.25:
            expiry = add_months(close, 12).isoformat()
        uplift = rng.choice([0, 0, 5, 7]) if term > 12 else 0
        start = close + dt.timedelta(days=rng.choice([0, 1, 14, 30]))
        did = f"D{i+1:04d}"
        reason = "" if rng.random() < 0.5 or disc == 0 else rng.choice(
            ["multi-year", "competitive", "volume", "reference", "strategic"])
        status = "won" if rng.random() < (0.72 if disc >= 15 else 0.6) else "lost"
        for prod, qty in lines:
            lp = next(p["list_price"] for p in PRICE_BOOK if p["product"] == prod)
            if rng.random() < 0.03:
                lp = lp * 0.9  # stale list price on the quote
            net = round(lp * (1 - disc / 100), 2)
            if rng.random() < 0.03:
                net = round(net * 0.95, 2)  # math error / hidden extra discount
            deals.append({
                "deal_id": did, "account": f"Account {i+1:03d}", "rep": rep, "segment": segment,
                "status": status, "close_date": close.isoformat(), "product": prod, "quantity": qty,
                "list_price": lp, "net_price": net, "discount_pct": disc, "term_months": term,
                "payment_terms": pay, "contract_start": start.isoformat(),
                "billing_start": "", "uplift_pct": uplift, "nonstandard_terms": ";".join(terms),
                "approver_role": approvers[appr_idx] if need else "",
                "discount_reason": reason, **({"discount_expiry": expiry} if extra is not None else {}),
            })
        if status != "won":
            continue
        # invoices: in advance, annual on contract anniversaries, or monthly / quarterly when the
        # payment terms say so (so reconciliation sees sub-annual billing), with planted problems
        annual = sum(r["net_price"] * r["quantity"] for r in deals if r["deal_id"] == did)
        free = next((int(t.split(":")[1]) for t in terms if t.startswith("free_months")), 0)
        gap = 45 if rng.random() < 0.1 else 0
        drop_uplift = uplift and rng.random() < 0.5
        skip_all = rng.random() < 0.04
        per = {"monthly": 1, "quarterly": 3}.get(pay, 12)
        first = start + dt.timedelta(days=gap)
        for y in range(term // 12):
            if skip_all:
                break
            amt_year = annual * ((1 + uplift / 100) ** y if not drop_uplift else 1)
            if y == 0 and free:
                amt_year = amt_year * (12 - free) / 12
            for j in range(12 // per):
                if per == 12:
                    period_start = start + dt.timedelta(days=365 * y + gap)
                    period_end = period_start + dt.timedelta(days=364)
                else:
                    period_start = add_months(first, 12 * y + j * per)
                    period_end = add_months(first, 12 * y + (j + 1) * per) - dt.timedelta(days=1)
                if period_start > asof:
                    break
                inv_n += 1
                invoices.append({"invoice_id": f"I{inv_n:05d}", "deal_id": did,
                                 "invoice_date": period_start.isoformat(),
                                 "period_start": period_start.isoformat(),
                                 "period_end": period_end.isoformat(),
                                 "amount": round(amt_year * per / 12, 2)})
    for r in deals:
        r["billing_start"] = next((v["period_start"] for v in invoices if v["deal_id"] == r["deal_id"]), "")
    write(os.path.join(out, "deals.csv"), deals)
    write(os.path.join(out, "invoices.csv"), invoices)
    write(os.path.join(out, "price_book.csv"), PRICE_BOOK)


SAMPLE_README = """# Sample data

Every company, rep, contact and amount here is made up. Company domains end in `.example`; a few
prospects and contacts use public free-mail domains (gmail.com and similar) on purpose, so the
free-mail checks have something to find. Each generator is deterministic: same seed, same files.

| Files | Skill | Generator |
|---|---|---|
| `customers.csv`, `lost_deals.csv`, `prospects.csv` | revops-icp-scoring | `tools/make_sample_data.py` (seed %d) |
| `deals.csv`, `price_book.csv`, `invoices.csv` | revops-deal-desk | `tools/make_sample_data.py` |
| `territory_accounts.csv`, `territory_reps.csv`, `territory_history.csv` | revops-territories | `tools/make_territories_data.py` |
| `pipeline_opportunities.csv`, `pipeline_targets.csv`, `pipeline_stage_history.csv`, `pipeline_close_date_history.csv`, `pipeline_snapshots.csv`, `pipeline_forecast_calls.csv` | revops-pipeline-forecast | `tools/make_pipeline_data.py` |
| `crm_opportunities.csv`, `crm_accounts.csv`, `crm_contacts.csv`, `crm_contact_roles.csv`, `crm_fields.csv`, `crm_users.csv`, `crm_stages.csv` | revops-data-audit | `tools/make_audit_data.py` |
| `revenue_arr_movements.csv`, `revenue_arr_bridge.csv`, `revenue_retention.csv`, `revenue_closed_won_daily.csv`, `revenue_forecast_tiers.csv`, `revenue_targets.csv`, `revenue_pipeline_coverage.csv`, `revenue_at_risk.csv`, `journey_touchpoints.csv`, `journey_milestones.csv` | revops-dashboards (revenue overview) | `tools/make_revenue_data.py` |

Each generator plants known problems (duplicates, discount clusters, a concentrated book, a
late-moving forecaster and so on) so the reports have findings, and the tests check that each one
is found. Header-only versions of every input are in each skill's `templates/` folder. The
dashboards in `examples/dashboards/` are drawn from these files by `tools/make_dashboard_examples.py`.
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sample-data"))
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    icp_data(random.Random(a.seed), a.out, random.Random(a.seed + 2))
    deal_data(random.Random(a.seed + 1), a.out, random.Random(a.seed + 3))
    with open(os.path.join(a.out, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(SAMPLE_README % a.seed)
    print(json.dumps({"out": os.path.abspath(a.out), "files": sorted(os.listdir(a.out))}))


if __name__ == "__main__":
    main()
