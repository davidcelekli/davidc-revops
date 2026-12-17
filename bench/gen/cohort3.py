"""What companies 51 to 100 (`"cohort": 3`) add to the generated world. Nothing here runs for the first 50.

Every choice comes from the company's roster entry and draws from its own named random streams, so a change here never
re-rolls anything else:

- org_chart (shape, chain of command, teams, specialists, who owns customers) -> departments, employees, territories
- catalogue (kind and price list) -> products, price rules and the lines on each deal
- revops_maturity (1 ad hoc to 5 optimised) -> how complete the CRM is. Records a plant or decoy uses are never touched,
  and the expected values in the key are computed from the finished world, so no planted key changes meaning.
- top_customer_share -> one customer holding that share of recurring revenue
"""
from __future__ import annotations

import math
import re

from common import day, display_first, iso, person, r2

# Shares of records affected at maturity 1..5.
LEVELS = {
    "stage_skipped": (0.35, 0.18, 0.08, 0.02, 0.0),        # closed deals that jump over a stage
    "close_date_passed": (0.28, 0.16, 0.07, 0.02, 0.0),    # open deals whose close date was never moved
    "loss_reason_blank": (0.38, 0.2, 0.08, 0.02, 0.0),     # lost deals
    "next_step_blank": (0.35, 0.2, 0.08, 0.0, 0.0),        # open deals, on top of the usual few
    "no_recent_activity": (0.25, 0.14, 0.06, 0.02, 0.0),   # open deals not touched for 50 to 110 days
    "approval_not_logged": (0.3, 0.15, 0.05, 0.01, 0.0),   # won deals whose discount needed one
    "duplicate_account": (0.025, 0.012, 0.005, 0.0, 0.0),  # accounts entered twice
    "forecast_call_missed": (0.6, 0.35, 0.15, 0.05, 0.0),  # calls in finished quarters (the last one is always kept)
    "field_undefined": (1.0, 0.6, 0.2, 0.0, 0.0),          # CRM fields without a written definition
}
COMPANY_FIELDS = ("revops_maturity", "org_shape", "catalogue_kind", "customer_base")


def rate(c, what):
    return LEVELS[what][c.e["revops_maturity"] - 1]


# ---------------------------------------------------------------- org
def departments(e):
    """The company's own departments, each under the first one; team desks are added by shape_org."""
    fn = e["department_functions"]
    return [{"id": f"D{i + 1:02d}", "name": n, "parent_id": None if i == 0 else "D01", "head_id": None,
             "function": fn[n]} for i, n in enumerate(e["departments"])]


