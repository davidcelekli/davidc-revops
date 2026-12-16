#!/usr/bin/env python3
"""Generate simulated revenue and customer-journey data for the revops-dashboards revenue template.
Every company, person and number is invented; nothing comes from a real CRM.

Writes sample-data/revenue_*.csv and sample-data/journey_*.csv, plus identical copies under
skills/revops-dashboards/templates/data/ so the template spec runs where it stands:

  revenue_arr_movements.csv   month, account_id, account, segment, new, expansion, contraction, churn
                              (monthly by account, 2025-01 to 2026-11: eight quarters, the last to date)
  revenue_arr_bridge.csv      quarter, start, new, expansion, contraction, churn, end, net_new. Summed from
                              the movements, so every quarter reconciles to the cent
  revenue_retention.csv       quarter, window, window_end, nrr_pct, grr_pct, logos_start, logos_churned,
                              logo_churn_pct. NRR and GRR are cohort figures over the trailing 12 months to
                              window_end (customers paying 12 months earlier; GRR caps each at its starting
                              ARR), blank until 12 months of history exist; the logo columns are the quarter's
  revenue_closed_won_daily.csv date, quarter, amount: daily closed-won bookings, back-loaded the way
                              most B2B quarters are, for 2025-Q1 to 2026-11-30
  revenue_forecast_tiers.csv  quarter, tier, amount: commit, base and best case per quarter
  revenue_targets.csv         metric, period, window, target, source (NRR and GRR: the SaaS Capital 2025
                              survey medians, trailing 12 months, so value and benchmark share a window)
  revenue_at_risk.csv         account, segment, movement, arr_lost, month: every contraction or churn in the
                              current quarter (2026-10 to 2026-11), largest first: the dashboard's action list
  revenue_pipeline_coverage.csv quarter, open_pipeline, target, needed_coverage, coverage
  revenue_finance.csv         quarter, sm_expense, net_burn, gross_margin_pct, revenue, free_cash_flow, cash,
                              headcount, customers_start, customers_churned, ltv, cac: a simulated P&L summary for
                              the board metrics (magic number, CAC payback, burn multiple, Rule of 40, runway,
                              ARR per employee, logo churn rate, LTV:CAC). Derived from the bridge and retention
                              files, no random draws. 2026-Q4 runs to 2026-11-30 only (two months of burn).
                              Planted: LTV and CAC come with no churn basis column, so the dashboard shows
                              "not assessed" for LTV and LTV:CAC instead of a number nobody can check
  journey_touchpoints.csv     account_id, account, timestamp, channel, direction, subject, person
  journey_milestones.csv      account_id, milestone, date (first touch, MQL, deal created, closed won
                              or closed lost, renewals) for 40 accounts: won, lost, open and renewed

As of 2026-11-30, calendar fiscal year. Standard library only. Deterministic: same seed, same files.
"""

import csv
import datetime as dt
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTS = [os.path.join(ROOT, "sample-data"), os.path.join(ROOT, "skills", "revops-dashboards", "templates", "data")]
AS_OF = dt.date(2026, 11, 30)
SEED = 20261130

SYL_A = ["Tor", "Bram", "Lum", "Quin", "Orb", "Dell", "Isk", "Kel", "Sal", "Junf", "Vor", "Pell", "Hask", "Mir", "Tav"]
SYL_B = ["arstack", "garflow", "norstack", "lumware", "fenstack", "zanhq", "belbase", "ulmpath", "yarhq", "enworks",
         "ridge", "quill", "mantic", "tessel", "corvia"]
FIRST = ["Avery", "Blake", "Casey", "Devon", "Emery", "Finley", "Harper", "Jordan", "Kendall", "Logan", "Morgan",
         "Parker", "Quinn", "Reese", "Rowan", "Sawyer", "Taylor", "Wren"]
LAST = ["Arden", "Brook", "Calder", "Dane", "Ellis", "Frost", "Greer", "Hale", "Ives", "Kerr", "Lane", "Marsh",
        "Noble", "Oakes", "Pryce", "Quade", "Rowe", "Sloan"]
