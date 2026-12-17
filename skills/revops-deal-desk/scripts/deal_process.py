#!/usr/bin/env python3
"""Optional deal-process checks for deal_check.py, each run only when its input is given:

  --deal-events        procurement and security review: contract and security-review cycle time by segment,
                       redline rounds, and security reviews first asked for late in the deal
  --quotes             quote history with stage: discounts first offered at an early stage, discount by stage;
                       with quote ids, won deals with no CRM quote and quotes linked to no opportunity
  --orders             signed order totals (revops-contract-extract's order_row.ts writes them): quote vs order
  --approval-requests  deal desk turnaround in business hours, by approval level, against a service level
  --discount-bands     average discount by deal size, segment, approval level and week of quarter

Without these inputs none of the checks above add a key, a file or a report section, and none of the defaults
below enter the policy deal_check.py reports. The wiki's quote and booking metrics are in deal_metrics.py. Thresholds and their sources: references/method.md
("Deal process") and references/sources.md.
"""

import datetime as dt
import re
import statistics
import sys
from collections import Counter, defaultdict

import deal_metrics as dm

# Defaults for the optional checks. They are read with policy.get(key, EXT_DEFAULTS[key]), so they never appear in
# the policy that deal_desk_summary.json reports unless the user's policy sets them.
EXT_DEFAULTS = {
    # A security review first asked for at or after one of these stages is a late find [pack default, from the wiki's
    # late-find rate: "after the deal entered commit or the contract stage"]. None: the stage words below.
    "late_stages": None,
    # ... or asked for within this many days of close [pack default, from GitLab's own buying process: the supplier
    # often takes 1-2 weeks to complete the questionnaire, then each review takes 4-14 days, so about 4 weeks].
    "security_review_late_days": 30,
    # Stages before negotiation, where a discount is an early discount [Ebsta and Pavilion 2024: discount discussed
    # before the negotiation stage]. None: the stage words below; stages matching neither are "not ranked".
    "early_stages": None,
    # Quote total vs signed order total: a difference above this share of the quote total is a mismatch [pack default,
    # the same 0.5% the price book check allows].
    "quote_order_tolerance_pct": 0.5,
    # Business hours, Monday to Friday [pack default; public holidays are not known to the script].
    "business_hours": [9, 17],
    # Decision service level in business hours, by approver rank (1 manager, 2 VP, 3 CFO) or by approver title
    # [pack default: standard decisions within 1 business day (8 hours), escalated ones within 2; GitLab's deal desk
    # targets 8 hours for a basic quote request up to 48 for complex ones; Sourcegraph one business day].
    "approval_sla_hours": {"1": 8, "2": 16, "3": 16},
    # Annual contract value below which a redline is a warning sign. Off unless set [published floors: PostHog
    # considers redlines above $20,000 a year; GitLab makes no changes to standard terms below $25,000].
    "redline_floor": None,
    # Deal-size band edges on annual list value [pack default; PostHog's discount ladder starts at $25k a year].
    "size_bands": [25000, 100000],
    **dm.DEFAULTS,
}

ALIASES = {
    "events": {
        "deal_id": ["deal_id", "opportunity_id", "opportunity"],
        "event": ["event", "event_type", "activity", "milestone", "step"],
        "date": ["date", "event_date", "occurred_at", "occurred_on", "timestamp", "created_at"],
        "stage": ["stage", "deal_stage", "opportunity_stage", "stage_at_event"],
        "segment": ["segment", "market_segment"],
    },
    "quotes": {
        "quote_id": ["quote_id", "crm_quote_id", "quote_number", "quote"],
        "deal_id": ["deal_id", "opportunity_id", "opportunity"],
        "stage": ["stage", "deal_stage", "opportunity_stage", "stage_at_quote"],
        "created": ["created", "created_at", "created_date", "quote_date", "date"],
        "discount_pct": ["discount_pct", "discount", "discount_percent"],
        "quote_total": ["quote_total", "total", "net_total", "amount", "tcv"],
        "currency": ["currency", "currency_code"],
        "primary": ["primary", "is_primary", "primary_quote", "synced"],
    },
    "orders": {
        "deal_id": ["deal_id", "opportunity_id", "opportunity"],
        "order_total": ["order_total", "signed_total", "total", "amount"],
        "currency": ["currency", "currency_code"],
        "page": ["page"],
        "source_field": ["source_field"],
        "confidence": ["confidence"],
        "flags": ["flags"],
        "document": ["document", "file"],
    },
    "approvals": {
        "request_id": ["request_id", "case_id", "approval_id", "id"],
        "deal_id": ["deal_id", "opportunity_id", "opportunity"],
        "level": ["level", "approval_level", "approver_role", "approver"],
        "requested_at": ["requested_at", "submitted_at", "request_complete_at", "created_at"],
        "decided_at": ["decided_at", "approved_at", "completed_at", "resolved_at", "decision_at"],
        "decision": ["decision", "status", "outcome"],
        "request_type": ["request_type", "type", "category"],
    },
    **dm.ALIASES,
}

LATE_STAGE_WORDS = ("commit", "contract", "legal", "closing", "closed", "won", "signature", "procure")
NEGOTIATION_WORDS = ("negotiat", "commit", "contract", "legal", "closing", "closed", "won", "signature", "procure",
                     "verbal")
EARLY_STAGE_WORDS = ("discover", "qualif", "demo", "prospect", "lead", "intro", "evaluat", "solution", "scop",
                     "technical", "poc", "pilot", "proof", "validat", "proposal", "meeting", "needs", "research")
# an order value its extractor marked as a price per year, not the contract's total
ONE_YEAR = re.compile(r"\b(per|a|each) (year|annum)\b|\byearly\b|\bannual (price|amount|fee|net)\b", re.I)
CAVEAT = ("A correlation, not a cause: deals that are hard from the start may draw both an early discount and a "
          "loss (Ebsta and Pavilion's 2024 figure, 39% lower win rates, is correlational too).")
TRUE_WORDS = {"yes", "y", "true", "1", "primary", "x", "synced"}


