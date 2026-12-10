"""Synthetic run folders for lane C tests (no skill is executed)."""
import json
import os
import sys

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BENCH)
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)
GRADIA = os.environ.get("GRADIA_HOME", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "gradia-main"))

TAGS = {"motion": "sales_led", "model": "subscription", "era": "scale_up", "size_band": "micro", "crm_style": "SF",
        "currency": "single", "archetype": "x", "messy_kind": None, "doc_format": None, "input_kind": None}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def check(id_, skill, run, cls, locate, expect, output_file="out.csv", **extra):
    c = {"id": id_, "skill": skill, "run": run, "class": cls, "finding_type": extra.pop("finding_type", "f"),
         "plant_id": id_, "output_file": output_file, "locate": locate, "expect": expect, "tags": dict(TAGS),
         "known_gap": extra.pop("known_gap", None)}
    c.update(extra)
    return c


def make_run(root, run_id, checks, files, runs, slug="tinyco", world_fp="w1", data_files=None, keys_dir=None):
    """root/<run_id>/ with manifest; files: {relpath under <slug>/: text}; runs: {(skill, run): run.json dict}.
    Keys go to root/keys/<slug>.json, data to root/data/<slug>/ (meta.json with world_fp)."""
    keys_dir = keys_dir or os.path.join(root, "keys")
    data_dir = os.path.join(root, "data")
    write(os.path.join(keys_dir, f"{slug}.json"), json.dumps(
        {"schema": "revops-bench.key.v1", "slug": slug, "as_of": "2026-11-30", "world_fingerprint": world_fp,
         "tags": {k: TAGS[k] for k in ("motion", "model", "era", "size_band", "crm_style", "currency")},
         "checks": checks}))
    write(os.path.join(data_dir, slug, "meta.json"), json.dumps({"as_of": "2026-11-30", "world_fingerprint": world_fp}))
    for rp, text in (data_files or {}).items():
        write(os.path.join(data_dir, slug, rp), text)
    run_root = os.path.join(root, run_id)
    for rp, text in files.items():
        write(os.path.join(run_root, slug, rp), text)
    jobs = []
    for (skill, run), rec in sorted(runs.items()):
        r = {"slug": slug, "skill": skill, "run": run, "exit_code": 0, "traceback": False, "timed_out": False,
             "runtime_s": 0.1, "skipped": False, "steps": []}
        r.update(rec)
        write(os.path.join(run_root, slug, skill, run, "run.json"), json.dumps(r))
        jobs.append({k: r[k] for k in ("slug", "skill", "run", "exit_code", "traceback", "skipped", "runtime_s")})
    write(os.path.join(run_root, "manifest.json"), json.dumps(
        {"schema": "revops-bench.run.v1", "run_id": run_id, "data_dir": data_dir, "keys_dir": keys_dir,
         "pack_sha": "sha-test", "data_fingerprint": "d-" + world_fp, "keys_fingerprint": "k-" + world_fp,
         "companies": {slug: {}}, "wall_time_s": 1.0, "jobs": jobs}))
    return run_root
