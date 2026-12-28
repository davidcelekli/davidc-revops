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
    # often takes 1-2 weeks to complete the questionnaire, then each review takes 4-14 days, so about 4 weeks]. This
    # window is the pack's addition to the wiki's late-find rate (stage only, reported beside it); false switches it off.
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
        "review_type": ["review_type", "security_review_type", "questionnaire_type", "assessment_type"],
        "deal_type": ["deal_type", "opportunity_type", "opp_type", "sale_type", "business_type"],
        "paper": ["paper", "contract_paper", "paper_type", "whose_paper"],
    },
    # more columns of the deals file for contract cycle time, read apart so deal_check.py sees what it always did
    "deal_contract": {
        "deal_id": ["deal_id", "opportunity_id", "quote_id", "id"],
        "deal_type": ["deal_type", "opportunity_type", "opp_type", "sale_type", "business_type"],
        "self_serve": ["self_serve", "is_self_serve", "self_service"],
        "auto_renewed": ["auto_renewed", "renewed_automatically", "is_auto_renewal"],
        "paper": ["paper", "contract_paper", "paper_type", "whose_paper"],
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
        # time waiting on the rep for missing information: the wiki's deal desk turnaround stops the clock for it
        "waiting_on_rep_at": ["waiting_on_rep_at", "returned_to_rep_at", "sent_back_at", "info_requested_at",
                              "on_hold_at", "paused_at"],
        "rep_replied_at": ["rep_replied_at", "rep_responded_at", "info_received_at", "resubmitted_at", "resumed_at"],
        "waiting_on_rep_hours": ["waiting_on_rep_hours", "on_hold_hours", "paused_hours", "rep_wait_hours"],
    },
    **dm.ALIASES,
}
import os  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its siblings, also under python -I
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)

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
        if k == "security_review_late_days" and v is False:
            continue                # the window switched off: only the stage makes a review late
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
            raise error(f"policy: {k} is a number, 0 or more" + (" (or false to switch the window off)"
                                                                 if k == "security_review_late_days" else ""))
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
        # the buyer's approval ends the review; the seller's completed answers end only the seller's part
        if any(w in n for w in ("approved", "passed", "cleared", "accepted", "signed_off", "sign_off")):
            return "sr_approved"
        if any(w in n for w in ("answered", "responded", "response", "answers", "submitted", "returned")) or \
                ("questionnaire" in n and any(w in n for w in ("complete", "done", "finished"))):
            return "sr_answered"
        if any(w in n for w in ("complete", "done", "closed", "finished")):
            return "sr_completed"   # doesn't say whose step: read per file (procurement)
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

DEAL_TYPE_LEFT_OUT = (("automatic renewal", re.compile(r"auto\w*_?renew|renew\w*_auto|evergreen")),
                      ("self-serve", re.compile(r"self_?serv|click_?through|online|web_?(sign|purchase|order)|plg")))
SR_END = {"sr_approved": "buyer approval",
          "sr_completed": "a completed event that doesn't say whose step it was, as the file logs no buyer approval",
          "sr_answered": "not assessed: the file logs only the seller's completed answers, no buyer approval, so "
                         "request to answers is seller time, not the cycle to approval"}


