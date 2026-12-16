"""Company events: parameters the daily loop reads (pre) and record changes after the loop (post).

Every roster event becomes a world event with expected_traces whose record_ids name the records that carry
the trace, so bench/audit_world.py can detect it.
"""
from common import add_months, day, iso, round_amount

STAGE_RENAME = {"Discovery": "Explore", "Qualified": "Validate", "Solution": "Design", "Proposal": "Propose",
                "Negotiation": "Commit", "Trial": "Pilot"}


def _events(c, kind=None):
    return [e for e in c.e["events"] if kind is None or e["kind"] == kind]


# ---------------- read by the daily loop
def creation_multiplier(c, dn):
    m = 1.0
    for e in c.e["events"]:
        d = day(e["date"])
        if e["kind"] == "demand_spike" and dn >= d:
            # x1.4 so the step clears a seasonal dip right after the event (audit: > 1.3x in 90 days)
            m *= 1.4 * max(2.0, float(e["params"].get("multiplier", 2)))
        elif e["kind"] == "first_aes" and dn < d:
            m *= 0.55
        elif e["kind"] == "layoff" and d <= dn < d + 180:
            m *= 0.8
    return m


def size_multiplier(c, dn):
    m = 1.0
    for e in c.e["events"]:
        if e["kind"] == "contract_shift" and dn >= day(e["date"]):
            m *= 2.0
        elif e["kind"] == "minimum_commits" and dn >= day(e["date"]):
            m *= 1.25
    return m


def churn_multiplier(c, dn, a):
    m = 1.0
    for e in c.e["events"]:
        d = day(e["date"])
        if e["kind"] == "licence_change" and d - 90 <= dn < d + 90:  # renewals decided ~90 days before the end
            m *= 3.5 if a["segment"] == "SMB" else 2.5
        elif e["kind"] == "pricing_change" and d <= dn < d + 120:
            m *= 1.3
    return m


def segment_for(c, rng, dn):
    return None


def source_for(c, rng, dn):
    partner = 0.5 if c.arch_name in ("channel_saas", "broker_channel") else 0.15
    src = ["Inbound", "Outbound", "Partner", "Event"]
    wts = [0.45, 0.3, partner, 0.1]
    if c.e["motion"] == "plg":
        src, wts = ["Product signup", "Inbound", "Outbound", "Partner"], [0.55, 0.25, 0.12, 0.08]
    r = rng.random() * sum(wts)
    acc, out = 0.0, src[-1]
    for s, w in zip(src, wts):
        acc += w
        if r < acc:
            out = s
            break
    if out == "Partner":
        for e in _events(c, "partner_overhaul"):
            if dn >= day(e["date"]):
                out = rng.choice(["Partner - Referral", "Partner - Reseller", "partner referral"])
    return out


def makes_contract(c, o, dn):
    a = c.arch_name
    if a == "services_projects":
        for e in c.e["events"]:
            if e["kind"] == "new_segment":
                return dn >= day(e["date"])
        return (int(c._hash(o["id"] if o else str(dn))) % 100) < 45
    if a == "legacy_transactional":
        return (int(c._hash(o["id"] if o else str(dn))) % 100) < 70
    if a == "marketplace":
        for e in _events(c, "product_launch"):
            return dn >= day(e["date"]) and (int(c._hash(o["id"] if o else str(dn))) % 100) < 50
    if a == "services_retainer":
        return (int(c._hash(o["id"] if o else str(dn))) % 100) < 85
    return True


