#!/usr/bin/env python3.11
"""Optional, non-gating: write a gradia enterprise-twin.v1 spec from one bench world.
Credit: Gradia (https://www.gradiahq.com), an independent AI research lab; its evaluation harness is called by path, no code copied.

    python3.11 bench/twin_export.py --world bench/worlds/<slug>/world.json --out <fresh>.json

Principals: employees, contacts and one service principal for the agent. Apps: crm, email, meeting.
Records: accounts and opportunities (crm), email-thread messages (email), calls (meeting); synthetic
source mode, reproducible posture, as_of = the world's as-of day at 23:59:59Z. gradia's own pydantic
model (gradia.twins.spec.EnterpriseTwinSpec) validates the result before it is written.
Needs Python 3.11 with pydantic and gradia-main; otherwise prints {"skipped": reason} and exits 0.
Imports gradia by path with bytecode writing off; writes nothing in gradia-main.
"""
import argparse
import json
import os
import sys

GRADIA = os.environ.get("GRADIA_HOME", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gradia-main"))


def skip(reason):
    print(json.dumps({"skipped": reason}))
    return 0


def ts(day, end=False):
    return f"{day}T{'23:59:59' if end else '12:00:00'}Z"


def build(world):
    c = world["company"]
    slug = c.get("slug") or c["domain"].split(".")[0]
    principals = [{"principal_id": "agent.bench", "kind": "service", "display_name": "Bench agent"}]
    for e in sorted(world.get("employees", []), key=lambda e: e["id"]):
        principals.append({"principal_id": f"emp.{e['id']}", "display_name": e["name"], "address": e.get("email"),
                           "roles": [e.get("role") or "staff"]})
    for k in sorted(world.get("contacts", []), key=lambda k: k["id"]):
        principals.append({"principal_id": f"con.{k['id']}", "display_name": f"{k['first_name']} {k['last_name']}",
                           "address": k.get("email"), "roles": [k.get("persona") or "contact"]})
    known = {p["principal_id"] for p in principals}
    apps = [{"app_id": "crm", "kind": "crm", "display_name": "CRM", "source_system": f"bench:{slug}",
             "read_capabilities": ["accounts", "opportunities"]},
            {"app_id": "email", "kind": "email", "display_name": "Email", "source_system": f"bench:{slug}",
             "read_capabilities": ["threads"]},
            {"app_id": "meeting", "kind": "meeting", "display_name": "Calls", "source_system": f"bench:{slug}",
             "read_capabilities": ["notes"]}]
    as_of = c["as_of"]
    records = []

    def emp(eid):
        return f"emp.{eid}" if eid and f"emp.{eid}" in known else None

    for a in sorted(world.get("accounts", []), key=lambda a: a["id"]):
        records.append({"record_id": f"crm.account.{a['id']}", "source_record_id": a["id"], "app_id": "crm",
                        "object_kind": "account", "event_ts": ts(min(a["created_date"], as_of)),
                        "actor_id": emp(a.get("owner_id")), "viewer_principal_ids": ["*"],
                        "payload": {k: a.get(k) for k in ("name", "domain", "industry", "segment", "country",
                                                          "employees")}})
    for o in sorted(world.get("opportunities", []), key=lambda o: o["id"]):
        records.append({"record_id": f"crm.opportunity.{o['id']}", "source_record_id": o["id"], "app_id": "crm",
                        "object_kind": "opportunity", "event_ts": ts(min(o["created_date"], as_of)),
                        "actor_id": emp(o.get("owner_id")), "viewer_principal_ids": ["*"],
                        "parent_record_id": f"crm.account.{o['account_id']}",
                        "payload": {k: o.get(k) for k in ("name", "amount", "currency", "close_date",
                                                          "forecast_category", "next_step")}})
    for t in sorted(world.get("email_threads", []), key=lambda t: t["id"]):
        for i, m in enumerate(t.get("messages", []), 1):
            day = str(m.get("date") or m.get("sent_at") or as_of)[:10]
            records.append({"record_id": f"email.{t['id']}.{i}", "source_record_id": f"{t['id']}.{i}",
                            "app_id": "email", "object_kind": "message", "event_ts": ts(min(day, as_of)),
                            "thread_id": t["id"], "viewer_principal_ids": ["*"],
                            "payload": {"subject": m.get("subject"), "body": m.get("body")}})
    for k in sorted(world.get("calls", []), key=lambda k: k.get("id", "")):
        day = str(k.get("call_date") or as_of)[:10]
        cid = k.get("id") or f"call-{day}"
        records.append({"record_id": f"meeting.{cid}", "source_record_id": cid, "app_id": "meeting",
                        "object_kind": "call", "event_ts": ts(min(day, as_of)), "viewer_principal_ids": ["*"],
                        "payload": {"account_id": k.get("account_id"), "facts": len(k.get("facts", []))}})
    return {"schema_version": "enterprise-twin.v1", "twin_id": f"revops-bench.{slug}", "source_mode": "synthetic",
            "certification_posture": "reproducible", "as_of": ts(as_of, end=True), "agent_principal_id": "agent.bench",
            "principals": principals, "apps": apps, "records": records, "approved_by": "revops bench (synthetic data)",
            "minimization_record": "Fictional synthetic company; no personal data; *.example domains only."}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Export a bench world as a gradia enterprise-twin.v1 spec (optional)")
    ap.add_argument("--world", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if sys.version_info < (3, 11):
        return skip("needs Python 3.11+")
    sys.dont_write_bytecode = True
    sys.path.insert(0, GRADIA)
    try:
        from gradia.twins.spec import EnterpriseTwinSpec  # noqa: PLC0415
    except Exception as e:  # pydantic or gradia missing: optional export
        return skip(f"gradia twin model not importable ({type(e).__name__})")
    if os.path.exists(a.out):
        print(json.dumps({"error": f"{a.out} exists; use a fresh path"}))
        return 2
    with open(a.world, encoding="utf-8") as fh:
        spec = EnterpriseTwinSpec.model_validate(build(json.load(fh)))
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(spec.model_dump(mode="json"), sort_keys=True, indent=1) + "\n")
    print(json.dumps({"out": a.out, "records": len(spec.records), "principals": len(spec.principals),
                      "digest": spec.digest}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
