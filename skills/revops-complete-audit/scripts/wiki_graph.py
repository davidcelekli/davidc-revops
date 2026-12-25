#!/usr/bin/env python3
"""Lint and build the revops-complete-audit knowledge wiki.

The wiki is a folder of Markdown pages, each with a small YAML header (Open
Knowledge Format v0.3 plus `x-revops-*` keys). Each page is a node. Typed edges
are declared once in a page's `x-revops-relations` list, and links in the body
text count as untyped edges. The rules are in references/wiki/SCHEMA.md.

Usage:
  python3 wiki_graph.py lint     # errors (exit 1) plus the research backlog
  python3 wiki_graph.py build    # rewrite index.md and graph.json from the pages
  python3 wiki_graph.py check    # exit 1 if index.md or graph.json is out of date
  add --root PATH to work on another wiki folder, --json for machine output,
  --verbose to list every backlog item

Standard library only, Python 3.9+.
"""

import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import case_match  # noqa: E402

DEFAULT_ROOT = os.path.normpath(os.path.join(HERE, "..", "references", "wiki"))

# Files at any level that are not nodes. index.md and log.md are OKF's reserved
# names. CONTEXT.md and SCHEMA.md are routing and rules, not knowledge.
NOT_NODES = {"index.md", "log.md", "CONTEXT.md", "SCHEMA.md", "README.md", "AGENTS.md"}
GENERATED = ("index.md", "graph.json", "metrics.json")
VOCAB_FILE = "metric-vocabulary.json"
REGISTRY_FILE = os.path.join("..", "skill-registry.json")
SPEC_REQUIRED = ("kind", "unit", "aggregation", "window", "cohort", "grain", "direction")
SPEC_LISTS = ("stats", "excludes", "splits", "inputs")
SPEC_FIELDS = set(SPEC_REQUIRED) | set(SPEC_LISTS) | {"clock"}
HINT_MAX = 240

# type -> folder it must live in ("" = wiki root)
TYPES = {
    "Overview": "",
    "Stage": "stages",
    "Funnel Area": "areas",
    "Connective Topic": "connective",
    "Failure Mode": "failure-modes",
    "Metric": "metrics",
    "Role": "roles",
    "Template": "templates",
    "Case Study": "cases",
    "Segment": "segments",
    "Source": "sources",
    "Glossary": "",
    "Reading List": "",
}
TYPE_ORDER = list(TYPES)

# relation -> (allowed "from" types, allowed "to" types)
AREA, CONN, FM, MET, SEG = "Funnel Area", "Connective Topic", "Failure Mode", "Metric", "Segment"
OVR, STG, ROLE, TPL, CASE = "Overview", "Stage", "Role", "Template", "Case Study"
RELATIONS = {
    # Flow of work and customers through the funnel
    "hands_off_to": ({AREA}, {AREA}),
    # What an area or shared topic leans on
    "governed_by": ({AREA, CONN}, {CONN}),
    "runs_on": ({AREA, CONN}, {CONN}),
    "reviewed_in": ({AREA, CONN, MET}, {CONN}),
    # Diagnosis: where a failure shows up, what it leads to, how it is seen and how a fix is proved
    "occurs_in": ({FM}, {AREA, CONN}),
    "causes": ({FM}, {FM}),
    "signalled_by": ({FM}, {MET}),
    "fix_verified_by": ({FM}, {MET}),
    # Measurement
    "measures": ({MET}, {AREA, CONN}),
    "input_to": ({MET}, {MET}),
    "leading_indicator_of": ({MET}, {MET}),
    # Layers and ownership
    "part_of": ({AREA, CONN}, {STG}),
    "owned_by": ({AREA, CONN, MET, TPL}, {ROLE}),
    "reports_to": ({ROLE}, {ROLE}),
    "implements": ({TPL}, {AREA, CONN, MET, FM}),
    "illustrates": ({CASE}, {AREA, CONN, FM, MET}),
    # Scope and evidence
    "applies_to": ({AREA, CONN, FM, MET, ROLE, TPL}, {SEG}),
    "contradicts": ({FM, MET}, {FM, MET}),
}

# Edges the script derives itself: body links, and `sources` entries that point at a Source page.
BUILT_IN = ("link", "cites")

# Required "## " headings, in order, per type.
HEADINGS = {
    OVR: ["How to use this wiki", "The revenue engine", "Stages", "The RevOps operating system",
          "Where to go deeper"],
    STG: ["Summary", "Areas and topics in this stage", "What good looks like", "Key metrics",
          "Top failure modes", "Handoffs in and out", "Go deeper"],
    ROLE: ["Summary", "Responsibilities", "Skills and tools", "When to hire", "How the role is measured",
           "Variations by company type"],
    TPL: ["Purpose", "Template", "How to adapt", "Pitfalls"],
    CASE: ["Situation", "What was wrong", "What changed", "Results", "Lessons"],
    AREA: ["Summary", "Scope", "Operator view", "What good looks like by segment", "Practices", "Metrics",
           "Failure modes", "Auditor questions", "Maturity rubric", "Handoffs", "Evidence gaps"],
    CONN: ["Summary", "Scope", "Operator view", "How it works", "What good looks like by segment", "Metrics",
           "Failure modes", "Auditor questions", "Evidence gaps"],
    FM: ["What happens", "Signal", "How to check", "Fix", "How to verify the fix",
         "What good looks like", "Varies by segment"],
    MET: ["Definition", "Formula", "When and how it is measured", "Benchmarks",
          "What good looks like", "Pitfalls"],
    SEG: ["Definition", "How practice differs", "What good looks like"],
    "Source": ["What it is", "What it supports", "Limits and bias"],
}