# ---------------- before the loop
def apply_pre(c):
    import hashlib
    c._hash = lambda s: int(hashlib.sha256(f"{c.seed}:{s}".encode()).hexdigest()[:8], 16)
    rng = c.rng("events-pre")
    for e in sorted(c.e["events"], key=lambda x: x["date"]):
        d = day(e["date"])
        if e["kind"] == "layoff":
            n = int(e["params"].get("reps", 2))
            cand = sorted([r for r in c.reps if day(r["hire_date"]) < d - 90 and
                           (not r["departure_date"] or day(r["departure_date"]) > d)], key=lambda r: r["id"])
            rng.shuffle(cand)
            # keep at least one rep per segment
            kept_segs, gone = set(), []
            for r in cand:
                if len(gone) < n and sum(1 for x in cand if x["segment"] == r["segment"]) > 1 and \
                        sum(1 for x in gone if x["segment"] == r["segment"]) < \
                        sum(1 for x in cand if x["segment"] == r["segment"]) - 1:
                    gone.append(r)
            for r in gone[:n]:
                r["departure_date"] = iso(d)
                for t in c.w["territories"]:
                    if t["id"] == r["territory_id"]:
                        t["owner_id"] = None
            c.layoff_reps = sorted(r["id"] for r in gone[:n])
        elif e["kind"] in ("pricing_change", "tariff_restructure"):
            pct = float(e["params"].get("pct", 8 if e["kind"] == "pricing_change" else 6))
            for p in c.w["products"]:
                if p["billing"] == "recurring" and p["active"]:
                    new = round_amount(p["list_price"] * (1 + pct / 100.0)) if p["list_price"] >= 1000 else \
                        float(round(p["list_price"] * (1 + pct / 100.0)))
                    c.w["price_changes"].append({"sku": p["sku"], "effective_date": e["date"], "currency": c.home,
                                                 "old_list_price": p["list_price"], "list_price": new,
                                                 "event_id": e["id"]})
                    p["list_price"] = new
            if e["params"].get("to") == "usage":
                for p in c.w["products"]:
                    if p["sku"] == "SEAT":
                        p["description"] += "; retired for new deals in favour of usage pricing"


# ---------------- after the loop, before invoices and ARR are built (events that move money)
MONEY_KINDS = ("lost_client", "tariff_restructure", "billing_push")


def apply_mid(c):
    rng = c.rng("events-mid")
    c.mid_ids = {}
    for e in sorted(c.e["events"], key=lambda x: (x["date"], x["id"])):
        d = day(e["date"])
        k = e["kind"]
        if k == "lost_client":
            c.mid_ids[e["id"]] = churn_largest(c, d)
        elif k == "tariff_restructure":
            c.mid_ids[e["id"]] = tariff_amendments(c, rng, d, e)
        elif k == "billing_push":
            ids = []
            for o in c.w["opportunities"]:
                if o["status"] == "won" and o["deal_terms"] and day(o["close_date"]) >= d and rng.random() < 0.5:
                    o["deal_terms"]["billing_frequency"] = "annual"
                    o["deal_terms"]["discount_reason"] = "annual prepay"
                    for kk in c.w["contracts"]:
                        if kk["opportunity_id"] == o["id"]:
                            kk["billing_frequency"] = "annual"
                    ids.append(o["id"])
            c.mid_ids[e["id"]] = ids


