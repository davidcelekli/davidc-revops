#!/usr/bin/env python3
"""Generate the simulated pipeline dataset for revops-pipeline-health-forecast. Everything is invented.

The data describes the same simulated B2B SaaS seller as make_sample_data.py, seen from the
pipeline side, as of 2026-11-30 with a January fiscal year. Planted patterns:
  - rep R05 calls the quarter about a third higher than they close (over-optimistic bias);
  - a set of open deals has sat in an early stage for months with no recent activity (stale);
  - a set of open deals has had its close date pushed three or more times, out of the quarter;
  - "Security review" is a stage most deals skip;
  - deals marked Commit have historically closed well under 90% of the time;
  - next quarter (2027-Q1) has far less pipeline than its target needs.
  - Inbound carries most of the open pipeline, and one rare source has too few closed deals to rate;
  - most close-date pushes have no reason;
  - rep R03's calls start high and come down late in each quarter (a late-moving forecast);
  - the CRM's default probability for Negotiation is below Proposal sent's.
Weekly snapshots (every Monday back to mid-2025) and the close-date change log let the report
date each push, measure week-3 conversion and draw the current quarter's waterfall. The later
additions use their own random streams, so earlier patterns keep their exact values.

Forecast-call discipline (a weekly Tuesday call, CRM cutoff the Monday before; own random stream):
  - rep R07 updates Commit and Best case deals on the call day, after the cutoff (stale data at the call);
    their deals still get automation and description edits before the cutoff (a decoy: those don't count);
  - some actions from earlier calls are still open at later calls with no owner or past their due date;
    decoys: actions done on time, done late, marked "yes" without a date, and the latest call's actions,
    which have no later call yet;
  - a call on 2026-12-01 is after the as-of date (not assessed); one call has no cutoff (the day before).
  The opportunities file already holds open Commit deals with no next step or a past close date; Best
  case deals with no next step and closed Commit deals are decoys.

Writes only these files (standard library only; deterministic: same seed, same files):
  sample-data/pipeline_opportunities.csv
  sample-data/pipeline_stage_history.csv
  sample-data/pipeline_targets.csv
  sample-data/pipeline_forecast_calls.csv
  sample-data/pipeline_snapshots.csv
  sample-data/pipeline_close_date_history.csv
  sample-data/pipeline_call_calendar.csv
  sample-data/pipeline_field_history.csv
  sample-data/pipeline_review_actions.csv

    python3 tools/make_pipeline_data.py [--out sample-data] [--seed 11]
"""

import argparse
import csv
import datetime as dt
import json
import os
import random
from collections import defaultdict

AS_OF = dt.date(2026, 11, 30)
STAGES = ["Discovery", "Qualified", "Demo scheduled", "Proposal sent", "Security review",
          "Negotiation", "Contract sent"]
# chance of moving on from each stage (Security review is optional and handled separately)
PASS = {"Discovery": 0.66, "Qualified": 0.80, "Demo scheduled": 0.72, "Proposal sent": 0.76,
        "Security review": 0.85, "Negotiation": 0.86, "Contract sent": 0.92}
SEGMENTS = {  # segment: (share, amount range, cycle days range)
    "Startups": (0.45, (8000, 25000), (30, 60)),
    "Mid-market": (0.38, (25000, 80000), (50, 100)),
    "Enterprise": (0.17, (80000, 260000), (90, 170)),
}
SOURCES = ["Inbound", "Inbound", "Outbound", "Partner", "Event"]
OPEN_SOURCES = ["Inbound", "Inbound", "Inbound", "Inbound", "Partner"]   # same length: same random draws
CRM_PROBABILITY = {"Discovery": 10, "Qualified": 20, "Demo scheduled": 30, "Proposal sent": 50,
                   "Security review": 60, "Negotiation": 40, "Contract sent": 90}   # Negotiation dips
REPS = [f"R{n:02d}" for n in range(1, 9)]
NEXT_STEPS = ["Pricing call with finance lead", "Send mutual action plan", "Technical deep dive",
              "Legal redlines review", "Exec sponsor meeting", "Pilot kickoff"]