def contract_scope(m, deals_path, ev_info):
    """Per deal: why its contract is left out of contract cycle time (automatic renewals, self-serve), its paper, and which
    columns were missing. ev_info: deal_type and paper read from the events file."""
    info, cols = {}, set()
    if deals_path:
        rows, cols = m.read_table(deals_path, "deal_contract")
        for r in rows:
            x = info.setdefault(r.get("deal_id") or "", {})
            for k in ("deal_type", "self_serve", "auto_renewed", "paper"):
                if r.get(k) and not x.get(k):
                    x[k] = unguard(r[k])
    for did, x in ev_info.items():
        for k, v in x.items():
            info.setdefault(did, {}).setdefault(k, v)
    has = {k: k in cols or any(k in x for x in ev_info.values()) for k in ("deal_type", "self_serve", "auto_renewed",
                                                                          "paper")}

    def why_out(did):
        x = info.get(did, {})
        t = norm(x.get("deal_type"))
        for reason, rx in DEAL_TYPE_LEFT_OUT:
            if t and rx.search(t):
                return reason
        if dm.yes(x.get("self_serve")):
            return "self-serve"
        if dm.yes(x.get("auto_renewed")):
            return "automatic renewal"
        return None
    missing = []
    if not has["deal_type"]:
        covered = [w for w, k in (("self-serve deals", "self_serve"), ("automatic renewals", "auto_renewed")) if has[k]]
        missing.append("no deal type column (" + ", ".join(ALIASES["deal_contract"]["deal_type"]) + "), so automatic renewals"
                       + ("" if "self_serve" in [k for k in has if has[k]] else " and self-serve deals")
                       + " can't be left out" + (f" ({' and '.join(covered)} are, from their own column)"
                                                 if covered else ""))
    if not has["paper"]:
        missing.append("no paper column (" + ", ".join(ALIASES["deal_contract"]["paper"]) + "), so contract cycle "
                       "time isn't split by whose paper was used")
    return why_out, (lambda did: (info.get(did, {}).get("paper") or "").strip() or "unstated"), has["paper"], missing