def shape_org(c):
    """Turn the plain team build_org made (chief, head of sales, managers, reps, customer success, finance) into this
    company's organisation. Reps keep their ids, segments, dates and quotas; people are added after the existing ones."""
    org, w, rng = c.e["org_chart"], c.w, c.rng("org3")
    emps, depts = w["employees"], w["departments"]
    used = {x["name"] for x in emps}
    early = c.start - 300
    home = c.e["customer_profile"]["countries"][0]
    by_name = {d["name"]: d for d in depts}
    sales = [d for d in depts if d["function"] == "sales"]

    def hire(title, role, dept, mgr, **kw):
        while True:
            f, l = person(rng)
            name = f"{display_first(f, c.accented)} {l}"
            if name not in used:
                used.add(name)
                break
        emp = {"id": c.nid("E", 4), "name": name, "email": f"{f.lower()}.{l.lower()}@{c.e['domain']}",
               "department_id": dept, "title": title, "role": role, "manager_id": mgr, "segment": None,
               "territory_id": None, "location": home, "hire_date": iso(early + rng.randint(0, 250)),
               "ramp_end_date": None, "departure_date": None, "quota_annual": None, "ote": None}
        emp.update(kw)
        emps.append(emp)
        return emp

    def drop(people):
        gone = {x["id"] for x in people}
        emps[:] = [x for x in emps if x["id"] not in gone]
        for x in emps:
            if x["manager_id"] in gone:
                x["manager_id"] = None   # set again below
        for d in depts:
            if d["head_id"] in gone:
                d["head_id"] = None

    # chain of command: chief ... head of sales ... last line above the teams
    chain, head = org["chain"], org["sales_head"]
    ceo, cro = c.ceo, c.cro
    ceo["title"] = chain[0]
    if chain[0] == head:          # the founder is the head of sales
        drop([cro])
        c.cro = cro = ceo
        line = [ceo]
    else:
        cro["title"] = head
        line = [ceo]
        for title in chain[1:]:
            boss = line[-1]
            if title == head:
                cro["manager_id"] = boss["id"]
                line.append(cro)
            elif title == "CFO":
                c.cfo["manager_id"] = boss["id"]
                line.append(c.cfo)
            else:
                after = cro in line
                line.append(hire(title, "vp_sales" if after else "exec", sales[0]["id"] if after else depts[0]["id"],
                                 boss["id"]))
    top = line[-1]
    if "carries a quota" in head:
        cro["quota_annual"] = c.reps[0]["quota_annual"]
        cro["ote"] = c.reps[0]["ote"]
    for d in sales:
        d["head_id"] = cro["id"]

    # teams: as many of the named teams as there are reps to fill them
    drop([x for x in emps if x["role"] == "sales_manager"])
    starters = [r for r in c.reps if day(r["hire_date"]) <= c.start]
    teams = org["teams"][:max(1, min(len(org["teams"]), len(starters) or len(c.reps)))]
    desks = []
    for i, t in enumerate(teams):
        parent = sales[i % len(sales)]
        if len(teams) > 1 and (org["team_lead_title"] or org["shape"] == "marketplace_two_sided"):
            dep = {"id": f"D{len(depts) + 1:02d}", "name": f"{t['name']} team" if t["name"] not in by_name else
                   f"{t['name']} desk", "parent_id": parent["id"], "head_id": None, "function": "sales"}
            depts.append(dep)
        else:
            dep = parent
        boss = top
        if org["team_lead_title"]:
            boss = hire(org["team_lead_title"], "sales_manager", dep["id"], top["id"])
            if dep is not parent:
                dep["head_id"] = boss["id"]
        desks.append((t, dep, boss))
    countries = c.e["customer_profile"]["countries"]
    terr = {t["id"]: t for t in w["territories"]}
    count = {}
    for i, r in enumerate(c.reps):
        t, dep, boss = desks[i % len(desks)]
        r["title"], r["department_id"], r["manager_id"] = t["rep_title"], dep["id"], boss["id"]
        if boss["role"] == "sales_manager" and not boss["segment"]:
            boss["segment"] = r["segment"]
        n = count[t["name"]] = count.get(t["name"], 0) + 1
        row = terr.get(r["territory_id"])
        if row:
            row["name"] = f"{t['name']} {n:02d}"
            row["region"] = t["name"] if org["team_basis"] == "geo" else countries[(n - 1) % len(countries)]

    # who keeps the customer after signature
    owner = org["customer_ownership"]
    csms = [x for x in emps if x["role"] == "csm"]
    if owner in ("sales_owned", "none"):
        drop(csms)
        c.csms = []
    else:
        titles = {"renewals_team": ("Head of Renewals", "Renewals Manager"),
                  "services": ("Head of Delivery", "Delivery Manager")}.get(owner)
        want = {"services": ("services", "customer_success", "operations")}.get(owner, ("customer_success", "services"))
        dep = next((d for f in want for d in depts if d["function"] == f), depts[0])
        for i, x in enumerate(csms):
            x["department_id"] = dep["id"]
            if titles:
                x["title"] = titles[0 if i == 0 else 1]
        if csms and dep is not depts[0]:
            dep["head_id"] = csms[0]["id"]

    # specialists the roster names; build_org's one RevOps Manager and one counsel give way to the company's own
    drop([x for x in emps if x["role"] in ("revops", "legal") and x["title"] in ("RevOps Manager", "Commercial Counsel")])
    boss_of = {"revops": cro, "sdr": cro, "se": cro, "partner_manager": cro}
    for s in org["specialists"]:
        dep = by_name[s["department"]]
        boss = c.cfo if dep["function"] == "finance" else boss_of.get(s["role"], ceo)
        for _ in range(s["count"]):
            x = hire(s["title"], s["role"], dep["id"], boss["id"])
            if dep["head_id"] is None:
                dep["head_id"] = x["id"]
    for x in emps:
        if x["manager_id"] is None and x is not ceo:
            x["manager_id"] = ceo["id"]
    w["employees"] = emps


