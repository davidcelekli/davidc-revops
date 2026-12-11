#!/usr/bin/env python3
"""Write a Redash export next to the HTML dashboard: redash_export/ with

  dashboard.json            the dashboard: name, tags, filters flag and its widgets with grid positions
  queries/<key>.json        one query per data file: placeholder SQL (a comment plus the column list)
  visualizations/<key>.json one visualization per widget, bound to its query by key
  README.md                 the steps
  push_to_redash.py         stdlib-only; dry run unless --execute; reads REDASH_URL and REDASH_API_KEY

Payload field names follow the bodies Redash's own API tests send (POST /api/queries,
/api/visualizations, /api/dashboards, /api/widgets). Positions use Redash's grid (12 columns, 50px
rows), so the layout carries over. This module only writes files: it never calls the network.
Redash is BSD-2-Clause, (c) Arik Fraimovich; see third_party/REDASH-LICENSE.
"""

import json
import os
import re
import shutil

import fmt
import tables

HERE = os.path.dirname(os.path.abspath(__file__))
PUSH_SCRIPT = os.path.join(HERE, "push_to_redash.py")

CHART_TYPES = {"line": "line", "area": "area", "column": "column", "stacked_column": "column",
               "grouped_bar": "column", "hbar": "column", "scatter": "scatter", "histogram": "column",
               "waterfall": "column", "bullet": "column", "range": "column"}
# What Redash can't draw the same way; the export says so on the visualization and in the README.
APPROX = {
    "histogram": "Redash charts don't bin values: bin in SQL (e.g. width_bucket) and return bin, count.",
    "waterfall": "Redash has no waterfall chart: this shows each step as a column. Return step, amount.",
    "bullet": "Redash has no bullet chart: value and target are drawn as two column series.",
    "range": "Redash has no range chart: low, point and high are drawn as three column series.",
    "arr_bridge": "Redash has no waterfall: the bridge's movements are drawn as grouped columns per period, and "
                  "NRR/GRR and the reconciliation check are not computed. Return period, start, new, expansion, "
                  "contraction, churn, end.",
    "counter": "Redash's counter shows one row as it is: aggregate in SQL to one row (the HTML page sums or averages).",
}
HTML_ONLY = {
    "pacing": "Revenue pacing (history-based expected pace, projection and tier lines) has no Redash chart; it is "
              "computed by the skill. Redash's closest is a line chart of cumulative bookings by day.",
    "journey": "The customer journey chart (channel lanes, milestones, stages) has no Redash equivalent.",
    "stage_durations": "Median days between milestones is computed by the skill; in Redash, compute it in SQL and "
                       "use a bar chart.",
    "kpi": "KPI tiles (value, target, gap, pace) are drawn by the skill; in Redash use a counter with a target column.",
    "board_metrics": "Board efficiency metrics (net new ARR, quick ratio, magic number, CAC payback, burn multiple, "
                     "Rule of 40) are computed by the skill with their formula variants; in Redash compute each in "
                     "SQL and show a table.",
}
MARKER = "-- revops-dashboards placeholder"
NOOP_SQL = "SELECT 1 AS placeholder WHERE 1 = 0;"


def slug(text, taken):
    base = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:40] or "item"
    s, k = base, 2
    while s in taken:
        s, k = f"{base}-{k}", k + 1
    taken.add(s)
    return s


def real(columns, name):
    return tables.find_column(columns, name) if name else None


def number_format(w):
    p = w.get("format") or ""
    return fmt.portable(p) if p else "0,0[.]00"


