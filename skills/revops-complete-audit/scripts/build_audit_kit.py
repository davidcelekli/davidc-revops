#!/usr/bin/env python3
"""Build the audit kit (question bank, failure modes, maturity rubrics) from the RevOps wiki.

The wiki is the single home of every auditor question, failure mode and rubric. This script reads it
with wiki_graph.load/build_graph and writes two generated files, so run_audit.py never has to parse
Markdown:

  references/audit-kit.json    every question, failure mode, area/topic, stage and segment
  references/question-bank.md  the same, readable

Usage:
  python3 build_audit_kit.py            # (re)write both files
  python3 build_audit_kit.py --check    # exit 1 if either file is out of date
  add --root PATH to read another wiki, --out-dir PATH to write elsewhere

Deterministic (no dates, no absolute paths). Standard library only, Python 3.9+.
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wiki_graph as wg  # noqa: E402
import case_match  # noqa: E402

SKILL_ROOT = os.path.normpath(os.path.join(HERE, ".."))
DEFAULT_OUT = os.path.join(SKILL_ROOT, "references")
KIT_NAME, BANK_NAME = "audit-kit.json", "question-bank.md"
KIT_VERSION = 2

ID_RE = re.compile(r"\b([A-Z]{3}-Q\d{2})\b")
QLINE_RE = re.compile(r"^[-*]\s+\*\*([A-Z]{3}-Q\d{2})\*\*\s*(.*)$")
SUB_RE = re.compile(r"^\s+[-*]\s+(Ask if|Skip if|Listen for|Follow-up):\s*(.*)$")
FOOT_RE = re.compile(r"\[\^([^\]\s]+)\]")
OWNER_RE = re.compile(r"^\**\s*Owners?\b")
SNAG_RE = re.compile(r"^\**\s*(Common snags?|What usually goes wrong)\b", re.I)
LEVEL_NAMES = {0: "None", 1: "Informal", 2: "Written", 3: "Enforced", 4: "Managed"}


# ---------------------------------------------------------------- text helpers

def section(body, title):
    """Text of '## title' up to the next '## ' heading, or None."""
    m = re.search(r"^## %s\s*$" % re.escape(title), body, re.M)
    if not m:
        return None
    nxt = re.search(r"^## ", body[m.end():], re.M)
    text = body[m.end(): m.end() + nxt.start()] if nxt else body[m.end():]
    return re.sub(r"^\[\^[^\]\s]+\]:.*$", "", text, flags=re.M)  # footnote definitions


def links(text, page_path):
    """[(label, wiki path)] for relative links in text."""
    out = []
    for label, target in wg.LINK_RE.findall(text):
        to = wg.resolve(target, page_path)
        if to:
            out.append((label, to))
    return out


def evidence_map(pages, page):
    """footnote id -> {"label": evidence label, "source": wiki path or None} for one page."""
    out = {}
    for s in wg.as_list(page["header"].get("sources")):
        if not isinstance(s, dict) or "id" not in s:
            continue
        res = str(s.get("resource", ""))
        path = wg.resolve(res, page["path"]) if res.endswith(".md") else None
        label = s.get("x-revops-evidence")
        if path and path in pages:
            label = pages[path]["header"].get("x-revops-evidence") or label
        out[str(s["id"])] = {"label": str(label or "none"), "source": path if path in pages else None}
    return out


def render(text, page, pages):
    """Make page-local Markdown safe to quote elsewhere.

    Footnotes [^id] become [id: label] with the evidence label from the page's sources; relative
    links become 'label (wiki/path.md)'. Returns (text, evidence list, unsourced flag)."""
    emap = evidence_map(pages, page)
    used = []

    def foot(m):
        fid = m.group(1)
        info = emap.get(fid, {"label": "none", "source": None})
        if fid not in used:
            used.append(fid)
        if info["label"] == "none":
            return "[%s: unsourced]" % fid if fid != "unsourced" else "[unsourced]"
        return "[%s: %s]" % (fid, info["label"])

    def link(m):
        label, target = m.group(1), m.group(2)
        to = wg.resolve(target, page["path"])
        return "%s (references/wiki/%s)" % (label, to.lstrip("/")) if to else label

    out = wg.LINK_RE.sub(link, text)
    out = FOOT_RE.sub(foot, out)
    out = re.sub(r"\s+", " ", out).strip()
    ev = [{"id": f, "label": emap.get(f, {}).get("label", "none"),
           "source": emap.get(f, {}).get("source")} for f in used]
    out = out.replace("**", "")
    # unsourced: cited, but only with [^unsourced]-style (label none) footnotes
    unsourced = bool(ev) and all(e["label"] == "none" for e in ev)
    return out, ev, unsourced


# Words on a wiki page that only make sense to someone reading that page or maintaining the wiki, and what a report says instead.
PAGE_WORDS = [(re.compile(a), b) for a, b in (
    (r" \((?:inference|the wiki's (?:own )?inference)\)", ""), (r"\(inference; no source states ([^)]*)\)", r"(no source states \1)"),
    (r" \([A-Z]{3}-[A-Z]\d{2}\)", ""), (r",? using the pack's [\w-]+ skill", ""),
    (r"\bis this page's recommendation\b", "is the wiki's own suggestion"), (r"\bThe public company above\b", "One public company"),
    (r"\bAt one company the maintainer worked at\b", "At one operator's company"), (r"\bthe maintainer('s)?\b", r"one operator\1"),
    (r"\bThe maintainer('s)?\b", r"One operator\1"), (r"\$(?=\d)", "USD "))]
AMOUNTS_NOTE = " These amounts are those companies' own, not a target: set yours in your own currency."
SURVEY_FIGURE = re.compile(r"\bvendor(?:'s|s')? (?:customer )?data\b|\bsurvey\b", re.I)


def for_reader(text, scopes=()):
    """Rendered page text as a report can print it: no page-only words, other companies' money marked as theirs, and a survey's or
    vendor's figure followed by who was asked, when and how many. `scopes`: the description of each such source, by footnote id."""
    for rx, to in PAGE_WORDS:
        text = rx.sub(to, text)
    if re.search(r"USD \d", text):
        text += AMOUNTS_NOTE
    for fid, about in scopes:
        cite = "[%s: " % fid
        for s in re.findall(r"(?:[^.;]|\.(?=\w))*[.;]?" + re.escape(cite), text):
            if re.search(r"\d", s[:-len(cite)]) and SURVEY_FIGURE.search(s):
                text = text.replace(cite, "(The figure comes from: %s.) %s" % (about.rstrip("."), cite), 1)
                break
    return re.sub(r"(?<=[.;])\(The figure", " (The figure", text)