# ---------------------------------------------------------------- catalogue
def nice(x, unit=1.0):
    """Two significant digits, never below the smallest price this currency uses."""
    if x <= 0.5 * unit:
        return float(unit) * (0.5 if unit == 1 else 1)
    e = 10 ** (math.floor(math.log10(x)) - 1)
    return round(round(x / e) * e, 2)


def catalogue(c, plat, seat, event_products):
    """Products and price rules from the roster's price list. `plat` and `seat` are the prices the model gives this
    company's core plan and unit, so deal sizes stay where the archetype puts them."""
    from world import FX_USD
    cat = c.e["catalogue"]
    role, rows = {}, []
    lo, hi = c.e["customer_profile"]["acv_range"]
    for it in cat["items"]:
        if it["role"] == "core":
            p = plat if cat["kind"] != "single_sku" else nice(math.sqrt(lo * hi) / 25)
        elif it["role"] == "unit":
            p = seat
        elif "price_usd" in it:
            p = nice(it["price_usd"] / FX_USD[c.home])
        else:
            p = nice(plat * it["price_ratio"], c.unit_scale)
        role.setdefault(it["role"], []).append(it["sku"])
        rows.append({"sku": it["sku"], "name": it["name"], "family": it["family"],
                     "description": f"{it['name']} ({it['family'].replace('_', ' ')}, per {it['unit']})",
                     "list_price": float(p), "unit": it["unit"], "billing": it["billing"],
                     "active": it["role"] != "retired", "currency": c.home})
    for sku in event_products:
        rows.append({"sku": sku, "name": sku.replace("-", " ").title(), "family": "platform",
                     "description": f"{sku.replace('-', ' ').title()} (platform, per year)", "list_price": float(plat),
                     "unit": "year", "billing": "recurring", "active": True, "currency": c.home})
    c.w["products"] = rows
    c.core_sku = role["core"][0]
    c.unit_sku = role.get("unit", role["core"])[0]
    c.fee_sku = role.get("fee", [None])[0]
    c.legacy_sku = role["retired"][0]
    c.edition_skus = role["core"] + role.get("edition", [])
    c.extra_skus = role.get("extra", [])
    meter = next((it for it in cat["items"] if it["billing"] == "usage"), None)
    c.usage_metric = meter["name"].lower() if meter else "usage units (thousand)"


def extra_rules(c):
    """Rules the kind of price list brings. None names the core plan or the unit."""
    items = c.e["catalogue"]["items"]
    extras = [it["sku"] for it in items if it["role"] == "extra"]
    meters = [it["sku"] for it in items if it["billing"] == "usage"]
    out, base = [], {"families": [], "priority": 0, "active": True, "starts_on": None, "ends_on": None}
    if c.e["catalogue"]["kind"] == "bundles":
        out.append({"name": "Add-on pair", "kind": "bundle", "skus": [], **base,
                    "config": {"skus": extras[:2], "discount_percent": "10"}})
    if meters and c.e["catalogue"]["kind"] in ("usage_meters", "prepaid_credits", "commission"):
        out.append({"name": "Volume steps", "kind": "volume_tier", "skus": meters[:1], **base,
                    "config": {"mode": "graduated", "tiers": [{"from": "0", "discount_percent": "0"},
                                                              {"from": "10000", "discount_percent": "8"},
                                                              {"from": "100000", "discount_percent": "15"}]}})
    return out


