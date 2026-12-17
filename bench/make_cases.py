#!/usr/bin/env python3
"""Shard every key check of one run into gradia agent-eval datasets.
Credit: Gradia (https://www.gradiahq.com), an independent AI research lab; its evaluation harness is called by path, no code copied.

    python3 bench/make_cases.py --run-dir bench/out/<run_id> --out bench/out/<run_id>/cases

Writes <out>/<skill>__<class>__<nn>.json (schema gradia.agent-eval.dataset.v1, <= 150 cases, checked
against gradia's 2 MB / 50,000-node / depth-24 limits) and <out>/index.json: per shard its check config
and, per case, the slice tags, finding type, known_gap and hard flags (case files may only hold id,
input and expected, so report.py joins tags from the index).

Case input is a pointer, never data: {"run_dir": <run dir as given, repo-relative when inside the repo>,
"slug", "check_id"}. Expected and config:
  numeric shards : {"rel_err": 0, "ran": true}; rubric with /rel_err numeric (tolerance 0.005) + /ran
  other shards   : {"hit": <expect.hit, true for at_least>, "ran": true}; rubric with /hit + /ran
Both criteria are required and the threshold is 1, so a crash (ran false) fails every case, decoys included.
Refuses (exit 2) when a key's world_fingerprint differs from the data's meta.json, or a check id is too long.
Stdlib only, Python 3.10+.
"""
import argparse
import json
import os
import sys

BENCH = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BENCH)
sys.path.insert(0, BENCH)
import adapter  # noqa: E402

SCHEMA = "gradia.agent-eval.dataset.v1"
MAX_CASES = 150
MAX_BYTES = 2_000_000
MAX_NODES = 50_000
MAX_DEPTH = 24
CLASSES = ("recall", "decoy", "messy", "numeric", "robust")
REL_TOL = 0.005


class Refused(Exception):
    pass


def rel(path):
    p = os.path.abspath(path)
    r = os.path.relpath(p, REPO)
    return p if r.startswith("..") else r.replace(os.sep, "/")


def shard_config(cls):
    ran = {"id": "ran", "label": "The skill ran and its output exists", "kind": "field", "pointer": "/ran",
           "required": True, "weight": 1}
    if cls == "numeric":
        first = {"id": "rel_err", "label": "Relative error within 0.005", "kind": "numeric", "pointer": "/rel_err",
                 "tolerance": REL_TOL, "required": True, "weight": 1}
    else:
        first = {"id": "hit", "label": "Finding located as expected", "kind": "field", "pointer": "/hit",
                 "required": True, "weight": 1}
    return {"kind": "rubric", "pointer": "", "criteria": [first, ran], "pass_threshold": 1}


def expected_for(check):
    if check["class"] == "numeric":
        return {"rel_err": 0, "ran": True}
    e = check["expect"]
    return {"hit": bool(e["hit"]) if "hit" in e else True, "ran": True}


