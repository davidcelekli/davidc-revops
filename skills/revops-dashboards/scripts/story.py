#!/usr/bin/env python3
"""Story sections: a dashboard read top to bottom as a few connected arguments.

A spec may carry "sections": [{"id", "title", "claim", "widgets": [widget ids], "highlight": [entity names],
"more": false}]. KPI tiles sit above the sections in their own row and never belong to one; every other
widget belongs to exactly one section. A "more": true section is drawn collapsed at the bottom ("More
detail") and is outside the story budget. Caps [pack default]: 4 story sections, 3 widgets in each.
"""

import re

SECTION_KEYS = {"id", "title", "claim", "widgets", "highlight", "more"}
MAX_SECTIONS = 4
MAX_PER_SECTION = 3
# the story budget for a whole page [pack default]: tiles, charts and tables outside "More detail"
BUDGET = {"kpi": 5, "charts": 6, "tables": 1}


def validate(spec):
    secs = spec.get("sections")
    if secs is None:
        return []
    if not isinstance(secs, list) or not secs:
        return ["'sections' must be a non-empty list of {id, title, claim, widgets}"]
    widgets = [w for w in spec.get("widgets") or [] if isinstance(w, dict)]
    types = {w.get("id"): w.get("type") for w in widgets if w.get("id")}
    errors, owner, sids = [], {}, set()
    story = [s for s in secs if isinstance(s, dict) and not s.get("more")]
    if len(story) > MAX_SECTIONS:
        errors.append(f"{len(story)} story sections; the cap is {MAX_SECTIONS} (put the rest in a \"more\": true section)")
    for i, s in enumerate(secs):
        name = f"section {i + 1}"
        if not isinstance(s, dict):
            errors.append(f"{name} must be an object")
            continue
        bad = sorted(set(s) - SECTION_KEYS)
        if bad:
            errors.append(f"{name}: unknown key(s) {', '.join(bad)} (allowed: {', '.join(sorted(SECTION_KEYS))})")
        sid = s.get("id")
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", sid):
            errors.append(f"{name}: id must be lowercase letters, digits and hyphens")
        elif sid in sids or sid in types:
            errors.append(f"{name}: id '{sid}' is used twice")
        else:
            sids.add(sid)
            name = f"section '{sid}'"
        if not isinstance(s.get("title"), str) or not s["title"].strip():
            errors.append(f"{name}: needs a 'title'")
        if not isinstance(s.get("claim"), str) or not re.search(r"\d", s.get("claim") or ""):
            errors.append(f"{name}: needs a 'claim', one sentence with a number from the data")
        ids = s.get("widgets")
        if not isinstance(ids, list) or not ids or not all(isinstance(x, str) for x in ids):
            errors.append(f"{name}: 'widgets' is a list of widget ids")
            continue
        for x in ids:
            if x not in types:
                errors.append(f"{name}: no widget has the id '{x}'")
            elif types[x] == "kpi":
                errors.append(f"{name}: '{x}' is a KPI tile; tiles sit in the row above the sections")
            elif x in owner:
                errors.append(f"{name}: '{x}' is already in section '{owner[x]}'")
            else:
                owner[x] = sid
        if not s.get("more") and sum(1 for x in ids if types.get(x) not in (None, "text", "kpi")) > MAX_PER_SECTION:
            errors.append(f"{name}: more than {MAX_PER_SECTION} charts; a section is one argument (move the rest "
                          "to another section or to \"more\": true)")
        hl = s.get("highlight")
        if hl is not None and not (isinstance(hl, list) and all(isinstance(v, str) for v in hl)):
            errors.append(f"{name}: 'highlight' is a list of entity names (bars or series to pick out)")
        if s.get("more") is not None and not isinstance(s["more"], bool):
            errors.append(f"{name}: 'more' is true or false")
    for w in widgets:
        if w.get("type") != "kpi" and w.get("id") not in owner:
            errors.append(f"widget '{w.get('title')}': every widget except KPI tiles belongs to one section "
                          "(give it an id and list it in a section)")
    return errors


def blocks(spec):
    """[(section or None for the KPI row, [widget indexes])] in page order."""
    widgets = spec["widgets"]
    index = {w.get("id"): i for i, w in enumerate(widgets)}
    out = [(None, [i for i, w in enumerate(widgets) if w.get("type") == "kpi"])]
    secs = spec["sections"]
    for s in [s for s in secs if not s.get("more")] + [s for s in secs if s.get("more")]:
        out.append((s, [index[x] for x in s["widgets"]]))
    return out


def place(spec, place_widgets):
    """Positions per widget: each block flows on its own, then sits below the one before, so the
    BI export keeps the same reading order."""
    widgets = spec["widgets"]
    out = [None] * len(widgets)
    top = 0
    for _, idx in blocks(spec):
        sub = []
        for i in idx:  # explicit col/row are read inside the block
            sub.append(widgets[i])
        for i, p in zip(idx, place_widgets(sub)):
            out[i] = dict(p, row=p["row"] + top)
        if idx:
            top = max(out[i]["row"] + out[i]["sizeY"] for i in idx)
    return out


def budget(spec):
    """Counts outside "More detail": {kpi, charts, tables}."""
    more = {x for s in spec.get("sections") or [] if s.get("more") for x in s["widgets"]}
    ws = [w for w in spec["widgets"] if w.get("id") not in more]
    tables = ("table", "board_metrics")   # board_metrics is drawn as a table
    return {"kpi": sum(w["type"] == "kpi" for w in ws),
            "charts": sum(w["type"] not in ("kpi", "text") + tables for w in ws),
            "tables": sum(w["type"] in tables for w in ws)}