def deal_lines(c, o, gross, price_day):
    """(sku, quantity, home list price) lines adding up to about `gross`: the edition that fits, the unit, and for
    companies that sell from a longer list one to three of its other products."""
    from world import list_price_on
    rng = c.rng(f"lines:{o['id']}")
    lp = {s: list_price_on(c, s, price_day) for s in [*c.edition_skus, c.unit_sku, *c.extra_skus]}
    if c.unit_sku == c.core_sku:
        return [(c.core_sku, max(1, int(round(gross / lp[c.core_sku]))), lp[c.core_sku])]
    lines, left = [], gross
    if o["type"] != "expansion":
        fits = [s for s in c.edition_skus if lp[s] <= 0.7 * gross]
        core = max(fits, key=lambda s: lp[s]) if fits else min(c.edition_skus, key=lambda s: lp[s])
        lines.append((core, 1, lp[core]))
        left -= lp[core]
    extras = []
    if c.extra_skus and left > 0 and rng.random() < 0.65:
        for s in sorted(rng.sample(c.extra_skus, min(len(c.extra_skus), rng.randint(1, 3)))):
            unit = next(p["unit"] for p in c.w["products"] if p["sku"] == s)
            qty = int(left * rng.uniform(0.08, 0.28) / lp[s]) if lp[s] else 0
            qty = min(qty, 1) if unit == "year" else qty
            if qty:
                extras.append((s, qty, lp[s]))
    left -= sum(q * p for _s, q, p in extras)
    lines.append((c.unit_sku, max(5, int(round(max(0.0, left) / lp[c.unit_sku]))), lp[c.unit_sku]))
    return lines + extras


# ---------------------------------------------------------------- one very large customer
def concentrate(c):
    """Grow one live contract until its customer holds `top_customer_share` of recurring revenue. Runs before the
    plants, invoices and ARR, which all read the contract."""
    share = c.e.get("top_customer_share")
    if not share:
        return
    live = {}
    for k in c.w["contracts"]:
        if day(k["start_date"]) <= c.asof <= day(k["end_date"]):
            live.setdefault(k["account_id"], []).append(k)
    total = sum(c.to_home(k["annual_value"], k["currency"]) for ks in live.values() for k in ks)
    amended = {m["contract_id"] for m in c.w["amendments"]}
    opp = {o["id"]: o for o in c.w["opportunities"]}
    cands = [ks[0] for ks in live.values() if len(ks) == 1 and ks[0]["id"] not in amended and
             (opp.get(ks[0]["opportunity_id"]) or {}).get("deal_terms")]
    if not cands:
        raise SystemExit(f"{c.slug}: no contract can carry top_customer_share")
    k = max(cands, key=lambda x: (c.to_home(x["annual_value"], x["currency"]), x["id"]))
    o = opp[k["opportunity_id"]]
    rest = total - c.to_home(k["annual_value"], k["currency"])
    want = c.from_home(1.06 * rest * share / (1 - share), o["currency"])
    items = o["deal_terms"]["line_items"]
    unit = next(li for li in items if li["sku"] == c.unit_sku)
    others = sum(li["quantity"] * li["net_price"] for li in items if li is not unit)
    unit["quantity"] = float(max(5, round((want - others) / unit["net_price"])))
    before, o["amount"] = o["amount"], r2(others + unit["quantity"] * unit["net_price"])
    for x in c.w["opportunity_changes"]:
        if x["opportunity_id"] == o["id"] and x["field"] == "amount":
            for side in ("old", "new"):
                if x[side] == before:
                    x[side] = o["amount"]
    k["annual_value"] = o["amount"] if k["currency"] == o["currency"] else \
        c.from_home(c.to_home(o["amount"], o["currency"]), k["currency"])


# ---------------------------------------------------------------- maturity
def habits_before_plants(c):
    """Habits that change what a deal's history or close date says; the planters must see them, since they measure
    stage times and quarter totals."""
    rng = c.rng("maturity-early")
    evs = {}
    for e in c.w["stage_events"]:
        evs.setdefault(e["opportunity_id"], []).append(e)
    changed = {x["opportunity_id"] for x in c.w["close_date_changes"]}
    skip, drop = rate(c, "stage_skipped"), set()
    late = rate(c, "close_date_passed")
    for o in sorted(c.w["opportunities"], key=lambda o: o["id"]):
        a, b, span = rng.random(), rng.random(), rng.randint(4, 60)
        path = sorted(evs.get(o["id"], []), key=lambda e: e["entered_date"])
        if o["status"] != "open" and a < skip and len(path) >= 4:
            drop.add(id(path[1 + int(b * (len(path) - 2))]))
        elif o["status"] == "open" and a < late and o["id"] not in changed:
            passed = c.asof - span
            if passed > day(o["created_date"]) + 10:
                o["close_date"] = o["original_close_date"] = iso(passed)
    c.w["stage_events"] = [e for e in c.w["stage_events"] if id(e) not in drop]
    c._visits = None


