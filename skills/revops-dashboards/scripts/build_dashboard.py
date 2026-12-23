#!/usr/bin/env python3
"""Build a self-contained HTML dashboard (d3 v7, works offline from one file) from CSV/XLSX data,
and optionally the same dashboard as Redash API payloads. Read-only, standard library only, no network.

    python3 build_dashboard.py --spec dashboard.json --out out/dash [--redash] [--theme theme.json]
    python3 build_dashboard.py --from-skill <a revops skill's output folder> --out out/dash [--redash]
        [--source-data <that skill's input folder>]

Writes to --out:
  dashboard.html        the dashboard: one file, d3 and the data inlined
  dashboard.json, data/ with --from-skill only: the generated spec and the tables it reads (editable;
                        rebuild with --spec)
  redash_export/        with --redash: dashboard.json, queries/*.json, visualizations/*.json,
                        push_to_redash.py and a README (the script never calls the network itself)

Exit codes: 0 ok; 1 bad input, with {"error": ..., "errors": [...]} on stdout and no traceback.
"""

import argparse
import datetime as dt
import hashlib
import html
import json
import math
import os
import re
import shutil
import sys
from collections import Counter, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import alerts  # noqa: E402
import fmt  # noqa: E402
import metric_guard as mg  # noqa: E402
import palette_check as pc  # noqa: E402
import revenue_types as rt  # noqa: E402
import story  # noqa: E402
import xmr  # noqa: E402
import tables  # noqa: E402
from tables import InputError  # noqa: E402

D3_FILE = os.path.join(SKILL, "assets", "d3.v7.9.0.min.js")
D3_SHA256 = "f2094bbf6141b359722c4fe454eb6c4b0f0e42cc10cc7af921fc158fceb86539"
JS_FILE = os.path.join(SKILL, "assets", "dashboard.js")
CSS_FILE = os.path.join(SKILL, "assets", "dashboard.css")

# Redash's dashboard grid (client/app/config/dashboard-grid-options.js, BSD-2-Clause).
GRID = {"columns": 12, "rowHeight": 50, "margins": 15, "mobileBreakPoint": 800,
        "defaultSizeX": 6, "defaultSizeY": 3, "minSizeX": 2, "maxSizeX": 12, "minSizeY": 2,
        "maxSizeY": 1000}

ROW_CAP = 5000          # rows embedded per widget [pack default]; larger data is aggregated or sampled in Python
STATIC_ROWS = 100       # rows in the no-JavaScript table per widget [pack default]
SERIES_CAP = 8          # categorical series per chart; the rest fold into "Other" [convention]
SCATTER_SERIES_CAP = 3  # any two scatter marks can touch, and only the first three slots pass all-pairs
HBAR_LIMIT = 20         # ranked bars shown before the tail folds into "Other" [pack default]
SMALL_SAMPLE = 30       # a rate on fewer than this many is marked "small sample" [pack default]
Z95 = 1.959964          # two-sided 95% normal quantile, for the Wilson score interval

CHART_XY = ("line", "area", "column", "stacked_column", "grouped_bar", "hbar")
TYPES = CHART_XY + ("scatter", "histogram", "waterfall", "funnel", "cohort", "counter", "bullet", "range",
                    "table", "text") + rt.TYPES

# Per type: Redash visualization it maps to, default size (sizeX, sizeY), minimum size (minX, minY).
# Sizes follow each Redash visualization's defaultColumns/defaultRows/minColumns/minRows.
TYPE_SIZE = {t: ("CHART", 6, 8, 1, 5) for t in CHART_XY + ("scatter", "histogram", "waterfall", "bullet", "range")}
TYPE_SIZE.update({"funnel": ("FUNNEL", 6, 10, 2, 2), "cohort": ("COHORT", 6, 8, 2, 2),
                  "counter": ("COUNTER", 4, 5, 2, 2), "table": ("TABLE", 6, 14, 2, 2),
                  "text": (None, 6, 3, 2, 2)})
TYPE_SIZE["bullet"] = ("CHART", 6, 5, 2, 5)
TYPE_SIZE["range"] = ("CHART", 6, 5, 2, 5)
TYPE_SIZE.update(rt.TYPE_SIZE)

TOP_KEYS = {"title", "subtitle", "as_of", "source", "filters", "takeaways", "widgets", "notes", "targets",
            "fiscal_year_start_month", "sections", "alerts", "date_order"}
COMMON = {"type", "title", "so_what", "data", "format", "position", "note", "id", "subtitle", "metric"}
TYPE_KEYS = {
    "line": {"x", "y", "series", "agg", "sort", "x_label", "y_label", "control"},
    "area": {"x", "y", "series", "agg", "sort", "x_label", "y_label"},
    "column": {"x", "y", "series", "agg", "sort", "x_label", "y_label", "limit", "highlight", "low", "high", "n"},
    "stacked_column": {"x", "y", "series", "agg", "sort", "x_label", "y_label"},
    "grouped_bar": {"x", "y", "series", "agg", "sort", "x_label", "y_label", "horizontal", "band"},
    "hbar": {"x", "y", "agg", "sort", "x_label", "y_label", "limit", "band", "diverging", "diverging_labels", "highlight",
             "low", "high", "n"},
    "scatter": {"x", "y", "series", "label", "x_format", "x_label", "y_label"},
    "histogram": {"value", "bins", "x_label", "y_label", "markers"},
    "waterfall": {"x", "y", "totals", "x_label", "y_label"},
    "funnel": {"step", "value"},
    "cohort": {"cohort", "period", "value", "total", "cohort_label", "period_label"},
    "counter": {"value", "target", "agg", "delta_good", "target_label", "elapsed", "period_label"},
    "bullet": {"category", "value", "target", "band_low", "band_high", "delta_good", "limit", "agg", "target_label",
               "value_label"},
    "range": {"category", "low", "point", "high", "target", "limit", "target_label", "low_label", "point_label",
              "high_label"},
    "table": {"columns", "limit", "sort"},
    "text": {"text"},
}
TYPE_KEYS.update(rt.TYPE_KEYS)
REQUIRED = {"line": ("x", "y"), "area": ("x", "y"), "column": ("x", "y"), "stacked_column": ("x", "y"),
            "grouped_bar": ("x", "y"), "hbar": ("x", "y"), "scatter": ("x", "y"), "histogram": ("value",),
            "waterfall": ("x", "y"), "funnel": ("step", "value"), "cohort": ("cohort", "period", "value"),
            "counter": ("value",), "bullet": ("value", "target"), "range": ("low", "point", "high"),
            "table": (), "text": ("text",)}
REQUIRED.update(rt.REQUIRED)
NUMERIC_FIELDS = {"y", "value", "target", "low", "point", "high", "total", "band_low", "band_high"}
AGGS = ("sum", "mean", "count", "min", "max", "first", "last")
FILTER_KEYS = {"column", "label", "type"}
RESERVED_IDS = {"dash-data", "grid", "tk-h", "al-h"}


def err_json(msg, errors=None):
    print(json.dumps({"error": msg, "errors": errors or [msg]}, ensure_ascii=False))
    return 1


# ---------- grid ----------

def _size_for(w):
    t = w.get("type")
    _, sx, sy, mx, my = TYPE_SIZE.get(t, (None, GRID["defaultSizeX"], GRID["defaultSizeY"], 2, 2))
    return sx, sy, mx, my


def place_widgets(widgets):
    """Positions on the 12-column grid. Explicit positions are kept; the rest are auto-placed in order
    the way Redash places a new widget: the left-most slot with the top-most free row."""
    out = [None] * len(widgets)
    placed = []
    for i, w in enumerate(widgets):
        p = w.get("position") or {}
        if "col" in p and "row" in p:
            sx, sy, _, _ = _size_for(w)
            out[i] = {"col": p["col"], "row": p["row"], "sizeX": p.get("sizeX", sx), "sizeY": p.get("sizeY", sy)}
            placed.append(out[i])
    for i, w in enumerate(widgets):
        if out[i] is not None:
            continue
        p = w.get("position") or {}
        sx, sy, _, _ = _size_for(w)
        sx, sy = p.get("sizeX", sx), p.get("sizeY", sy)
        bottom = [0] * GRID["columns"]
        for q in placed:
            for c in range(max(q["col"], 0), min(q["col"] + q["sizeX"], GRID["columns"])):
                bottom[c] = max(bottom[c], q["row"] + q["sizeY"])
        width = min(sx, GRID["columns"])
        best = min(((max(bottom[c:c + width]), c) for c in range(0, GRID["columns"] - width + 1)))
        out[i] = {"col": best[1], "row": best[0], "sizeX": sx, "sizeY": sy}
        placed.append(out[i])
    return out


def check_positions(widgets, positions):
    errors = []
    for i, (w, p) in enumerate(zip(widgets, positions)):
        name = widget_name(w, i)
        _, _, mx, my = _size_for(w)
        for k in ("col", "row", "sizeX", "sizeY"):
            if not isinstance(p[k], int) or isinstance(p[k], bool):
                errors.append(f"{name}: position.{k} must be a whole number")
        if any(f"{name}: position." in e for e in errors):
            continue
        if p["col"] < 0 or p["row"] < 0:
            errors.append(f"{name}: position col and row start at 0")
        if p["sizeX"] < mx or p["sizeX"] > GRID["maxSizeX"]:
            errors.append(f"{name}: position.sizeX {p['sizeX']} must be {mx}-{GRID['maxSizeX']} for a {w.get('type')}")
        if p["sizeY"] < my:
            errors.append(f"{name}: position.sizeY {p['sizeY']} is below the minimum {my} rows for a {w.get('type')}")
        if p["sizeY"] > GRID["maxSizeY"]:
            errors.append(f"{name}: position.sizeY {p['sizeY']} is above Redash's maximum of {GRID['maxSizeY']} rows")
        if p["col"] + p["sizeX"] > GRID["columns"]:
            errors.append(f"{name}: col {p['col']} + sizeX {p['sizeX']} runs past the grid's {GRID['columns']} columns")
    if errors:
        return errors
    for i in range(len(positions)):
        for j in range(i + 1, len(positions)):
            a, b = positions[i], positions[j]
            if (a["col"] < b["col"] + b["sizeX"] and b["col"] < a["col"] + a["sizeX"]
                    and a["row"] < b["row"] + b["sizeY"] and b["row"] < a["row"] + a["sizeY"]):
                errors.append(f"{widget_name(widgets[i], i)} and {widget_name(widgets[j], j)} overlap on the grid")
    return errors


