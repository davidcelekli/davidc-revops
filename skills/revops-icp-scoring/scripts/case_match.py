#!/usr/bin/env python3
"""Match the wiki's worked cases to a company profile. Standard library only.

A Case Study page carries `x-revops-case-profile`: the company in the case on the audit profile's
seven axes (segment slugs), plus free-text `industry`, `ownership` and `era`. A company profile gives
slugs on the same axes. This module validates case profiles, reads a case's "How it transfers"
section, and ranks cases by how much of the profile they share.

Ranking rule (see `rank`): each axis both sides give scores its weight when they share a slug and
loses it when they don't; an axis either side leaves out counts for nothing, and so does a hybrid
value against a value it covers (`hybrid-motion` against any one motion, `hybrid-pricing` against
seats or usage). Ties go to the case with
fewer known differences, then to the case scoped to the failure mode itself, then to the title. A
case is only called "closest" when its score is above zero.
"""
import re

# Axes in profile order, with how much a shared (or differing) value counts. Size, pricing model and
# sales motion change how a control is run the most; data sensitivity and market focus the least.
AXES = ("size", "motion", "model", "offering", "complexity", "data-sensitivity", "market-focus")
WEIGHTS = {"size": 3, "model": 3, "motion": 2, "offering": 2, "complexity": 1,
           "data-sensitivity": 1, "market-focus": 1}
AXIS_LABEL = {"size": "size", "motion": "motion", "model": "pricing model", "offering": "offering",
              "complexity": "deal complexity", "data-sensitivity": "data sensitivity",
              "market-focus": "market focus"}
OWNERSHIP = ("public", "pe", "vc", "private", "public-sector")
OWNERSHIP_LABEL = {"public": "listed company", "pe": "private-equity owned", "vc": "venture-backed",
                   "private": "privately held", "public-sector": "public sector"}
FREE_KEYS = ("industry", "ownership", "era")
KEYS = AXES + FREE_KEYS
SIZE_ORDER = ("early-stage", "smb", "mid-market", "enterprise")
# A hybrid value covers some single values on its axis, so against one of them it neither matches nor
# differs: a hybrid motion runs several motions, and hybrid pricing is a subscription plus usage.
HYBRID = {"hybrid-motion": None, "hybrid-pricing": {"seat-subscription", "usage-based"}}


def _overlaps_hybrid(mine, theirs):
    for h, covers in HYBRID.items():
        for a, b in ((mine, theirs), (theirs, mine)):
            if h in a and (covers is None or b & covers):
                return True
    return False

# Profile keys people write for each axis (run_audit.py reads profile.json with the same table).
AXIS_ALIASES = {
    "size": "size", "stage": "size", "company-size": "size", "size-stage": "size",
    "company-stage": "size",
    "motion": "motion", "sales-motion": "motion", "go-to-market": "motion",
    "model": "model", "pricing": "model", "pricing-model": "model", "business-model": "model",
    "offering": "offering", "product": "offering",
    "complexity": "complexity", "deal-complexity": "complexity",
    "data-sensitivity": "data-sensitivity", "sensitivity": "data-sensitivity",
    "market-focus": "market-focus", "market": "market-focus",
}

TRANSFER_HEADING = "How it transfers"
TRANSFER_LABELS = (("carries", "What carries over:"),
                   ("specific", "What was specific to this case:"),
                   ("adapt", "For a smaller or differently priced company:"))
_BULLET_RE = re.compile(r"^[-*]\s+\*\*([^*]+)\*\*\s*(.*)$")


def as_list(v):
    if v in (None, "", []):
        return []
    return list(v) if isinstance(v, list) else [v]