AREA_CODES = {
    "marketing": "MKT", "sdr-bdr": "SDR", "sales": "SAL", "cpq-quoting": "CPQ",
    "deal-desk": "DDK", "closed-won-handoff": "CWH", "procurement-security-review": "PSC",
    "finance-revenue-recognition": "FIN", "billing-collections": "BIL",
    "onboarding-implementation": "ONB", "customer-success": "CSM",
    "renewals-expansion": "REN", "customer-support": "SUP",
}
EVIDENCE = {"standard", "filing", "research", "survey", "company", "practitioner", "vendor",
            "operator", "pack-default", "none"}
STATUSES = {"draft", "stable", "deprecated"}
SEVERITY = {"high", "medium", "low"}
EFFORT = {"S", "M", "L"}

LINK_RE = re.compile(r"(?<!!)\[([^\]\n]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FOOTREF_RE = re.compile(r"\[\^([^\]\s]+)\](?!:)")
FOOTDEF_RE = re.compile(r"^\[\^([^\]\s]+)\]:", re.M)
ITEM_RE = re.compile(r"^\s*[-*]\s+\*\*([A-Z]{3})-([PQH])(\d{2})\*\*", re.M)


# ---------------------------------------------------------------- YAML subset

class HeaderError(ValueError):
    pass


def _strip_comment(s):
    """Drop a trailing ' # comment' that is outside quotes."""
    quote = None
    for i, ch in enumerate(s):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or s[i - 1] in " \t"):
            return s[:i].rstrip()
    return s.rstrip()


def _parse_flow(s, pos=0):
    """Parse one flow value starting at s[pos]. Returns (value, next_pos)."""
    n = len(s)
    while pos < n and s[pos] == " ":
        pos += 1
    if pos >= n:
        return "", pos
    ch = s[pos]
    if ch in "\"'":
        end = pos + 1
        out = []
        while end < n:
            c = s[end]
            if ch == '"' and c == "\\" and end + 1 < n:
                esc = s[end + 1]
                if esc == "u" and re.match(r"[0-9a-fA-F]{4}", s[end + 2:end + 6]):
                    out.append(chr(int(s[end + 2:end + 6], 16)))
                    end += 6
                    continue
                out.append({"n": "\n", "t": "\t", "0": "\0"}.get(esc, esc))
                end += 2
                continue
            if c == ch:
                if ch == "'" and end + 1 < n and s[end + 1] == "'":
                    out.append("'")
                    end += 2
                    continue
                return "".join(out), end + 1
            out.append(c)
            end += 1
        raise HeaderError("unclosed quote in: " + s)
    if ch == "[":
        items, pos = [], pos + 1
        while True:
            while pos < n and s[pos] == " ":
                pos += 1
            if pos < n and s[pos] == "]":
                return items, pos + 1
            val, pos = _parse_flow(s, pos)
            items.append(val)
            while pos < n and s[pos] == " ":
                pos += 1
            if pos < n and s[pos] == ",":
                pos += 1
            elif pos < n and s[pos] == "]":
                return items, pos + 1
            else:
                raise HeaderError("bad list: " + s)
    if ch == "{":
        obj, pos = {}, pos + 1
        while True:
            while pos < n and s[pos] == " ":
                pos += 1
            if pos < n and s[pos] == "}":
                return obj, pos + 1
            m = re.compile(r"([A-Za-z0-9_.-]+)\s*:\s").match(s, pos)
            if not m:
                raise HeaderError("bad mapping: " + s)
            key = m.group(1)
            if key in obj:
                raise HeaderError("duplicate key '%s' in: %s" % (key, s))
            val, pos = _parse_flow(s, m.end())
            obj[key] = val
            while pos < n and s[pos] == " ":
                pos += 1
            if pos < n and s[pos] == ",":
                pos += 1
            elif pos < n and s[pos] == "}":
                return obj, pos + 1
            else:
                raise HeaderError("bad mapping: " + s)
    # plain scalar: up to , ] } at flow level
    end = pos
    while end < n and s[end] not in ",]}":
        end += 1
    val = s[pos:end].strip()
    if ": " in val:
        raise HeaderError("quote this value, it contains ': ': " + val)
    return val, end


def parse_value(raw):
    raw = _strip_comment(raw).strip()
    if raw == "":
        return ""
    if raw[0] in "[{\"'":
        val, pos = _parse_flow(raw)
        if raw[pos:].strip():
            raise HeaderError("unexpected text after value: " + raw)
        return val
    if ": " in raw:
        raise HeaderError("quote this value, it contains ': ': " + raw)
    return raw


