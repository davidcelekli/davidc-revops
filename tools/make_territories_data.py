#!/usr/bin/env python3
"""Generate simulated sample data for the revops-territories skill. Every company, rep and number
is invented; domains end in .example.

Writes ONLY these files (the shared sample-data/README.md belongs to make_sample_data.py):
  territory_accounts.csv   one row per account, with owner, parent, firmographics, pipeline, ARR
  territory_reps.csv       the rep roster: segment, start date, quota, OTE, location, active
  territory_history.csv    closed deals and churn per account: outcome, amount, cycle days, rep

Planted patterns, so the skill has something real to find:
  - R03 (Mid-market, a peer group of 10 active reps) carries about 40% more potential than the
    peer mean; several of R03's accounts have open pipeline and must not move;
  - in Enterprise, Fintech wins far more often than other industries (about 60% vs 22%); in Startups
    and Mid-market industry makes no difference; deal size and cycle rise with company size;
  - four subsidiaries sit with a different rep from their parent: one has an open deal (must stay
    until it closes) and one is a large customer (needs a handover note);
  - R15 (Enterprise) has one company holding about half of the book's potential (concentrated);
  - duplicate rows (same ID, and same domain under a new ID), a few unowned accounts, a rep who
    is leaving (R23) and a rep in ramp (R10);
  - company type and use case are only partly filled in, as in real exports.

Standard library only. Deterministic: same seed, same files.

    python3 tools/make_territories_data.py [--out sample-data] [--seed 11]
"""

import argparse
import csv
import datetime as dt
import json
import os
import random

AS_OF = dt.date(2026, 12, 1)
SYL = ["bram", "cor", "dell", "fen", "gar", "hol", "isk", "jun", "kel", "lum", "mar", "nor", "orb",
       "pel", "quin", "ros", "sal", "tor", "ulm", "ver", "wex", "yar", "zan", "ash", "bel", "cal"]
END = ["ly", "io", "ware", "labs", "base", "flow", "stack", "hq", "works", "grid", "point", "path"]

INDUSTRIES = {
    # industry: [(sub-industry, NAICS 6-digit prefix pool)]
    "Fintech": [("Payments", "522320"), ("Lending", "522291"), ("Wealth tech", "523920")],
    "Healthtech": [("Care delivery", "621111"), ("Health data", "541511"), ("Pharmacy tech", "456110")],
    "SaaS": [("Dev tools", "513210"), ("HR tech", "541612"), ("Security", "541519")],
    "Logistics": [("Freight tech", "488510"), ("Warehousing", "493110")],
    "Manufacturing": [("Industrial equipment", "333249"), ("Components", "334418")],
}
COUNTRIES = [("US", 0.6), ("CA", 0.1), ("GB", 0.1), ("DE", 0.08), ("FR", 0.06), ("AU", 0.06)]
US_STATES = [("CA", "94"), ("NY", "10"), ("TX", "75"), ("WA", "98"), ("MA", "02"), ("IL", "60"), ("GA", "30")]
OTHER_STATES = {"CA": ["ON", "BC"], "GB": ["ENG", "SCT"], "DE": ["BE", "BY"], "FR": ["IDF"], "AU": ["NSW", "VIC"]}
TYPES = ["AI-native", "Digital-native", "Traditional", "Legacy-industrial"]
USE_CASES = ["Close automation", "Revenue reconciliation", "Spend control", "Audit readiness"]
FUNDING = {"Startups": ["Seed", "Series A", "Bootstrapped"], "Mid-market": ["Series B", "Series C+", "Bootstrapped"],
           "Enterprise": ["Series C+", "Public", "Private equity"]}
# segment: (employee range, potential per employee, quota, OTE, cycle days, deal size range)
SEGMENTS = {
    "Startups": ((12, 95), 1200, 450_000, 110_000, (20, 45), (30_000, 60_000)),
    "Mid-market": ((110, 950), 640, 1_200_000, 260_000, (45, 90), (90_000, 250_000)),
    "Enterprise": ((1200, 9000), 180, 2_800_000, 600_000, (90, 200), (150_000, 400_000)),
}
BOOK_TARGET = {"Startups": 1_800_000, "Mid-market": 6_000_000, "Enterprise": 16_000_000}


def name(rng, used):
    while True:
        n = rng.choice(SYL).capitalize() + rng.choice(SYL) + rng.choice(END)
        if n not in used:
            used.add(n)
            return n


