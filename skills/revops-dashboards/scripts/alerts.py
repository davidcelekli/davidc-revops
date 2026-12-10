#!/usr/bin/env python3
"""Spec alerts: [{widget, column, op, value, selector, name}] evaluated offline against the widget's data file,
shown as a banner at the top of the page and exported for Redash's POST /api/alerts.

The fields and the evaluation follow Redash's Alert model (redash/models/__init__.py: OPERATORS, next_state,
Alert.evaluate; BSD-2-Clause), re-implemented. One deliberate difference: a value that isn't a number with an
ordering operator (>, <, >=, <=) is always "unknown", never "ok" or "triggered" (Redash compares such values as
text). Unknown also covers no rows, a blank cell, an unreadable cell under min or max, a missing column and a
threshold that isn't a number.
"""

import html
import math
import os

import tables

OPS = {">": lambda v, t: v > t, ">=": lambda v, t: v >= t, "<": lambda v, t: v < t, "<=": lambda v, t: v <= t,
       "==": lambda v, t: v == t, "!=": lambda v, t: v != t}
ORDERING = {">", ">=", "<", "<="}
SELECTORS = ("first", "min", "max")
KEYS = {"widget", "column", "op", "value", "selector", "name"}
STATE_WORD = {"triggered": "Triggered", "ok": "OK", "unknown": "Unknown"}


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    return tables.to_num(v)


def evaluate(rows, column, op, value, selector="first"):
    """'ok', 'triggered' or 'unknown' for one alert over a query's rows (list of dicts)."""
    if not rows or column not in rows[0]:
        return "unknown"
    cells = [r.get(column) for r in rows]
    t = _num(value)
    if selector in ("min", "max"):
        nums = []
        for c in cells:
            if c in (None, ""):
                continue
            x = _num(c)
            if x is None:
                return "unknown"
            nums.append(x)
        if not nums or t is None:
            return "unknown"
        v = min(nums) if selector == "min" else max(nums)
        return "triggered" if OPS[op](v, t) else "ok"
    first = cells[0]
    if first in (None, ""):
        return "unknown"
    v = _num(first)
    if v is not None and t is not None:
        return "triggered" if OPS[op](v, t) else "ok"
    if op in ORDERING:
        return "unknown"
    return "triggered" if OPS[op](str(first).strip(), str(value).strip()) else "ok"


def alert_name(a, widget_title):
    return a.get("name") or f"{widget_title}: {a['column']} {a['op']} {a['value']}"


def validate(spec, base, cache):
    """Error messages for spec['alerts'] (empty when fine or absent)."""
    al = spec.get("alerts")
    if al is None:
        return []
    if not isinstance(al, list):
        return ["'alerts' must be a list of {widget, column, op, value, selector, name}"]
    ws = {w.get("id"): w for w in spec.get("widgets") or [] if isinstance(w, dict) and w.get("id")}
    errors = []
    for i, a in enumerate(al):
        nm = f"alert {i + 1}"
        if not isinstance(a, dict):
            errors.append(f"{nm} must be an object")
            continue
        bad = sorted(set(a) - KEYS)
        if bad:
            errors.append(f"{nm}: unknown key(s) {', '.join(bad)} (allowed: {', '.join(sorted(KEYS))})")
        if a.get("op") not in OPS:
            errors.append(f"{nm}: op must be one of {', '.join(OPS)}")
        if a.get("selector", "first") not in SELECTORS:
            errors.append(f"{nm}: selector must be first, min or max")
        v = a.get("value")
        if v is None or isinstance(v, bool) or not isinstance(v, (int, float, str)):
            errors.append(f"{nm}: needs a 'value' (a number, or text for == and !=)")
        if a.get("name") is not None and not isinstance(a["name"], str):
            errors.append(f"{nm}: name must be text")
        w = ws.get(a.get("widget"))
        if w is None:
            errors.append(f"{nm}: widget '{a.get('widget')}' is not a widget id in this spec")
            continue
        if not isinstance(w.get("data"), str):
            errors.append(f"{nm}: widget '{a['widget']}' has no data file to check")
            continue
        path = os.path.normpath(os.path.join(base, w["data"]))
        tbl = cache.get(path)
        if tbl is None:
            try:
                tbl = cache[path] = tables.read_table(path)
            except tables.InputError:
                continue  # the widget's own check reports the file
        if not isinstance(a.get("column"), str) or tables.find_column(tbl["columns"], a["column"]) is None:
            errors.append(f"{nm}: column '{a.get('column')}' is not in {w['data']} (columns: {', '.join(tbl['columns'][:30])})")
    return errors


def evaluate_spec(spec, base):
    """[{name, widget, column, state}] for each alert, read from the widget's data file as Redash would read the
    query result (rows in file order)."""
    ws = {w.get("id"): w for w in spec.get("widgets") or []}
    out = []
    for a in spec.get("alerts") or []:
        w = ws[a["widget"]]
        tbl = tables.read_table(os.path.normpath(os.path.join(base, w["data"])))
        col = tables.find_column(tbl["columns"], a["column"])
        state = evaluate(tbl["rows"], col, a["op"], a["value"], a.get("selector", "first"))
        out.append({"name": alert_name(a, w.get("title", "")), "widget": a["widget"], "column": col, "op": a["op"],
                    "value": a["value"], "selector": a.get("selector", "first"), "state": state})
    return out


def banner_html(results):
    if not results:
        return ""
    trig = sum(r["state"] == "triggered" for r in results)
    unk = sum(r["state"] == "unknown" for r in results)
    head = (f"{trig} of {len(results)} alert{'s' if len(results) != 1 else ''} triggered"
            + (f", {unk} unknown" if unk else ""))
    h = [f'<section class="alerts" aria-labelledby="al-h"><h2 id="al-h">{html.escape(head)}</h2><ul>']
    for r in results:
        h.append(f'<li class="al-{r["state"]}"><b>{STATE_WORD[r["state"]]}</b> '
                 f'<a href="#{html.escape(r["widget"])}">{html.escape(r["name"])}</a>'
                 + (" <span class=\"al-why\">(the value can't be compared, so this is not a pass)</span>"
                    if r["state"] == "unknown" else "") + "</li>")
    h.append("</ul></section>")
    return "".join(h)


def counts(results):
    return {s: sum(r["state"] == s for r in results) for s in ("triggered", "ok", "unknown")}