def validate_profile(value, seg_axis):
    """Errors in one x-revops-case-profile value. seg_axis maps segment slug -> axis."""
    if not isinstance(value, dict):
        return ["x-revops-case-profile must be a one-line mapping such as { size: enterprise, era: 2021 }"]
    errors = []
    for key, v in value.items():
        if key not in KEYS:
            errors.append("x-revops-case-profile has an unknown key '%s' (keys: %s)" % (key, ", ".join(KEYS)))
            continue
        if key in AXES:
            vals = as_list(v)
            if not vals:
                errors.append("x-revops-case-profile %s is empty; leave an unknown axis out" % key)
            for s in vals:
                if not isinstance(s, str) or s not in seg_axis:
                    errors.append("x-revops-case-profile %s '%s' is not a segment slug" % (key, s))
                elif seg_axis[s] != key:
                    errors.append("x-revops-case-profile '%s' is a %s segment, not %s" % (s, seg_axis[s], key))
        elif key == "ownership":
            if v not in OWNERSHIP:
                errors.append("x-revops-case-profile ownership must be one of %s" % ", ".join(OWNERSHIP))
        elif key == "era":
            if not re.match(r"^(1[89]|20)\d\d$", str(v)):
                errors.append("x-revops-case-profile era must be a four-digit year, got '%s'" % v)
        elif key == "industry":
            if not isinstance(v, str) or not v.strip():
                errors.append("x-revops-case-profile industry must be short text")
    return errors


def parse_transfer(section_text):
    """{carries, specific, adapt} raw text from a "How it transfers" section, plus errors."""
    if section_text is None:
        return None, []
    # The section is last on the page, so the footnote definitions after it are not part of it.
    bullets = [ln.strip() for ln in section_text.strip().split("\n")
               if ln.strip() and not re.match(r"^\[\^[^\]\s]+\]:", ln.strip())]
    errors, out = [], {}
    want = [label for _, label in TRANSFER_LABELS]
    got = []
    for b in bullets:
        m = _BULLET_RE.match(b)
        if not m:
            errors.append("How it transfers: each line must be a bullet with a bold label: %s" % b[:60])
            continue
        got.append(m.group(1).strip())
        for key, label in TRANSFER_LABELS:
            if m.group(1).strip() == label:
                text = m.group(2).strip()
                if not text:
                    errors.append("How it transfers: '%s' is empty" % label)
                out[key] = text
    if got != want:
        errors.append("How it transfers needs exactly these bullets, in order: %s (found: %s)"
                      % (" | ".join(want), " | ".join(got) or "none"))
    return out, errors


def client_from_segments(segments, seg_axis):
    """({axis: set(slugs)}, errors) from a profile's "segments" object, such as profile.json's."""
    client, errors = {}, []
    if not isinstance(segments, dict) or not segments:
        return {}, ["profile: 'segments' must be an object such as {\"size\": \"mid-market\"}"]
    for key, val in sorted(segments.items()):
        axis = AXIS_ALIASES.get(str(key).strip().lower().replace("_", "-").replace(" ", "-"))
        if not axis:
            errors.append("profile: unknown segment axis %r (axes: %s)" % (key, ", ".join(AXES)))
            continue
        for v in as_list(val):
            s = str(v).strip().lower()
            if seg_axis.get(s) != axis:
                errors.append("profile: %r is not a %s segment (one of: %s)" % (
                    v, axis, ", ".join(sorted(k for k, a in seg_axis.items() if a == axis))))
                continue
            client.setdefault(axis, set()).add(s)
    return client, errors


def compare(client, case_profile):
    """(score, shared axes, differing axes) for one case against a company profile."""
    score, shared, differs = 0, [], []
    prof = case_profile or {}
    for axis in AXES:
        mine, theirs = client.get(axis, set()), set(as_list(prof.get(axis)))
        if not mine or not theirs:
            continue
        if mine & theirs:
            score += WEIGHTS[axis]
            shared.append({"axis": axis, "values": sorted(mine & theirs)})
        elif _overlaps_hybrid(mine, theirs):
            continue
        else:
            score -= WEIGHTS[axis]
            differs.append({"axis": axis, "case": sorted(theirs), "company": sorted(mine)})
    return score, shared, differs


def rank(client, cases):
    """Cases sorted closest first. Each case is a dict with path, title, profile and an optional
    scope ("failure mode" first); each result adds score, shared and differs."""
    out = []
    for c in cases:
        score, shared, differs = compare(client, c.get("profile"))
        out.append(dict(c, score=score, shared=shared, differs=differs))
    out.sort(key=lambda c: (-c["score"], len(c["differs"]), c.get("scope") != "failure mode",
                            c.get("title", ""), c["path"]))
    return out