def check_policy(policy, error):
    """Raise error(message) for a new key set to something the checks can't use."""
    def stages(k):
        v = policy.get(k)
        if v is not None and (not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v)):
            raise error(f"policy: {k} is a list of your stage names, e.g. [\"Commit\", \"Contract\"]")
    stages("late_stages")
    stages("early_stages")
    stages("quote_stages")
    v = policy.get("standard_billing_frequencies")
    if v is not None and (not isinstance(v, list) or not v or not all(isinstance(x, str) and x.strip() for x in v)):
        raise error('policy: standard_billing_frequencies is a list of billing frequencies, e.g. ["annual"]')
    for k in ("security_review_late_days", "quote_order_tolerance_pct", "redline_floor"):
        v = policy.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
            raise error(f"policy: {k} is a number, 0 or more")
    v = policy.get("business_hours")
    if v is not None and not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)
                              and 0 <= v[0] < v[1] <= 24):
        raise error("policy: business_hours is [start hour, end hour], e.g. [9, 17]")
    v = policy.get("approval_sla_hours")
    if v is not None and not (isinstance(v, dict) and all(isinstance(x, (int, float)) and x > 0 for x in v.values())):
        raise error('policy: approval_sla_hours maps an approver title or rank to business hours, e.g. {"2": 16}')
    v = policy.get("size_bands")
    if v is not None and not (isinstance(v, list) and v and all(isinstance(x, (int, float)) and x > 0 for x in v)
                              and v == sorted(set(v))):
        raise error("policy: size_bands is a rising list of deal-size edges, e.g. [25000, 100000]")


def setting(policy, key):
    v = policy.get(key)
    return EXT_DEFAULTS[key] if v is None else v


def stats(values, pct=0.8):
    """n, median and an upper percentile (nearest rank, as approval_hours uses), or Nones with n 0."""
    s = sorted(values)
    key = f"p{int(pct * 100)}"
    if not s:
        return {"n": 0, "median": None, key: None}
    return {"n": len(s), "median": round(statistics.median(s), 1), key: round(s[min(len(s) - 1, int(pct * len(s)))], 1)}


def norm(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s or "").strip().lower()).strip("_")


NOT_DONE = re.compile(r"(^|_)(not|never|un|didn_t|did_not|isn_t|pending|awaiting|waiting)(_|$)|incomplete|unapproved|"
                      r"disapproved|unsigned|rejected|declined|refused|failed")
SIGN_ASKED = re.compile(r"(sent|out|ready|request\w*|waiting|need\w*)_(for_)?(e_?)?(sign|signature)|signature_(request|need|require|pending)")


def event_kind(name):
    n = norm(name)
    if not n:
        return None
    if "security" in n or "questionnaire" in n or "vendor_risk" in n or "infosec" in n or "trust" in n:
        if NOT_DONE.search(n):      # "not approved", "incomplete", "pending approval": it isn't finished
            return None
        if any(w in n for w in ("complete", "approved", "done", "passed", "closed", "finished", "cleared")):
            return "sr_completed"
        if any(w in n for w in ("request", "received", "start", "open", "asked", "sent")):
            return "sr_requested"
        return None
    tokens = set(n.split("_"))
    if "redline" in n or "markup" in n:
        return "redline"
    if "return" in n and ("legal" in n or "contract" in n or "paper" in n):
        return "returned"
    if tokens & {"signed", "signature", "executed", "countersigned", "sign", "esigned"}:
        return None if NOT_DONE.search(n) or SIGN_ASKED.search(n) else "signed"
    if ("legal" in n or "contract" in n or "order_form" in n or "paper" in n) and "sent" in n:
        return "legal_sent"
    return None


def stage_is(stage, explicit, words):
    """True/False when the stage can be placed, None when it can't (never guessed)."""
    s = str(stage or "").strip().lower()
    if not s:
        return None
    if explicit:
        return s in {str(x).strip().lower() for x in explicit}
    return True if any(w in s for w in words) else None


def early_phase(stage, policy):
    """'early', 'negotiation or later', or None when the stage can't be ranked."""
    s = str(stage or "").strip().lower()
    if not s:
        return None
    explicit = setting(policy, "early_stages")
    if explicit:
        return "early" if s in {str(x).strip().lower() for x in explicit} else "negotiation or later"
    if any(w in s for w in NEGOTIATION_WORDS):
        return "negotiation or later"
    if any(w in s for w in EARLY_STAGE_WORDS):
        return "early"
    return None


def unguard(v):
    """A cell a formula guard prefixed with ' (revops-contract-extract and this skill write them) read back as written."""
    if isinstance(v, str) and len(v) > 1 and v[0] == "'" and v[1] in "=+-@\t\r":
        return v[1:]
    return v


def read(m, path, kind, forced, date_cols=(), money_cols=()):
    """Rows with canonical keys, the columns present and this input's own data notes (kept apart from the deals
    file's notes, so the existing summary does not change)."""
    rows, cols = m.read_table(path, kind)
    for r in rows:
        for k in list(r):
            r[k] = unguard(r[k])
    notes = {}
    if date_cols:
        m.convert_file_dates(rows, kind, [c for c in date_cols if c in cols], notes, forced)
    if money_cols:
        m.convert_money(rows, kind, [c for c in money_cols if c in cols], notes)
    return rows, cols, notes


def deal_segment(d, fallback=""):
    return (d or {}).get("segment") or fallback or "unknown"


# ---------- procurement and security review ----------