def vendor_scopes(text, page, pages):
    """(footnote id, description of the source page) for each vendor or survey source the text cites."""
    out = []
    for fid, info in evidence_map(pages, page).items():
        if info["label"] in ("vendor", "survey") and info["source"] and "[^%s]" % fid in text:
            out.append((fid, str(pages[info["source"]]["header"].get("description") or "a source whose page gives no details")))
    return out


def items(sec):
    """Split a section into top-level items: bullets (with continuation lines) or paragraphs."""
    blocks, cur = [], []
    for line in sec.split("\n"):
        if re.match(r"^[-*]\s+", line):
            if cur:
                blocks.append(cur)
            cur = [re.sub(r"^[-*]\s+", "", line)]
        elif not line.strip():
            if cur:
                blocks.append(cur)
            cur = []
        elif cur:
            cur.append(re.sub(r"^[-*]\s+", "", line.strip()))
        else:
            cur = [line.strip()]
    if cur:
        blocks.append(cur)
    return [" ".join(b).strip() for b in blocks if " ".join(b).strip()]


def sentences(text):
    parts = re.split(r"(?<=[.!?])((?:\[\^[^\]\s]+\])*)\s+(?=[A-Z\[])", text)
    out = []
    for i in range(0, len(parts), 2):
        s = parts[i] + (parts[i + 1] if i + 1 < len(parts) else "")
        if s.strip():
            out.append(s.strip())
    return out


# ---------------------------------------------------------------- parsers