def parse_header(text):
    """Split a page into (header dict or None, body). Raises HeaderError."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 3)
    if end == -1:
        if text.endswith("\n---"):
            end = len(text) - 4
        else:
            raise HeaderError("header has no closing ---")
    block = text[4:end + 1]
    body = text[end + 5:]
    data, key = {}, None
    for line in block.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith(" ") or line.startswith("\t"):
            item = line.strip()
            if key is None or not item.startswith("- "):
                raise HeaderError("unexpected indented line: " + line)
            if not isinstance(data[key], list):
                raise HeaderError("'%s' mixes a value and list items" % key)
            data[key].append(parse_value(item[2:]))
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+):(?:\s+(.*))?$", line)
        if not m:
            raise HeaderError("not a 'key: value' line: " + line)
        key = m.group(1)
        if key in data:
            raise HeaderError("duplicate key: " + key)
        rest = m.group(2) or ""
        data[key] = parse_value(rest) if _strip_comment(rest).strip() else []
    return data, body


# ---------------------------------------------------------------- loading

def _code_spans_removed(body):
    """Body text with fenced blocks and inline code blanked, line count kept."""
    out, fenced = [], False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else re.sub(r"`[^`\n]*`", "", line))
    return "\n".join(out)


def as_list(v):
    if v in (None, "", []):
        return []
    return v if isinstance(v, list) else [v]


def load(root):
    """Read every .md file under root. Returns (pages, errors)."""
    pages, errors = {}, []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for fn in sorted(filenames):
            if not fn.endswith(".md") or fn.startswith(".") or fn in NOT_NODES:
                continue
            full = os.path.join(dirpath, fn)
            rel = "/" + os.path.relpath(full, root).replace(os.sep, "/")
            with open(full, encoding="utf-8") as fh:
                text = fh.read()
            try:
                header, body = parse_header(text)
            except HeaderError as e:
                errors.append((rel, "header: %s" % e))
                continue
            if not header or not header.get("type"):
                errors.append((rel, "no header with a 'type' (every page here must be a node)"))
                continue
            pages[rel] = {"path": rel, "header": header, "body": body,
                          "clean": _code_spans_removed(body)}
    return pages, errors


def resolve(target, page_path):
    """Resolve a link target to a wiki path ('/x/y.md'), or None if external."""
    target = target.split("#", 1)[0]
    if not target or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
        return None
    if target.startswith("/"):
        path = target
    else:
        path = os.path.normpath(os.path.join(os.path.dirname(page_path), target))
    path = path.replace(os.sep, "/")
    return path if path.startswith("/") else "/" + path


# ---------------------------------------------------------------- graph

def build_graph(root, pages):
    """Return (nodes, edges, errors). Edges are typed relations plus body links."""
    errors, edges = [], []
    for path, p in sorted(pages.items()):
        h = p["header"]
        for rel_obj in as_list(h.get("x-revops-relations")):
            if not isinstance(rel_obj, dict) or "rel" not in rel_obj or "to" not in rel_obj:
                errors.append((path, "relation needs {rel, to}: %r" % (rel_obj,)))
                continue
            to = resolve(rel_obj["to"], path)
            edges.append({"from": path, "to": to or rel_obj["to"], "rel": rel_obj["rel"],
                          "note": rel_obj.get("note", "")})
        for src in as_list(h.get("sources")):
            res = str(src.get("resource", "")) if isinstance(src, dict) else ""
            to = resolve(res, path) if res.endswith(".md") else None
            if to and to in pages:
                edges.append({"from": path, "to": to, "rel": "cites", "note": src.get("id", "")})
        seen = set()
        for _, target in LINK_RE.findall(p["clean"]):
            to = resolve(target, path)
            if to is None:
                continue
            if target.startswith("/"):
                errors.append((path, "body link must be relative (GitHub resolves '/' from the "
                                     "repository root): %s" % target))
            if not os.path.exists(os.path.join(root, to.lstrip("/"))):
                errors.append((path, "broken link: %s" % target))
                continue
            if to in pages and to != path and to not in seen:
                seen.add(to)
                edges.append({"from": path, "to": to, "rel": "link", "note": ""})
    nodes = []
    for path, p in sorted(pages.items()):
        h = p["header"]
        nodes.append({
            "path": path, "type": h.get("type"),
            "title": h.get("title") or os.path.basename(path)[:-3],
            "description": h.get("description", ""),
            "status": h.get("status") or "stable",
            "tags": as_list(h.get("tags")),
        })
        if str(h.get("x-revops-order", "")).isdigit():
            nodes[-1]["order"] = int(h["x-revops-order"])
        if h.get("x-revops-id"):
            nodes[-1]["id"] = h["x-revops-id"]
        if as_list(h.get("x-revops-synonyms")):
            nodes[-1]["synonyms"] = as_list(h.get("x-revops-synonyms"))
        if isinstance(h.get("x-revops-case-profile"), dict):
            nodes[-1]["case_profile"] = h["x-revops-case-profile"]
    return nodes, edges, errors


# ---------------------------------------------------------------- lint

def _headings(body):
    return [m.group(1).strip() for m in re.finditer(r"^## (.+)$", _code_spans_removed(body), re.M)]


def _question_blocks(clean):
    """Yield (id, block text) for each auditor question item."""
    lines = clean.split("\n")
    for i, line in enumerate(lines):
        m = ITEM_RE.match(line)
        if not m or m.group(2) != "Q":
            continue
        block = [line]
        for nxt in lines[i + 1:]:
            if ITEM_RE.match(nxt) or nxt.startswith("#"):
                break
            block.append(nxt)
        yield "%s-Q%s" % (m.group(1), m.group(3)), "\n".join(block)


SUMMARY_TYPES = {AREA, CONN, STG, ROLE}
SUMMARY_MAX_WORDS = 350


def _section(clean, title):
    m = re.search(r"^## %s\s*$" % re.escape(title), clean, re.M)
    if not m:
        return None
    nxt = re.search(r"^## ", clean[m.end():], re.M)
    return clean[m.end(): m.end() + nxt.start()] if nxt else clean[m.end():]


def segment_axes(pages):
    """Segment slug -> axis, read from each Segment page's tags as the audit kit reads it."""
    out = {}
    for path, pg in pages.items():
        if pg["header"].get("type") == SEG:
            tags = [t for t in as_list(pg["header"].get("tags")) if t != "segment"]
            out[os.path.basename(path)[:-3]] = tags[0] if tags else "other"
    return out


