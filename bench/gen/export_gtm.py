"""Exports for revops-icp-scoring and revops-territories (lane B1).

icp-scoring: customers.csv (accounts that became customers; status, churn reason, ARR outcome),
lost_deals.csv (lost new-logo deals at accounts that never became customers), prospects.csv (the world's
prospect list), config.json. territories: accounts.csv, reps.csv, history.csv, locks.csv, config.json (with the home currency).
Ground-truth fit labels are never written.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_common as ec  # noqa: E402
import export_pipeline as ep  # noqa: E402

ICP_SCRIPT = "skills/revops-icp-scoring/scripts/icp_score.py"
TR_SCRIPT = "skills/revops-territories/scripts/territories.py"
FIRMO = ["company", "domain", "industry", "sub_industry", "naics", "employees", "country", "state", "funding_stage",
         "company_type", "use_case", "tech_stack", "gtm_share_pct"]
FIRMO_FIELDS = {c: c for c in FIRMO}
CUST_FIELDS = {"account_id": "account_id", **FIRMO_FIELDS, "status": "status", "churn_reason": "churn_reason",
               "arr": "arr", "lifetime_revenue": "lifetime_revenue", "start_date": None, "sales_cycle_days": "sales_cycle_days"}
LOST_FIELDS = {"opportunity_id": "account_id", **FIRMO_FIELDS, "lost_reason": "lost_reason",
               "competitor": "competitor", "amount": "amount"}
PROS_FIELDS = {"prospect_id": "account_id", **FIRMO_FIELDS, "engagement": "engagement"}
REP_ROLES = ("ae", "am", "sales_manager")

TR_ACC_FIELDS = {"account_id": "account_id", "account_name": "name", "domain": "domain", "parent_id": "parent_id",
                 "owner": "owner", "employees": "employees", "annual_revenue": "revenue", "country": "country",
                 "state": "state", "postal_code": "zip", "metro": "metro", "time_zone": "time_zone",
                 "industry": "industry", "sub_industry": "sub_industry", "naics": "naics", "use_case": "use_case",
                 "company_type": "company_type", "funding_stage": "funding_stage", "open_pipeline": "pipeline",
                 "arr": "arr", "potential": "potential", "locked": "locked"}
TR_REP_FIELDS = {"rep": "rep", "role": "role", "segment": "segment", "start_date": "start_date", "quota": "quota",
                 "ote": "ote", "location": "location", "active": "active"}
TR_HIST_FIELDS = {"account_id": "account_id", "outcome": "outcome", "amount": "amount", "cycle_days": "cycle_days",
                  "close_date": "close_date", "rep": "rep"}
# territories reads locks.csv by its own fixed header list (no config columns), so the header stays canonical
TR_LOCK_FIELDS = {"account_id": None, "reason": None}


def _firmo(a):
    return {"company": a["name"], "domain": a["domain"], "industry": a["industry"], "sub_industry": a["sub_industry"],
            "naics": a["naics"], "employees": a["employees"], "country": a["country"], "state": a["state"],
            "funding_stage": a["funding_stage"], "company_type": a["company_type"], "use_case": a["use_case"],
            "tech_stack": a["tech_stack"], "gtm_share_pct": a["gtm_share_pct"]}


def _first_won_cycle(ix, world, acc_id):
    won = [o for o in world["opportunities"] if o["account_id"] == acc_id and o["status"] == "won"
           and o["close_date"] <= ix.as_of]
    if not won:
        return None
    o = min(won, key=lambda o: (o["close_date"], o["id"]))
    return (ec.d(o["close_date"]) - ec.d(o["created_date"])).days


def customers_rows(world, ix):
    arr = ec.arr_by_account(world, ix)
    rows = []
    for a in sorted(world["accounts"], key=lambda a: a["id"]):
        if not a["customer_since"] or a["customer_since"] > ix.as_of:
            continue
        churned = bool(a["churn_date"] and a["churn_date"] <= ix.as_of)
        cur, peak, _ = arr.get(a["id"], (None, None, None))
        life = sum(ix.to_home(o["amount"], o["currency"]) for o in world["opportunities"]
                   if o["account_id"] == a["id"] and o["status"] == "won" and o["close_date"] <= ix.as_of)
        rows.append({"account_id": a["id"], **_firmo(a), "status": "churned" if churned else "active",
                     "churn_reason": a["churn_reason"] if churned else None,
                     # churned, or a project client between engagements: its last annual value is the outcome
                     "arr": (peak if churned or not cur else cur), "lifetime_revenue": round(life, 2) or None,
                     "_currency": ix.home, "start_date": a["customer_since"],
                     "sales_cycle_days": _first_won_cycle(ix, world, a["id"])})
    return rows


def export_icp(world, root):
    sx = ec.SkillExport(world, "icp-scoring", root)
    ix, kinds = sx.ix, sx.kinds
    cust = customers_rows(world, ix)
    sx.write(ec.Table("customers.csv", list(CUST_FIELDS), cust, fields=CUST_FIELDS, dates=["start_date"],
                      money=["arr", "lifetime_revenue"], text=["company", "industry"],
                      trace={"column": "account_id", "collection": "accounts"}))
    customer_ids = {r["account_id"] for r in cust}
    lost = []
    for o in ep.visible_opps(ix, world):
        if o["status"] != "lost" or not o["new_logo"] or o["account_id"] in customer_ids:
            continue
        a = ix.acc[o["account_id"]]
        amt, cur = ep._amount(ix, kinds, o["amount"], o["currency"])
        lost.append({"opportunity_id": o["id"], **_firmo(a), "lost_reason": o["loss_reason"],
                     "competitor": o["competitor"], "amount": amt, "_currency": cur})
    sx.write(ec.Table("lost_deals.csv", list(LOST_FIELDS), lost, fields=LOST_FIELDS, money=["amount"],
                      text=["company", "lost_reason"],
                      trace={"column": "opportunity_id", "collection": "opportunities"}))
    pros = []
    for p in sorted(world["prospects"], key=lambda p: p["id"]):
        pros.append({"prospect_id": p["id"], "company": p["company"], "domain": p["domain"], "industry": p["industry"],
                     "sub_industry": p["sub_industry"], "naics": p["naics"], "employees": p["employees"],
                     "country": p["country"], "state": p["state"], "funding_stage": p["funding_stage"],
                     "company_type": p["company_type"], "use_case": p["use_case"], "tech_stack": p["tech_stack"],
                     "gtm_share_pct": p["gtm_share_pct"], "engagement": p["engagement"]})
    sx.write(ec.Table("prospects.csv", list(PROS_FIELDS), pros, fields=PROS_FIELDS, text=["company"],
                      trace={"column": "prospect_id", "collection": "prospects"}))
    sx.notes.append("lost_deals.csv holds lost new-logo deals at accounts that never became customers")
    # deal sizes are home-currency figures with no sign, except where the messy list mixes currencies in the column
    cfg = {} if "mixed_currency_column" in kinds else {"currency": world["company"]["home_currency"]}
    if sx.columns_map:
        cfg["columns"] = sx.config_columns()
    sx.write_json("config.json", cfg)
    args = ["--customers", "{data}/customers.csv", "--prospects", "{data}/prospects.csv",
            "--lost", "{data}/lost_deals.csv", "--config", "{data}/config.json", "--out", "{out}"]
    return sx.manifest({"main": ec.run_spec(ICP_SCRIPT, args)})


def fy_target(world):
    """Company-level bookings target for the next fiscal year, the one territories plans (period 'YYYY'), else
    the sum of its four quarterly targets, else None."""
    c = world["company"]
    label = str(int(ec.fiscal_quarter(ec.d(ec.as_of(world)), c["fy_start_month"]).split("-")[0]) + 1)
    company = [t for t in world["targets"] if t["metric"] == "bookings" and not t["owner_id"]]
    for t in company:
        if t["period"] == label:
            return t["target"]
    qs = [t["target"] for t in company if t["period"].startswith(label + "-Q")]
    return sum(qs) if len(qs) == 4 else None


def size_bands(world):
    """The company's own segments as territories size bands: size_labels = its segments smallest first, size_bands
    = the employee cut-offs between them (the lowest headcount of the next segment when the segments don't
    overlap, else the log-midpoint the profile implies), so peer groups carry the reps' segment names."""
    prof = world["company"].get("customer_profile") or {}
    segs = prof.get("segments") or []
    emps = {}
    for a in world["accounts"]:
        if a.get("employees") is not None and a.get("segment") in segs:
            emps.setdefault(a["segment"], []).append(a["employees"])
    if len(segs) < 2 or any(s not in emps for s in segs):
        return {}
    lo, hi = prof.get("employee_range") or (min(min(v) for v in emps.values()), max(max(v) for v in emps.values()))
    lo = max(lo, 1)
    cuts = []
    for i in range(len(segs) - 1):
        below, above = max(emps[segs[i]]), min(emps[segs[i + 1]])
        cuts.append(above if below < above else int(round(math.exp(math.log(lo) + (i + 1) / len(segs)
                                                                         * (math.log(hi) - math.log(lo))))))
    if cuts != sorted(cuts) or len(set(cuts)) != len(cuts):
        return {}
    return {"size_labels": list(segs), "size_bands": cuts}