def procurement(m, path, policy, deals, forced):
    rows, cols, notes = read(m, path, "events", forced, ("date",))
    for need in ("deal_id", "event", "date"):
        if need not in cols:
            raise m.InputError(f"deal events: no {need} column (looked for {', '.join(ALIASES['events'][need])})")
    late_days = setting(policy, "security_review_late_days")
    late_list = setting(policy, "late_stages")
    floor = setting(policy, "redline_floor")
    per = defaultdict(lambda: defaultdict(list))
    seg_hint, unknown_deals, unrecognised, undated = {}, set(), Counter(), 0
    for r in rows:
        did = r.get("deal_id")
        if not did:
            continue
        kind = event_kind(r.get("event"))
        if kind is None:
            unrecognised[r.get("event") or "(blank)"] += 1
            continue
        if not isinstance(r.get("date"), dt.date):
            undated += 1
            continue
        if did not in deals:
            unknown_deals.add(did)
            continue
        per[did][kind].append((r["date"], r.get("stage") or ""))
        if r.get("segment"):
            seg_hint.setdefault(did, r["segment"])

    # A redline round is a redline event. A returned contract counts as one only when the file logs no redline
    # events at all, so a team that logs both is not counted twice and a clean return is not a redline.
    red_kind = "redline" if any(ev["redline"] for ev in per.values()) else "returned"
    out_rows, sr_cycle, sr_by_seg, ct_cycle, ct_by_seg = [], [], defaultdict(list), [], defaultdict(list)
    late, assessed, opened, completed, out_of_order, open_contracts = [], 0, 0, 0, 0, 0
    rounds, red_seg = {}, defaultdict(lambda: {"deals": 0, "with_redlines": 0, "rounds": []})
    below_floor = []
    for did in sorted(per):
        ev, d = per[did], deals[did]
        seg = deal_segment(d, seg_hint.get(did))
        signed = sorted(x[0] for x in ev["signed"])
        # a lost deal's date is when it was lost, not a close the review had to meet
        close = (d.get("close_date") if isinstance(d.get("close_date"), dt.date) else None) \
            if d.get("outcome") != "lost" else None
        if close is None and signed and d.get("outcome") != "lost":
            close = signed[-1]
        row = {"deal_id": did, "segment": seg, "outcome": d.get("outcome", ""),
               "close_date": close.isoformat() if close else "", "security_requested": "", "security_stage": "",
               "security_completed": "", "security_cycle_days": "", "security_review_late": "", "late_why": "",
               "contract_sent": "", "signed": "", "contract_cycle_days": "", "redline_rounds": ""}
        if ev["sr_requested"]:
            req, stage = sorted(ev["sr_requested"])[0]
            row.update(security_requested=req.isoformat(), security_stage=stage)
            done = sorted(x[0] for x in ev["sr_completed"] if x[0] >= req)
            if done:
                completed += 1
                days = (done[0] - req).days
                sr_cycle.append(days)
                sr_by_seg[seg].append(days)
                row.update(security_completed=done[0].isoformat(), security_cycle_days=days)
            else:
                opened += 1
            by_stage = stage_is(stage, late_list, LATE_STAGE_WORDS)
            why = []
            if by_stage:
                why.append(f"asked for at the {stage} stage")
            if close is not None and (close - req).days <= late_days:
                gap = (close - req).days
                why.append(f"{gap} days before close" if gap >= 0 else f"{-gap} days after close")
            if by_stage or close is not None:
                assessed += 1
                row["security_review_late"] = "yes" if why else "no"
                if why:
                    late.append({"deal_id": did, "segment": seg, "requested": req.isoformat(), "stage": stage,
                                 "close_date": close.isoformat() if close else None, "why": "; ".join(why)})
                    row["late_why"] = "; ".join(why)
            else:
                row["security_review_late"] = "not assessed: no close date and the stage isn't a late one"
        sent = sorted(x[0] for x in ev["legal_sent"])
        n_red = len(ev[red_kind])
        if sent:
            row["contract_sent"] = sent[0].isoformat()
            after = [s for s in signed if s >= sent[0]]
            if after:
                days = (after[0] - sent[0]).days
                ct_cycle.append(days)
                ct_by_seg[seg].append(days)
                row.update(signed=after[0].isoformat(), contract_cycle_days=days)
            elif signed:
                out_of_order += 1
                row["contract_cycle_days"] = "not assessed: signed before the contract was sent"
            else:
                open_contracts += 1
        if sent or n_red:
            rounds[did] = n_red
            row["redline_rounds"] = n_red
            rs = red_seg[seg]
            rs["deals"] += 1
            rs["with_redlines"] += 1 if n_red else 0
            rs["rounds"].append(n_red)
            if floor is not None and n_red and d.get("net_annual") is not None and d["net_annual"] < floor:
                below_floor.append({"deal_id": did, "segment": seg, "net_annual": round(d["net_annual"], 2),
                                    "redline_rounds": n_red})
        out_rows.append(row)

    k_red = sum(1 for v in rounds.values() if v)
    stage_text = (", ".join(late_list) if late_list
                  else "commit, contract, legal, closing, signature, procurement or closed")
    res = {
        "deals_with_events": len(per),
        "security_review": {
            "reviews": completed + opened, "completed": completed, "open": opened,
            "cycle_days": {"all": stats(sr_cycle), "by_segment": {s: stats(v) for s, v in sorted(sr_by_seg.items())}},
            "late": late, "late_rate": {"k": len(late), **m.rate_ci(len(late), assessed, policy)},
            "late_rule": (f"first asked for at a late stage ({stage_text}) or {late_days} days or less before "
                          "close"),
        },
        "contract": {
            "cycle_days": {"all": stats(ct_cycle), "by_segment": {s: stats(v) for s, v in sorted(ct_by_seg.items())}},
            "open": open_contracts, "out_of_order": out_of_order, "redline_rounds": rounds,
            "redline_source": "redline events" if red_kind == "redline" else
            "returned contracts (no redline events in the file)",
            "rounds_per_deal": stats(list(rounds.values())),
            "share_with_redlines": {"k": k_red, **m.rate_ci(k_red, len(rounds), policy)},
            "by_segment": {s: {"deals": v["deals"], "with_redlines": v["with_redlines"],
                               "share": round(v["with_redlines"] / v["deals"], 3) if v["deals"] else None,
                               "median_rounds": round(statistics.median(v["rounds"]), 1)}
                           for s, v in sorted(red_seg.items())},
        },
        "events_for_unknown_deals": len(unknown_deals),
        "events_not_recognised": dict(unrecognised),
        "events_without_date": undated,
        "data_notes": notes,
    }
    if floor is not None:
        res["contract"]["redline_floor"] = floor
        res["contract"]["redlines_below_floor"] = below_floor
    return res, out_rows