def _lint_case(path, pg, seg_axis, backlog):
    """A Case Study's profile and transfer section. Public cases need both; others go to the backlog."""
    errors, public = [], os.path.basename(path).startswith("public-")
    h = pg["header"]
    if "x-revops-case-profile" in h:
        errors += case_match.validate_profile(h["x-revops-case-profile"], seg_axis)
    elif public:
        errors.append("public case needs x-revops-case-profile (use {} when nothing is known)")
    else:
        backlog.append((path, "case has no x-revops-case-profile yet"))
    sec = _section(pg["clean"], case_match.TRANSFER_HEADING)
    if sec is None:
        if public:
            errors.append("public case needs a '## %s' section" % case_match.TRANSFER_HEADING)
        else:
            backlog.append((path, "case has no '%s' section yet" % case_match.TRANSFER_HEADING))
    else:
        errors += case_match.parse_transfer(sec)[1]
    return errors


def lint(root, today=None):
    today = today or datetime.date.today().isoformat()
    pages, errors = load(root)
    nodes, edges, gerr = build_graph(root, pages)
    errors += gerr
    backlog = []
    types = {p: pg["header"].get("type") for p, pg in pages.items()}
    seg_axis = segment_axes(pages)
    item_ids = {}

    for path, pg in sorted(pages.items()):
        h, t = pg["header"], pg["header"].get("type")
        folder = os.path.dirname(path).lstrip("/")
        if t not in TYPES:
            errors.append((path, "unknown type '%s' (allowed: %s)" % (t, ", ".join(TYPE_ORDER))))
            continue
        if folder != TYPES[t]:
            errors.append((path, "a %s page belongs in '%s/'" % (t, TYPES[t] or "the root")))
        status = h.get("status") or "stable"
        if status not in STATUSES:
            errors.append((path, "status must be draft, stable or deprecated"))
        if status == "draft":
            backlog.append((path, "draft: not yet reviewed by the maintainer"))
        if t in HEADINGS:
            got, want = _headings(pg["body"]), HEADINGS[t]
            if t == CASE and got == want + [case_match.TRANSFER_HEADING]:
                want = got
            if got != want:
                errors.append((path, "headings must be exactly, in order: %s (found: %s)"
                               % (" | ".join(want), " | ".join(got) or "none")))
        if t in SUMMARY_TYPES:
            summ = _section(pg["clean"], "Summary")
            if summ is not None:
                words = len(summ.split())
                if words > SUMMARY_MAX_WORDS:
                    errors.append((path, "Summary has %d words; keep it to %d" % (words, SUMMARY_MAX_WORDS)))
                if "[^unsourced]" in summ:
                    errors.append((path, "Summary may not contain [^unsourced] claims"))
                if not summ.strip() or "_Not written yet._" in summ:
                    backlog.append((path, "Summary not written yet"))
        if t == CASE:
            errors += [(path, e) for e in _lint_case(path, pg, seg_axis, backlog)]
        if t == STG and not str(h.get("x-revops-order", "")).isdigit():
            errors.append((path, "Stage page needs an integer x-revops-order"))
        stale = h.get("stale_after")
        if stale and str(stale)[:10] <= today:
            backlog.append((path, "stale since %s: recheck the evidence" % stale))

        # sources and footnotes
        src_ids, outside = set(), 0
        for s in as_list(h.get("sources")):
            if not isinstance(s, dict) or not s.get("resource"):
                errors.append((path, "each sources entry needs a resource: %r" % (s,)))
                continue
            if s.get("id"):
                if s["id"] in src_ids:
                    errors.append((path, "duplicate sources id: %s" % s["id"]))
                src_ids.add(s["id"])
            res = str(s["resource"])
            target = resolve(res, path) if res.endswith(".md") else None
            if target:
                if types.get(target) != "Source":
                    errors.append((path, "sources entry %s must point at a Source page" % res))
                else:
                    outside += 1
            ev = s.get("x-revops-evidence")
            if ev and ev not in EVIDENCE:
                errors.append((path, "unknown evidence label '%s'" % ev))
        refs = set(FOOTREF_RE.findall(pg["clean"]))
        defs = set(FOOTDEF_RE.findall(pg["clean"]))
        for r in sorted(refs - src_ids):
            errors.append((path, "footnote [^%s] has no matching sources id" % r))
        for r in sorted(refs - defs):
            errors.append((path, "footnote [^%s] is used but never defined" % r))
        if "unsourced" in refs:
            if t in (OVR, STG):
                errors.append((path, "%s page (Layer %d) may not contain [^unsourced] claims"
                               % (t, 0 if t == OVR else 1)))
            else:
                backlog.append((path, "has claims marked [^unsourced]"))
        if t == "Source":
            for key in ("resource", "x-revops-published", "x-revops-read", "x-revops-evidence",
                        "x-revops-licence"):
                if not h.get(key):
                    errors.append((path, "Source page needs '%s'" % key))
            if h.get("x-revops-evidence") and h["x-revops-evidence"] not in EVIDENCE:
                errors.append((path, "unknown evidence label '%s'" % h["x-revops-evidence"]))
        elif t != "Segment" and status != "draft" and outside == 0:
            backlog.append((path, "reviewed but cites no outside source yet"))

        if t == FM:
            for key, allowed in (("x-revops-severity", SEVERITY), ("x-revops-effort", EFFORT)):
                val = h.get(key)
                if not val:
                    backlog.append((path, "failure mode has no '%s'" % key))
                elif val not in allowed:
                    errors.append((path, "%s must be one of %s" % (key, ", ".join(sorted(allowed)))))
        if refs and outside == 0 and t != "Source" and refs <= {"operator", "unsourced"} \
                and "operator" in refs:
            backlog.append((path, "operator-only evidence: no outside source yet"))

        # item IDs
        code = AREA_CODES.get(os.path.basename(path)[:-3]) if t == AREA else None
        if t == AREA and code is None:
            errors.append((path, "unknown funnel area file name (see AREA_CODES)"))
        for m in ITEM_RE.finditer(pg["clean"]):
            iid = "%s-%s%s" % m.groups()
            if iid in item_ids:
                errors.append((path, "item ID %s is already used in %s" % (iid, item_ids[iid])))
            item_ids[iid] = path
            if t == AREA and code and m.group(1) != code:
                errors.append((path, "item %s should start with %s" % (iid, code)))
        for qid, block in _question_blocks(pg["clean"]):
            for cond in re.findall(r"^\s*[-*]\s+(?:Ask|Skip) if:(.*)$", block, re.M):
                for _, tg in LINK_RE.findall(cond):
                    x = resolve(tg, path)
                    if x and types.get(x) != SEG:
                        errors.append((path, "%s: 'Ask if' / 'Skip if' links must point at "
                                             "segment pages: %s" % (qid, tg)))
            linked = [resolve(tg, path) for _, tg in LINK_RE.findall(block)]
            if not any(x and types.get(x) == FM for x in linked):
                backlog.append((path, "%s has no 'Listen for' link to a failure mode" % qid))

    # typed edges: vocabulary, target, domain and range
    out_rels = {}
    for e in edges:
        if e["rel"] in BUILT_IN:
            continue
        out_rels.setdefault(e["from"], set()).add(e["rel"])
        if e["rel"] not in RELATIONS:
            errors.append((e["from"], "unknown relation '%s'" % e["rel"]))
            continue
        if e["to"] not in pages:
            errors.append((e["from"], "%s points at a page that doesn't exist: %s"
                           % (e["rel"], e["to"])))
            continue
        dom, rng = RELATIONS[e["rel"]]
        ft, tt = types.get(e["from"]), types.get(e["to"])
        if ft not in dom or tt not in rng:
            errors.append((e["from"], "%s can't join %s -> %s" % (e["rel"], ft, tt)))

    linked = set()
    for e in edges:
        linked.add(e["from"])
        linked.add(e["to"])
    in_occurs = {e["to"] for e in edges if e["rel"] == "occurs_in"}
    computed = registry_measures(root) if load_vocab(root) is not None else None
    for path, t in sorted(types.items()):
        if t == FM:
            for need in ("occurs_in", "signalled_by", "fix_verified_by"):
                if need not in out_rels.get(path, set()):
                    backlog.append((path, "failure mode has no '%s' edge" % need))
        if t == AREA and path not in in_occurs:
            backlog.append((path, "no failure modes recorded yet"))
        if t == MET:
            for need, why in (("owned_by", "no role owns its definition"),
                              ("measures", "says nothing about which area it measures")):
                if need not in out_rels.get(path, set()):
                    backlog.append((path, "metric has no '%s' edge: %s" % (need, why)))
            if computed is not None and os.path.basename(path)[:-3] not in computed:
                backlog.append((path, "metric not yet linked to a skill output (no registry measures entry)"))
        if path not in linked and t not in ("Glossary", "Reading List", "Overview"):
            backlog.append((path, "isolated: nothing links to or from it"))

    errors += lint_duplicates(pages, edges)
    errors += lint_metric_specs(root, pages)
    errors += lint_routing(root, pages)

    stale_files = check_generated(root, pages, nodes, edges)
    for f in stale_files:
        errors.append(("/" + f, "out of date: run 'wiki_graph.py build'"))
    return {"pages": len(pages), "edges": len(edges), "errors": errors, "backlog": backlog}