def export_territories(world, root):
    sx = ec.SkillExport(world, "territories", root)
    ix, kinds = sx.ix, sx.kinds
    arr = ec.arr_by_account(world, ix)
    pipe = {}
    for o in ep.visible_opps(ix, world):
        if o["status"] == "open":
            pipe[o["account_id"]] = pipe.get(o["account_id"], 0.0) + ix.to_home(o["amount"], o["currency"])
    accs = []
    for a in sorted(world["accounts"], key=lambda a: a["id"]):
        if a["created_date"] > ix.as_of or a["type"] == "partner":
            continue
        accs.append({"account_id": a["id"], "account_name": a["name"], "domain": a["domain"], "parent_id": a["parent_id"],
                     "owner": ec.owner_label(ix, a["owner_id"]), "employees": a["employees"],
                     "annual_revenue": a["annual_revenue"], "country": a["country"], "state": a["state"],
                     "postal_code": a["postal_code"], "metro": a["metro"], "time_zone": a["time_zone"],
                     "industry": a["industry"], "sub_industry": a["sub_industry"], "naics": a["naics"],
                     "use_case": a["use_case"], "company_type": a["company_type"],
                     "funding_stage": a["funding_stage"], "open_pipeline": round(pipe.get(a["id"], 0.0), 2),
                     "arr": max(arr.get(a["id"], (0.0,))[0], 0.0), "potential": a["potential"],
                     "locked": "yes" if a["locked"] else "", "_currency": ix.home})
    sx.write(ec.Table("accounts.csv", list(TR_ACC_FIELDS), accs, fields=TR_ACC_FIELDS,
                      money=["annual_revenue", "open_pipeline", "arr", "potential"],
                      text=["account_name", "owner", "industry"],
                      trace={"column": "account_id", "collection": "accounts"}))
    owners = {a["owner_id"] for a in world["accounts"] if a["owner_id"]}
    reps = []
    for e in sorted(world["employees"], key=lambda e: e["id"]):
        if e["hire_date"] > ix.as_of:
            continue
        if not (e["role"] in REP_ROLES and e["quota_annual"] is not None) and e["id"] not in owners:
            continue
        reps.append({"rep": e["name"], "role": e["title"], "segment": e["segment"], "start_date": e["hire_date"],
                     "quota": e["quota_annual"], "ote": e["ote"], "location": e["location"],
                     "active": "yes" if ec.employee_active(ix, e) else "no", "_currency": ix.home, "_id": e["id"]})
    sx.write(ec.Table("reps.csv", list(TR_REP_FIELDS), reps, fields=TR_REP_FIELDS, dates=["start_date"],
                      money=["quota", "ote"], text=["rep", "role"],
                      trace={"column": "rep", "collection": "employees", "dup_ok": False,
                             "derived": "rep = employee name (owner_label)"}))
    hist = []
    for o in ep.visible_opps(ix, world):
        if o["status"] == "open" or o["close_date"] > ix.as_of:
            continue
        hist.append({"account_id": o["account_id"], "outcome": o["status"],
                     "amount": ix.to_home(o["amount"], o["currency"]),
                     "cycle_days": (ec.d(o["close_date"]) - ec.d(o["created_date"])).days,
                     "close_date": o["close_date"], "rep": ec.owner_label(ix, o["owner_id"]), "_currency": ix.home,
                     "_id": o["id"]})
    for a in sorted(world["accounts"], key=lambda a: a["id"]):
        if a["churn_date"] and a["churn_date"] <= ix.as_of:
            hist.append({"account_id": a["id"], "outcome": "churned", "amount": arr.get(a["id"], (0, 0))[1],
                         "cycle_days": None, "close_date": a["churn_date"], "rep": ec.owner_label(ix, a["owner_id"]),
                         "_currency": ix.home, "_id": a["id"]})
    sx.write(ec.Table("history.csv", list(TR_HIST_FIELDS), hist, fields=TR_HIST_FIELDS, dates=["close_date"],
                      money=["amount"], trace={"column": "account_id", "collection": "accounts", "dup_ok": False,
                                               "derived": "won/lost deals (opportunities) then churns (accounts)"}))
    locks = [{"account_id": a["id"], "reason": a["lock_reason"]} for a in sorted(world["accounts"], key=lambda a: a["id"])
             if a["locked"]]
    if locks:
        sx.write(ec.Table("locks.csv", list(TR_LOCK_FIELDS), locks, fields=TR_LOCK_FIELDS,
                          trace={"column": "account_id", "collection": "accounts", "dup_ok": False}))
    else:
        sx.notes.append("no locked accounts: --locks not passed (territories stops on a header-only locks file)")
    cfg = {"target": fy_target(world), **size_bands(world), "expected_attainment": None, "rep_attrition_pct": 0,
           "concentration_share": 40, "balance_on": "potential",
           # the amounts in accounts.csv and history.csv are home-currency figures with no sign: say which
           "currency": world["company"]["home_currency"]}
    if sx.columns_map:
        cfg["columns"] = sx.config_columns()
    sx.write_json("config.json", cfg)
    args = ["--accounts", "{data}/accounts.csv", "--reps", "{data}/reps.csv", "--history", "{data}/history.csv"]
    if locks:
        args += ["--locks", "{data}/locks.csv"]
    args += ["--config", "{data}/config.json", "--as-of", ix.as_of, "--out", "{out}"]
    return sx.manifest({"main": ec.run_spec(TR_SCRIPT, args)})


def export(world, root):
    return {"icp-scoring": export_icp(world, root), "territories": export_territories(world, root)}