# ---------------- after the loop
def apply_post(c):
    rng = c.rng("events-post")
    w = c.w
    reassign_departed(c, rng)
    for e in sorted(c.e["events"], key=lambda x: (x["date"], x["id"])):
        d = day(e["date"])
        ids = []
        k = e["kind"]
        if k == "acquisition":
            ids = inject_duplicates(c, rng, d, e)
        elif k in ("reorg", "territory_carve", "channel_reorg"):
            ids = bulk_owner_change(c, rng, d, e, share=0.35 if k != "territory_carve" else 0.6)
        elif k == "layoff":
            ids = [o["id"] for o in w["opportunities"] if o["owner_id"] in getattr(c, "layoff_reps", [])][:50]
            ids += [ch["opportunity_id"] for ch in w["opportunity_changes"]
                    if ch["field"] == "owner_id" and ch["old"] in getattr(c, "layoff_reps", [])][:50]
            ids = sorted(set(ids))
        elif k in ("product_launch", "add_on_launch"):
            ids = swap_in_sku(c, rng, d, e["params"].get("sku"))
        elif k == "pricing_change":
            ids = sorted({pc["sku"] for pc in w["price_changes"] if pc["event_id"] == e["id"]})
        elif k in MONEY_KINDS:
            ids = list(c.mid_ids.get(e["id"], []))[:80]
        elif k == "stage_rename":
            ids = rename_stages(c, d, e)
        elif k in ("new_segment", "pivot"):
            target = e["params"].get("segment", "Payers")
            share = 0.3 if k == "new_segment" else 0.55
            for a in w["accounts"]:
                if day(a["created_date"]) >= d and rng.random() < share:
                    a["industry"] = target
                    ids.append(a["id"])
            ids = ids[:80]
        elif k == "minimum_commits":
            for kk in w["contracts"]:
                if day(kk["start_date"]) >= d:
                    kk["non_standard_clauses"] = ["minimum annual commit"]
                    ids.append(kk["id"])
            ids = ids[:80]
        elif k == "licence_change":
            ids = sorted(a["id"] for a in w["accounts"] if a["churn_date"] and
                         d <= day(a["churn_date"]) < d + 180)[:80]
        elif k in ("first_aes",):
            ids = sorted(r["id"] for r in c.reps if r["hire_date"] == e["date"])
        elif k == "partner_overhaul":
            from world import active_reps
            reps = active_reps(c, d)
            if reps:
                w["territories"].append({"id": f"T-{e['id']}", "name": "Partner channel", "segment": reps[0]["segment"],
                                         "region": c.e["customer_profile"]["countries"][0], "owner_id": reps[0]["id"],
                                         "created_date": e["date"], "event_id": e["id"]})
            ids = sorted(o["id"] for o in w["opportunities"] if day(o["created_date"]) >= d and
                         o["source"].lower().startswith("partner"))[:40]
        elif k in ("demand_spike", "contract_shift", "erp_migration"):
            ids = sorted(o["id"] for o in w["opportunities"] if day(o["created_date"]) >= d)[:40]
        w["events"].append({"id": e["id"], "date": e["date"], "kind": k, "description": e["description"],
                            "params": e["params"],
                            "expected_traces": [{"trace": t["trace"], "skill": t["skill"], "record_ids": ids,
                                                 "window_days": t["window_days"]} for t in e["expected_traces"]]})


def reassign_departed(c, rng):
    """Accounts and open deals of a departed rep move to an active rep 3-25 days after the departure."""
    w = c.w
    for r in sorted(c.reps, key=lambda x: x["id"]):
        if not r["departure_date"]:
            continue
        dep = day(r["departure_date"])
        when = dep + rng.randint(3, 25)
        if when > c.asof:
            continue
        from world import active_reps
        cands = [x for x in active_reps(c, when, r["segment"]) if x["id"] != r["id"]]
        if not cands:
            continue
        for a in w["accounts"]:
            if a["owner_id"] == r["id"]:
                new = cands[int(c._hash(a["id"])) % len(cands)]
                a["owner_id"] = new["id"]
                a["territory_id"] = new["territory_id"]
                for con in c.contacts_by_acct.get(a["id"], []):
                    con["owner_id"] = new["id"]
        for o in w["opportunities"]:
            if o["owner_id"] != r["id"] or day(o["created_date"]) > when:
                continue
            if o["status"] == "open" or day(o["close_date"]) > when:
                new_owner = c.acct[o["account_id"]]["owner_id"]
                if new_owner == r["id"]:
                    new_owner = cands[0]["id"]
                w["opportunity_changes"].append({"opportunity_id": o["id"], "changed_at": iso(when),
                                                 "field": "owner_id", "old": r["id"], "new": new_owner,
                                                 "reason": "rep left"})
                o["owner_id"] = new_owner