def procurement(m, path, policy, deals, forced, deals_path=None):
    rows, cols, notes = read(m, path, "events", forced, ("date",))
    for need in ("deal_id", "event", "date"):
        if need not in cols:
            raise m.InputError(f"deal events: no {need} column (looked for {', '.join(ALIASES['events'][need])})")
    late_days = setting(policy, "security_review_late_days")
    late_list = setting(policy, "late_stages")
    floor = setting(policy, "redline_floor")
    edges = setting(policy, "size_bands")
    per = defaultdict(lambda: defaultdict(list))
    seg_hint, rtype, ev_info, unknown_deals, unrecognised, undated = {}, {}, {}, set(), Counter(), 0
    for r in rows:
        did = r.get("deal_id")
        if not did:
            continue
        for k in ("deal_type", "paper"):
            if r.get(k):
                ev_info.setdefault(did, {}).setdefault(k, r[k])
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
        if kind.startswith("sr_") and r.get("review_type"):
            rtype.setdefault(did, r["review_type"].strip())
    why_out, paper_of, has_paper, missing = contract_scope(m, deals_path, ev_info)

    # Which event ends a review is decided once per file, as redline_source is: a file that logs the buyer's approval
    # ends every review there (a completed event before it is the seller's answers, and a review with no approval is
    # open); otherwise the review ends at its completed event, and seller and buyer time can't be told apart.
    file_kinds = {k for ev in per.values() for k in ev if ev[k]}
    end_kind = next((k for k in ("sr_approved", "sr_completed", "sr_answered") if k in file_kinds), "sr_approved")
    seller_kinds = {"sr_approved": ("sr_answered", "sr_completed"), "sr_completed": ("sr_answered",),
                    "sr_answered": ("sr_answered",)}[end_kind]

    # A redline round is a redline event. A returned contract counts as one only when the file logs no redline
    # events at all, so a team that logs both is not counted twice and a clean return is not a redline.
    red_kind = "redline" if any(ev["redline"] for ev in per.values()) else "returned"
    out_rows, sr_cycle, sr_by_seg, ct_cycle, ct_by_seg = [], [], defaultdict(list), [], defaultdict(list)
    sr_by_type, seller, buyer = defaultdict(list), [], []
    ct_by_size, ct_by_paper, left_out = defaultdict(list), defaultdict(list), defaultdict(list)
    late, late_wiki, assessed, opened, completed, out_of_order, open_contracts = [], [], 0, 0, 0, 0, 0
    stage_unplaced = 0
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
               "contract_sent": "", "signed": "", "contract_cycle_days": "", "redline_rounds": "",
               "security_review_type": "", "security_answered": "", "security_seller_days": "",
               "security_buyer_days": "", "late_by_stage": "", "deal_type_left_out": "", "paper": "", "size_band": ""}
        if ev["sr_requested"]:
            req, stage = sorted(ev["sr_requested"])[0]
            typ = rtype.get(did, "unstated")
            row.update(security_requested=req.isoformat(), security_stage=stage,
                       security_review_type=rtype.get(did, ""))
            done = [] if end_kind == "sr_answered" else sorted(x[0] for x in ev[end_kind] if x[0] >= req)
            ans = sorted(x[0] for k in seller_kinds for x in ev[k] if x[0] >= req and (not done or x[0] <= done[0]))
            if ans:
                sd = (ans[0] - req).days
                seller.append(sd)
                row.update(security_answered=ans[0].isoformat(), security_seller_days=sd)
            if done:
                completed += 1
                days = (done[0] - req).days
                sr_cycle.append(days)
                sr_by_seg[seg].append(days)
                sr_by_type[typ].append(days)
                row.update(security_completed=done[0].isoformat(), security_cycle_days=days)
                if ans:
                    buyer.append((done[0] - ans[0]).days)
                    row["security_buyer_days"] = (done[0] - ans[0]).days
            else:
                opened += 1
            by_stage = stage_is(stage, late_list, LATE_STAGE_WORDS)
            # the wiki's late-find rate: asked for after the deal entered commit or the contract stage, over all reviews
            row["late_by_stage"] = "yes" if by_stage else "no" if by_stage is False or stage else "unknown"
            if by_stage:
                late_wiki.append(did)
            elif by_stage is None and not stage:
                stage_unplaced += 1
            why = []
            if by_stage:
                why.append(f"asked for at the {stage} stage")
            if late_days is not False and close is not None and (close - req).days <= late_days:
                gap = (close - req).days
                why.append(f"{gap} days before close" if gap >= 0 else f"{-gap} days after close")
            if by_stage or (close is not None and late_days is not False):
                assessed += 1
                row["security_review_late"] = "yes" if why else "no"
                if why:
                    late.append({"deal_id": did, "segment": seg, "requested": req.isoformat(), "stage": stage,
                                 "close_date": close.isoformat() if close else None, "why": "; ".join(why)})
                    row["late_why"] = "; ".join(why)
            else:
                row["security_review_late"] = ("not assessed: the stage isn't a late one and the window is off"
                                               if late_days is False and close is not None else
                                               "not assessed: no close date and the stage isn't a late one")
        sent = sorted(x[0] for x in ev["legal_sent"])
        n_red = len(ev[red_kind])
        if sent:
            row["contract_sent"] = sent[0].isoformat()
            after = [s for s in signed if s >= sent[0]]
            out = why_out(did)
            if out:
                left_out[out].append(did)
                row["deal_type_left_out"] = out
            if after:
                days = (after[0] - sent[0]).days
                row.update(signed=after[0].isoformat())
                if out:
                    row["contract_cycle_days"] = f"left out: {out}"
                else:
                    ct_cycle.append(days)
                    ct_by_seg[seg].append(days)
                    lv = d.get("list_annual", d.get("list_total"))
                    if lv is not None:
                        band = size_band(lv, edges)
                        ct_by_size[band].append(days)
                        row["size_band"] = band
                    if has_paper:
                        ct_by_paper[paper_of(did)].append(days)
                        row["paper"] = paper_of(did)
                    row["contract_cycle_days"] = days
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
    n_reviews = completed + opened
    split_why = ("the file logs one completion event per review, so seller time and buyer time can't be told apart "
                 "(each review ends at " + SR_END[end_kind] + "); log the seller's completed answers and the buyer's "
                 "approval as two events")
    split = bool(buyer)
    review_type_col = "review_type" in cols
    res = {
        "deals_with_events": len(per),
        "security_review": {
            "reviews": n_reviews, "completed": completed, "open": opened,
            "cycle_days": {"all": stats(sr_cycle), "by_segment": {s: stats(v) for s, v in sorted(sr_by_seg.items())},
                           "by_review_type": ({t: stats(v) for t, v in sorted(sr_by_type.items())} if review_type_col
                                              else {"not_assessed": "no review_type column (looked for "
                                                    + ", ".join(ALIASES["events"]["review_type"]) + ")"})},
            "clock_end": SR_END[end_kind],
            "definition": ("calendar days from the first request to " + (SR_END[end_kind] if end_kind != "sr_answered"
                                                                         else "the buyer's approval") + "; seller time is the "
                           "request to the seller's completed answers, buyer time the answers to the buyer's approval"),
            "seller_days": stats(seller) if seller else {"not_assessed": split_why},
            "buyer_days": stats(buyer) if split else {"not_assessed": split_why},
            "late": late, "late_rate": {"k": len(late), **m.rate_ci(len(late), assessed, policy)},
            "late_rule": ((f"pack rule: first asked for at a late stage ({stage_text}) or {late_days} days or less "
                           "before close (`security_review_late_days`), over reviews with a late stage or a close date")
                          if late_days is not False else
                          f"pack rule: first asked for at a late stage ({stage_text}); the window before close is off"),
            "late_wiki": late_wiki,
            "late_rate_wiki": {"k": len(late_wiki), **m.rate_ci(len(late_wiki), n_reviews, policy)},
            "late_rule_wiki": (f"the wiki's late-find rate: reviews first asked for at a late stage ({stage_text}) / "
                               "all reviews"),
            "late_stage_unknown": stage_unplaced,
        },
        "contract": {
            "cycle_days": {"all": stats(ct_cycle), "by_segment": {s: stats(v) for s, v in sorted(ct_by_seg.items())},
                           "by_size_band": {b: stats(v) for b, v in sorted(ct_by_size.items())},
                           "by_paper": ({p_: stats(v) for p_, v in sorted(ct_by_paper.items())} if has_paper else
                                        {"not_assessed": next(x for x in missing if x.startswith("no paper"))})},
            "definition": ("calendar days from the first contract or order form sent to the first signature after it; "
                           "automatic renewals and self-serve or click-through deals left out when the files say which they are"),
            "left_out": {k: v for k, v in sorted(left_out.items())},
            "columns_missing": missing,
            "size_bands": edges,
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


def cut_line(title, cut):
    if "not_assessed" in cut:
        return f"  - {title}: not assessed: {cut['not_assessed']}."
    return (f"  - {title}: " + "; ".join(f"{k} median {v['median']} days, 80th percentile {v['p80']} (n={v['n']})"
                                         for k, v in cut.items()) + ".") if cut else f"  - {title}: none."


def procurement_report(p, money):
    sr, c = p["security_review"], p["contract"]
    L = ["", "## Procurement and security review", ""]
    a = sr["cycle_days"]["all"]
    L.append(f"- Security reviews: {sr['reviews']} ({sr['completed']} completed, {sr['open']} open). Cycle time, "
             f"request to {sr['clock_end']}: median {a['median']} days, 80th percentile {a['p80']} (n={a['n']}).")
    for s, v in sr["cycle_days"]["by_segment"].items():
        L.append(f"  - {s}: median {v['median']} days, 80th percentile {v['p80']} (n={v['n']})")
    L.append(cut_line("By review type", sr["cycle_days"]["by_review_type"]))
    if "not_assessed" in sr["seller_days"]:
        L.append(f"- Security review seller time and buyer time: not assessed: {sr['seller_days']['not_assessed']}.")
    elif "not_assessed" in sr["buyer_days"]:
        se = sr["seller_days"]
        L.append(f"- Seller time (request to the seller's completed answers): median {se['median']} days, 80th "
                 f"percentile {se['p80']} (n={se['n']}). Buyer time: not assessed: no buyer approval in the file.")
    else:
        se, bu = sr["seller_days"], sr["buyer_days"]
        L.append(f"- Seller time (request to the seller's completed answers): median {se['median']} days, 80th "
                 f"percentile {se['p80']} (n={se['n']}). Buyer time (answers to the buyer's approval): median "
                 f"{bu['median']} days, 80th percentile {bu['p80']} (n={bu['n']}).")
    lw = sr["late_rate_wiki"]
    L.append(f"- Found late ({sr['late_rule_wiki']}): {lw['k']} of {lw['n']} reviews"
             + (f", 95% interval {lw['ci_low'] * 100:.0f}-{lw['ci_high'] * 100:.0f}%" if lw["n"] else "")
             + (" (small sample)" if lw.get("small_sample") else "")
             + (f"; {sr['late_stage_unknown']} with no stage recorded" if sr["late_stage_unknown"] else "") + ".")
    lr = sr["late_rate"]
    L.append(f"- Found late ({sr['late_rule']}): {lr['k']} of {lr['n']} reviews"
             + (f", 95% interval {lr['ci_low'] * 100:.0f}-{lr['ci_high'] * 100:.0f}%" if lr["n"] else "")
             + (" (small sample)" if lr.get("small_sample") else "") + ".")
    for x in sr["late"][:10]:
        L.append(f"  - {x['deal_id']} ({x['segment']}): {x['why']}")
    a = c["cycle_days"]["all"]
    L.append(f"- Contract cycle (first contract sent to signature, calendar days): median {a['median']} days, 80th "
             f"percentile {a['p80']} (n={a['n']}); {c['open']} contracts out and unsigned"
             + (f"; {c['out_of_order']} not assessed (signed before sent)" if c["out_of_order"] else "") + ".")
    for s, v in c["cycle_days"]["by_segment"].items():
        L.append(f"  - {s}: median {v['median']} days, 80th percentile {v['p80']} (n={v['n']})")
    L.append(cut_line("By deal size (annual list value)", c["cycle_days"]["by_size_band"]))
    L.append(cut_line("By paper", c["cycle_days"]["by_paper"]))
    if c["left_out"]:
        L.append("- Left out of contract cycle time: " + "; ".join(
            f"{len(v)} {k}{'s' if len(v) != 1 and k.endswith('renewal') else ''} ("
            + ", ".join(v[:10]) + (", ..." if len(v) > 10 else "") + ")" for k, v in c["left_out"].items())
            + ".")
    for x in c["columns_missing"]:
        if not x.startswith("no paper"):
            L.append(f"- Contract cycle time: {x}.")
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
             "`late_stages`); the wiki's rule uses the stage alone.")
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


def add_business_hours(a, hours, bh):
    """The moment `hours` business hours after a (Monday to Friday inside the business day bh)."""
    start, end = bh
    left, day = float(hours), a.date()
    for _ in range(3660):
        if day.weekday() < 5:
            lo = max(a, dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=start))
            hi = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=end)
            if hi > lo:
                span = (hi - lo).total_seconds() / 3600
                if span >= left - 1e-9:
                    return lo + dt.timedelta(hours=left)
                left -= span
        day += dt.timedelta(days=1)
    return None