def split(client, cases, lead=2):
    """(closest, further reading). Closest holds up to `lead` cases scoring above zero; with no
    profile axes, or no case sharing one, nothing is called closest and the order is unchanged."""
    if not client:
        return [], list(cases)
    ranked = rank(client, cases)
    closest = [c for c in ranked[:lead] if c["score"] > 0]
    rest = [c for c in ranked if c not in closest]
    return closest, rest


def _slugs(vals, titles, sep=" and "):
    return sep.join(titles.get(v, v) for v in vals)


def why_line(c, titles=None):
    """Why a case applies: the shared axes, then what carries over."""
    titles = titles or {}
    parts = []
    if c.get("shared"):
        parts.append("Shares the company's %s." % ", ".join(
            "%s (%s)" % (AXIS_LABEL[s["axis"]], _slugs(s["values"], titles)) for s in c["shared"]))
    carries = (c.get("transfer") or {}).get("carries")
    if carries:
        parts.append(carries)
    return " ".join(parts)


def differs_line(c, titles=None):
    """What differs: known differing axes, then what was specific to the case, then how to adapt
    when size or pricing differ."""
    titles = titles or {}
    parts = []
    if c.get("differs"):
        parts.append("Differs on %s." % "; ".join(
            "%s: the case is %s, the company %s" % (AXIS_LABEL[d["axis"]], _slugs(d["case"], titles),
                                                   _slugs(d["company"], titles)) for d in c["differs"]))
    t = c.get("transfer") or {}
    if t.get("specific"):
        parts.append(t["specific"])
    if t.get("adapt") and adapt_applies(c):
        parts.append("%s %s" % (TRANSFER_LABELS[2][1], t["adapt"]))
    return " ".join(parts)


def adapt_applies(c):
    """The case's "for a smaller or differently priced company" line fits only a company that is smaller
    than the case's or priced differently, not a larger one."""
    for d in c.get("differs", []):
        if d["axis"] == "model":
            return True
        if d["axis"] == "size":
            rank = lambda vals: min(SIZE_ORDER.index(v) for v in vals if v in SIZE_ORDER)
            if rank(d["company"]) < rank(d["case"]):
                return True
    return False


def describe(profile, titles=None):
    """A short plain description of a case profile, for a report line."""
    titles = titles or {}
    p = profile or {}
    bits = [_slugs(as_list(p.get(a)), titles, " / ") for a in AXES if as_list(p.get(a))]
    if p.get("industry"):
        bits.insert(0, p["industry"])
    if p.get("ownership"):
        bits.append(OWNERSHIP_LABEL.get(p["ownership"], p["ownership"]))
    if p.get("era"):
        bits.append(str(p["era"]))
    return ", ".join(bits)


# ---------------------------------------------------------------- what the wiki says for these segments

_SEG_LINK_RE = re.compile(r"\]\((?:\.\./segments/|segments/)([a-z0-9-]+)\.md(?:#[^)]*)?\)")


def segment_items(section_text):
    """[(segment slugs, text)] for each bullet or table row in a section that links a segment page.

    Failure modes write "Varies by segment" as bullets that open with segment links; areas and topics
    write "What good looks like by segment" as a table whose first column names the segments. A table
    row comes back as "Header: cell; Header: cell" so it reads on its own."""
    if not section_text:
        return []
    items, header, cur = [], None, None
    for line in section_text.split("\n"):
        s = line.rstrip()
        if re.match(r"^\[\^[^\]\s]+\]:", s.strip()):
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip().strip("|").split("|")]
            if all(re.match(r"^:?-+:?$", c) for c in cells if c):
                continue
            if header is None:
                header = cells
                continue
            slugs = _SEG_LINK_RE.findall(cells[0]) if cells else []
            if slugs:
                text = "; ".join("%s: %s" % (h, c) for h, c in zip(header[1:], cells[1:]) if c)
                items.append((sorted(set(slugs)), "%s: %s" % (cells[0], text)))
            continue
        if re.match(r"^[-*]\s+", s):
            cur = [s]
            items.append(cur)
        elif cur is not None and s.startswith("  ") and s.strip():
            cur.append(s.strip())
        else:
            cur = None
    out = []
    for it in items:
        if isinstance(it, tuple):
            out.append(it)
            continue
        text = re.sub(r"^[-*]\s+", "", " ".join(it))
        slugs = _SEG_LINK_RE.findall(text)
        if slugs:
            out.append((sorted(set(slugs)), text))
    return out