# ---------------------------------------------------------------- duplicates

def source_key(url):
    """A Source page's resource URL reduced to what identifies the document: no scheme, 'www.', fragment or
    trailing slash, case-folded host and path. Two Source pages with the same key describe one document."""
    m = re.match(r"^\s*(?:[a-z][a-z0-9+.-]*://)?([^/?#]*)([^?#]*)(\?[^#]*)?", str(url or ""), re.I)
    if not m or not m.group(1):
        return None
    host = m.group(1).lower()
    host = host[4:] if host.startswith("www.") else host
    return host + m.group(2).rstrip("/").lower() + (m.group(3) or "")


def lint_duplicates(pages, edges):
    """One home per fact: no two Source pages for the same document, no two pages of a type with the same
    title, and no relation stated twice on one page."""
    errors, seen_src, seen_title, seen_edge = [], {}, {}, set()
    for path, pg in sorted(pages.items()):
        h, t = pg["header"], pg["header"].get("type")
        if t == "Source":
            key = source_key(h.get("resource"))
            if key in seen_src:
                errors.append((path, "describes the same document as %s (%s): merge them into one Source page"
                               % (seen_src[key], h.get("resource"))))
            elif key:
                seen_src[key] = path
        title = re.sub(r"[^a-z0-9]+", " ", str(h.get("title") or "").lower()).strip()
        if title:
            if (t, title) in seen_title:
                errors.append((path, "same title as %s: give each %s page its own title, or merge them"
                               % (seen_title[(t, title)], t)))
            else:
                seen_title[(t, title)] = path
    for e in edges:
        if e["rel"] in BUILT_IN:
            continue
        k = (e["from"], e["rel"], e["to"])
        if k in seen_edge:
            errors.append((e["from"], "relation stated twice: %s %s" % (e["rel"], e["to"])))
        seen_edge.add(k)
    return errors