def pick_weighted(rng, pairs):
    x, acc = rng.random(), 0.0
    for v, w in pairs:
        acc += w
        if x < acc:
            return v
    return pairs[-1][0]


def company(rng, used, seg, aid):
    (lo, hi), per_emp, *_ = SEGMENTS[seg]
    emp = rng.randint(lo, hi)
    ind = rng.choice(sorted(INDUSTRIES))
    sub, naics = rng.choice(INDUSTRIES[ind])
    country = pick_weighted(rng, COUNTRIES)
    if country == "US":
        state, zp = rng.choice(US_STATES)
        zipc = zp + f"{rng.randint(0, 999):03d}"
    else:
        state, zipc = rng.choice(OTHER_STATES[country]), ""
    n = name(rng, used)
    fit = rng.randint(35, 95)
    potential = int(round(emp * per_emp * rng.uniform(0.7, 1.3) * (0.6 + fit / 200), -2))
    return {
        "account_id": aid, "account_name": n, "domain": n.lower() + ".example", "parent_account_id": "",
        "employees": emp, "annual_revenue": int(round(emp * rng.uniform(120_000, 260_000), -3)),
        "country": country, "state": state, "postal_code": zipc, "industry": ind, "sub_industry": sub,
        "naics": naics, "use_case": rng.choice(USE_CASES) if rng.random() < 0.7 else "",
        "company_type": rng.choice(TYPES) if rng.random() < 0.6 else "",
        "funding_stage": rng.choice(FUNDING[seg]), "owner": "", "open_pipeline": 0, "arr": 0,
        "fit_score": fit, "potential": potential, "engagement": rng.choice(["high", "medium", "low", "low"]),
        "locked": "", "_seg": seg,
    }


def build(rng):
    used, accounts, reps = set(), [], []
    layout = [("Mid-market", 10), ("Enterprise", 6), ("Startups", 6)]
    n = 0
    for seg, count in layout:
        for _ in range(count):
            n += 1
            rid = f"R{n:02d}"
            start = AS_OF - dt.timedelta(days=rng.randint(400, 1500))
            if rid == "R10":
                start = AS_OF - dt.timedelta(days=60)          # in ramp
            _, _, quota, ote, *_ = SEGMENTS[seg]
            reps.append({"rep": rid, "role": "AE", "segment": seg, "start_date": start.isoformat(),
                         "quota": quota, "ote": ote, "location": rng.choice(["US-East", "US-West", "UK", "DE"]),
                         "active": "yes"})
    reps.append({"rep": "R23", "role": "AE", "segment": "Mid-market", "start_date": "2023-04-03",
                 "quota": 800_000, "ote": 180_000, "location": "US-East", "active": "no"})   # leaving
    aid = 0
    for r in reps:
        seg = r["segment"]
        target = BOOK_TARGET[seg] * (1.5 if r["rep"] == "R03" else rng.uniform(0.94, 1.06))
        if r["rep"] == "R23":
            target = BOOK_TARGET[seg] * 0.5
        total = 0.0
        while total < target:
            aid += 1
            c = company(rng, used, seg, f"T{aid:04d}")
            c["owner"] = r["rep"]
            total += c["potential"]
            accounts.append(c)
    for c in accounts:
        if rng.random() < 0.5:
            c["open_pipeline"] = int(round(c["potential"] * rng.uniform(0.6, 1.6), -2))
        if rng.random() < 0.35:
            c["arr"] = int(round(c["potential"] * rng.uniform(0.15, 0.4), -2))
        if rng.random() < 0.15:   # potential not in the export for some rows: the skill uses a proxy
            c["potential"] = ""
    # R03: several accounts with open pipeline that must not move, plus an explicit lock
    r03 = [c for c in accounts if c["owner"] == "R03"]
    for c in sorted(r03, key=lambda c: c["potential"] or 0)[:6]:
        c["open_pipeline"] = 60_000
    r03[0]["locked"] = "yes"
    # parent/child families
    mm_ent = [c for c in accounts if c["_seg"] in ("Mid-market", "Enterprise") and c["owner"] != "R23"]
    parents = rng.sample(mm_ent, 18)
    families = []
    for i, p in enumerate(parents):
        for k in range(rng.randint(1, 2)):
            aid += 1
            ch = company(rng, used, "Mid-market", f"T{aid:04d}")
            ch.update({"parent_account_id": p["account_id"], "owner": p["owner"], "industry": p["industry"],
                       "sub_industry": p["sub_industry"], "naics": p["naics"],
                       "account_name": p["account_name"] + f" {['Europe', 'Labs', 'Services'][k]}",
                       "domain": f"{['eu', 'labs', 'svc'][k]}.{p['domain']}"})
            ch["_seg"] = p["_seg"]
            families.append((p, ch))
            accounts.append(ch)
    reps_in = {r["rep"]: r["segment"] for r in reps if r["active"] == "yes"}
    split = [(p, ch) for p, ch in families][:4]
    for j, (p, ch) in enumerate(split):
        peers = sorted(x for x, s in reps_in.items() if s == p["_seg"] and x != p["owner"] and x != "R03")
        ch["owner"] = peers[j % len(peers)]
        ch["open_pipeline"] = 0
        ch["arr"] = 0
        ch["engagement"] = "low"
    split[0][1]["open_pipeline"] = 40_000                     # open deal: stays until it closes
    split[1][1]["arr"] = 85_000                               # large customer: handover note
    # R15 (Enterprise): one company holds about half the book's potential (3/4 of the supplied values; the
    # rest are proxies and subsidiaries). The others shrink so the total is unchanged; no random draws.
    r15 = [c for c in accounts if c["owner"] == "R15" and c["potential"] != "" and not c["parent_account_id"]]
    total = sum(c["potential"] for c in r15)
    top = max(r15, key=lambda c: (c["potential"], c["account_id"]))
    rest = total - top["potential"]
    for c in r15:
        c["potential"] = int(round(total * 0.75, -2)) if c is top else int(round(c["potential"] * total * 0.25 / rest, -2))
    # duplicates, unowned accounts
    dups = []
    for c in rng.sample(accounts, 3):
        dups.append(dict(c))                                  # exact repeat of an ID
    for c in rng.sample(accounts, 3):
        aid += 1
        d = dict(c)
        d.update({"account_id": f"T{aid:04d}", "owner": "", "open_pipeline": 0, "arr": 0})
        dups.append(d)                                        # same domain, new ID
    accounts += dups
    for c in rng.sample([c for c in accounts if not c["parent_account_id"]], 8):
        if c["owner"] != "R03" and not c["open_pipeline"]:
            c["owner"] = ""
    return accounts, reps