def widget_name(w, i):
    t = w.get("title") if isinstance(w, dict) else None
    return f"widget {i + 1}" + (f" ('{t}')" if t else "")


# ---------- spec validation ----------

def load_json(path, what="spec"):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except OSError as e:
        raise InputError(f"could not read the {what} {os.path.basename(path)}: {e.strerror or e}")
    except ValueError as e:
        raise InputError(f"the {what} {os.path.basename(path)} is not valid JSON: {e}")


def _fields_of(w):
    """(role, column name) pairs a widget reads from its data file."""
    out = []
    for k in ("x", "series", "label", "value", "target", "step", "cohort", "period", "total", "category",
              "low", "point", "high", "band_low", "band_high", "n"):
        v = w.get(k)
        if isinstance(v, str):
            out.append((k, v))
    y = w.get("y")
    if isinstance(y, str):
        out.append(("y", y))
    elif isinstance(y, list):
        out += [("y", c) for c in y]
    for c in w.get("columns") or []:
        out.append(("column", c["field"] if isinstance(c, dict) else c))
    return out


def _files_agree(spec, base):
    """The day/month order the dashboard's data files agree on, or None (date_order.agreed)."""
    names, todo = set(), [spec]
    while todo:
        x = todo.pop()
        if isinstance(x, (dict, list)):
            todo += list(x.values()) if isinstance(x, dict) else x
        elif isinstance(x, str) and re.search(r"\.(csv|tsv|xlsx)$", x, re.I):
            names.add(x)
    files = {}
    for n in sorted(names):
        try:
            files[n] = rt._read(base, n, {}, plain=True)["rows"]
        except (InputError, OSError, ValueError):
            continue                # the widget that names it reports the problem
    return tables.dates_rule.agreed(files)


def validate_spec(spec, base):
    """List of error messages (empty if the spec is usable). Reads every data file once."""
    errors = []
    if not isinstance(spec, dict):
        return ["the spec must be a JSON object"]
    tables.DATE_ORDER = spec.get("date_order") if spec.get("date_order") in ("dmy", "mdy") else "auto"
    tables.OTHER_FILES = _files_agree(spec, base)
    unknown = sorted(set(spec) - TOP_KEYS)
    if unknown:
        errors.append(f"unknown top-level key(s): {', '.join(unknown)} (allowed: {', '.join(sorted(TOP_KEYS))})")
    if not isinstance(spec.get("title"), str) or not spec.get("title").strip():
        errors.append("the spec needs a 'title'")
    if spec.get("as_of") not in (None, "") and tables.to_date(spec.get("as_of")) is None:
        errors.append(f"as_of '{spec.get('as_of')}' is not a date (use YYYY-MM-DD)")
    if tables.dates_rule.problem(spec.get("date_order")):
        errors.append(tables.dates_rule.problem(spec.get("date_order")))
    for k in ("subtitle", "source", "notes"):
        if spec.get(k) is not None and not isinstance(spec[k], str):
            errors.append(f"'{k}' must be text")
    tk = spec.get("takeaways")
    if tk is not None and (not isinstance(tk, list) or not all(isinstance(t, str) for t in tk)):
        errors.append("'takeaways' must be a list of sentences")
    widgets = spec.get("widgets")
    if not isinstance(widgets, list) or not widgets:
        errors.append("the spec needs a non-empty 'widgets' list")
        return errors
    filters = spec.get("filters") or []
    if not isinstance(filters, list):
        errors.append("'filters' must be a list")
        filters = []
    for i, f in enumerate(filters):
        if not isinstance(f, dict) or not isinstance(f.get("column"), str):
            errors.append(f"filter {i + 1} needs a 'column'")
            continue
        bad = set(f) - FILTER_KEYS
        if bad:
            errors.append(f"filter {i + 1}: unknown key(s) {', '.join(sorted(bad))}")
        if f.get("type", "select") not in ("select", "date"):
            errors.append(f"filter {i + 1}: type must be 'select' or 'date'")

    cache = {}
    seen_ids = set()
    filter_hits = {f.get("column"): 0 for f in filters if isinstance(f, dict)}
    date_filters = {f.get("column") for f in filters if isinstance(f, dict) and f.get("type") == "date"}
    date_checked = set()
    for i, w in enumerate(widgets):
        if not isinstance(w, dict):
            errors.append(f"widget {i + 1} must be an object")
            continue
        name = widget_name(w, i)
        t = w.get("type")
        if t not in TYPES:
            errors.append(f"{name}: unknown type '{t}' (use one of: {', '.join(TYPES)})")
            continue
        bad = sorted(set(w) - COMMON - TYPE_KEYS[t])
        if bad:
            errors.append(f"{name}: unknown key(s) {', '.join(bad)} for a {t} "
                          f"(allowed: {', '.join(sorted(COMMON | TYPE_KEYS[t]))})")
        if not isinstance(w.get("title"), str) or not w["title"].strip():
            errors.append(f"{name}: needs a 'title'")
        wid = w.get("id")
        if wid is not None:
            if not isinstance(wid, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", wid) or re.fullmatch(r"w\d+", wid) \
                    or wid in RESERVED_IDS:
                errors.append(f"{name}: id '{wid}' must be lowercase letters, digits and hyphens, start with a letter, "
                              f"and not be w<number> or one of {', '.join(sorted(RESERVED_IDS))}")
            elif wid in seen_ids:
                errors.append(f"{name}: id '{wid}' is used twice")
            seen_ids.add(wid)
        for k in REQUIRED[t]:
            if w.get(k) in (None, "", []):
                errors.append(f"{name}: a {t} needs '{k}'")
        for k in ("x", "series", "label", "value", "target", "step", "cohort", "period", "total", "category",
                  "low", "point", "high", "band_low", "band_high", "n"):
            if t in rt.TYPES:
                break  # the revenue types check their own fields
            if w.get(k) is not None and k in (COMMON | TYPE_KEYS[t]) and not isinstance(w[k], str):
                errors.append(f"{name}: '{k}' must be one column name")
        y = w.get("y")
        if y is not None and not (isinstance(y, str) or (isinstance(y, list) and y and all(isinstance(c, str) for c in y))):
            errors.append(f"{name}: 'y' must be a column name or a list of column names")
        elif isinstance(y, list) and len(y) > SERIES_CAP:
            errors.append(f"{name}: 'y' lists {len(y)} columns; at most {SERIES_CAP} can each get a colour")
        for k in ("highlight", "totals"):
            if w.get(k) is not None and not (isinstance(w[k], list) and all(isinstance(v, str) for v in w[k])):
                errors.append(f"{name}: '{k}' must be a list of names")
        mk = w.get("markers")
        if mk is not None and not (isinstance(mk, list) and len(mk) <= 4 and all(
                isinstance(m, dict) and set(m) <= {"value", "label"} and isinstance(m.get("label"), str)
                and isinstance(m.get("value"), (int, float)) and not isinstance(m.get("value"), bool)
                and math.isfinite(m["value"]) for m in mk)):
            errors.append(f"{name}: 'markers' must be a list of at most 4 {{value: number, label: text}}")
        if t == "table" and w.get("columns") is not None and not isinstance(w["columns"], list):
            errors.append(f"{name}: table 'columns' must be a list")
            w = dict(w, columns=None)
        for k in ("format", "x_format"):
            if w.get(k) not in (None, ""):
                msg = fmt.check_format(w[k])
                if msg:
                    errors.append(f"{name}: {msg}")
        if t == "table" and w.get("columns") is not None:
            for c in w["columns"]:
                if isinstance(c, dict):
                    extra = set(c) - {"field", "label", "format"}
                    if extra or not isinstance(c.get("field"), str):
                        errors.append(f"{name}: table columns are names or {{field, label, format}}")
                    elif c.get("format"):
                        msg = fmt.check_format(c["format"])
                        if msg:
                            errors.append(f"{name}: column {c['field']}: {msg}")
                elif not isinstance(c, str):
                    errors.append(f"{name}: table columns are names or {{field, label, format}}")
        if w.get("agg") not in (None,) + AGGS:
            errors.append(f"{name}: agg must be one of {', '.join(AGGS)}")
        if w.get("sort") not in (None, "desc", "asc", "none", "x"):
            errors.append(f"{name}: sort must be desc, asc, none or x")
        if w.get("delta_good") not in (None, "up", "down"):
            errors.append(f"{name}: delta_good must be 'up' or 'down'")
        if isinstance(w.get("y"), list) and w.get("series"):
            errors.append(f"{name}: give either several y columns or a series column, not both")
        if w.get("band") is not None and not (isinstance(w["band"], list) and len(w["band"]) == 2
                                              and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                      for v in w["band"])):
            errors.append(f"{name}: band must be [low, high]")
        if w.get("elapsed") is not None and (isinstance(w["elapsed"], bool) or not isinstance(w["elapsed"], (int, float))
                                             or not 0 < w["elapsed"] <= 1):
            errors.append(f"{name}: elapsed is the share of the period gone, above 0 and at most 1")
        if w.get("period_label") is not None and not (isinstance(w["period_label"], str) and w["period_label"].strip()):
            errors.append(f"{name}: period_label must be a word such as quarter or month")
        dl = w.get("diverging_labels")
        if dl is not None and not (isinstance(dl, list) and len(dl) == 2 and all(isinstance(v, str) and v for v in dl)):
            errors.append(f"{name}: diverging_labels must be [label below zero, label above zero]")
        if w.get("limit") is not None and (not isinstance(w["limit"], int) or w["limit"] < 2):
            errors.append(f"{name}: limit must be a whole number of 2 or more")
        if t in ("hbar", "column") and any(w.get(k) is not None for k in ("low", "high", "n")):
            if (w.get("low") is None) != (w.get("high") is None):
                errors.append(f"{name}: a rate interval needs both low and high (95% interval columns, same unit as y)")
            if w.get("n") is not None and w.get("agg") not in (None, "mean"):
                errors.append(f"{name}: with n the rate is weighted by n when rows merge; agg must be mean or left out")
            if w.get("series") or isinstance(w.get("y"), list):
                errors.append(f"{name}: low, high and n work on a chart with one y column and no series")
        if "control" in w and t == "line":
            if not isinstance(w["control"], bool):
                errors.append(f"{name}: control must be true or false")
            elif w["control"] and (w.get("series") or isinstance(w.get("y"), list)):
                errors.append(f"{name}: control limits work on a single-series line (no series, one y column)")
        if w.get("bins") is not None and (not isinstance(w["bins"], int) or not 2 <= w["bins"] <= 100):
            errors.append(f"{name}: bins must be 2-100")
        metric_rec = None
        if "metric" in w:
            if t == "text":
                errors.append(f"{name}: a text widget shows no metric")
            else:
                metric_rec, merr = mg.resolve(w["metric"])
                if merr:
                    errors.append(f"{name}: {merr}")
        if t in rt.TYPES:
            errors += rt.validate(w, name, base, cache, spec)
            continue
        if t == "text":
            if not isinstance(w.get("text"), str):
                errors.append(f"{name}: text must be a string")
            if w.get("data"):
                errors.append(f"{name}: a text widget has no data")
            continue
        data = w.get("data")
        if not isinstance(data, str) or not data:
            errors.append(f"{name}: needs 'data', a CSV or XLSX path relative to the spec")
            continue
        if os.path.isabs(data) or re.match(r"^[A-Za-z]:[\\/]", data):
            errors.append(f"{name}: data path '{data}' must be relative to the spec file")
            continue
        path = os.path.normpath(os.path.join(base, data))
        root = os.path.realpath(base)
        if os.path.commonpath([root, os.path.realpath(path)]) != root:
            errors.append(f"{name}: data path '{data}' must stay inside the spec's folder")
            continue
        if path not in cache:
            try:
                cache[path] = tables.read_table(path)
            except InputError as e:
                cache[path] = None
                errors.append(f"{name}: {e}" if data in str(e) or os.path.basename(data) in str(e)
                              else f"{name}: {data}: {e}")
        tbl = cache[path]
        if tbl is None:
            continue
        for role, col in _fields_of(w):
            if tables.find_column(tbl["columns"], col) is None:
                errors.append(f"{name}: column '{col}' ({role}) is not in {data} "
                              f"(columns: {', '.join(tbl['columns'][:30])})")
        if metric_rec is not None:
            errors += mg.check(w, name, metric_rec, tbl, tables.find_column, sorted(date_filters))
        for f in filter_hits:
            c = tables.find_column(tbl["columns"], f)
            if c is not None:
                filter_hits[f] += 1
                if f in date_filters and f not in date_checked:
                    date_checked.add(f)
                    vals = [r.get(c) for r in tbl["rows"] if r.get(c) not in ("", None)]
                    if vals and sum(d is not None for d in tables.read_dates(vals)[0]) * 10 < len(vals) * 9:
                        errors.append(f"filter '{f}' is a date filter, but its column in {data} isn't dates")
    for f, hits in filter_hits.items():
        if hits == 0:
            errors.append(f"filter column '{f}' is in none of the widgets' data")
    errors += alerts.validate(spec, base, cache)
    sec_errors = story.validate(spec)
    errors += sec_errors
    if not any("position" in e for e in errors) and not sec_errors:
        pos_errors = []
        for i, w in enumerate(widgets):
            p = w.get("position") if isinstance(w, dict) else None
            if p is not None:
                if not isinstance(p, dict) or set(p) - {"col", "row", "sizeX", "sizeY"}:
                    pos_errors.append(f"{widget_name(w, i)}: position takes col, row, sizeX, sizeY")
                elif ("col" in p) != ("row" in p):
                    pos_errors.append(f"{widget_name(w, i)}: position needs both col and row, or neither")
        if not pos_errors and all(isinstance(w, dict) and w.get("type") in TYPES for w in widgets):
            pos_errors = check_positions(widgets, story.place(spec, place_widgets) if spec.get("sections")
                                         else place_widgets(widgets))
        errors += pos_errors
    return errors