def inject_duplicates(c, rng, d, e):
    w = c.w
    share = float(e["params"].get("imported_accounts_share", 0.0)) or min(0.3, e["params"].get(
        "imported_accounts", 20) / max(1, len(w["accounts"])))
    base = sorted([a for a in w["accounts"] if day(a["created_date"]) < d and a["duplicate_of"] is None],
                  key=lambda a: a["id"])
    n = max(3, min(60, int(len(base) * share * 0.3)))
    rng.shuffle(base)
    ids = []
    for a in base[:n]:
        dup = dict(a)
        dup["id"] = c.nid("A", 5)
        dup["name"] = variant_name(a["name"], rng)
        dup["duplicate_of"] = a["id"]
        dup["source"] = "acquisition"
        dup["created_date"] = iso(d)
        dup["tech_stack"] = list(a["tech_stack"])
        dup["trusted"] = None
        w["accounts"].append(dup)
        c.acct[dup["id"]] = dup
        for con in c.contacts_by_acct.get(a["id"], [])[:1]:
            nc = dict(con)
            nc["id"] = c.nid("C", 6)
            nc["account_id"] = dup["id"]
            nc["created_date"] = iso(d)
            w["contacts"].append(nc)
            c.contacts_by_acct.setdefault(dup["id"], []).append(nc)
        ids.append(dup["id"])
    return ids


def variant_name(name, rng):
    """A near-identical spelling of the same company (case, punctuation, spacing): never a corporate-group word
    such as Group or Holdings, which reads as a parent or subsidiary."""
    opts = [name.upper(), name.replace(" ", "  "), name + ".", name.lower().title(), name.replace(" ", ", ", 1)
            if " " in name else name + ","]
    return rng.choice([o for o in opts if o != name] or [name.upper()])


def bulk_owner_change(c, rng, d, e, share):
    from world import active_reps
    w = c.w
    reps = active_reps(c, d)
    if len(reps) < 2:
        return []
    ids = []
    # owner changes already recorded (departures) keep the chain in date order: skip deals changed later
    later = {}
    for x in w["opportunity_changes"]:
        if x["field"] == "owner_id":
            later[x["opportunity_id"]] = max(later.get(x["opportunity_id"], ""), x["changed_at"])
    for a in sorted(w["accounts"], key=lambda x: x["id"]):
        if day(a["created_date"]) >= d or rng.random() > share:
            continue
        cands = [r for r in reps if r["segment"] == a["segment"] and r["id"] != a["owner_id"]] or \
            [r for r in reps if r["id"] != a["owner_id"]]
        new = cands[int(c._hash(a["id"] + e["id"])) % len(cands)]
        old = a["owner_id"]
        a["owner_id"] = new["id"]
        a["territory_id"] = new["territory_id"]
        when = d + rng.randint(0, 6)
        for o in w["opportunities"]:
            if o["account_id"] == a["id"] and o["owner_id"] == old and day(o["created_date"]) < when and \
                    (o["status"] == "open" or day(o["close_date"]) > when) and later.get(o["id"], "") < iso(when):
                w["opportunity_changes"].append({"opportunity_id": o["id"], "changed_at": iso(when),
                                                 "field": "owner_id", "old": old, "new": new["id"],
                                                 "reason": e["description"]})
                o["owner_id"] = new["id"]
                ids.append(o["id"])
        if len(ids) < 60:
            ids.append(a["id"])
    if e["kind"] == "territory_carve":
        c.w["territories"].append({"id": f"T-{e['id']}", "name": "Industry carve", "segment": "Enterprise",
                                   "region": c.e["customer_profile"]["countries"][0], "owner_id": reps[0]["id"],
                                   "created_date": e["date"], "event_id": e["id"]})
    return sorted(set(ids))[:80]


def swap_in_sku(c, rng, d, sku):
    if not sku:
        return []
    w = c.w
    prod = next((p for p in w["products"] if p["sku"] == sku), None)
    core = next(p for p in w["products"] if p["sku"] == c.core_sku)
    if prod is None:
        return []
    ids = []
    for o in w["opportunities"]:
        t = o["deal_terms"]
        if not t or day(o["created_date"]) < d or o["type"] != "new" or rng.random() > 0.4:
            continue
        for li in t["line_items"]:
            if li["sku"] == c.core_sku:
                li["sku"] = sku
                ids.append(o["id"])
    return ids[:80]


