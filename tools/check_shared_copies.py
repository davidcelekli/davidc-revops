#!/usr/bin/env python3
"""Check that the files the skills share by copy are still identical copies.

Each skill installs on its own, so a helper used by several skills is copied
into each one rather than imported from a common package. That keeps install
simple, but a fix made to one copy silently leaves the others behind, and a
skill then disagrees with its siblings about the same label or number.

This finds every group of copies and fails when any copy has drifted. It
names the drifted file and shows a short diff against the version most
copies agree on. Add --sync to copy that majority version over the drifted
files (only when the majority is unambiguous).

Usage:
  python3 tools/check_shared_copies.py            # exit 1 on drift
  python3 tools/check_shared_copies.py --sync     # repair to the majority
  python3 tools/check_shared_copies.py --json     # machine-readable result
"""

import argparse
import difflib
import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Files that are meant to be byte-identical wherever they appear. A group is
# every file under the search roots with this basename.
SHARED_NAMES = ("revops_labels.py", "test_revops_labels.py", "push_to_redash.py", "date_order.py",
                "revops_profile.py", "test_revops_profile.py", "case_match.py",
                "close_export.py", "test_date_order.py", "decision-memo.md", "wiki.py", "revops_columns.py",
                "company-profile.schema.json")
# A name that is shared only where its companion file sits in the same folder: test_date_order.py is the shared
# test of date_order.py, while skills that read dates their own way keep a test of their own under that name.
COMPANIONS = {"test_date_order.py": "date_order.py"}
SEARCH_ROOTS = ("skills", "examples", "schema")
# A group whose file one skill owns: that copy is the right version, whatever most copies say, so --sync
# spreads the owner's change instead of voting it down (16 skill copies would always outvote it).
OWNERS = {"case_match.py": os.path.join("skills", "revops-complete-audit", "scripts", "case_match.py"),
          "decision-memo.md": os.path.join("skills", "revops-complete-audit", "references", "decision-memo.md"),
          "wiki.py": os.path.join("skills", "revops-complete-audit", "scripts", "wiki.py"),
          "revops_columns.py": os.path.join("skills", "revops-complete-audit", "scripts", "revops_columns.py"),
          "company-profile.schema.json": os.path.join("schema", "company-profile.schema.json")}


def find_groups(root, names=SHARED_NAMES, search_roots=SEARCH_ROOTS):
    groups = {name: [] for name in names}
    for top in search_roots:
        base = os.path.join(root, top)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != "node_modules"
                                 and d != "__pycache__")
            for name in filenames:
                if name in groups and (name not in COMPANIONS or COMPANIONS[name] in filenames):
                    groups[name].append(os.path.relpath(os.path.join(dirpath, name), root))
    return {name: sorted(paths) for name, paths in groups.items()}


def digest(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def check_group(root, paths, owner=None):
    """Return (majority_digest or None, {digest: [paths]}). With an owner among the paths, the owner's
    version stands in for the majority."""
    by_digest = {}
    for rel in paths:
        by_digest.setdefault(digest(os.path.join(root, rel)), []).append(rel)
    if len(by_digest) <= 1:
        return (next(iter(by_digest), None), by_digest)
    if owner in paths:
        return digest(os.path.join(root, owner)), by_digest
    ranked = sorted(by_digest.items(), key=lambda kv: -len(kv[1]))
    # A tie (e.g. 3 vs 3, or 1 vs 1) has no majority: refusing to guess is the
    # point, since the newer copy is as likely to be the fix as the bug.
    majority = ranked[0][0] if len(ranked[0][1]) > len(ranked[1][1]) else None
    return majority, by_digest


def short_diff(root, good, bad, limit=20):
    with open(os.path.join(root, good)) as fh:
        a = fh.readlines()
    with open(os.path.join(root, bad)) as fh:
        b = fh.readlines()
    lines = list(difflib.unified_diff(a, b, fromfile=good, tofile=bad, n=1))
    more = len(lines) - limit
    return "".join(lines[:limit]) + (f"... {more} more diff lines\n" if more > 0 else "")


def run(root, sync=False):
    report = {"groups": [], "drifted": 0, "synced": []}
    for name, paths in find_groups(root).items():
        if len(paths) < 2:
            continue
        majority, by_digest = check_group(root, paths, OWNERS.get(name))
        entry = {"name": name, "copies": len(paths), "ok": len(by_digest) == 1, "variants": []}
        for d, members in sorted(by_digest.items(), key=lambda kv: -len(kv[1])):
            entry["variants"].append({"sha256": d[:12], "majority": d == majority, "files": members})
        if not entry["ok"]:
            report["drifted"] += 1
            if sync and majority:
                owner = OWNERS.get(name)
                source = os.path.join(root, owner if owner in by_digest[majority] else by_digest[majority][0])
                for d, members in by_digest.items():
                    if d != majority:
                        for rel in members:
                            shutil.copyfile(source, os.path.join(root, rel))
                            report["synced"].append(rel)
        report["groups"].append(entry)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--sync", action="store_true", help="copy the majority version over drifted copies")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    report = run(a.root, sync=a.sync)
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        for g in report["groups"]:
            if g["ok"]:
                print(f"ok      {g['name']}: {g['copies']} identical copies")
                continue
            print(f"DRIFT   {g['name']}: {len(g['variants'])} versions across {g['copies']} copies")
            good = next((v["files"][0] for v in g["variants"] if v["majority"]), None)
            for v in g["variants"]:
                tag = "majority" if v["majority"] else "differs "
                for f in v["files"]:
                    print(f"  {tag} {v['sha256']} {f}")
            if good is None:
                print("  no majority version: decide which copy is right, then copy it over the others")
            else:
                for v in g["variants"]:
                    if not v["majority"]:
                        print(short_diff(a.root, good, v["files"][0]), end="")
        for rel in report["synced"]:
            print(f"synced  {rel}")
    if report["drifted"] and len(report["synced"]) == 0:
        return 1
    if report["drifted"] and a.sync:
        # Re-check: a group with no majority stays drifted after --sync.
        return 1 if run(a.root)["drifted"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