def chart_options(w, cols):
    t = w["type"]
    x = real(cols, w.get("x"))
    mapping = {}
    if t == "bullet":
        mapping = {real(cols, w["category"]) if w.get("category") else None: "x",
                   real(cols, w["value"]): "y", real(cols, w["target"]): "y"}
    elif t == "range":
        mapping = {real(cols, w["category"]) if w.get("category") else None: "x",
                   real(cols, w["low"]): "y", real(cols, w["point"]): "y", real(cols, w["high"]): "y"}
    elif t == "histogram":
        mapping = {real(cols, w["value"]): "x"}
    else:
        mapping[x] = "x"
        ys = w["y"] if isinstance(w.get("y"), list) else [w.get("y")]
        for y in ys:
            mapping[real(cols, y)] = "y"
        if w.get("series"):
            mapping[real(cols, w["series"])] = "series"
    mapping.pop(None, None)
    return {
        "globalSeriesType": CHART_TYPES[t],
        "columnMapping": mapping,
        "series": {"stacking": "stack" if t == "stacked_column" else None, "error_y": {"type": "data", "visible": True}},
        # a range's low, point and high can be different methods: name each series by what it is
        "seriesOptions": {real(cols, w[k]): {"name": w[f"{k}_label"]} for k in ("low", "point", "high")
                          if t == "range" and w.get(f"{k}_label") and real(cols, w[k])},
        "swappedAxes": t == "hbar" or (t == "grouped_bar" and bool(w.get("horizontal"))) or t in ("bullet", "range"),
        "sortX": t not in ("hbar",) and w.get("sort") in (None, "x"),
        "legend": {"enabled": bool(w.get("series")) or t in ("bullet", "range")},
        "xAxis": {"type": "-", "labels": {"enabled": True}, "title": {"text": w.get("x_label") or ""}},
        "yAxis": [{"type": "linear", "title": {"text": w.get("y_label") or ""}}],
        "numberFormat": number_format(w),
        "percentFormat": "0[.]00%",
        "showDataLabels": t in ("hbar", "column", "waterfall"),
        "missingValuesAsZero": True,
    }


def viz_for(w, cols):
    """(redash type, options) for one widget."""
    t = w["type"]
    if t == "counter":
        return "COUNTER", {"counterColName": real(cols, w["value"]),
                           "targetColName": real(cols, w["target"]) if w.get("target") else None,
                           "rowNumber": 1, "targetRowNumber": 1, "stringDecimal": 0,
                           "stringDecChar": ".", "stringThouSep": ",", "countRow": False,
                           "tooltipFormat": "0,0.000"}
    if t == "funnel":
        return "FUNNEL", {"stepCol": {"colName": real(cols, w["step"]), "displayAs": "Steps"},
                          "valueCol": {"colName": real(cols, w["value"]), "displayAs": "Value"},
                          "autoSort": False, "itemsLimit": 100, "numberFormat": number_format(w),
                          "percentFormat": "0[.]00%"}
    if t == "cohort":
        return "COHORT", {"timeInterval": "monthly", "mode": "diagonal",
                          "dateColumn": real(cols, w["cohort"]), "stageColumn": real(cols, w["period"]),
                          "totalColumn": real(cols, w["total"]) if w.get("total") else None,
                          "valueColumn": real(cols, w["value"]), "percentValues": bool(w.get("total"))}
    if t == "arr_bridge":
        pcol = real(cols, w.get("period")) or real(cols, "period") or real(cols, "quarter") or real(cols, "month")
        ys = [real(cols, w.get(k) or k) for k in ("new", "expansion", "contraction", "churn")]
        mapping = {pcol: "x", **{c: "y" for c in ys if c}}
        mapping.pop(None, None)
        return "CHART", {"globalSeriesType": "column", "columnMapping": mapping,
                         "series": {"stacking": None, "error_y": {"type": "data", "visible": True}}, "seriesOptions": {},
                         "swappedAxes": False, "sortX": True, "legend": {"enabled": True},
                         "xAxis": {"type": "-", "labels": {"enabled": True}, "title": {"text": "Period"}},
                         "yAxis": [{"type": "linear", "title": {"text": "ARR movement"}}],
                         "numberFormat": number_format(w), "percentFormat": "0[.]00%", "showDataLabels": True,
                         "missingValuesAsZero": True}
    if t == "table":
        spec_cols = w.get("columns") or cols
        out = []
        for i, c in enumerate(spec_cols):
            c = c if isinstance(c, dict) else {"field": c}
            name = real(cols, c["field"])
            num = bool(c.get("format"))
            out.append({"name": name, "title": c.get("label") or name, "visible": True, "order": i,
                        "displayAs": "number" if num else "string", "alignContent": "right" if num else "left",
                        "numberFormat": fmt.portable(c["format"]) if num else None})
        return "TABLE", {"itemsPerPage": 25, "columns": out}
    return "CHART", chart_options(w, cols)


