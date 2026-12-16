#!/usr/bin/env python3
"""Generate the pack's simulated sample dataset. Every company, rep and number is invented.

The data describes a simulated B2B SaaS seller ("Ledgerline", a finance-ops product priced per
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
  - deal desk, deal process (deal_events, quotes, signed_orders, approval_requests): security reviews asked for
    late, redlines on small deals, discounts first offered at proposal, won deals with no quote, quotes that
    differ from the signed order and slow approvals, each with decoys that must not be flagged;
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
    return deals


def add_business_hours(start, hours, day=(9, 17)):
    """start plus this many business hours, Monday to Friday, day[0]:00 to day[1]:00."""
    t, left = start, float(hours)
    while True:
        if t.weekday() >= 5 or t.hour >= day[1]:
            t = dt.datetime.combine(t.date() + dt.timedelta(days=1), dt.time(day[0]))
            continue
        if t.hour < day[0]:
            t = dt.datetime.combine(t.date(), dt.time(day[0]))
        room = (dt.datetime.combine(t.date(), dt.time(day[1])) - t).total_seconds() / 3600
        if left <= room:
            return t + dt.timedelta(hours=left)
        left -= room
        t = dt.datetime.combine(t.date() + dt.timedelta(days=1), dt.time(day[0]))


def weekday_at(d, hour):
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return dt.datetime.combine(d, dt.time(hour))


def deal_process_data(deal_rows, out, rng):
    """The deal-process inputs for revops-deal-desk (deal events, quote history, signed orders, approval requests),
    each with planted problems and decoys beside them. Drawn from its own random stream and written to new files,
    so the deal desk files above don't move. Returns what was planted, for the tests."""
    deals = {}
    for r in deal_rows:
        d = deals.setdefault(r["deal_id"], {**r, "net": 0.0})
        d["net"] += r["net_price"] * r["quantity"]
    won = [d for d in deals.values() if d["status"] == "won"]
    lost = [d for d in deals.values() if d["status"] != "won"]
    close = {d["deal_id"]: dt.date.fromisoformat(d["close_date"]) for d in deals.values()}
    p = {k: [] for k in ("late_security_review", "decoy_security_review", "redline_below_floor", "early_discount",
                         "decoy_early_discount", "won_without_quote", "quotes_without_opportunity",
                         "quote_order_mismatch", "decoy_quote_order", "approval_over_sla", "decoy_approval")}

    # deal events: contracts for every won deal, security reviews on Enterprise deals
    events = []

    def ev(did, kind, day, stage, seg):
        events.append({"deal_id": did, "event": kind, "date": day.isoformat(), "stage": stage, "segment": seg})
    ent = [d for d in won if d["segment"] == "Enterprise"]
    late_commit, late_window, decoys = ent[0:2], ent[2:4], ent[4:7]
    for d in won:
        did, seg, c = d["deal_id"], d["segment"], close[d["deal_id"]]
        lead = {"Enterprise": rng.randint(12, 40), "Mid-market": rng.randint(4, 14)}.get(seg, rng.randint(1, 5))
        sent = c - dt.timedelta(days=lead)
        ev(did, "legal_sent", sent, "Negotiation", seg)
        rounds = rng.randint(1, 3) if seg == "Enterprise" else 0
        if seg == "Startups" and len(p["redline_below_floor"]) < 3:
            rounds = 1
            p["redline_below_floor"].append(did)
        for k in range(rounds):
            ev(did, "redline_round", sent + dt.timedelta(days=(k + 1) * max(1, lead // (rounds + 1))), "Negotiation", seg)
        ev(did, "signed", c, "Closed Won", seg)
        if seg != "Enterprise":
            continue
        if d in late_commit:
            req, stage = c - dt.timedelta(days=rng.randint(5, 20)), "Commit"
            p["late_security_review"].append(did)
        elif d in late_window:
            req, stage = c - dt.timedelta(days=rng.randint(10, 25)), "Proposal"
            p["late_security_review"].append(did)
        elif d is decoys[0]:
            req, stage = c - dt.timedelta(days=rng.randint(31, 40)), "Demo"        # just outside the window
            p["decoy_security_review"].append(did)
        elif d in decoys[1:]:
            req, stage = c - dt.timedelta(days=rng.randint(45, 60)), "Negotiation"  # not a late stage, not near close
            p["decoy_security_review"].append(did)
        else:
            req, stage = c - dt.timedelta(days=rng.randint(45, 120)), rng.choice(["Discovery", "Demo"])
        ev(did, "security_review_requested", req, stage, seg)
        ev(did, "security_review_completed", min(c, req + dt.timedelta(days=rng.randint(4, 21))), stage, seg)
    write(os.path.join(out, "deal_events.csv"), events)

    # quote history: a 0% proposal quote, then the negotiated one; some deals discount at proposal already
    quotes, qn = [], 0
    no_quote = {d["deal_id"] for d in won[5:9]}
    p["won_without_quote"] = sorted(no_quote)
    early = {d["deal_id"] for d in won[10:15] if float(d["discount_pct"]) > 0}
    early |= {d["deal_id"] for d in lost[:6] if float(d["discount_pct"]) > 0}
    primary_total = {}
    for d in sorted(deals.values(), key=lambda x: x["deal_id"]):
        did = d["deal_id"]
        if did in no_quote:
            continue
        disc, c, term = float(d["discount_pct"]), close[did], int(d["term_months"])
        list_total = d["net"] / (1 - disc / 100) if disc < 100 else 0.0
        first_disc = disc if did in early else 0.0
        for stage, back, dd, prim in (("Proposal", rng.randint(30, 60), first_disc, "no"),
                                      ("Negotiation", rng.randint(3, 20), disc, "yes")):
            qn += 1
            total = round(list_total * (1 - dd / 100) * term / 12, 2)
            quotes.append({"quote_id": f"Q{qn:05d}", "deal_id": did, "stage": stage,
                           "created": (c - dt.timedelta(days=back)).isoformat(), "discount_pct": dd,
                           "quote_total": total, "currency": "USD", "primary": prim})
            if prim == "yes":
                primary_total[did] = total
        if did in early:
            p["early_discount"].append(did)
        elif disc > 0 and len(p["decoy_early_discount"]) < 5:
            p["decoy_early_discount"].append(did)   # a 0% proposal quote, discounted only at negotiation
    for _ in range(2):
        qn += 1
        quotes.append({"quote_id": f"Q{qn:05d}", "deal_id": "", "stage": "Proposal", "created": "2026-05-04",
                       "discount_pct": 0, "quote_total": 12000.0, "currency": "USD", "primary": ""})
        p["quotes_without_opportunity"].append(f"Q{qn:05d}")
    write(os.path.join(out, "quotes.csv"), quotes)

    # signed order totals, as revops-contract-extract's order_row.ts writes them
    orders = []
    quoted_won = [d for d in won if d["deal_id"] in primary_total]
    for i, d in enumerate(quoted_won):
        did, total = d["deal_id"], primary_total[d["deal_id"]]
        flags, value = "", total
        if 20 <= i < 24:
            value = round(total * (1 + rng.choice([-1, 1]) * rng.uniform(0.03, 0.10)), 2)
            p["quote_order_mismatch"].append(did)
        elif 24 <= i < 27:
            value = round(total * (1 + rng.uniform(-0.003, 0.003)), 2)   # rounding, inside the tolerance
            p["decoy_quote_order"].append(did)
        elif i == 27:
            value, flags = "", "not_found"
            p["decoy_quote_order"].append(did)
        orders.append({"deal_id": did, "order_total": value, "currency": "" if flags else "USD",
                       "page": "" if flags else 1, "source_field": "" if flags else "total_contract_value",
                       "confidence": "" if flags else "table_total", "flags": flags, "document": f"{did}_order_form.pdf"})
    write(os.path.join(out, "signed_orders.csv"), orders)

    # approval requests, timed in business hours
    reqs, rn = [], 0
    usual = {"Manager": (1, 6), "VP Sales": (2, 12), "CFO": (4, 14)}
    approved = [d for d in won if d["approver_role"]]
    for i, d in enumerate(approved):
        rn += 1
        rid, level = f"AR{rn:04d}", d["approver_role"]
        start = weekday_at(close[d["deal_id"]] - dt.timedelta(days=rng.randint(5, 30)), rng.randint(9, 14))
        hours = rng.uniform(*usual[level])
        if i in (3, 9, 15, 21) and level != "Manager":
            hours = rng.uniform(20, 40)
            p["approval_over_sla"].append(rid)
        elif i in (6, 12, 18):
            start = weekday_at(start.date(), 9)
            start = dt.datetime.combine(start.date() + dt.timedelta(days=(4 - start.weekday()) % 7), dt.time(16))
            hours = rng.choice([1.5, 2.0, 2.5])              # Friday 16:00 to Monday morning: ~66 hours, not slow
            p["decoy_approval"].append(rid)
        elif i in (2, 8) and level == "Manager":
            hours = rng.uniform(10, 14)
            p["approval_over_sla"].append(rid)
        decided = add_business_hours(start, hours)
        reqs.append({"request_id": rid, "deal_id": d["deal_id"], "level": level,
                     "requested_at": start.isoformat(timespec="minutes"),
                     "decided_at": decided.isoformat(timespec="minutes"), "decision": "approved"})
    rn += 1
    reqs.append({"request_id": f"AR{rn:04d}", "deal_id": approved[0]["deal_id"], "level": "CFO",
                 "requested_at": "2026-11-27T10:00", "decided_at": "", "decision": ""})   # still open
    write(os.path.join(out, "approval_requests.csv"), reqs)
    return p


SAMPLE_README = """# Sample data

Every company, rep, contact and amount here is simulated. Company domains end in `.example`; a few
prospects and contacts use public free-mail domains (gmail.com and similar) on purpose, so the
free-mail checks have something to find. Each generator is deterministic: same seed, same files.

| Files | Skill | Generator |
|---|---|---|
| `customers.csv`, `lost_deals.csv`, `prospects.csv` | revops-icp-scoring | `tools/make_sample_data.py` (seed %d) |
| `deals.csv`, `price_book.csv`, `invoices.csv`, `deal_events.csv`, `quotes.csv`, `signed_orders.csv`, `approval_requests.csv` | revops-deal-desk | `tools/make_sample_data.py` |
| `territory_accounts.csv`, `territory_reps.csv`, `territory_history.csv` | revops-territories | `tools/make_territories_data.py` |
| `pipeline_opportunities.csv`, `pipeline_targets.csv`, `pipeline_stage_history.csv`, `pipeline_close_date_history.csv`, `pipeline_snapshots.csv`, `pipeline_forecast_calls.csv` | revops-pipeline-health-forecast | `tools/make_pipeline_data.py` |
| `crm_opportunities.csv`, `crm_accounts.csv`, `crm_contacts.csv`, `crm_contact_roles.csv`, `crm_fields.csv`, `crm_users.csv`, `crm_stages.csv` | revops-crm-data-audit | `tools/make_audit_data.py` |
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
    deals = deal_data(random.Random(a.seed + 1), a.out, random.Random(a.seed + 3))
    deal_process_data(deals, a.out, random.Random(a.seed + 5))
    with open(os.path.join(a.out, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(SAMPLE_README % a.seed)
    print(json.dumps({"out": os.path.abspath(a.out), "files": sorted(os.listdir(a.out))}))


if __name__ == "__main__":
    main()