def procurement_report(p, money):
    sr, c = p["security_review"], p["contract"]
    L = ["", "## Procurement and security review", ""]
    a = sr["cycle_days"]["all"]
    L.append(f"- Security reviews: {sr['reviews']} ({sr['completed']} completed, {sr['open']} open). Request to "
             f"completion: median {a['median']} days, 80th percentile {a['p80']} (n={a['n']}).")
    for s, v in sr["cycle_days"]["by_segment"].items():
        L.append(f"  - {s}: median {v['median']} days, 80th percentile {v['p80']} (n={v['n']})")
    lr = sr["late_rate"]
    L.append(f"- Found late: {lr['k']} of {lr['n']} reviews ({sr['late_rule']})"
             + (f", 95% interval {lr['ci_low'] * 100:.0f}-{lr['ci_high'] * 100:.0f}%" if lr["n"] else "")
             + (" (small sample)" if lr.get("small_sample") else "") + ".")
    for x in sr["late"][:10]:
        L.append(f"  - {x['deal_id']} ({x['segment']}): {x['why']}")
    a = c["cycle_days"]["all"]
    L.append(f"- Contract cycle (first contract sent to signature): median {a['median']} days, 80th percentile "
             f"{a['p80']} (n={a['n']}); {c['open']} contracts out and unsigned"
             + (f"; {c['out_of_order']} not assessed (signed before sent)" if c["out_of_order"] else "") + ".")
    for s, v in c["cycle_days"]["by_segment"].items():
        L.append(f"  - {s}: median {v['median']} days, 80th percentile {v['p80']} (n={v['n']})")
    sh = c["share_with_redlines"]
    L.append(f"- Redlines: {sh['k']} of {sh['n']} contracts had at least one round; median rounds per contract "
             f"{c['rounds_per_deal']['median']}.")
    for s, v in c["by_segment"].items():
        L.append(f"  - {s}: {v['with_redlines']} of {v['deals']} with redlines, median {v['median_rounds']} rounds")
    if "redlines_below_floor" in c:
        L.append(f"- Redlines below the {money(c['redline_floor'])} floor: {len(c['redlines_below_floor'])} deals"
                 + (" (" + ", ".join(x["deal_id"] for x in c["redlines_below_floor"][:10]) + ")"
                    if c["redlines_below_floor"] else "") + ".")
    if p["events_for_unknown_deals"] or p["events_not_recognised"] or p["events_without_date"]:
        L.append(f"- Not used: events for {p['events_for_unknown_deals']} deals not in the deals file, "
                 f"{p['events_without_date']} events with no readable date, unrecognised event names: "
                 + (", ".join(f"{k} ({v})" for k, v in p["events_not_recognised"].items()) or "none") + ".")
    L.append("- Read late reviews as a planning gap: ask about security review at qualification and put it in the "
             "close plan. The 30-day window and the stage list are pack defaults (`security_review_late_days`, "
             "`late_stages`).")
    return L


# ---------- quotes: early discounting and quotes outside the CRM ----------

def quote_rows(m, path, forced):
    rows, cols, notes = read(m, path, "quotes", forced, ("created",), ("quote_total",))
    raw = [str(r.get("discount_pct")).strip() for r in rows if r.get("discount_pct") not in (None, "")]
    bare = [m.num(v) for v in raw if "%" not in v and m.num(v) is not None]
    fraction = bool(bare) and all(0 <= x <= 1 for x in bare) and any(x > 0 for x in bare)
    for i, r in enumerate(rows):
        r["_row"] = i
        v = r.get("discount_pct")
        dp = m.num(v)
        if dp is not None and fraction and "%" not in str(v):
            dp *= 100
        r["_disc"] = dp
        r["_currency"] = ((r.get("_cur") or {}).get("quote_total") or str(r.get("currency") or "").strip().upper()
                          or None)
    notes["discount_as_fraction"] = fraction
    return rows, cols, notes


def order_key(r):
    c = r.get("created")
    return (0, c, r["_row"]) if isinstance(c, dt.date) else (1, dt.date.min, r["_row"])


def early_discounting(m, rows, policy, deals):
    by_deal = defaultdict(list)
    by_stage, not_ranked, no_disc = {}, Counter(), 0
    for r in rows:
        stage = (r.get("stage") or "").strip()
        phase = early_phase(stage, policy)
        if stage and phase is None:
            not_ranked[stage] += 1
        if r["_disc"] is None:
            no_disc += 1
            continue
        if stage:
            b = by_stage.setdefault(stage, {"phase": phase or "not ranked", "discounts": []})
            b["discounts"].append(r["_disc"])
        if r.get("deal_id"):
            by_deal[r["deal_id"]].append(r)
    early, out, groups = [], [], {"early": [], "later": []}
    for did in sorted(by_deal):
        qs = sorted(by_deal[did], key=order_key)
        first = next((q for q in qs if q["_disc"] > 0.05), None)
        d = deals.get(did) or {}
        row = {"deal_id": did, "first_discount_stage": "", "first_discount_pct": "", "first_discount_date": "",
               "phase": "", "early": "", "outcome": d.get("outcome", ""),
               "final_discount_pct": d.get("discount", "") if d else ""}
        if first is None:
            row.update(phase="no discount", early="no")
            if d.get("outcome") in ("won", "lost"):
                groups["later"].append(d)
        else:
            phase = early_phase(first.get("stage"), policy)
            c = first.get("created")
            row.update(first_discount_stage=first.get("stage") or "", first_discount_pct=round(first["_disc"], 2),
                       first_discount_date=c.isoformat() if isinstance(c, dt.date) else "",
                       phase=phase or "not ranked", early="yes" if phase == "early" else
                       "no" if phase else "not assessed")
            if phase == "early":
                early.append({"deal_id": did, "stage": first.get("stage"), "discount_pct": round(first["_disc"], 2),
                              "quote_id": first.get("quote_id") or "", "outcome": d.get("outcome", "")})
            if phase and d.get("outcome") in ("won", "lost"):
                groups["early" if phase == "early" else "later"].append(d)
        out.append(row)

    def outcome(ds):
        won = [d for d in ds if d["outcome"] == "won"]
        return {"deals": len(ds), "won": len(won), "win_rate": round(len(won) / len(ds), 3) if ds else None,
                **m.rate_ci(len(won), len(ds), policy),
                "avg_final_discount_won": round(statistics.mean(d["discount"] for d in won), 1) if won else None}
    res = {
        "deals_with_quotes": len(by_deal), "early": early,
        "rule": ("first discount at a stage before negotiation: "
                 + (", ".join(setting(policy, "early_stages")) if setting(policy, "early_stages")
                    else "stage names with discovery, qualification, demo, evaluation, proposal and similar words")),
        "by_stage": {s: {"phase": v["phase"], "quotes": len(v["discounts"]),
                         "avg_discount": round(statistics.mean(v["discounts"]), 1),
                         "median_discount": round(statistics.median(v["discounts"]), 1),
                         "max_discount": round(max(v["discounts"]), 1)} for s, v in by_stage.items()},
        "stages_not_ranked": dict(not_ranked), "quotes_without_discount": no_disc,
        "outcomes": {"early_discount": outcome(groups["early"]), "no_early_discount": outcome(groups["later"])},
        "caveat": CAVEAT,
    }
    return res, out