# ---------- data preparation ----------

def fold_series(totals, cap):
    """Keep the cap-1 largest (by absolute total) and fold the rest into "Other" when there are more than cap."""
    names = sorted(totals, key=lambda k: (-abs(totals[k]), str(k)))
    if len(names) <= cap:
        return names, {n: n for n in names}
    keep = names[:cap - 1]
    mapping = {n: (n if n in keep else "Other") for n in names}
    return keep + ["Other"], mapping


ACRONYMS = {"arr", "mrr", "acv", "tcv", "cv", "naics", "icp", "iv", "id", "crm", "sql", "roi", "nrr", "grr",
            "gtm", "sdr", "bdr", "ae", "csm", "kpi", "woe", "url", "api", "vp", "cfo", "ceo", "cro", "q1", "q2", "q3", "q4"}


def humanize(name):
    """A field name as a label: underscores to spaces, sentence case, known acronyms in capitals."""
    words = re.sub(r"[_]+", " ", str(name)).strip().split()
    out = []
    for i, wd in enumerate(words):
        if wd.lower() in ACRONYMS:
            out.append(wd.upper())
        elif i == 0:
            out.append(wd[:1].upper() + wd[1:])
        else:
            out.append(wd)
    return " ".join(out)


def unit_label(label, pattern):
    if not pattern:
        return label
    if "%" in pattern and "%" not in label:
        return f"{label} (%)"
    for sym in "$€£":
        if sym in pattern and sym not in label:
            return f"{label} ({sym})"
    if pattern.endswith("x") and "×" not in label and "(x)" not in label:
        return f"{label} (×)"
    return label


def seed(rows, measures):
    """Give raw rows the mergeable parts: '<m>#n' (non-blank count), '<m>#i' (row index), '__n' (rows)."""
    for i, r in enumerate(rows):
        for m in measures:
            r[m + "#n"] = 0 if r.get(m) is None else 1
            r[m + "#i"] = i
        r.setdefault("__n", 1)
    return rows


def regroup(rows, keys, measures, how):
    """Group seeded rows by keys. The stored parts merge exactly, so regrouping after a filter gives
    the same numbers as aggregating the raw rows: sums and non-blank counts add, min/max compare,
    first/last keep the lowest/highest row index. Read values back with final(). Mirrors regroup() in
    dashboard.js."""
    groups = OrderedDict()
    for r in rows:
        groups.setdefault(tuple(r.get(c) for c in keys), []).append(r)
    out = []
    for k, rs in groups.items():
        rec = dict(zip(keys, k))
        rec["__n"] = sum(r.get("__n", 1) for r in rs)
        for m in measures:
            vals = [r for r in rs if r.get(m) is not None and r.get(m + "#n", 1) > 0]
            rec[m + "#n"] = sum(r.get(m + "#n", 1) for r in vals)
            if not vals:
                rec[m], rec[m + "#i"] = None, None
            elif how in ("sum", "mean", "count"):
                rec[m] = math.fsum(r[m] for r in vals)
            elif how == "min":
                rec[m] = min(r[m] for r in vals)
            elif how == "max":
                rec[m] = max(r[m] for r in vals)
            else:
                pick = (min if how == "first" else max)(vals, key=lambda r: r.get(m + "#i", 0))
                rec[m], rec[m + "#i"] = pick[m], pick.get(m + "#i", 0)
        out.append(rec)
    return out


def final(r, m, how):
    """The displayed value of measure m in a regrouped row."""
    if how == "count":
        return r.get("__n")
    v = r.get(m)
    if v is None:
        return None
    if how == "mean":
        n = r.get(m + "#n", 1)
        return v / n if n else None
    return v


def aggregate(rows, keys, measures, how):
    """Regroup and read back finished values (for Python-side summaries)."""
    out = regroup(rows, keys, measures, how)
    for r in out:
        for m in measures:
            r[m] = final(r, m, how)
    return out


def embed_cols(measures, how):
    """Columns that must travel with the rows so the page can regroup exactly."""
    out = list(measures)
    if how == "mean":
        out += [m + "#n" for m in measures]
    if how in ("first", "last"):
        out += [m + "#i" for m in measures]
    return out + ["__n"]


def nice_edges(lo, hi, count):
    """Bin edges on round numbers covering [lo, hi], about `count` bins (the d3.ticks step rule)."""
    if lo == hi:
        return [lo - 0.5, hi + 0.5]
    raw = (hi - lo) / max(1, count)
    power = 10 ** math.floor(math.log10(raw))
    err = raw / power
    step = power * (10 if err >= 7.07 else 5 if err >= 3.16 else 2 if err >= 1.41 else 1)
    start = math.floor(lo / step) * step
    stop = math.ceil(hi / step) * step
    if stop <= hi:
        stop += step
    n = int(round((stop - start) / step))
    return [round(start + i * step, 10) for i in range(n + 1)]


class Prepared:
    def __init__(self):
        self.notes = []


def _parse_num_col(rows, col, stats):
    vals = [r.get(col, "") for r in rows]
    filled = [v for v in vals if v not in ("", None)]
    if filled and not tables.mostly_numeric(filled):
        bad = sum(tables.to_num(v) is None for v in filled)
        raise tables.InputError(f"column '{col}' is mostly text ({bad} of {len(filled)} values aren't numbers), so it "
                                "can't be a measure; use it as x, series or a filter")
    if not filled:
        stats.setdefault("empty", []).append(col)
    out = []
    for v in vals:
        x = tables.to_num(v)
        if v not in ("", None) and x is None:
            stats["bad"] += 1
        out.append(x)
    return out