SEGMENTS = (("Enterprise", 90000, 240000), ("Mid-market", 30000, 90000), ("Startups", 8000, 30000))


def quarter_of(d):
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def quarter_bounds(label):
    y, q = int(label[:4]), int(label[-1])
    start = dt.date(y, 3 * (q - 1) + 1, 1)
    end = (dt.date(y + (q == 4), (3 * q) % 12 + 1, 1) - dt.timedelta(days=1))
    return start, end


def months():
    out, d = [], dt.date(2025, 1, 1)
    while d <= AS_OF:
        out.append(d)
        d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return out


def company(rng, taken):
    while True:
        n = rng.choice(SYL_A) + rng.choice(SYL_B)
        if n not in taken:
            taken.add(n)
            return n


def arr_data(rng):
    taken, accounts = set(), []
    for i in range(120):  # the book at the start of 2025
        seg, lo, hi = rng.choices(SEGMENTS, weights=(2, 4, 6))[0]
        accounts.append({"id": f"C{i + 1:04d}", "name": company(rng, taken), "seg": seg,
                         "arr": round(rng.uniform(lo, hi), -2), "since": None})
    opening = {a["id"]: a["arr"] for a in accounts}
    moves = []
    nxt = len(accounts)
    for m in months():
        for a in [a for a in accounts if a["arr"] > 0]:
            r = rng.random()
            row = {"new": 0.0, "expansion": 0.0, "contraction": 0.0, "churn": 0.0}
            if r < 0.006:
                row["churn"] = a["arr"]
                a["arr"] = 0.0
            elif r < 0.03:
                cut = round(a["arr"] * rng.uniform(0.05, 0.3), -2)
                row["contraction"] = cut
                a["arr"] -= cut
            elif r < 0.085:
                up = round(a["arr"] * rng.uniform(0.08, 0.4), -2)
                row["expansion"] = up
                a["arr"] += up
            else:
                continue
            moves.append([m.strftime("%Y-%m"), a["id"], a["name"], a["seg"], row["new"], row["expansion"],
                          row["contraction"], row["churn"]])
        for _ in range(rng.randint(2, 5)):  # new logos this month
            seg, lo, hi = rng.choices(SEGMENTS, weights=(1, 3, 6))[0]
            nxt += 1
            a = {"id": f"C{nxt:04d}", "name": company(rng, taken), "seg": seg, "arr": round(rng.uniform(lo, hi) * 0.8, -2),
                 "since": m}
            accounts.append(a)
            opening.setdefault(a["id"], 0.0)
            moves.append([m.strftime("%Y-%m"), a["id"], a["name"], a["seg"], a["arr"], 0.0, 0.0, 0.0])
    ttm = trailing_retention(opening, moves)
    # the bridge: sums of the movements, so each quarter reconciles exactly
    start = sum(v for v in opening.values())
    logos = sum(1 for v in opening.values() if v > 0)
    bridge, retention = [], []
    for q in sorted({quarter_of(dt.date(int(r[0][:4]), int(r[0][5:]), 1)) for r in moves}):
        rows = [r for r in moves if quarter_of(dt.date(int(r[0][:4]), int(r[0][5:]), 1)) == q]
        new, exp, con, chu = (round(sum(r[k] for r in rows), 2) for k in (4, 5, 6, 7))
        end = round(start + new + exp - con - chu, 2)
        churned = sum(1 for r in rows if r[7] > 0)
        bridge.append([q, round(start, 2), new, exp, con, chu, end, round(end - start, 2)])
        end_month, nrr, grr = ttm[q]
        retention.append([q, "trailing 12 months", end_month, nrr, grr, logos, churned, round(churned / logos * 100, 1)])
        logos += sum(1 for r in rows if r[4] > 0) - churned
        start = end
    return moves, bridge, retention