def early_report(e):
    L = ["", "## Early discounting", ""]
    L.append(f"- {len(e['early'])} of {e['deals_with_quotes']} deals with quotes had a discount first offered "
             f"before negotiation ({e['rule']}).")
    for x in e["early"][:10]:
        L.append(f"  - {x['deal_id']}: {x['discount_pct']}% at {x['stage']}" + (f" ({x['outcome']})" if x["outcome"] else ""))
    L.append("- Discount by stage (all quotes): " + "; ".join(
        f"{s} ({v['phase']}) avg {v['avg_discount']}%, max {v['max_discount']}%, n={v['quotes']}"
        for s, v in e["by_stage"].items()) + ".")
    if e["stages_not_ranked"]:
        L.append("- Stages not ranked (name them in `early_stages`): "
                 + ", ".join(f"{k} ({v})" for k, v in e["stages_not_ranked"].items()) + ".")
    o = e["outcomes"]
    for k, label in (("early_discount", "early discount"), ("no_early_discount", "no early discount")):
        v = o[k]
        if v["deals"]:
            L.append(f"- Closed deals with {label}: {v['won']} of {v['deals']} won"
                     + (f", 95% interval {v['ci_low'] * 100:.0f}-{v['ci_high'] * 100:.0f}%" if v["n"] else "")
                     + (" (small sample)" if v.get("small_sample") else "")
                     + (f"; average final discount on wins {v['avg_final_discount_won']}%"
                        if v["avg_final_discount_won"] is not None else "") + ".")
    L.append(f"- {e['caveat']}")
    return L


def is_true(v):
    return str(v or "").strip().lower() in TRUE_WORDS


def quote_integrity(m, rows, qcols, order_path, policy, deals, won, forced):
    res = {}
    if rows is None:
        return {"not_assessed": "needs --quotes (the CRM's quote records) to compare signed orders with"}, []
    if "quote_id" not in qcols:
        return {"not_assessed": "the quotes file has no quote_id column, so quotes outside the CRM and quote vs "
                                "order are not assessed"}, []
    checks = []
    with_quote = {r["deal_id"] for r in rows if r.get("deal_id") and r.get("quote_id")}
    no_quote = sorted(d["deal_id"] for d in won if d["deal_id"] not in with_quote)
    no_opp = [r["quote_id"] for r in rows if r.get("quote_id") and not r.get("deal_id")]
    unknown = sorted({r["deal_id"] for r in rows if r.get("deal_id") and r["deal_id"] not in deals})
    for did in no_quote:
        checks.append({"check": "won deal with no CRM quote", "deal_id": did, "quote_id": "", "detail":
                       "won with no quote record: the quote the customer saw can't be traced or its approval checked"})
    for q in no_opp:
        checks.append({"check": "quote with no opportunity", "deal_id": "", "quote_id": q,
                       "detail": "quote not linked to any opportunity"})
    primary = {}
    for did in with_quote:
        qs = sorted([r for r in rows if r.get("deal_id") == did and r.get("quote_id")], key=order_key)
        marked = [r for r in qs if is_true(r.get("primary"))]
        primary[did] = (marked or qs)[-1]
    res.update({"won_deals": len(won), "won_without_quote": no_quote,
                "won_without_quote_rate": {"k": len(no_quote), **m.rate_ci(len(no_quote), len(won), policy)},
                "quotes_without_opportunity": no_opp, "quotes_for_unknown_deals": len(unknown),
                "primary_quote_rule": "the quote marked primary, else the latest by created date, else the last row"})
    if order_path:
        orders, ocols, onotes = read(m, order_path, "orders", forced, (), ("order_total",))
        if "deal_id" not in ocols or "order_total" not in ocols:
            raise m.InputError("orders: needs deal_id and order_total columns (revops-contract-extract's order_row.ts "
                               "writes deal_id, order_total, currency, page, source_field, confidence, flags, document)")
        tol = setting(policy, "quote_order_tolerance_pct")
        matched, mism, na = 0, [], {}
        for o in orders:
            did = o.get("deal_id")
            if not did:
                continue
            q = primary.get(did)
            ocur = (o.get("_cur") or {}).get("order_total") or str(o.get("currency") or "").strip().upper() or None
            flags = str(o.get("flags") or "").strip()
            if q is None:
                na[did] = "no CRM quote"
                continue
            if o.get("order_total") is None:
                na[did] = "not assessed: " + (flags or "no order total")
                continue
            if q.get("quote_total") is None:
                na[did] = "not assessed: the quote has no total"
                continue
            if not m.same_currency(ocur, q["_currency"]):
                na[did] = "not assessed: currency mismatch"
                continue
            # in cents, so the limit itself is a match (as revops-contract-extract's exact compare reads it)
            oc, qc = round(o["order_total"] * 100), round(q["quote_total"] * 100)
            diff = (oc - qc) / 100
            if abs(oc - qc) * 100 <= abs(qc) * tol + 1e-6:
                matched += 1
                continue
            term = deals[did]["term"] if did in deals and deals[did]["term_known"] else None
            if ONE_YEAR.search(flags) and (term is None or term > 12):
                # one year's price against a quote for the whole term: different things, not a mismatch
                na[did] = (f"not comparable: the order gives a yearly price ({o['order_total']:,.2f}) and no total, the quote "
                           f"a total ({q['quote_total']:,.2f})" + (f" for {term:g} months" if term else "; the deal has no term"))
                continue
            if o.get("source_field") == "net_price" and diff < 0 and (term is None or term > 12):
                # no total contract value on the paper: its net price can be one year, or a ramp table's total without the
                # one-time fees that the quote counts. Above the quote it can't be either, so that stays a mismatch
                na[did] = (f"not comparable: the order states a net price ({o['order_total']:,.2f}) and no total contract value, "
                           f"the quote {q['quote_total']:,.2f}. The {abs(diff):,.2f} between them may be later years or one-time fees: "
                           "read the order" + (f" ({o['document']} p.{o.get('page') or '?'})" if o.get("document") else ""))
                continue
            pct = abs(oc - qc) / abs(qc) * 100 if qc else 100.0
            x = {"deal_id": did, "quote_id": q.get("quote_id"), "quote_total": round(q["quote_total"], 2),
                 "order_total": round(o["order_total"], 2), "difference": round(diff, 2),
                 "difference_pct": round(pct, 3), "currency": ocur or q["_currency"] or "",
                 "document": o.get("document") or "", "page": o.get("page") or "", "order_flags": flags,
                 "source_field": o.get("source_field") or ""}
            mism.append(x)
            checks.append({"check": "quote-order mismatch", "deal_id": did, "quote_id": x["quote_id"],
                           "detail": f"signed order {x['order_total']:,.2f} vs primary quote {x['quote_total']:,.2f} "
                                     f"({x['difference_pct']}%)" + (f"; order value flagged: {flags}" if flags else "")
                                     + ("; the order total is the net price, which may be one year only"
                                        if x["source_field"] == "net_price" else "")
                                     + (f"; {x['document']} p.{x['page']}" if x["document"] else ""),
                           "quote_total": x["quote_total"], "order_total": x["order_total"],
                           "difference": x["difference"], "currency": x["currency"]})
        for did, why in sorted(na.items()):
            checks.append({"check": "quote vs order not assessed", "deal_id": did, "quote_id": "", "detail": why})
        res.update({"orders": sum(1 for o in orders if o.get("deal_id")), "matched": matched,
                    "mismatches": sorted(mism, key=lambda x: -abs(x["difference"])), "orders_not_assessed": na,
                    "tolerance_pct": tol, "order_data_notes": onotes})
    for c in checks:
        for k in ("quote_total", "order_total", "difference", "currency"):
            c.setdefault(k, "")
    return res, checks


