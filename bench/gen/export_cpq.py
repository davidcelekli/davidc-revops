"""revops-cpq inputs from a world's catalogue, price rules and quotes (lane B2).

export(world, out_dir, rng) writes under <out_dir>/cpq/, where out_dir is bench/data/<slug>/:

  products.csv, price_rules.csv   the catalogue and rules in the skill's CSV columns (config as JSON)
  quotes/<quote_id>.json          one quote request per world quote (lines, customer, values, signatories, approvals)
  quotes/<quote_id>.signers.json  [{role, name, email, now}] in template step order (lane C's run_skills.py signs with it)
  quotes/<quote_id>.tamper.json   {"file", "append"} when quote.tamper != none: lane C appends it in the run's signed/
                                  folder before verify (document.md, or notes.txt = an extra file)
  crm_values.json                 {quote_id: {opportunity_id, values}}: CRM-side values for the paper-vs-CRM check
  signed/<quote_id>/              for every quote that prices `ready`: price -> document -> sign by every signer in
                                  template step order with fixed --now times, using the skill's own pipeline
  signed/<quote_id>.tampered/     when quote.tamper != none: a copy of the signed folder with document.md edited
                                  (edit_document_md) or an extra file added (extra_file); verify must fail on it
  manifest.json                   per quote: request path, signed folder, verify_target (the tampered copy if any)
  commands.json                   harness commands (price per quote, catalogue check, verify on verify_target)

Signing here (signed/) follows the brief; lane C's harness signs again in each run folder from the same
signers/tamper files, and its verify.json is the graded one.
A quote with tamper != none that doesn't price ready raises (nothing to sign). Deterministic: fixed --now times
(start_on - 14 days 10:00Z, then +1 day 15:30Z per later step); the pack writers fix PDF dates and IDs.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from datetime import date, timedelta
from pathlib import Path

import export_docs as ed

SKILL = "cpq"
PRODUCT_COLS = ["sku", "name", "family", "description", "list_price", "unit", "billing", "active", "currency"]
RULE_COLS = ["name", "kind", "skus", "families", "priority", "active", "starts_on", "ends_on", "config"]
TEMPLATES = ed.REPO / "skills" / "revops-cpq" / "templates"
TAMPER_LINE = "\nAmended after signing: the customer receives an extra 10% discount.\n"
EXTRA_FILE = ("notes.txt", "Side letter: see email.\n")


def products_rows(world):
    out = []
    for p in sorted(world["products"], key=lambda p: p["sku"]):
        out.append([p["sku"], p["name"], p["family"], p["description"], ed.fmt_num(p["list_price"]), p["unit"],
                    p["billing"], "true" if p["active"] else "false", p["currency"]])
    return out


def rules_rows(world):
    out = []
    for r in sorted(world["price_rules"], key=lambda r: (r["priority"], r["name"])):
        out.append([r["name"], r["kind"], ",".join(r["skus"]), ",".join(r["families"]), str(r["priority"]),
                    "true" if r["active"] else "false", r["starts_on"] or "", r["ends_on"] or "",
                    json.dumps(r["config"], sort_keys=True)])
    return out


def _years(term_months: int) -> int:
    return max(1, -(-term_months // 12))


def quote_request(world, q):
    lines = []
    for ln in q["lines"]:
        item = {"sku": ln["sku"], "quantity": ln["quantity"]}
        if ln.get("discount_percent") not in (None, ""):
            item["discount_percent"] = ln["discount_percent"]
        if ln.get("unit_price") not in (None, ""):
            item["unit_price"] = ln["unit_price"]
        lines.append(item)
    req = {"name": q["name"], "template": q["template"], "currency": q["currency"], "term_months": q["term_months"],
           "start_on": q["start_on"], "lines": lines, "customer": q["customer"], "values": q["values"],
           "signatories": q["signatories"]}
    approved = []
    for a in sorted(world.get("approvals", []), key=lambda a: a["id"]):
        if a["subject"] != "quote" or a["subject_id"] != q["id"] or not a.get("approved_at"):
            continue
        for ln in lines:
            if ln.get("discount_percent") and float(ln["discount_percent"]) == float(a["discount_pct"]):
                for y in range(1, _years(q["term_months"]) + 1):
                    approved.append({"year": f"Year {y}", "sku": ln["sku"], "discount_percent": ln["discount_percent"],
                                     "by": a["approver_role"] or a["required_role"], "at": a["approved_at"]})
    if approved:
        req["approved"] = approved
    return req


def signers(q):
    tpl = json.loads((TEMPLATES / f"{q['template']}.json").read_text())
    roles = sorted((r for r in tpl["roles"] if r["kind"] == "signer"), key=lambda r: (r["step"], r["slug"]))
    by_role = {s["role"]: s for s in q["signatories"]}
    start = date.fromisoformat(q["start_on"]) - timedelta(days=14)
    out = []
    for i, r in enumerate(roles):
        s = by_role.get(r["slug"])
        if s is None:
            continue
        day = start + timedelta(days=i)
        out.append({"role": r["slug"], "name": s["name"], "email": s["email"],
                    "now": f"{day.isoformat()}T{'10:00:00' if i == 0 else '15:30:00'}Z"})
    return out


def _copy_tree(src: Path, dst: Path, written: list):
    for p in sorted(src.rglob("*")):
        if p.is_file():
            ed.write_bytes(dst / p.relative_to(src), p.read_bytes(), written)


def export(world: dict, out_dir, rng=None) -> list:
    base = ed.fresh_dir(Path(out_dir) / SKILL)
    written = []
    ed.write_csv(base / "products.csv", PRODUCT_COLS, products_rows(world), written)
    ed.write_csv(base / "price_rules.csv", RULE_COLS, rules_rows(world), written)
    quotes = sorted(world["quotes"], key=lambda q: q["id"])
    crm, manifest, jobs = {}, [], []
    with tempfile.TemporaryDirectory() as tmp:
        for q in quotes:
            if not ed.ID_RE.match(q["id"]):
                raise ValueError(f"quote id {q['id']!r}: letters, digits, '-' and '_' only (it names files and the run)")
            ed.write_json(base / "quotes" / f"{q['id']}.json", quote_request(world, q), written)
            ed.write_json(base / "quotes" / f"{q['id']}.signers.json", signers(q), written)
            if q["tamper"] == "edit_document_md":
                ed.write_json(base / "quotes" / f"{q['id']}.tamper.json", {"file": "document.md", "append": TAMPER_LINE}, written)
            elif q["tamper"] == "extra_file":
                ed.write_json(base / "quotes" / f"{q['id']}.tamper.json", {"file": EXTRA_FILE[0], "append": EXTRA_FILE[1]},
                              written)
            if q.get("crm_values") is not None:
                crm[q["id"]] = {"opportunity_id": q["opportunity_id"], "values": q["crm_values"]}
            jobs.append({"kind": "cpq_sign", "catalogue": str(base / "products.csv"), "rules": str(base / "price_rules.csv"),
                         "quote": str(base / "quotes" / f"{q['id']}.json"), "work": f"{tmp}/{q['id']}",
                         "out": f"{tmp}/{q['id']}/signed", "signers": signers(q)})
        results = ed.run_node_jobs(jobs)
        for q, res in zip(quotes, results):
            entry = {"id": q["id"], "quote": f"quotes/{q['id']}.json", "signed": None, "verify_target": None}
            if res.get("signed"):
                src = Path(tmp) / q["id"] / "signed"
                _copy_tree(src, base / "signed" / q["id"], written)
                entry["signed"] = entry["verify_target"] = f"signed/{q['id']}"
                if q["tamper"] != "none":
                    dst = base / "signed" / f"{q['id']}.tampered"
                    _copy_tree(src, dst, written)
                    if q["tamper"] == "edit_document_md":
                        md = dst / "document.md"
                        md.write_bytes(md.read_bytes() + TAMPER_LINE.encode("utf-8"))
                    else:
                        ed.write_text(dst / EXTRA_FILE[0], EXTRA_FILE[1], written)
                    entry["verify_target"] = f"signed/{q['id']}.tampered"
            elif q["tamper"] != "none":
                raise ValueError(f"{q['id']}: tamper {q['tamper']!r} needs a quote that prices ready "
                                 f"(got {res.get('status')}: {res.get('error', '')})")
            manifest.append(entry)
    ed.write_json(base / "crm_values.json", crm, written)
    ed.write_json(base / "manifest.json", {"quotes": manifest}, written)
    skill = "skills/revops-cpq/scripts"
    ed.write_json(base / "commands.json", {
        "placeholders": {"data": "bench/data/<slug>", "run": "bench/out/<run_id>/<slug>", "id": "quote id"},
        "price": ["node", f"{skill}/price.ts", "--catalogue", "{data}/cpq/products.csv", "--rules",
                  "{data}/cpq/price_rules.csv", "--quote", "{data}/cpq/quotes/{id}.json", "--out", "{run}/cpq/{id}/quote"],
        "document": ["node", f"{skill}/document.ts", "--quote", "{run}/cpq/{id}/quote/priced_quote.json",
                     "--out", "{run}/cpq/{id}/document"],
        "verify": ["node", f"{skill}/verify.ts", "--signed", "{data}/cpq/<manifest verify_target>"],
        "verify_note": "stdout is verify.json; save it as {run}/cpq/{id}/verify.json (exit 1 on a tampered folder)",
        "catalogue": ["node", f"{skill}/catalogue_check.ts", "--catalogue", "{data}/cpq/products.csv", "--rules",
                      "{data}/cpq/price_rules.csv", "--as-of", world["company"]["as_of"], "--out", "{run}/cpq/catalogue"],
    }, written)
    return sorted(set(written))