def additive(how, pattern, metric=None):
    """Values that can be added into an "Other": counts and amounts, never rates, shares or multiples.
    A widget that names a wiki metric is decided by the metric's definition; otherwise by the format."""
    if metric is not None:
        return mg.additive(how, metric)
    p = (pattern or "").strip()
    return how in ("sum", "count") and "%" not in p and not p.endswith("x")


# labels that name a period, so a line over them is a trend: 2026, 2026-Q1, Q1 2026, FY26, 2026-H2, 2026-03, Mar 2026
PERIOD_LABEL = re.compile(r"(?i)(fy\s?)?\d{2,4}|(\d{4}[-\s]?(q[1-4]|h[12]|\d{1,2}))|((q[1-4]|h[12])[-\s]?(fy\s?)?\d{2,4})"
                          r"|((jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?[-\s]?\d{2,4})")


def shape_notes(t, xtype, xs, totals, dates_noted=False):
    """Say when the data doesn't fit the chart it was given. Notes only: the chart is still drawn as asked."""
    notes = []
    shown = [x for x in xs if totals.get(x) is not None]
    if t in ("line", "area"):
        periods = shown and all(PERIOD_LABEL.fullmatch(str(x).strip()) for x in shown)
        if xtype != "time" and not periods and not dates_noted and len(shown) > 1:
            notes.append("The x values aren't dates, so the line joins them in the order shown; "
                         "a column chart compares categories better.")
        if len(shown) == 1:
            notes.append("There is only one point, so this can't show a trend: a tile or the table reads better.")
    elif t in ("hbar", "column", "grouped_bar", "stacked_column") and len(shown) == 1:
        notes.append("There is only one bar, so there is nothing to compare: a tile reads better.")
    return notes


def _detect_x(values):
    vals = [v for v in values if v not in ("", None)]
    if not vals:
        return "category", {}
    dates, check = tables.read_dates(vals)
    share = 0.9 if not check["withhold"] else 1 - tables.dates_rule.WITHHOLD_SHARE     # dates nobody can order: hold back sooner
    if sum(d is not None for d in dates) >= share * len(vals) and not all(re.fullmatch(r"\d{4}", str(v)) for v in vals):
        return "time", {}
    return "category", {}