def quote_report(qi, money):
    L = ["", "## Quotes outside the CRM and quote vs order", ""]
    if "not_assessed" in qi:
        return L + [f"- Not assessed: {qi['not_assessed']}."]
    r = qi["won_without_quote_rate"]
    L.append(f"- Won deals with no CRM quote: {r['k']} of {r['n']}"
             + (" (" + ", ".join(qi["won_without_quote"][:10]) + ")" if qi["won_without_quote"] else "") + ".")
    L.append(f"- Quotes linked to no opportunity: {len(qi['quotes_without_opportunity'])}; quotes for deals not in the "
             f"deals file: {qi['quotes_for_unknown_deals']}.")
    if "orders" in qi:
        L.append(f"- Signed orders: {qi['orders']}; {qi['matched']} match the primary quote within "
                 f"{qi['tolerance_pct']}%, {len(qi['mismatches'])} differ, {len(qi['orders_not_assessed'])} not "
                 "assessed.")
        for x in qi["mismatches"][:10]:
            L.append(f"  - {x['deal_id']}: order {money(x['order_total'], x['currency'] or None)} vs quote "
                     f"{x['quote_id']} {money(x['quote_total'], x['currency'] or None)} ({x['difference_pct']}%)"
                     + (f", {x['document']} p.{x['page']}" if x["document"] else ""))
        L.append("- A mismatch is \"possible\" until someone reads both: an amendment, a one-year vs multi-year total "
                 "or a later quote version can explain it.")
    return L


# ---------- deal desk turnaround ----------

CLOCK = re.compile(r"^(?P<day>.*?\d)[T ,]\s*(?P<h>\d{1,2}):(?P<m>\d{2})(?::(?P<s>\d{2}))?(?:\.\d+)?\s*(?P<half>[AaPp]\.?[Mm]\.?)?$")


def iso_time(m, v, order):
    """A local date with a time ("3/2/2026 9:30 AM", "02.03.2026 14:30", "Mar 2, 2026 9:30 AM") as ISO text, read in the
    file's day/month order; anything else (ISO with a zone, a bare date, nonsense) as written."""
    s = str(v or "").strip()
    x = CLOCK.match(s)
    if not x or (re.match(r"\d{4}-\d{2}-\d{2}", s) and not x.group("half")):
        return v
    day, h = m.parse_date(x.group("day").strip(" ,"), {} if order is None else order), int(x.group("h"))
    if x.group("half"):
        if not 1 <= h <= 12:
            return v
        h = h % 12 + (12 if x.group("half").lower().startswith("p") else 0)
    if day is None or h > 23 or int(x.group("m")) > 59:
        return v
    return f"{day.isoformat()}T{h:02d}:{x.group('m')}:{x.group('s') or '00'}"


def local_times(m, rows, cols, label, forced):
    """Rewrite the date-and-time columns of one file as ISO text, in the file's one day/month order."""
    cols = [c for c in cols if any(r.get(c) for r in rows)]
    order, _why, check = m.file_date_order(rows, label, cols, forced)
    for r in rows if not check["withhold"] else []:
        for c in cols:
            r[c] = iso_time(m, r.get(c), order)
    return check


def parse_dt(v):
    s = str(v or "").strip()
    if not s:
        return None
    s = s.replace("Z", "+00:00").replace("z", "+00:00")
    try:
        return dt.datetime.fromisoformat(s)
    except ValueError:
        return None


def business_hours(a, b, hours):
    """Hours between a and b that fall Monday to Friday inside the business day (start, end)."""
    start, end = hours
    total, day = 0.0, a.date()
    while day <= b.date():
        if day.weekday() < 5:
            lo = max(a, dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=start))
            hi = min(b, dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=end))
            if hi > lo:
                total += (hi - lo).total_seconds() / 3600
        day += dt.timedelta(days=1)
    return round(total, 2)