def parse_questions(page):
    """Yield raw question dicts from a page's 'Auditor questions' section."""
    sec = section(page["body"], "Auditor questions") or ""
    cur = None
    for line in sec.split("\n"):
        m = QLINE_RE.match(line)
        if m:
            if cur:
                yield cur
            cur = {"id": m.group(1), "text": m.group(2).strip(), "sub": {}, "_last": "text"}
            continue
        if cur is None:
            continue
        s = SUB_RE.match(line)
        if s:
            cur["sub"][s.group(1)] = s.group(2).strip()
            cur["_last"] = s.group(1)
        elif line.strip() and line.startswith(" ") and not line.strip().startswith("-"):
            if cur["_last"] == "text":
                cur["text"] += " " + line.strip()
            else:
                cur["sub"][cur["_last"]] += " " + line.strip()
        elif line.strip() and not line.startswith(" "):
            yield cur
            cur = None
    if cur:
        yield cur


def parse_rubric(page, pages):
    sec = section(page["body"], "Maturity rubric")
    if sec is None:
        return []
    levels = {}
    for line in sec.split("\n"):
        m = (re.match(r"^[-*]\s+\*\*([0-4])\s*(?:[—–,.:-]\s*)?([^:*]*?):?\*\*:?\s*(.*)$", line)
             or re.match(r"^\|\s*([0-4])\s*([A-Za-z][^|]*?)?\s*\|\s*(.+?)\s*\|\s*$", line))
        if not m or int(m.group(1)) in levels:
            continue
        lvl = int(m.group(1))
        text, ev, uns = render(m.group(3), page, pages)
        levels[lvl] = {"level": lvl, "name": (m.group(2) or "").strip() or LEVEL_NAMES[lvl],
                       "text": text, "evidence": ev, "unsourced": uns}
    return [levels[k] for k in sorted(levels)]


def parse_fix(page, pages):
    """(first three fix steps, owner, common snag) from the 'Fix' section.

    Bulleted sections give one step per bullet; prose sections give one step per sentence. The
    'Owner:' sentence and 'Common snag' lines are kept out of the steps, and a snag out of the owner. A sentence that only leads in to
    the next bullets ("The parts with evidence:") is dropped, because a step is read on its own."""
    sec = section(page["body"], "Fix") or ""
    bulleted = bool(re.search(r"^[-*]\s+", sec, re.M))
    owner_raw, steps = None, []
    for b in items(sec):
        parts = sentences(b)
        if OWNER_RE.match(b):
            owner_raw = owner_raw or b
            continue
        for s in parts:
            if re.search(r"\bOwners?:", s) and not owner_raw:
                owner_raw = s[s.find("Owner"):]
        parts = [s for s in parts if not re.search(r"\bOwners?:", s) and not SNAG_RE.match(s)]
        if len(parts) > 1 and parts[-1].rstrip().endswith(":"):
            parts.pop()
        if not parts:
            continue
        steps.extend([" ".join(parts)] if bulleted else parts)
    summary = []
    for s in steps[:3]:
        text, ev, uns = render(s, page, pages)
        summary.append({"text": for_reader(text, vendor_scopes(s, page, pages)), "evidence": ev, "unsourced": uns})
    owner, snag = None, None
    if owner_raw:
        at = owner_raw.find("Common snag:")
        if at > 0:
            text, ev, uns = render(owner_raw[at:], page, pages)
            snag = {"text": for_reader(text, vendor_scopes(owner_raw[at:], page, pages)), "evidence": ev, "unsourced": uns}
            owner_raw = owner_raw[:at].rstrip()
        text, ev, uns = render(owner_raw, page, pages)
        text = for_reader(text, vendor_scopes(owner_raw, page, pages))
        found = links(owner_raw, page["path"])
        owner = {"text": text,
                 "roles": sorted({p for _, p in found if p.startswith("/roles/")}),
                 "pages": sorted({p for _, p in found if not p.startswith("/roles/")})}
    return summary, owner, snag


# ---------------------------------------------------------------- build

