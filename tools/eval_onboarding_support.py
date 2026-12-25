"""Eval data and answer keys for revops-onboarding-support (finding code OS).

Called by make_eval_data.py after every other writer, with the finished world. It reads the world (never changes
it) and draws randomness only from its own stream. Deals are each company's won world deals closed in the last
175 days (none in a gap band around the 90-day provisioning window), on the same accounts, amounts, owners and
dates. Provisioning, handoff, onboarding, tickets and the config come from this module's stream.

Every expected value is computed below from references/method.md and SKILL.md over the whole written files, by
this module's own calculator (`compute`), never by the skill's script. Data is kept off the cases the method page
leaves open (see OPEN_CASES); boundaries are planted only where the page states the operator.
"""

import datetime as dt
import math
import os
import random
import statistics

SKILL = "revops-onboarding-support"
DIR = "onboarding-support"
CODE = "OS"
SCRIPT = "skills/revops-onboarding-support/scripts/onboarding_support.py"

# method.md "Config file" defaults (only the keys this module's calculator uses)
DEFAULTS = {
    "business_hours": ["09:00", "17:00"], "weekend": [5, 6], "holidays": [],
    "window_days": 90, "cohort_days": 180, "wwp_window_days": 90,
    "provision_sla_business_days": {"standard": 0, "custom": 10},
    "kickoff_target_days": 14,
    "first_value_target_days": {"default": 30},
    "onboarding_target_days": {"default": 45},
    "support_targets": {"Enterprise": 8, "Premium": 24, "Standard": 48, "Self-serve": 72},
    "support_clock": "weekdays",
    "sla_goal": 0.95, "escalate_after_hours": 1, "ai_reply_counts_as_first_response": False,
    "ticket_share_ratio": 1.5, "ticket_share_min": 0.2, "unlinked_ticket_max": 0.05, "min_tickets_for_rate": 20,
    "excluded_ticket_values": ["spam", "duplicate", "merged", "test"],
    "csm_before_close_tiers": ["Enterprise"], "csat_satisfied_min": 4,
}

# the handoff template's fields (SKILL.md Inputs, method.md "Conditional fields")
PART_A = ["legal_entity", "order_form", "products", "contract_dates", "term", "billing_terms", "usage_terms",
          "renewal_terms", "non_standard_approval", "billing_contact", "provisioning_parameters"]
PART_B = ["why_bought", "success_criteria", "use_cases", "stakeholders", "promises", "technical_environment", "risks",
          "services_scope", "expansion_paths"]
PLACEHOLDERS = {"tbd", "tba", "todo", "?", "-", "see notes", "see email", "pending"}   # method.md, handoff row
USAGE_MODELS = {"usage", "hybrid", "credits", "pay-as-you-go"}
TECH_TYPES = {"api", "data", "platform", "integration"}
COMPLETE = {"complete", "completed", "done", "provisioned"}

# severities as the skill's example output gives them (fixed words); top_tier_not_faster is not in the example and
# its word is from the script's finding call, as is sla_below_goal's "medium" below the top tier
SEVERITY = {"won_without_provisioning": "high", "first_value_overdue": "high", "no_handoff_record": "high",
            "sla_breach": "high", "provisioned_late": "medium", "kickoff_before_access": "medium",
            "metering_not_confirmed": "medium", "onboarding_past_target": "medium", "no_success_criteria": "medium",
            "exit_without_first_value": "medium", "handoff_incomplete": "medium",
            "ticket_share_over_revenue": "medium", "tickets_without_account": "medium", "top_tier_not_faster": "medium",
            "csm_not_before_close": "low", "kickoff_late": "low", "first_value_is_go_live": "check"}

DEAL_COLS = ["deal_id", "account", "close_date", "start_date", "product", "product_type", "custom", "tier", "arr",
             "currency", "motion", "pricing_model", "deal_type", "status", "owner"]
PROV_COLS = ["deal_id", "account", "provisioned_at", "method", "status", "metering_live_at"]
ONB_COLS = ["deal_id", "account", "kickoff_at", "success_plan_at", "baseline", "success_measure",
            "success_target_date", "first_value_at", "first_value_event", "live_at", "exit_at"]
MILESTONE_COLS = ["deal_id", "account", "milestone", "date", "baseline", "success_measure", "success_target_date",
                  "first_value_event"]
HANDOFF_COLS = ["deal_id", "handoff_at", "csm_assigned_at", "non_standard_terms"] + PART_A + PART_B
TICKET_COLS = ["ticket_id", "account", "tier", "created_at", "first_response_at", "first_response_by",
               "first_human_response_at", "resolved_at", "channel", "ai_involved", "ai_resolved", "status", "type",
               "requester_type", "csat"]
ACCOUNT_COLS = ["account", "tier", "arr", "currency", "active"]

# where method.md leaves a case open: the data stays away from it (reported back to the lead)
OPEN_CASES = [
    "won-without-provisioning window edge (day 90): no deal closes 87-93 days before the as-of date",
    "cohort edge (day 180): every deal closes within 175 days",
    "kickoff exactly 14 days after the start: not planted (late kickoffs are 15+ days, clean ones 13 or less)",
    "a reply exactly at the due time, and due times on a clock boundary (00:00 weekdays, 17:00 business): avoided",
    "compliance exactly 95%, unlinked share exactly 5%, ticket share exactly 1.5x or 20%: kept 1+ point away",
    "onboarding of a deal with no completed provisioning record: those deals start within 12 days of the as-of date "
    "(no kickoff or first-value target has passed) or are expansions; their onboarding columns are not compared",
    "unanswered tickets: hours late not compared; pending tickets fall due after the as-of date",
    "no handoff record on an Enterprise deal (CSM column undefined): no-record plants are on other tiers",
]


# ---------------------------------------------------------------------------------------------
# Calculator: method.md, over the rows as written (strings)
# ---------------------------------------------------------------------------------------------

def d_(s):
    s = (s or "").strip()
    return dt.date.fromisoformat(s[:10]) if s else None


def t_(s):
    s = (s or "").strip()
    return dt.datetime.strptime(s[:16], "%Y-%m-%d %H:%M") if s else None


def blank(v):
    v = (v or "").strip()
    return not v or v.lower() in PLACEHOLDERS


def yes(v):
    return (v or "").strip().lower() in ("yes", "y", "true", "1")


def median(xs):
    return statistics.median(xs) if xs else None


def p90(xs):
    """Nearest rank (method.md, time to provision)."""
    if not xs:
        return None
    s = sorted(xs)
    return s[max(0, math.ceil(0.9 * len(s)) - 1)]


def r1(x):
    return None if x is None else round(x + 1e-9, 1)


class Cal:
    def __init__(self, cfg):
        self.cfg = cfg
        self.hol = set(cfg["holidays"])
        h0, h1 = cfg["business_hours"]
        self.bh = (dt.time.fromisoformat(h0), dt.time.fromisoformat(h1))

    def bday(self, d):
        return d.weekday() not in self.cfg["weekend"] and d.isoformat() not in self.hol

    def roll(self, d):
        while not self.bday(d):
            d += dt.timedelta(days=1)
        return d

    def add_bdays(self, d, n):
        while n > 0:
            d += dt.timedelta(days=1)
            if self.bday(d):
                n -= 1
        return d

    def bdays_between(self, a, b):
        """Business days d with a < d <= b."""
        n, d = 0, a
        while d < b:
            d += dt.timedelta(days=1)
            n += self.bday(d)
        return n

    def spans(self, day, clock):
        mid = dt.datetime.combine(day, dt.time(0))
        if clock == "calendar":
            return [(mid, mid + dt.timedelta(days=1))]
        if not self.bday(day):
            return []
        if clock == "weekdays":
            return [(mid, mid + dt.timedelta(days=1))]
        return [(dt.datetime.combine(day, self.bh[0]), dt.datetime.combine(day, self.bh[1]))]

    def elapsed(self, t0, t1, clock):
        """Hours counted on the clock between t0 and t1."""
        if t1 <= t0:
            return 0.0
        secs, day = 0.0, t0.date()
        while day <= t1.date():
            for a, b in self.spans(day, clock):
                lo, hi = max(a, t0), min(b, t1)
                if hi > lo:
                    secs += (hi - lo).total_seconds()
            day += dt.timedelta(days=1)
        return secs / 3600

    def add(self, t0, hours, clock):
        left, day, cur = round(hours * 3600), t0.date(), t0
        while True:
            for a, b in self.spans(day, clock):
                s = max(a, cur)
                if s < b:
                    avail = (b - s).total_seconds()
                    if left <= avail:
                        return s + dt.timedelta(seconds=left)
                    left -= avail
            day += dt.timedelta(days=1)
            cur = dt.datetime.combine(day, dt.time(0))

    def on_edge(self, t, clock):
        """A due time on a clock boundary, where 'end of one span' and 'start of the next' differ."""
        if clock == "business":
            return t.time() in self.bh
        return t.time() == dt.time(0)


def target_of(cfg, tier):
    v = cfg["support_targets"].get(tier)
    if v is None:
        return None, None
    if isinstance(v, dict):
        return float(v["hours"]), v.get("clock", cfg["support_clock"])
    return float(v), cfg["support_clock"]


def per_type(table, ptype):
    return table.get(ptype, table["default"])


STRICT = [True]          # the examples check (scratch) turns the data-shape asserts off


def chk(ok, what=""):
    if STRICT[0] and not ok:
        raise AssertionError(what)


