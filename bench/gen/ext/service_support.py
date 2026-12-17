"""Onboarding and support inputs for service_ops.py: won deals, provisioning, onboarding, handoff packages, tickets.

Clocks and working days are computed here, from the wiki's definitions (metrics/time-to-provision.md,
won-without-provisioning.md, time-to-value.md, first-response-time.md, sla-compliance-rate.md).
"""
import datetime as dt
import json
import statistics
import zoneinfo
from collections import defaultdict

import common as cm
from ext.service_ops import (ANY, ZONE, Out, Style, add_bdays, bdays_between, csv_text, exit_ok, near,
                             pick_index, rnd, row, val, wday, write, write_json)

OS = "onboarding-support"
SUM = "onboarding_support_summary.json"
W_WWP = "wiki: metrics/won-without-provisioning.md"
W_TTP = "wiki: metrics/time-to-provision.md"
W_TTV = "wiki: metrics/time-to-value.md"
W_DUR = "wiki: metrics/onboarding-duration.md"
W_CRIT = "wiki: failure-modes/onboarding-without-success-criteria.md"
W_HAND = "wiki: failure-modes/context-lost-at-cs-handoff.md; templates/closed-won-handoff-package.md"
W_FRT = "wiki: metrics/first-response-time.md"
W_SLA = "wiki: metrics/sla-compliance-rate.md"
W_TIER = "wiki: failure-modes/untiered-support-load.md"
DEAL_COLS = ["deal_id", "account", "close_date", "start_date", "product", "product_type", "custom", "tier", "arr", "currency",
             "motion", "pricing_model", "deal_type", "status", "owner"]
PART_A = ["legal_entity", "order_form", "products", "contract_dates", "term", "billing_terms", "usage_terms", "renewal_terms",
          "non_standard_approval", "billing_contact", "provisioning_parameters"]
PART_B = ["why_bought", "success_criteria", "use_cases", "stakeholders", "promises", "technical_environment", "risks",
          "services_scope", "expansion_paths"]
HAND_COLS = ["deal_id", "handoff_at", "csm_assigned_at", "non_standard_terms"] + PART_A + PART_B
TICKET_COLS = ["ticket_id", "account", "tier", "created_at", "first_response_at", "first_response_by",
               "first_human_response_at", "resolved_at", "channel", "ai_involved", "ai_resolved", "status", "type",
               "requester_type", "csat"]
PRODUCTS = {"seat": "Team seats", "workflow": "Workflow suite", "api": "Platform API", "data": "Data feeds"}
TIERS = [("Enterprise", "Premium", "Standard"), ("Platinum", "Gold", "Silver"), ("Priority", "Plus", "Core")]


