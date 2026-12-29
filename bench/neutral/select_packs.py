#!/usr/bin/env python3
"""Pick the public skill packs for the neutral benchmark by a fixed rule.

The rule is in bench/neutral/PLAN.md, section "Packs". This script applies it
from GitHub's API alone (it never reads a skill's body) and writes one JSON
snapshot: every candidate, every field the rule uses, and the verdict.

Needs the GitHub CLI (`gh`) signed in. Usage:
    python3 select_packs.py --out snapshot.json --scope-version 3

The owner picks the scope version when approving the plan. The default is not
a recommendation; pass the approved one explicitly.
"""
import argparse
import base64
import datetime as dt
import json
import re
import subprocess

QUERIES = [
    "revops skills",
    "revenue operations skills",
    "sales skills",
    "gtm skills",
    "go-to-market skills",
    "topic:revops",
    "topic:revenue-operations",
    "revops in:name",
    "sales in:name skills",
    "gtm in:name skills",
]
PER_QUERY = 30
# Source 2: the official Anthropic plugin directories. From these, only a
# top-level plugin folder named in PLUGIN_NAMES is a candidate.
OFFICIAL_DIRS = ["anthropics/knowledge-work-plugins", "anthropics/claude-plugins-official"]
PLUGIN_NAMES = {"sales", "revops", "revenue", "revenue-operations"}
OPEN_LICENCES = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0",
    "GPL-2.0", "GPL-3.0", "AGPL-3.0", "LGPL-3.0", "Unlicense", "CC0-1.0",
}
MIN_SKILLS = 5
MAX_AGE_DAYS = 365
N_PACKS = 5
N_RESERVE = 2
SCOPE_STRONG = re.compile(r"revops|rev ops|revenue operations", re.I)
SCOPE_WEAK = re.compile(r"\bsales\b|\bpipeline\b|\bforecast|\bquota|\brenewal|\bchurn|\brevenue\b", re.I)
NEEDS_SERVICE = re.compile(r"\bMCP\b|\bAPIs?\b|pay-per", re.I)
EXCLUDE_OWNERS = {"davidcelekli"}  # this repo is its own arm


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, check=True)
    return out.stdout


def gh_json(*args):
    return json.loads(gh(*args))


def readme_text(repo):
    try:
        return base64.b64decode(gh_json("api", f"repos/{repo}/readme")["content"]).decode("utf-8", "replace")
    except subprocess.CalledProcessError:
        return ""


def tree(repo, sha):
    return [t["path"] for t in gh_json("api", f"repos/{repo}/git/trees/{sha}?recursive=1")["tree"]]


# Scope test, three versions (PLAN.md section 3.1). Version 1 was written
# first; 2 and 3 after its output was seen. Both counts are kept in the
# snapshot, so every version can be recomputed from it.
SCOPE_VERSION = 3


def in_scope_for(strong, weak, version):
    return {1: strong >= 1 or weak >= 5, 2: strong >= 1, 3: strong >= 3}[version]


def scope(text):
    strong = len(SCOPE_STRONG.findall(text))
    weak = len(SCOPE_WEAK.findall(text))
    return strong, weak, in_scope_for(strong, weak, SCOPE_VERSION)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--scope-version", type=int, choices=[1, 2, 3], default=SCOPE_VERSION)
    args = ap.parse_args()
    globals()["SCOPE_VERSION"] = args.scope_version
    today = dt.date.today()
    found = {}
    for q in QUERIES:
        res = gh_json("search", "repos", *q.split(), "--sort", "stars", "--limit", str(PER_QUERY),
                      "--json", "fullName")
        for r in res:
            found.setdefault(r["fullName"], []).append(q)
    for d in OFFICIAL_DIRS:
        found.setdefault(d, []).append("official-directory")

    rows = []
    for repo, queries in sorted(found.items()):
        try:
            meta = gh_json("api", f"repos/{repo}")
        except subprocess.CalledProcessError:
            rows.append({"repo": repo, "url": f"https://github.com/{repo}", "stars": -1,
                         "found_by": queries, "excluded": ["repository not readable"]})
            continue
        lic = (meta.get("license") or {}).get("spdx_id") or "none"
        desc = meta.get("description") or ""
        pushed = dt.date.fromisoformat(meta["pushed_at"][:10])
        official = repo in OFFICIAL_DIRS
        base = {
            "repo": repo, "url": f"https://github.com/{repo}", "stars": meta["stargazers_count"],
            "licence": lic, "pushed": str(pushed), "description": desc, "found_by": queries,
        }
        # Cheap tests first, from repository metadata alone.
        cheap = []
        if meta["owner"]["login"] in EXCLUDE_OWNERS:
            cheap.append("own repo (separate arm)")
        if lic not in OPEN_LICENCES:
            cheap.append(f"licence {lic}")
        if meta.get("archived"):
            cheap.append("archived")
        if (today - pushed).days > MAX_AGE_DAYS:
            cheap.append("no push in 365 days")
        if NEEDS_SERVICE.search(desc):
            cheap.append("description names a required service (MCP/API/pay-per)")
        if meta.get("size", 0) == 0:
            cheap.append("empty repository")
        if cheap:
            rows.append({**base, "excluded": cheap})
            continue
        try:
            sha = gh_json("api", f"repos/{repo}/commits/{meta['default_branch']}")["sha"]
            paths = tree(repo, sha)
        except subprocess.CalledProcessError as e:
            rows.append({**base, "excluded": [f"could not read tree: {e.cmd[-1]}"]})
            continue
        subset = "."
        if official:
            tops = sorted({p.split("/")[0] for p in paths if "/" in p})
            hit = [t for t in tops if t.lower() in PLUGIN_NAMES]
            subset = hit[0] if hit else None
        in_subset = [p for p in paths if subset and (subset == "." or p.startswith(subset + "/"))]
        n_skills = sum(1 for p in in_subset if re.search(r"(^|/)SKILL\.md$", p))
        text = desc + "\n" + readme_text(repo)
        strong, weak, in_scope = scope(text)
        reasons = []
        if official and subset is None:
            reasons.append("official directory without a sales/revops plugin")
        if n_skills < MIN_SKILLS:
            reasons.append(f"{n_skills} SKILL.md (<{MIN_SKILLS})")
        if not official and not in_scope:
            reasons.append("scope test failed")
        rows.append({**base, "commit": sha, "subset": subset, "skills": n_skills,
                     "scope_strong": strong, "scope_weak": weak, "excluded": reasons})
    eligible = sorted([r for r in rows if not r["excluded"]], key=lambda r: (-r["stars"], r["repo"]))
    for i, r in enumerate(eligible):
        r["rank"] = i + 1
        r["role"] = "pack" if i < N_PACKS else ("reserve" if i < N_PACKS + N_RESERVE else "eligible")
    snap = {
        "scope_version": SCOPE_VERSION, "date": str(today), "queries": QUERIES, "per_query": PER_QUERY,
        "official_dirs": OFFICIAL_DIRS, "min_skills": MIN_SKILLS, "n_packs": N_PACKS,
        "candidates": sorted(rows, key=lambda r: (-r["stars"], r["repo"])),
    }
    with open(args.out, "w") as f:
        json.dump(snap, f, indent=1)
    for r in eligible[: N_PACKS + N_RESERVE]:
        print(r["rank"], r["role"], r["stars"], r["repo"], r["subset"], r["skills"], r["commit"][:12])


if __name__ == "__main__":
    main()
