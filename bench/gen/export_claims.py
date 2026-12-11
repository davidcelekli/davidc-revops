"""revops-board-deck-check inputs from a world's QBR spec (lane B2).

export(world, out_dir, rng) writes under <out_dir>/claim-check/, where out_dir is bench/data/<slug>/:

  qbr_draft.md        the draft: '# title', then '## heading' sections, one paragraph per line (table lines,
                      starting '|', stay together). Instruction-like lines are part of the sections already.
  claims.json         the scripted Tier-1 claims (world qbr.claims without `truth`; null unit/source dropped)
  data/<file>         the files the claims read (qbr.data_files) and nothing else: this is check_claims --data
  commentary.json     the pack narrative (world qbr.commentary) for build_pack
  config.json         fiscal_year_start_month (and currency_symbol for $, EUR, GBP companies)
  pack.json           {"kind": qbr|board_pack|board_deck} for build_pack (lane C's run_skills.py reads it)
  revenue/            revenue_*.csv copied from lane B1's <out_dir>/dashboards/data/ when present (build_pack --revenue)
  commands.json       the check command, and the build_pack command over the other skills' run folders

Data files are world collections as CSV: <name>.csv is the world collection <name> (scalar fields only, columns
sorted; booleans as yes/no), with aliases: deals.csv = opportunities, with deal_id (= id), account and owner names,
amount in the home currency (amount x fx_to_home, as the claims' truth) and amount_original + currency as written.
Rows whose period column is coarser or finer than every claim that reads the file are left out (targets mix
quarterly and yearly rows; check_claims refuses a period column with coarser periods than the claim). targets.csv
keeps owner rows only when a claim filters on owner_id (else company-level rows, so a metric+period filter finds
one row). Unknown names raise ValueError, so a QBR that names a file nobody builds fails at export time.
"""
from __future__ import annotations

import re
from pathlib import Path

import export_docs as ed

SKILL = "claim-check"
REVENUE = ("revenue_retention.csv", "revenue_arr_bridge.csv", "revenue_targets.csv", "revenue_at_risk.csv")
ALIASES = {"deals": "opportunities", "opportunities": "opportunities", "pipeline": "opportunities"}
SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£"}


def draft_markdown(qbr: dict) -> str:
    out = [f"# {qbr['title']}"]
    for sec in qbr["sections"]:
        out.append(f"## {sec['heading']}")
        block = []
        for line in sec["lines"]:
            if line.lstrip().startswith("|") and block and block[-1].lstrip().startswith("|"):
                block[-1] += "\n" + line
            else:
                block.append(line)
        out += block
    return "\n\n".join(out) + "\n"


def claims_file(qbr: dict) -> dict:
    out = []
    for c in qbr["claims"]:
        item = {"id": c["id"], "text": c["text"], "metric": c["metric"], "value": c["value"], "period": c["period"],
                "segment": c["segment"] or ""}
        if c.get("unit"):
            item["unit"] = c["unit"]
        if c.get("source"):
            item["source"] = c["source"]
        if c.get("parts"):
            item["parts"] = c["parts"]
        out.append(item)
    return {"claims": out}


def _scalar(v) -> bool:
    return v is None or isinstance(v, (str, int, float, bool))