def comment_safe(text):
    """Text that can sit inside a '--' comment: no line breaks or control characters, no comment markers."""
    t = re.sub(r"[\x00-\x1f\x7f\u0085\u2028\u2029]+", " ", str(text))
    return t.replace("*/", "* /").replace("/*", "/ *").replace("--", "- -")


def placeholder_sql(name, data, cols, agg=None, params=None):
    """A comment naming the columns, then a fixed no-op. Nothing from the data file is ever executable."""
    lines = [f"{MARKER} for '{comment_safe(name)}'.",
             f"-- The dashboard was drawn from {comment_safe(data)}. Replace this with SQL against your own",
             "-- warehouse that returns these columns, with these exact names:",
             *[f"--   {comment_safe(c)}" for c in cols],
             *([f"-- {comment_safe(a)}" for a in agg] if agg else []),
             *([f"-- Typed parameters for the page's filters: {comment_safe(', '.join(params))}. Use each in your WHERE "
                "clause (a multi-value list for a select, start and end for a date range)."] if params else []),
             "-- To use a dashboard filter, alias its column with a ::filter suffix, e.g. segment AS \"segment::filter\".",
             NOOP_SQL]
    return "\n".join(lines)


# a filter value is offered as an enum option only when it can't break SQL once Redash substitutes it
UNSAFE_VALUE = re.compile(r"['\"`\\;\x00-\x1f\x7f]|--|/\*|\*/|\{\{|\}\}")


def filter_parameters(spec, tbl):
    """Typed Redash query parameters for the page's filters that this data file carries: enum (multi-value,
    every value selected, like the page's "All") for a select, date-range for a date filter. Never text.
    Returns (parameters, {column: values left out})."""
    params, dropped = [], {}
    for f in spec.get("filters") or []:
        col = tables.find_column(tbl["columns"], f["column"])
        if col is None:
            continue
        cells = [r.get(col) for r in tbl["rows"] if r.get(col) not in (None, "")]
        title = f.get("label") or f["column"]
        if f.get("type") == "date":
            df = tables.day_first(cells)
            ds = sorted(d.isoformat() for d in (tables.to_date(v, df) for v in cells) if d)
            if ds:
                params.append({"name": f["column"], "title": title, "type": "date-range",
                               "value": {"start": ds[0], "end": ds[-1]}, "global": False, "locals": []})
            continue
        vals = sorted({str(v) for v in cells}, key=str.lower)
        safe = [v for v in vals if not UNSAFE_VALUE.search(v)]
        if len(safe) < len(vals):
            dropped[f["column"]] = len(vals) - len(safe)
        if safe:
            params.append({"name": f["column"], "title": title, "type": "enum", "enumOptions": "\n".join(safe),
                           "value": safe, "multiValuesOptions": {"prefix": "'", "suffix": "'", "separator": ","},
                           "global": False, "locals": []})
    return params, dropped


def edited_queries(root):
    """Query files under an existing export whose SQL no longer starts with the placeholder marker."""
    out = []
    qdir = os.path.join(root, "queries")
    for f in sorted(os.listdir(qdir)) if os.path.isdir(qdir) else []:
        try:
            with open(os.path.join(qdir, f), encoding="utf-8") as fh:
                q = json.load(fh)
        except (OSError, ValueError):
            out.append(f)
            continue
        if not str(q.get("query", "")).lstrip().startswith(MARKER):
            out.append(f)
    return out