def sla_for(m, level, policy):
    table = {**EXT_DEFAULTS["approval_sla_hours"], **{str(k).lower(): v for k, v in
                                                       (policy.get("approval_sla_hours") or {}).items()}}
    lv = str(level or "").strip().lower()
    if lv in table:
        return table[lv]
    rank = m.approver_rank(level, policy)
    return table.get(str(rank)) if rank else None


def turnaround(m, path, policy, forced="auto"):
    rows, cols = m.read_table(path, "approvals")
    for r in rows:
        for k in list(r):
            r[k] = unguard(r[k])
    local_times(m, rows, ("requested_at", "decided_at"), "approvals", forced)
    for need in ("requested_at", "level"):
        if need not in cols:
            raise m.InputError(f"approval requests: no {need} column (looked for {', '.join(ALIASES['approvals'][need])})")
    hours = tuple(setting(policy, "business_hours"))
    fy, lateq = policy["fiscal_year_start_month"], policy["late_quarter_days"]
    by_level, sla_of, within = defaultdict(list), {}, Counter()
    over, na, opened, out, qend = [], {}, 0, [], {"last_two_weeks": [], "rest": []}
    for i, r in enumerate(rows):
        rid = r.get("request_id") or f"row {i + 2}"
        level = (r.get("level") or "unknown").strip()
        req, dec = parse_dt(r.get("requested_at")), parse_dt(r.get("decided_at"))
        row = {"request_id": rid, "deal_id": r.get("deal_id", ""), "level": level,
               "requested_at": r.get("requested_at", ""), "decided_at": r.get("decided_at", ""),
               "business_hours": "", "sla_hours": "", "status": ""}
        sla = sla_for(m, level, policy)
        row["sla_hours"] = "" if sla is None else sla
        why = None
        if req is None:
            why = "no readable requested time"
        elif not r.get("decided_at"):
            opened += 1
            row["status"] = "open"
        elif dec is None:
            why = "no readable decided time"
        elif (req.tzinfo is None) != (dec.tzinfo is None):
            why = "mixed time zones"
        if why:
            na[rid] = why
            row["status"] = "not assessed: " + why
        if why or row["status"] == "open":
            out.append(row)
            continue
        if req.tzinfo is not None:
            dec = dec.astimezone(req.tzinfo)
            req, dec = req.replace(tzinfo=None), dec.replace(tzinfo=None)
        if dec < req:
            na[rid] = "decided before requested"
            row["status"] = "not assessed: decided before requested"
            out.append(row)
            continue
        h = business_hours(req, dec, hours)
        row["business_hours"] = h
        by_level[level].append(h)
        sla_of[level] = sla
        qe = m.quarter_end(req.date(), fy)
        qend["last_two_weeks" if (qe - req.date()).days < lateq else "rest"].append(h)
        if sla is None:
            row["status"] = "no service level for this level"
        elif h <= sla:
            within[level] += 1
            row["status"] = "within"
        else:
            row["status"] = "over"
            over.append({"request_id": rid, "deal_id": r.get("deal_id", ""), "level": level,
                         "business_hours": h, "sla_hours": sla})
        out.append(row)
    levels = {}
    for lv, hs in sorted(by_level.items(), key=lambda x: (m.approver_rank(x[0], policy) or 9, x[0])):
        s = stats(hs, 0.9)
        sla = sla_of[lv]
        levels[lv] = {**s, "sla_hours": sla,
                      **({"within_sla": within[lv], "within_rate": m.rate_ci(within[lv], len(hs), policy)}
                         if sla is not None else {"within_sla": None})}
    allh = [h for hs in by_level.values() for h in hs]
    res = {"requests": len(rows), "decided": len(allh), "open": opened, "all": stats(allh, 0.9), "by_level": levels,
           "quarter_end": {k: stats(v, 0.9) for k, v in qend.items()},
           "over_sla": sorted(over, key=lambda x: -x["business_hours"]), "not_assessed": na,
           "business_hours": list(hours), "clock": "from the requested time (a complete request) to the decision; "
           "Monday to Friday, public holidays not known"}
    return res, out


def turnaround_report(t):
    L = ["", "## Deal desk turnaround", ""]
    a = t["all"]
    L.append(f"- {t['decided']} decided requests: median {a['median']} business hours, 90th percentile {a['p90']} "
             f"({t['clock']}, {t['business_hours'][0]}:00-{t['business_hours'][1]}:00); {t['open']} still open.")
    for lv, v in t["by_level"].items():
        sl = (f"; service level {v['sla_hours']} h, {v['within_sla']} of {v['n']} within" if v["sla_hours"] is not None
              else "; no service level set for this level")
        L.append(f"  - {lv}: median {v['median']} h, 90th percentile {v['p90']} h (n={v['n']}){sl}")
    q = t["quarter_end"]
    L.append(f"- Last two weeks of the quarter: median {q['last_two_weeks']['median']} h (n={q['last_two_weeks']['n']}); "
             f"rest of the quarter: median {q['rest']['median']} h (n={q['rest']['n']}).")
    if t["over_sla"]:
        L.append("- Over the service level: " + ", ".join(
            f"{x['request_id']} ({x['level']}, {x['business_hours']} h vs {x['sla_hours']})" for x in t["over_sla"][:10]) + ".")
    if t["not_assessed"]:
        L.append("- Not assessed: " + ", ".join(f"{k} ({v})" for k, v in t["not_assessed"].items()) + ".")
    L.append("- Read speed with accuracy: a fast desk that finance sends back is not fast. Service levels are pack "
             "defaults (`approval_sla_hours`) unless the policy sets them.")
    return L


# ---------- average discount by band ----------

def short_money(x):
    return f"{x / 1e6:g}M" if x >= 1e6 else f"{x / 1e3:g}k" if x >= 1e3 else f"{x:g}"


def size_band(v, edges):
    edges = sorted(edges)
    if v < edges[0]:
        return f"under {short_money(edges[0])}"
    for lo, hi in zip(edges, edges[1:]):
        if v < hi:
            return f"{short_money(lo)}-{short_money(hi)}"
    return f"{short_money(edges[-1])}+"


