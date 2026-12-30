#!/usr/bin/env python3
"""Give every skill its wiki lookup: a copy of scripts/wiki.py and, for a skill installed alone, its own pages.

Each skill installs on its own and only revops-complete-audit ships the wiki. scripts/wiki.py searches that wiki
when it is installed, and otherwise reads references/wiki-pages.json, which this writes: the wiki pages the skill's
SKILL.md links to, plus the failure modes and metrics its checks map to in complete-audit's skill registry.

Usage:
  python3 tools/build_wiki_pages.py           # (re)write every file
  python3 tools/build_wiki_pages.py --check   # exit 1 if any file is out of date

Deterministic (no dates, no absolute paths). Standard library only.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
OWNER = "revops-complete-audit"
OWNER_SCRIPTS = os.path.join(SKILLS, OWNER, "scripts")
sys.path.insert(0, OWNER_SCRIPTS)
import wiki as lookup  # noqa: E402

LINK = re.compile(r"references/wiki/([a-z0-9/_-]+\.md)")


def names_in(value):
    """Every string in a registry entry, at any depth."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for v in value:
            yield from names_in(v)


def skill_texts(name):
    """SKILL.md and the references/guide-*.md files the slimmed body names: the skill's own instructions."""
    ref = os.path.join(SKILLS, name, "references")
    guides = sorted(f for f in os.listdir(ref) if f.startswith("guide-") and f.endswith(".md")) if os.path.isdir(ref) else []
    return [os.path.join(SKILLS, name, "SKILL.md")] + [os.path.join(ref, f) for f in guides]


def page_paths(name, registry, known):
    linked = set()
    for f in skill_texts(name):  # the body and the guide files its detail moved to
        with open(f, encoding="utf-8") as fh:
            linked |= set(LINK.findall(fh.read()))
    entry = next((s for s in registry["skills"] if s["name"] == name), {})
    slugs = {re.sub(r"\.md$", "", v).rsplit("/", 1)[-1] for v in names_in(entry)}
    mapped = {p for p in known if p.split("/")[0] in ("metrics", "failure-modes") and p.split("/")[-1][:-3] in slugs}
    return sorted((linked & known) | mapped)


def build(full, asks, registry, name):
    known = {p.lstrip("/") for p, n in full.w.nodes.items() if n["type"] != "Source"}
    pages = []
    for path in page_paths(name, registry, known):
        p = full.page(path)
        keep = {k: p[k] for k in ("path", "type", "title", "description", "id", "synonyms") if k in p}
        if asks.get(path):
            keep["asks"] = asks[path]
        pages.append(dict(keep, text=p["text"]))
    return {"about": "Wiki pages this skill uses, for scripts/wiki.py when revops-complete-audit is not installed. "
                     "Written by tools/build_wiki_pages.py; do not edit.", "pages": pages}


def wanted():
    """{path: content} of every file this keeps up to date."""
    full = lookup.Full(OWNER_SCRIPTS)
    refs = os.path.join(SKILLS, OWNER, "references")
    with open(os.path.join(refs, "skill-registry.json"), encoding="utf-8") as fh:
        registry = json.load(fh)
    with open(os.path.join(refs, "wiki", "search-aids.json"), encoding="utf-8") as fh:
        asks = json.load(fh)["pages"]
    with open(os.path.join(OWNER_SCRIPTS, "wiki.py"), encoding="utf-8") as fh:
        script = fh.read()
    out = {}
    for name in sorted(os.listdir(SKILLS)):
        if name == OWNER or not os.path.isfile(os.path.join(SKILLS, name, "SKILL.md")):
            continue
        out[os.path.join(SKILLS, name, "scripts", "wiki.py")] = script
        out[os.path.join(SKILLS, name, "references", "wiki-pages.json")] = \
            json.dumps(build(full, asks, registry, name), indent=1, ensure_ascii=False) + "\n"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if any file is out of date")
    a = ap.parse_args(argv)
    stale = []
    for path, content in wanted().items():
        old = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                old = fh.read()
        if old != content:
            stale.append(os.path.relpath(path, ROOT))
            if not a.check:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(content)
    print("%s: %d file(s)%s" % ("out of date" if a.check else "written", len(stale),
                                "".join("\n  " + s for s in stale)))
    return 1 if a.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