def compute(deals, prov, onb, handoff, tickets, accounts, cfg, as_of):
    """Expected answers per method.md. Rows are dicts of strings, as written."""
    cal = Cal(cfg)
    F = []                      # (code, subject, severity)

    def find(code, subject):
        F.append({"code": code, "subject": subject, "severity": SEVERITY[code]})

    won = [d for d in deals if d["status"].strip().lower() in ("closed won", "won", "signed", "booked", "")]
    prov_by = {}
    for r in prov:
        prov_by.setdefault(r["deal_id"], r)
    onb_by = {r["deal_id"]: r for r in onb}
    ho_by = {}
    for r in handoff:
        ho_by.setdefault(r["deal_id"], r)

    # ---- provisioning
    P, info = [], {}
    wwp, den = [], 0
    for d in sorted(won, key=lambda x: (d_(x["close_date"]), x["deal_id"])):
        close, start = d_(d["close_date"]), d_(d["start_date"]) or d_(d["close_date"])
        sref_raw = max(close, start)
        row = {"deal_id": d["deal_id"], "start_ref": "?", "due_date": "?", "time_to_provision_bdays": "?",
               "status": ""}
        selfserve = d["motion"].strip().lower() in ("self-serve", "plg", "online", "checkout", "in app")
        info[d["deal_id"]] = {"selfserve": selfserve, "prov": None}
        if selfserve:
            row["status"] = "excluded: self-serve (the product provisions it)"
            P.append(row)
            continue
        custom = yes(d["custom"])
        sla = cfg["provision_sla_business_days"]["custom" if custom else "standard"]
        sref = cal.roll(sref_raw)
        due = cal.add_bdays(sref, sla)
        row.update(start_ref=sref_raw.isoformat(), due_date=due.isoformat())
        r = prov_by.get(d["deal_id"])
        when = d_(r["provisioned_at"]) if r else None
        done = r is not None and when is not None and r["status"].strip().lower() in COMPLETE
        in_window = (as_of - close).days <= cfg["wwp_window_days"]
        if done:
            info[d["deal_id"]]["prov"] = when
            ttp = 0 if when <= sref else cal.bdays_between(sref, when)
            row["time_to_provision_bdays"] = ttp
            if ttp > sla:
                row["status"] = "Provisioned late"
                find("provisioned_late", d["deal_id"])
            else:
                row["status"] = "provisioned"
            if in_window and as_of > due:
                den += 1
            if d["pricing_model"].strip().lower() in USAGE_MODELS:
                m = d_(r["metering_live_at"])
                if m is None or m > max(sref, when):
                    find("metering_not_confirmed", d["deal_id"])
        else:
            row["time_to_provision_bdays"] = ""
            if as_of <= due:
                row["status"] = "within service level"
            elif in_window:
                row["status"] = "Won without provisioning"
                wwp.append(d["deal_id"])
                den += 1
                find("won_without_provisioning", d["deal_id"])
            else:
                chk(False, "unprovisioned deal before the window: " + d["deal_id"])
                row["status"] = "not provisioned (won before the 90-day window)"
        P.append(row)

    # ---- onboarding: new customers, sales-assisted, start in the cohort
    O = []
    for d in sorted(won, key=lambda x: (d_(x["start_date"]), x["deal_id"])):
        if info[d["deal_id"]]["selfserve"] or d["deal_type"].strip().lower() != "new":
            continue
        start = d_(d["start_date"])
        chk((as_of - start).days < cfg["cohort_days"] - 4)
        pt = d["product_type"].strip().lower()
        fvt, odt = per_type(cfg["first_value_target_days"], pt), per_type(cfg["onboarding_target_days"], pt)
        o = onb_by.get(d["deal_id"], {})
        pv = info[d["deal_id"]]["prov"]
        row = {"deal_id": d["deal_id"], "onboarding_start": "?", "days_to_kickoff": "?", "success_plan": "?",
               "time_to_value_days": "?", "first_value_target_days": fvt, "onboarding_days": "?",
               "onboarding_target_days": odt, "status": "?"}
        kick = d_(o.get("kickoff_at"))
        if pv is None:
            # no completed provisioning: kept within 12 days of the as-of date, nothing due yet (OPEN_CASES)
            chk((as_of - start).days <= 12 and kick is None and not o.get("first_value_at"), d["deal_id"])
            O.append(row)
            continue
        ostart = max(start, pv)
        row["onboarding_start"] = ostart.isoformat()
        if kick:
            dk = (kick - start).days
            chk(dk != cfg["kickoff_target_days"], d["deal_id"])
            row["days_to_kickoff"] = dk
            if dk > cfg["kickoff_target_days"]:
                find("kickoff_late", d["deal_id"])
            if kick < pv:
                find("kickoff_before_access", d["deal_id"])
        else:
            row["days_to_kickoff"] = ""
            chk((as_of - start).days < cfg["kickoff_target_days"], d["deal_id"])
        if kick or o.get("success_plan_at"):
            miss = [n for n, k in (("success plan", "success_plan_at"), ("baseline", "baseline"),
                                   ("success measure", "success_measure"), ("target date", "success_target_date"))
                    if blank(o.get(k))]
            row["success_plan"] = "complete" if not miss else "missing " + ", ".join(miss)
            if miss:
                find("no_success_criteria", d["deal_id"])
        fv, ex, live = d_(o.get("first_value_at")), d_(o.get("exit_at")), d_(o.get("live_at"))
        if fv:
            chk(fv >= ostart)
            row["time_to_value_days"] = (fv - ostart).days
            ev = (o.get("first_value_event") or "").strip().lower()
            if live and fv == live and (not ev or "go-live" in ev or "go live" in ev or "set-up" in ev
                                        or "setup" in ev):
                find("first_value_is_go_live", d["deal_id"])
        else:
            row["time_to_value_days"] = ""
            if ostart + dt.timedelta(days=fvt) < as_of:
                find("first_value_overdue", d["deal_id"])
        if ex:
            row["onboarding_days"] = (ex - ostart).days
            row["status"] = "complete"
            if not fv:
                find("exit_without_first_value", d["deal_id"])
        else:
            row["onboarding_days"] = ""
            row["status"] = "open"
            if (as_of - ostart).days > odt:
                find("onboarding_past_target", d["deal_id"])
        O.append(row)

    # ---- handoff: sales-assisted new and expansion deals in the cohort
    H = []
    for d in sorted(won, key=lambda x: (d_(x["close_date"]), x["deal_id"])):
        if info[d["deal_id"]]["selfserve"] or d["deal_type"].strip().lower() not in ("new", "expansion"):
            continue
        tier = d["tier"]
        csm_tier = tier in cfg["csm_before_close_tiers"]
        h = ho_by.get(d["deal_id"])
        if h is None:
            chk(not csm_tier)
            H.append({"deal_id": d["deal_id"], "required": "?", "filled": 0, "completeness": 0,
                      "missing": "no handoff record", "csm_before_close": ""})
            find("no_handoff_record", d["deal_id"])
            continue
        req = [f for f in PART_A
               if not (f == "usage_terms" and d["pricing_model"].strip().lower() not in USAGE_MODELS)
               and not (f == "non_standard_approval" and not yes(h["non_standard_terms"]))]
        if d["deal_type"].strip().lower() == "new":
            req += [f for f in PART_B
                    if not (f == "technical_environment" and d["product_type"].strip().lower() not in TECH_TYPES)]
        miss = [f for f in req if blank(h.get(f))]
        csm = ""
        if csm_tier:
            ca = d_(h["csm_assigned_at"])
            csm = "yes" if ca and ca <= d_(d["close_date"]) else "no"
            if csm == "no":
                find("csm_not_before_close", d["deal_id"])
        H.append({"deal_id": d["deal_id"], "required": len(req), "filled": len(req) - len(miss),
                  "completeness": round((len(req) - len(miss)) / len(req), 4), "missing": ", ".join(miss),
                  "csm_before_close": csm})
        if miss:
            find("handoff_incomplete", d["deal_id"])
    hstat = {"deals": len(H), "complete": sum(1 for r in H if r["missing"] == ""),
             "no_record": sum(1 for r in H if r["missing"] == "no handoff record")}

    # ---- support
    acc = {a["account"]: a for a in accounts if yes(a["active"])}
    order = list(cfg["support_targets"])
    w0 = as_of - dt.timedelta(days=cfg["window_days"] - 1)
    drop = {x.lower() for x in cfg["excluded_ticket_values"]}
    seen, T = set(), []
    for t in tickets:
        if t["ticket_id"] in seen:
            continue
        seen.add(t["ticket_id"])
        if t["status"].strip().lower() in drop or t["type"].strip().lower() in drop:
            continue
        if t["requester_type"].strip().lower() == "staff":
            continue
        c = t_(t["created_at"])
        if not (w0 <= c.date() <= as_of):
            continue
        T.append(t)
    tiers = {k: {"tickets": 0, "frt": [], "due": 0, "within": 0, "breaches": 0} for k in order}
    unlinked, B = 0, []
    for t in T:
        c = t_(t["created_at"])
        if t["account"] in acc:
            tier = acc[t["account"]]["tier"]
            tiers[tier]["tickets"] += 1
        else:
            unlinked += 1
            tier = t["tier"].strip()
            chk(not tier, t["ticket_id"])     # unlinked tickets carry no tier of their own (kept simple)
            if tier not in tiers:
                continue
        hours, clock = target_of(cfg, tier)
        due = cal.add(c, hours, clock)
        chk(not cal.on_edge(due, clock), t["ticket_id"])
        by = t["first_response_by"].strip().lower()
        reply = t_(t["first_human_response_at"]) or (t_(t["first_response_at"]) if by in ("human", "") else None)
        s = tiers[tier]
        chk(w0 <= due.date(), t["ticket_id"])
        if reply:
            frt = cal.elapsed(c, reply, clock)
            s["frt"].append(frt)
            if due.date() > as_of:          # answered, but its due time is after the window: not due yet
                chk(False, t["ticket_id"])
                continue
            chk(due.date() < as_of)
            chk(abs(frt - hours) > 1e-6, t["ticket_id"])
            s["due"] += 1
            if frt <= hours:
                s["within"] += 1
                continue
            late = frt - hours
        else:
            if yes(t["ai_resolved"]):
                continue
            res = t_(t["resolved_at"])
            if res and res <= due:
                continue
            if due.date() > as_of:          # pending: falls due after the as-of date
                continue
            chk((as_of - due.date()).days >= 2, t["ticket_id"])
            s["due"] += 1
            late = None
        s["breaches"] += 1
        esc = late is None or late >= cfg["escalate_after_hours"] - 1e-9
        B.append({"ticket_id": t["ticket_id"], "tier": tier, "due_at": due.strftime("%Y-%m-%d %H:%M"),
                  "first_human_reply_at": reply.strftime("%Y-%m-%d %H:%M") if reply else "none yet",
                  "hours_late": r1(late) if late is not None else "?", "clock": clock,
                  "auto_reply_first": "yes" if by == "auto" else ("?" if by == "ai" else ""),
                  "escalate": "yes" if esc else "", "_created": c})
        if tier == order[0] and esc:
            find("sla_breach", t["ticket_id"])
    B.sort(key=lambda b: b["_created"])
    total_arr = sum(float(a["arr"]) for a in acc.values())
    linked = sum(s["tickets"] for s in tiers.values())
    TR = []
    for k in order:
        s = tiers[k]
        n_acc = sum(1 for a in acc.values() if a["tier"] == k)
        arr = sum(float(a["arr"]) for a in acc.values() if a["tier"] == k)
        if not n_acc and not s["tickets"]:
            continue
        hours, clock = target_of(cfg, k)
        comp = s["within"] / s["due"] if s["due"] else None
        row = {"tier": k, "active_accounts": n_acc, "client_share": round(n_acc / len(acc), 4), "arr": arr,
               "revenue_share": round(arr / total_arr, 4), "tickets": s["tickets"],
               "ticket_share": round(s["tickets"] / linked, 4),
               "tickets_per_account": round(s["tickets"] / n_acc, 4),
               "tickets_per_10k_arr": round(s["tickets"] / (arr / 10000), 4), "target_hours": hours, "clock": clock,
               "frt_median_h": r1(median(s["frt"])), "frt_p90_h": r1(p90(s["frt"])), "due": s["due"],
               "within": s["within"], "sla_compliance": round(comp, 4) if comp is not None else "",
               "breaches": s["breaches"], "_frt_median": median(s["frt"]), "_comp": comp,
               "_ts": s["tickets"] / linked, "_rs": arr / total_arr}
        TR.append(row)
        if s["due"] >= cfg["min_tickets_for_rate"] and comp < cfg["sla_goal"]:
            F.append({"code": "sla_below_goal", "subject": k, "severity": "high" if k == order[0] else "medium"})
        if row["_ts"] >= cfg["ticket_share_ratio"] * row["_rs"] and row["_ts"] >= cfg["ticket_share_min"]:
            find("ticket_share_over_revenue", k)
    top, last = TR[0], TR[-1]
    if top["_frt_median"] is not None and last["_frt_median"] is not None and top["_frt_median"] >= last["_frt_median"]:
        find("top_tier_not_faster", top["tier"])
    if unlinked / len(T) > cfg["unlinked_ticket_max"]:
        find("tickets_without_account", "all tickets")
    ai_res = sum(1 for t in T if yes(t["ai_resolved"]))
    ai_inv = sum(1 for t in T if yes(t["ai_involved"]))
    scored = [int(t["csat"]) for t in T if (t["csat"] or "").strip()]
    sup = {"tickets_in_window": len(T), "unlinked": unlinked, "unlinked_share": unlinked / len(T),
           "due_in_window": sum(s["due"] for s in tiers.values()),
           "conversations": len(T), "ai_resolved": ai_res, "ai_involved": ai_inv,
           "automation_rate": ai_res / len(T), "involvement_rate": ai_inv / len(T),
           "resolution_rate": ai_res / ai_inv if ai_inv else None,
           "csat_responses": len(scored),
           "csat": sum(1 for x in scored if x >= cfg["csat_satisfied_min"]) / len(scored) if scored else None}
    return {"prov": P, "wwp": sorted(wwp), "wwp_den": den, "onb": O, "handoff": H, "hstat": hstat,
            "tiers": TR, "breaches": B, "support": sup, "findings": F}