def prepare_widget(w, i, pos, base, spec_filters, cache, series_cap=SERIES_CAP, spec=None):
    """The widget's model for the page: rows to embed, series colours, table view columns, notes."""
    t = w["type"]
    model = {"id": w.get("id") or f"w{i + 1}", "type": t, "title": w["title"], "so_what": w.get("so_what", ""),
             "subtitle": w.get("subtitle", ""),
             "note": w.get("note", ""), "format": w.get("format", ""), "pos": pos, "notes": [], "opts": {},
             "series": [], "colors": {}, "filters": [], "table": [], "data": {"cols": [], "rows": []}}
    if t == "text":
        model["text_html"] = mini_markdown(w["text"])
        return model
    metric_rec = mg.resolve(w["metric"])[0] if "metric" in w else None
    if metric_rec is not None:
        # lineage: the page and stdout say which wiki definition the widget is held to
        model["metric"] = {k: metric_rec[k] for k in ("id", "slug", "title", "additivity")}
    if t in rt.TYPES:
        return rt.prepare(w, model, base, cache, spec or {})
    path = os.path.normpath(os.path.join(base, w["data"]))
    if path not in cache:
        cache[path] = tables.read_table(path)
    tbl = cache[path]
    cols = tbl["columns"]
    col = {role: tables.find_column(cols, name) for role, name in _fields_of(w) if role not in ("y", "column")}
    raw = tbl["rows"]
    stats = {"bad": 0}
    model["source_rows"] = len(raw)

    # filter columns present in this widget's data
    fcols = []
    for f in spec_filters:
        c = tables.find_column(cols, f["column"])
        if c is not None:
            fcols.append((f, c))
    frecs = []
    for f, c in fcols:
        key = "f:" + f["column"]
        if f.get("type") == "date":
            vals = tables.read_dates([r.get(c) for r in raw])[0]
            vals = [v.isoformat() if v else None for v in vals]
        else:
            vals = [r.get(c) if r.get(c) not in ("",) else "(blank)" for r in raw]
        frecs.append((key, vals))
        model["filters"].append(f["column"])
        if f.get("type") == "date":
            model.setdefault("_date_keys", []).append(key)

    def base_rows():
        out = []
        for j, r in enumerate(raw):
            rec = {}
            for key, vals in frecs:
                rec[key] = vals[j]
            out.append(rec)
        return out

    fkeys = [k for k, _ in frecs]
    fmt_ = w.get("format", "")
    agg = w.get("agg") or "sum"
    rows = base_rows()

    if t in CHART_XY or t == "waterfall":
        xcol = col["x"]
        xtype, xinfo = _detect_x([r.get(xcol) for r in raw])
        xdates, dates = tables.read_dates([r.get(xcol) for r in raw], w["data"], xcol)
        if dates["note"] and t not in ("hbar", "column", "stacked_column", "grouped_bar", "waterfall"):
            model["notes"].append(tables.plain_dates(dates["note"]) + (" The axis shows the labels as written." if xtype != "time" else ""))
        if t in ("hbar", "column", "stacked_column", "grouped_bar", "waterfall") and xtype == "time":
            xtype = "category"  # bars over dates read as categories; keep the label as written
            xinfo = {}
        ycols = w["y"] if isinstance(w["y"], list) else [w["y"]]
        ycols_real = [tables.find_column(cols, c) for c in ycols]
        yvals = [_parse_num_col(raw, c, stats) for c in ycols_real]
        scol = col.get("series")
        # a rate with its 95% interval and sample size: low/high travel as measures; with n the rate (and the
        # interval ends) are carried as rate x n over n, so merged rows average weighted by n
        interval = t in ("hbar", "column") and w.get("low") is not None
        weighted = t in ("hbar", "column") and w.get("n") is not None
        extra = {}
        if interval:
            extra["low"] = _parse_num_col(raw, col["low"], stats)
            extra["high"] = _parse_num_col(raw, col["high"], stats)
        nvals = _parse_num_col(raw, col["n"], stats) if weighted else None
        if weighted:
            agg = "mean"
        measures = ["y"] + list(extra)
        if xtype == "time":
            # a date filter on the chart's own time axis filters x directly: no duplicate key to embed
            for (f, c) in fcols:
                key = "f:" + f["column"]
                if f.get("type") == "date" and c == xcol and key in fkeys:
                    model["opts"].setdefault("alias", {})[key] = "x"
                    fkeys.remove(key)
                    for r in rows:
                        r.pop(key, None)
        for j, r in enumerate(raw):
            xv = raw[j].get(xcol, "")
            if xtype == "time":
                d = xdates[j]
                xv = d.isoformat() if d else None
            rows[j]["x"] = xv
        long = []
        for j, r in enumerate(rows):
            if r["x"] in (None, ""):
                continue
            for k, yc in enumerate(ycols):
                rec = dict(r)
                rec["series"] = ((raw[j].get(scol) or "(blank)") if scol
                                 else (humanize(re.sub(r"_pct$", "", yc)) if len(ycols) > 1 else ""))
                rec["y"] = yvals[k][j]
                for m, vals in extra.items():
                    rec[m] = vals[j]
                if weighted:
                    rec["_w"] = nvals[j]
                long.append(rec)
        # series folding on unfiltered totals
        totals = OrderedDict()
        for r in long:
            totals[r["series"]] = totals.get(r["series"], 0.0) + abs(r["y"] or 0.0)
        how0 = "sum" if t == "waterfall" else agg
        if len(ycols) > 1:
            series = [humanize(re.sub(r"_pct$", "", c)) for c in ycols]
            mapping = {s: s for s in series}
        elif scol and len(totals) > series_cap and not additive(how0, fmt_, metric_rec):
            # a rate, share or average can't be added into "Other": keep the largest series, say the rest are left out
            series = sorted(totals, key=lambda k: (-abs(totals[k]), str(k)))[:series_cap]
            keep_s = set(series)
            model["notes"].append(f"{len(totals) - series_cap} more series are not shown: these values are rates or "
                                  f"averages, which can't be added into an Other line. The source file has them all.")
            long[:] = [r for r in long if r["series"] in keep_s]
            mapping = {s: s for s in series}
        else:
            series, mapping = fold_series(totals, series_cap)
            if not scol:
                series = [""]
                mapping = {"": ""}
        if "Other" in series and scol:
            n_other = sum(1 for s in mapping.values() if s == "Other")
            model["notes"].append(f"{n_other} smaller series are folded into Other ({series_cap} colours at most).")
            for r in long:
                r["series"] = mapping[r["series"]]
        # x ordering and hbar/column limits
        how = "sum" if t == "waterfall" else agg
        seed(long, measures)
        if weighted:
            unweighted = 0
            for r in long:
                nn = r.pop("_w", None)
                for m in measures:
                    if r.get(m) is None or not nn or nn <= 0:
                        r[m], r[m + "#n"] = None, 0
                    else:
                        r[m], r[m + "#n"] = r[m] * nn, nn
                unweighted += 1 if (not nn or nn <= 0) else 0
            if unweighted:
                model["notes"].append(f"{unweighted} row(s) with no sample size (n) are left out: a rate is "
                                      "weighted by its n.")
        xt0 = OrderedDict((r["x"], r["y"]) for r in aggregate(long, ["x"], ["y"], how))
        xt = OrderedDict((k, v or 0.0) for k, v in xt0.items())
        sort = w.get("sort") or ("desc" if t == "hbar" else "x" if xtype == "time" else "none")
        xs = list(xt)
        if sort == "desc":
            xs.sort(key=lambda k: -xt[k])
        elif sort == "asc":
            xs.sort(key=lambda k: xt[k])
        elif sort == "x":
            xs.sort(key=lambda k: (k is None, str(k)))
        limit = w.get("limit") or (HBAR_LIMIT if t == "hbar" else None)
        if limit and len(xs) > limit and t in ("hbar", "column"):
            # "Other" is a sum, so it is only honest when the values add up: sum or count over raw rows.
            # One row per bar (an already-computed rate, score or average) is cut to the top bars instead.
            per_x = Counter(r["x"] for r in long)
            if additive(how, fmt_, metric_rec) and max(per_x.values()) > 1:
                keep = set(xs[:limit - 1])
                model["notes"].append(f"{len(xs) - limit + 1} smaller bars are folded into Other.")
                for r in long:
                    if r["x"] not in keep:
                        r["x"] = "Other"
                xs = xs[:limit - 1] + ["Other"]
            else:
                keep = set(xs[:limit])
                model["notes"].append(f"Showing the top {limit} of {len(xs)} bars; the source file has them all.")
                long[:] = [r for r in long if r["x"] in keep]
                xs = xs[:limit]
        keys = ["x", "series"] + fkeys
        data = regroup(long, keys, measures, how)
        data = _cap(data, keys, fkeys, model, measures, how)
        model["series"] = [s for s in series if s != ""] if scol or len(ycols) > 1 else []
        model["colors"] = {s: ("other" if s == "Other" else k + 1) for k, s in enumerate(model["series"])}
        model["notes"] += shape_notes(t, xtype, xs, xt0, bool(dates["note"]))
        model["opts"].update({"xType": xtype, "xOrder": xs, "agg": how,
                              "x_label": w.get("x_label") or humanize(w["x"]),
                              "y_label": w.get("y_label") or unit_label(humanize(re.sub(r"_pct$", "", ycols[0])) if len(ycols) == 1 else "Value", fmt_)})
        if t == "hbar":
            model["opts"].update({"band": w.get("band"), "diverging": bool(w.get("diverging")),
                                  "diverging_labels": w.get("diverging_labels"), "highlight": w.get("highlight")})
        if t == "column":
            model["opts"]["highlight"] = w.get("highlight")
        if t == "line" and w.get("control"):
            model["opts"]["control"] = True
            pts = [(x, xt0[x]) for x in xs if xt0.get(x) is not None]
            model["notes"].append(xmr.finding(xmr.xmr([v for _, v in pts]), [x for x, _ in pts]))
        if t == "grouped_bar":
            model["opts"]["horizontal"] = bool(w.get("horizontal"))
            model["opts"]["band"] = w.get("band")
        if t == "waterfall":
            model["opts"]["totals"] = w.get("totals") or []
        if interval or weighted:
            model["opts"]["rate"] = {"interval": interval, "weighted": weighted, "small": SMALL_SAMPLE,
                                     "scale": 100 if fmt_.rstrip().endswith("%") else 1}
        model["data"] = pack(data, ["x", "series"] + embed_cols(measures, how) + fkeys)
        model["table"] = [{"key": "x", "label": model["opts"]["x_label"]}]
        if model["series"]:
            model["table"] += [{"key": "y", "series": s, "label": s, "format": fmt_, "num": True} for s in model["series"]]
        else:
            model["table"] += [{"key": "y", "label": model["opts"]["y_label"], "format": fmt_, "num": True}]
        if interval or weighted:
            model["table"].append({"key": "ci", "label": "95% interval"})
            if weighted:
                model["table"] += [{"key": "n", "label": "Sample size (n)", "format": "0,0", "num": True},
                                   {"key": "sample", "label": "Sample"}]
        if t == "waterfall":
            model["table"].append({"key": "running", "label": "Running total", "format": fmt_, "num": True})

    elif t == "scatter":
        xs = _parse_num_col(raw, col["x"], stats)
        ys = _parse_num_col(raw, tables.find_column(cols, w["y"]), stats)
        scol, lcol = col.get("series"), col.get("label")
        pts = []
        for j, r in enumerate(rows):
            if xs[j] is None or ys[j] is None:
                continue
            rec = dict(r)
            rec.update({"x": xs[j], "y": ys[j], "series": (raw[j].get(scol) or "(blank)") if scol else "",
                        "label": raw[j].get(lcol, "") if lcol else ""})
            pts.append(rec)
        if scol:
            counts = OrderedDict()
            for p in pts:
                counts[p["series"]] = counts.get(p["series"], 0) + 1
            series, mapping = fold_series(counts, SCATTER_SERIES_CAP)
            if "Other" in series:
                model["notes"].append(f"{len(counts) - SCATTER_SERIES_CAP + 1} groups are folded into Other: "
                                      "a scatter shows three colours at most.")
            for p in pts:
                p["series"] = mapping[p["series"]]
            model["series"] = series
            model["colors"] = {s: ("other" if s == "Other" else k + 1) for k, s in enumerate(series)}
        if len(pts) > ROW_CAP:
            step = len(pts) / ROW_CAP
            sample = [pts[int(k * step)] for k in range(ROW_CAP)]
            model["notes"].append(f"Showing {ROW_CAP:,} of {len(pts):,} points (an even sample in file order); "
                                  "the source file has them all.")
            pts = sample
        model["opts"].update({"x_format": w.get("x_format", ""),
                              "x_label": w.get("x_label") or unit_label(humanize(w["x"]), w.get("x_format", "")),
                              "y_label": w.get("y_label") or unit_label(humanize(w["y"]), fmt_)})
        model["data"] = pack(pts, ["x", "y", "series", "label"] + fkeys)
        model["table"] = ([{"key": "label", "label": humanize(w["label"])}] if lcol else []) + [
            {"key": "x", "label": model["opts"]["x_label"], "format": w.get("x_format", ""), "num": True},
            {"key": "y", "label": model["opts"]["y_label"], "format": fmt_, "num": True}] + (
            [{"key": "series", "label": humanize(w["series"])}] if scol else [])

    elif t == "histogram":
        vals = _parse_num_col(raw, col["value"], stats)
        pts = []
        for j, r in enumerate(rows):
            if vals[j] is not None:
                rec = dict(r)
                rec["value"] = vals[j]
                pts.append(rec)
        present = [p["value"] for p in pts]
        marks = [{"value": float(m["value"]), "label": m["label"]} for m in (w.get("markers") or [])]
        span = present + [m["value"] for m in marks]  # a marker outside the data still gets drawn
        edges = nice_edges(min(span), max(span), w.get("bins") or 20) if present else [0, 1]
        if len(pts) > ROW_CAP:
            # pre-bin on a grid ten times finer than the display bins
            fine = (edges[1] - edges[0]) / 10
            for p in pts:
                p["value"] = round(math.floor((p["value"] - edges[0]) / fine) * fine + edges[0] + fine / 2, 10)
            pts = regroup(pts, ["value"] + fkeys, [], "count")
            pts = _cap(pts, ["value"] + fkeys, fkeys, model, [], "count")
            model["notes"].append(f"{len(present):,} values were pre-binned in Python to keep the file small.")
        model["opts"].update({"edges": edges, "markers": marks, "x_label": w.get("x_label") or unit_label(humanize(w["value"]), fmt_),
                              "y_label": w.get("y_label") or "Count"})
        model["data"] = pack(pts, ["value", "__n"] + fkeys)
        model["table"] = [{"key": "bin", "label": model["opts"]["x_label"]},
                          {"key": "count", "label": "Count", "format": "0,0", "num": True}]

    elif t == "funnel":
        vals = _parse_num_col(raw, tables.find_column(cols, w["value"]), stats)
        recs = []
        for j, r in enumerate(rows):
            rec = dict(r)
            rec.update({"step": raw[j].get(col["step"], ""), "value": vals[j]})
            recs.append(rec)
        order = list(OrderedDict((r["step"], 1) for r in recs))
        data = regroup(seed(recs, ["value"]), ["step"] + fkeys, ["value"], "sum")
        data = _cap(data, ["step"] + fkeys, fkeys, model, ["value"], "sum")
        model["opts"]["order"] = order
        model["data"] = pack(data, ["step", "value", "__n"] + fkeys)
        model["table"] = [{"key": "step", "label": humanize(w["step"])},
                          {"key": "value", "label": humanize(w["value"]), "format": fmt_, "num": True},
                          {"key": "pctFirst", "label": "% of first", "format": "0.0%", "num": True},
                          {"key": "pctPrev", "label": "% of previous", "format": "0.0%", "num": True}]

    elif t == "cohort":
        vals = _parse_num_col(raw, tables.find_column(cols, w["value"]), stats)
        tots = _parse_num_col(raw, col["total"], stats) if col.get("total") else [None] * len(raw)
        recs = []
        for j, r in enumerate(rows):
            rec = dict(r)
            per = tables.to_num(raw[j].get(col["period"], ""))
            rec.update({"cohort": raw[j].get(col["cohort"], ""),
                        "period": per if per is not None else raw[j].get(col["period"], ""),
                        "value": vals[j], "total": tots[j]})
            recs.append(rec)
        data = regroup(seed(recs, ["value", "total"]), ["cohort", "period"] + fkeys, ["value", "total"], "sum")
        data = _cap(data, ["cohort", "period"] + fkeys, fkeys, model, ["value", "total"], "sum")
        cohorts = sorted({r["cohort"] for r in data}, key=str)
        periods = sorted({r["period"] for r in data}, key=lambda p: (isinstance(p, str), p if not isinstance(p, str) else 0, str(p)))
        model["opts"].update({"cohorts": cohorts, "periods": periods, "rate": bool(col.get("total")),
                              "cohort_label": w.get("cohort_label") or humanize(w["cohort"]),
                              "period_label": w.get("period_label") or humanize(w["period"])})
        model["data"] = pack(data, ["cohort", "period", "value", "total", "__n"] + fkeys)
        model["table"] = [{"key": "cohort", "label": model["opts"]["cohort_label"]}] + [
            {"key": "p", "period": p, "label": str(p), "format": fmt_ or ("0%" if col.get("total") else ""), "num": True}
            for p in periods]

    elif t in ("counter", "bullet", "range"):
        names = {"counter": ("value", "target"), "bullet": ("value", "target", "band_low", "band_high"),
                 "range": ("low", "point", "high", "target")}[t]
        nums = {n: _parse_num_col(raw, col[n], stats) if col.get(n) else [None] * len(raw) for n in names}
        ccol = col.get("category")
        recs = []
        for j, r in enumerate(rows):
            rec = dict(r)
            rec["category"] = raw[j].get(ccol, "") if ccol else ""
            for n in names:
                rec[n] = nums[n][j]
            recs.append(rec)
        how = agg if t != "range" else "sum"
        keys = (["category"] if t != "counter" else []) + fkeys
        order = list(OrderedDict((r["category"], 1) for r in recs))
        data = regroup(seed(recs, list(names)), keys, list(names), how)
        data = _cap(data, keys, fkeys, model, list(names), how)
        limit = w.get("limit")
        if limit and len(order) > limit:
            order = order[:limit]
            model["notes"].append(f"Showing the first {limit} rows.")
        model["opts"].update({"agg": how, "order": order, "delta_good": w.get("delta_good", "up"),
                              "target_label": w.get("target_label") or "Target", "elapsed": w.get("elapsed"),
                              "period_label": w.get("period_label") or "period",
                              "has_target": bool(col.get("target")), "has_band": bool(col.get("band_low") or col.get("band_high"))})
        model["data"] = pack(data, (["category"] if t != "counter" else []) + embed_cols(list(names), how) + fkeys)
        lead = [] if t == "counter" else [{"key": "category", "label": humanize(w.get("category") or "")}]
        if t == "range":
            # low, point and high can come from different methods (a commit, a model's point): label each by what it is
            names = {n: w.get(f"{n}_label") or humanize(n) for n in ("low", "point", "high")}
            model["opts"].update({f"{n}_label": v for n, v in names.items()})
            model["table"] = lead + [{"key": n, "label": names[n], "format": fmt_, "num": True}
                                     for n in ("low", "point", "high")] + (
                [{"key": "target", "label": humanize("target"), "format": fmt_, "num": True}] if col.get("target") else [])
        else:
            model["table"] = lead + [{"key": "value", "label": w.get("value_label") or humanize(w["value"]),
                                      "format": fmt_, "num": True}]
            if col.get("target"):
                model["table"] += [{"key": "target", "label": model["opts"]["target_label"], "format": fmt_, "num": True},
                                   {"key": "delta", "label": "Difference", "format": _signed(fmt_), "num": True}]

    elif t == "table":
        spec_cols = w.get("columns") or cols
        tcols = []
        for c in spec_cols:
            c = c if isinstance(c, dict) else {"field": c}
            real = tables.find_column(cols, c["field"])
            tcols.append({"key": "c:" + real, "label": c.get("label") or humanize(real), "format": c.get("format", ""),
                          "field": real})
        recs = []
        for j, r in enumerate(rows):
            rec = dict(r)
            for c in tcols:
                v = raw[j].get(c["field"], "")
                x = tables.to_num(v) if c["format"] else None
                rec[c["key"]] = x if x is not None else v
            recs.append(rec)
        for c in tcols:
            c["num"] = bool(c["format"]) or tables.mostly_numeric([r[c["key"]] for r in recs[:200]])
            if not c["num"] and any(len(str(r[c["key"]])) > 32 for r in recs[:200]):
                c["wide"] = True  # free text wraps; every other cell stays on one line
            c.pop("field")
        limit = w.get("limit") or ROW_CAP
        if len(recs) > limit:
            model["notes"].append(f"Showing the first {limit:,} of {len(recs):,} rows; the source file has them all.")
            recs = recs[:limit]
        model["data"] = pack(recs, [c["key"] for c in tcols] + fkeys)
        model["table"] = tcols

    for c in stats.get("empty", []):
        model["notes"].append(f"Column '{c}' has no numbers in this file, so there is nothing to draw for it.")
    if stats["bad"]:
        model["notes"].append(f"{stats['bad']:,} value(s) could not be read as numbers and are left out.")
    if "x_label" in model["opts"] and not model["opts"].get("x_label"):
        model["opts"]["x_label"] = ""
    return model