def json_stats(value):
    nodes, depth_max = 0, 0
    stack = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        nodes += 1
        depth_max = max(depth_max, depth)
        if isinstance(item, dict):
            stack.extend((v, depth + 1) for v in item.values())
        elif isinstance(item, list):
            stack.extend((v, depth + 1) for v in item)
    return nodes, depth_max


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build(run_dir, keys_dir=None, data_dir=None):
    """-> (shards: {name: dataset}, index). Pure: reads keys/meta, writes nothing."""
    run_root = adapter.resolve(run_dir)
    manifest = adapter.load_json(os.path.join(run_root, "manifest.json"))
    keys_dir = adapter.resolve(keys_dir or manifest["keys_dir"])
    data_dir = adapter.resolve(data_dir or manifest["data_dir"])
    run_ptr = rel(run_root)
    groups, meta_cases, problems = {}, {}, []
    for slug in sorted(manifest["companies"]):
        kp = adapter.find_key(keys_dir, slug)
        if kp is None:
            problems.append(f"{slug}: no key in {rel(keys_dir)}")
            continue
        try:
            key = adapter.load_key(kp, manifest["companies"][slug].get("key_sha256"))
        except LookupError as e:
            problems.append(f"{slug}: {e}")
            continue
        mp = os.path.join(data_dir, slug, "meta.json")
        data_fp = adapter.load_json(mp).get("world_fingerprint") if os.path.isfile(mp) else None
        if data_fp and key.get("world_fingerprint") != data_fp:
            problems.append(f"{slug}: key world_fingerprint differs from the data's meta.json; regenerate keys")
            continue
        for c in key["checks"]:
            if len(c["id"]) > 120:
                problems.append(f"{c['id'][:40]}...: check id longer than 120 characters")
                continue
            if c["class"] not in CLASSES:
                problems.append(f"{c['id']}: unknown class {c['class']}")
                continue
            groups.setdefault((c["skill"], c["class"]), []).append(c)
            meta_cases[c["id"]] = {"slug": slug, "skill": c["skill"], "run": c["run"], "class": c["class"],
                                   "finding_type": c["finding_type"], "plant_id": c.get("plant_id"),
                                   "hard": bool(c.get("hard")), "known_gap": c.get("known_gap"),
                                   "expect": c["expect"], "tags": c["tags"]}
    if problems:
        raise Refused("; ".join(problems))
    seen = set()
    shards, index = {}, {"schema": "revops-bench.cases-index.v1", "run_dir": run_ptr,
                         "data_fingerprint": manifest.get("data_fingerprint"),
                         "keys_fingerprint": manifest.get("keys_fingerprint"), "pack_sha": manifest.get("pack_sha"),
                         "shards": {}, "cases": {}}
    for (skill, cls) in sorted(groups):
        checks = sorted(groups[(skill, cls)], key=lambda c: c["id"])
        for i in range(0, len(checks), MAX_CASES):
            part = checks[i:i + MAX_CASES]
            name = f"{skill}__{cls}__{i // MAX_CASES + 1:02d}"
            cases = []
            for c in part:
                if c["id"] in seen:
                    raise Refused(f"{c['id']}: duplicate check id across keys")
                seen.add(c["id"])
                cases.append({"id": c["id"], "input": {"run_dir": run_ptr, "slug": meta_cases[c["id"]]["slug"],
                                                       "check_id": c["id"]}, "expected": expected_for(c)})
                index["cases"][c["id"]] = dict(meta_cases[c["id"]], shard=name)
            ds = {"schema": SCHEMA, "name": f"revops-bench {skill} {cls} {i // MAX_CASES + 1:02d}", "cases": cases}
            # reserve room for both slots: each case can gain two attempts of ~6 nodes and ~300 bytes
            nodes, depth = json_stats(ds)
            size = len(compact(ds).encode("utf-8"))
            if nodes + 16 * len(cases) > MAX_NODES or size + 600 * len(cases) > MAX_BYTES or depth > MAX_DEPTH - 2:
                raise Refused(f"{name}: over gradia's limits ({nodes} nodes, {size} bytes)")
            shards[name] = ds
            index["shards"][name] = {"skill": skill, "class": cls, "cases": [c["id"] for c in part],
                                     "config": shard_config(cls)}
    return shards, index


def write_check_index(run_dir, keys_dir=None):
    """Split each verified key into small buckets under <run_dir>/check_index for the adapter."""
    run_root = adapter.resolve(run_dir)
    manifest = adapter.load_json(os.path.join(run_root, "manifest.json"))
    keys_dir = adapter.resolve(keys_dir or manifest["keys_dir"])
    for slug in sorted(manifest["companies"]):
        key = adapter.load_key(adapter.find_key(keys_dir, slug), manifest["companies"][slug].get("key_sha256"))
        buckets = {}
        for c in key["checks"]:
            buckets.setdefault(adapter.bucket_path(run_root, slug, c["id"]), {})[c["id"]] = c
        for path, part in buckets.items():
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(part, fh, ensure_ascii=False)


def write(shards, index, out_dir):
    if os.path.isdir(out_dir) and os.listdir(out_dir):
        raise Refused(f"{rel(out_dir)} is not empty; use a fresh folder")
    os.makedirs(out_dir, exist_ok=True)
    for name, ds in shards.items():
        with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps(ds, sort_keys=True, indent=1, ensure_ascii=False) + "\n")
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(index, sort_keys=True, indent=1, ensure_ascii=False) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Shard key checks into gradia agent-eval datasets (bench, lane C)")
    ap.add_argument("--run-dir", required=True, help="bench/out/<run_id> written by run_skills.py")
    ap.add_argument("--out", help="fresh folder (default <run-dir>/cases)")
    ap.add_argument("--keys", help="override the manifest's keys folder")
    ap.add_argument("--data", help="override the manifest's data folder")
    a = ap.parse_args(argv)
    out = a.out or os.path.join(adapter.resolve(a.run_dir), "cases")
    try:
        shards, index = build(a.run_dir, a.keys, a.data)
        write(shards, index, out)
        write_check_index(a.run_dir, a.keys)
    except Refused as e:
        print(json.dumps({"error": str(e)}))
        return 2
    print(json.dumps({"out": rel(out), "shards": len(shards), "cases": len(index["cases"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