# A status that says the request is with the rep for missing information: the clock is stopped.
WAITING_ON_REP = re.compile(r"(^|_)(waiting|awaiting|pending|returned|sent_back|on_hold|need\w*|info\w*_requested|"
                            r"more_info\w*)(_(on|for|to))?_(the_)?(rep|sales|seller|ae|account_exec\w*|info\w*)(_|$)|"
                            r"(^|_)(sent_back|returned_to_rep|on_hold)(_|$)")
TURNAROUND_DEFINITION = ("business hours from the complete request (requested_at) to the decision (decided_at: approved, "
                         "rejected or sent back), Monday to Friday inside business_hours, less the business hours "
                         "waiting on the rep (waiting_on_rep_at to rep_replied_at, or waiting_on_rep_hours); median and "
                         "90th percentile (nearest rank) of decided requests")
SLA_DEFINITION = ("requests decided within their level's service level / requests whose service level fell due by the "
                  "as-of date: decided requests, and open requests past due, which count as misses; an open request "
                  "not yet due, or waiting on the rep, is pending")


def turnaround(m, path, policy, forced="auto", as_of=None, as_of_given=True):
    rows, cols = m.read_table(path, "approvals")
    for r in rows:
        for k in list(r):
            r[k] = unguard(r[k])
    local_times(m, rows, ("requested_at", "decided_at", "waiting_on_rep_at", "rep_replied_at"), "approvals", forced)
    for need in ("requested_at", "level"):
        if need not in cols:
            raise m.InputError(f"approval requests: no {need} column (looked for {', '.join(ALIASES['approvals'][need])})")
    hours = tuple(setting(policy, "business_hours"))
    fy, lateq = policy["fiscal_year_start_month"], policy["late_quarter_days"]
    # the as-of moment is the end of the as-of day; without one, open requests can't be judged
    cutoff = dt.datetime.combine(as_of + dt.timedelta(days=1), dt.time()) if isinstance(as_of, dt.date) else None
    pause_cols = bool({"waiting_on_rep_at", "waiting_on_rep_hours"} & cols)
    by_level, by_type, sla_of, within = defaultdict(list), defaultdict(list), {}, Counter()
    past_due, pending = Counter(), Counter()
    over, late_open, na, opened, out, qend = [], [], {}, 0, [], {"last_two_weeks": [], "rest": []}
    paused_n, paused_h = 0, 0.0
    for i, r in enumerate(rows):
        rid = r.get("request_id") or f"row {i + 2}"
        level = (r.get("level") or "unknown").strip()
        rtype = (r.get("request_type") or "").strip() or "unstated"
        req, dec = parse_dt(r.get("requested_at")), parse_dt(r.get("decided_at"))
        ps, pe = parse_dt(r.get("waiting_on_rep_at")), parse_dt(r.get("rep_replied_at"))
        ph = m.num(r.get("waiting_on_rep_hours"))
        row = {"request_id": rid, "deal_id": r.get("deal_id", ""), "level": level,
               "requested_at": r.get("requested_at", ""), "decided_at": r.get("decided_at", ""),
               "business_hours": "", "sla_hours": "", "status": "", "request_type": r.get("request_type", ""),
               "waiting_on_rep_hours": "", "due_at": ""}
        sla = sla_for(m, level, policy)
        row["sla_hours"] = "" if sla is None else sla
        why = None
        stamps = [x for x in (req, dec, ps, pe) if x is not None]
        if req is None:
            why = "no readable requested time"
        elif r.get("decided_at") and dec is None:
            why = "no readable decided time"
        elif (r.get("waiting_on_rep_at") and ps is None) or (r.get("rep_replied_at") and pe is None):
            why = "no readable waiting-on-rep time"
        elif len({x.tzinfo is None for x in stamps}) > 1:
            why = "mixed time zones"
        elif ph is not None and ph < 0:
            why = "negative waiting-on-rep hours"
        if why:
            na[rid] = why
            row["status"] = "not assessed: " + why
            out.append(row)
            continue
        if req.tzinfo is not None:
            req, dec, ps, pe = [None if x is None else x.astimezone(req.tzinfo).replace(tzinfo=None)
                                for x in (req, dec, ps, pe)]
        if dec is not None and dec < req:
            na[rid] = "decided before requested"
            row["status"] = "not assessed: decided before requested"
            out.append(row)
            continue
        if ps is not None and pe is not None and pe < ps:
            na[rid] = "rep replied before the request went back to the rep"
            row["status"] = "not assessed: " + na[rid]
            out.append(row)
            continue

        def elapsed(end):
            """Business hours from the request to `end`, less the business hours waiting on the rep."""
            raw, wait = business_hours(req, end, hours), 0.0
            if ps is not None:
                lo, hi = max(ps, req), min(pe or end, end)
                wait = business_hours(lo, hi, hours) if hi > lo else 0.0
            elif ph is not None:
                wait = ph
            wait = min(wait, raw)
            return round(raw - wait, 2), round(wait, 2)

        if sla is not None:
            if ps is not None and pe is not None and business_hours(req, max(ps, req), hours) < sla:
                due = add_business_hours(pe, sla - business_hours(req, max(ps, req), hours), hours)
            elif ps is not None and pe is None:
                due = None if business_hours(req, max(ps, req), hours) < sla else add_business_hours(req, sla, hours)
            else:
                due = add_business_hours(req, sla + (ph or 0), hours)
            row["due_at"] = due.isoformat(timespec="minutes") if due else ""
        waiting = bool(WAITING_ON_REP.search(norm(r.get("decision"))))
        if not r.get("decided_at"):
            opened += 1
            if ps is not None and pe is None or waiting:
                row["status"] = "open, waiting on the rep"
                pending[level] += 1
            elif cutoff is None:
                row["status"] = "open (no as-of date, so not judged)"
            elif req >= cutoff:
                row["status"] = "open, asked for after the as-of date"
            elif sla is None:
                row["status"] = "open; no service level for this level"
            else:
                h, wait = elapsed(max(cutoff, req))
                row["business_hours"] = h
                if wait:
                    row["waiting_on_rep_hours"] = wait
                if h > sla:
                    row["status"] = "open past due"
                    past_due[level] += 1
                    sla_of[level] = sla
                    late_open.append({"request_id": rid, "deal_id": r.get("deal_id", ""), "level": level,
                                      "business_hours_so_far": h, "sla_hours": sla, "due_at": row["due_at"]})
                else:
                    row["status"] = "open, not yet due"
                    pending[level] += 1
            out.append(row)
            continue
        if ps is not None and pe is None:
            na[rid] = "waiting on the rep with no end time"
            row["status"] = "not assessed: waiting on the rep with no end time"
            out.append(row)
            continue
        h, wait = elapsed(dec)
        row["business_hours"] = h
        if wait:
            row["waiting_on_rep_hours"] = wait
            paused_n += 1
            paused_h += wait
        by_level[level].append(h)
        by_type[rtype].append(h)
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
    for lv in sorted(set(by_level) | set(past_due) | set(pending),
                     key=lambda x: (m.approver_rank(x, policy) or 9, x)):
        hs = by_level.get(lv, [])
        s = stats(hs, 0.9)
        sla = sla_of.get(lv, sla_for(m, lv, policy))
        due = len(hs) + past_due[lv]
        levels[lv] = {**s, "sla_hours": sla,
                      **({"within_sla": within[lv], "within_rate": m.rate_ci(within[lv], due, policy)}
                         if sla is not None else {"within_sla": None}),
                      "open_past_due": past_due[lv], "pending": pending[lv]}
    allh = [h for hs in by_level.values() for h in hs]
    k_all = sum(within.values())
    n_all = sum(len(by_level[lv]) for lv in by_level if sla_of.get(lv) is not None) + sum(past_due.values())
    type_why = None if "request_type" in cols else ("no request_type column (looked for "
                                                    + ", ".join(ALIASES["approvals"]["request_type"]) + ")")
    res = {"requests": len(rows), "decided": len(allh), "open": opened, "all": stats(allh, 0.9), "by_level": levels,
           "quarter_end": {k: stats(v, 0.9) for k, v in qend.items()},
           "over_sla": sorted(over, key=lambda x: -x["business_hours"]), "not_assessed": na,
           "business_hours": list(hours), "clock": "from the requested time (a complete request) to the decision; "
           "Monday to Friday, public holidays not known" + ("; time waiting on the rep taken out" if pause_cols else ""),
           "definition": "Deal desk turnaround: " + TURNAROUND_DEFINITION,
           "by_request_type": ({"not_assessed": type_why} if type_why else
                               {t: stats(v, 0.9) for t, v in sorted(by_type.items())}),
           "waiting_on_rep": ({"requests_paused": paused_n, "business_hours_taken_out": round(paused_h, 2)}
                              if pause_cols else
                              {"not_assessed": "no waiting-on-rep column (waiting_on_rep_at and rep_replied_at, or "
                                               "waiting_on_rep_hours), so the clock runs while the desk waits on the "
                                               "rep; only an open request whose status says so is paused"}),
           "sla_definition": "SLA compliance: " + SLA_DEFINITION,
           "as_of": as_of.isoformat() if isinstance(as_of, dt.date) else None,
           "as_of_source": ("--as-of" if as_of_given else
                            "inferred: the latest close or invoice date in the files (pass --as-of with the export "
                            "date, or open requests are judged at that date)") if isinstance(as_of, dt.date) else None,
           "sla_compliance": {"k": k_all, **m.rate_ci(k_all, n_all, policy)},
           "open_past_due": sorted(late_open, key=lambda x: (x["due_at"], x["request_id"])),
           "pending": sum(pending.values())}
    return res, out