def trailing_retention(opening, moves):
    """{quarter: (window end month, NRR %, GRR %)}: cohort retention over the 12 months to the quarter's last month
    with data. The cohort is every account paying at the window's start; accounts that joined inside the window
    are left out, and GRR caps each account at its starting ARR (SaaS Capital's definition). Blank (None) until 12
    months of history exist. No random numbers: the replay is of the movements already drawn."""
    month_list = sorted({r[0] for r in moves})
    by_month = {}
    for r in moves:
        by_month.setdefault(r[0], []).append(r)
    arr, after = dict(opening), {}
    for m in month_list:
        for r in by_month.get(m, []):
            arr[r[1]] = arr.get(r[1], 0.0) + r[4] + r[5] - r[6] - r[7]
        after[m] = dict(arr)
    out = {}
    for m in month_list:
        q = quarter_of(dt.date(int(m[:4]), int(m[5:]), 1))
        out[q] = m  # the quarter's last month with data
    res = {}
    for q, m in out.items():
        k = month_list.index(m)
        if k < 11:
            res[q] = (m, None, None)
            continue
        before = after[month_list[k - 12]] if k >= 12 else opening
        cohort = {a: v for a, v in before.items() if v > 0}
        base = sum(cohort.values())
        now = after[m]
        nrr = sum(now.get(a, 0.0) for a in cohort) / base * 100
        grr = sum(min(now.get(a, 0.0), v) for a, v in cohort.items()) / base * 100
        res[q] = (m, round(nrr, 1), round(grr, 1))
    return res


def bookings(rng):
    """Daily closed won. Each quarter is back-loaded: about half lands in its last three weeks."""
    rows, totals = [], {}
    q0 = dt.date(2025, 1, 1)
    d = q0
    while d <= AS_OF:
        q = quarter_of(d)
        qs, qe = quarter_bounds(q)
        frac = ((d - qs).days + 1) / ((qe - qs).days + 1)
        weekday = d.weekday() < 5
        base = 9000 + 4000 * (int(q[:4]) - 2025) + 2500 * int(q[-1])
        lam = base * (0.55 + 1.6 * frac ** 3 + (2.2 if frac > 0.93 else 0)) * (1.0 if weekday else 0.15)
        amt = round(lam * rng.uniform(0.4, 1.6), -2) if rng.random() < (0.75 if weekday else 0.2) else 0.0
        if amt:
            rows.append([d.isoformat(), q, amt])
            totals[q] = totals.get(q, 0) + amt
        d += dt.timedelta(days=1)
    return rows, totals


def tiers_and_targets(totals, bridge, retention):
    cur = quarter_of(AS_OF)
    tiers, targets = [], []
    hist = [v for k, v in sorted(totals.items()) if k != cur]
    trend = hist[-1] * 1.06
    for q, mult in ((cur, 1.0), ("2027-Q1", 0.9)):
        base = round(trend * mult, -3)
        tiers += [[q, "commit", round(base * 0.9, -3)], [q, "base", base], [q, "best case", round(base * 1.12, -3)]]
        targets.append(["bookings", q, "quarter", round(base * 1.08, -3),
                        "[your targets] quarterly bookings quota set by finance"])
    end_arr = bridge[-1][6]
    targets += [
        ["arr", cur, "point in time", round(end_arr * 1.05, -4), "[your plan] board plan for year-end ARR"],
        ["net_new_arr", cur, "quarter", round((bridge[-2][6] - bridge[-2][1]) * 1.1, -3), "[your plan] operating plan"],
        ["nrr_pct", cur, "trailing 12 months", 101.0,
         "[survey] SaaS Capital 2025 median NRR, private B2B SaaS, trailing 12 months (a benchmark, not a plan)"],
        ["grr_pct", cur, "trailing 12 months", 91.0,
         "[survey] SaaS Capital 2025 median GRR, private B2B SaaS, trailing 12 months (a benchmark, not a plan)"],
        ["logo_churn_pct", cur, "quarter", 2.0, "[pack default] quarterly logo churn ceiling"],
    ]
    cov = [[cur, round(trend * 0.95, -3), round(trend * 1.08, -3), 2.5],
           ["2027-Q1", round(trend * 1.6, -3), round(trend * 0.97, -3), 2.5]]
    cov = [r + [round(r[1] / r[2], 2)] for r in cov]
    return tiers, targets, cov