# ---------------------------------------------------------------- metric specs

def lint_metric_specs(root, pages):
    """Every Metric page has an ID, synonyms, an agent hint and a spec in the closed vocabulary."""
    vocab = load_vocab(root)
    if vocab is None:
        return []
    errors = []
    stages = {os.path.basename(p)[:-3] for p, pg in pages.items() if pg["header"].get("type") == STG}
    metrics = {os.path.basename(p)[:-3]: p for p, pg in pages.items() if pg["header"].get("type") == MET}
    ids, names = {}, {}
    for slug, path in sorted(metrics.items()):
        h = pages[path]["header"]
        names.setdefault(str(h.get("title", "")).lower(), []).append(path)
        mid = h.get("x-revops-id")
        want_tail = slug.replace("-", "_")
        if not mid:
            errors.append((path, "Metric page needs x-revops-id (revops.<stage>.%s)" % want_tail))
        else:
            parts = str(mid).split(".")
            if len(parts) != 3 or parts[0] != "revops" or parts[1] not in stages or parts[2] != want_tail:
                errors.append((path, "x-revops-id must be revops.<stage>.%s with <stage> one of %s"
                               % (want_tail, ", ".join(sorted(stages)))))
            if mid in ids:
                errors.append((path, "x-revops-id %s is already used by %s" % (mid, ids[mid])))
            ids[mid] = path
        syn = h.get("x-revops-synonyms")
        if syn is None or not isinstance(syn, list):
            errors.append((path, "Metric page needs x-revops-synonyms as a list (use [] for none)"))
        else:
            for s in syn:
                names.setdefault(str(s).lower(), []).append(path)
        hint = h.get("x-revops-hint")
        if not hint or not isinstance(hint, str):
            errors.append((path, "Metric page needs a one-line x-revops-hint for agents"))
        elif len(hint) > HINT_MAX:
            errors.append((path, "x-revops-hint has %d characters; keep it to %d" % (len(hint), HINT_MAX)))
        spec = h.get("x-revops-spec")
        if not isinstance(spec, dict):
            errors.append((path, "Metric page needs x-revops-spec as a flow mapping"))
            continue
        for k in sorted(set(spec) - SPEC_FIELDS):
            errors.append((path, "x-revops-spec has an unknown field '%s'" % k))
        for k in SPEC_REQUIRED:
            if k not in spec:
                errors.append((path, "x-revops-spec needs '%s'" % k))
            elif spec[k] not in vocab[k]:
                errors.append((path, "x-revops-spec %s '%s' is not in %s" % (k, spec[k], VOCAB_FILE)))
        if "clock" in spec and spec["clock"] not in vocab["clock"]:
            errors.append((path, "x-revops-spec clock '%s' is not in %s" % (spec["clock"], VOCAB_FILE)))
        if spec.get("kind") == "duration" and spec.get("clock") in (None, "none"):
            errors.append((path, "a duration metric needs a clock (calendar, business_hours or business_days)"))
        for k in SPEC_LISTS:
            if k not in spec:
                continue
            if not isinstance(spec[k], list):
                errors.append((path, "x-revops-spec %s must be a list" % k))
                continue
            for v in spec[k]:
                if k == "inputs":
                    if v not in metrics:
                        errors.append((path, "x-revops-spec inputs names a metric with no page: %s" % v))
                    elif v == slug:
                        errors.append((path, "x-revops-spec inputs may not name the metric itself"))
                elif v not in vocab[k]:
                    errors.append((path, "x-revops-spec %s '%s' is not in %s" % (k, v, VOCAB_FILE)))
        if spec.get("aggregation") == "percentile" and not spec.get("stats"):
            errors.append((path, "a percentile metric needs stats naming the percentile"))
        if (spec.get("aggregation") == "formula" or spec.get("kind") == "composite") and "inputs" not in spec:
            errors.append((path, "a formula or composite metric needs inputs naming the wiki metrics it "
                                 "uses ([] when its parts have no page)"))
    for name, paths in sorted(names.items()):
        if name and len(set(paths)) > 1:
            errors.append((sorted(paths)[1], "name or synonym '%s' is used by more than one metric: %s"
                           % (name, ", ".join(sorted(set(paths))))))
    return errors


# ---------------------------------------------------------------- routing

# A section named after one of these words in a routing cell belongs to that folder's pages.
ROUTE_QUALIFIERS = {"failure modes'": "failure-modes", "roles'": "roles", "segment": "segments"}
ROUTE_PATH_RE = re.compile(r"`([A-Za-z0-9_./<>*-]+\.(?:md|json))`")


