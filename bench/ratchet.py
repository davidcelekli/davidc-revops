#!/usr/bin/env python3
"""Regression ratchet: a run may not fail a check that passed in the frozen baseline.

    python3 bench/ratchet.py check  --run-dir bench/out/<run_id>
    python3 bench/ratchet.py record --run-dir bench/out/<run_id>

Grades the run with bench/adapter.py alone (the quick_grade.py pass rule), so it needs no Gradia and runs in CI on a
few worlds. bench/ratchet.json holds, per world, the number of gated checks per skill and the ids of the gated checks
that fail in the baseline. `check` exits 1 when:

- a gated check fails that is not listed (a regression);
- a listed check now passes (the list only shrinks: run `record` and commit the smaller file);
- a skill has fewer gated checks than recorded (a check was deleted from a key);
- a world in the run has no entry.

Stretch (`known_gap`) checks are left out, as in quick_grade.py and gate.py. `record` regrades the run and replaces
the entries for its worlds, keeping the others. It refuses to add a failure or drop checks for a recorded world
unless --rebaseline is given, which is only for a new frozen baseline. The full bench gate still applies.
"""
import argparse
import collections
import json
import os
import sys

import adapter
from quick_grade import grade, passed

RATCHET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ratchet.json")
SCHEMA = "revops-bench.ratchet.v1"


def grade_run(run_dir, slugs=None):
    """{slug: {"checks": {skill: n_gated}, "known_fails": [ids]}} for every world in the run."""
    root = adapter.resolve(run_dir)
    manifest = adapter.load_json(os.path.join(root, "manifest.json"))
    skills = set(manifest["skills"]) if manifest.get("skills") else None
    keys = adapter.resolve(manifest["keys_dir"])
    worlds = {}
    for slug in sorted(manifest["companies"]):
        if slugs and slug not in slugs:
            continue
        counts, fails = collections.Counter(), []
        for c in adapter.load_json(adapter.find_key(keys, slug))["checks"]:
            if (skills and c["skill"] not in skills) or c.get("known_gap"):
                continue
            counts[c["skill"]] += 1
            if not passed(c, grade(c, root, slug)):
                fails.append(c["id"])
        worlds[slug] = {"checks": dict(sorted(counts.items())), "known_fails": sorted(fails)}
    return manifest, worlds


def load(path):
    if not os.path.isfile(path):
        return {"schema": SCHEMA, "worlds": {}}
    data = adapter.load_json(path)
    if data.get("schema") != SCHEMA:
        raise SystemExit(f"{path}: schema {data.get('schema')!r}, expected {SCHEMA!r}")
    return data


def compare(recorded, got):
    """Problems as (kind, slug, detail) tuples; empty means the run holds the ratchet."""
    problems = []
    for slug, now in sorted(got.items()):
        before = recorded.get(slug)
        if before is None:
            problems.append(("unrecorded", slug, "no entry in ratchet.json"))
            continue
        known, failing = set(before["known_fails"]), set(now["known_fails"])
        problems += [("regressed", slug, cid) for cid in sorted(failing - known)]
        problems += [("now_passes", slug, cid) for cid in sorted(known - failing)]
        for skill, n in sorted(before["checks"].items()):
            have = now["checks"].get(skill, 0)
            if have < n:
                problems.append(("fewer_checks", slug, f"{skill}: {have} < {n}"))
    return problems


HELP = {
    "regressed": "fails now and passed in the baseline",
    "now_passes": "passes now: run `python3 bench/ratchet.py record --run-dir <run>` and commit bench/ratchet.json",
    "fewer_checks": "gated checks were removed from the key",
    "unrecorded": "add it with `ratchet.py record`",
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=["check", "record"])
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--slugs", help="comma list (default: every world in the run)")
    ap.add_argument("--ratchet", default=RATCHET)
    ap.add_argument("--rebaseline", action="store_true", help="record: allow new failures (new frozen baseline only)")
    a = ap.parse_args(argv)
    slugs = set(a.slugs.split(",")) if a.slugs else None
    data = load(a.ratchet)
    manifest, got = grade_run(a.run_dir, slugs)
    if a.mode == "record":
        if not a.rebaseline:
            known = {s: w for s, w in data["worlds"].items() if s in got}
            grown = [p for p in compare(known, got) if p[0] in ("regressed", "fewer_checks")]
            for kind, slug, detail in grown:
                print(f"{kind:13} {slug:14} {detail}  (refused: the list only shrinks)")
            if grown:
                print(f"ratchet: not recorded, {len(grown)} problems; pass --rebaseline only for a new frozen baseline")
                return 1
        if a.rebaseline or "baseline" not in data:
            data["baseline"] = manifest.get("pack_sha")
        data["worlds"].update(got)
        data["worlds"] = dict(sorted(data["worlds"].items()))
        with open(a.ratchet, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, sort_keys=True)
            fh.write("\n")
        n = sum(len(w["known_fails"]) for w in got.values())
        print(f"recorded {len(got)} worlds, {n} known failing checks, in {a.ratchet}")
        return 0
    problems = compare(data["worlds"], got)
    checks = sum(sum(w["checks"].values()) for w in got.values())
    for kind, slug, detail in problems:
        print(f"{kind:13} {slug:14} {detail}  ({HELP[kind]})")
    print(f"ratchet: {len(got)} worlds, {checks} gated checks, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