def margins(res, cfg):
    """Keep every rate a point or more away from its threshold, so a one-ticket misreading can't flip a finding."""
    for r in res["tiers"]:
        if r["due"] >= cfg["min_tickets_for_rate"]:
            assert abs(r["_comp"] - cfg["sla_goal"]) >= 0.01, ("compliance near goal", r["tier"], r["_comp"])
        assert abs(r["_ts"] - cfg["ticket_share_ratio"] * r["_rs"]) >= 0.01 or r["_ts"] < cfg["ticket_share_min"] - 0.01, \
            ("ticket share near ratio", r["tier"])
        assert abs(r["_ts"] - cfg["ticket_share_min"]) >= 0.01 or r["_ts"] < cfg["ticket_share_ratio"] * r["_rs"] - 0.01, \
            ("ticket share near 20%", r["tier"])
    tr = res["tiers"]
    assert abs(tr[0]["_frt_median"] - tr[-1]["_frt_median"]) >= 0.2, "top tier median near the last tier's"
    assert abs(res["support"]["unlinked_share"] - cfg["unlinked_ticket_max"]) >= 0.005, "unlinked share near 5%"


# ---------------------------------------------------------------------------------------------
# Company plans: what each company's onboarding and support data looks like
# ---------------------------------------------------------------------------------------------

PLANS = {
    "quillmesh": {
        "tiers": {"Enterprise": 8, "Mid-market": 24, "SMB": 72}, "clock": "weekdays", "holidays": ["2026-11-26"],
        "fv": {"default": 30, "api": 45}, "od": {"default": 45, "api": 60},
        "types": {"Event volume (million events)": "api", "Team seat": "seat"}, "custom": [],
        "selfserve": True, "flood": "SMB", "n_tickets": 620, "unlinked": 0.08, "unknown_accounts": 0,
        "csat_good": 0.82, "ai_share": 0.22, "breach_tier": None, "milestones": False,
        "plants": ["wwp_std", "wwp_failed", "within_weekend", "late_std", "metering_blank", "metering_late",
                   "fv_overdue", "fv_boundary", "golive", "golive_decoy", "success_tbd", "usage_terms_blank",
                   "no_record", "csm_late", "csm_boundary", "expansion_decoy", "none_decoy"],
        "tickets": ["e_late3", "e_late1", "e_late04", "e_auto", "e_ai", "e_open", "spam", "ai_resolved",
                    "closed_noreply", "tier_column", "pending", "mid_late3"],
    },
    "tallowfin": {
        "tiers": {"Enterprise": {"hours": 4, "clock": "calendar"}, "Mid-market": 24}, "clock": "weekdays",
        "holidays": ["2026-11-26", "2026-12-25"],
        "fv": {"default": 30, "workflow": 40}, "od": {"default": 45, "workflow": 60},
        "types": {"Treasury platform": "workflow", "Cash forecasting module": "workflow", "Bank connectivity": "integration"},
        "custom": ["Implementation"], "selfserve": False, "flood": None, "n_tickets": 460, "unlinked": 0.02,
        "unknown_accounts": 0, "csat_good": 0.86, "ai_share": 0.12, "breach_tier": "Mid-market", "breach_p": 0.09,
        "milestones": False,
        "plants": ["wwp_failed", "within_weekend", "custom_due_today", "custom_overdue1", "late_custom",
                   "custom_on_time10", "past_target_boundary", "past_target", "exit_no_fv", "kickoff_late",
                   "ns_approval", "csm_late", "csm_late2", "csm_boundary", "none_decoy"],
        "tickets": ["e_late3", "e_late1", "e_late04", "e_auto", "e_open", "staff", "duplicate_id",
                    "dup_charge", "pending", "mid_late3"],
    },
    "corvaneth": {
        "tiers": {"Enterprise": 8, "Mid-market": 16}, "clock": "business", "holidays": ["2026-11-26"],
        "fv": {"default": 45, "data": 60}, "od": {"default": 75, "data": 90},
        "types": {"Trial data platform": "data", "Site licence": "data"},
        "custom": ["Validation services", "Data migration"], "selfserve": False, "flood": None, "n_tickets": 360,
        "unlinked": 0.015, "unknown_accounts": 3, "csat_good": 0.84, "ai_share": 0.06, "breach_tier": None,
        "milestones": True,
        "plants": ["custom_due_today", "custom_overdue1", "late_custom", "custom_on_time10", "fv_overdue",
                   "success_blank_measure", "golive", "golive_decoy", "kickoff_late", "no_record", "csm_late",
                   "csm_boundary", "expansion_decoy", "kickoff_on_access"],
        "tickets": ["e_late3", "e_late1", "e_late04", "e_auto", "e_ai", "e_open", "staff", "dup_charge",
                    "closed_noreply", "tier_column", "pending", "mid_late3"],
    },
    "brackenfold": {
        "tiers": {"Enterprise": 8, "Mid-market": 24}, "clock": "weekdays", "holidays": [],
        "fv": {"default": 30, "integration": 50}, "od": {"default": 45, "integration": 75},
        "types": {"Optimised shipments (thousand)": "integration", "Carrier network add-on": "integration"},
        "custom": [], "selfserve": False, "flood": None, "n_tickets": 520, "unlinked": 0.03, "unknown_accounts": 0,
        "csat_good": 0.62, "ai_share": 0.30, "breach_tier": "Mid-market", "breach_p": 0.08, "milestones": False,
        "plants": ["wwp_std", "wwp_failed", "late_std", "metering_blank", "metering_late", "fv_overdue",
                   "kickoff_late", "usage_terms_blank", "two_missing", "csm_late", "csm_boundary", "expansion_decoy",
                   "none_decoy", "exit_no_fv"],
        "tickets": ["e_late3", "e_late1", "e_late04", "e_ai", "e_open", "spam", "ai_resolved", "ai_open",
                    "pending", "mid_late3"],
    },
    "pebbleward": {
        "tiers": {"Mid-market": 12, "SMB": 48}, "clock": "weekdays", "holidays": ["2026-11-26"],
        "fv": {"default": 21}, "od": {"default": 35},
        "types": {"Core seat": "seat", "Payroll sync add-on": "seat"}, "custom": [],
        "selfserve": True, "flood": "SMB", "n_tickets": 600, "unlinked": 0.012, "unknown_accounts": 4,
        "csat_good": 0.58, "ai_share": 0.35, "breach_tier": None, "milestones": False,
        "plants": ["wwp_std", "within_weekend", "fv_boundary", "fv_overdue", "past_target_boundary", "past_target",
                   "success_tbd", "golive_decoy", "golive", "two_missing", "no_record", "none_decoy"],
        "tickets": ["e_late3", "e_late1", "e_late04", "e_auto", "e_open", "spam", "ai_resolved", "closed_noreply",
                    "dup_charge", "pending"],
    },
    "sorrelhaze": {
        "tiers": {"Enterprise": 8, "Mid-market": 24, "SMB": 48}, "clock": "weekdays", "holidays": ["2026-11-26"],
        "fv": {"default": 30, "platform": 45}, "od": {"default": 60, "platform": 75},
        "types": {"Platform subscription": "platform", "Data engineering sprint": "platform",
                  "Managed pipelines": "platform"},
        "custom": ["Data engineering sprint"], "selfserve": False, "flood": None, "n_tickets": None,
        "fixed": {"Enterprise": 9, "Mid-market": 20, "SMB": 12}, "fixed_breaches": {"Mid-market": 2, "SMB": 3},
        "unlinked": 0.0, "unknown_accounts": 0, "csat_good": 0.9, "ai_share": 0.0, "breach_tier": None,
        "milestones": False, "slow_top": True,
        "plants": ["custom_overdue1", "late_custom", "custom_on_time10", "wwp_std", "fv_overdue", "exit_no_fv",
                   "no_record", "csm_boundary", "success_tbd"],
        "tickets": ["e_late3", "e_late1", "e_late04", "e_auto", "e_open", "spam"],
    },
}