def _signed(pattern):
    if not pattern:
        return "+0,0"
    return pattern if pattern.startswith(("+", "(")) else "+" + pattern


def _cap(data, keys, fkeys, model, measures, how):
    """Fit the rows under ROW_CAP: first bucket date-filter keys to months, then drop filter keys
    (date first) one at a time. Each step is noted on the widget."""
    if len(data) <= ROW_CAP:
        return data
    dates = [k for k in fkeys if k in set(model.get("_date_keys", ()))]
    if (model.get("metric") or {}).get("additivity") == "balance":
        dates = []      # a balance's dates never add, so a month can't stand for the dates inside it
        for r in data:
            for k in dates:
                if isinstance(r.get(k), str):
                    r[k] = r[k][:7]
        data = regroup(data, keys, measures, how)
        for k in dates:
            model["notes"].append(f"The {k[2:]} filter works by whole months on this widget.")
        if len(data) <= ROW_CAP:
            return data
    remaining = list(fkeys)
    for k in sorted(fkeys, key=lambda k: 0 if k in dates else 1):
        remaining.remove(k)
        base = [c for c in keys if c not in fkeys or c in remaining]
        data = regroup(data, base, measures, how)
        model["notes"].append(f"The {k[2:]} filter doesn't apply to this widget: too many combinations to embed.")
        model["filters"] = [f for f in model["filters"] if "f:" + f in remaining]
        if len(data) <= ROW_CAP:
            return data
    model["notes"].append(f"Showing the first {ROW_CAP:,} of {len(data):,} groups.")
    return data[:ROW_CAP]


def pack(recs, cols):
    present = [c for c in cols if any(c in r for r in recs)] if recs else cols
    return {"cols": present, "rows": [[_clean(r.get(c)) for c in present] for r in recs]}


def _clean(v):
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            return None
        return int(v) if v.is_integer() and abs(v) < 2 ** 53 else round(v, 6)
    return v


# ---------- static (no-JavaScript) view: the same numbers the table view shows ----------

def unpack(data):
    return [dict(zip(data["cols"], r)) for r in data["rows"]]


def display_rows(model):
    """Rows for the table view with no filters applied: mirrors tableRows() in dashboard.js."""
    t = model["type"]
    rows = unpack(model["data"])
    o = model["opts"]
    if t in CHART_XY or t == "waterfall":
        ms = ["y"] + [m for m in ("low", "high") if m in model["data"]["cols"]]
        g = aggregate(rows, ["x", "series"], ms, o.get("agg", "sum"))
        order = o.get("xOrder") or []
        byx = OrderedDict((x, {"x": x}) for x in order)
        for r in g:
            rec = byx.setdefault(r["x"], {"x": r["x"]})
            rec["y" + (":" + r["series"] if model["series"] else "")] = r["y"]
            if o.get("rate"):
                rec.update(rate_fields(r, o, model["format"]))
        out = list(byx.values())
        if t == "waterfall":
            run = 0.0
            for r in out:
                if r["x"] in (o.get("totals") or []):
                    run = r.get("y") or 0.0
                else:
                    run += r.get("y") or 0.0
                r["running"] = run
        return out
    if t == "scatter" or t == "table":
        return rows
    if t == "histogram":
        edges = o["edges"]
        counts = [0.0] * (len(edges) - 1)
        for r in rows:
            k = _bin_index(r["value"], edges)
            if k is not None:
                counts[k] += r.get("__n", 1)
        return [{"bin": f"{fmt.format_value(edges[k], '0,0[.]00')}"
                        f"–{fmt.format_value(edges[k + 1], '0,0[.]00')}", "count": c} for k, c in enumerate(counts)]
    if t == "funnel":
        g = {r["step"]: r["value"] for r in aggregate(rows, ["step"], ["value"], "sum")}
        out, first, prev = [], None, None
        for s in o["order"]:
            v = g.get(s)
            if v is None:
                continue
            first = v if first is None else first
            out.append({"step": s, "value": v, "pctFirst": (v / first * 100) if first else None,
                        "pctPrev": (v / prev * 100) if prev else 100.0})
            prev = v
        return out
    if t == "cohort":
        g = aggregate(rows, ["cohort", "period"], ["value", "total"], "sum")
        out = OrderedDict((c, {"cohort": c}) for c in o["cohorts"])
        for r in g:
            v = r["value"]
            if o["rate"]:
                v = (r["value"] / r["total"] * 100) if r.get("total") else None
            out[r["cohort"]]["p:" + str(r["period"])] = v
        return list(out.values())
    if t in ("counter", "bullet", "range"):
        names = [c for c in model["data"]["cols"] if c not in ("category", "__n") and not c.startswith("f:") and "#" not in c]
        keys = [] if t == "counter" else ["category"]
        g = aggregate(rows, keys, names, o.get("agg", "sum"))
        if t != "counter":
            idx = {r["category"]: r for r in g}
            g = [idx[c] for c in o["order"] if c in idx]
        for r in g:
            if r.get("target") is not None and r.get("value") is not None:
                r["delta"] = r["value"] - r["target"]
        return g
    return rows


def wilson(p, n, z=Z95):
    """95% Wilson score interval for a proportion p (0-1) over n trials. Mirrors wilson() in dashboard.js."""
    p = min(1.0, max(0.0, p))
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def rate_interval(r, o):
    """(low, high, n) of an aggregated rate row. One source row keeps its own interval; merged rows get the
    Wilson interval of the pooled rate over the summed n, or none without n. Mirrors rateInterval() in dashboard.js."""
    ro = o["rate"]
    n = r.get("y#n") if ro["weighted"] else None
    if r.get("y") is None:
        return None, None, n
    if (r.get("__n") or 1) > 1:
        if not n:
            return None, None, n
        lo, hi = wilson(r["y"] / ro["scale"], n)
        return lo * ro["scale"], hi * ro["scale"], n
    if not ro["interval"]:
        return None, None, n
    return r.get("low"), r.get("high"), n


def ci_text(lo, hi, pattern):
    """'51–72%': the interval in the widget's format, the unit said once."""
    if lo is None or hi is None:
        return ""
    a = fmt.format_value(lo, pattern or "0,0[.]00")
    if (pattern or "").rstrip().endswith("%"):
        a = a.rstrip("%")
    return f"{a}–{fmt.format_value(hi, pattern or '0,0[.]00')}"