def write_export(spec, page, out_dir, base, force=False):
    root = os.path.join(out_dir, "redash_export")
    if os.path.isdir(root):
        mine = edited_queries(root)
        if mine and not force:
            raise tables.InputError(f"redash_export/queries/{mine[0]} has SQL you edited ({len(mine)} file(s)); "
                                    "rebuilding would replace it. Move the folder aside, or pass --force")
        shutil.rmtree(root)
    os.makedirs(os.path.join(root, "queries"))
    os.makedirs(os.path.join(root, "visualizations"))
    taken_q, taken_v, queries, widgets, approx = set(), set(), {}, [], []
    dropped_all = {}

    def ensure_query(data):
        if data in queries:
            return queries[data]
        tbl = tables.read_table(os.path.normpath(os.path.join(base, data)))
        cols = tbl["columns"]
        key = slug(os.path.splitext(os.path.basename(data))[0], taken_q)
        queries[data] = key
        aggs = [f"{x.get('title')}: {x.get('agg') or 'sum'} of {x.get('value')}" for x in spec["widgets"]
                if x.get("type") == "counter" and x.get("data") == data]
        params, dropped = filter_parameters(spec, tbl)
        for k, v in dropped.items():
            dropped_all[k] = max(dropped_all.get(k, 0), v)
        q = {"name": f"{spec['title']}: {os.path.basename(data)}",
             "query": placeholder_sql(os.path.basename(data), data, cols,
                                      [f"Counter '{a}': return it as one row" for a in aggs],
                                      [f"{p['name']} ({p['type']})" for p in params]),
             "data_source_id": None, "schedule": None, "options": {"parameters": params},
             "description": f"Placeholder from revops-dashboards. Columns: {', '.join(cols)}.",
             "columns": cols}
        with open(os.path.join(root, "queries", key + ".json"), "w", encoding="utf-8") as fh:
            json.dump(q, fh, indent=2, ensure_ascii=False)
        return key

    for w, model in zip(spec["widgets"], page["widgets"]):
        pos = {k: model["pos"][k] for k in ("col", "row", "sizeX", "sizeY")}
        if w["type"] == "text":
            body = (f"## {w['title']}\n\n" if w.get("title") else "") + w.get("text", "")
            widgets.append({"visualization": None, "text": body, "width": 1,
                            "options": {"position": pos, "isHidden": False}})
            continue
        if w["type"] in HTML_ONLY:
            body = f"## {w['title']}\n\nHTML only: {HTML_ONLY[w['type']]}"
            if model.get("so_what"):
                body += f"\n\nOn the HTML page: {model['so_what']}"
            widgets.append({"visualization": None, "text": body, "width": 1,
                            "options": {"position": pos, "isHidden": False}})
            approx.append(f"{w['title']} ({w['type']}): HTML only. {HTML_ONLY[w['type']]}")
            continue
        data = w["data"]
        cols = tables.read_table(os.path.normpath(os.path.join(base, data)))["columns"]
        ensure_query(data)
        vtype, options = viz_for(w, cols)
        vkey = slug(w.get("id") or w["title"], taken_v)
        desc = w.get("so_what") or ""
        if w["type"] in APPROX:
            desc = (desc + " " if desc else "") + "Note: " + APPROX[w["type"]]
            approx.append(f"{w['title']} ({w['type']}): {APPROX[w['type']]}")
        v = {"query": queries[data], "name": w["title"], "description": desc, "type": vtype, "options": options}
        with open(os.path.join(root, "visualizations", vkey + ".json"), "w", encoding="utf-8") as fh:
            json.dump(v, fh, indent=2, ensure_ascii=False)
        widgets.append({"visualization": vkey, "text": "", "width": 1, "options": {"position": pos, "isHidden": False}})
    alerts_out = []
    by_id = {w.get("id"): w for w in spec["widgets"]}
    if page.get("alerts"):
        os.makedirs(os.path.join(root, "alerts"))
        taken_a = set()
        for a in page["alerts"]:
            key = slug(a["name"], taken_a)
            body = {"name": a["name"], "query": ensure_query(by_id[a["widget"]]["data"]),
                    "options": {"column": a["column"], "op": a["op"], "value": a["value"], "selector": a["selector"]},
                    "rearm": None, "offline_state": a["state"]}
            with open(os.path.join(root, "alerts", key + ".json"), "w", encoding="utf-8") as fh:
                json.dump(body, fh, indent=2, ensure_ascii=False)
            alerts_out.append(f"`alerts/{key}.json`: {a['name']} (on the HTML page: {a['state']})")
    dash = {"name": spec["title"], "tags": ["revops-dashboards"],
            "dashboard_filters_enabled": bool(spec.get("filters")), "is_draft": False, "widgets": widgets}
    with open(os.path.join(root, "dashboard.json"), "w", encoding="utf-8") as fh:
        json.dump(dash, fh, indent=2, ensure_ascii=False)
    shutil.copyfile(PUSH_SCRIPT, os.path.join(root, "push_to_redash.py"))
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(readme(spec, queries, approx, alerts_out, dropped_all))
    return {"dir": "redash_export", "queries": len(queries), "visualizations": sum(1 for x in widgets if x["visualization"]),
            "widgets": len(widgets), "alerts": len(alerts_out)}