WHY = ["manual close takes four people a week", "cash position known only weekly", "audit findings on access",
       "reporting rebuilt by hand each quarter", "two tools to be replaced by one"]
CRITERIA = ["month-end close in two days by next quarter", "daily cash view for every entity by go-live plus 60 days",
            "audit finding closed by year end", "board pack built in one day"]
EVENTS = ["first report shared with the team", "20% of seats active weekly", "first live data used in a review",
          "first forecast signed off", "first alert acted on"]


def iso(d):
    return d.isoformat() if d else ""


def tstr(t):
    return t.strftime("%Y-%m-%d %H:%M") if t else ""


# ---------------------------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------------------------

def build(world, mk, rng, plan):
    spec, as_of = world["spec"], mk.AS_OF
    cur = spec["currency"]
    cfg = dict(DEFAULTS)
    cfg.update({"holidays": plan["holidays"], "support_targets": plan["tiers"], "support_clock": plan["clock"],
                "first_value_target_days": plan["fv"], "onboarding_target_days": plan["od"]})
    cal = Cal(cfg)
    tier_names = list(plan["tiers"])

    def tier_of(seg):
        if seg in plan["tiers"]:
            return seg
        return tier_names[-1]

    # ---- deals: won world deals, last 175 days, none 87-93 days back
    first_win = {}
    for o in sorted(world["opps"], key=lambda o: (o["closed"] or as_of, o["id"])):
        if o["status"] == "won":
            first_win.setdefault(o["account"], o["id"])
    picked = [o for o in world["opps"] if o["status"] == "won" and o["closed"]
              and 1 <= (as_of - o["closed"]).days <= 175 and not 87 <= (as_of - o["closed"]).days <= 93]
    picked.sort(key=lambda o: (o["closed"], o["id"]))
    smb_amounts = sorted(o["amount"] for o in picked if tier_of(o["segment"]) == tier_names[-1])
    ss_cut = smb_amounts[len(smb_amounts) // 2] if smb_amounts else 0
    deals = []
    for o in picked:
        acc = world["acc_by_id"][o["account"]]
        names = [ln[0] for ln in o.get("lines") or []]
        main = next((n for n in names if n in plan["types"]), next(iter(plan["types"])))
        kinds = {p[0]: p[3] for p in spec["products"]}
        has_usage = any(kinds.get(n) == "usage" for n in names)
        has_rec = any(kinds.get(n) == "recurring" for n in names)
        pricing = ("hybrid" if has_rec else "usage") if has_usage else "subscription"
        tier = tier_of(o["segment"])
        ss = plan["selfserve"] and tier == tier_names[-1] and o["amount"] < ss_cut
        deals.append({
            "deal_id": o["id"], "account": acc["name"], "close_date": iso(o["closed"]), "start_date": iso(o["closed"]),
            "product": main.split(" (")[0], "product_type": plan["types"][main],
            "custom": "yes" if any(n in plan["custom"] for n in names) else "", "tier": tier,
            "arr": str(int(round(o["amount"]))), "currency": cur, "motion": "self-serve" if ss else "sales-assisted",
            "pricing_model": "subscription" if ss else pricing,
            "deal_type": "new" if first_win[o["account"]] == o["id"] else "expansion",
            "status": "Closed Won", "owner": "" if ss else mk.rep_name(world, o["owner"])})
    by_id = {d["deal_id"]: d for d in deals}

    # ---- clean provisioning, onboarding and handoff per deal; plants then overwrite their own deals
    prov, onb, ho = {}, {}, {}

    def clean(d):
        close, start = d_(d["close_date"]), d_(d["start_date"])
        sref = cal.roll(max(close, start))
        ss = d["motion"] == "self-serve"
        if yes(d["custom"]):
            when, method = cal.add_bdays(sref, rng.randint(2, 6)), "manual"
        else:
            when, method = sref, "automatic"
        if when > as_of - dt.timedelta(days=1):
            when = None
        prov[d["deal_id"]] = (None if ss else pending(d)) if when is None else {
            "deal_id": d["deal_id"], "account": d["account"], "provisioned_at": iso(when), "method": method,
            "status": "complete",
            "metering_live_at": iso(when) if d["pricing_model"] in USAGE_MODELS or ss else ""}
        if ss:
            return
        if d["deal_type"] == "new" and when is not None:
            onb[d["deal_id"]] = clean_onb(d, start, when)
        ho[d["deal_id"]] = clean_handoff(d)

    def clean_onb(d, start, when, kick=None):
        """A clean onboarding row; kick forces the kickoff date (late provisioning, plants)."""
        ostart = max(start, when)
        pt = d["product_type"]
        fvt, odt = per_type(cfg["first_value_target_days"], pt), per_type(cfg["onboarding_target_days"], pt)
        age = (as_of - ostart).days
        row = {k: "" for k in ONB_COLS}
        row.update(deal_id=d["deal_id"], account=d["account"])
        if kick is None:
            lo = max(1, (when - start).days)
            assert lo <= 13, d["deal_id"]
            kick = start + dt.timedelta(days=rng.randint(lo, 13))
            if kick >= as_of:
                assert (as_of - start).days <= 13, d["deal_id"]
                return row
        row.update(kickoff_at=iso(kick), success_plan_at=iso(kick), baseline=rng.choice(
            ["2 people x 5 days", "weekly cash view", "40% of licences idle", "close in 9 days"]),
            success_measure=rng.choice(CRITERIA), success_target_date=iso(ostart + dt.timedelta(days=odt + 30)))
        ttv = rng.randint(max(5, (kick - ostart).days + 1), max(fvt - 3, (kick - ostart).days + 1))
        if ostart + dt.timedelta(days=ttv) < as_of:
            fv = ostart + dt.timedelta(days=ttv)
            row.update(first_value_at=iso(fv), first_value_event=rng.choice(EVENTS),
                       live_at=iso(max(ostart, fv - dt.timedelta(days=rng.randint(2, 6)))))
            if row["live_at"] == row["first_value_at"]:
                row["live_at"] = ""
            dur = rng.randint(ttv + 4, max(ttv + 4, odt - 2))
            if ostart + dt.timedelta(days=dur) < as_of:
                row["exit_at"] = iso(ostart + dt.timedelta(days=dur))
        return row

    def clean_handoff(d):
        close = d_(d["close_date"])
        h = {k: "" for k in HANDOFF_COLS}
        h.update(deal_id=d["deal_id"], handoff_at=iso(close), non_standard_terms="no",
                 legal_entity=d["account"] + " Ltd", order_form=f"OF-{d['deal_id']}.pdf (signed)",
                 products=d["product"], contract_dates=f"{d['start_date']} for 12 months", term="12 months",
                 billing_terms=rng.choice(["annual upfront, net 30", "quarterly, net 45", "annual upfront, net 60"]),
                 renewal_terms="auto-renew, 60 days' notice",
                 billing_contact="billing contact at " + d["account"].lower().replace(" ", "") + ".example",
                 provisioning_parameters=rng.choice(["tenant eu-1, 40 seats", "tenant us-2, 120 seats",
                                                     "one workspace, SSO", "two entities, bank feeds"]))
        if d["pricing_model"] in USAGE_MODELS:
            h["usage_terms"] = rng.choice(["committed volume, overage at list", "credits drawn down monthly"])
        if d["tier"] in cfg["csm_before_close_tiers"]:
            h["csm_assigned_at"] = iso(close - dt.timedelta(days=rng.randint(3, 30)))
        elif rng.random() < 0.6:
            h["csm_assigned_at"] = iso(close + dt.timedelta(days=rng.randint(0, 10)))
        if d["deal_type"] == "new":
            h.update(why_bought=rng.choice(WHY), success_criteria=rng.choice(CRITERIA),
                     use_cases=rng.choice(["reporting; approvals", "cash forecasting", "alerting; dashboards"]),
                     stakeholders="economic buyer, champion, admin", promises=rng.choice(["SSO by go-live", "None"]),
                     technical_environment="REST integration; staging tenant" if d["product_type"] in TECH_TYPES
                     else rng.choice(["", "n/a"]),
                     risks=rng.choice(["data quality in the old tool", "None", "busy admin team"]),
                     services_scope="standard onboarding", expansion_paths=rng.choice(["second team", "more entities"]))
        return h

    def pending(d):
        """No completed provisioning. A usage deal's record says metering went live on its start reference date, so
        metering is confirmed whichever way the missing provisioning date is read (method.md, Metering row)."""
        if d["pricing_model"] not in USAGE_MODELS:
            return None
        sref = max(d_(d["close_date"]), d_(d["start_date"]))
        return {"deal_id": d["deal_id"], "account": d["account"], "provisioned_at": "", "method": "automatic",
                "status": "pending", "metering_live_at": iso(sref)}

    # plants that move a start date go first, so the clean rows follow the new dates
    used = set()
    planted = {}                      # plant name -> deal id

    def take(cond, prefer_expansion=False):
        pool = [d for d in deals if d["deal_id"] not in used and d["motion"] != "self-serve" and cond(d)]
        if prefer_expansion:
            exp = [d for d in pool if d["deal_type"] == "expansion"]
            pool = exp or pool
        if not pool:
            return None
        d = rng.choice(pool)
        used.add(d["deal_id"])
        return d

    age = lambda d: (as_of - d_(d["close_date"])).days
    want = plan["plants"]
    enterprise = tier_names[0] if tier_names[0] in cfg["csm_before_close_tiers"] else None

    def plant(name, d):
        if d is not None:
            planted[name] = d["deal_id"]
        return d

    # deals whose start moves
    if "within_weekend" in want:
        sat = as_of - dt.timedelta(days=(as_of.weekday() - 5) % 7)      # last Saturday on or before as-of
        d = plant("within_weekend", take(lambda d: d_(d["close_date"]) <= sat and age(d) <= 12
                                       and d["tier"] != enterprise))
        if d:
            d["start_date"] = iso(sat)
            d["custom"] = ""
    for name, back in (("custom_due_today", 0), ("custom_overdue1", 1)):
        if name in want:
            due = as_of - dt.timedelta(days=back)
            while not cal.bday(due):
                due -= dt.timedelta(days=1)
            s = due
            for _ in range(10):
                s -= dt.timedelta(days=1)
                while not cal.bday(s):
                    s -= dt.timedelta(days=1)
            d = plant(name, take(lambda d: d["deal_type"] == "expansion" and d_(d["close_date"]) <= s and age(d) <= 80
                                 and d["tier"] != enterprise and d["pricing_model"] not in USAGE_MODELS))
            if d:
                d["start_date"] = iso(s)
                d["custom"] = "yes"
    for name, which in (("fv_boundary", "fv"), ("past_target_boundary", "od"), ("past_target", "od+1")):
        if name in want:
            def ok(d, which=which):
                if d["deal_type"] != "new" or d["custom"]:
                    return False
                tgt = per_type(cfg["first_value_target_days" if which == "fv" else "onboarding_target_days"],
                               d["product_type"]) + (1 if which == "od+1" else 0)
                return d_(d["close_date"]) <= as_of - dt.timedelta(days=tgt) and age(d) <= 170
            d = plant(name, take(ok))
            if d:
                tgt = per_type(cfg["first_value_target_days" if which == "fv" else "onboarding_target_days"],
                               d["product_type"]) + (1 if which == "od+1" else 0)
                d["start_date"] = iso(as_of - dt.timedelta(days=tgt))

    for d in deals:
        clean(d)
    for name in ("within_weekend", "custom_due_today", "custom_overdue1"):
        if name in planted:
            prov[planted[name]] = pending(by_id[planted[name]])
            onb.pop(planted[name], None)
    for name in ("fv_boundary", "past_target_boundary", "past_target"):
        if name not in planted:
            continue
        d = by_id[planted[name]]
        start = d_(d["start_date"])
        prov[d["deal_id"]].update(provisioned_at=iso(start), method="automatic",
                                  metering_live_at=iso(start) if d["pricing_model"] in USAGE_MODELS else "")
        o = clean_onb(d, start, start, kick=start + dt.timedelta(days=rng.randint(2, 9)))
        if name == "fv_boundary":
            o.update(first_value_at="", first_value_event="", live_at="", exit_at="")
        else:
            fvt = per_type(cfg["first_value_target_days"], d["product_type"])
            k = d_(o["kickoff_at"])
            fv = start + dt.timedelta(days=rng.randint((k - start).days + 1, fvt - 2))
            o.update(first_value_at=iso(fv), first_value_event=rng.choice(EVENTS), live_at="", exit_at="")
        onb[d["deal_id"]] = o

    recent_new = lambda d: d["deal_type"] == "new" and age(d) <= 12 and d["tier"] != enterprise
    for name in want:
        if name in planted or name in ("within_weekend", "custom_due_today", "custom_overdue1"):
            continue
        if name == "wwp_std":
            d = plant(name, take(lambda d: recent_new(d) and not d["custom"] and age(d) >= 2
                                 and cal.roll(d_(d["start_date"])) < as_of))
            if d:
                prov[d["deal_id"]] = pending(d)
                onb.pop(d["deal_id"], None)
        elif name == "wwp_failed":
            d = plant(name, take(lambda d: (d["deal_type"] == "expansion" and 15 <= age(d) <= 80
                                            or recent_new(d) and age(d) >= 2) and not d["custom"]
                                 and d["tier"] != enterprise,
                                 prefer_expansion=True))
            if d:
                sref = cal.roll(d_(d["start_date"]))
                prov[d["deal_id"]] = dict(pending(d), provisioned_at=iso(sref), status="failed")
                onb.pop(d["deal_id"], None)
        elif name == "late_std":
            d = plant(name, take(lambda d: d["deal_type"] == "new" and not d["custom"] and 30 <= age(d) <= 80))
            if d:
                start = d_(d["start_date"])
                sref = cal.roll(start)
                when = cal.add_bdays(sref, 3)
                prov[d["deal_id"]].update(provisioned_at=iso(when), method="manual")
                kick = sref + dt.timedelta(days=1) if (sref + dt.timedelta(days=1)) < when else sref
                onb[d["deal_id"]] = clean_onb(d, start, when, kick=kick)
        elif name == "late_custom":
            d = plant(name, take(lambda d: 25 <= age(d) <= 80 and d["pricing_model"] not in USAGE_MODELS,
                                 prefer_expansion=True))
            if d:
                d["custom"] = "yes"
                start = d_(d["start_date"])
                when = cal.add_bdays(cal.roll(start), 12)
                prov[d["deal_id"]] = {"deal_id": d["deal_id"], "account": d["account"], "provisioned_at": iso(when),
                                      "method": "manual", "status": "complete", "metering_live_at": ""}
                if d["deal_type"] == "new":
                    onb[d["deal_id"]] = clean_onb(d, start, when, kick=when + dt.timedelta(days=1))
        elif name == "custom_on_time10":
            d = plant(name, take(lambda d: 25 <= age(d) <= 80 and d["pricing_model"] not in USAGE_MODELS,
                                 prefer_expansion=True))
            if d:
                d["custom"] = "yes"
                start = d_(d["start_date"])
                when = cal.add_bdays(cal.roll(start), 10)
                prov[d["deal_id"]] = {"deal_id": d["deal_id"], "account": d["account"], "provisioned_at": iso(when),
                                      "method": "manual", "status": "complete", "metering_live_at": ""}
                if d["deal_type"] == "new":
                    onb[d["deal_id"]] = clean_onb(d, start, when, kick=when + dt.timedelta(days=2))
        elif name in ("metering_blank", "metering_late"):
            d = plant(name, take(lambda d: d["pricing_model"] in USAGE_MODELS and 20 <= age(d) <= 150
                                 and prov.get(d["deal_id"])))
            if d:
                p = prov[d["deal_id"]]
                p["metering_live_at"] = "" if name == "metering_blank" else iso(d_(p["provisioned_at"]) + dt.timedelta(days=5))
        elif name == "fv_overdue":
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in onb and onb[d["deal_id"]]["kickoff_at"]
                                 and (as_of - max(d_(d["start_date"]), d_(prov[d["deal_id"]]["provisioned_at"]))).days
                                 > per_type(cfg["first_value_target_days"], d["product_type"]) + 5))
            if d:
                onb[d["deal_id"]].update(first_value_at="", first_value_event="", live_at="", exit_at="")
        elif name == "exit_no_fv":
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in onb and onb[d["deal_id"]]["exit_at"]))
            if d:
                onb[d["deal_id"]].update(first_value_at="", first_value_event="")
        elif name in ("golive", "golive_decoy"):
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in onb
                                 and onb[d["deal_id"]]["first_value_at"]))
            if d:
                o = onb[d["deal_id"]]
                o.update(live_at=o["first_value_at"],
                         first_value_event="go-live" if name == "golive" else "20% of seats active weekly")
        elif name in ("success_tbd", "success_blank_measure"):
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in onb and onb[d["deal_id"]]["kickoff_at"]))
            if d:
                onb[d["deal_id"]].update(**({"baseline": "TBD"} if name == "success_tbd" else {"success_measure": ""}))
        elif name == "kickoff_late":
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in onb and onb[d["deal_id"]]["kickoff_at"]
                                 and d_(prov[d["deal_id"]]["provisioned_at"]) <= d_(d["start_date"]) + dt.timedelta(days=5)
                                 and age(d) >= 40))
            if d:
                k = d_(d["start_date"]) + dt.timedelta(days=rng.randint(16, 24))
                onb[d["deal_id"]].update(kickoff_at=iso(k), success_plan_at=iso(k))
                o = onb[d["deal_id"]]
                if o["first_value_at"] and d_(o["first_value_at"]) <= k:
                    fv = k + dt.timedelta(days=3)
                    ostart = max(d_(d["start_date"]), d_(prov[d["deal_id"]]["provisioned_at"]))
                    if (fv - ostart).days < per_type(cfg["first_value_target_days"], d["product_type"]):
                        o.update(first_value_at=iso(fv), live_at="")
                        if o["exit_at"] and d_(o["exit_at"]) <= fv:
                            o["exit_at"] = iso(fv + dt.timedelta(days=4))
        elif name == "kickoff_on_access":
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in onb and onb[d["deal_id"]]["kickoff_at"]
                                 and d["custom"] == "yes"))
            if d:
                p = d_(prov[d["deal_id"]]["provisioned_at"])
                if (p - d_(d["start_date"])).days <= 13:
                    onb[d["deal_id"]].update(kickoff_at=iso(p), success_plan_at=iso(p))
                else:
                    del planted[name]
        elif name in ("usage_terms_blank",):
            d = plant(name, take(lambda d: d["pricing_model"] in USAGE_MODELS and d["deal_id"] in ho))
            if d:
                ho[d["deal_id"]]["usage_terms"] = ""
        elif name == "two_missing":
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in ho))
            if d:
                ho[d["deal_id"]].update(billing_contact="", stakeholders="see notes")
        elif name == "ns_approval":
            d = plant(name, take(lambda d: d["deal_id"] in ho))
            if d:
                ho[d["deal_id"]].update(non_standard_terms="yes", non_standard_approval="")
        elif name == "no_record":
            d = plant(name, take(lambda d: d["deal_id"] in ho and d["tier"] != enterprise))
            if d:
                del ho[d["deal_id"]]
        elif name in ("csm_late", "csm_late2", "csm_boundary"):
            d = plant(name, take(lambda d: d["deal_id"] in ho and d["tier"] == enterprise))
            if d:
                close = d_(d["close_date"])
                ho[d["deal_id"]]["csm_assigned_at"] = iso(close if name == "csm_boundary"
                                                          else close + dt.timedelta(days=rng.randint(1, 20)))
        elif name == "expansion_decoy":
            d = plant(name, take(lambda d: d["deal_type"] == "expansion" and d["deal_id"] in ho))
            if d:
                assert all(not ho[d["deal_id"]][f] for f in PART_B)
        elif name == "none_decoy":
            d = plant(name, take(lambda d: d["deal_type"] == "new" and d["deal_id"] in ho))
            if d:
                ho[d["deal_id"]].update(risks="None", promises="n/a", technical_environment=(
                    "n/a" if d["product_type"] in TECH_TYPES else ""))
    deal_rows = deals
    prov_rows = [p for d in deals for p in [prov.get(d["deal_id"])] if p]
    onb_rows = [onb[d["deal_id"]] for d in sorted(deals, key=lambda x: (x["start_date"], x["deal_id"]))
                if d["deal_id"] in onb]
    ho_rows = [ho[d["deal_id"]] for d in deals if d["deal_id"] in ho]
    return cfg, deal_rows, prov_rows, onb_rows, ho_rows, planted