def rate_fields(r, o, pattern):
    lo, hi, n = rate_interval(r, o)
    return {"ci": ci_text(lo, hi, pattern), "lowv": lo, "highv": hi, "n": n,
            "sample": "small sample" if n is not None and n < o["rate"]["small"] else ""}


def _bin_index(v, edges):
    if v is None or v < edges[0] or v > edges[-1]:
        return None
    for k in range(len(edges) - 1):
        if v < edges[k + 1] or k == len(edges) - 2:
            return k
    return None


def cell(model, col, row):
    if col["key"] == "y" and col.get("series") is not None:
        v = row.get("y:" + col["series"])
    elif col["key"] == "p":
        v = row.get("p:" + str(col["period"]))
    else:
        v = row.get(col["key"])
    if v is None or v == "":
        return ""
    if col.get("num") and isinstance(v, (int, float)):
        return fmt.format_value(v, col.get("format") or "0,0[.]00")
    return str(v)


def static_table(model):
    rows = display_rows(model)
    cols = model["table"]
    if not cols:
        return ""
    shown = rows[:STATIC_ROWS]
    h = ['<table class="data"><caption class="sr">', esc(model["title"]), "</caption><thead><tr>"]
    for c in cols:
        h.append(f'<th scope="col"{" class=num" if c.get("num") else ""}>{esc(c["label"])}</th>')
    h.append("</tr></thead><tbody>")
    for r in shown:
        h.append("<tr>")
        for k, c in enumerate(cols):
            tag = "th scope=\"row\"" if k == 0 and not c.get("num") else "td"
            cls = ' class="num"' if c.get("num") else ' class="wide"' if c.get("wide") else ""
            h.append(f"<{tag}{cls}>{esc(cell(model, c, r))}</{tag.split()[0]}>")
        h.append("</tr>")
    h.append("</tbody></table>")
    if len(rows) > STATIC_ROWS:
        h.append(f'<p class="note">First {STATIC_ROWS} of {len(rows):,} rows.</p>')
    return "".join(h)


def counter_static(model):
    rows = display_rows(model)
    if not rows or rows[0].get("value") is None:
        return ""
    r = rows[0]
    f = model["format"]
    out = f'<p class="big">{esc(fmt.format_value(r["value"], f))}</p>'
    if r.get("target") is not None:
        out += (f'<p class="vs">{esc(model["opts"]["target_label"])} {esc(fmt.format_value(r["target"], f))} · '
                f'{esc(fmt.format_value(r["delta"], _signed(f)))}</p>')
    return out


# ---------- text ----------

def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def _inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def mini_markdown(text):
    """Paragraphs, '- ' lists, **bold**, *italic*, `code`. Everything else is escaped text."""
    out, items, para = [], [], []

    def flush():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{_inline(i)}</li>" for i in items) + "</ul>")
            items.clear()
    for line in (text or "").splitlines():
        s = line.strip()
        if not s:
            flush()
        elif re.match(r"^[-*]\s+", s):
            if para:
                out.append("<p>" + _inline(" ".join(para)) + "</p>")
                para.clear()
            items.append(re.sub(r"^[-*]\s+", "", s))
        else:
            if items:
                flush()
            para.append(s)
    flush()
    return "".join(out)


# ---------- page ----------

