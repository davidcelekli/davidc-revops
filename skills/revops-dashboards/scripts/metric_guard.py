"""Hold a widget to the wiki definition of the metric it names.

A widget may say which metric it shows: `"metric": "net-revenue-retention"` (the wiki slug, ID, title or a
synonym). The definitions come from references/metric_specs.json, an extract the wiki build writes, so
this works without the wiki installed. Naming a metric opts the widget into three rules, all decided from
the metric's additivity:

- non_additive (rates, averages, multiples): never added. An explicit `agg: sum`, a stacked chart, or
  several rows that the chart would add into one bar or point are refused. The page adds rows again in the
  browser when a filter is cleared, so rows that differ only by a filter column count as several rows.
- balance (a level at a date, such as RPO): rows at one date add, dates never do. A tile, bar or bullet
  whose data carries a date filter column would add the levels of every date in the chosen range, so it is
  refused; a line or area over that date is fine.
- additive: no extra rule.

A widget without `metric` behaves exactly as before.
"""
import difflib
import json
import os
import re
from collections import Counter

SPECS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "metric_specs.json")
STACKED = ("stacked_column", "area", "waterfall")
CHARTS = ("line", "area", "column", "stacked_column", "grouped_bar", "hbar", "waterfall")
_cache = {}


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def load(path=SPECS_PATH):
    if path not in _cache:
        with open(path, encoding="utf-8") as fh:
            recs = json.load(fh)["metrics"]
        index = {}
        for r in recs:
            for name in [r["id"], r["slug"], r["title"]] + list(r.get("synonyms") or []):
                index.setdefault(_norm(name), r)
        _cache[path] = (recs, index)
    return _cache[path]


def resolve(name, path=SPECS_PATH):
    """(record, None) for a known metric; (None, error text with the closest names) otherwise."""
    if not isinstance(name, str) or not name.strip():
        return None, "metric must be a wiki metric slug, ID, title or synonym"
    recs, index = load(path)
    hit = index.get(_norm(name))
    if hit:
        return hit, None
    close = difflib.get_close_matches(_norm(name), list(index), n=3, cutoff=0.6)
    names = sorted({index[c]["slug"] for c in close})
    return None, (f"metric '{name}' is not in the wiki's metric list"
                  + (f" (closest: {', '.join(names)})" if names else f" ({len(recs)} metrics; see "
                                                                         "references/metric_specs.json)"))


def additive(how, rec):
    """For a widget that names a metric: may its values be added into an "Other" bar or series?"""
    return how in ("sum", "count") and rec["additivity"] != "non_additive"


def _col(tbl, name, find_column):
    return find_column(tbl["columns"], name) if isinstance(name, str) else None


def check(w, name, rec, tbl, find_column, date_filters):
    """Errors for a widget that names `rec`, read against its table. date_filters: the page's date filter columns."""
    t, agg, label = w.get("type"), w.get("agg"), f"'{rec['title']}'"
    errors = []
    if rec["additivity"] == "non_additive":
        what = f"{label} is a rate, average or multiple, so it can't be added up"
        if agg == "sum":
            errors.append(f"{name}: {what}; agg 'sum' would add it (use one row per bar, or mean with n)")
        if t in STACKED:
            errors.append(f"{name}: {what}; a {t} stacks values on top of each other (use line, column or "
                          f"grouped_bar)")
        if agg in (None, "sum") and tbl is not None:
            keys = {"counter": (), "bullet": ("category",)}.get(t, ("x", "series") if t in CHARTS else None)
            if keys is not None:
                cols = [_col(tbl, w.get(k), find_column) for k in keys if w.get(k)]
                groups = Counter(tuple(r.get(c) for c in cols) for r in tbl["rows"])
                many = sum(1 for n in groups.values() if n > 1)
                if many:
                    where = "the tile" if t == "counter" else f"{many} {'bar' if t != 'line' else 'point'}(s)"
                    errors.append(f"{name}: {what}, but {where} would add several rows of {w.get('data')} "
                                  f"(rows that differ only by a filter column are added when the filter is "
                                  f"cleared). Give one row per {'bar' if keys else 'tile'}, or set agg to mean "
                                  f"with n")
    elif rec["additivity"] == "balance" and tbl is not None and agg in (None, "sum"):
        x = _col(tbl, w.get("x"), find_column)
        for f in date_filters:
            c = find_column(tbl["columns"], f)
            if c is not None and c != x and t in ("counter", "bullet", "hbar", "column", "grouped_bar", "range"):
                errors.append(f"{name}: {label} is a balance (a level at a date), and the date filter '{f}' "
                              f"would add the levels of every date in the chosen range. Give the file one date, "
                              f"or chart it as a line over '{f}'")
    return errors