def habits_after_plants(c):
    """Habits that only leave records incomplete. Skips every record a plant or decoy names or reserved."""
    from events import variant_name
    import plants as PL
    w, rng = c.w, c.rng("maturity-late")
    busy = {rid for _ns, rid in c.used} | {r for p in w["plants"] for r in p["record_ids"]}
    # a rep is graded on forecast calls by the forecast plants only (territory plants read books and quotas)
    callers = {r for p in w["plants"] if p["skill"] == "pipeline-forecast" for r in p["record_ids"]}
    level = c.e["revops_maturity"]
    silent, unlogged = {}, set()
    contact = {}
    for x in w["contacts"]:
        contact.setdefault(x["account_id"], x)
    for o in sorted(w["opportunities"], key=lambda o: o["id"]):
        a, b, d, gap = rng.random(), rng.random(), rng.random(), rng.randint(50, 110)
        if o["id"] in busy:
            continue
        if o["status"] == "lost" and a < rate(c, "loss_reason_blank"):
            o["loss_reason"] = None
        elif o["status"] == "won" and a < rate(c, "approval_not_logged") and (o["deal_terms"] or {}).get("approval_id"):
            unlogged.add(o["deal_terms"]["approval_id"])
            o["deal_terms"]["approval_id"] = None
        elif o["status"] == "open":
            if b < rate(c, "next_step_blank"):
                o["next_step"] = o["next_step_date"] = None
            elif level >= 4 and not o["next_step"]:
                o["next_step"], o["next_step_date"] = "Confirm the decision date", iso(c.asof + 5 + int(20 * d))
            if d < rate(c, "no_recent_activity") and day(o["created_date"]) < c.asof - gap - 10:
                silent[o["id"]] = c.asof - gap
    w["approvals"] = [x for x in w["approvals"] if x["id"] not in unlogged]
    w["activities"] = [x for x in w["activities"] if x["opportunity_id"] not in silent or
                       day(x["date"]) <= silent[x["opportunity_id"]]]

    share = rate(c, "duplicate_account")
    for a in sorted(list(w["accounts"]), key=lambda a: a["id"]):
        if rng.random() < share and a["id"] not in busy and not a["duplicate_of"] and not a["parent_id"] \
                and not a["locked"] and a["type"] in ("customer", "prospect") and day(a["created_date"]) < c.asof - 60:
            PL._clone_account(c, a, name=variant_name(a["name"], rng), duplicate_of=a["id"], type="prospect",
                              created_date=iso(max(day(a["created_date"]) + 20, c.asof - rng.randint(30, 500))),
                              customer_since=None, churn_date=None, churn_reason=None, potential=0.0)

    # a blank loss reason weakens a lost deal as evidence of fit, so the planted prospects take their values again
    # from the finished records
    c._icp = None
    prospects = {x["id"]: x for x in w["prospects"]}
    for p in w["plants"]:
        if p["finding_type"] == "prospect_tier":
            best = p["expected"]["hit"]
            raw = PL._icp_shape(c, prospects[p["record_ids"][0]], best=best)
            if raw <= 0 if best else raw >= 0:
                raise ValueError(f"{p['id']}: the finished records no longer support this prospect")
            p["expected"]["handling"] = re.sub(r"(WoE sum )-?[\d.]+", rf"\g<1>{raw:.2f}", p["expected"]["handling"])

    last = {}
    for x in w["forecast_calls"]:
        k = (x["owner_id"], x["period"])
        last[k] = max(last.get(k, ""), x["call_date"])
    miss, kept = rate(c, "forecast_call_missed"), []
    for x in w["forecast_calls"]:
        gone = rng.random() < miss
        if gone and x["actual"] is not None and x["owner_id"] not in callers and \
                x["call_date"] != last[(x["owner_id"], x["period"])]:
            continue
        kept.append(x)
    w["forecast_calls"] = kept

    opps = w["opportunities"]
    for f in w["crm_fields"]:
        if rng.random() < rate(c, "field_undefined") and f["object"] + "." + f["field"] not in busy:
            f["definition"] = None
        if f["object"] == "opportunity" and opps and f["field"] in ("next_step", "loss_reason"):
            f["fill_rate"] = r2(sum(1 for o in opps if o.get(f["field"]) not in (None, "")) / len(opps))