def build_kit(root):
    pages, errors = wg.load(root)
    if errors:
        raise SystemExit("wiki has unreadable pages; fix them first:\n" +
                         "\n".join("  %s: %s" % e for e in errors))
    nodes, edges, graph_errors = wg.build_graph(root, pages)
    for path, msg in graph_errors:
        if path.split("/")[1] in ("areas", "connective", "failure-modes"):
            print("warning: %s: %s (cited text may point at a missing page)" % (path, msg),
                  file=sys.stderr)
    title = {n["path"]: n["title"] for n in nodes}
    ntype = {n["path"]: n["type"] for n in nodes}
    out_e, in_e = {}, {}
    for e in edges:
        out_e.setdefault((e["from"], e["rel"]), []).append(e["to"])
        in_e.setdefault((e["to"], e["rel"]), []).append(e["from"])

    def outs(p, rel):
        return sorted(set(out_e.get((p, rel), [])))

    def ins(p, rel):
        return sorted(set(in_e.get((p, rel), [])))

    def ref(paths):
        return [{"path": p, "title": title.get(p, p)} for p in paths]

    def by_segment(p, heading):
        """What the page says for particular segments (bullets or table rows that link segment pages)."""
        sec = section(pages[p]["body"], heading)
        items = case_match.segment_items(sec) or case_match.prose_items(sec)
        return [{"segments": slugs, "text": render(text, pages[p], pages)[0]} for slugs, text in items]

    # segments and their axis (from the tags list)
    segments = {}
    for p in sorted(pages):
        if ntype.get(p) != wg.SEG:
            continue
        tags = [t for t in wg.as_list(pages[p]["header"].get("tags")) if t != "segment"]
        segments[p] = {"slug": os.path.basename(p)[:-3], "path": p, "title": title[p],
                       "axis": tags[0] if tags else "other"}

    stages = []
    for n in nodes:
        if n["type"] == wg.STG:
            stages.append({"path": n["path"], "title": n["title"], "order": n.get("order", 99)})
    stages.sort(key=lambda s: (s["order"], s["path"]))
    stage_of = {}
    for p in pages:
        st = outs(p, "part_of")
        if st:
            stage_of[p] = st[0]

    # areas and connective topics, with their questions
    topics, questions = [], []
    for p in sorted(pages):
        if ntype.get(p) not in (wg.AREA, wg.CONN):
            continue
        page = pages[p]
        qs = list(parse_questions(page))
        code = qs[0]["id"][:3] if qs else wg.AREA_CODES.get(os.path.basename(p)[:-3], "")
        topics.append({
            "path": p, "title": title[p], "code": code,
            "kind": "area" if ntype[p] == wg.AREA else "connective",
            "stage": stage_of.get(p),
            "owned_by": ref(outs(p, "owned_by")),
            "rubric": parse_rubric(page, pages) if ntype[p] == wg.AREA else [],
            "failure_modes": ins(p, "occurs_in"),
            "templates": ins(p, "implements"),
            "cases": ins(p, "illustrates"),
            "by_segment": by_segment(p, "What good looks like by segment"),
            "questions": [q["id"] for q in qs],
        })
        for q in qs:
            sub = q["sub"]
            ask = [to for _, to in links(sub.get("Ask if", ""), p)]
            skip_line = sub.get("Skip if", "")
            skip_seg = [to for _, to in links(skip_line, p) if to in segments]
            skip_q = [i for i in ID_RE.findall(skip_line) if i != q["id"]]
            listen = [to for _, to in links(sub.get("Listen for", ""), p)]
            follow = sub.get("Follow-up", "")
            text, ev, _ = render(q["text"], page, pages)
            questions.append({
                "id": q["id"], "page": p, "page_title": title[p], "stage": stage_of.get(p),
                "text": text, "retired": "(retired)" in q["text"],
                "ask_if": sorted(set(s for s in ask if s in segments)),
                "ask_if_invalid": sorted(set(s for s in ask if s not in segments)),
                "skip_if": {"segments": sorted(set(skip_seg)), "questions": skip_q,
                            "text": render(skip_line, page, pages)[0] if skip_line else ""},
                "listen_for": [x for i, x in enumerate(listen) if x not in listen[:i]],
                "follow_up": render(follow, page, pages)[0] if follow else "",
                "follow_up_questions": [i for i in ID_RE.findall(follow) if i != q["id"]],
            })

    heard_by = {}
    for q in questions:
        for f in q["listen_for"]:
            heard_by.setdefault(f, []).append(q["id"])

    failure_modes = []
    for p in sorted(pages):
        if ntype.get(p) != wg.FM:
            continue
        h = pages[p]["header"]
        fix, owner, snag = parse_fix(pages[p], pages)
        occurs = outs(p, "occurs_in")
        area_roles = sorted({r for a in occurs for r in outs(a, "owned_by")})
        fm = {
            "path": p, "slug": os.path.basename(p)[:-3], "title": title[p],
            "description": h.get("description", ""),
            "severity": h.get("x-revops-severity") or None,
            "effort": h.get("x-revops-effort") or None,
            "occurs_in": ref(occurs),
            "stages": sorted({stage_of[a] for a in occurs if a in stage_of}),
            "causes": outs(p, "causes"), "caused_by": ins(p, "causes"),
            "signalled_by": ref(outs(p, "signalled_by")),
            "fix_verified_by": ref(outs(p, "fix_verified_by")),
            "applies_to": outs(p, "applies_to"),
            "fix_summary": fix,
            "owner": owner,
            "snag": snag,
            "owner_roles_from_areas": ref(area_roles),
            "templates": ref(ins(p, "implements")),
            "cases": ref(ins(p, "illustrates")),
            "by_segment": by_segment(p, "Varies by segment"),
            "questions": sorted(heard_by.get(p, [])),
        }
        fm["gaps"] = [k for k, v in (("severity", fm["severity"]), ("effort", fm["effort"]),
                                     ("occurs_in", occurs), ("signalled_by", fm["signalled_by"]),
                                     ("fix_verified_by", fm["fix_verified_by"]),
                                     ("fix", fix), ("owner", owner or area_roles),
                                     ("question", fm["questions"])) if not v]
        failure_modes.append(fm)

    # every case's profile and "How it transfers" lines, so run_audit.py can rank cases for a company
    cases = {}
    for p in sorted(pages):
        if ntype.get(p) != wg.CASE:
            continue
        prof = pages[p]["header"].get("x-revops-case-profile")
        raw, _ = case_match.parse_transfer(section(pages[p]["body"], case_match.TRANSFER_HEADING))
        cases[p] = {"title": title[p],
                    "profile": prof if isinstance(prof, dict) else {},
                    "transfer": {k: render(v, pages[p], pages)[0] for k, v in (raw or {}).items()}}

    # titles for every page the kit points at, so run_audit.py never opens the wiki
    referenced = set()
    for t in topics:
        referenced.update(t["templates"] + t["cases"] + t["failure_modes"])
    for f in failure_modes:
        referenced.update(f["causes"] + f["caused_by"] + f["applies_to"])
        referenced.update(f["owner"]["roles"] if f["owner"] else [])
    return {
        "kit_version": KIT_VERSION,
        "generated_from": "references/wiki (run scripts/build_audit_kit.py to refresh)",
        "counts": {"questions": len([q for q in questions if not q["retired"]]),
                   "failure_modes": len(failure_modes),
                   "areas": len([t for t in topics if t["kind"] == "area"]),
                   "connective_topics": len([t for t in topics if t["kind"] == "connective"]),
                   "rubrics": len([t for t in topics if t["rubric"]]),
                   "segments": len(segments), "stages": len(stages)},
        "stages": stages,
        "segments": [segments[k] for k in sorted(segments)],
        "topics": topics,
        "questions": questions,
        "failure_modes": failure_modes,
        "cases": cases,
        "titles": {p: title[p] for p in sorted(referenced) if p in title},
    }