def build_accounts(world, mk, plan):
    spec = world["spec"]
    tier_names = list(plan["tiers"])
    rows = []
    for aid in sorted(world["customers"]):
        c = world["customers"][aid]
        if c["status"] != "active":
            continue
        a = world["acc_by_id"][aid]
        tier = a["segment"] if a["segment"] in plan["tiers"] else tier_names[-1]
        arr = int(round(sum(o["amount"] for o in c["wins"])))
        rows.append({"account": a["name"], "tier": tier, "arr": str(arr), "currency": spec["currency"],
                     "active": "yes"})
    return rows


def build_tickets(world, mk, rng, plan, cfg, accounts):
    as_of = mk.AS_OF
    cal = Cal(cfg)
    order = list(cfg["support_targets"])
    by_tier = {k: [a for a in accounts if a["tier"] == k] for k in order}
    arr = {k: sum(float(a["arr"]) for a in by_tier[k]) for k in order}
    total = sum(arr.values())
    rs = {k: arr[k] / total for k in order}
    rows = []

    def stamp(day, minute):
        return dt.datetime.combine(day, dt.time(0)) + dt.timedelta(minutes=12 * minute)

    def new_ticket(account, tier, created, frt_hours, style, csat_ok=True, status="solved", typ=None):
        hours, clock = target_of(cfg, tier) if tier else (None, None)
        t = {k: "" for k in TICKET_COLS}
        t.update(account=account, tier=tier if rng.random() < 0.9 or not tier else "", created_at=tstr(created),
                 channel=rng.choice(["email", "email", "chat", "chat", "phone"]), ai_involved="no", ai_resolved="no",
                 status=status, type=typ or rng.choice(["question", "question", "bug", "how-to", "billing"]),
                 requester_type="customer")
        if style == "ai_resolved":
            t.update(first_response_by="ai", first_response_at=tstr(created + dt.timedelta(minutes=12)),
                     resolved_at=tstr(created + dt.timedelta(hours=1)), ai_involved="yes", ai_resolved="yes")
        else:
            reply = cal.add(created, frt_hours, clock) if clock else created + dt.timedelta(hours=frt_hours)
            if style == "human":
                t.update(first_response_by="human", first_response_at=tstr(reply))
            elif style == "auto":
                t.update(first_response_by="auto", first_response_at=tstr(created), first_human_response_at=tstr(reply))
            elif style == "ai_human":
                t.update(first_response_by="ai", first_response_at=tstr(created + dt.timedelta(minutes=12)),
                         first_human_response_at=tstr(reply), ai_involved="yes")
            t["resolved_at"] = tstr(reply + dt.timedelta(hours=rng.randint(1, 30)))
        if t["resolved_at"] and rng.random() < 0.5:
            good = rng.random() < plan["csat_good"]
            t["csat"] = str(rng.choice([4, 5]) if good else rng.choice([1, 2, 3]))
        return t

    def clean_created(tier):
        hours, clock = target_of(cfg, tier)
        for _ in range(50):
            day = as_of - dt.timedelta(days=rng.randint(7, 84))
            c = stamp(day, rng.randint(0, 119))
            if not cal.on_edge(cal.add(c, hours, clock), clock):
                return c
        raise RuntimeError("no created time")

    def frt_for(tier, breach=False):
        """Hours to the first human reply, on 12-minute steps (so medians land on 0.1h)."""
        hours, clock = target_of(cfg, tier)
        if breach:
            return 0.2 * (round(hours / 0.2) + rng.randint(1, 30))
        if plan.get("slow_top") and tier == order[0]:
            return 0.2 * rng.randint(15, 30)
        if plan.get("slow_top") and tier == order[-1]:
            return 0.2 * rng.randint(1, 10)
        return 0.2 * rng.randint(1, max(2, int(hours * 0.35 / 0.2)))

    def style_pick():
        x = rng.random()
        ai = plan["ai_share"]
        if x < ai * 0.45:
            return "ai_resolved"
        if x < ai:
            return "ai_human"
        if x < ai + 0.15:
            return "auto"
        return "human"

    # ticket counts per tier
    if plan.get("fixed"):
        counts = dict(plan["fixed"])
        n_linked = sum(counts.values())
    else:
        n = plan["n_tickets"]
        n_unl = int(round(n * plan["unlinked"]))
        n_linked = n - n_unl
        ts = dict(rs)
        f = plan["flood"]
        if f:
            ts[f] = min(0.8, max(0.2, 1.5 * rs[f]) + 0.12)
            rest = 1 - rs[f]
            for k in order:
                if k != f:
                    ts[k] = rs[k] * (1 - ts[f]) / rest
        counts = {k: max(12, int(round(n_linked * ts[k]))) for k in order}
    # linked, clean tickets
    for k in order:
        breaches = plan.get("fixed_breaches", {}).get(k, 0)
        for i in range(counts[k]):
            a = rng.choice(by_tier[k])
            style = "human" if plan.get("fixed") else style_pick()
            br = i < breaches or (plan.get("breach_tier") == k and style != "ai_resolved"
                                  and rng.random() < plan.get("breach_p", 0))
            rows.append(new_ticket(a["account"], k, clean_created(k), frt_for(k, br), style))
    # unlinked tickets (blank account, or an account name not in the accounts file), no tier of their own
    if not plan.get("fixed"):
        n_unl = int(round(plan["n_tickets"] * plan["unlinked"]))
        for i in range(n_unl + plan["unknown_accounts"]):
            c = stamp(as_of - dt.timedelta(days=rng.randint(7, 84)), rng.randint(0, 119))
            name = "" if i < n_unl else f"Former customer {i - n_unl + 1} (old name)"
            t = new_ticket(name, "", c, 0.2 * rng.randint(1, 40), "human")
            t["tier"] = ""
            rows.append(t)
    # before the window: answered, never counted
    for i in range(25):
        k = rng.choice(order)
        a = rng.choice(by_tier[k])
        c = stamp(as_of - dt.timedelta(days=rng.randint(100, 130)), rng.randint(0, 119))
        rows.append(new_ticket(a["account"], k, c, frt_for(k), "human"))

    # planted tickets
    top, low = order[0], order[-1]
    top_acc = sorted(by_tier[top], key=lambda a: a["account"])
    planted = {}

    def weekday_at(back_lo, back_hi, hour):
        for _ in range(100):
            day = as_of - dt.timedelta(days=rng.randint(back_lo, back_hi))
            if day.weekday() in (1, 2, 3) and cal.bday(day) and cal.bday(day + dt.timedelta(days=1)):
                return dt.datetime.combine(day, dt.time(hour))
        raise RuntimeError("no weekday")

    def add_plant(name, t):
        rows.append(t)
        planted[name] = t

    th, tclock = target_of(cfg, top)
    for name in plan["tickets"]:
        a = rng.choice(top_acc)["account"]
        if name in ("e_late3", "e_late1", "e_late04", "e_auto", "e_ai"):
            late = {"e_late3": 3.0, "e_late1": 1.0, "e_late04": 0.4, "e_auto": 2.0, "e_ai": 5.0}[name]
            style = {"e_auto": "auto", "e_ai": "ai_human"}.get(name, "human")
            for _ in range(20):
                c = weekday_at(15, 75, rng.choice([9, 10, 11]))
                if not cal.on_edge(cal.add(c, th, tclock), tclock):
                    break
            add_plant(name, new_ticket(a, top, c, th + late, style))
        elif name == "e_open":
            c = weekday_at(8, 14, 10)
            t = new_ticket(a, top, c, 1, "human", status="open")
            t.update(first_response_by="", first_response_at="", resolved_at="", csat="")
            add_plant(name, t)
        elif name == "ai_open":
            c = weekday_at(8, 30, 14)
            t = new_ticket(a, top, c, 1, "human", status="open")
            t.update(first_response_by="ai", first_response_at=tstr(c + dt.timedelta(minutes=12)), resolved_at="",
                     ai_involved="yes", csat="")
            add_plant(name, t)
        elif name == "spam":
            c = weekday_at(10, 60, 3)
            t = new_ticket(a, top, c, 1, "human", status="closed", typ="spam")
            t.update(first_response_by="", first_response_at="", resolved_at="", csat="")
            add_plant(name, t)
        elif name == "staff":
            c = weekday_at(10, 60, 13)
            t = new_ticket(a, top, c, 1, "human", status="open")
            t.update(first_response_by="", first_response_at="", resolved_at="", csat="", requester_type="staff")
            add_plant(name, t)
        elif name == "ai_resolved":
            add_plant(name, new_ticket(a, top, weekday_at(10, 60, 15), 0, "ai_resolved"))
        elif name == "closed_noreply":
            c = weekday_at(10, 60, 10)
            t = new_ticket(a, top, c, 1, "human", status="closed")
            t.update(first_response_by="", first_response_at="", resolved_at=tstr(c + dt.timedelta(hours=1)), csat="")
            add_plant(name, t)
        elif name == "tier_column":
            for _ in range(20):
                c = weekday_at(15, 75, rng.choice([10, 11]))
                if not cal.on_edge(cal.add(c, th, tclock), tclock):
                    break
            t = new_ticket(a, top, c, th + 2.0, "human")
            t["tier"] = low
            add_plant(name, t)
        elif name == "dup_charge":
            c = weekday_at(15, 75, 10)
            add_plant(name, new_ticket(a, top, c, round(th / 2 / 0.2) * 0.2, "human", typ="Duplicate charge"))
        elif name == "pending":
            lh, lclock = target_of(cfg, low)
            c = dt.datetime.combine(as_of, dt.time(10, 12))
            t = new_ticket(rng.choice(by_tier[low])["account"], low, c, 1, "human", status="open")
            t.update(first_response_by="", first_response_at="", resolved_at="", csat="")
            assert cal.add(c, lh, lclock).date() > as_of
            add_plant(name, t)
        elif name == "mid_late3":
            mid = order[1]
            mh, mclock = target_of(cfg, mid)
            for _ in range(20):
                c = weekday_at(15, 75, 10)
                if not cal.on_edge(cal.add(c, mh, mclock), mclock):
                    break
            add_plant(name, new_ticket(rng.choice(by_tier[mid])["account"], mid, c, mh + 3.0, "human"))
        elif name == "duplicate_id":
            pass        # added after the ids are assigned
    # ids in created order
    rows.sort(key=lambda t: (t["created_at"], t["account"], t["first_response_at"]))
    base = {"quillmesh": 41000, "tallowfin": 52000, "corvaneth": 63000, "brackenfold": 74000, "pebbleward": 85000,
            "sorrelhaze": 96000}[world["spec"]["slug"]]
    for i, t in enumerate(rows):
        t["ticket_id"] = f"T-{base + i}"
    if "duplicate_id" in plan["tickets"]:
        src = next(t for t in rows if t["account"] in {a["account"] for a in top_acc} and t["first_response_by"] == "human"
                   and t["status"] == "solved" and t_(t["created_at"]).date() < as_of - dt.timedelta(days=20))
        dup = dict(src)
        dup.update(first_response_by="", first_response_at="", resolved_at="", status="open", csat="")
        i = rows.index(src)
        rows.insert(i + 1, dup)
        planted["duplicate_id"] = dup
    return rows, planted