def churn_largest(c, d):
    """The largest live contract ends at the close of the month of d; contracts signed for later are dropped."""
    from world import months_between
    w = c.w
    live = [k for k in w["contracts"] if day(k["start_date"]) <= d <= day(k["end_date"])]
    if not live:
        return []
    k = max(live, key=lambda x: (c.to_home(x["annual_value"], x["currency"]), x["id"]))
    end = add_months(day(iso(d)[:8] + "01"), 1) - 1
    k["end_date"] = iso(end)
    k["renewal_date"] = iso(end + 1)
    k["term_months"] = months_between(day(k["start_date"]), end)
    k["status"] = "churned"
    a = c.acct[k["account_id"]]
    a["churn_date"] = iso(end)
    a["churn_reason"] = "Moved work in-house"
    a["type"] = "former_customer"
    gone = {x["id"] for x in w["contracts"] if x["account_id"] == a["id"] and day(x["start_date"]) > end}
    w["contracts"] = [x for x in w["contracts"] if x["id"] not in gone]
    c.contracts_by_acct[a["id"]] = [x for x in c.contracts_by_acct.get(a["id"], []) if x["id"] not in gone]
    w["amendments"] = [am for am in w["amendments"] if am["contract_id"] not in gone and
                       not (am["contract_id"] == k["id"] and day(am["effective_date"]) > end)]
    for kid in list(c.amends):
        c.amends[kid] = [am for am in c.amends[kid] if am in w["amendments"]]
    for o in w["opportunities"]:
        if o["contract_id"] in gone:
            o["contract_id"] = None
    if a["id"] in c.active_set:
        c.active_set.discard(a["id"])
        c.active_customers.remove(a["id"])
    return [k["id"], a["id"]]


def tariff_amendments(c, rng, d, e):
    w = c.w
    ids = []
    for k in sorted(w["contracts"], key=lambda x: x["id"]):
        from world import uplift_of
        if day(k["start_date"]) < d <= day(k["end_date"]) and rng.random() < 0.3 and not uplift_of(c, k) \
                and k["opportunity_id"]:   # a pre-history contract has no deal in deal-desk to amend
            from world import anniversary_on_or_after
            eff = anniversary_on_or_after(k, d + rng.randint(0, 80))
            if eff is None:
                continue
            am = {"id": c.nid("AM", 6), "contract_id": k["id"], "opportunity_id": k["opportunity_id"],
                  "effective_date": iso(eff), "annual_change": c.cents(k["annual_value"] * rng.uniform(-0.05, 0.08), k["currency"]),
                  "field_changes": {"reason": "tariff restructure"}, "document_id": None}
            w["amendments"].append(am)
            c.amends.setdefault(k["id"], []).append(am)
            ids.append(k["id"])
    return ids[:80]


def rename_stages(c, d, e):
    w = c.w
    ids = set()
    for ev in w["stage_events"]:
        if ev["stage"] in STAGE_RENAME and day(ev["entered_date"]) >= d:
            ev["stage"] = STAGE_RENAME[ev["stage"]]
            ids.add(ev["opportunity_id"])
    for o in w["opportunities"]:
        if o["stage"] in STAGE_RENAME:
            last = max(x["entered_date"] for x in w["stage_events"] if x["opportunity_id"] == o["id"])
            if day(last) >= d:
                o["stage"] = STAGE_RENAME[o["stage"]]
    old = [s for s in w["stages"] if s["name"] in STAGE_RENAME]
    n_closed = [s for s in w["stages"] if s["is_closed"]]
    new = []
    for s in old:
        s["valid_to"] = iso(d - 1)
        ns = dict(s)
        ns["name"] = STAGE_RENAME[s["name"]]
        ns["valid_from"] = e["date"]
        ns["valid_to"] = None
        ns["required_fields"] = list(s["required_fields"])
        new.append(ns)
    w["stages"] = old + new + n_closed
    for i, s in enumerate(w["stages"]):
        s["order"] = i + 1
    c.stage_alias = {s: STAGE_RENAME[s] for s in c.ladder if s in STAGE_RENAME}
    c.ladder = [STAGE_RENAME.get(s, s) for s in c.ladder]
    c.labels.update({s: s for s in c.ladder})
    return sorted(ids)[:80]
