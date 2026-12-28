#!/usr/bin/env python3
"""Forecast-call discipline: is the weekly forecast call run on current data, do the categories follow their
rules, and are the actions agreed in the call done? Used by pipeline_forecast.py only when a call calendar,
field history or actions log is passed (or the config sets "forecast_discipline": true), so a run without
those inputs is unchanged.

  cutoff compliance     per call: the share of Commit and Best case deals whose forecast fields (close date,
                        amount, stage, category, next step, or a "last reviewed" field) changed between the
                        previous cutoff and this one; and how many changed after the cutoff, up to the call
  category conversion   per completed quarter: Commit and Best case at the week-3 snapshot, and how much of
                        each closed won by quarter end, by value and by count
  category rules        open Commit deals with no next step or a close date already past
  review actions        actions from earlier calls still open at the next call (carried forward), and of those
                        the ones with no owner or past their due date

Definitions are copied from the RevOps wiki (references/sources.md); nothing is read at run time. Standard
library only.
"""

import datetime as dt
import re
from collections import defaultdict

# Read only when one of the new inputs is passed, so existing exports keep their "unmatched columns" list.
ALIASES = {
    "id": ["opportunityid"],              # Salesforce's opportunity field history export
    "created": ["createddate"],
    "cutoff": ["cutoff", "cutoff_date", "update_cutoff", "crm_cutoff", "cutoff_at"],
    "field": ["field", "field_name", "changed_field"],
    "action": ["action", "action_item", "task"],
    "due": ["due", "due_date", "due_on"],
    "done": ["done", "done_date", "done_on", "completed", "completed_date", "completed_at"],
    "last_modified": ["last_modified_date", "last_modified", "lastmodifieddate", "updated_at", "last_updated"],
}
import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its siblings, also under python -I
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES, table='opportunities')

# Fields whose change makes a deal current at the cutoff (wiki crm-update-cutoff-compliance, part (a)): close date,
# amount, stage, category or next step, or an explicit confirmation ("last reviewed").
FORECAST_FIELDS = {
    "closedate": "close date", "close": "close date", "expectedclosedate": "close date",
    "amount": "amount", "arr": "amount", "acv": "amount",
    "stage": "stage", "stagename": "stage", "dealstage": "stage",
    "forecastcategory": "category", "forecastcategoryname": "category", "category": "category",
    "nextstep": "next step", "nextsteps": "next step", "nextstepdate": "next step",
    "lastreviewed": "reviewed", "lastrevieweddate": "reviewed", "reviewed": "reviewed", "forecastreviewed": "reviewed",
}
IN_SCOPE = ("commit", "best case")
DONE_WORDS = {"yes", "y", "true", "done", "complete", "completed", "closed", "1", "x"}
NOT_DONE_WORDS = {"", "no", "n", "false", "open", "0", "not done", "in progress", "pending"}


def field_kind(name):
    """The forecast field a field-history row changed, or None for anything else (description, owner, an
    automation's own field)."""
    k = re.sub(r"[^a-z]", "", str(name or "").lower())
    return FORECAST_FIELDS.get(k)


def call_schedule(calls, as_of, days_before):
    """[(call_date, cutoff, previous_cutoff)] for calls on or before as_of, sorted. A call without a cutoff gets
    call_date - days_before [pack default]; the first call's previous cutoff is a week before its cutoff (the
    weekly cadence the wiki describes)."""
    rows = sorted({(c, k or c - dt.timedelta(days=days_before)) for c, k in calls if c and c <= as_of})
    out, prev = [], None
    for c, k in rows:
        out.append((c, k, prev if prev is not None and prev < k else k - dt.timedelta(days=7)))
        prev = k
    return out


def _scope_at(cutoff, prev_cut, snaps, snap_dates, by_id):
    """{id: (category, owner, close)} of open Commit and Best case deals at the cutoff, and the basis used.
    From the latest snapshot on or before the cutoff (within a week); otherwise from the deals' current category,
    for deals open at the cutoff (approximate: the category may have changed since)."""
    cands = [s for s in snap_dates if s <= cutoff and (cutoff - s).days <= 7]
    if cands:
        s0 = cands[-1]
        scope = {}
        for oid, r in snaps[s0].items():
            d = by_id.get(oid)
            if r["status"] == "open" and r["category"] in IN_SCOPE and d:
                scope[oid] = (r["category"], d.get("owner", ""), r["close"], d.get("created"))
        return scope, f"snapshot {s0}"
    scope = {}
    for oid, d in by_id.items():
        if d["category"] not in IN_SCOPE or not d.get("created") or d["created"] > cutoff:
            continue
        if d["status"] == "open" or (d["status"] in ("won", "lost") and d.get("close") and d["close"] > cutoff):
            scope[oid] = (d["category"], d.get("owner", ""), d.get("close"), d.get("created"))
    return scope, "current category (no snapshot within a week before the cutoff; approximate)"