def turnaround_report(t):
    L = ["", "## Deal desk turnaround", ""]
    a = t["all"]
    L.append(f"- {t['definition']}.")
    tail = ""
    if t["open"]:
        tail = (f" ({len(t['open_past_due'])} past their service level as of {t['as_of']}"
                + ("" if t["as_of_source"] == "--as-of" else f", {t['as_of_source']}")
                + f", {t['pending']} pending)" if t.get("as_of") else " (no as-of date, so not judged)")
    L.append(f"- {t['decided']} decided requests: median {a['median']} business hours, 90th percentile {a['p90']} "
             f"({t['clock']}, {t['business_hours'][0]}:00-{t['business_hours'][1]}:00); {t['open']} still open{tail}.")
    for lv, v in t["by_level"].items():
        if v["sla_hours"] is None:
            sl = "; no service level set for this level"
        else:
            due = v["within_rate"]["n"]
            sl = (f"; service level {v['sla_hours']} h, {v['within_sla']} of {due} within"
                  + (f" ({v['open_past_due']} open past due)" if v["open_past_due"] else ""))
        sl += f"; {v['pending']} pending" if v["pending"] else ""
        speed = (f"median {v['median']} h, 90th percentile {v['p90']} h (n={v['n']})" if v["n"]
                 else "no decided requests")
        L.append(f"  - {lv}: {speed}{sl}")
    c = t["sla_compliance"]
    if c["n"]:
        L.append(f"- {t['sla_definition']}: {c['k']} of {c['n']} ({c['k'] / c['n']:.0%}), 95% interval "
                 f"{c['ci_low'] * 100:.0f}-{c['ci_high'] * 100:.0f}%" + (" (small sample)" if c["small_sample"] else "")
                 + ".")
    bt = t["by_request_type"]
    if "not_assessed" in bt:
        L.append(f"- By request type: not assessed: {bt['not_assessed']}.")
    else:
        L.append("- By request type: " + "; ".join(f"{k}: median {v['median']} h, 90th percentile {v['p90']} h (n={v['n']})"
                                                   for k, v in bt.items()) + ".")
    w = t["waiting_on_rep"]
    if "not_assessed" in w:
        L.append(f"- Waiting on the rep: not assessed: {w['not_assessed']}.")
    else:
        L.append(f"- Waiting on the rep: {w['requests_paused']} decided requests paused, {w['business_hours_taken_out']} "
                 "business hours taken off the clock.")
    q = t["quarter_end"]
    L.append(f"- Last two weeks of the quarter: median {q['last_two_weeks']['median']} h (n={q['last_two_weeks']['n']}); "
             f"rest of the quarter: median {q['rest']['median']} h (n={q['rest']['n']}).")
    if t["over_sla"]:
        L.append("- Decided over the service level: " + ", ".join(
            f"{x['request_id']} ({x['level']}, {x['business_hours']} h vs {x['sla_hours']})" for x in t["over_sla"][:10]) + ".")
    if t["open_past_due"]:
        L.append("- Open past the service level (misses): " + ", ".join(
            f"{x['request_id']} ({x['level']}, due {x['due_at'] or 'unknown'})" for x in t["open_past_due"][:10]) + ".")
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
    full = [d for d in won if d["discount"] >= m.FULL_DISCOUNT]
    groups = defaultdict(lambda: defaultdict(list))
    for d in won:
        if d["discount"] >= m.FULL_DISCOUNT or not d.get("list_total"):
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
            v = m.weighted_cut(ds, cur)     # the same figure as the report's weighted cuts by segment and week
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
        p, rows = procurement(m, a.deal_events, policy, by_id, forced, getattr(a, "deals", None))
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
        t, rows = turnaround(m, a.approval_requests, policy, forced, as_of, bool(getattr(a, "as_of", None)))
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