def _anchor(heading):
    s = re.sub(r"[^\w\- ]", "", heading.strip().lower(), flags=re.U)
    return s.replace(" ", "-")


def _all_headings(text):
    return [m.group(1).strip() for m in re.finditer(r"^#{1,6} (.+?)\s*$", _code_spans_removed(text), re.M)]


def lint_routing(root, pages):
    """Every file, section and anchor that CONTEXT.md sends an agent to exists."""
    path = os.path.join(root, "CONTEXT.md")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    errors, cache = [], {}

    def read(rel):
        if rel not in cache:
            full = os.path.join(root, rel)
            with open(full, encoding="utf-8") as fh:
                cache[rel] = fh.read()
        return cache[rel]

    def expand(token):
        pat = re.sub(r"<[^>]+>", "*", token)
        if "*" not in pat:
            return [pat] if os.path.exists(os.path.join(root, pat)) else []
        import glob as _glob
        return sorted(os.path.relpath(f, root).replace(os.sep, "/")
                      for f in _glob.glob(os.path.join(root, pat)))

    for line in text.split("\n"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) == 3 and cells[0] not in ("Task", "---"):
            files = []
            for tok in ROUTE_PATH_RE.findall(cells[1]):
                if tok.startswith("scripts/"):
                    continue
                got = expand(tok)
                if not got:
                    errors.append(("/CONTEXT.md", "route '%s' loads %s, which does not exist" % (cells[0], tok)))
                files += [g for g in got if g.endswith(".md")]
            if files:
                heads = set()
                for f in files:
                    heads |= set(_all_headings(read(f)))
                for clause in cells[2].split(";"):
                    scope = heads
                    for word, folder in ROUTE_QUALIFIERS.items():
                        if word in clause:
                            scope = set()
                            for f in expand(folder + "/*.md"):
                                scope |= set(_all_headings(read(f)))
                    for sec in re.findall(r'"([^"]+)"', clause):
                        if sec not in scope:
                            errors.append(("/CONTEXT.md", "route '%s' names section \"%s\", which none of "
                                           "its pages has" % (cells[0], sec)))
        for _, target in LINK_RE.findall(line):
            if re.match(r"[a-z]+:", target):
                continue
            file_part, _, frag = target.partition("#")
            rel = file_part or "CONTEXT.md"
            if not os.path.exists(os.path.join(root, rel)):
                errors.append(("/CONTEXT.md", "broken link: %s" % target))
                continue
            if frag and rel.endswith(".md") and frag not in {_anchor(h) for h in _all_headings(read(rel))}:
                errors.append(("/CONTEXT.md", "link %s points at a heading that does not exist" % target))
    return errors


# ---------------------------------------------------------------- generated files

DEFAULT_INDEX_HEADER = (
    '---\nokf_version: "0.3"\ntitle: RevOps complete audit knowledge wiki\n'
    "description: Funnel areas, failure modes, metrics and segments behind the "
    "revops-complete-audit skill, each claim cited. Use it to audit a B2B revenue funnel.\n"
    "license: MIT\n---\n"
)
SECTION_TITLES = {
    OVR: "Overview (layer 0)", STG: "Stages, in funnel order (layer 1)", ROLE: "Roles",
    TPL: "Templates", CASE: "Case studies", "Reading List": "Further reading",
    AREA: "Funnel areas", CONN: "Connective topics", FM: "Failure modes", MET: "Metrics",
    SEG: "Segments", "Source": "Sources", "Glossary": "Glossary",
}


def render_index(root, nodes, edges):
    """A compact catalogue: one line per page, grouped by layer. Edges live in graph.json."""
    header = DEFAULT_INDEX_HEADER
    existing = os.path.join(root, "index.md")
    if os.path.exists(existing):
        with open(existing, encoding="utf-8") as fh:
            text = fh.read()
        if text.startswith("---\n") and "\n---\n" in text[3:]:
            header = text[: text.find("\n---\n", 3) + 5]
    out = [header, "\n<!-- Generated by scripts/wiki_graph.py build. Do not edit by hand. "
                   "Typed edges are in graph.json. -->\n"]
    for t in TYPE_ORDER:
        group = [n for n in nodes if n["type"] == t]
        if not group:
            continue
        if t == STG:
            group.sort(key=lambda n: (n.get("order") or 99, n["path"]))
        out.append("\n# %s\n\n" % SECTION_TITLES[t])
        for n in group:
            flag = " *(draft)*" if n["status"] == "draft" and t != "Source" else ""
            desc = "" if t == "Source" else ((" - " + n["description"]) if n["description"] else "")
            if n.get("synonyms"):
                desc += " Also called: %s." % ", ".join(n["synonyms"])
            out.append("* [%s](%s)%s%s\n" % (n["title"], n["path"].lstrip("/"), flag, desc))
    return "".join(out)


def render_graph(nodes, edges):
    typed = sorted(edges, key=lambda e: (e["from"], e["rel"], e["to"]))
    return json.dumps({"okf_version": "0.3", "relations": sorted(RELATIONS),
                       "nodes": nodes, "edges": typed}, indent=2, ensure_ascii=False) + "\n"