def cutoff_compliance(schedule, by_id, snaps, snap_dates, changes, last_modified):
    """Per call and per owner: in-scope deals, how many were updated in (previous cutoff, cutoff], how many changed
    after the cutoff (up to and on the call day), whether or not they were also updated before it, and how many of
    those changed only after it. changes: {id: [date of a forecast-field change]} (field
    history), or None; last_modified: {id: date} (the opportunities file's last-modified column), or None.
    With only last-modified dates, just the latest call can be assessed: the column holds one date per deal."""
    rows, owners = [], defaultdict(lambda: [0, 0, 0, 0])
    if changes is None and last_modified is None:
        return None
    basis = "field history" if changes is not None else "last-modified date"
    assess = schedule if changes is not None else schedule[-1:]
    skipped = [] if changes is not None else [c for c, _, _ in schedule[:-1]]
    for call, cut, prev in assess:
        scope, scope_basis = _scope_at(cut, prev, snaps, snap_dates, by_id)
        new = {oid for oid, v in scope.items() if v[3] and v[3] > prev}
        upd, late, late_only, unknown, stale_ids = 0, 0, 0, 0, []
        past_close = sum(1 for v in scope.values() if v[0] == "commit" and v[2] and v[2] < call)
        for oid, (cat, owner, close, created) in sorted(scope.items()):
            if oid in new:
                continue
            if changes is not None:
                ds = changes.get(oid, [])
                ok = any(prev < x <= cut for x in ds)
                is_late = any(cut < x <= call for x in ds)
            else:
                lm = last_modified.get(oid)
                if lm and lm > cut:   # changed after the cutoff: whether it was also updated before can't be told
                    unknown += 1
                    late += lm <= call
                    continue
                ok, is_late = bool(lm and prev < lm <= cut), False
            upd += ok
            late += is_late
            late_only += is_late and not ok
            if not ok:
                stale_ids.append(oid)
            o = owners[owner or "(no owner)"]
            o[0] += ok
            o[1] += 1
            o[2] += is_late
            o[3] += is_late and not ok
        n = len(scope) - len(new) - unknown
        rows.append({"call_date": call.isoformat(), "cutoff": cut.isoformat(), "previous_cutoff": prev.isoformat(),
                     "basis": basis, "scope_basis": scope_basis, "in_scope": len(scope), "new_since_last_cutoff": len(new),
                     "assessed": n, "updated": upd, "not_updated": n - upd, "changed_after_cutoff": late,
                     # on a last-modified basis a late change hides any earlier one, so "only" can't be told
                     "changed_only_after_cutoff": late_only if changes is not None else None,
                     "unknown": unknown, "share": round(upd / n, 4) if n else None,
                     "commit_past_close": past_close, "not_updated_ids": " ".join(stale_ids)})
    shares = [r["share"] for r in rows if r["share"] is not None]
    last4 = shares[-4:]
    return {"basis": basis, "calls": rows, "skipped_calls": [c.isoformat() for c in skipped],
            "latest": rows[-1] if rows else None,
            "four_call_average": round(sum(last4) / len(last4), 4) if last4 else None,
            "by_owner": [{"owner": o, "updated": u, "assessed": n, "share": round(u / n, 4) if n else None,
                          "changed_after_cutoff": late_n, "changed_only_after_cutoff": only_n}
                         for o, (u, n, late_n, only_n) in sorted(owners.items())]}