def quarter(d):
    q = (d.month - 1) // 3 + 1
    start = dt.date(d.year, 3 * q - 2, 1)
    end = dt.date(d.year + (q == 4), (3 * q) % 12 + 1, 1) - dt.timedelta(days=1)
    return f"{d.year}-Q{q}", start, end


def pick_segment(rng):
    r, acc = rng.random(), 0.0
    for s, (share, _, _) in SEGMENTS.items():
        acc += share
        if r <= acc:
            return s
    return "Startups"


def path(rng, segment):
    """Stages a deal enters and whether it is won. Security review is mostly skipped."""
    visited = []
    for s in STAGES:
        if s == "Security review":
            if rng.random() < (0.35 if segment == "Enterprise" else 0.06):
                visited.append(s)
                if rng.random() > PASS[s]:
                    return visited, False
            continue
        visited.append(s)
        if rng.random() > PASS[s]:
            return visited, False
    return visited, True


def spread(rng, start, days, n):
    """n stage entry dates from start across `days`, in order."""
    cuts = sorted(rng.uniform(0.05, 0.95) for _ in range(n - 1))
    return [start] + [start + dt.timedelta(days=int(days * c)) for c in cuts]


def write(path_, rows):
    with open(path_, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def generate(seed):
    rng = random.Random(seed)
    opps, hist = [], []
    n = 0

    def new_id():
        nonlocal n
        n += 1
        return f"OP{n:05d}"

    # ---- closed history: created 2024-10 .. 2026-09 ----
    for _ in range(1500):
        seg = pick_segment(rng)
        _, (alo, ahi), (clo, chi) = SEGMENTS[seg]
        rep = rng.choice(REPS)
        created = dt.date(2024, 10, 1) + dt.timedelta(days=rng.randint(0, 720))
        visited, won = path(rng, seg)
        frac = len(visited) / len(STAGES)
        cycle = int(rng.randint(clo, chi) * (1.0 if won else max(0.35, frac)))
        close = created + dt.timedelta(days=max(7, cycle))
        if close >= AS_OF:
            continue
        amount = round(rng.uniform(alo, ahi), -2)
        reached = STAGES.index(visited[-1])
        # forecast category the deal carried when it closed
        if reached >= STAGES.index("Negotiation"):
            commit_p = 0.72 if won else 0.62
            if rep == "R05":
                commit_p = 0.95
            cat = "Commit" if rng.random() < commit_p else "Best case"
        elif reached >= STAGES.index("Proposal sent"):
            cat = "Commit" if rng.random() < (0.45 if rep == "R05" else 0.18) else "Best case"
        else:
            cat = "Pipeline"
        reason = ""
        if not won:
            reason = rng.choice(["No decision", "Lost to competitor", "Price", "Lost to competitor",
                                 "No decision", "Missing feature", "Timing"])
        orig = close - dt.timedelta(days=rng.choice([0, 0, 0, 7, 14, 30]))
        oid = new_id()
        dates = spread(rng, created, (close - created).days, len(visited))
        for s, d in zip(visited, dates):
            hist.append({"opportunity_id": oid, "stage": s, "entered_date": d.isoformat()})
        hist.append({"opportunity_id": oid, "stage": "Closed won" if won else "Closed lost",
                     "entered_date": close.isoformat()})
        opps.append({
            "opportunity_id": oid, "account": f"Account {rng.randint(1, 900):03d}", "owner": rep,
            "segment": seg, "source": rng.choice(SOURCES), "amount": int(amount),
            "stage": "Closed won" if won else "Closed lost", "status": "won" if won else "lost",
            "loss_reason": reason, "forecast_category": cat, "created_date": created.isoformat(),
            "close_date": close.isoformat(), "original_close_date": orig.isoformat(),
            "push_count": 0 if orig == close else rng.randint(1, 2), "next_step": "",
            "next_step_date": "", "last_activity_date": close.isoformat()})

    # ---- open pipeline ----
    def open_deal(stage, close, *, rep=None, seg=None, cat=None, stage_age=None, last_act=None,
                  pushes=0, orig=None, next_step=True):
        seg = seg or pick_segment(rng)
        rep = rep or rng.choice(REPS)
        _, (alo, ahi), _ = SEGMENTS[seg]
        idx = STAGES.index(stage)
        visited = [s for s in STAGES[:idx + 1]
                   if s != "Security review" or stage == s or (seg == "Enterprise" and rng.random() < 0.4)]
        entered = AS_OF - dt.timedelta(days=stage_age if stage_age is not None else rng.randint(1, 12))
        created = entered - dt.timedelta(days=rng.randint(10, 20) * (len(visited) - 1) + rng.randint(1, 9))
        dates = spread(rng, created, (entered - created).days, len(visited))
        dates[-1] = entered
        oid = new_id()
        for s, d in zip(visited, dates):
            hist.append({"opportunity_id": oid, "stage": s, "entered_date": d.isoformat()})
        if cat is None:
            cat = ("Commit" if idx >= STAGES.index("Negotiation") and rng.random() < 0.7 else
                   "Best case" if idx >= STAGES.index("Proposal sent") else "Pipeline")
            if rep == "R05" and idx >= STAGES.index("Demo scheduled"):
                cat = "Commit"
        act = last_act if last_act is not None else rng.randint(0, 9)
        has_next = next_step and rng.random() > 0.08
        opps.append({
            "opportunity_id": oid, "account": f"Account {rng.randint(1, 900):03d}", "owner": rep,
            "segment": seg, "source": rng.choice(OPEN_SOURCES), "amount": int(round(rng.uniform(alo, ahi), -2)),
            "stage": stage, "status": "open", "loss_reason": "", "forecast_category": cat,
            "created_date": created.isoformat(), "close_date": close.isoformat(),
            "original_close_date": (orig or close).isoformat(), "push_count": pushes,
            "next_step": rng.choice(NEXT_STEPS) if has_next else "",
            "next_step_date": (AS_OF + dt.timedelta(days=rng.randint(1, 12))).isoformat() if has_next else "",
            "last_activity_date": (AS_OF - dt.timedelta(days=act)).isoformat()})
        return opps[-1]

    late = [s for s in STAGES if s != "Security review"]
    # current quarter (Q4 2026): mostly late-stage, closing in December
    for _ in range(70):
        stage = rng.choice(late[2:] + ["Negotiation", "Contract sent"])
        open_deal(stage, dt.date(2026, 12, 1) + dt.timedelta(days=rng.randint(0, 30)))
    # a few with close dates already past (hygiene)
    for _ in range(5):
        open_deal(rng.choice(late[2:]), dt.date(2026, 11, 1) + dt.timedelta(days=rng.randint(0, 25)))
    # next quarter (Q1 2027): thin, early-stage
    for _ in range(14):
        open_deal(rng.choice(late[:4]), dt.date(2027, 1, 5) + dt.timedelta(days=rng.randint(0, 80)))
    # later
    for _ in range(25):
        open_deal(rng.choice(late[:3]), dt.date(2027, 4, 1) + dt.timedelta(days=rng.randint(0, 150)))
    # PLANT stale: stuck in an early stage for months, quiet
    for _ in range(9):
        open_deal(rng.choice(["Qualified", "Demo scheduled"]),
                  dt.date(2026, 12, 10) + dt.timedelta(days=rng.randint(0, 15)),
                  stage_age=rng.randint(120, 200), last_act=rng.randint(40, 90), cat="Best case")
    # PLANT repeatedly pushed: three to five pushes, first due in Q2-Q3, now later
    for _ in range(8):
        orig = dt.date(2026, 5, 1) + dt.timedelta(days=rng.randint(0, 120))
        open_deal(rng.choice(["Proposal sent", "Negotiation"]),
                  dt.date(2026, 12, 5) + dt.timedelta(days=rng.randint(0, 50)),
                  pushes=rng.randint(3, 5), orig=orig, stage_age=rng.randint(30, 70))
    # PLANT commit deals gone quiet (no activity in 14+ days)
    for _ in range(6):
        open_deal(rng.choice(["Negotiation", "Contract sent"]),
                  dt.date(2026, 12, 8) + dt.timedelta(days=rng.randint(0, 20)),
                  cat="Commit", last_act=rng.randint(18, 40), next_step=rng.random() < 0.5)
    return opps, hist


def enrich(opps, seed):
    """Additions on their own random stream: a rare source on a few closed deals, and the CRM's default
    stage probability on open deals (blank on closed ones)."""
    rng = random.Random(seed + 4)
    for o in opps:
        if o["status"] != "open" and rng.random() < 0.005:
            o["source"] = "Referral"
        o["probability"] = CRM_PROBABILITY.get(o["stage"], "") if o["status"] == "open" else ""


def won_by(opps, key):
    out = defaultdict(float)
    for o in opps:
        if o["status"] == "won":
            out[key(o)] += o["amount"]
    return out


def targets_and_calls(opps, seed):
    rng = random.Random(seed + 1)
    by_q = won_by(opps, lambda o: quarter(dt.date.fromisoformat(o["close_date"]))[0])
    by_rep_q = won_by(opps, lambda o: (o["owner"], quarter(dt.date.fromisoformat(o["close_date"]))[0]))
    hist_q = [f"{y}-Q{q}" for y in (2025, 2026) for q in (1, 2, 3, 4)]
    targets, calls = [], []
    for p in hist_q[:-1]:
        targets.append({"period": p, "owner": "", "target": int(round(by_q[p] * rng.uniform(0.95, 1.1), -3))})
    open_q4 = sum(o["amount"] for o in opps if o["status"] == "open"
                  and quarter(dt.date.fromisoformat(o["close_date"]))[0] == "2026-Q4")
    q4 = int(round(by_q["2026-Q4"] + 0.35 * open_q4, -3))
    targets.append({"period": "2026-Q4", "owner": "", "target": q4})
    targets.append({"period": "2027-Q1", "owner": "", "target": int(round(q4 * 1.1, -3))})
    for rep in REPS:
        for p in ("2026-Q4", "2027-Q1"):
            team = next(t["target"] for t in targets if t["period"] == p and not t["owner"])
            targets.append({"period": p, "owner": rep, "target": int(round(team / len(REPS), -3))})
    early = random.Random(seed + 5)   # earlier calls in each quarter, on their own stream
    for p in hist_q[3:-1]:
        for rep in REPS:
            actual = by_rep_q[(rep, p)]
            factor = rng.uniform(1.28, 1.42) if rep == "R05" else rng.uniform(0.9, 1.08)
            _, qs, _ = quarter(dt.date.fromisoformat(f"{p[:4]}-{3 * int(p[-1]) - 2:02d}-01"))
            latest = int(round(actual * factor, -2))
            for day, lift in ((2, (1.4, 1.55)), (8, (1.2, 1.3))):   # the latest call stays the one on day 14
                f = latest * early.uniform(*lift) if rep == "R03" else latest * early.uniform(0.97, 1.05)
                calls.append({"owner": rep, "period": p, "call_date": (qs + dt.timedelta(days=day)).isoformat(),
                              "forecast": int(round(f, -2))})
            calls.append({"owner": rep, "period": p, "call_date": (qs + dt.timedelta(days=14)).isoformat(),
                          "forecast": latest})
    for rep in REPS:
        won_q4 = by_rep_q[(rep, "2026-Q4")]
        commit = sum(o["amount"] for o in opps if o["owner"] == rep and o["status"] == "open"
                     and o["forecast_category"] == "Commit"
                     and quarter(dt.date.fromisoformat(o["close_date"]))[0] == "2026-Q4")
        calls.append({"owner": rep, "period": "2026-Q4", "call_date": "2026-11-27",
                      "forecast": int(round((won_q4 + commit) * (1.1 if rep == "R05" else 0.95), -2))})
    return targets, calls


SNAP_FROM = dt.date(2025, 6, 2)


def close_timeline(o):
    """[(changed on, close date)] for one deal: the first close date at creation, then each push,
    spread evenly between creation and the earlier of its close and AS_OF."""
    created = dt.date.fromisoformat(o["created_date"])
    close = dt.date.fromisoformat(o["close_date"])
    orig = dt.date.fromisoformat(o["original_close_date"])
    pushes = int(o["push_count"])
    tl = [(created, orig)]
    if pushes and orig != close:
        end = min(close, AS_OF) if o["status"] != "open" else AS_OF
        span = max(1, (end - created).days)
        for k in range(1, pushes + 1):
            when = created + dt.timedelta(days=span * k // (pushes + 1))
            date = orig + (close - orig) * k // pushes
            tl.append((when, date))
    return tl


def snapshots_and_close_history(opps, hist, seed):
    """Weekly snapshots of every deal open on that day, rebuilt from the deal, its stage history and its
    close-date timeline; plus the close-date change log. A separate random stream keeps the other files
    unchanged."""
    rng = random.Random(seed + 2)
    stages_by = defaultdict(list)
    for h in hist:
        if h["stage"] in STAGES:
            stages_by[h["opportunity_id"]].append((dt.date.fromisoformat(h["entered_date"]), h["stage"]))
    late = STAGES.index("Proposal sent")
    snaps, cdh = [], []
    dates = []
    d = AS_OF
    while d >= SNAP_FROM:
        dates.append(d)
        d -= dt.timedelta(days=7)
    dates.reverse()
    for o in opps:
        oid = o["opportunity_id"]
        tl = close_timeline(o)
        for when, date in tl[1:]:
            cdh.append({"opportunity_id": oid, "changed_at": when.isoformat(), "close_date": date.isoformat()})
        created = dt.date.fromisoformat(o["created_date"])
        close = dt.date.fromisoformat(o["close_date"])
        final_idx = STAGES.index(o["stage"]) if o["stage"] in STAGES else len(STAGES)
        # one deal in six was re-priced once: a different amount before a change date
        early_amount, changed = o["amount"], None
        if rng.random() < 1 / 6:
            early_amount = int(round(o["amount"] * rng.choice([0.8, 0.85, 1.15, 1.25]), -2))
            changed = created + dt.timedelta(days=rng.randint(7, max(8, (min(close, AS_OF) - created).days)))
        for sd in dates:
            if sd < created or (o["status"] != "open" and close <= sd):
                continue
            entered = [st for e, st in stages_by[oid] if e <= sd]
            stage = entered[-1] if entered else STAGES[0]
            idx = STAGES.index(stage)
            cat = (o["forecast_category"] if idx >= min(final_idx, late) else
                   "Best case" if idx >= late else "Pipeline")
            snaps.append({"snapshot_date": sd.isoformat(), "opportunity_id": oid,
                          "amount": early_amount if changed and sd < changed else o["amount"],
                          "stage": stage, "status": "open", "forecast_category": cat,
                          "close_date": [c for w, c in tl if w <= sd][-1].isoformat()})
    reasons = random.Random(seed + 3)   # most pushes carry no reason
    for r in cdh:
        r["push_reason"] = reasons.choice(["Buyer budget review", "Legal redlines", "Champion on leave"]) \
            if reasons.random() < 0.3 else ""
    snaps.sort(key=lambda r: (r["snapshot_date"], r["opportunity_id"]))
    cdh.sort(key=lambda r: (r["opportunity_id"], r["changed_at"]))
    return snaps, cdh


CALLS = [dt.date(2026, 10, 6) + dt.timedelta(days=7 * k) for k in range(9)]   # Tuesdays; the last is after AS_OF
FORECAST_FIELDS = ["CloseDate", "Amount", "StageName", "ForecastCategoryName", "NextStep"]


def discipline_files(opps, snaps, seed):
    """Call calendar, forecast-field history and the actions log, from their own random stream."""
    rng = random.Random(seed + 5)
    owner = {o["opportunity_id"]: o["owner"] for o in opps}
    by_date = defaultdict(list)
    for r in snaps:
        if r["forecast_category"] in ("Commit", "Best case") and r["status"] == "open":
            by_date[r["snapshot_date"]].append(r["opportunity_id"])
    cal, fh = [], []
    for k, call in enumerate(CALLS):
        cut = call - dt.timedelta(days=1)
        cal.append({"call_date": call.isoformat(), "cutoff": "" if k == 6 else cut.isoformat()})
        if call > AS_OF:
            continue
        prev = cut - dt.timedelta(days=7)
        for oid in sorted(by_date.get(cut.isoformat(), [])):
            late_rep = owner[oid] == "R07"
            p_before = 0.15 if late_rep else 0.88
            if rng.random() < p_before:
                when = prev + dt.timedelta(days=rng.randint(1, 7))      # up to and including the cutoff day
                fh.append({"opportunity_id": oid, "field": rng.choice(FORECAST_FIELDS), "changed_at": when.isoformat()})
            elif rng.random() < (0.8 if late_rep else 0.3):
                fh.append({"opportunity_id": oid, "field": rng.choice(FORECAST_FIELDS), "changed_at": call.isoformat()})
            if late_rep or rng.random() < 0.2:   # decoy: edits that are not forecast fields
                when = prev + dt.timedelta(days=rng.randint(1, 7))
                fh.append({"opportunity_id": oid, "field": rng.choice(["Description", "LastModifiedBy"]),
                           "changed_at": when.isoformat()})
    fh.sort(key=lambda r: (r["changed_at"], r["opportunity_id"], r["field"]))
    d = lambda c, n: (c + dt.timedelta(days=n)).isoformat()
    acts = []
    for k, call in enumerate(CALLS[:8]):
        acts += [
            {"call_date": call.isoformat(), "action": f"Reconfirm close dates on pushed Commit deals (week {k + 1})",
             "owner": "R0%d" % (k % 6 + 1), "due": d(call, 3), "done": d(call, rng.randint(1, 3))},
            {"call_date": call.isoformat(), "action": f"Add next steps to Best case deals (week {k + 1})",
             "owner": "R0%d" % ((k + 2) % 6 + 1), "due": d(call, 4), "done": d(call, rng.randint(2, 4))},
        ]
    acts += [
        # planted: carried forward, no owner
        {"call_date": "2026-11-03", "action": "Agree a written Commit checklist", "owner": "", "due": "2026-11-13",
         "done": ""},
        {"call_date": "2026-11-17", "action": "Decide who owns the partner-sourced deals", "owner": "", "due": "",
         "done": ""},
        # planted: carried forward, past due
        {"call_date": "2026-10-27", "action": "Get legal to confirm the Q4 signing calendar", "owner": "R02",
         "due": "2026-11-06", "done": ""},
        {"call_date": "2026-11-10", "action": "Move OP01565 out of Commit or reconfirm its date", "owner": "R07",
         "due": "2026-11-14", "done": ""},
        # decoys
        {"call_date": "2026-11-03", "action": "Send the renewal list to finance", "owner": "R04", "due": "2026-11-06",
         "done": "2026-11-12"},                      # done late: not open now
        {"call_date": "2026-11-10", "action": "Share the win-loss notes", "owner": "R06", "due": "2026-11-13",
         "done": "yes"},                             # done, no date
        {"call_date": "2026-11-24", "action": "Book the year-end commit review", "owner": "R01", "due": "2026-12-04",
         "done": ""},                                # latest call: nothing to carry it to yet
    ]
    acts.sort(key=lambda r: (r["call_date"], r["action"]))
    return cal, fh, acts


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sample-data"))
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    opps, hist = generate(a.seed)
    enrich(opps, a.seed)
    targets, calls = targets_and_calls(opps, a.seed)
    write(os.path.join(a.out, "pipeline_opportunities.csv"), opps)
    write(os.path.join(a.out, "pipeline_stage_history.csv"), hist)
    write(os.path.join(a.out, "pipeline_targets.csv"), targets)
    write(os.path.join(a.out, "pipeline_forecast_calls.csv"), calls)
    snaps, cdh = snapshots_and_close_history(opps, hist, a.seed)
    write(os.path.join(a.out, "pipeline_snapshots.csv"), snaps)
    write(os.path.join(a.out, "pipeline_close_date_history.csv"), cdh)
    cal, fh, acts = discipline_files(opps, snaps, a.seed)
    write(os.path.join(a.out, "pipeline_call_calendar.csv"), cal)
    write(os.path.join(a.out, "pipeline_field_history.csv"), fh)
    write(os.path.join(a.out, "pipeline_review_actions.csv"), acts)
    print(json.dumps({"opportunities": len(opps), "stage_history_rows": len(hist), "targets": len(targets),
                      "forecast_calls": len(calls), "snapshot_rows": len(snaps), "close_date_changes": len(cdh), "calls": len(cal), "field_history_rows": len(fh),
                      "actions": len(acts)}))


if __name__ == "__main__":
    main()