# Words that name a segment in prose, for "Varies by segment" sections written as sentences rather than
# as bullets that link segment pages. Kept narrow: a word that also has an everyday meaning is left out.
SEGMENT_WORDS = {
    "early-stage": ("early-stage", "early stage", "startup", "startups"),
    "smb": ("smb", "smbs", "small business", "small businesses", "small companies", "small company"),
    "mid-market": ("mid-market", "midmarket"),
    "enterprise": ("enterprise",),
    "field-sales": ("field sales", "field-sales", "field reps"),
    "inside-sales": ("inside sales", "inside-sales"),
    "plg": ("plg", "product-led", "self-serve"),
    "partner-channel": ("channel partner", "channel partners", "reseller", "resellers", "distributor", "distributors",
                        "partner channel", "partner-led"),
    "hybrid-motion": ("hybrid motion", "hybrid-motion"),
    "seat-subscription": ("per-seat", "per seat", "seat-based", "seat-priced", "per-user", "per user"),
    "usage-based": ("usage-based", "usage based", "usage-priced", "consumption"),
    "hybrid-pricing": ("hybrid pricing", "hybrid-pricing"),
    "transactional": ("transactional",),
    "marketplace": ("marketplace", "marketplaces"),
    "services-heavy": ("services-heavy", "services heavy"),
    "software-platform": ("software platform",),
    "api-product": ("api", "api product", "api products"),
    "data-product": ("data product", "data products"),
    "physical-product": ("physical product", "physical products", "hardware"),
    "professional-services": ("professional services", "consulting"),
    "complex-deal": ("complex deal", "complex deals", "security review", "security reviews"),
    "simple-deal": ("simple deal", "simple deals"),
    "sensitive-data": ("sensitive data", "regulated data"),
    "low-data-sensitivity": ("low data sensitivity",),
    "horizontal-saas": ("horizontal saas", "horizontal software"),
    "vertical-saas": ("vertical saas", "vertical software"),
}


def _named_segments(text):
    low = text.lower()
    return sorted(s for s, words in SEGMENT_WORDS.items()
                  if any(re.search(r"(?<![a-z-])%s(?![a-z-])" % re.escape(w), low) for w in words))


def prose_items(section_text):
    """[(segment slugs, text)] for a section that names segments in words (SEGMENT_WORDS) rather than
    links. A bullet is one item, tagged by its bold label when it has one ("**SMB and PLG:** ..."), else
    by its words; prose is split into sentences."""
    if not section_text:
        return []
    lines = [ln.rstrip() for ln in section_text.split("\n")
             if ln.strip() and not re.match(r"^\[\^[^\]\s]+\]:", ln.strip()) and not ln.startswith("|")]
    units, prose, cur = [], [], None
    for ln in lines:
        if re.match(r"^[-*]\s+", ln):
            cur = [re.sub(r"^[-*]\s+", "", ln)]
            units.append(cur)
        elif cur is not None and ln.startswith("  "):
            cur.append(ln.strip())
        else:
            cur = None
            prose.append(ln.strip())
    out = []
    for u in units:
        text = " ".join(u)
        m = re.match(r"^\*\*([^*]+)\*\*", text)
        slugs = _named_segments(m.group(1)) if m else _named_segments(text)
        if slugs:
            out.append((slugs, text))
    for sent in re.findall(r"\S.*?[.!?](?:\[\^[^\]]+\])*(?=\s+[A-Z\[]|\s*$)", " ".join(prose)):
        slugs = _named_segments(sent)
        if slugs:
            out.append((slugs, sent.strip()))
    return out


def for_profile(client, items):
    """The items that name one of the company's segments, with the segments they share. An item is
    (slugs, text) or {"segments": slugs, "text": text}."""
    mine = set().union(*client.values()) if client else set()
    out = []
    for it in items:
        slugs, text = (it["segments"], it["text"]) if isinstance(it, dict) else it
        if set(slugs) & mine:
            out.append({"segments": sorted(set(slugs) & mine), "text": text})
    return out
