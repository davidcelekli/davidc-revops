"""Export for revops-crm-data-audit (lane B1).

Writes bench/data/<slug>/data-audit/: opportunities, accounts, contacts, contact_roles, fields, users, stages,
trusted_accounts (template columns from skills/revops-crm-data-audit/templates/) and config.json. Ground-truth
fields (account.fit, account.duplicate_of) are never written.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_common as ec  # noqa: E402
import export_pipeline as ep  # noqa: E402

DA_SCRIPT = "skills/revops-crm-data-audit/scripts/data_audit.py"
ACCOUNT_TYPE_TEXT = {"customer": "Customer", "prospect": "Prospect", "former_customer": "Former Customer",
                     "partner": "Partner"}

OPP_FIELDS = {"opportunity_id": "id", "opportunity_name": "name", "account_id": "account_id", "owner": "owner",
              "stage": "stage", "amount": "amount", "close_date": "close_date", "created_date": "created_date",
              "last_activity_date": "last_activity", "last_modified_date": "last_modified",
              "stage_entered_date": "stage_entered", "next_step": "next_step", "next_step_date": "next_step_date",
              "is_closed": "is_closed", "is_won": "is_won", "probability": "probability", "push_count": "push_count",
              "loss_reason": "loss_reason"}
ACC_FIELDS = {"account_id": "id", "account_name": "name", "website": "domain", "parent_id": "parent_id",
              "owner": "owner", "country": "country", "type": "lifecycle", "size_band": "size_band",
              "industry": None, "employees": "employees", "annual_revenue": "revenue", "created_date": "created_date"}
CON_FIELDS = {"contact_id": "id", "first_name": "first_name", "last_name": "last_name", "email": "email",
              "account_id": "account_id", "owner": "owner", "last_activity_date": "last_activity",
              "email_status": "email_status", "email_opt_out": None, "do_not_call": None,
              "created_date": "created_date"}
ROLE_FIELDS = {"opportunity_id": "opportunity_id", "contact_id": "contact_id", "role": "role"}
FIELD_FIELDS = {"object": "object", "field": "field", "label": "label", "type": "type", "required": "required",
                "created_date": "created_date", "picklist_values": "picklist_values", "fill_rate": "fill_rate",
                "owner": "owner", "source_system": "source_system", "used_in_reports": "used_in",
                "definition": "definition"}
USER_FIELDS = {"user_id": "id", "name": "name", "active": "active", "role": "role"}
STAGE_FIELDS = {"stage": "stage", "order": "order", "probability": "probability", "is_closed": "is_closed",
                "is_won": "is_won", "required_fields": "required_fields"}
TRUSTED_FIELDS = {"account_id": "account_id", "domain": "domain", "industry": "industry", "employees": "employees",
                  "country": "country"}


def _last_stage_entry(ix, opp_id):
    evs = [e for e in ix.stage_events.get(opp_id, []) if e["entered_date"] <= ix.as_of]
    return evs[-1]["entered_date"] if evs else None


def export_data_audit(world, root):
    sx = ec.SkillExport(world, "data-audit", root)
    ix, kinds = sx.ix, sx.kinds
    opps = ep.visible_opps(ix, world)
    rows = []
    for o in opps:
        amt, cur = ep._amount(ix, kinds, o["amount"], o["currency"])
        rows.append({"opportunity_id": o["id"], "opportunity_name": o["name"], "account_id": o["account_id"],
                     "owner": ec.owner_label(ix, o["owner_id"]), "stage": ec.stage_label(world, o["stage"]),
                     "amount": amt, "_currency": cur, "close_date": o["close_date"], "created_date": o["created_date"],
                     "last_activity_date": o["last_activity_date"], "last_modified_date": o["last_modified_date"],
                     "stage_entered_date": _last_stage_entry(ix, o["id"]), "next_step": o["next_step"],
                     "next_step_date": o["next_step_date"], "is_closed": o["status"] != "open",
                     "is_won": o["status"] == "won", "probability": o["probability"],
                     "push_count": ep.push_count(ix, o["id"]), "loss_reason": o["loss_reason"]})
    sx.write(ec.Table("opportunities.csv", list(OPP_FIELDS), rows, fields=OPP_FIELDS,
                      dates=["close_date", "created_date", "last_activity_date", "last_modified_date",
                             "stage_entered_date", "next_step_date"], money=["amount"],
                      text=["opportunity_name", "owner", "next_step"],
                      trace={"column": "opportunity_id", "collection": "opportunities"}, instruction_col="next_step"))
    accs = []
    for a in sorted(world["accounts"], key=lambda a: a["id"]):
        if a["created_date"] > ix.as_of:
            continue
        accs.append({"account_id": a["id"], "account_name": a["name"], "website": a["website"] or a["domain"],
                     "parent_id": a["parent_id"], "owner": ec.owner_label(ix, a["owner_id"]), "country": a["country"],
                     "type": ACCOUNT_TYPE_TEXT.get(a["type"], a["type"]), "size_band": a["size_band"],
                     "industry": a["industry"], "employees": a["employees"], "annual_revenue": a["annual_revenue"],
                     "_currency": ix.home, "created_date": a["created_date"]})
    sx.write(ec.Table("accounts.csv", list(ACC_FIELDS), accs, fields=ACC_FIELDS, dates=["created_date"],
                      money=["annual_revenue"], text=["account_name", "owner", "industry"],
                      trace={"column": "account_id", "collection": "accounts"}))
    cons = []
    for c in sorted(world["contacts"], key=lambda c: c["id"]):
        if c["created_date"] > ix.as_of:
            continue
        cons.append({"contact_id": c["id"], "first_name": c["first_name"], "last_name": c["last_name"],
                     "email": c["email"], "account_id": c["account_id"], "owner": ec.owner_label(ix, c["owner_id"]),
                     "last_activity_date": c["last_activity_date"], "email_status": c["email_status"],
                     "email_opt_out": c["email_opt_out"], "do_not_call": c["do_not_call"],
                     "created_date": c["created_date"]})
    sx.write(ec.Table("contacts.csv", list(CON_FIELDS), cons, fields=CON_FIELDS,
                      dates=["last_activity_date", "created_date"], text=["first_name", "last_name", "owner"],
                      trace={"column": "contact_id", "collection": "contacts"}))
    ids = {o["id"] for o in opps}
    roles = [{"opportunity_id": r["opportunity_id"], "contact_id": r["contact_id"], "role": r["role"]}
             for r in sorted(world["contact_roles"], key=lambda r: (r["opportunity_id"], r["contact_id"], r["role"]))
             if r["opportunity_id"] in ids]
    sx.write(ec.Table("contact_roles.csv", list(ROLE_FIELDS), roles, fields=ROLE_FIELDS,
                      trace={"column": "opportunity_id", "collection": "contact_roles", "dup_ok": False}))
    flds = [{"object": f["object"], "field": f["field"], "label": f["label"], "type": f["type"],
             "required": f["required"], "created_date": f["created_date"], "picklist_values": f["picklist_values"],
             "fill_rate": f["fill_rate"], "owner": f["owner"], "source_system": f["source_system"],
             "used_in_reports": f["used_in_reports"], "definition": f["definition"],
             "_id": f"{f['object']}.{f['field']}"}
            for f in sorted(world["crm_fields"], key=lambda f: (f["object"], f["field"]))]
    sx.write(ec.Table("fields.csv", list(FIELD_FIELDS), flds, fields=FIELD_FIELDS, dates=["created_date"],
                      trace={"column": "field", "collection": "crm_fields", "dup_ok": False}))
    users = [{"user_id": e["id"], "name": e["name"], "active": "true" if ec.employee_active(ix, e) else "false",
              "role": e["title"]} for e in sorted(world["employees"], key=lambda e: e["id"])
             if e["hire_date"] <= ix.as_of]
    sx.write(ec.Table("users.csv", list(USER_FIELDS), users, fields=USER_FIELDS,
                      trace={"column": "user_id", "collection": "employees", "dup_ok": False}))
    stages = [{"stage": ec.stage_label(world, s["name"]), "order": s["order"], "probability": s["probability"],
               "is_closed": s["is_closed"], "is_won": s["is_won"], "required_fields": s["required_fields"]}
              for s in sorted(world["stages"], key=lambda s: s["order"])]
    sx.write(ec.Table("stages.csv", list(STAGE_FIELDS), stages, fields=STAGE_FIELDS,
                      trace={"column": "stage", "collection": "stages", "dup_ok": False}))
    trusted = [{"account_id": a["id"], "domain": a["trusted"]["domain"], "industry": a["trusted"]["industry"],
                "employees": a["trusted"]["employees"], "country": a["trusted"]["country"]}
               for a in sorted(world["accounts"], key=lambda a: a["id"]) if a.get("trusted")]
    files = ["opportunities", "accounts", "contacts", "contact_roles", "fields", "users", "stages"]
    if trusted:
        sx.write(ec.Table("trusted_accounts.csv", list(TRUSTED_FIELDS), trusted, fields=TRUSTED_FIELDS,
                          trace={"column": "account_id", "collection": "accounts", "dup_ok": False}))
        files.append("trusted")
    cfg = {"stage_order": ec.open_stage_labels(world), "stage_values": ec.stage_values(world)}
    free = world["company"].get("free_mail_domains") or []
    if free:
        cfg["free_mail_domains"] = sorted(free)
    if sx.columns_map:
        cfg["columns"] = sx.config_columns()
    sx.write_json("config.json", cfg)
    flag = {"opportunities": "--opportunities", "accounts": "--accounts", "contacts": "--contacts",
            "contact_roles": "--contact-roles", "fields": "--fields", "users": "--users", "stages": "--stages",
            "trusted": "--trusted"}
    fname = {"trusted": "trusted_accounts"}
    args = []
    for f in files:
        args += [flag[f], "{data}/" + fname.get(f, f) + ".csv"]
    args += ["--config", "{data}/config.json", "--as-of", ix.as_of, "--out", "{out}"]
    return sx.manifest({"main": ec.run_spec(DA_SCRIPT, args)})


def export(world, root):
    return {"data-audit": export_data_audit(world, root)}