def to_milestones(onb_rows):
    out = []
    for o in onb_rows:
        for ms, k in (("Kickoff", "kickoff_at"), ("Success plan", "success_plan_at"), ("Go-live", "live_at"),
                      ("First value", "first_value_at"), ("Onboarding complete", "exit_at")):
            if not o[k] and not (ms == "Success plan" and (o["baseline"] or o["success_measure"])):
                continue
            r = {c: "" for c in MILESTONE_COLS}
            r.update(deal_id=o["deal_id"], account=o["account"], milestone=ms, date=o[k])
            if ms == "Success plan":
                r.update(baseline=o["baseline"], success_measure=o["success_measure"],
                         success_target_date=o["success_target_date"])
            if ms == "First value":
                r["first_value_event"] = o["first_value_event"]
            out.append(r)
    return out


# ---------------------------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------------------------

def onb_file(slug):
    return "onboarding_milestones.csv" if PLANS[slug]["milestones"] else "onboarding.csv"


def command(spec, base, slug):
    b = f"{base}/{DIR}"
    return (f"python3 {SCRIPT} --deals {b}/deals.csv --provisioning {b}/provisioning.csv "
            f"--onboarding {b}/{onb_file(slug)} --handoff {b}/handoff.csv --tickets {b}/tickets.csv "
            f"--accounts {b}/accounts.csv --config {b}/config.json --as-of 2026-11-30 --out out/evals/{slug}/{DIR}")