def load_vocab(root):
    path = os.path.join(root, VOCAB_FILE)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def registry_measures(root):
    """{metric slug: [skill, ...]} from the skill registry next to the wiki, if there is one."""
    path = os.path.normpath(os.path.join(root, REGISTRY_FILE))
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        reg = json.load(fh)
    for s in reg.get("skills", []):
        for m in s.get("measures", []):
            out.setdefault(m["metric"], []).append(s["name"])
    return out


ADDITIVE_UNITS = ("currency", "count")
DASHBOARD_SPECS = os.path.join("..", "..", "..", "revops-dashboards", "references", "metric_specs.json")


def additivity(spec):
    """Whether values of a metric can be added up, read from its spec (no page carries it by hand).

    additive: a money or count total over a period (new ARR, bookings): rows and periods add.
    balance: a money or count level at a date (RPO, open pipeline): rows at one date add, dates never do.
    non_additive: rates, averages, medians, percentiles, multiples and per-person figures: never summed.
    Anything not recognised is non_additive, so a new spec can only make a chart stricter."""
    s = spec or {}
    if (s.get("kind") in ("amount", "count") and s.get("unit") in ADDITIVE_UNITS
            and s.get("aggregation") in ("sum", "count", "formula", "latest")):
        if s.get("window") == "point_in_time" or s.get("aggregation") == "latest":
            return "balance"
        return "additive"
    return "non_additive"


def render_dashboard_specs(records):
    """The extract revops-dashboards ships, so a widget can name a wiki metric without the wiki installed."""
    keep = ("id", "slug", "title", "synonyms", "additivity")
    out = [dict({k: r[k] for k in keep}, unit=r["spec"].get("unit", ""), window=r["spec"].get("window", ""))
           for r in records]
    return json.dumps({"about": "Generated by revops-complete-audit/scripts/wiki_graph.py build from the wiki's "
                                "Metric pages. Do not edit by hand. additivity: additive (totals over a period add "
                                "across rows and periods), balance (a level at a date: rows at one date add, dates "
                                "never do), non_additive (rates, averages, multiples: never summed).",
                       "metrics": out}, indent=1, ensure_ascii=False) + "\n"


def metric_records(root, pages):
    computed = registry_measures(root)
    out = []
    for path, pg in sorted(pages.items()):
        h = pg["header"]
        if h.get("type") != MET:
            continue
        slug = os.path.basename(path)[:-3]
        spec = h.get("x-revops-spec") or {}
        out.append({"id": h.get("x-revops-id", ""), "slug": slug, "path": path,
                    "title": h.get("title", slug), "synonyms": as_list(h.get("x-revops-synonyms")),
                    "description": h.get("description", ""), "hint": h.get("x-revops-hint", ""),
                    "spec": spec, "additivity": additivity(spec), "computed_by": sorted(computed.get(slug, []))})
    return out


def render_metrics(root, pages):
    """One record per Metric page: id, names, agent hint, spec, additivity and the skills that compute it."""
    out = metric_records(root, pages)
    return json.dumps({"about": "Generated by scripts/wiki_graph.py build from the Metric page headers "
                                "and ../skill-registry.json. Do not edit by hand. Field values are "
                                "defined in metric-vocabulary.json.",
                       "metrics": out}, indent=1, ensure_ascii=False) + "\n"


def _expected(root, pages, nodes, edges):
    exp = {"index.md": render_index(root, nodes, edges), "graph.json": render_graph(nodes, edges)}
    if load_vocab(root) is not None:
        exp["metrics.json"] = render_metrics(root, pages)
        # in the repository the dashboard skill sits beside this one; an installed audit skill alone skips it
        if os.path.isdir(os.path.dirname(os.path.join(root, DASHBOARD_SPECS))):
            exp[DASHBOARD_SPECS] = render_dashboard_specs(metric_records(root, pages))
    return exp


def check_generated(root, pages, nodes, edges):
    stale = []
    for name, want in _expected(root, pages, nodes, edges).items():
        path = os.path.join(root, name)
        got = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                got = fh.read()
        if got != want:
            stale.append(name)
    return stale


def build(root):
    pages, _ = load(root)
    nodes, edges, _ = build_graph(root, pages)
    for name, text in _expected(root, pages, nodes, edges).items():
        with open(os.path.join(root, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    return len(nodes), len(edges)


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", choices=["lint", "build", "check"])
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verbose", action="store_true", help="list every backlog item")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    if a.command == "build":
        n, e = build(root)
        print("wrote index.md, graph.json, metrics.json and the dashboard metric extract: %d pages, %d edges" % (n, e))
        return 0
    result = lint(root)
    if a.command == "check":
        if result["errors"]:
            for p, msg in result["errors"]:
                print("%s: %s" % (p, msg))
            return 1
        print("index.md and graph.json are up to date")
        return 0
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print("%d pages, %d edges" % (result["pages"], result["edges"]))
        print("\nErrors (%d)" % len(result["errors"]))
        for p, msg in result["errors"]:
            print("  %s: %s" % (p, msg))
        print("\nResearch backlog (%d, does not fail)" % len(result["backlog"]))
        if a.verbose:
            for p, msg in result["backlog"]:
                print("  %s: %s" % (p, msg))
        else:
            kinds = {}
            for p, msg in result["backlog"]:
                kinds.setdefault(re.sub(r"[A-Z]{3}-Q\d{2}|since \S+", "...", msg), []).append(p)
            for msg, paths in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
                print("  %3d  %s" % (len(paths), msg))
            print("  (add --verbose to list every page)")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
