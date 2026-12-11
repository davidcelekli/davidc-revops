"""Exports for revops-pipeline-health-forecast and revops-stage-conversion (lane B1).

Writes bench/data/<slug>/pipeline-forecast/ (opportunities, stage_history, snapshots, close_date_history,
targets, forecast_calls, config.json) and bench/data/<slug>/deal-journeys/ (opportunities, stage_history,
activities, contact_roles, config.json). Columns are the skills' templates/; every row carries a world id.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_common as ec  # noqa: E402

PF_SCRIPT = "skills/revops-pipeline-health-forecast/scripts/pipeline_forecast.py"
DJ_SCRIPT = "skills/revops-stage-conversion/scripts/deal_journeys.py"
CATEGORY_TEXT = {"pipeline": "Pipeline", "best_case": "Best Case", "commit": "Commit", "closed": "Closed",
                 "omitted": "Omitted"}
TYPE_TEXT = {"new": "New business", "expansion": "Expansion", "renewal": "Renewal"}
NO_TYPE_FINDINGS = ("no_type_column", "type_not_assessed")

PF_OPP_FIELDS = {"opportunity_id": "id", "account": "account", "owner": "owner", "segment": "segment",
                 "amount": "amount", "stage": "stage", "status": "status", "loss_reason": "loss_reason",
                 "forecast_category": "forecast_category", "probability": "probability", "created_date": "created",
                 "close_date": "close_date", "original_close_date": "original_close_date",
                 "push_count": "push_count", "next_step": "next_step", "next_step_date": "next_step_date",
                 "next_meeting_date": "next_meeting", "last_activity_date": "last_activity",
                 "contact_role": "contact_role", "decision_maker": "decision_maker", "source": "source",
                 "competitor": "competitor", "currency": "currency"}
PF_STAGE_FIELDS = {"opportunity_id": "id", "stage": "stage", "entered_date": "entered"}
PF_SNAP_FIELDS = {"snapshot_date": "snapshot_date", "opportunity_id": "id", "amount": "amount", "stage": "stage",
                  "status": "status", "forecast_category": "forecast_category", "close_date": "close_date"}
PF_CDH_FIELDS = {"opportunity_id": "id", "changed_at": "changed_at", "close_date": "close_date",
                 "push_reason": "push_reason"}
PF_TARGET_FIELDS = {"period": "period", "owner": "owner", "target": "target"}
PF_CALL_FIELDS = {"period": "period", "owner": "owner", "call_date": "call_date", "forecast": "forecast",
                  "actual": "actual"}

DJ_OPP_FIELDS = {"opportunity_id": "id", "account_id": "account", "type": "type", "segment": "segment",
                 "owner": "owner", "amount": "amount", "created_date": "created", "close_date": "close",
                 "stage": "stage", "status": "status"}
DJ_STAGE_FIELDS = {"opportunity_id": "id", "stage": "stage", "entered_date": "entered"}
DJ_ACT_FIELDS = {"opportunity_id": "id", "account_id": "account", "date": "date", "type": "type",
                 "direction": "direction", "contact_id": "contact"}
DJ_ROLE_FIELDS = {"opportunity_id": "id", "contact_id": "contact", "role": "role"}


def _amount(ix, kinds, amount, currency):
    """(value, currency written): home currency unless the messy list mixes currencies in the column."""
    if "mixed_currency_column" in kinds:
        return amount, currency
    return ix.to_home(amount, currency), ix.home


def push_count(ix, opp_id):
    return sum(1 for c in ix.cd_changes.get(opp_id, [])
               if c["changed_at"] <= ix.as_of and c["close_date"] > c["from_close_date"])


def visible_opps(ix, world):
    return [o for o in sorted(world["opportunities"], key=lambda o: o["id"]) if o["created_date"] <= ix.as_of]


def export_pipeline_forecast(world, root):
    sx = ec.SkillExport(world, "pipeline-forecast", root)
    ix, kinds = sx.ix, sx.kinds
    opps = visible_opps(ix, world)
    ids = {o["id"] for o in opps}
    rows = []
    for o in opps:
        amt, cur = _amount(ix, kinds, o["amount"], o["currency"])
        roles = sorted({r["role"] for r in ix.roles.get(o["id"], [])})
        rows.append({"opportunity_id": o["id"], "account": ec.account_label(ix, o["account_id"]),
                     "owner": ec.owner_label(ix, o["owner_id"]), "segment": o["segment"], "amount": amt,
                     "_currency": cur, "stage": ec.stage_label(world, o["stage"]), "status": o["status"],
                     "loss_reason": o["loss_reason"], "forecast_category": CATEGORY_TEXT.get(o["forecast_category"]),
                     "probability": o["probability"], "created_date": o["created_date"],
                     "close_date": o["close_date"], "original_close_date": o["original_close_date"],
                     "push_count": push_count(ix, o["id"]), "next_step": o["next_step"],
                     "next_step_date": o["next_step_date"], "next_meeting_date": o["next_meeting_date"],
                     "last_activity_date": o["last_activity_date"], "contact_role": "; ".join(roles),
                     "decision_maker": ec.contact_name(ix, o["decision_maker_id"]), "source": o["source"],
                     "competitor": o["competitor"], "currency": cur})
    cols = list(PF_OPP_FIELDS)
    sx.write(ec.Table("opportunities.csv", cols, rows, fields=PF_OPP_FIELDS,
                      dates=["created_date", "close_date", "original_close_date", "next_step_date",
                             "next_meeting_date", "last_activity_date"], money=["amount"],
                      text=["account", "owner", "segment", "next_step", "source"],
                      trace={"column": "opportunity_id", "collection": "opportunities"},
                      instruction_col="next_step"))
    hist = [{"opportunity_id": e["opportunity_id"], "stage": ec.stage_label(world, e["stage"]),
             "entered_date": e["entered_date"]}
            for e in sorted(world["stage_events"], key=lambda e: (e["opportunity_id"], e["entered_date"]))
            if e["opportunity_id"] in ids and e["entered_date"] <= ix.as_of]
    sx.write(ec.Table("stage_history.csv", list(PF_STAGE_FIELDS), hist, fields=PF_STAGE_FIELDS,
                      dates=["entered_date"], trace={"column": "opportunity_id", "collection": "stage_events",
                                                     "dup_ok": False}))
    snaps = []
    for s in sorted(world["snapshots"], key=lambda s: (s["snapshot_date"], s["opportunity_id"])):
        if s["snapshot_date"] > ix.as_of or s["opportunity_id"] not in ids:
            continue
        o = ix.opp[s["opportunity_id"]]
        amt, cur = _amount(ix, kinds, s["amount"], o["currency"])
        snaps.append({"snapshot_date": s["snapshot_date"], "opportunity_id": s["opportunity_id"], "amount": amt,
                      "_currency": cur, "stage": ec.stage_label(world, s["stage"]), "status": s["status"],
                      "forecast_category": CATEGORY_TEXT.get(s["forecast_category"]), "close_date": s["close_date"]})
    sx.write(ec.Table("snapshots.csv", list(PF_SNAP_FIELDS), snaps, fields=PF_SNAP_FIELDS,
                      dates=["snapshot_date", "close_date"], money=["amount"],
                      trace={"column": "opportunity_id", "collection": "snapshots", "dup_ok": False}))
    cdh = [{"opportunity_id": c["opportunity_id"], "changed_at": c["changed_at"], "close_date": c["close_date"],
            "push_reason": c["push_reason"]}
           for c in sorted(world["close_date_changes"], key=lambda c: (c["opportunity_id"], c["changed_at"]))
           if c["opportunity_id"] in ids and c["changed_at"] <= ix.as_of]
    sx.write(ec.Table("close_date_history.csv", list(PF_CDH_FIELDS), cdh, fields=PF_CDH_FIELDS,
                      dates=["changed_at", "close_date"], text=["push_reason"],
                      trace={"column": "opportunity_id", "collection": "close_date_changes", "dup_ok": False}))
    targets = [{"period": t["period"], "owner": ec.owner_label(ix, t["owner_id"]),
                "target": ix.to_home(t["target"], t["currency"] or ix.home), "_currency": ix.home}
               for t in sorted(world["targets"], key=lambda t: (t["period"], t["owner_id"] or ""))
               if t["metric"] == "bookings"]
    sx.write(ec.Table("targets.csv", list(PF_TARGET_FIELDS), targets, fields=PF_TARGET_FIELDS, money=["target"],
                      trace={"column": "period", "collection": "targets", "dup_ok": False}))
    calls = [{"period": c["period"], "owner": ec.owner_label(ix, c["owner_id"]), "call_date": c["call_date"],
              "forecast": c["forecast"], "actual": c["actual"], "_currency": ix.home}
             for c in sorted(world["forecast_calls"], key=lambda c: (c["period"], c["owner_id"] or "", c["call_date"]))
             if c["owner_id"] and c["call_date"] <= ix.as_of]
    if any(not c["owner_id"] for c in world["forecast_calls"]):
        sx.notes.append("team-level forecast calls (no owner) left out: the skill scores calls per rep")
    sx.write(ec.Table("forecast_calls.csv", list(PF_CALL_FIELDS), calls, fields=PF_CALL_FIELDS,
                      dates=["call_date"], money=["forecast", "actual"],
                      trace={"column": "period", "collection": "forecast_calls", "dup_ok": False}))
    cfg = {"fiscal_year_start_month": world["company"]["fy_start_month"], "stage_order": ec.open_stage_labels(world)}
    if sx.columns_map:
        cfg["columns"] = sx.config_columns()
    sx.write_json("config.json", cfg)
    args = ["--opportunities", "{data}/opportunities.csv", "--targets", "{data}/targets.csv",
            "--stage-history", "{data}/stage_history.csv", "--snapshots", "{data}/snapshots.csv",
            "--close-date-history", "{data}/close_date_history.csv", "--forecast-calls", "{data}/forecast_calls.csv",
            "--as-of", ix.as_of, "--fiscal-year-start", str(world["company"]["fy_start_month"]),
            "--config", "{data}/config.json", "--out", "{out}"]
    return sx.manifest({"main": ec.run_spec(PF_SCRIPT, args)})


def export_deal_journeys(world, root):
    sx = ec.SkillExport(world, "deal-journeys", root)
    ix, kinds = sx.ix, sx.kinds
    opps = visible_opps(ix, world)
    ids = {o["id"] for o in opps}
    drop_type = ec.has_plant(world, "deal-journeys", NO_TYPE_FINDINGS)
    rows = []
    for o in opps:
        amt, cur = _amount(ix, kinds, o["amount"], o["currency"])
        rows.append({"opportunity_id": o["id"], "account_id": o["account_id"], "type": TYPE_TEXT[o["type"]],
                     "segment": o["segment"], "owner": ec.owner_label(ix, o["owner_id"]), "amount": amt,
                     "_currency": cur, "created_date": o["created_date"], "close_date": o["close_date"],
                     "stage": ec.stage_label(world, o["stage"]), "status": o["status"]})
    cols = [c for c in DJ_OPP_FIELDS if not (drop_type and c == "type")]
    if drop_type:
        sx.notes.append("type column left out (hard case: conversion by type must be 'not assessed')")
    sx.write(ec.Table("opportunities.csv", cols, rows, fields=DJ_OPP_FIELDS, dates=["created_date", "close_date"],
                      money=["amount"], text=["segment", "owner"],
                      trace={"column": "opportunity_id", "collection": "opportunities"}))
    hist = [{"opportunity_id": e["opportunity_id"], "stage": ec.stage_label(world, e["stage"]),
             "entered_date": e["entered_date"]}
            for e in sorted(world["stage_events"], key=lambda e: (e["opportunity_id"], e["entered_date"]))
            if e["opportunity_id"] in ids and e["entered_date"] <= ix.as_of]
    sx.write(ec.Table("stage_history.csv", list(DJ_STAGE_FIELDS), hist, fields=DJ_STAGE_FIELDS,
                      dates=["entered_date"], trace={"column": "opportunity_id", "collection": "stage_events",
                                                     "dup_ok": False}))
    acts = [{"opportunity_id": a["opportunity_id"] or "", "account_id": a["account_id"], "date": a["date"],
             "type": a["type"], "direction": a["direction"], "contact_id": a["contact_id"], "_id": a["id"]}
            for a in sorted(world["activities"], key=lambda a: (a["date"], a["id"]))
            if a["date"] <= ix.as_of and (not a["opportunity_id"] or a["opportunity_id"] in ids)]
    sx.write(ec.Table("activities.csv", list(DJ_ACT_FIELDS), acts, fields=DJ_ACT_FIELDS, dates=["date"],
                      trace={"column": "opportunity_id", "collection": "activities", "dup_ok": False,
                             "derived": "row order = world activities sorted by (date, id); blank id = account-only"}))
    roles = [{"opportunity_id": r["opportunity_id"], "contact_id": r["contact_id"], "role": r["role"]}
             for r in sorted(world["contact_roles"], key=lambda r: (r["opportunity_id"], r["contact_id"], r["role"]))
             if r["opportunity_id"] in ids]
    sx.write(ec.Table("contact_roles.csv", list(DJ_ROLE_FIELDS), roles, fields=DJ_ROLE_FIELDS,
                      trace={"column": "opportunity_id", "collection": "contact_roles", "dup_ok": False}))
    cfg = {"fiscal_year_start_month": world["company"]["fy_start_month"], "stage_order": ec.open_stage_labels(world),
           "stage_values": ec.stage_values(world)}
    if sx.columns_map:
        cfg["columns"] = sx.config_columns()
    sx.write_json("config.json", cfg)
    args = ["--opportunities", "{data}/opportunities.csv", "--stage-history", "{data}/stage_history.csv",
            "--activities", "{data}/activities.csv", "--contact-roles", "{data}/contact_roles.csv",
            "--config", "{data}/config.json", "--as-of", ix.as_of, "--out", "{out}"]
    return sx.manifest({"main": ec.run_spec(DJ_SCRIPT, args)})


def export(world, root):
    """{skill: manifest entry} for both skills; root = bench/data/<slug>."""
    return {"pipeline-forecast": export_pipeline_forecast(world, root),
            "deal-journeys": export_deal_journeys(world, root)}
