"""Export every skill's inputs and the answer key for one or more worlds (lanes B1 + B2).

    python3 bench/gen/export_all.py                      # every bench/worlds/<slug>/world.json
    python3 bench/gen/export_all.py --world bench/fixtures/tiny/world.json --data-root /tmp/x --keys-root /tmp/k

Writes bench/data/<slug>/<skill>/... (the company folder is rebuilt from scratch each run, so no stale file
survives), bench/data/<slug>/manifest.json (each skill's run argv with {data}/{out} placeholders, and per file:
rows, encoding, the column that traces each row to a world entity, messy kinds applied) and
bench/keys/<slug>.json. Lane B2's modules (export_docs, export_comms, export_cpq, export_claims) are imported
when present and called as export(world, company_dir, rng); a missing module is skipped with a note.
"""

import argparse
import importlib
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_common as ec  # noqa: E402
import ext  # noqa: E402
import export_crm  # noqa: E402
import export_gtm  # noqa: E402
import export_pipeline  # noqa: E402
import export_revenue  # noqa: E402
import keys  # noqa: E402

BENCH = os.path.dirname(HERE)
PACK = os.path.dirname(BENCH)
B2_MODULES = ("export_docs", "export_comms", "export_cpq", "export_claims")


def export_world(world, data_root, keys_root=None, b2_modules=B2_MODULES):
    slug = world["company"]["slug"]
    company_dir = os.path.join(data_root, slug)
    if os.path.isdir(company_dir):
        shutil.rmtree(company_dir)
    os.makedirs(company_dir)
    skills = {}
    skills.update(export_pipeline.export(world, company_dir))
    skills.update(export_crm.export(world, company_dir))
    skills.update(export_gtm.export(world, company_dir))
    skills.update(export_revenue.export(world, company_dir, PACK))
    skipped, errors = [], []
    for name in b2_modules:
        try:
            mod = importlib.import_module(name)
        except ModuleNotFoundError as e:
            if e.name != name:
                raise
            skipped.append(f"{name}: module not present (lane B2), skipped")
            continue
        before = set(os.listdir(company_dir))
        try:
            res = mod.export(world, company_dir, ec.rng_for(world, name))
        except Exception as e:  # one lane B2 module failing must not hide the other exports: record it, and
            # remove what it half-wrote so the harness never runs a skill on a partial folder
            for d in sorted(set(os.listdir(company_dir)) - before):
                shutil.rmtree(os.path.join(company_dir, d), ignore_errors=True)
            errors.append(f"{name}: {type(e).__name__}: {e}")
            continue
        if isinstance(res, dict):
            for skill, entry in res.items():
                skills[skill] = entry
    manifest = ec.write_manifest(company_dir, world, skills, skipped, errors)
    write_meta(company_dir, world)
    key = None
    if keys_root:
        extra = ext.build(world, company_dir) if ext.in_cohort(slug) else []
        key = keys.write_key(world, os.path.join(keys_root, slug + ".json"), extra)
    return manifest, key


def write_meta(company_dir, world):
    """bench/data/<slug>/meta.json for the harness: as-of, fiscal year start and the world fingerprint (the same
    one the key carries, so a key can be checked against the data it grades)."""
    c = world["company"]
    meta = {"slug": c["slug"], "as_of": ec.as_of(world), "fy_start_month": c["fy_start_month"],
            "fiscal_year_start_month": c["fy_start_month"], "world_fingerprint": ec.fingerprint(world)}
    with open(os.path.join(company_dir, "meta.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    return meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--world", action="append", help="world.json (repeatable); default every bench/worlds/*/world.json")
    ap.add_argument("--data-root", default=os.path.join(BENCH, "data"))
    ap.add_argument("--keys-root", default=os.path.join(BENCH, "keys"))
    ap.add_argument("--no-keys", action="store_true")
    a = ap.parse_args(argv)
    worlds = a.world
    if not worlds:
        root = os.path.join(BENCH, "worlds")
        worlds = [os.path.join(root, s, "world.json") for s in sorted(os.listdir(root))
                  if os.path.isfile(os.path.join(root, s, "world.json"))] if os.path.isdir(root) else []
    if not worlds:
        print(json.dumps({"ok": False, "error": "no worlds found (bench/worlds/<slug>/world.json)"}))
        return 2
    out, failed = [], []
    for path in worlds:
        t0 = time.perf_counter()
        world = ec.load_world(path)
        try:
            m, key = export_world(world, a.data_root, None if a.no_keys else a.keys_root)
        except keys.UnknownFinding as e:
            failed.append({"world": path, "error": str(e)})
            continue
        if m["errors"]:
            failed.append({"world": path, "error": "; ".join(m["errors"])})
        out.append({"slug": m["slug"], "skills": len(m["skills"]), "skipped": m["skipped"], "errors": m["errors"],
                    "checks": len(key["checks"]) if key else None, "seconds": round(time.perf_counter() - t0, 2)})
    print(json.dumps({"ok": not failed, "exported": out, "failed": failed}, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