def readme(spec, queries, approx, alerts_out=(), dropped=None):
    qlist = "\n".join(f"- `queries/{k}.json`: built from `{d}`" for d, k in queries.items())
    alist = ("\n\nAlerts (`alerts/`), created with POST /api/alerts after their query:\n\n"
             + "\n".join(f"- {a}" for a in alerts_out)) if alerts_out else ""
    plist = ("\n- " + "; ".join(f"{n} {c} value{'s' if n != 1 else ''} left out of its parameter's options: "
                                 "they hold quotes, semicolons, line breaks or comment marks, which could break the SQL "
                                 "once Redash substitutes them" for c, n in dropped.items())) if dropped else ""
    ap = "\n".join(f"- {a}" for a in approx) or "- None: every widget has a direct Redash equivalent."
    filt = ", ".join(f["column"] for f in spec.get("filters") or []) or "none"
    return f"""# Redash export: {spec['title']}

Written by the revops-dashboards skill. Nothing here has been sent anywhere.

## What's here

- `dashboard.json`: the dashboard name, tags and widgets, each with its position on Redash's 12-column grid.
- `queries/`: one query per data file. The SQL is a placeholder: a comment, the column list and a
  `SELECT` that returns no rows.
- `visualizations/`: one per chart, naming its query by file key.
- `push_to_redash.py`: creates the queries, visualizations, dashboard and widgets through the Redash API.

{qlist}{alist}

## Steps

1. Open each file in `queries/` and replace the SQL with a query against your warehouse that returns
   the listed columns, with the same names. Dashboard filters used on the HTML page: {filt}. In Redash,
   alias a filter column as `"name::filter"` to get the same control.
2. Find the id of the Redash data source the queries should run on (Settings > Data Sources; the id is in the URL).
3. Set `REDASH_URL` (for example `https://redash.example.com`) and `REDASH_API_KEY` (your user API key,
   from your Redash profile). Keep the key out of shell history and files.
4. Dry run, which only prints the calls it would make:
   `python3 push_to_redash.py --data-source-id 1`
5. Create everything: `python3 push_to_redash.py --data-source-id 1 --execute`. The script prints the
   new dashboard's URL. Run the queries in Redash once so the visualizations have results.

The script needs HTTPS (`--allow-http` for a local test server), sends the key only in the
`Authorization` header and only to `REDASH_URL`'s host, never follows a redirect and never prints the
key. It refuses queries that still hold the placeholder SQL unless `--allow-placeholders`. Re-running it
creates a second copy; delete the first in Redash. Redash creates queries as drafts: publish each one
from its page if others should find it in the query list. Rebuilding with `--redash` refuses to replace
SQL you edited here unless you pass `--force`.

## Where Redash differs from the HTML page

{ap}
- Number formats are numeral.js patterns; the pack's `x` multiple suffix is dropped.
- Each query carries typed parameters for the page's filters its columns include: a multi-value enum (every value
  selected, like "All") for a select filter and a date-range for a date filter; never free text.{plist}
- These payload shapes follow Redash's source (models and handlers); they have not been tested against a live Redash.
"""