def history(rng, accounts):
    rows, n = [], 0
    seen = set()
    for c in accounts:
        if c["account_id"] in seen:
            continue
        seen.add(c["account_id"])
        seg = c["_seg"]
        *_, cyc, size = SEGMENTS[seg]
        deals = {"Startups": rng.randint(1, 3), "Mid-market": rng.randint(2, 3), "Enterprise": rng.randint(3, 5)}[seg]
        p_win = 0.6 if (seg == "Enterprise" and c["industry"] == "Fintech") else 0.22
        won_any = False
        for _ in range(deals):
            n += 1
            won = rng.random() < p_win
            won_any |= won
            close = AS_OF - dt.timedelta(days=rng.randint(10, 700))
            rows.append({"deal_id": f"H{n:05d}", "account_id": c["account_id"], "rep": c["owner"] or "",
                         "outcome": "won" if won else "lost", "amount": int(round(rng.uniform(*size), -2)),
                         "cycle_days": rng.randint(*cyc), "close_date": close.isoformat()})
        if won_any and rng.random() < 0.12:
            n += 1
            rows.append({"deal_id": f"H{n:05d}", "account_id": c["account_id"], "rep": c["owner"] or "",
                         "outcome": "churned", "amount": "", "cycle_days": "",
                         "close_date": (AS_OF - dt.timedelta(days=rng.randint(10, 200))).isoformat()})
    return rows


def write(path, rows):
    cols = [k for k in rows[0] if not k.startswith("_")]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sample-data"))
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = random.Random(a.seed)
    accounts, reps = build(rng)
    hist = history(rng, accounts)
    write(os.path.join(a.out, "territory_accounts.csv"), accounts)
    write(os.path.join(a.out, "territory_reps.csv"), reps)
    write(os.path.join(a.out, "territory_history.csv"), hist)
    print(json.dumps({"out": os.path.abspath(a.out), "accounts": len(accounts), "reps": len(reps),
                      "history": len(hist)}))


if __name__ == "__main__":
    main()