# ---------------------------------------------------------------- render

def ev_suffix(item):
    return " *(unsourced: a hypothesis, not established)*" if item.get("unsourced") else ""


def render_bank(kit):
    T = {t["path"]: t for t in kit["topics"]}
    F = {f["path"]: f for f in kit["failure_modes"]}
    seg = {s["path"]: s["title"] for s in kit["segments"]}
    c = kit["counts"]
    out = ["# RevOps audit question bank\n\n",
           "Generated by `scripts/build_audit_kit.py` from `references/wiki/`. Do not edit by hand: "
           "change the wiki page, then rebuild. Brackets after a statement give the footnote id and "
           "its evidence label from the wiki; `none` means unsourced.\n\n",
           "%d questions, %d failure modes, %d areas with %d maturity rubrics, %d connective topics, "
           "%d segments, %d stages.\n" % (c["questions"], c["failure_modes"], c["areas"], c["rubrics"],
                                          c["connective_topics"], c["segments"], c["stages"])]
    for st in kit["stages"]:
        out.append("\n## %d. %s\n\nStage page: `%s`\n" % (st["order"], st["title"], st["path"].lstrip("/")))
        for t in [t for t in kit["topics"] if t["stage"] == st["path"]]:
            out.append("\n### %s (%s, %s)\n\nPage: `%s`\n\n" % (t["title"], t["code"], t["kind"],
                                                                t["path"].lstrip("/")))
            for qid in t["questions"]:
                q = next(x for x in kit["questions"] if x["id"] == qid)
                out.append("- **%s**%s %s\n" % (qid, " (retired)" if q["retired"] else "", q["text"]))
                if q["ask_if"]:
                    out.append("  - Ask if: %s\n" % ", ".join(seg[s] for s in q["ask_if"]))
                if q["skip_if"]["text"]:
                    out.append("  - Skip if: %s\n" % q["skip_if"]["text"])
                if q["listen_for"]:
                    out.append("  - Listen for: %s\n" % ", ".join(
                        F[f]["title"] if f in F else f for f in q["listen_for"]))
                if q["follow_up"]:
                    out.append("  - Follow-up: %s\n" % q["follow_up"])
            if t["rubric"]:
                out.append("\nMaturity rubric:\n\n| Level | What an auditor can observe |\n|---|---|\n")
                for r in t["rubric"]:
                    out.append("| %d %s | %s |\n" % (r["level"], r["name"], r["text"].replace("|", "/")))
    out.append("\n## Failure modes\n\nSorted by severity, then effort. Signal = the metric that reveals "
               "it; Proof = the metric that shows the fix worked.\n\n")
    sev = {"high": 0, "medium": 1, "low": 2, None: 3}
    eff = {"S": 0, "M": 1, "L": 2, None: 3}
    for f in sorted(kit["failure_modes"], key=lambda f: (sev[f["severity"]], eff[f["effort"]], f["path"])):
        out.append("### %s\n\n`%s` · severity %s · effort %s · areas: %s\n\n" % (
            f["title"], f["path"].lstrip("/"), f["severity"] or "not set", f["effort"] or "not set",
            ", ".join(a["title"] for a in f["occurs_in"]) or "none"))
        out.append("- Heard in: %s\n" % (", ".join(f["questions"]) or "no question links it"))
        out.append("- Signal: %s\n" % (", ".join(m["title"] for m in f["signalled_by"]) or "not in wiki"))
        out.append("- Proof: %s\n" % (", ".join(m["title"] for m in f["fix_verified_by"]) or "not in wiki"))
        for s in f["fix_summary"]:
            out.append("- Fix: %s%s\n" % (s["text"], ev_suffix(s)))
        owner = f["owner"]["text"] if f["owner"] else "not stated on the page"
        out.append("- %s\n" % (owner if owner.lower().startswith("owner") else "Owner: " + owner))
        if f["snag"]:
            out.append("- %s\n" % f["snag"]["text"])
        if f["owner_roles_from_areas"]:
            out.append("- Area owners: %s\n" % ", ".join(r["title"] for r in f["owner_roles_from_areas"]))
        if f["templates"]:
            out.append("- Templates: %s\n" % ", ".join("`%s`" % t["path"].lstrip("/") for t in f["templates"]))
        if f["cases"]:
            out.append("- Cases: %s\n" % ", ".join("`%s`" % t["path"].lstrip("/") for t in f["cases"]))
        out.append("\n")
    return "".join(out)


def expected(root):
    kit = build_kit(root)
    return {KIT_NAME: json.dumps(kit, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
            BANK_NAME: render_bank(kit)}, kit


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=wg.DEFAULT_ROOT, help="wiki folder")
    ap.add_argument("--out-dir", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="exit 1 if the generated files are stale")
    a = ap.parse_args(argv)
    files, kit = expected(os.path.abspath(a.root))
    if a.check:
        stale = []
        for name, want in files.items():
            path = os.path.join(a.out_dir, name)
            got = open(path, encoding="utf-8").read() if os.path.exists(path) else None
            if got != want:
                stale.append(name)
        if stale:
            print("out of date: %s (run scripts/build_audit_kit.py)" % ", ".join(stale))
            return 1
        print("audit kit is up to date")
        return 0
    os.makedirs(a.out_dir, exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(a.out_dir, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    c = kit["counts"]
    print("wrote %s and %s: %d questions, %d failure modes, %d areas (%d rubrics), %d connective topics"
          % (KIT_NAME, BANK_NAME, c["questions"], c["failure_modes"], c["areas"], c["rubrics"],
             c["connective_topics"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