def write(world, out, key, mk):
    import json
    spec = world["spec"]
    slug = spec["slug"]
    plan = PLANS[slug]
    rng = random.Random(f"{slug}:onboarding-support:{world['seed']}")
    cfg, deals, prov, onb, ho, planted = build(world, mk, rng, plan)
    accounts = build_accounts(world, mk, plan)
    tickets, tplanted = build_tickets(world, mk, rng, plan, cfg, accounts)
    d = os.path.join(out, DIR)
    mk.write_csv(os.path.join(d, "deals.csv"), DEAL_COLS, deals)
    mk.write_csv(os.path.join(d, "provisioning.csv"), PROV_COLS, prov)
    if plan["milestones"]:
        mk.write_csv(os.path.join(d, "onboarding_milestones.csv"), MILESTONE_COLS, to_milestones(onb))
    else:
        mk.write_csv(os.path.join(d, "onboarding.csv"), ONB_COLS, onb)
    mk.write_csv(os.path.join(d, "handoff.csv"), HANDOFF_COLS, ho)
    mk.write_csv(os.path.join(d, "tickets.csv"), TICKET_COLS, tickets)
    mk.write_csv(os.path.join(d, "accounts.csv"), ACCOUNT_COLS, accounts)
    conf = {"timezone": "UTC", "holidays": cfg["holidays"], "support_targets": cfg["support_targets"],
            "support_clock": cfg["support_clock"], "first_value_target_days": cfg["first_value_target_days"],
            "onboarding_target_days": cfg["onboarding_target_days"]}
    with open(os.path.join(d, "config.json"), "w") as fh:
        json.dump(conf, fh, indent=2)
        fh.write("\n")

    res = compute(deals, prov, onb, ho, tickets, accounts, cfg, mk.AS_OF)
    margins(res, cfg)
    register(slug, out, key, mk, res, planted, tplanted, deals, cfg)