def category_conversion(snaps, snap_dates, labels, quarter_bounds, week3, by_id):
    """Per completed quarter and category (Commit, Best case): deals at the week-3 snapshot with a close date in the
    quarter, and what closed won by quarter end, by value (the headline) and by count. Deals added to a category
    after the snapshot are not counted (wiki forecast-category-conversion)."""
    rows = []
    for lab in labels:
        qs, qe = quarter_bounds(lab)
        cands = [s for s in snap_dates if qs + dt.timedelta(days=week3[0]) <= s <= qs + dt.timedelta(days=week3[1])]
        if not cands:
            continue
        by = {c: {"deals": 0, "won": 0, "value": 0.0, "won_value": 0.0} for c in IN_SCOPE}
        for oid, r in snaps[cands[0]].items():
            d = by_id.get(oid)
            c = r["category"]
            if not d or r["status"] != "open" or c not in IN_SCOPE or not r["close"] or not qs <= r["close"] <= qe:
                continue
            won = d["status"] == "won" and d.get("close") and d["close"] <= qe
            b = by[c]
            b["deals"] += 1
            b["won"] += bool(won)
            b["value"] += r["amount"]
            b["won_value"] += r["amount"] if won else 0.0
        for c in IN_SCOPE:
            b = by[c]
            rows.append({"quarter": lab, "snapshot": cands[0].isoformat(), "category": c, "deals": b["deals"],
                         "won": b["won"], "count_rate": round(b["won"] / b["deals"], 4) if b["deals"] else None,
                         "value": round(b["value"], 2), "won_value": round(b["won_value"], 2),
                         "value_rate": round(b["won_value"] / b["value"], 4) if b["value"] else None})
    out_of_order, mixed = [], []
    for lab in dict.fromkeys(r["quarter"] for r in rows):
        q = {r["category"]: r for r in rows if r["quarter"] == lab}
        worse = [q["commit"][k] <= q["best case"][k] for k in ("value_rate", "count_rate")
                 if q["commit"][k] is not None and q["best case"][k] is not None]
        if worse and all(worse):
            out_of_order.append(lab)      # by value and by count: a finding
        elif any(worse):
            mixed.append(lab)             # one measure only: one large deal may decide it, so a question
    return {"rows": rows, "out_of_order": out_of_order, "mixed": mixed}


def category_rule_breaks(open_deals, as_of, next_step_known):
    """Open Commit deals breaking the two checkable rules: no next step, close date already past. A Best case deal
    with no next step is not a Commit rule break, and a closed deal is not open."""
    rows = []
    for d in sorted(open_deals, key=lambda d: d["id"]):
        if d["category"] != "commit":
            continue
        if next_step_known and not str(d.get("next_step") or "").strip():
            rows.append({"opportunity_id": d["id"], "owner": d.get("owner", ""), "amount": d.get("amount"),
                         "close_date": d["close"].isoformat() if d.get("close") else "", "rule": "no next step"})
        if d.get("close") and d["close"] < as_of:
            rows.append({"opportunity_id": d["id"], "owner": d.get("owner", ""), "amount": d.get("amount"),
                         "close_date": d["close"].isoformat(), "rule": "close date past"})
    return rows


def read_done(text, to_date):
    """(done, done_on): a date means done on that date; yes/true/done means done, date unknown."""
    s = str(text or "").strip()
    d = to_date(s)
    if d:
        return True, d
    if s.lower() in DONE_WORDS:
        return True, None
    return False, None


def review_actions(actions, call_dates, as_of):
    """actions: [{call_date, action, owner, due, done, done_on}] with dates parsed. For each action raised at a
    call on or before as_of: its status as of as_of, whether it was still open at the next call (carried
    forward), and flags: no owner, overdue (due before as_of and not done by then), no due date."""
    calls = sorted({c for c in call_dates if c})
    rows = []
    for a in actions:
        c = a["call_date"]
        if not c or c > as_of:
            continue
        nxt = next((x for x in calls if x > c), None)
        done_by_asof = a["done"] and (a["done_on"] is None or a["done_on"] <= as_of)
        if nxt is None or nxt > as_of:
            carried = None   # no later call yet
        else:
            # done with no date: given the benefit of the doubt
            carried = not (a["done"] and (a["done_on"] is None or a["done_on"] <= nxt))
        overdue = bool(a["due"] and a["due"] < as_of and not done_by_asof)
        status = ("done" if done_by_asof and not (a["due"] and a["done_on"] and a["done_on"] > a["due"]) else
                  "done late" if done_by_asof else "overdue" if overdue else "open")
        flags = [f for f, on in (("no owner", not a["owner"]), ("overdue", overdue),
                                 ("no due date", not a["due"] and not done_by_asof)) if on]
        rows.append({"call_date": c.isoformat(), "action": a["action"], "owner": a["owner"],
                     "due": a["due"].isoformat() if a["due"] else "",
                     "done": a["done_on"].isoformat() if a["done_on"] else ("yes" if a["done"] else ""),
                     "status": status, "carried_forward": "" if carried is None else ("yes" if carried else "no"),
                     "flags": "; ".join(flags)})
    open_rows = [r for r in rows if r["status"] in ("open", "overdue")]
    carried = [r for r in open_rows if r["carried_forward"] == "yes"]
    measured = [r for r in rows if r["carried_forward"] in ("yes", "no")]
    return {"rows": rows, "actions": len(rows), "open": len(open_rows), "carried_forward_open": len(carried),
            "carried_unowned": sum("no owner" in r["flags"] for r in carried),
            "carried_overdue": sum("overdue" in r["flags"] for r in carried),
            "no_due_date": sum("no due date" in r["flags"] for r in open_rows),
            "done_by_next_call": (round(sum(r["carried_forward"] == "no" for r in measured) / len(measured), 4)
                                  if measured else None),
            "measured": len(measured)}