FINANCE_HEAD = ["quarter", "sm_expense", "net_burn", "gross_margin_pct", "revenue", "free_cash_flow", "cash",
                "headcount", "customers_start", "customers_churned", "ltv", "cac"]
OPENING_CASH = 14000000.0   # made up: cash before 2025-Q1


def finance(bridge, retention):
    """Quarterly S&M, burn, gross margin, revenue and free cash flow, derived from the bridge (no random draws, so
    the other files are unchanged). Revenue is the quarter's average ARR / 4; S&M runs at 1.1x the ARR added
    by new and expansion; R&D and G&A at 55% of revenue. Cash falls by each quarter's burn from a simulated
    opening balance; headcount is ending ARR / $175K; customers come from the retention file's logo counts;
    LTV and CAC are a simulated finance team's figures, given with no churn basis on purpose."""
    logos = {r[0]: (r[5], r[6]) for r in retention}
    rows, cash = [], OPENING_CASH
    for k, (q, start, new, exp, _con, _chu, end, _nn) in enumerate(bridge):
        revenue = round((start + end) / 2 / 4, -2)
        gm = 74.0 + (k % 3)
        sm = round((new + exp) * 1.1, -2)
        burn = round(sm + 0.55 * revenue - revenue * gm / 100, -2)
        cash = round(cash - burn, -2)
        c0, ch = logos.get(q, (None, None))
        ltv = round(end / c0 * gm / 100 / max(0.04, ch / c0 * 4), -2) if c0 else ""
        cac = round(sm / 8, -2)
        rows.append([q, sm, burn, gm, revenue, -burn, cash, int(round(end / 175000)), c0, ch, ltv, cac])
    return rows


CHANNELS = ["web visit", "email", "call", "meeting", "event", "chat", "product usage"]
SUBJECTS = {"web visit": ["Pricing page", "Integrations page", "Case study", "Docs: getting started"],
            "email": ["Intro email", "Follow-up", "Proposal sent", "Security questionnaire", "Renewal notice"],
            "call": ["Discovery call", "Technical call", "Pricing call", "Check-in"],
            "meeting": ["Demo", "Workshop", "Business review", "Executive sponsor meeting"],
            "event": ["Webinar", "Regional meetup", "Conference booth"],
            "chat": ["Website chat", "Support chat"],
            "product usage": ["Trial sign-up", "Workspace created", "Seats added", "Weekly active usage"]}