def safe_json(obj):
    """JSON for a <script type="application/json"> block: no '<', '>', '&' or line separators survive raw."""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return (s.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def read_asset(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _d3_notice():
    with open(os.path.join(SKILL, "third_party", "D3-LICENSE"), encoding="utf-8") as fh:
        return " ".join(fh.read().split()).replace("*/", "* /")


D3_NOTICE = _d3_notice()  # the full ISC notice travels with the inlined copy, as the licence asks


def d3_source():
    with open(D3_FILE, "rb") as fh:
        blob = fh.read()
    if hashlib.sha256(blob).hexdigest() != D3_SHA256:
        raise InputError("assets/d3.v7.9.0.min.js does not match the official v7.9.0 build (sha256 differs)")
    return blob.decode("utf-8")


def theme_css(theme):
    """CSS custom properties for both modes. Dark has its own validated steps; it is not an inversion."""
    def block(t, mode):
        v = [f"--page:{t['page']}", f"--surface:{t['surface']}", f"--surface-alt:{t['surface_alt']}",
             f"--ink:{t['ink']}", f"--ink-2:{t['ink_muted']}", f"--grid:{t['grid']}", f"--axis:{t['axis']}",
             f"--border:{t['border']}", f"--accent:{t['accent']}", f"--other:{t['other']}",
             f"--neg:{t['diverging'][0]}", f"--pos:{t['diverging'][1]}", f"--mid:{t['neutral_mid']}",
             f"--good:{t['status']['good']}", f"--warning:{t['status']['warning']}",
             f"--critical:{t['status']['critical']}", f"--good-text:{t['good_text']}", f"--bad-text:{t['bad_text']}"]
        cat = t["categorical"]
        for k in range(8):
            v.append(f"--s{k + 1}:{cat[k % len(cat)] if k < len(cat) else t['other']}")
        seq = pc.sequential_ramp(t["sequential"], mode, 7)
        for k, c in enumerate(seq):
            v.append(f"--q{k + 1}:{c}")
            ink = "#ffffff" if pc.contrast("#ffffff", c) >= pc.contrast("#14171c", c) else "#14171c"
            v.append(f"--q{k + 1}-ink:{ink}")
        ordr = pc.ordinal_ramp(t["sequential"], mode, 6, t["surface"]) or [t["categorical"][0]] * 6
        for k, c in enumerate(ordr):
            v.append(f"--o{k + 1}:{c}")
        return ";".join(v) + ";"
    font = theme.get("font") or 'system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'
    light, dark = block(theme["light"], "light"), block(theme["dark"], "dark")
    return (f":root{{color-scheme:light;--font:{font};{light}}}\n"
            f"@media (prefers-color-scheme:dark){{:root:where(:not([data-theme=light])){{color-scheme:dark;{dark}}}}}\n"
            f":root[data-theme=dark]{{color-scheme:dark;{dark}}}\n"
            f":root[data-theme=light]{{color-scheme:light;{light}}}\n"
            f"@media print{{:root,:root[data-theme]{{color-scheme:light;{light}}}}}\n")


def widget_html(w, row0, level):
    """One widget card; row0 is the first grid row of its block."""
    h = []
    p = w["pos"]
    style = f"--c:{p['col'] + 1};--r:{p['row'] - row0 + 1};--sx:{p['sizeX']};--sy:{p['sizeY']}"
    h.append(f'<section class="w w-{w["type"]}" id="{esc(w["id"])}" style="{style}" '
             f'aria-labelledby="{esc(w["id"])}-t" data-state="loading">')
    h.append('<div class="w-head">')
    h.append(f'<{level} id="{esc(w["id"])}-t">{esc(w["title"])}</{level}>')
    if w["type"] not in ("text", "table", "kpi"):
        h.append('<button type="button" class="tbl-toggle" hidden aria-pressed="false">Table</button>')
    h.append("</div>")
    if w.get("subtitle"):
        h.append(f'<p class="w-sub">{_inline(w["subtitle"])}</p>')
    if w.get("so_what"):
        h.append(f'<p class="so-what">{_inline(w["so_what"])}</p>')
    h.append(rt.warnings_html(w))
    if w["type"] == "text":
        h.append(f'<div class="text-body">{w["text_html"]}</div>')
    elif w["type"] == "kpi":
        h.append(rt.kpi_html(w))
    else:
        h.append(rt.local_select_html(w))
        if w["type"] == "counter":
            h.append(f'<div class="fallback">{counter_static(w)}</div>')
        h.append('<div class="legend" hidden></div><div class="plot" hidden></div>')
        h.append(f'<div class="tablewrap">{static_table(w)}</div>')
        h.append('<div class="state" hidden role="status"></div>')
    notes = list(w.get("notes") or []) + ([w["note"]] if w.get("note") else [])
    if w.get("metric"):
        notes.append(f"Definition: {w['metric']['title']}, as defined in the RevOps wiki "
                     f"(metric {w['metric']['slug']}).")
    if notes:
        h.append('<p class="note">' + " ".join(esc(n) for n in notes) + "</p>")
    h.append("</section>")
    return "\n".join(h)


BADGES = (   # the bracketed word beside a target, explained once on the page when it is used
    ("your targets", "comes from your own target figures"), ("your policy", "comes from the policy you gave"),
    ("your history", "comes from your own past results"), ("your plan", "comes from your plan"),
    ("pack default", "is a starting value this page uses because you gave none: replace it with your own"))


def badge_note(body):
    used = [f"[{name}] {what}" for name, what in BADGES if f"[{name}]" in body]
    return f'<p class="page-note">What the brackets mean: {esc("; ".join(used))}.</p>' if used else ""


def render_html(page, theme):
    css = theme_css(theme) + read_asset(CSS_FILE)
    js = read_asset(JS_FILE)
    widgets = sorted(page["widgets"], key=lambda w: (w["pos"]["row"], w["pos"]["col"]))
    h = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         f"<title>{esc(page['title'])}</title>", '<meta name="generator" content="revops-dashboards">',
         f"<style>{css}</style>", "</head>", "<body>",
         '<a class="skip" href="#grid">Skip to the charts</a>',
         '<header class="masthead"><div class="mast-top">',
         f"<h1>{esc(page['title'])}</h1>",
         '<button type="button" class="theme-toggle" hidden aria-label="Colour theme: automatic">Theme: auto</button>',
         "</div>"]
    if page.get("subtitle"):
        h.append(f'<p class="subtitle">{esc(page["subtitle"])}</p>')
    meta = []
    if page.get("as_of"):
        meta.append(f'As of <time datetime="{esc(page["as_of"])}">{esc(page["as_of"])}</time>')
    if page.get("source"):
        meta.append(f"Source: {esc(page['source'])}")
    if meta:
        h.append('<p class="meta">' + " · ".join(meta) + "</p>")
    h.append(alerts.banner_html(page.get("alerts")))
    if page.get("takeaways"):
        h.append('<section class="takeaways" aria-labelledby="tk-h"><h2 id="tk-h">What the data says</h2><ul>')
        h += [f"<li>{_inline(t)}</li>" for t in page["takeaways"]]
        h.append("</ul></section>")
    if page.get("notes"):
        h.append(f'<p class="page-note">{_inline(page["notes"])}</p>')
    h.append("</header>")
    h.append('<form class="filters" hidden aria-label="Filters" onsubmit="return false"></form>')
    h.append('<p class="filter-status" hidden role="status" aria-live="polite"></p>')
    h.append('<main id="grid">')
    below = len(h)         # the badges are explained under the tiles that carry them
    by_id = {w["id"]: w for w in widgets}
    if page.get("sections"):
        kpis = [w for w in widgets if w["type"] == "kpi"]
        if kpis:
            h.append('<div class="grid kpi-row">')
            h += [widget_html(w, kpis[0]["pos"]["row"], "h2") for w in kpis]
            h.append("</div>")
            below = len(h)
        for sec in page["sections"]:
            ws = sorted((by_id[x] for x in sec["widgets"]), key=lambda w: (w["pos"]["row"], w["pos"]["col"]))
            row0 = min(w["pos"]["row"] for w in ws)
            sid = esc(sec["id"])
            if sec["more"]:
                h.append(f'<details class="story more" id="{sid}"><summary><span class="sec-title">{esc(sec["title"])}'
                         f'</span> <span class="claim">{_inline(sec["claim"])}</span></summary>')
            else:
                h.append(f'<section class="story" id="{sid}" aria-labelledby="{sid}-h">'
                         f'<div class="sec-head"><h2 id="{sid}-h">{esc(sec["title"])}</h2>'
                         f'<p class="claim">{_inline(sec["claim"])}</p>'
                         f'<p class="chip" hidden></p></div>')
            h.append('<div class="grid">')
            h += [widget_html(w, row0, "h3") for w in ws]
            h.append("</div>")
            h.append("</details>" if sec["more"] else "</section>")
    else:
        h.append('<div class="grid">')
        h += [widget_html(w, 0, "h2") for w in widgets]
        h.append("</div>")
    h.append("</main>")
    h.insert(below, badge_note("".join(h)))
    h.append('<footer class="foot"><p>Charts drawn with d3 v7.9.0 (ISC licence); '
             'grid after Redash (BSD-2-Clause).</p><noscript><p>JavaScript is off, so this page shows the tables '
             'and takeaways without charts or filters.</p></noscript></footer>')
    h.append('<div class="tip" role="tooltip" hidden></div>')
    h.append(f'<script type="application/json" id="dash-data">{safe_json(page_payload(page))}</script>')
    h.append(f"<script>/*! d3 v7.9.0 | {D3_NOTICE} */\n{d3_source()}</script>")
    h.append(f"<script>{js}</script>")
    h.append("</body></html>")
    return "\n".join(h)


def page_payload(page):
    keep = ("id", "type", "title", "format", "series", "colors", "opts", "table", "data", "filters", "pos", "notes")
    return {"title": page["title"], "as_of": page.get("as_of"), "grid": GRID,
            "filters": page.get("filters_model", []),
            "widgets": [{k: w.get(k) for k in keep if k in w} for w in page["widgets"]]}


# ---------- build ----------

def prepare_page(spec, base, series_cap=SERIES_CAP):
    errors = validate_spec(spec, base)
    if errors:
        raise SpecError(errors)
    widgets = spec["widgets"]
    positions = story.place(spec, place_widgets) if spec.get("sections") else place_widgets(widgets)
    filters = spec.get("filters") or []
    cache = {}
    models = [prepare_widget(w, i, positions[i], base, filters, cache, series_cap, spec) for i, w in enumerate(widgets)]
    assign_colors(models, series_cap)
    sections = []
    by_id = {m["id"]: m for m in models}
    for s in spec.get("sections") or []:
        for x in s["widgets"]:  # the section's highlight picks out the same entity in each of its charts
            m = by_id[x]
            if s.get("highlight") and m["type"] in ("hbar", "column") and not m["opts"].get("highlight"):
                m["opts"]["highlight"] = list(s["highlight"])
        sections.append({"id": s["id"], "title": s["title"], "claim": s["claim"], "widgets": list(s["widgets"]),
                         "more": bool(s.get("more")), "highlight": s.get("highlight") or []})
    fmodel = []
    for f in filters:
        key = "f:" + f["column"]
        vals = set()
        for m in models:
            if key in m["data"]["cols"]:
                k = m["data"]["cols"].index(key)
                vals |= {r[k] for r in m["data"]["rows"] if r[k] not in (None,)}
        ftype = f.get("type", "select")
        entry = {"key": key, "column": f["column"], "label": f.get("label") or humanize(f["column"]), "type": ftype}
        if ftype == "date":
            ds = sorted(v for v in vals if isinstance(v, str))
            entry.update({"min": ds[0] if ds else None, "max": ds[-1] if ds else None})
        else:
            entry["values"] = sorted((str(v) for v in vals), key=lambda s: (s == "(blank)", s.lower()))
        fmodel.append(entry)
    return {"title": spec["title"], "subtitle": spec.get("subtitle"), "as_of": spec.get("as_of"),
            "source": spec.get("source"), "takeaways": spec.get("takeaways") or [], "notes": spec.get("notes"),
            "widgets": models, "filters_model": fmodel, "sections": sections,
            "alerts": alerts.evaluate_spec(spec, base)}


def assign_colors(models, cap=SERIES_CAP):
    """Colour follows the entity: a series name keeps the slot it got where it first appeared, on
    every widget of the page. A clash inside one widget takes that widget's lowest free slot."""
    slot_of = {}
    for m in models:
        if not m.get("series"):
            continue
        used, colors = set(), {}
        names = [s for s in m["series"] if s != "Other"]
        for s in names:  # names seen before keep their slot
            k = slot_of.get(s)
            if k is not None and k not in used:
                colors[s] = k
                used.add(k)
        for s in names:
            if s in colors:
                continue
            k = next((j for j in range(1, cap + 1) if j not in used), None)
            colors[s] = k if k is not None else "other"
            if k is not None:
                used.add(k)
                slot_of.setdefault(s, k)
        if "Other" in m["series"]:
            colors["Other"] = "other"
        m["colors"] = colors


class SpecError(Exception):
    def __init__(self, errors):
        super().__init__(errors[0])
        self.errors = errors


def build(spec_path, out_dir, theme_path=None, redash=False, write_spec=False, force=False):
    spec = load_json(spec_path)
    base = os.path.dirname(os.path.abspath(spec_path))
    theme = pc.load_theme(theme_path) if theme_path else pc.merge_theme({})
    cap = min(SERIES_CAP, len(theme["light"]["categorical"]), len(theme["dark"]["categorical"]))
    page = prepare_page(spec, base, cap)
    os.makedirs(out_dir, exist_ok=True)
    doc = render_html(page, theme)
    out_html = os.path.join(out_dir, "dashboard.html")
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(doc)
    if write_spec and os.path.abspath(os.path.join(out_dir, "dashboard.json")) != os.path.abspath(spec_path):
        with open(os.path.join(out_dir, "dashboard.json"), "w", encoding="utf-8") as fh:
            json.dump(spec, fh, indent=2, ensure_ascii=False)
    result = {"html": "dashboard.html", "bytes": len(doc.encode("utf-8")), "widgets": len(page["widgets"]),
              "notes": {w["title"]: w["notes"] for w in page["widgets"] if w["notes"]}}
    metrics = {w["id"]: w["metric"]["slug"] for w in page["widgets"] if w.get("metric")}
    if metrics:
        result["metrics"] = metrics     # which widget shows which wiki metric: what a definition change touches
    if page.get("alerts"):
        result["alerts"] = alerts.counts(page["alerts"])
    if redash:
        import redash_export
        result["redash_export"] = redash_export.write_export(spec, page, out_dir, base, force)
    return result



class JsonArgs(argparse.ArgumentParser):
    """Argument errors follow the exit contract too: one JSON object on stdout, exit 1, no usage dump."""
    def error(self, message):
        print(json.dumps({"error": message}))
        sys.exit(1)


def main(argv=None):
    try:
        return run(argv)
    except SpecError as e:
        return err_json(e.errors[0], e.errors)
    except (InputError, pc.InputError) as e:
        return err_json(str(e))
    except Exception as e:  # never show a traceback
        return err_json(f"unexpected error ({type(e).__name__}): {e}")


def run(argv=None):
    ap = JsonArgs(description=__doc__.splitlines()[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--spec", help="dashboard spec JSON (see templates/dashboard.json)")
    src.add_argument("--from-skill", help="an output folder written by another revops skill")
    ap.add_argument("--source-data", help="with --from-skill: the skill's input folder, for charts its output lacks "
                                          "(the pipeline preset reads closed-won dates from pipeline_opportunities.csv)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--redash", action="store_true", help="also write redash_export/")
    ap.add_argument("--force", action="store_true", help="with --redash: replace SQL you edited in redash_export/")
    ap.add_argument("--theme", help="theme JSON overriding colours and font (see templates/theme.json)")
    a = ap.parse_args(argv)
    if a.redash and not a.force:  # checked before anything is written
        import redash_export
        mine = redash_export.edited_queries(os.path.join(a.out, "redash_export"))
        if mine:
            raise InputError(f"redash_export/queries/{mine[0]} has SQL you edited ({len(mine)} file(s)); "
                             "rebuilding would replace it. Move the folder aside, or pass --force")
    if a.source_data and not a.from_skill:
        raise InputError("--source-data goes with --from-skill")
    if a.from_skill:
        import presets
        spec_path, kind = presets.write_preset(a.from_skill, a.out, source_data=a.source_data)
        result = build(spec_path, a.out, a.theme, a.redash, write_spec=False, force=a.force)
        result["preset"] = kind
        stale = presets.stale_note(a.from_skill, a.source_data)
        if stale:
            result["notes"]["Page"] = [stale]
    else:
        result = build(a.spec, a.out, a.theme, a.redash, force=a.force)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