def _cell(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return ed.fmt_num(round(v, 6))
    return v


def granularity(p) -> str:
    p = str(p or "")
    if re.match(r"^\d{4}$", p):
        return "year"
    if re.match(r"^\d{4}-Q[1-4]$", p):
        return "quarter"
    if re.match(r"^\d{4}-\d{2}$", p):
        return "month"
    return "date" if re.match(r"^\d{4}-\d{2}-\d{2}", p) else "other"


def _specs(claims: list, name: str):
    """(claim, source spec) pairs that read file <name>, sub-specs of ratio/change included."""
    out = []

    def walk(c, spec, file=None):
        if not isinstance(spec, dict):
            return
        f = spec.get("file", file)
        if f == name:
            out.append((c, spec))
        for k in ("numerator", "denominator", "current", "previous"):
            walk(c, spec.get(k), f)
    for c in claims:
        walk(c, c.get("source"))
    return out


def collection_csv(world: dict, name: str):
    """(header, rows) for data file <name>.csv."""
    stem = name[:-4] if name.endswith(".csv") else name
    coll = ALIASES.get(stem, stem)
    items = world.get(coll)
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise ValueError(f"claim-check data file {name!r}: no world collection {coll!r} to build it from")
    specs = _specs((world.get("qbr") or {}).get("claims") or [], name)
    if stem == "targets" and not any("owner_id" in (sp.get("filter") or {}) for _c, sp in specs):
        items = [t for t in items if t.get("owner_id") is None]
    pcols = {sp.get("period_column") for _c, sp in specs if sp.get("period_column")}
    wanted = {granularity(c["period"]) for c, _sp in specs if c.get("period")}
    for pc in sorted(pcols):
        grains = {granularity(i.get(pc)) for i in items if i.get(pc) is not None}
        if len(grains) > 1 and wanted and grains & wanted and "date" not in grains:
            items = [i for i in items if granularity(i.get(pc)) in wanted]
    items = [dict(i) for i in items]
    if coll == "opportunities":
        acc = {a["id"]: a["name"] for a in world["accounts"]}
        emp = {e["id"]: e["name"] for e in world["employees"]}
        fx = world["company"].get("fx_to_home") or {}
        for o in items:
            o["account"] = acc.get(o["account_id"], "")
            o["owner"] = emp.get(o["owner_id"], "")
            rate = fx.get(o.get("currency"), 1.0)
            o["deal_id"] = o["id"]
            o["amount_original"] = o.get("amount")
            o["amount"] = None if o.get("amount") is None else round(o["amount"] * rate, 2)
    nested = {k for i in items for k, v in i.items() if not _scalar(v)}
    cols = sorted({k for i in items for k in i} - nested)
    key = "id" if "id" in cols else cols[0] if cols else None
    if key:
        items.sort(key=lambda i: (str(i.get(key)), str(i.get("period", "")), str(i.get("metric", ""))))
    return cols, [[_cell(i.get(c)) for c in cols] for i in items]


def config(world: dict) -> dict:
    out = {"fiscal_year_start_month": world["company"]["fy_start_month"]}
    sym = SYMBOLS.get(world["company"].get("home_currency"))
    if sym:
        out["currency_symbol"] = sym
    return out


def build_pack_argv(qbr: dict) -> list:
    argv = ["python3", "skills/revops-board-deck-check/scripts/build_pack.py", "--kind", qbr["kind"],
            "--pipeline", "{run}/pipeline-forecast/main", "--deal-desk", "{run}/deal-desk/main",
            "--data-audit", "{run}/data-audit/main", "--icp", "{run}/icp-scoring/main",
            "--territories", "{run}/territories/main", "--renewals", "{run}/renewals/main",
            "--revenue", "{revenue}", "--commentary", "{data}/claim-check/commentary.json",
            "--config", "{data}/claim-check/config.json", "--out", "{run}/claim-check/pack"]
    if qbr["kind"] == "board_deck":
        argv.insert(-2, "--pptx")
    return argv


def export(world: dict, out_dir, rng=None) -> list:
    base = ed.fresh_dir(Path(out_dir) / SKILL)
    written = []
    qbr = world.get("qbr")
    if not qbr:
        return written
    ed.write_text(base / "qbr_draft.md", draft_markdown(qbr), written)
    ed.write_json(base / "claims.json", claims_file(qbr), written)
    for name in sorted(set(qbr["data_files"])):
        if "/" in name or name.startswith("."):
            raise ValueError(f"claim-check data file {name!r} is not a plain file name")
        header, rows = collection_csv(world, name)
        ed.write_csv(base / "data" / name, header, rows, written)
    ed.write_json(base / "commentary.json", qbr["commentary"], written)
    ed.write_json(base / "pack.json", {"kind": qbr["kind"]}, written)
    src = Path(out_dir) / "dashboards" / "data"
    if all((src / n).is_file() for n in REVENUE):
        for n in REVENUE:
            ed.write_bytes(base / "revenue" / n, (src / n).read_bytes(), written)
    ed.write_json(base / "config.json", config(world), written)
    ed.write_json(base / "commands.json", {
        "placeholders": {"data": "bench/data/<slug>", "run": "bench/out/<run_id>/<slug>",
                         "revenue": "{data}/claim-check/revenue when it exists (copied from lane B1's dashboards/data); "
                                    "else drop --revenue"},
        "check": ["python3", "skills/revops-board-deck-check/scripts/check_claims.py", "--doc", "{data}/claim-check/qbr_draft.md",
                  "--claims", "{data}/claim-check/claims.json", "--data", "{data}/claim-check/data",
                  "--config", "{data}/claim-check/config.json", "--out", "{run}/claim-check/check"],
        "pack": build_pack_argv(qbr),
        "pack_note": "no --root: build_pack needs it to contain every input folder (run and data alike), and its default is their common parent; run after the other skills; drop each input flag (--pipeline ... --revenue) whose folder lacks its file (build_pack exits 1 on a named folder without it; an omitted flag is a flagged data gap); a refused pack exits 1 and writes build_failures.* only",
    }, written)
    return sorted(written)
