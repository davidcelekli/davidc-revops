#!/usr/bin/env python3
"""Run gradia's dataset diagnostics (gradia.evaluation_dataset_quality) over every case shard of a bench run.
Credit: Gradia (https://www.gradiahq.com), an independent AI research lab; its evaluation harness is called by path, no code copied.

For each shard it checks that every case's reference passes its own scoring checks, and flags duplicate or
surface-variant inputs. It is mechanical: a self-passing reference can still be wrong. Nothing is written inside
gradia-main (bytecode writing is off).

    python3 bench/dataset_quality.py --cases bench/out/<run_id>/cases [--gradia DIR] [--out FILE]

Exit 0 when no shard has a blocker, 1 otherwise.
"""
import argparse
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
BENCH = os.path.dirname(os.path.abspath(__file__))
DEFAULT_GRADIA = os.environ.get("GRADIA_HOME", os.path.join(os.path.dirname(os.path.dirname(BENCH)), "gradia-main"))


def load(gradia_home):
    if gradia_home not in sys.path:
        sys.path.insert(0, gradia_home)
    from gradia.evaluation_dataset_quality import dataset_quality
    return dataset_quality


def run(cases_dir, dataset_quality):
    with open(os.path.join(cases_dir, "index.json"), encoding="utf-8") as fh:
        index = json.load(fh)
    out = {"shards": 0, "cases": 0, "review_ready_shards": 0, "blockers": [], "warnings": {}}
    for path in sorted(glob.glob(os.path.join(cases_dir, "*__*.json"))):
        name = os.path.basename(path)[:-5]
        with open(path, encoding="utf-8") as fh:
            shard = json.load(fh)
        doc = {"dataset": {"cases": shard["cases"]}, "config": index["shards"][name]["config"],
               "selected_ids": [c["id"] for c in shard["cases"]]}
        r = dataset_quality(doc)
        out["shards"] += 1
        out["cases"] += r["total_cases"]
        out["review_ready_shards"] += bool(r["review_ready"])
        out["blockers"] += [dict(b, shard=name) for b in r["blockers"]]
        for w in r["warnings"]:
            out["warnings"][w["kind"]] = out["warnings"].get(w["kind"], 0) + 1
    out["claim"] = ("gradia mechanical diagnostics: every reference passes its own checks and inputs are distinct; "
                    "this does not prove the references are right")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cases", required=True)
    ap.add_argument("--gradia", default=DEFAULT_GRADIA)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = run(a.cases, load(a.gradia))
    text = json.dumps(res, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(f"dataset quality: {res['shards']} shards, {res['cases']} cases, {len(res['blockers'])} blockers, "
          f"warnings {res['warnings'] or 'none'}")
    return 1 if res["blockers"] else 0


if __name__ == "__main__":
    sys.exit(main())
