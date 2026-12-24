#!/usr/bin/env python3
"""Build each RevOps skill's references/profile-guidance.json from the wiki, for --profile.

Each skill installs on its own and only revops-complete-audit ships the wiki, so the wiki text a skill
needs to tailor its report travels with it. For every skill in TAILORED this reads complete-audit's
audit kit (references/audit-kit.json) and skill registry (references/skill-registry.json) and writes,
for each wiki failure mode the skill's checks evidence (registry crosswalk order): its title and page,
the checks that point to it (so a run can tell which fired), what the wiki says for each segment on the
failure mode's own page and its areas' pages, and its worked cases with their profiles and "How it
transfers" notes. Links and footnote markers are reduced to plain text, since the wiki's relative links
go nowhere inside another skill.

Usage:
  python3 tools/build_profile_guidance.py           # (re)write every file
  python3 tools/build_profile_guidance.py --check   # exit 1 if any file is out of date

Deterministic (no dates, no absolute paths). Standard library only.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT = os.path.join(ROOT, "skills", "revops-complete-audit", "references")
OUT_NAME = os.path.join("references", "profile-guidance.json")
VERSION = 1

# Skills whose advice changes with the company's profile, and so take --profile.
TAILORED = (
    "revops-account-plays", "revops-billing-collections", "revops-crm-data-audit", "revops-deal-desk",
    "revops-deal-inspection", "revops-icp-scoring", "revops-lead-lifecycle", "revops-marketing-performance",
    "revops-onboarding-support", "revops-partner-deals", "revops-pipeline-health-forecast",
    "revops-quota-capacity", "revops-renewals", "revops-stage-conversion", "revops-territories",
    "revops-win-loss",
)
# Skills left as they are, and why (the PR and SKILL.md say the same).
SKIPPED = {
    "revops-complete-audit": "already tailors its findings to the profile (case_match.py, run_audit.py)",
    "revops-board-deck-check": "a verdict on whether a stated number matches the data and its definition is the "
                               "same for every company",
    "revops-call-notes-to-crm": "extracts fields from what was said on a call; the profile changes no field",
    "revops-contract-extract": "extracts what a contract says, with page citations; TypeScript, no advice to tailor",
    "revops-cpq": "prices quotes from the company's own catalogue and rules; TypeScript, so it cannot load the "
                  "shared Python helper (a TypeScript port is a follow-up)",
    "revops-dashboards": "renders the data it is given; it gives no advice and maps to no wiki failure mode",
    "revops-outbound-compliance": "the consent rules depend on the recipient's country and type, not on the "
                                  "sender's segment",
}

_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_FOOT = re.compile(r"\[\^[^\]\s]+\]")
_SOURCE_TAG = re.compile(r"\[[A-Za-z0-9_.-]+: ([a-z][a-z -]*)\]")
_WIKI_REF = re.compile(r" \((?:references/wiki/)?[a-z0-9/-]+\.md(?:#[^)]*)?\)")


def plain(text):
    """Wiki Markdown to text that reads on its own outside the wiki: links become their label, and a source tag
    keeps its kind ("[gitdd: company]" -> "[company]") since its key resolves only inside the wiki."""
    text = _SOURCE_TAG.sub(r"[\1]", _WIKI_REF.sub("", _FOOT.sub("", _LINK.sub(r"\1", text))))
    return re.sub(r"\s+", " ", text).strip()


def home_areas(failure_modes, fm):
    """The area pages this skill is about: those at least two of its failure modes occur in (else the most
    shared ones). A failure mode's other areas belong to other skills, so their lines stay out of its report."""
    count = {}
    for slug in failure_modes:
        for a in fm[slug]["occurs_in"]:
            count[a["path"]] = count.get(a["path"], 0) + 1
    if not count:
        return set()
    floor = 2 if max(count.values()) >= 2 else max(count.values())
    return {p for p, n in count.items() if n >= floor}


def page(path):
    return path.lstrip("/")


def build(kit, registry, name):
    fm = {f["slug"]: f for f in kit["failure_modes"]}
    topics = {t["path"]: t for t in kit["topics"]}
    skill = next(s for s in registry["skills"] if s["name"] == name)
    order, checks = [], {}
    for c in skill.get("crosswalk", []):
        for slug in c["failure_modes"]:
            if slug not in checks:
                order.append(slug)
                checks[slug] = []
            loc = c["locate"]
            if loc not in checks[slug]:
                checks[slug].append(loc)
    out, used = [], set()
    home = home_areas(order, fm)
    for slug in order:
        f = fm[slug]
        areas = [{"page": page(a["path"]), "title": a["title"],
                  "by_segment": [{"segments": x["segments"], "text": plain(x["text"])}
                                 for x in topics.get(a["path"], {}).get("by_segment", [])]}
                 for a in f["occurs_in"] if a["path"] in home]
        cases = [c["path"] for c in f["cases"]] or [
            c for a in f["occurs_in"] for c in topics.get(a["path"], {}).get("cases", [])]
        cases = [c for i, c in enumerate(cases) if c not in cases[:i]]
        used.update(cases)
        out.append({"slug": slug, "title": f["title"], "page": page(f["path"]), "checks": checks[slug],
                    "by_segment": [{"segments": x["segments"], "text": plain(x["text"])} for x in f["by_segment"]],
                    "areas": areas, "cases": [page(c) for c in cases]})
    info = kit.get("cases", {})
    cases = {page(p): {"title": info[p]["title"], "profile": info[p].get("profile", {}),
                       "transfer": {k: plain(v) for k, v in info[p].get("transfer", {}).items()}}
             for p in sorted(used) if p in info}
    return {"guidance_version": VERSION, "skill": name,
            "about": "Generated by tools/build_profile_guidance.py from revops-complete-audit's wiki; do not edit. "
                     "Read by scripts/revops_profile.py when the skill runs with --profile.",
            "home_areas": sorted(page(p) for p in home), "failure_modes": out, "cases": cases}


def dump(doc):
    return json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if any file is out of date")
    a = ap.parse_args(argv)
    with open(os.path.join(AUDIT, "audit-kit.json"), encoding="utf-8") as fh:
        kit = json.load(fh)
    with open(os.path.join(AUDIT, "skill-registry.json"), encoding="utf-8") as fh:
        registry = json.load(fh)
    names = {s["name"] for s in registry["skills"]} | {"revops-complete-audit"}
    missing = sorted(names - set(TAILORED) - set(SKIPPED))
    if missing:
        print("not listed as tailored or skipped: %s" % ", ".join(missing), file=sys.stderr)
        return 1
    stale = []
    for name in TAILORED:
        path = os.path.join(ROOT, "skills", name, OUT_NAME)
        text = dump(build(kit, registry, name))
        try:
            with open(path, encoding="utf-8") as fh:
                current = fh.read()
        except OSError:
            current = None
        if current == text:
            continue
        if a.check:
            stale.append(os.path.relpath(path, ROOT))
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            print("wrote %s" % os.path.relpath(path, ROOT))
    if stale:
        print("out of date (run tools/build_profile_guidance.py): %s" % ", ".join(stale), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