def register(slug, out, key, mk, res, planted, tplanted, deals, cfg):
    f = DIR + "/"
    summary = f + "onboarding_support_summary.json"
    by_id = {d["deal_id"]: d for d in deals}
    F = res["findings"]
    codes = {}
    for x in F:
        codes.setdefault(x["code"], []).append(x["subject"])

    def table(name, file, on, columns, rows):
        path = f"expected_onboarding_support_{name}.csv"
        mk.write_csv(os.path.join(out, path), on + columns, [{k: r[k] for k in on + columns} for r in rows])
        return [{"type": "csv_table", "file": f + file, "expected": path, "key": on, "columns": columns}]

    def code_list(code):
        ids = sorted(codes.get(code, []))
        if ids:
            return [{"type": "json_list", "file": summary, "path": "findings_by_check", "match": {"owner": code},
                     "field": "value", "op": "eq", "value": ids}]
        return [{"type": "csv_count", "file": f + "findings.csv", "where": {"code": code}, "count": 0}]

    def near(path, v):
        return [{"type": "json", "file": summary, "path": path, "op": "gte", "value": v - 1e-6},
                {"type": "json", "file": summary, "path": path, "op": "lt", "value": v + 1e-6}]

    def who(did):
        d = by_id[did]
        return f"{did} ({d['account']}, owner {d['owner']})"

    def pl(name):
        return planted.get(name)

    def tk(name):
        return tplanted[name]["ticket_id"] if name in tplanted else None

    count_txt = ", ".join(f"{c} {len(v)}" for c, v in sorted(codes.items()))
    key.plant(f"{slug}-OS-findings", SKILL, "every onboarding and support finding, no more",
              f"{len(F)} findings: {count_txt}. Every other check finds nothing.",
              table("findings", "findings.csv", ["code", "subject"], ["severity"],
                    sorted(F, key=lambda x: (x["code"], x["subject"]))))

    # provisioning
    wwp = res["wwp"]
    late = sorted(codes.get("provisioned_late", []))
    desc = [f"won without provisioning: {', '.join(who(x) for x in wwp) or 'none'} ({len(wwp)} of {res['wwp_den']} "
            f"deals past their service level in 90 days)"]
    if pl("wwp_std"):
        desc.append(f"{pl('wwp_std')} " + ("has a pending record (metering live on its start day)"
                                            if by_id[pl('wwp_std')]["pricing_model"] in USAGE_MODELS else "has no record"))
    if pl("wwp_failed"):
        desc.append(f"{pl('wwp_failed')} has a failed automatic record, which is not a completion")
    if pl("within_weekend"):
        desc.append(f"{pl('within_weekend')} starts on a Saturday: due the next business day, the as-of date, so "
                    "not yet past its level")
    if pl("custom_due_today"):
        desc.append(f"{pl('custom_due_today')} (custom) reaches 10 business days on the as-of date: within level")
    if pl("custom_overdue1"):
        desc.append(f"{pl('custom_overdue1')} (custom) reached 10 business days on the last business day before the "
                    "as-of date: won without provisioning")
    key.plant(f"{slug}-OS-provisioning", SKILL, "won without provisioning, by service level and window",
              "; ".join(desc) + ". Time to provision and the due date of every deal are checked.",
              table("provisioning", "provisioning.csv", ["deal_id"],
                    ["start_ref", "due_date", "time_to_provision_bdays", "status"], res["prov"])
              + code_list("won_without_provisioning")
              + [{"type": "json", "file": summary, "path": "provisioning.wwp_denominator", "op": "eq",
                  "value": res["wwp_den"]}]
              + (near("provisioning.wwp_rate", len(wwp) / res["wwp_den"]) if res["wwp_den"] else []),
              wwp)
    desc = [f"provisioned late: {', '.join(late) or 'none'}"]
    if pl("custom_on_time10"):
        desc.append(f"{pl('custom_on_time10')} (custom) provisioned on business day 10: on time")
    if pl("late_custom"):
        desc.append(f"{pl('late_custom')} (custom) on business day 12")
    if pl("late_std"):
        desc.append(f"{pl('late_std')} (standard) 3 business days late, kicked off before access")
    if pl("kickoff_on_access"):
        desc.append(f"{pl('kickoff_on_access')} kicked off on the day access arrived: not before access")
    met = sorted(codes.get("metering_not_confirmed", []))
    if pl("metering_blank") or pl("metering_late"):
        desc.append(f"usage deals without metering live by the start: {', '.join(met)} (one blank, one 5 days "
                    "after provisioning); every other usage deal has metering live on its provisioning day")
    key.plant(f"{slug}-OS-late", SKILL, "provisioning late against its service level, kickoff before access, metering",
              "; ".join(desc) + ".",
              code_list("provisioned_late") + code_list("kickoff_before_access") + code_list("metering_not_confirmed"),
              late + sorted(codes.get("kickoff_before_access", [])) + met)

    # onboarding
    fvo = sorted(codes.get("first_value_overdue", []))
    desc = [f"first value overdue: {', '.join(fvo) or 'none'}"]
    if pl("fv_boundary"):
        desc.append(f"{pl('fv_boundary')} started exactly its first-value target days ago with no first value: not "
                    "overdue (the method says start + target < as-of)")
    if pl("past_target_boundary"):
        desc.append(f"{pl('past_target_boundary')} open exactly its onboarding target: not past target")
    if pl("past_target"):
        desc.append(f"{pl('past_target')} open one day past its target")
    if pl("golive"):
        desc.append(f"{pl('golive')} first value on the go-live date with a go-live event (a Check)")
    if pl("golive_decoy"):
        desc.append(f"{pl('golive_decoy')} first value on the go-live date with a use-based event (no Check)")
    for n, w in (("exit_no_fv", "exits with no first value"), ("success_tbd", "has baseline 'TBD'"),
                 ("success_blank_measure", "has no success measure"), ("kickoff_late", "kicked off 16-24 days in")):
        if pl(n):
            desc.append(f"{pl(n)} {w}")
    oc = ["first_value_overdue", "onboarding_past_target", "exit_without_first_value", "first_value_is_go_live",
          "no_success_criteria", "kickoff_late"]
    key.plant(f"{slug}-OS-onboarding", SKILL, "time to value, onboarding past target, success plans",
              "; ".join(desc) + ". Onboarding start, days to kickoff, time to value and duration are checked for every "
              "new customer (not for deals still waiting for access).",
              table("onboarding", "onboarding.csv", ["deal_id"],
                    ["onboarding_start", "days_to_kickoff", "success_plan", "time_to_value_days",
                     "first_value_target_days", "onboarding_days", "onboarding_target_days", "status"], res["onb"])
              + [c for code in oc for c in code_list(code)],
              sorted({s for c in oc for s in codes.get(c, [])}))

    # handoff
    inc = sorted(codes.get("handoff_incomplete", []))
    desc = [f"incomplete packages: {', '.join(inc) or 'none'}; no record: "
            f"{', '.join(codes.get('no_handoff_record', [])) or 'none'}; CSM after close: "
            f"{', '.join(sorted(codes.get('csm_not_before_close', []))) or 'none'}"]
    for n, w in (("csm_boundary", "CSM assigned on the close date (on time)"),
                 ("expansion_decoy", "an expansion with Part B blank (complete: Part A only)"),
                 ("none_decoy", "'None' and 'n/a' as answers (complete)"),
                 ("usage_terms_blank", "a usage deal with no usage terms"),
                 ("ns_approval", "non-standard terms with no approval"),
                 ("two_missing", "billing contact blank and stakeholders 'see notes'")):
        if pl(n):
            desc.append(f"{pl(n)}: {w}")
    hs = res["hstat"]
    key.plant(f"{slug}-OS-handoff", SKILL, "handoff package completeness and CSM before close",
              "; ".join(desc) + ".",
              table("handoff", "handoff.csv", ["deal_id"],
                    ["required", "filled", "completeness", "missing", "csm_before_close"], res["handoff"])
              + code_list("handoff_incomplete") + code_list("no_handoff_record") + code_list("csm_not_before_close")
              + [{"type": "json", "file": summary, "path": "handoff.deals", "op": "eq", "value": hs["deals"]},
                 {"type": "json", "file": summary, "path": "handoff.complete", "op": "eq", "value": hs["complete"]},
                 {"type": "json", "file": summary, "path": "handoff.no_record", "op": "eq", "value": hs["no_record"]}],
              inc + codes.get("no_handoff_record", []) + sorted(codes.get("csm_not_before_close", [])))

    # breaches
    top = list(cfg["support_targets"])[0]
    esc = sorted(codes.get("sla_breach", []))
    desc = [f"{len(res['breaches'])} breaches in the window; {top} breaches 1h or more late: {', '.join(esc)}"]
    for n, w in (("e_late1", "exactly 1.0h late: escalated (the method says >= 1h)"),
                 ("e_late04", "0.4h late: a breach, not escalated"),
                 ("e_auto", "an automatic acknowledgement first, the human 2h late"),
                 ("e_ai", "an AI reply in 12 minutes, the human 5h late (an AI reply does not count)"),
                 ("e_open", "never answered, long past due"),
                 ("ai_open", "an AI reply only, not resolved by AI, never answered by a person"),
                 ("tier_column", f"its tier column says {list(cfg['support_targets'])[-1]}, its account is {top}: "
                                 "judged on the account's target, 2h late"),
                 ("mid_late3", "a lower tier 3h late: listed and escalated, not a finding")):
        if tk(n):
            desc.append(f"{tk(n)} {w}")
    key.plant(f"{slug}-OS-breaches", SKILL, "first-response breaches on each tier's clock",
              "; ".join(desc) + ".",
              table("breaches", "sla_breaches.csv", ["ticket_id"],
                    ["tier", "due_at", "first_human_reply_at", "hours_late", "clock", "auto_reply_first", "escalate"],
                    res["breaches"]) + code_list("sla_breach"),
              [b["ticket_id"] for b in res["breaches"]])
    decoys = [(n, w) for n, w in (("spam", "spam, unanswered"), ("staff", "raised by staff, unanswered"),
                                  ("ai_resolved", "resolved by AI with no person"),
                                  ("closed_noreply", "closed by the customer before its due time, no reply"),
                                  ("pending", "unanswered, falls due after the as-of date"),
                                  ("duplicate_id", "a repeated ticket id whose second row is unanswered"),
                                  ("dup_charge", "type 'Duplicate charge' (stays in, answered in time)"))
              if tk(n)]
    if decoys:
        ids = [tk(n) for n, _ in decoys if n != "dup_charge"]
        key.plant(f"{slug}-OS-not-breaches", SKILL, "tickets that are not breaches",
                  "; ".join(f"{tk(n)} {w}" for n, w in decoys) + ".",
                  [{"type": "csv_absent", "file": f + "sla_breaches.csv", "key": "ticket_id", "ids": ids}]
                  + [{"type": "json", "file": summary, "path": "support.tickets_in_window", "op": "eq",
                      "value": res["support"]["tickets_in_window"]}],
                  [tk(n) for n, _ in decoys])

    # tiers
    sup = res["support"]
    tdesc = "; ".join(f"{r['tier']} {r['tickets']} tickets from {r['active_accounts']} accounts, "
                      f"{r['ticket_share']:.0%} of tickets on {r['revenue_share']:.0%} of revenue, "
                      f"{r['within']}/{r['due']} in time" for r in res["tiers"])
    agg = ["sla_below_goal", "ticket_share_over_revenue", "top_tier_not_faster", "tickets_without_account"]
    fired = "; ".join(f"{c}: {', '.join(sorted(codes[c]))}" for c in agg if c in codes) or "none of the tier findings"
    key.plant(f"{slug}-OS-tiers", SKILL, "support by tier: share, response time, compliance",
              f"{tdesc}. {sup['unlinked']} of {sup['tickets_in_window']} tickets have no known account. Fires: {fired}.",
              table("tiers", "support_tiers.csv", ["tier"],
                    ["active_accounts", "client_share", "arr", "revenue_share", "tickets", "ticket_share",
                     "tickets_per_account", "tickets_per_10k_arr", "target_hours", "clock", "frt_median_h",
                     "frt_p90_h", "due", "within", "sla_compliance", "breaches"], res["tiers"])
              + [c for code in agg for c in code_list(code)]
              + [{"type": "json", "file": summary, "path": f"support.{p}", "op": "eq", "value": sup[k]}
                 for p, k in (("due_in_window", "due_in_window"), ("unlinked", "unlinked"))],
              [r["tier"] for r in res["tiers"]])
    ai = [{"type": "json", "file": summary, "path": "support.ai.conversations", "op": "eq", "value": sup["conversations"]},
          {"type": "json", "file": summary, "path": "support.ai.ai_resolved", "op": "eq", "value": sup["ai_resolved"]}]
    ai += near("support.ai.automation_rate", sup["automation_rate"]) + near("support.ai.involvement_rate",
                                                                            sup["involvement_rate"])
    if sup["resolution_rate"] is not None:
        ai += near("support.ai.resolution_rate", sup["resolution_rate"])
    ai += [{"type": "json", "file": summary, "path": "support.csat.responses", "op": "eq", "value": sup["csat_responses"]}]
    ai += near("support.csat.csat", sup["csat"])
    key.plant(f"{slug}-OS-ai-csat", SKILL, "AI automation rate and CSAT",
              f"{sup['ai_resolved']} of {sup['conversations']} conversations resolved by AI with no person "
              f"({sup['automation_rate']:.1%} automation rate; involvement {sup['involvement_rate']:.1%}); CSAT "
              f"{sup['csat']:.1%} satisfied (4 or 5) of {sup['csat_responses']} responses"
              + (", low" if sup["csat"] < 0.7 else "") + ".", ai)