def discount_by_band(m, won, policy):
    edges = setting(policy, "size_bands")
    cur = m.currency_of(won)
    multi = len({cur(d) for d in won}) > 1
    fy = policy["fiscal_year_start_month"]
    full = [d for d in won if d["discount"] >= 99.5]
    groups = defaultdict(lambda: defaultdict(list))
    for d in won:
        if d["discount"] >= 99.5 or not d.get("list_total"):
            continue
        tag = f" ({cur(d) or 'unstated'})" if multi else ""
        groups["deal_size"][size_band(d.get("list_annual", d["list_total"]), edges) + tag].append(d)
        groups["segment"][(d.get("segment") or "unknown") + tag].append(d)
        groups["approval_level"][(d.get("required_approver") or "none") + tag].append(d)
        cd = d.get("close_date")
        if isinstance(cd, dt.date):
            groups["week_of_quarter"][str(m.week_of_quarter(cd, fy)) + tag].append(d)
    res, rows = {}, []
    for dim in ("deal_size", "segment", "approval_level", "week_of_quarter"):
        res[dim] = {}
        keys = groups[dim]
        order = sorted(keys, key=lambda k: (int(k.split()[0]) if dim == "week_of_quarter" else
                                            (m.approver_rank(k.split(" (")[0], policy) or 0) if dim == "approval_level"
                                            else 0, k))
        for k in order:
            ds = keys[k]
            ls = sum(d["list_total"] for d in ds)
            ns = sum(d.get("net_total", d["net_annual"]) for d in ds)
            v = {"deals": len(ds), "weighted_discount": round(100 * (1 - ns / ls), 1) if ls else None,
                 "median_discount": round(statistics.median(d["discount"] for d in ds), 1)}
            res[dim][k] = v
            rows.append({"dimension": dim, "band": k, **v, "currency": (cur(ds[0]) or "") if ds else ""})
    res["size_bands"] = edges
    res["excluded_full_discount"] = len(full)
    res["method"] = ("value-weighted: 1 - sum(net) / sum(list) on each deal's first-year value (one-time fees "
                     "included, as the report's weighted discount), with the median deal discount beside it; approval "
                     "level is the one the discount needs under the policy")
    return res, rows


def band_report(b):
    L = ["", "## Average discount by band", ""]
    names = {"deal_size": "Deal size (annual list value)", "segment": "Segment",
             "approval_level": "Approval level the discount needs", "week_of_quarter": "Week of quarter"}
    for dim, title in names.items():
        L.append(f"- {title}: " + "; ".join(f"{k} {v['weighted_discount']}% weighted, median {v['median_discount']}% "
                                            f"(n={v['deals']})" for k, v in b[dim].items()) + ".")
    if b["excluded_full_discount"]:
        L.append(f"- {b['excluded_full_discount']} deals at 100% discount (trials, credits) left out.")
    L.append("- A rising discount with size is planned only if it follows a ladder; a later week of quarter deeper "
             "than the rest points to quarter-end pressure. Band edges are pack defaults (`size_bands`).")
    return L


# ---------- entry from deal_check.run ----------

def run_extras(m, a, policy, deals, won, forced, out_dir, as_of=None, main_cols=frozenset()):
    """New summary keys and report lines for whichever optional inputs were given; writes their CSVs."""
    import os
    keys, lines = {}, []
    by_id = {d["deal_id"]: d for d in deals.values()}
    if getattr(a, "deal_events", None):
        p, rows = procurement(m, a.deal_events, policy, by_id, forced)
        why = m.withheld("events")
        if why:
            p, rows = {"not_assessed": why}, []
        keys["procurement"] = p
        m.write_rows(os.path.join(out_dir, "procurement_deals.csv"), list(rows[0]) if rows else ["deal_id"], rows)
        lines += ["", "## Procurement and security review", "", f"- Not assessed: {why}"] if why else procurement_report(p, m.money)
    qrows, qcols = None, set()
    if getattr(a, "quotes", None):
        qrows, qcols, qnotes = quote_rows(m, a.quotes, forced)
        e, rows = early_discounting(m, qrows, policy, by_id)
        e["data_notes"] = qnotes
        why = m.withheld("quotes")          # which quote came first can't be told
        if why:
            e, rows = {"not_assessed": why, "data_notes": qnotes}, []
        keys["early_discounting"] = e
        m.write_rows(os.path.join(out_dir, "early_discounts.csv"), list(rows[0]) if rows else ["deal_id"], rows)
        lines += ["", "## Early discounting", "", f"- Not assessed: {why}"] if why else early_report(e)
    if getattr(a, "quotes", None) or getattr(a, "orders", None):
        qi, checks = quote_integrity(m, qrows, qcols, getattr(a, "orders", None), policy, by_id, won, forced)
        keys["quote_integrity"] = qi
        if checks:
            m.write_rows(os.path.join(out_dir, "quote_checks.csv"), ["check", "deal_id", "quote_id", "detail",
                                                                      "quote_total", "order_total", "difference",
                                                                      "currency"], checks)
        lines += quote_report(qi, m.money)
    if getattr(a, "approval_requests", None):
        t, rows = turnaround(m, a.approval_requests, policy, forced)
        keys["approval_turnaround"] = t
        m.write_rows(os.path.join(out_dir, "approval_turnaround.csv"), list(rows[0]) if rows else ["request_id"], rows)
        lines += turnaround_report(t)
    if getattr(a, "discount_bands", False):
        b, rows = discount_by_band(m, won, policy)
        keys["discount_by_band"] = b
        m.write_rows(os.path.join(out_dir, "discount_by_band.csv"),
                     ["dimension", "band", "deals", "weighted_discount", "median_discount", "currency"], rows)
        lines += band_report(b)
    k, ln, out_files = dm.run(m, sys.modules[__name__], a, policy, by_id, won, forced, as_of, main_cols)
    keys.update(k)
    lines += ln
    for name, cols, rows in out_files:
        m.write_rows(os.path.join(out_dir, name), cols, rows)
    return keys, lines