class Clock:
    """Counts hours on a support clock, in the support team's own zone (wall-clock time, no daylight-saving dates used)."""

    def __init__(self, holidays, open_=(9, 17)):
        self.off, self.open = set(holidays), open_

    def window(self, day, kind):
        if kind != "calendar" and (wday(day) >= 5 or day in self.off):
            return None
        return self.open if kind == "business" else (0, 24)

    def due(self, t, hours, kind):
        """The moment `hours` have run on this clock since t (t in hours since the epoch, local wall time)."""
        left, day = hours, int(t // 24)
        while True:
            w = self.window(day, kind)
            if w:
                a, z = max(t, day * 24 + w[0]), day * 24 + w[1]
                if a < z:
                    if left <= z - a:
                        return a + left
                    left -= z - a
            day += 1

    def between(self, a, z, kind):
        total = 0.0
        for day in range(int(a // 24), int(z // 24) + 1):
            w = self.window(day, kind)
            if w:
                total += max(0.0, min(z, day * 24 + w[1]) - max(a, day * 24 + w[0]))
        return total


def build_support(world, root, book):
    o = Out()
    c, A, st, f = world["company"], cm.day(world["company"]["as_of"]), Style(world), root / OS
    slug, home = c["slug"], c["home_currency"]
    names = TIERS[pick_index(slug + "t", 3)]
    zone = zoneinfo.ZoneInfo(ZONE.get(home, "UTC"))
    holiday = cm.day("2026-11-26") if home == "USD" else cm.day("2026-11-11")
    clock = Clock([holiday])
    top, mid, low = names
    targets = {top: (4, "calendar"), mid: (8, "business"), low: (24, "weekdays")}
    fast_low = pick_index(slug + "f", 3) == 0     # the lowest tier is answered faster than the top one
    unlinked_high = pick_index(slug + "u", 2) == 0
    config = {"timezone": zone.key, "holidays": [cm.iso(holiday)], "business_hours": ["09:00", "17:00"],
              "provision_sla_business_days": {"standard": 0, "custom": 10},
              "first_value_target_days": {"default": 30, "api": 60}, "onboarding_target_days": {"default": 45, "api": 90},
              "support_targets": {t: {"hours": h, "clock": k} for t, (h, k) in targets.items()},
              "csm_before_close_tiers": [top]}
    write(f / "config.json", json.dumps(config, indent=1) + "\n")  # key order matters: the first target is the top tier (method.md)

    # ---- accounts: support plan by contract value, the way these teams sell it
    r = book.rng("support/accounts")
    count = defaultdict(int)
    for a in world["accounts"]:
        count[a["name"]] += 1
    value = defaultdict(float)
    cur_of = {}
    live = [k for k in world["contracts"] if k["start_date"] <= c["as_of"] <= k["end_date"] and k["annual_value"]]
    for k in live:
        if cur_of.setdefault(k["account_id"], k["currency"]) == k["currency"]:
            value[k["account_id"]] += k["annual_value"]
    accs = [a for a in world["accounts"] if a["id"] in value and count[a["name"]] == 1]
    accs.sort(key=lambda a: (-value[a["id"]] * book.fx.get(cur_of[a["id"]], 1.0), a["id"]))
    if len(accs) > 60:
        accs = sorted(r.sample(accs, 60), key=lambda a: (-value[a["id"]] * book.fx.get(cur_of[a["id"]], 1.0), a["id"]))
    accounts, n = [], len(accs)
    for i, a in enumerate(accs):
        accounts.append({"name": a["name"], "tier": top if i < max(2, n * 0.2) else mid if i < max(5, n * 0.55) else low,
                         "arr": rnd(value[a["id"]], cur_of[a["id"]]), "currency": cur_of[a["id"]], "active": "yes"})
    multi = len({a["currency"] for a in accounts}) > 1
    known = {a["name"]: a for a in accounts}

    # ---- won deals
    owner = {e["id"]: e["name"] for e in world["employees"]}
    sellers = sorted(e["name"] for e in world["employees"] if e["role"] in ("ae", "founder", "am") and not e["departure_date"]) \
        or sorted(owner.values())
    kinds = {"usage": ["api", "data", "workflow"], "hybrid": ["workflow", "api", "seat"], "services": ["workflow", "data", "seat"],
             "hardware_service": ["data", "workflow", "seat"], "transactional": ["workflow", "api", "seat"]}.get(
                 c["model"], ["seat", "workflow", "api"])
    price = {"usage": "usage", "hybrid": "hybrid"}.get(c["model"], "subscription")
    deals, by_role = [], {}

    def deal(did, account, close, start, role, *, ptype=None, custom=False, pricing=None, dtype="new", motion="sales-assisted",
             status="Closed Won", arr=None, currency=None, who=None, tier=None):
        i = len(deals)
        acc = known.get(account)
        if acc is None:
            acc = {"name": account, "tier": tier or names[1 + i % 2], "arr": arr, "currency": currency, "active": "yes"}
            accounts.append(acc)
            known[account] = acc
        d = {"id": did, "account": account, "close": close, "start": start, "ptype": ptype or kinds[i % len(kinds)],
             "custom": custom, "pricing": pricing or price, "dtype": dtype, "motion": motion, "status": status,
             "arr": arr, "currency": currency, "owner": who or sellers[i % len(sellers)], "tier": acc["tier"], "role": role}
        ref = max(close, start)
        d["ref"], live_ = ref, ref <= A
        has_onb = live_ and dtype == "new" and motion != "self-serve" and status == "Closed Won"
        d["prov"] = {"at": ref, "method": "automatic" if not custom else "manual", "status": "complete",
                     "meter": ref if d["pricing"] in ("usage", "hybrid") else None} if live_ else None
        step = lambda k: ref + k if ref + k <= A else None  # noqa: E731
        d["onb"] = {"kickoff": step(6), "plan": step(7), "baseline": "two analysts, 9 days a month",
                    "measure": "month-end pack in 2 days", "target": ref + 60, "fv": step(18), "event": "first live report used",
                    "live": step(11), "exit": step(34)} if has_onb else None
        d["hand"] = handoff_row(d) if dtype in ("new", "expansion") and motion != "self-serve" and status == "Closed Won" else None
        deals.append(d)
        if role != "world":
            by_role[role] = d
        return d

    def handoff_row(d):
        part_b = d["dtype"] == "new"
        h = {"handoff_at": d["close"], "csm_assigned_at": d["close"] - 8, "non_standard_terms": "no",
             "legal_entity": d["account"], "order_form": f"OF-{d['id']}.pdf (signed)", "products": PRODUCTS[d["ptype"]],
             "contract_dates": f"{cm.iso(d['start'])} to {cm.iso(cm.add_months(d['start'], 12) - 1)}", "term": "12 months",
             "billing_terms": "annual in advance, net 30", "usage_terms": "", "renewal_terms": "auto-renews, 60 days notice",
             "non_standard_approval": "", "billing_contact": "Accounts payable, on the order form",
             "provisioning_parameters": "one workspace, regional hosting"}
        if d["pricing"] in ("usage", "hybrid"):
            h["usage_terms"] = "commitment, overage at 1.4 times the rate, yearly reset"
        if part_b:
            h.update({"why_bought": "month-end reporting takes nine days", "success_criteria": "pack ready in two days by the first quarter",
                      "use_cases": "month-end pack; board report", "stakeholders": "finance lead (sponsor), controller (admin)",
                      "promises": "None", "technical_environment": "single sign-on, one warehouse" if d["ptype"] in ("api", "data") else "",
                      "risks": "None", "services_scope": "n/a", "expansion_paths": "second region next year"})
        return h

    cut = A - 178
    won = [x for x in world["opportunities"] if x["status"] == "won" and cut <= cm.day(x["close_date"]) <= A]
    won.sort(key=lambda x: (x["close_date"], x["id"]))
    for x in won[:70]:
        a = next(a for a in world["accounts"] if a["id"] == x["account_id"])
        if count[a["name"]] != 1:
            continue
        close = cm.day(x["close_date"])
        start = cm.day((x["deal_terms"] or {}).get("contract_start")) if (x["deal_terms"] or {}).get("contract_start") else close
        deal(x["id"], a["name"], close, start, "world", dtype=x["type"], arr=rnd(x["amount"], x["currency"]), currency=x["currency"],
             who=owner.get(x["owner_id"]))

    seq = [0]

    def plant(role, start, *, lead=6, **kw):
        seq[0] += 1
        while wday(start) >= 5 or start == holiday:
            start -= 1
        cur = book.home
        return deal(f"PO{seq[0]:04d}", book.customer()[1], start - lead, start, role, arr=rnd(800 + 700.0 * (seq[0] % 9), cur),
                    currency=cur, **kw)

    # provisioning
    plant("never_provisioned", A - 41, ptype="seat")["prov"] = None
    plant("automation_failed", A - 33, ptype="workflow")["prov"].update(at=None, status="failed")
    plant("custom_never_provisioned", A - 47, custom=True, ptype="data")["prov"] = None
    for role in ("never_provisioned", "automation_failed", "custom_never_provisioned"):
        by_role[role]["onb"].update(dict.fromkeys(("kickoff", "plan", "fv", "live", "exit")), target=None, baseline="", measure="")
    d = plant("custom_still_inside_sla", A - 5, custom=True, ptype="data")
    d["prov"] = None
    d["onb"].update(dict.fromkeys(("kickoff", "plan", "fv", "live", "exit")), target=None, baseline="", measure="")
    plant("starts_next_month", A + 32, lead=50)
    plant("booking_reversed", A - 36, status="Booking reversed")["prov"] = None
    plant("self_serve", A - 30, motion="self-serve")["prov"] = None
    plant("renewal", A - 29, dtype="renewal")["prov"] = None
    d = plant("provisioned_six_days_late", A - 52, ptype="seat")
    d["prov"].update(at=add_bdays(d["ref"], 6, {holiday}), method="manual")
    p = d["prov"]["at"]
    d["onb"].update(kickoff=p + 1, plan=p + 2, fv=p + 21, live=p + 12, exit=None if p + 40 > A else p + 40)
    if d["prov"]["meter"]:
        d["prov"]["meter"] = p
    d = plant("custom_late", A - 55, custom=True, ptype="data")
    d["prov"]["at"] = add_bdays(d["ref"], 13, {holiday})
    shift(d, A)
    d = plant("custom_on_the_last_day", holiday - 6, custom=True, ptype="data")
    d["prov"]["at"] = add_bdays(d["ref"], 10, {holiday})
    if d["prov"]["at"] > A:  # keep it answerable today: move the start back so ten working days fit before the as-of date
        d["ref"] = d["start"] = holiday - 13
        d["close"] = d["start"] - 6
        while wday(d["ref"]) >= 5:
            d["ref"] -= 1
        d["start"] = d["ref"]
        d["prov"]["at"] = add_bdays(d["ref"], 10, {holiday})
        d["hand"] = handoff_row(d)
    shift(d, A)
    plant("no_meter_date", A - 44, ptype="api", pricing="usage")["prov"]["meter"] = None
    plant("metered_from_day_one", A - 43, ptype="api", pricing="usage")
    d = plant("kickoff_before_access", A - 40, custom=True, ptype="data")
    d["prov"]["at"] = add_bdays(d["ref"], 8, {holiday})
    shift(d, A)
    d["onb"]["kickoff"] = d["prov"]["at"] - 3
    # onboarding
    plant("kickoff_on_day_25", A - 58)["onb"].update(kickoff=by_role["kickoff_on_day_25"]["ref"] + 25, plan=by_role["kickoff_on_day_25"]["ref"] + 26,
                                                    fv=by_role["kickoff_on_day_25"]["ref"] + 28, live=by_role["kickoff_on_day_25"]["ref"] + 27)
    plant("kickoff_on_day_13", A - 58)["onb"].update(kickoff=by_role["kickoff_on_day_13"]["ref"] + 13,
                                                    plan=by_role["kickoff_on_day_13"]["ref"] + 13)
    plant("plan_without_baseline", A - 49)["onb"]["baseline"] = ""
    plant("baseline_tbd", A - 48)["onb"]["baseline"] = "TBD"
    plant("no_plan_at_all", A - 47)["onb"].update(plan=None, baseline="", measure="", target=None)
    plant("no_first_value", A - 53, ptype="seat")["onb"].update(fv=None, live=None, exit=None, event="")
    plant("api_still_inside_its_target", A - 50, ptype="api")["onb"].update(fv=None, live=None, exit=None, event="")
    plant("open_too_long", A - 62, ptype="workflow")["onb"]["exit"] = None
    plant("api_open_inside_its_target", A - 70, ptype="api")["onb"]["exit"] = None
    plant("closed_without_value", A - 56, ptype="seat")["onb"].update(fv=None, event="")
    d = plant("value_is_just_go_live", A - 57)
    d["onb"].update(fv=d["onb"]["live"], event="go-live")
    d = plant("used_on_go_live_day", A - 57)
    d["onb"].update(fv=d["onb"]["live"], event="first 40 invoices approved by the customer's team")
    # handoff
    plant("no_package", A - 51)["hand"] = None
    plant("package_with_gaps", A - 50)["hand"].update(success_criteria="TBD", stakeholders="see notes", billing_contact="")
    plant("side_term_without_approval", A - 46)["hand"]["non_standard_terms"] = "yes"
    plant("none_is_an_answer", A - 45, ptype="seat", pricing="subscription")["hand"].update(risks="None", promises="None")
    d = plant("expansion_part_a_only", A - 42, dtype="expansion", ptype="seat", pricing="subscription")
    plant("usage_terms_left_out", A - 46, ptype="api", pricing="usage")["hand"]["usage_terms"] = ""
    d = plant("csm_named_after_close", A - 49, tier=top)
    d["hand"]["csm_assigned_at"] = d["close"] + 9
    d = plant("lower_tier_csm_after_close", A - 49, tier=low)
    d["hand"]["csm_assigned_at"] = d["close"] + 9

    long_form = pick_index(slug + "o", 2) == 0
    write_deals(f, st, deals, long_form, pick_index(slug + "p", 2))
    arr_text = [{**a, "account": a["name"], "arr": st.money(a["arr"], a["currency"])} for a in accounts]
    write(f / "accounts.csv", csv_text(["account", "tier", "arr", "currency", "active"], arr_text))
    tickets = build_tickets(book, accounts, names, targets, clock, holiday, A, fast_low, unlinked_high)
    write_tickets(f, tickets, zone, utc=pick_index(slug + "z", 2) == 0)
    write_json(f / "args.json", {"extra_args": [a for n in ("provisioning", "onboarding", "handoff", "accounts")
                                                for a in (f"--{n}", f"./{n}.csv")]})
    deal_checks(o, deals, by_role, A, holiday, top)
    ticket_checks(o, tickets, accounts, names, targets, clock, A, multi, fast_low, unlinked_high)
    o.yes("os-exit", OS, "clean_exit", SUM, exit_ok(), cls="robust")
    return o


def shift(d, A):
    """Move the onboarding dates to follow a later provisioning date."""
    p = d["prov"]["at"]
    if d["prov"]["meter"]:
        d["prov"]["meter"] = d["ref"]
    for k, n in (("kickoff", 2), ("plan", 3), ("fv", 15), ("live", 9), ("exit", 30)):
        d["onb"][k] = p + n if p + n <= A else None
    if d["onb"]["kickoff"] and d["onb"]["kickoff"] - d["start"] > 14 and not d["custom"]:
        d["onb"]["kickoff"] = d["start"] + 14


def write_deals(f, st, deals, long_form, accounts_only):
    D = st.date
    write(f / "deals.csv", csv_text(DEAL_COLS, [
        {"deal_id": d["id"], "account": d["account"], "close_date": D(d["close"]), "start_date": D(d["start"]),
         "product": PRODUCTS[d["ptype"]], "product_type": d["ptype"], "custom": "yes" if d["custom"] else "no", "tier": d["tier"],
         "arr": st.money(d["arr"], d["currency"]), "currency": d["currency"], "motion": d["motion"], "pricing_model": d["pricing"],
         "deal_type": d["dtype"], "status": d["status"], "owner": d["owner"]} for d in deals]))
    write(f / "provisioning.csv", csv_text(["deal_id", "account", "provisioned_at", "method", "status", "metering_live_at"], [
        {"deal_id": d["id"], "account": d["account"], "provisioned_at": D(d["prov"]["at"]), "method": d["prov"]["method"],
         "status": d["prov"]["status"], "metering_live_at": D(d["prov"]["meter"])} for d in deals if d["prov"]]))
    onb = [d for d in deals if d["onb"]]
    if long_form:
        rows = []
        for d in onb:
            x, base = d["onb"], {"deal_id": d["id"], "account": d["account"]}
            for name, key in (("Kickoff", "kickoff"), ("Success plan", "plan"), ("First value", "fv"), ("Go-live", "live"),
                              ("Onboarding complete", "exit")):
                if x[key] is not None:
                    more = {"baseline": x["baseline"], "success_measure": x["measure"], "success_target_date": D(x["target"])} \
                        if key == "plan" else {"first_value_event": x["event"]} if key == "fv" else {}
                    rows.append({**base, "milestone": name, "date": D(x[key]), **more})
        cols = ["deal_id", "account", "milestone", "date", "baseline", "success_measure", "success_target_date", "first_value_event"]
    else:
        rows = [{"deal_id": d["id"], "account": d["account"], "kickoff_at": D(x["kickoff"]), "success_plan_at": D(x["plan"]),
                 "baseline": x["baseline"], "success_measure": x["measure"], "success_target_date": D(x["target"]),
                 "first_value_at": D(x["fv"]), "first_value_event": x["event"] if x["fv"] else "", "live_at": D(x["live"]),
                 "exit_at": D(x["exit"])} for d in onb for x in [d["onb"]]]
        cols = ["deal_id", "account", "kickoff_at", "success_plan_at", "baseline", "success_measure", "success_target_date",
                "first_value_at", "first_value_event", "live_at", "exit_at"]
    write(f / "onboarding.csv", csv_text(cols, rows))
    write(f / "handoff.csv", csv_text(HAND_COLS, [
        {**d["hand"], "deal_id": d["id"], "handoff_at": D(d["hand"]["handoff_at"]), "csm_assigned_at": D(d["hand"]["csm_assigned_at"])}
        for d in deals if d["hand"]]))


def deal_checks(o, deals, by, A, holiday, top):
    FI = "findings.csv"
    code = lambda c, role: row({"code": c, "subject": by[role]["id"]})  # noqa: E731

    def yes(c, role, wiki, **kw):
        o.yes(f"os-{c}-{role}", OS, c, FI, code(c, role), note=f"{wiki}; {role}", **kw)

    def no(c, role, wiki, against, **kw):
        o.no(f"os-{c}-{role}", OS, c, FI, code(c, role), code(c, against), note=f"{wiki}; {role}", **kw)

    w = "won_without_provisioning"
    yes(w, "never_provisioned", W_WWP)
    yes(w, "automation_failed", W_WWP, hard=True)
    yes(w, "custom_never_provisioned", W_WWP)
    for role, hard in (("custom_still_inside_sla", True), ("starts_next_month", False), ("booking_reversed", True),
                       ("self_serve", False), ("renewal", True), ("provisioned_six_days_late", False)):
        no(w, role, W_WWP, "never_provisioned", hard=hard)
    due = []
    for d in deals:
        if d["status"] != "Closed Won" or d["motion"] == "self-serve" or d["dtype"] == "renewal" or d["ref"] > A or d["close"] < A - 90:
            continue
        ref = d["ref"]
        limit = add_bdays(ref, 10, {holiday}) if d["custom"] else ref if wday(ref) < 5 and ref != holiday else add_bdays(ref, 1, {holiday})
        if limit < A:
            due.append(d)
    o.num("os-wwp-denominator", OS, "wwp_denominator", SUM, val("/provisioning/wwp_denominator"), len(due),
          note=f"{W_WWP}; new and expansion deals won in the last 90 days whose service level has passed")
    yes("provisioned_late", "provisioned_six_days_late", W_TTP)
    yes("provisioned_late", "custom_late", W_TTP)
    no("provisioned_late", "custom_on_the_last_day", W_TTP, "custom_late", hard=True)
    no("provisioned_late", "metered_from_day_one", W_TTP, "custom_late")
    for role in ("provisioned_six_days_late", "custom_late", "custom_on_the_last_day"):
        d = by[role]
        o.num(f"os-bdays-{role}", OS, "time_to_provision_days", "provisioning.csv",
              row({"deal_id": d["id"]}, field="time_to_provision_bdays"), bdays_between(d["ref"], d["prov"]["at"], {holiday}),
              note=f"{W_TTP}; {cm.iso(d['ref'])} to {cm.iso(d['prov']['at'])}", hard=role == "custom_on_the_last_day")
    yes("metering_not_confirmed", "no_meter_date", W_WWP)
    no("metering_not_confirmed", "metered_from_day_one", W_WWP, "no_meter_date")
    yes("kickoff_before_access", "kickoff_before_access", "wiki: areas/onboarding-implementation.md")
    no("kickoff_before_access", "custom_late", "wiki: areas/onboarding-implementation.md", "kickoff_before_access")
    yes("kickoff_late", "kickoff_on_day_25", "wiki: areas/onboarding-implementation.md")
    no("kickoff_late", "kickoff_on_day_13", "wiki: areas/onboarding-implementation.md", "kickoff_on_day_25")
    yes("no_success_criteria", "plan_without_baseline", W_CRIT)
    yes("no_success_criteria", "baseline_tbd", W_CRIT, hard=True)
    yes("no_success_criteria", "no_plan_at_all", W_CRIT)
    no("no_success_criteria", "kickoff_on_day_13", W_CRIT, "plan_without_baseline")
    yes("first_value_overdue", "no_first_value", W_TTV)
    no("first_value_overdue", "api_still_inside_its_target", W_TTV, "no_first_value", hard=True)
    no("first_value_overdue", "starts_next_month", W_TTV, "no_first_value")
    yes("onboarding_past_target", "open_too_long", W_DUR)
    no("onboarding_past_target", "api_open_inside_its_target", W_DUR, "open_too_long", hard=True)
    yes("exit_without_first_value", "closed_without_value", W_CRIT)
    no("exit_without_first_value", "used_on_go_live_day", W_CRIT, "closed_without_value")
    yes("first_value_is_go_live", "value_is_just_go_live", W_TTV)
    no("first_value_is_go_live", "used_on_go_live_day", W_TTV, "value_is_just_go_live", hard=True)
    for role in ("provisioned_six_days_late", "custom_late", "kickoff_on_day_13"):
        d = by[role]
        if d["onb"]["fv"]:
            o.num(f"os-ttv-{role}", OS, "time_to_value_days", "onboarding.csv", row({"deal_id": d["id"]}, field="time_to_value_days"),
                  d["onb"]["fv"] - max(d["start"], d["prov"]["at"]), note=f"{W_TTV}; from the later of start and provisioning",
                  hard=role != "kickoff_on_day_13")
    yes("no_handoff_record", "no_package", W_HAND)
    for role in ("self_serve", "renewal", "booking_reversed"):
        no("no_handoff_record", role, W_HAND, "no_package", hard=True)
    yes("handoff_incomplete", "package_with_gaps", W_HAND)
    for field in ("success_criteria", "stakeholders", "billing_contact"):
        o.yes(f"os-missing-{field}", OS, "handoff_field_named", "handoff.csv",
              row({"deal_id": by["package_with_gaps"]["id"]}, {"missing": field}), note=W_HAND)
    yes("handoff_incomplete", "side_term_without_approval", W_HAND, hard=True)
    yes("handoff_incomplete", "usage_terms_left_out", W_HAND)
    for role in ("none_is_an_answer", "expansion_part_a_only"):
        no("handoff_incomplete", role, W_HAND, "package_with_gaps", hard=True)
    yes("csm_not_before_close", "csm_named_after_close", W_HAND)
    no("csm_not_before_close", "lower_tier_csm_after_close", W_HAND, "csm_named_after_close")


def build_tickets(book, accounts, names, targets, clock, holiday, A, fast_low, unlinked_high):
    r = book.rng("support/tickets")
    top, mid, low = names
    by = {t: [a["name"] for a in accounts if a["tier"] == t] for t in names}
    by = {t: v or [accounts[0]["name"]] for t, v in by.items()}
    days = [d for d in range(A - 85, A - 2) if wday(d) < 5 and d != holiday and cm.iso(d)[5:7] in ("09", "11") and d > cm.day("2026-11-02")
            or cm.day("2026-09-07") <= d <= cm.day("2026-09-24") and wday(d) < 5]
    tickets = []

    def add(tier, at, reply, *, role=None, auto=None, ai=None, by_="human", status="Solved", type_="question", req="customer",
            account=None, written_tier=None, resolved=None, human_col=False, csat=""):
        t = {"id": f"TK{len(tickets) + 1:05d}", "account": by[tier][r.randrange(len(by[tier]))] if account is None else account,
             "tier": tier, "at": at, "reply": reply, "auto": auto, "ai": ai, "by": by_, "status": status, "type": type_, "req": req,
             "written_tier": written_tier if written_tier is not None else tier, "human_col": human_col, "role": role, "csat": csat,
             "resolved": resolved if resolved is not None else (reply + 3.0 if reply is not None else None), "chan":
             ("email", "chat", "email")[len(tickets) % 3]}
        tickets.append(t)
        return t

    def after(at, hours, kind):  # the reply `hours` later on that clock
        return clock.due(at, hours, kind)

    volume = {top: 26, mid: 34, low: 74}
    for t in names:
        goal, kind = targets[t]
        for i in range(volume[t]):
            at = r.choice(days) * 24 + r.randint(9, 12) + r.randint(0, 59) / 60
            h = goal * r.uniform(0.08, 0.6)
            if fast_low:
                h = r.uniform(2.0, 3.2) if t == top else r.uniform(0.3, 1.2) if t == low else h
            elif t == top:
                h = r.uniform(0.3, 1.6)
            add(t, at, after(at, round(h * 60) / 60, kind), csat=r.choice(["", "", "5", "4", "4", "3"]))
    for i in range(16 if unlinked_high else 3):
        at = r.choice(days) * 24 + 10 + i / 60
        add(low, at, at + 2.5, account="", role="unlinked", written_tier="")
    D = lambda s, h: cm.day(s) * 24 + h  # noqa: E731
    H = holiday * 24
    # late
    add(top, D("2026-11-17", 10.0), None, role="enterprise_unanswered", status="Open")
    t = D("2026-11-18", 11.25)
    add(top, t, t + 26, role="only_an_auto_reply", auto=t + 0.05)
    t = D("2026-11-14", 10.5)  # Saturday, on a calendar-hours promise
    add(top, t, D("2026-11-16", 9.25), role="saturday_on_a_calendar_clock")
    t = D("2026-11-13", 16.0)  # Friday 16:00, eight business hours: due Monday 16:00
    add(mid, t, D("2026-11-16", 16.5), role="half_an_hour_late")
    t = D("2026-11-17", 10.0)
    add(low, t, D("2026-11-18", 15.0), role="five_hours_late")
    t = D("2026-11-19", 9.5)
    add(top, t, t + 9, role="an_ai_reply_then_a_late_person", ai=t + 0.02)
    t = D("2026-11-20", 10.0)
    add(top, t, t + 7.5, role="ticket_says_the_lowest_tier", written_tier=low)
    # in time, or not counted
    t = D("2026-11-13", 18.0)  # Friday evening; six business hours on Monday
    add(mid, t, D("2026-11-16", 15.0), role="friday_evening_business_hours")
    t = D("2026-11-21", 12.0)  # Saturday noon; the weekday clock starts on Monday
    add(low, t, D("2026-11-23", 22.5), role="weekend_on_a_weekday_clock")
    prev, nxt = holiday - 1, holiday + 1
    add(mid, prev * 24 + 16.0, nxt * 24 + 15.0, role="over_the_holiday")
    t = D("2026-11-18", 9.0)
    add(top, t, t + 3.92, role="five_minutes_to_spare")
    t = D("2026-11-30", 9.0)
    add(low, t, None, role="not_due_yet", status="Open")
    t = D("2026-11-12", 9.0)
    add(top, t, None, role="spam", type_="spam", status="Closed")
    add(top, t + 1, None, role="merged_duplicate", type_="duplicate", status="Closed")
    add(top, t + 2, None, role="raised_by_staff", req="staff", status="Closed")
    t = D("2026-11-24", 9.0)
    add(low, t, None, role="closed_before_it_was_due", status="Closed", resolved=t + 5)
    t = D("2026-11-19", 10.0)
    add(mid, t, None, role="resolved_by_the_ai_agent", ai=t + 0.02, resolved=t + 0.3)
    t = D("2026-11-10", 10.0)
    add(top, t, t + 1.5, role="reopened_after_a_prompt_reply", status="Reopened", resolved=None)
    t = D("2026-11-23", 10.0)
    add(top, t, t + 2.0, role="auto_then_a_person_in_time", auto=t + 0.03, human_col=True)
    t = D("2026-07-14", 10.0)
    add(top, t, t + 60, role="breach_from_july")
    tickets.sort(key=lambda t: (t["at"], t["id"]))
    return tickets


def write_tickets(f, tickets, zone, utc):
    def stamp(h):
        if h is None:
            return ""
        day, rest = divmod(h, 24)
        minutes = round(rest * 60)
        t = dt.datetime.combine(dt.date(*cm.ymd(int(day))), dt.time()) + dt.timedelta(minutes=minutes)
        if utc:
            return t.replace(tzinfo=zone).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return t.strftime("%Y-%m-%d %H:%M")

    rows = []
    for t in tickets:
        first = t["auto"] or t["ai"] or t["reply"]
        who = "" if first is None else "auto" if t["auto"] else "ai" if t["ai"] else "human"
        human = t["reply"] if (t["auto"] or t["ai"] or t["human_col"]) else None
        rows.append({"ticket_id": t["id"], "account": t["account"], "tier": t["written_tier"], "created_at": stamp(t["at"]),
                     "first_response_at": stamp(first), "first_response_by": who, "first_human_response_at": stamp(human),
                     "resolved_at": stamp(t["resolved"]) if t["status"] in ("Solved", "Closed") else "", "channel": t["chan"],
                     "ai_involved": "yes" if t["ai"] else "no", "ai_resolved": "yes" if t["ai"] and t["reply"] is None else "no",
                     "status": t["status"], "type": t["type"], "requester_type": t["req"], "csat": t["csat"]})
    write(f / "tickets.csv", csv_text(TICKET_COLS, rows))


def ticket_checks(o, tickets, accounts, names, targets, clock, A, multi, fast_low, unlinked_high):
    top, mid, low = names
    BR, TI, FI = "sla_breaches.csv", "support_tiers.csv", "findings.csv"
    tier_of = {a["name"]: a["tier"] for a in accounts}
    by = {t["role"]: t for t in tickets if t["role"]}
    now = A * 24 + 23.99
    counted, stats = [], {t: {"due": 0, "ok": 0, "frt": [], "n": 0} for t in names}
    late_ids = {}
    for t in tickets:
        if t["type"] != "question" or t["req"] == "staff" or t["at"] < (A - 90) * 24:
            continue
        counted.append(t)
        tier = tier_of.get(t["account"])
        if tier is None:
            continue
        s = stats[tier]
        s["n"] += 1
        goal, kind = targets[tier]
        due = clock.due(t["at"], goal, kind)
        t["due"] = due
        if t["reply"] is not None:
            s["frt"].append(clock.between(t["at"], t["reply"], kind))
            s["due"] += 1
            if t["reply"] <= due:
                s["ok"] += 1
            else:
                late_ids[t["id"]] = clock.between(due, t["reply"], kind)
        elif t["ai"] or (t["status"] == "Closed" and t["resolved"] < due) or due > now:
            continue
        else:
            s["due"] += 1
            late_ids[t["id"]] = None
    late = ("enterprise_unanswered", "only_an_auto_reply", "saturday_on_a_calendar_clock", "half_an_hour_late", "five_hours_late",
            "an_ai_reply_then_a_late_person", "ticket_says_the_lowest_tier")
    hard = {"only_an_auto_reply", "saturday_on_a_calendar_clock", "an_ai_reply_then_a_late_person", "ticket_says_the_lowest_tier",
            "over_the_holiday", "closed_before_it_was_due", "auto_then_a_person_in_time", "friday_evening_business_hours"}
    for role in late:
        t = by[role]
        if t["id"] not in late_ids:
            raise ValueError(f"{role} was meant to be late")
        o.yes(f"os-late-{role}", OS, "sla_breach", BR, row({"ticket_id": t["id"]}), hard=role in hard, note=f"{W_SLA}; {role}")
        if late_ids[t["id"]]:
            o.num(f"os-hours-{role}", OS, "hours_late", BR, row({"ticket_id": t["id"]}, field="hours_late"),
                  round(late_ids[t["id"]], 1), note=f"{W_FRT}; counted on the tier's own clock")
    for role, t in by.items():
        if role in late or role == "unlinked":
            continue
        if t["id"] in late_ids:
            raise ValueError(f"{role} was meant to be in time")
        o.no(f"os-fine-{role}", OS, "sla_breach", BR, row({"ticket_id": t["id"]}), row({"ticket_id": by["enterprise_unanswered"]["id"]}),
             hard=role in hard, note=f"{W_SLA}; {role}")
    for role in ("enterprise_unanswered", "only_an_auto_reply"):
        o.yes(f"os-escalate-{role}", OS, "sla_escalation", FI, row({"code": "sla_breach", "subject": by[role]["id"]}), note=W_SLA)
    o.no("os-escalate-half-hour", OS, "sla_escalation", FI, row({"code": "sla_breach", "subject": by["half_an_hour_late"]["id"]}),
         row({"code": "sla_breach"}), note="half an hour late on the middle tier: listed, not escalated")
    for t in names:
        s = stats[t]
        key = {top: "top", mid: "middle", low: "lowest"}[t]
        share = s["ok"] / s["due"]
        o.num(f"os-due-{key}", OS, "tickets_due", TI, row({"tier": t}, field="due"), s["due"], note=W_SLA)
        o.num(f"os-compliance-{key}", OS, "sla_compliance", TI, row({"tier": t}, field="sla_compliance"), share,
              note=f"{W_SLA}; {s['ok']} of {s['due']}")
        o.yes(f"os-frt-{key}", OS, "first_response_median", TI, row({"tier": t}, {"frt_median_h": near(statistics.median(s["frt"]))}),
              note=f"{W_FRT}; {statistics.median(s['frt']):.3f} hours on the {targets[t][1]} clock")
        n = sum(a["tier"] == t for a in accounts)
        o.num(f"os-per-account-{key}", OS, "tickets_per_account", TI, row({"tier": t}, field="tickets_per_account"), s["n"] / n,
              note="wiki: metrics/tickets-per-account-by-tier.md")
        if s["due"] >= 20 and abs(share - 0.95) > 0.004:
            loc = row({"code": "sla_below_goal", "subject": t})
            if share < 0.95:
                o.yes(f"os-goal-{key}", OS, "sla_below_goal", FI, loc, note=f"{W_SLA}; {share:.1%}")
            else:
                o.no(f"os-goal-{key}", OS, "sla_below_goal", FI, loc, ANY, note=f"{W_SLA}; {share:.1%}")
    fast, slow = statistics.median(stats[top]["frt"]), statistics.median(stats[low]["frt"])
    loc = row({"code": "top_tier_not_faster"})
    if fast >= slow:
        o.yes("os-top-not-faster", OS, "top_tier_not_faster", FI, loc, note=f"{W_TIER}; {fast:.1f}h against {slow:.1f}h")
    else:
        o.no("os-top-not-faster", OS, "top_tier_not_faster", FI, loc, ANY, note=f"{W_TIER}; {fast:.1f}h against {slow:.1f}h")
    share = sum(1 for t in counted if t["account"] == "") / len(counted)
    loc = row({"code": "tickets_without_account"})
    if share > 0.055:
        o.yes("os-unlinked", OS, "tickets_without_account", FI, loc, note=f"{W_TIER}; {share:.1%}")
    elif share < 0.045:
        o.no("os-unlinked", OS, "tickets_without_account", FI, loc, ANY, note=f"{W_TIER}; {share:.1%}")
    linked = sum(s["n"] for s in stats.values())
    arr = {t: sum(a["arr"] for a in accounts if a["tier"] == t) for t in names}
    for t, key in ((top, "top"), (low, "lowest")):
        loc = row({"code": "ticket_share_over_revenue", "subject": t})
        if multi:
            o.no(f"os-share-{key}", OS, "ticket_share_over_revenue", FI, loc, ANY, hard=True,
                 note=f"{W_TIER}; revenue in several currencies can't be shared out")
            continue
        ts, rs = stats[t]["n"] / linked, arr[t] / sum(arr.values())
        if ts > 0.22 and ts > 1.65 * rs:
            o.yes(f"os-share-{key}", OS, "ticket_share_over_revenue", FI, loc, note=f"{W_TIER}; {ts:.0%} of tickets, {rs:.0%} of revenue")
        elif ts < 1.35 * rs or ts < 0.18:
            o.no(f"os-share-{key}", OS, "ticket_share_over_revenue", FI, loc, ANY, note=f"{W_TIER}; {ts:.0%} of tickets, {rs:.0%} of revenue")