def journeys(rng):
    taken, touches, miles = set(), [], []
    reps = [f"{rng.choice(FIRST)} {rng.choice(LAST)}" for _ in range(6)]
    outcomes = ["won"] * 14 + ["renewed"] * 8 + ["lost"] * 9 + ["open"] * 6 + ["pre_mql"] * 3
    rng.shuffle(outcomes)
    for i, outcome in enumerate(outcomes):
        aid, name = f"J{i + 1:03d}", company(rng, taken)
        first = dt.date(2024, 6, 1) + dt.timedelta(days=rng.randint(0, 520))
        if outcome == "renewed":
            first = dt.date(2024, 1, 15) + dt.timedelta(days=rng.randint(0, 200))
        if outcome in ("open", "pre_mql"):
            first = AS_OF - dt.timedelta(days=rng.randint(60, 200))
        mql = first + dt.timedelta(days=rng.randint(10, 75))
        deal = mql + dt.timedelta(days=rng.randint(7, 45))
        close = deal + dt.timedelta(days=rng.randint(30, 120))
        if outcome == "open":
            close = None
            deal = min(deal, AS_OF - dt.timedelta(days=10))
            mql = min(mql, deal - dt.timedelta(days=3))
        if outcome == "pre_mql":
            mql = deal = close = None
        if close and close > AS_OF:
            close = AS_OF - dt.timedelta(days=rng.randint(5, 30))
            deal = min(deal, close - dt.timedelta(days=20))
            mql = min(mql, deal - dt.timedelta(days=5))
        ms = [("first touch", first)]
        if mql:
            ms.append(("MQL", mql))
        if deal:
            ms.append(("deal created", deal))
        if close:
            ms.append(("closed lost" if outcome == "lost" else "closed won", close))
        renewals = []
        if outcome in ("won", "renewed"):
            r = close + dt.timedelta(days=365)
            while r <= AS_OF + dt.timedelta(days=200):
                renewals.append(r)
                r += dt.timedelta(days=365)
        for r in renewals:
            ms.append(("renewal", r))
        for k, d in ms:
            miles.append([aid, k, d.isoformat()])
        end = close + dt.timedelta(days=rng.randint(60, 200)) if close and outcome != "lost" else (close or AS_OF)
        end = min(end, AS_OF)
        owner = rng.choice(reps)
        champion = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        n = rng.randint(12, 34)
        span = max(1, (end - first).days)
        touches.append([aid, name, dt.datetime(first.year, first.month, first.day, 10, 0).isoformat(timespec="minutes"),
                        "web visit", "inbound", "First visit: " + rng.choice(SUBJECTS["web visit"]), champion])
        for _ in range(n):
            d = first + dt.timedelta(days=rng.randint(0, span))
            if mql and d < mql:
                ch = rng.choices(CHANNELS, weights=(6, 3, 0.5, 0.2, 2, 1.5, 1))[0]
            elif deal and d < (close or end):
                ch = rng.choices(CHANNELS, weights=(2, 5, 4, 3, 0.5, 0.5, 1))[0]
            else:
                ch = rng.choices(CHANNELS, weights=(1, 3, 1, 1.5, 0.5, 1, 5))[0]
            direction = ("inbound" if ch in ("web visit", "chat", "product usage", "event")
                         else rng.choice(["inbound", "outbound", "outbound"]))
            person = champion if direction == "inbound" else owner
            ts = dt.datetime(d.year, d.month, d.day, rng.randint(8, 18), rng.choice((0, 15, 30, 45)))
            touches.append([aid, name, ts.isoformat(timespec="minutes"), ch, direction, rng.choice(SUBJECTS[ch]), person])
    touches.sort(key=lambda r: (r[0], r[2]))
    return touches, miles


def write(name, header, rows):
    for out in OUTS:
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)


def main():
    rng = random.Random(SEED)
    moves, bridge, retention = arr_data(rng)
    daily, totals = bookings(rng)
    tiers, targets, cov = tiers_and_targets(totals, bridge, retention)
    touches, miles = journeys(rng)
    write("revenue_arr_movements.csv", ["month", "account_id", "account", "segment", "new", "expansion", "contraction",
                                        "churn"], moves)
    write("revenue_arr_bridge.csv", ["quarter", "start", "new", "expansion", "contraction", "churn", "end", "net_new"], bridge)
    write("revenue_retention.csv", ["quarter", "window", "window_end", "nrr_pct", "grr_pct", "logos_start",
                                    "logos_churned", "logo_churn_pct"], retention)
    write("revenue_closed_won_daily.csv", ["date", "quarter", "amount"], daily)
    write("revenue_forecast_tiers.csv", ["quarter", "tier", "amount"], tiers)
    write("revenue_targets.csv", ["metric", "period", "window", "target", "source"], targets)
    write("revenue_finance.csv", FINANCE_HEAD, finance(bridge, retention))
    write("revenue_pipeline_coverage.csv", ["quarter", "open_pipeline", "target", "needed_coverage", "coverage"], cov)
    write("journey_touchpoints.csv", ["account_id", "account", "timestamp", "channel", "direction", "subject", "person"],
          touches)
    write("journey_milestones.csv", ["account_id", "milestone", "date"], miles)
    risk = [[m[2], m[3], "Churn" if m[7] else "Contraction", m[7] or m[6], m[0]] for m in moves
            if m[0] >= "2026-10" and (m[6] or m[7])]
    write("revenue_at_risk.csv", ["account", "segment", "movement", "arr_lost", "month"],
          sorted(risk, key=lambda r: (-r[3], r[0])))
    print(f'{{"written": ["sample-data", "skills/revops-dashboards/templates/data"], "accounts": {len({m[0] for m in miles})}, '
          f'"touchpoints": {len(touches)}, "bridge_quarters": {len(bridge)}}}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
