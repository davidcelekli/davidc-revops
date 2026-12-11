#!/usr/bin/env python3
"""The revenue widget types. Each is computed here in Python, so the page only draws what the
numbers already say and the table view and no-JavaScript view show the same figures.

  pacing           cumulative period-to-date actual, the expected pace to period end (from past
                   periods' cumulative share by day, linear only when there is no history), a
                   projection from today along that pace, and labelled lines for the forecast tiers
                   and the target
  arr_bridge       starting ARR, new, expansion, contraction, churn, ending ARR per period; checks that
                   the bridge adds up and states NRR and GRR
  journey          one account's touchpoints on channel lanes over time, with milestone lines and
                   shaded stages; an in-card selector picks the account
  stage_durations  median days between milestones across accounts (a horizontal bar)
  kpi              one tile: value, target, gap, pace, a sparkline or bullet, period and source

Standard library only.
"""

import datetime as dt
import html
import os
import re
import statistics

import fmt
import tables
from tables import InputError

TYPES = ("pacing", "arr_bridge", "journey", "stage_durations", "kpi")
TYPE_KEYS = {
    "pacing": {"x", "y", "period", "current", "tiers", "tier_labels", "target", "target_label", "period_label", "x_label",
               "y_label"},
    "arr_bridge": {"period", "start", "new", "expansion", "contraction", "churn", "end", "tolerance"},
    "journey": {"account", "time", "channel", "direction", "subject", "person", "milestones", "accounts", "channels",
                "default_account", "deals"},
    "stage_durations": {"account", "time", "milestones", "accounts"},
    "kpi": {"value", "target", "agg", "x", "where", "spark", "explains", "period", "source", "target_source",
            "target_label", "elapsed", "period_label", "delta_good", "target_range", "value_labels", "missing", "detail",
            "neutral"},
}
REQUIRED = {"pacing": ("x", "y"), "arr_bridge": (), "journey": (), "stage_durations": (), "kpi": ("value",)}
# BI export visualization (None: HTML only), default size, minimum size: as build_dashboard.TYPE_SIZE
TYPE_SIZE = {"pacing": (None, 6, 8, 3, 6), "arr_bridge": ("CHART", 6, 8, 3, 6), "journey": (None, 12, 9, 6, 7),
             "stage_durations": (None, 6, 6, 3, 5), "kpi": (None, 2, 5, 2, 4)}

BRIDGE_COLS = ("start", "new", "expansion", "contraction", "churn", "end")
BRIDGE_STEPS = ("Starting ARR", "New", "Expansion", "Contraction", "Churn", "Ending ARR")
TIER_NAMES = {"commit": "Commit", "commit roll up": "Commit", "range low commit": "Commit",
              "base": "Base", "point estimate": "Base", "most likely": "Base", "point": "Base",
              "best case": "Best case", "best": "Best case", "range high best case": "Best case",
              "target": "Target", "quota": "Target"}

# Milestone names as CRMs write them (normalised: lowercase, runs of non-alphanumerics -> "_")
MILESTONE_ALIASES = {
    "first_touch": {"first_touch", "first_touch_date", "first_seen", "first_conversion_date",
                    "hs_analytics_first_timestamp", "first_activity_date"},
    "first_reply": {"first_reply", "first_reply_date", "first_response", "first_response_date", "replied",
                    "first_inbound", "first_inbound_date"},
    "mql": {"mql", "first_mql", "mql_date", "became_mql", "marketing_qualified_lead",
            "hs_lifecyclestage_marketingqualifiedlead_date", "became_a_marketing_qualified_lead_date",
            "marketing_qualified_lead_date", "mql_at"},
    "deal_created": {"deal_created", "deal_created_date", "opportunity_created", "opportunity_created_date",
                     "createddate", "created_date", "createdate", "hs_createdate", "deal_create_date",
                     "deal_opened", "deal_open", "deal_opened_date", "opportunity_opened"},
    "closed_won": {"closed_won", "closed_won_date", "won", "won_date", "hs_lifecyclestage_customer_date",
                   "became_a_customer_date", "customer_date"},
    "closed_lost": {"closed_lost", "closed_lost_date", "lost", "lost_date"},
    "expansion": {"expansion", "expansion_date", "expansion_won", "upsell", "upsell_date", "expansion_closed"},
    "renewal": {"renewal", "renewal_date", "renewed", "next_renewal_date", "contract_end_date", "renewal_closed"},
}
CLOSE_DATE = {"closedate", "close_date", "closed_date"}
IS_WON = {"iswon", "is_won", "won_flag"}
ACCOUNT_COLS = ("account_id", "accountid", "account", "company_id", "companyid", "hs_object_id", "id")
MILESTONE_LABEL = {"first_touch": "First touch", "first_reply": "First reply", "mql": "MQL", "deal_created": "Deal opened",
                   "closed_won": "Closed won", "closed_lost": "Closed lost", "expansion": "Expansion", "renewal": "Renewal"}
MILESTONE_ORDER = ("first_touch", "first_reply", "mql", "deal_created", "closed_won", "closed_lost", "expansion",
                   "renewal")
REPEATS = ("expansion", "renewal")   # every one is drawn; the others keep their first occurrence
PHASES = (("pre", "pre-MQL", "first_touch", "mql"), ("mql", "MQL to deal", "mql", "deal_created"),
          ("open", "open deal", "deal_created", "close"), ("customer", "customer", "closed_won", None))
DURATIONS = (("First touch to MQL", "first_touch", "mql"), ("MQL to deal created", "mql", "deal_created"),
             ("Deal created to close", "deal_created", "close"))


def norm(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s or "").strip().lower()).strip("_")


def fv(v, pattern):
    return fmt.format_value(v, pattern or "0,0[.]00")


def pct_text(v):
    return fmt.format_value(v, "0%")


def rate_text(v):
    return fmt.format_value(v, "0[.]0%")


def distinct(values, pattern):
    """The pattern, or the same with one or two more decimals, so that no two different values print alike."""
    cands = [pattern]
    for _ in range(2):
        p = cands[-1]
        m = re.search(r"0\.(0+)", p)
        cands.append(p.replace(m.group(0), m.group(0) + "0", 1) if m else re.sub(r"(0)(?=[a%]|$)", r"0.0", p, count=1))
    for p in cands:
        shown = {}
        if all(shown.setdefault(fv(v, p), v) == v for v in values):
            return p
    return cands[-1]


def _date(v):
    if v in (None, ""):
        return None
    s = str(v).strip()
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return tables.to_date(s)


def _read(base, rel, cache):
    if os.path.isabs(rel) or re.match(r"^[A-Za-z]:[\\/]", rel):
        raise InputError(f"'{rel}' must be a path relative to the spec file")
    path = os.path.normpath(os.path.join(base, rel))
    root = os.path.realpath(base)
    if os.path.commonpath([root, os.path.realpath(path)]) != root:
        raise InputError(f"'{rel}' must stay inside the spec's folder")
    if path not in cache:
        cache[path] = tables.read_table(path)
    return cache[path]


def _col(tbl, name, what, rel):
    c = tables.find_column(tbl["columns"], name)
    if c is None:
        raise InputError(f"column '{name}' ({what}) is not in {rel} (columns: {', '.join(tbl['columns'][:30])})")
    return c


def _first_col(tbl, names):
    for n in names:
        c = tables.find_column(tbl["columns"], n)
        if c is not None:
            return c
    return None


# ---------------------------------------------------------------- periods

def period_bounds(label, fy_start=1):
    """(start, end) dates for 'YYYY-Qn' (fiscal, named for the year it ends) or 'YYYY-MM'; else None."""
    s = str(label or "").strip()
    m = re.fullmatch(r"(?:FY)?(\d{4})-?Q([1-4])", s, re.I)
    if m:
        fy, q = int(m.group(1)), int(m.group(2))
        start_year = fy if fy_start == 1 else fy - 1
        m0 = fy_start - 1 + 3 * (q - 1)
        start = dt.date(start_year + m0 // 12, m0 % 12 + 1, 1)
        m1 = m0 + 3
        return start, dt.date(start_year + m1 // 12, m1 % 12 + 1, 1) - dt.timedelta(days=1)
    m = re.fullmatch(r"(\d{4})-(\d{2})", s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return dt.date(y, mo, 1), dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1)
    return None


def quarter_label(d, fy_start=1):
    k = (d.month - fy_start) % 12
    fy = d.year + (1 if fy_start != 1 and d.month >= fy_start else 0)
    return f"{fy}-Q{k // 3 + 1}"


def period_word(label):
    s = str(label or "")
    return "quarter" if re.search(r"Q[1-4]$", s) else "month" if re.fullmatch(r"\d{4}-\d{2}", s) else "period"


# ---------------------------------------------------------------- validation

def validate(w, name, base, cache, spec):
    """Errors for one widget of a revenue type (checks the files and columns it reads)."""
    t, errors = w["type"], []
    ids = {x.get("id") for x in spec.get("widgets") or [] if isinstance(x, dict)}
    ids |= {x.get("id") for x in spec.get("sections") or [] if isinstance(x, dict)}
    try:
        if t == "kpi":
            for k in ("value",):
                v = w.get(k)
                if isinstance(v, bool) or not isinstance(v, (int, float, str)):
                    errors.append(f"{name}: 'value' must be a number or a column of 'data'")
            if isinstance(w.get("value"), str) and not w.get("data"):
                errors.append(f"{name}: value '{w['value']}' names a column, so the tile needs 'data'")
            if w.get("explains") is not None and w["explains"] not in ids:
                errors.append(f"{name}: explains '{w['explains']}' is not the id of a widget on this page")
            if w.get("elapsed") is not None and (isinstance(w["elapsed"], bool) or not isinstance(w["elapsed"], (int, float))
                                                 or not 0 < w["elapsed"] <= 1):
                errors.append(f"{name}: elapsed is the share of the period gone, above 0 and at most 1")
            if w.get("where") is not None and not isinstance(w["where"], dict):
                errors.append(f"{name}: 'where' must be an object of column: value")
            tr = w.get("target_range")
            if tr is not None and not (isinstance(tr, list) and len(tr) == 2
                                       and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in tr)
                                       and tr[0] <= tr[1]):
                errors.append(f"{name}: target_range is [low, high], two numbers with low <= high")
            if tr is not None and w.get("target") is not None:
                errors.append(f"{name}: give either 'target' or 'target_range', not both")
            vl = w.get("value_labels")
            if vl is not None and not (isinstance(vl, dict) and all(isinstance(v, str) for v in vl.values())):
                errors.append(f"{name}: value_labels maps a value (as text, e.g. \"1\") to the word shown, e.g. \"Passed\"")
            if w.get("neutral") is not None and not isinstance(w["neutral"], bool):
                errors.append(f"{name}: 'neutral' is true or false (true: the gap is shown without good/bad colour)")
            for k in ("missing", "detail"):
                if w.get(k) is not None and not isinstance(w[k], str):
                    errors.append(f"{name}: '{k}' must be text")
            if w.get("data"):
                tbl = _read(base, w["data"], cache)
                if isinstance(w.get("value"), str):
                    _col(tbl, w["value"], "value", w["data"])
                for k in (w.get("where") or {}):
                    _col(tbl, k, "where", w["data"])
                if w.get("x"):
                    _col(tbl, w["x"], "x", w["data"])
            _target(w, base, cache, spec, check_only=True)
            return errors
        if not isinstance(w.get("data"), str) or not w.get("data"):
            return [f"{name}: needs 'data', a CSV or XLSX path relative to the spec"]
        tbl = _read(base, w["data"], cache)
        if t == "pacing":
            for k in ("x", "y"):
                _col(tbl, w[k], k, w["data"])
            if w.get("period"):
                _col(tbl, w["period"], "period", w["data"])
            if w.get("tiers") is not None:
                if not isinstance(w["tiers"], str):
                    errors.append(f"{name}: 'tiers' is a CSV path with period, tier and amount columns")
                else:
                    try:
                        tt = _read(base, w["tiers"], cache)
                    except InputError as e:
                        errors.append(f"{name}: tiers: {e}")
                    else:
                        for c in ("tier", "amount"):
                            _col(tt, c, "tiers", w["tiers"])
            tg = w.get("target")
            if tg is not None and (isinstance(tg, bool) or not isinstance(tg, (int, float, dict))):
                errors.append(f"{name}: target must be a number or {{data, where, column}} (or a 'target' row in the tiers file)")
            elif isinstance(tg, dict):
                _target(w, base, cache, spec, check_only=True)
        elif t == "arr_bridge":
            _col(tbl, w.get("period") or "period", "period", w["data"]) if w.get("period") else \
                _first_col(tbl, ("period", "quarter", "month")) or _col(tbl, "period", "period", w["data"])
            for k in BRIDGE_COLS:
                _col(tbl, w.get(k) or k, k, w["data"])
        elif t in ("journey", "stage_durations"):
            acct = w.get("account") or _first_col(tbl, ACCOUNT_COLS)
            if not acct:
                errors.append(f"{name}: no account column in {w['data']}; name it with 'account'")
            else:
                _col(tbl, acct, "account", w["data"])
            _col(tbl, w.get("time") or _first_col(tbl, ("timestamp", "date", "time", "activity_date")) or "timestamp",
                 "time", w["data"])
            if t == "journey":
                _col(tbl, w.get("channel") or "channel", "channel", w["data"])
            if not w.get("milestones") and not w.get("accounts"):
                errors.append(f"{name}: needs 'milestones' (account, milestone, date) or 'accounts' (milestone date columns)")
            for k in ("milestones", "accounts", "deals"):
                if w.get(k):
                    _read(base, w[k], cache)
            if w.get("channels") is not None and not (isinstance(w["channels"], list)
                                                      and all(isinstance(c, str) for c in w["channels"])):
                errors.append(f"{name}: 'channels' must be a list of channel names in lane order")
    except InputError as e:
        errors.append(f"{name}: {e}")
    return errors


# ---------------------------------------------------------------- pacing

def _tiers(base, rel, cache, period):
    tbl = _read(base, rel, cache)
    pc = _first_col(tbl, ("period", "quarter", "month"))
    tc, ac = _col(tbl, "tier", "tiers", rel), _col(tbl, "amount", "tiers", rel)
    out = {}
    for r in tbl["rows"]:
        if pc and str(r.get(pc)) != str(period):
            continue
        name = TIER_NAMES.get(norm(r.get(tc)).replace("_", " "))
        v = tables.to_num(r.get(ac))
        if name and v is not None:
            out[name] = v
    return out


def prepare_pacing(w, model, base, cache, spec):
    tbl = _read(base, w["data"], cache)
    xc, yc = _col(tbl, w["x"], "x", w["data"]), _col(tbl, w["y"], "y", w["data"])
    pcol = _col(tbl, w["period"], "period", w["data"]) if w.get("period") else None
    fy = int(spec.get("fiscal_year_start_month") or 1)
    by = {}
    for r in tbl["rows"]:
        d, v = _date(r.get(xc)), tables.to_num(r.get(yc))
        if d is None or v is None:
            continue
        p = str(r.get(pcol)) if pcol else quarter_label(d, fy)
        by.setdefault(p, {})
        by[p][d] = by[p].get(d, 0.0) + v
    if not by:
        raise InputError(f"{w['data']}: no rows with a date and an amount")
    bounds = {}
    for p in by:
        b = period_bounds(p, fy)
        if b is None:
            raise InputError(f"period '{p}' isn't a quarter (2026-Q4) or a month (2026-11); pacing needs period bounds")
        bounds[p] = b
    as_of = _date(spec.get("as_of")) or max(max(v) for v in by.values())
    cur = str(w.get("current") or next((p for p, (s, e) in bounds.items() if s <= as_of <= e), max(by)))
    if cur not in bounds:
        b = period_bounds(cur, fy)
        if b is None:
            raise InputError(f"current period '{cur}' isn't a quarter or a month")
        bounds[cur], by[cur] = b, {}
    start, end = bounds[cur]
    days = (end - start).days + 1
    now = min(days, max(1, (min(as_of, end) - start).days + 1))
    # history: every finished period before this one, as a cumulative share of its final total by day
    hist = []
    for p, (s, e) in sorted(bounds.items(), key=lambda kv: kv[1][0]):
        if e >= start or not by.get(p):
            continue
        total = sum(by[p].values())
        if total <= 0:
            continue
        n, run, cum = (e - s).days + 1, 0.0, []
        for k in range(n):
            run += by[p].get(s + dt.timedelta(days=k), 0.0)
            cum.append(run / total)
        hist.append(cum)
    if hist:
        share = [sum(c[min(d, len(c)) - 1] for c in hist) / len(hist) for d in range(1, days + 1)]
        share[-1] = 1.0
        word = period_word(cur)
        basis = f"average of {len(hist)} past {word}{'s' if len(hist) != 1 else ''}: cumulative share of the final total by day"
    else:
        share = [d / days for d in range(1, days + 1)]
        basis = "linear: no finished past period in the file to learn the shape from"
        model["notes"].append("Expected pace is linear (a straight line): the file has no finished past period to learn "
                              "its shape from.")
    refs = _tiers(base, w["tiers"], cache, cur) if w.get("tiers") else {}
    if w.get("target") is not None:
        tv, tsrc = _target(dict(w, data=None) if isinstance(w["target"], (int, float)) else w, base, cache, spec)
        if tv is not None:
            refs["Target"] = float(tv)
        model["opts"]["target_source"] = tsrc
    goal = refs.get("Target", refs.get("Base"))
    goal_name = "target" if "Target" in refs else "base" if "Base" in refs else None
    actual, run = {}, 0.0
    for k in range(now):
        run += by[cur].get(start + dt.timedelta(days=k), 0.0)
        actual[k + 1] = run
    a_now, s_now = actual[now], share[now - 1]
    proj_end = a_now / s_now if s_now > 0 else None
    rows = []
    for d in range(1, days + 1):
        rows.append({"day": d, "date": (start + dt.timedelta(days=d - 1)).isoformat(),
                     "actual": actual.get(d), "expected": goal * share[d - 1] if goal is not None else None,
                     "projected": (a_now * share[d - 1] / s_now) if (d >= now and s_now > 0) else None})
    pattern = w.get("format") or "$0,0"
    # tier_labels shows each tier in the user's own words, e.g. {"Commit": "Will close"}
    names = w.get("tier_labels") or {}
    ref_list = sorted(({"label": names.get(k, k), "value": v} for k, v in refs.items()), key=lambda r: r["value"])
    model["opts"].update({"day": now, "days": days, "period": cur, "share_now": s_now, "basis": basis,
                          "projected_end": proj_end, "actual_now": a_now, "goal": goal, "goal_name": goal_name,
                          "expected_now": goal * s_now if goal is not None else None,
                          "pace_pct": (a_now / (goal * s_now) * 100) if goal and s_now else None,
                          "refs": ref_list, "period_label": w.get("period_label") or period_word(cur),
                          "x_label": w.get("x_label") or f"Day of {cur}", "y_label": w.get("y_label") or "Cumulative"})
    if not model["so_what"]:
        if proj_end is None:
            model["so_what"] = f"{fv(a_now, pattern)} so far on day {now} of {days}; no pace to project from yet."
        else:
            p2 = distinct([round(proj_end, 2)] + [r["value"] for r in ref_list], pattern)
            parts = [f"{'above' if proj_end >= r['value'] else 'below'} {r['label'].lower()} {fv(r['value'], p2)}"
                     for r in ref_list]
            model["so_what"] = (f"On pace for {fv(proj_end, p2)}" + (": " + ", ".join(parts) if parts else "") + ".")
    model["data"] = {"cols": ["day", "date", "actual", "expected", "projected"],
                     "rows": [[r["day"], r["date"], _r(r["actual"]), _r(r["expected"]), _r(r["projected"])] for r in rows]}
    model["table"] = [{"key": "day", "label": "Day", "num": True, "format": "0"},
                      {"key": "date", "label": "Date"},
                      {"key": "actual", "label": "Actual to date", "num": True, "format": pattern},
                      {"key": "expected", "label": f"Expected ({goal_name})" if goal_name else "Expected", "num": True,
                       "format": pattern},
                      {"key": "projected", "label": "Projected", "num": True, "format": pattern}]
    return model


def _r(v):
    if v is None:
        return None
    return round(v, 4)


# ---------------------------------------------------------------- ARR bridge

def prepare_bridge(w, model, base, cache, spec):
    tbl = _read(base, w["data"], cache)
    pc = (_col(tbl, w["period"], "period", w["data"]) if w.get("period")
          else _first_col(tbl, ("period", "quarter", "month")))
    cols = {k: _col(tbl, w.get(k) or k, k, w["data"]) for k in BRIDGE_COLS}
    pattern = w.get("format") or "$0,0"
    tol = float(w.get("tolerance") if w.get("tolerance") is not None else 1.0)
    rows, metrics, periods, warnings = [], {}, [], []
    for r in tbl["rows"]:
        p = str(r.get(pc))
        v = {k: tables.to_num(r.get(c)) for k, c in cols.items()}
        if any(x is None for x in v.values()):
            missing = [k for k, x in v.items() if x is None]
            model["notes"].append(f"{p}: no {', '.join(missing)} figure, so the period is left out.")
            continue
        con, chu = abs(v["contraction"]), abs(v["churn"])
        calc = v["start"] + v["new"] + v["expansion"] - con - chu
        off = v["end"] - calc
        if abs(off) > tol:
            warnings.append(f"{p} doesn't reconcile by {fv(abs(off), pattern)}: start + new + expansion − contraction − "
                            f"churn is {fv(calc, pattern)}, the reported ending ARR is {fv(v['end'], pattern)}.")
        periods.append(p)
        for step, val, kind in zip(BRIDGE_STEPS, (v["start"], v["new"], v["expansion"], -con, -chu, v["end"]),
                                   ("total", "up", "up", "down", "down", "total")):
            rows.append([p, step, _num(val), kind])
        st = v["start"]
        metrics[p] = {"nrr": round((st + v["expansion"] - con - chu) / st * 100, 1) if st else None,
                      "grr": round((st - con - chu) / st * 100, 1) if st else None,
                      "start": v["start"], "end": v["end"], "off": off if abs(off) > tol else 0}
    if not periods:
        raise InputError(f"{w['data']}: no period has all six bridge figures")
    sel = periods[-1]
    mt = metrics[sel]
    line = (f"{sel}: NRR {rate_text(mt['nrr'])}, GRR {rate_text(mt['grr'])}; ARR went from "
            f"{fv(mt['start'], pattern)} to {fv(mt['end'], pattern)}.") if mt["nrr"] is not None else ""
    model["so_what"] = (model["so_what"] + " " + line).strip() if model["so_what"] else line
    model["warnings"] = warnings
    model["opts"].update({"periods": periods, "selected": sel, "metrics": metrics, "local": "period",
                          "totals": [BRIDGE_STEPS[0], BRIDGE_STEPS[-1]], "y_label": "ARR"})
    model["data"] = {"cols": ["period", "step", "value", "kind"], "rows": rows}
    model["table"] = [{"key": "period", "label": "Period"}, {"key": "step", "label": "Step"},
                      {"key": "value", "label": "Amount", "num": True, "format": pattern}]
    return model


def _num(v):
    return int(v) if float(v).is_integer() else round(v, 2)


# ---------------------------------------------------------------- journeys

def _milestones(w, base, cache, touch_first, first_reply=None):
    """{account: [(kind, date)]} from a long milestones file or milestone date columns on an accounts file."""
    out = {}

    def add(acct, kind, d):
        if acct and kind and d:
            out.setdefault(str(acct), []).append((kind, d))

    kind_of = {a: k for k, names in MILESTONE_ALIASES.items() for a in names}
    if w.get("milestones"):
        tbl = _read(base, w["milestones"], cache)
        ac = _first_col(tbl, (w.get("account"),) if w.get("account") else ACCOUNT_COLS)
        if ac is None:
            raise InputError(f"{w['milestones']}: no account column")
        mc = _col(tbl, "milestone", "milestones", w["milestones"])
        dc = _first_col(tbl, ("date", "timestamp", "milestone_date"))
        if dc is None:
            raise InputError(f"{w['milestones']}: no date column")
        for r in tbl["rows"]:
            add(r.get(ac), kind_of.get(norm(r.get(mc))), _date(r.get(dc)))
    if w.get("accounts"):
        tbl = _read(base, w["accounts"], cache)
        ac = _first_col(tbl, (w.get("account"),) if w.get("account") else ACCOUNT_COLS)
        if ac is None:
            raise InputError(f"{w['accounts']}: no account column")
        close_c = next((c for c in tbl["columns"] if norm(c) in CLOSE_DATE), None)
        won_c = next((c for c in tbl["columns"] if norm(c) in IS_WON), None)
        for r in tbl["rows"]:
            for c in tbl["columns"]:
                k = kind_of.get(norm(c))
                if k:
                    add(r.get(ac), k, _date(r.get(c)))
            if close_c and won_c and _date(r.get(close_c)) and str(r.get(won_c)).strip().lower() in (
                    "true", "false", "1", "0", "yes", "no"):
                won = str(r.get(won_c)).strip().lower() in ("true", "1", "yes")
                add(r.get(ac), "closed_won" if won else "closed_lost", _date(r.get(close_c)))
    for acct, first in touch_first.items():
        kinds = {k for k, _ in out.get(acct, [])}
        if "first_touch" not in kinds:
            out.setdefault(acct, []).append(("first_touch", first))
    for acct, reply in (first_reply or {}).items():   # derived from the touchpoints when no file states it
        if "first_reply" not in {k for k, _ in out.get(acct, [])}:
            out.setdefault(acct, []).append(("first_reply", reply))
    order = {k: i for i, k in enumerate(MILESTONE_ORDER)}
    clean = {}
    for acct, ms in out.items():
        seen, keep = set(), []
        for k, d in sorted(ms, key=lambda kd: (kd[1], order[kd[0]])):
            if k not in REPEATS and k in seen:
                continue  # first occurrence of each milestone; expansions and renewals can repeat
            seen.add(k)
            keep.append((k, d))
        clean[acct] = keep
    return clean


def _touches(w, base, cache):
    tbl = _read(base, w["data"], cache)
    ac = _col(tbl, w.get("account") or _first_col(tbl, ACCOUNT_COLS), "account", w["data"])
    tc = _col(tbl, w.get("time") or _first_col(tbl, ("timestamp", "date", "time", "activity_date")) or "timestamp",
              "time", w["data"])
    cols = {k: (tables.find_column(tbl["columns"], w.get(k) or k)) for k in ("channel", "direction", "subject", "person")}
    cols["deal"] = next((tables.find_column(tbl["columns"], k) for k in ((w.get("deal"),) if w.get("deal") else ())
                         + ("opportunity_id", "deal_id", "deal", "opportunity") if k and tables.find_column(tbl["columns"], k)), None)
    name_c = _first_col(tbl, ("account_name", "account", "company", "name")) if norm(ac) != "account" else None
    out, names = [], {}
    for r in tbl["rows"]:
        raw = str(r.get(tc) or "").strip()
        d = _date(raw)
        if d is None or not r.get(ac):
            continue
        direction = norm(r.get(cols["direction"])) if cols["direction"] else ""
        direction = ("inbound" if direction in ("in", "inbound", "incoming", "received")
                     else "outbound" if direction in ("out", "outbound", "outgoing", "sent") else "")
        out.append({"account": str(r.get(ac)), "t": raw[:16] if len(raw) >= 16 and raw[10:11] in "T " else d.isoformat(),
                    "date": d, "channel": (r.get(cols["channel"]) or "other") if cols["channel"] else "other",
                    "direction": direction, "subject": r.get(cols["subject"]) if cols["subject"] else "",
                    "person": r.get(cols["person"]) if cols["person"] else "",
                    "deal": r.get(cols["deal"]) if cols["deal"] else ""})
        if name_c and r.get(name_c):
            names[str(r.get(ac))] = r.get(name_c)
    if not out:
        raise InputError(f"{w['data']}: no touchpoints with an account and a date")
    return out, names


def _phase_of(d, ms):
    when = {}
    for k, dd in ms:
        when.setdefault(k, dd)
    close = when.get("closed_won") or when.get("closed_lost")
    if when.get("closed_won") and d >= when["closed_won"]:
        return "customer"
    if when.get("deal_created") and d >= when["deal_created"] and (close is None or d < close):
        return "open"
    if when.get("mql") and d >= when["mql"] and (when.get("deal_created") is None or d < when["deal_created"]):
        return "mql"
    if when.get("first_touch") and d >= when["first_touch"] and (when.get("mql") is None or d < when["mql"]) and (
            when.get("deal_created") is None or d < when["deal_created"]):
        return "pre"
    return None


def journey_summary(acct_ms, acct_touches, deal_of=None):
    """Days between the account's milestones and its touchpoints by phase. With deal_of ({(kind, date): deal ID}),
    a gap whose two ends are different deals names both, so it never reads as one deal's cycle."""
    when = {}
    for k, d in acct_ms:
        when.setdefault(k, d)
    close = when.get("closed_won") or when.get("closed_lost")
    close_k = "closed_won" if when.get("closed_won") else "closed_lost"
    deal_of = deal_of or {}
    gaps = []
    for label, a, b in (("from first touch to first reply", "first_touch", "first_reply"),
                        ("from first touch to MQL", "first_touch", "mql"), ("from MQL to deal", "mql", "deal_created"),
                        ("from deal to close", "deal_created", None), ("from won to first expansion", "closed_won", "expansion"),
                        ("from won to first renewal", "closed_won", "renewal")):
        end = close if b is None else when.get(b)
        if when.get(a) and end and end >= when[a]:
            d0, d1 = deal_of.get((a, when[a])), deal_of.get((b or close_k, end))
            gaps.append(((end - when[a]).days, label + (f" ({d0} to {d1})" if d0 and d1 and d0 != d1 else "")))
    counts = {p[0]: 0 for p in PHASES}
    for t in acct_touches:
        ph = _phase_of(t["date"], acct_ms)
        if ph:
            counts[ph] += 1
    parts = []
    for i, (n, label) in enumerate(gaps):
        parts.append(f"{n} days {label}" if i == 0 else f"{n} {label}")
    names = {p[0]: p[1] for p in PHASES}
    if not when.get("mql"):
        names["pre"] = "before the deal"
    phase_txt = ", ".join(f"{counts[p[0]]} {names[p[0]]}" for p in PHASES if counts[p[0]] or p[0] in ("pre",))
    outcome = ("won" if when.get("closed_won") else "lost" if when.get("closed_lost") else "still open"
               if when.get("deal_created") else "not yet a deal")
    text = (", ".join(parts) + ". " if parts else "No milestone pairs to time yet. ")
    return text + f"Touchpoints by phase: {phase_txt} ({outcome})."


def journey_title(name, acct_ms):
    """A finding-style card title for one account, used when the reader picks it in the card."""
    when = {}
    for k, d in acct_ms:
        when.setdefault(k, d)
    start = when.get("first_touch") or when.get("mql")
    won, lost = when.get("closed_won"), when.get("closed_lost")
    if start and (won or lost):
        return f"{name} took {((won or lost) - start).days} days from first touch to a {'won' if won else 'lost'} deal"
    if when.get("deal_created"):
        return f"{name}: a deal has been open since {when['deal_created'].isoformat()}"
    return f"{name}: not yet a deal"


DEAL_COLS = ("opportunity_id", "deal_id", "deal", "opportunity")
CLOSING = ("closed_won", "closed_lost", "expansion", "renewal")


def _milestone_deals(w, base, cache):
    """{(account, kind, date): deal ID} from a milestones file with an opportunity column (revops-deal-journeys
    writes one), else {}."""
    if not w.get("milestones"):
        return {}
    tbl = _read(base, w["milestones"], cache)
    oc = _first_col(tbl, DEAL_COLS)
    ac = _first_col(tbl, (w.get("account"),) if w.get("account") else ACCOUNT_COLS)
    dc = _first_col(tbl, ("date", "timestamp", "milestone_date"))
    mc = tables.find_column(tbl["columns"], "milestone")
    if not (oc and ac and dc and mc):
        return {}
    kind_of = {a: k for k, names in MILESTONE_ALIASES.items() for a in names}
    out = {}
    for r in tbl["rows"]:
        k, d = kind_of.get(norm(r.get(mc))), _date(r.get(dc))
        if k and d and str(r.get(oc) or "").strip():
            out.setdefault((str(r.get(ac)), k, d), str(r.get(oc)).strip())
    return out


def _deal_spans(w, base, cache):
    """{deal ID: (created, days created to close or None)} from a per-deal file (revops-deal-journeys'
    timeline_deals.csv), else {}."""
    if not w.get("deals"):
        return {}
    tbl = _read(base, w["deals"], cache)
    oc = _first_col(tbl, DEAL_COLS)
    cc = _first_col(tbl, ("created", "created_date", "opened"))
    if not (oc and cc):
        raise InputError(f"{w['deals']}: needs an opportunity_id and a created column")
    dc = tables.find_column(tbl["columns"], "days_created_to_close")
    out = {}
    for r in tbl["rows"]:
        created = _date(r.get(cc))
        if r.get(oc) and created:
            days = tables.to_num(r.get(dc)) if dc else None
            out[str(r.get(oc)).strip()] = (created, int(days) if days is not None else None)
    return out


def milestone_hovers(ms, deal_of, spans):
    """Each milestone as the journey card shows it, with the hover's 'since' text. When the gap from the previous
    milestone runs between two different deals, both are named, and the milestone's own deal gets a per-deal gap:
    its created-to-close days from the deal file for a close, else the days since an earlier milestone of the same
    deal, else the days since that deal opened."""
    out = []
    for i, (k, d) in enumerate(ms):
        rec = {"kind": k, "date": d.isoformat(), "label": MILESTONE_LABEL[k]}
        deal = deal_of.get((k, d))
        if deal:
            rec["deal"] = deal
        if i:
            pk, pd = ms[i - 1]
            prev, gap = deal_of.get((pk, pd)), (d - pd).days
            rec["since"] = f"{gap} days after {MILESTONE_LABEL[pk].lower()}"
            # the last earlier milestone that names a deal: one without a deal in between must not hide the span
            last = next(((jk, jd) for jk, jd in reversed(ms[:i]) if deal_of.get((jk, jd))), None)
            other = deal_of.get(last) if last else None
            if deal and other and deal != other:
                rec["since"] += (f" ({prev}), a different deal from this one ({deal})" if prev else
                                 f"; the milestone before it with a deal, {MILESTONE_LABEL[last[0]].lower()} ({other}), "
                                 f"is a different deal from this one ({deal})")
                same = next(((jk, jd) for jk, jd in reversed(ms[:i]) if deal_of.get((jk, jd)) == deal), None)
                created, days = spans.get(deal, (None, None))
                if k in CLOSING and days is not None:
                    rec["deal_gap"] = f"{deal} took {days} days from its opening ({created.isoformat()}) to its close"
                elif same:
                    rec["deal_gap"] = f"{(d - same[1]).days} days after {MILESTONE_LABEL[same[0]].lower()} of {deal}"
                elif created and created <= d:
                    rec["deal_gap"] = f"{(d - created).days} days after {deal} opened"
        out.append(rec)
    return out


def prepare_journey(w, model, base, cache, spec):
    touches, names = _touches(w, base, cache)
    first = {}
    for t in touches:
        first[t["account"]] = min(first.get(t["account"], t["date"]), t["date"])
    reply = {}
    for t in sorted(touches, key=lambda t: (t["t"], t["channel"])):   # a reply answers an outbound first touch
        a = t["account"]
        if a in reply:
            continue
        lead = reply.setdefault("_lead_" + a, t)
        if lead["direction"] != "outbound":
            reply[a] = None
        elif t["direction"] == "inbound":
            reply[a] = t["date"]
    reply = {a: d for a, d in reply.items() if not a.startswith("_lead_") and d}
    ms = _milestones(w, base, cache, first, reply)
    as_of = _date(spec.get("as_of"))
    if as_of:  # a date still to come (a scheduled renewal) would stretch the time axis; say it, don't draw it
        later = sum(1 for a in ms for _, d in ms[a] if d > as_of)
        ms = {a: [(k, d) for k, d in v if d <= as_of] for a, v in ms.items()}
        if later:
            model["notes"].append(f"Across all accounts, {later} milestone{'s' if later != 1 else ''} dated after the as-of date "
                                  f"({as_of.isoformat()}) {'are' if later != 1 else 'is'} not drawn.")
    seen = []
    for t in touches:
        if t["channel"] not in seen:
            seen.append(t["channel"])
    channels = list(w.get("channels") or []) + [c for c in seen if c not in (w.get("channels") or [])]
    accounts = sorted({t["account"] for t in touches})
    by_acct = {a: [t for t in touches if t["account"] == a] for a in accounts}

    def richness(a):
        kinds = {k for k, _ in ms.get(a, [])}
        return (-len(kinds & {"first_reply", "mql", "deal_created", "closed_won", "expansion", "renewal"}),
                -len(by_acct[a]), a)

    deal_at, spans = _milestone_deals(w, base, cache), _deal_spans(w, base, cache)
    deals_of = {a: {} for a in accounts}
    for (aa, k, d), o in deal_at.items():
        if aa in deals_of:
            deals_of[aa][(k, d)] = o
    sel = str(w.get("default_account") or min(accounts, key=richness))
    if sel not in by_acct:
        raise InputError(f"default_account '{sel}' has no touchpoints in {w['data']}")
    model["opts"].update({
        "channels": channels, "selected": sel, "local": "account",
        "accounts": [{"id": a, "name": names.get(a, a)} for a in accounts],
        "milestones": {a: milestone_hovers(ms.get(a, []), deals_of[a], spans) for a in accounts},
        "summaries": {a: journey_summary(ms.get(a, []), by_acct[a], deals_of[a]) for a in accounts},
        "titles": {a: journey_title(names.get(a, a), ms.get(a, [])) for a in accounts}})
    auto = model["opts"]["summaries"][sel]
    model["so_what"] = f"{names.get(sel, sel)}: {auto}" if not model["so_what"] else model["so_what"]
    model["data"] = {"cols": ["account", "t", "channel", "direction", "subject", "person", "deal", "phase"],
                     "rows": [[t["account"], t["t"], t["channel"], t["direction"], t["subject"], t["person"], t["deal"],
                               _phase_of(t["date"], ms.get(t["account"], []))] for t in touches]}
    model["table"] = [{"key": "t", "label": "When"}, {"key": "channel", "label": "Channel"},
                      {"key": "direction", "label": "Direction"}, {"key": "subject", "label": "Subject", "wide": True},
                      {"key": "person", "label": "Person"}]
    for c in channels:
        model["series"].append(c)
    return model


def prepare_durations(w, model, base, cache, spec):
    touches, _ = _touches(dict(w, channel=w.get("channel") or "channel"), base, cache)
    first = {}
    for t in touches:
        first[t["account"]] = min(first.get(t["account"], t["date"]), t["date"])
    ms = _milestones(w, base, cache, first)
    rows, counts = [], {}
    for label, a, b in DURATIONS:
        vals = []
        for acct, m in ms.items():
            when = {}
            for k, d in m:
                when.setdefault(k, d)  # the first of each (renewals repeat)
            end = (when.get("closed_won") or when.get("closed_lost")) if b == "close" else when.get(b)
            if when.get(a) and end and end >= when[a]:
                vals.append((end - when[a]).days)
        if vals:
            rows.append({"x": label, "series": "", "y": statistics.median(vals)})
            counts[label] = len(vals)
    if not rows:
        raise InputError("no account has two milestones to time")
    model["type"] = "hbar"
    model["opts"].update({"xOrder": [r["x"] for r in rows], "agg": "sum", "xType": "category",
                          "x_label": "Stage", "y_label": "Median days", "band": None, "diverging": False,
                          "highlight": None, "diverging_labels": None})
    model["format"] = w.get("format") or "0"
    model["data"] = {"cols": ["x", "series", "y"], "rows": [[r["x"], r["series"], r["y"]] for r in rows]}
    model["table"] = [{"key": "x", "label": "Stage"}, {"key": "y", "label": "Median days", "num": True, "format": "0"}]
    longest = max(rows, key=lambda r: r["y"])
    if not model["so_what"]:
        model["so_what"] = (f"{longest['x']} is the longest stage at a median {fmt.format_value(longest['y'], '0')} days "
                            f"(across {counts[longest['x']]} accounts).")
    model["notes"].append("Medians across accounts that reached both milestones: "
                          + "; ".join(f"{k[0].lower() + k[1:] if not k.startswith('MQL') else k}: {v} accounts" for k, v in counts.items()) + ".")
    return model


# ---------------------------------------------------------------- KPI tiles

def _agg(vals, how):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return {"sum": sum, "mean": lambda v: sum(v) / len(v), "min": min, "max": max, "count": len,
            "first": lambda v: v[0], "last": lambda v: v[-1]}[how or "sum"](vals)


def _where(rows, where):
    return [r for r in rows if all(str(r.get(k)) == str(v) for k, v in (where or {}).items())]


def _target(w, base, cache, spec, check_only=False):
    """(target, source) for a KPI: a number, a column of the tile's data, 'targets.<name>' from the spec, or
    {data, where, column, source_column}."""
    tg = w.get("target")
    if tg is None:
        return None, None
    if isinstance(tg, bool):
        raise InputError("target must be a number, a column, 'targets.<name>' or {data, where, column}")
    if isinstance(tg, (int, float)):
        return float(tg), w.get("target_source")
    if isinstance(tg, str) and tg.startswith("targets."):
        block = (spec.get("targets") or {}).get(tg[8:])
        if block is None:
            raise InputError(f"target '{tg}' is not in the spec's targets block")
        if isinstance(block, dict):
            return tables.to_num(block.get("value")), w.get("target_source") or block.get("source")
        return tables.to_num(block), w.get("target_source")
    if isinstance(tg, str):
        if not w.get("data"):
            raise InputError(f"target '{tg}' names a column, so the tile needs 'data'")
        tbl = _read(base, w["data"], cache)
        c = _col(tbl, tg, "target", w["data"])
        if check_only:
            return None, None
        rows = _where(tbl["rows"], w.get("where"))
        return _agg([tables.to_num(r.get(c)) for r in rows], w.get("agg") or "sum"), w.get("target_source")
    if isinstance(tg, dict):
        bad = set(tg) - {"data", "where", "column", "source_column"}
        if bad or not isinstance(tg.get("data"), str) or not isinstance(tg.get("column"), str):
            raise InputError("a target object is {data, where, column, source_column}")
        tbl = _read(base, tg["data"], cache)
        c = _col(tbl, tg["column"], "target", tg["data"])
        for k in (tg.get("where") or {}):
            _col(tbl, k, "target where", tg["data"])
        sc = _col(tbl, tg["source_column"], "target source", tg["data"]) if tg.get("source_column") else None
        if check_only:
            return None, None
        rows = _where(tbl["rows"], tg.get("where"))
        vals = [tables.to_num(r.get(c)) for r in rows]
        src = rows[-1].get(sc) if sc and rows else None
        return _agg(vals, "last"), w.get("target_source") or src
    raise InputError("target must be a number, a column, 'targets.<name>' or {data, where, column}")


def prepare_kpi(w, model, base, cache, spec):
    pattern = w.get("format") or "0,0[.]00"
    spark = None
    if w.get("data"):
        tbl = _read(base, w["data"], cache)
        rows = _where(tbl["rows"], w.get("where"))
        if w.get("x"):
            xc = _col(tbl, w["x"], "x", w["data"])
            rows = sorted(rows, key=lambda r: str(r.get(xc)))
        if isinstance(w["value"], str):
            vc = _col(tbl, w["value"], "value", w["data"])
            vals = [tables.to_num(r.get(vc)) for r in rows]
            value = _agg(vals, w.get("agg") or "sum")
            if w.get("spark") and w.get("x"):
                spark = [v for v in vals if v is not None]
        else:
            value = float(w["value"])
    else:
        value = float(w["value"])
    target, source = _target(w, base, cache, spec)
    rng = w.get("target_range")
    good_up = w.get("delta_good", "up") != "down"
    word = w.get("period_label") or period_word(w.get("period"))
    pace = None
    status = None
    if rng:
        # a range: inside is on target; outside, the gap is the distance to the nearer edge
        source = w.get("target_source")
        lo, hi = float(rng[0]), float(rng[1])
        gap = None if value is None else (value - hi if value > hi else value - lo if value < lo else 0)
        gap_pct = None
        if gap is not None:
            status = "on" if gap == 0 else "below"
    else:
        gap = (value - target) if (value is not None and target is not None) else None
        gap_pct = (gap / abs(target) * 100) if (gap is not None and target) else None
        if gap is not None:
            status = "on" if abs(gap) < 1e-9 else ("ahead" if (gap > 0) == good_up else "below")
    if w.get("elapsed") is not None and target and value is not None:
        share = value / target
        pace = f"{pct_text(w['elapsed'] * 100)} of {word} gone, {pct_text(share * 100)} of target"
        status = "ahead" if share >= w["elapsed"] else "behind"
    model["opts"].update({"value": value, "target": target, "gap": gap, "gap_pct": gap_pct, "pace_text": pace,
                          "status": status, "elapsed": w.get("elapsed"), "spark": spark,
                          "target_source": source, "period": w.get("period"), "source": w.get("source"),
                          "explains": w.get("explains"), "target_label": w.get("target_label") or "Target",
                          "delta_good": w.get("delta_good", "up"), "target_range": rng,
                          "value_labels": w.get("value_labels"), "missing": w.get("missing"), "detail": w.get("detail"),
                          "neutral": bool(w.get("neutral"))})
    model["data"] = {"cols": ["value", "target"], "rows": [[_clean(value), _clean(target)]]}
    model["table"] = [{"key": "value", "label": "Value", "num": True, "format": pattern},
                      {"key": "target", "label": model["opts"]["target_label"], "num": True, "format": pattern}]
    return model


def _clean(v):
    if v is None:
        return None
    return int(v) if float(v).is_integer() else round(v, 6)


PREPARE = {"pacing": prepare_pacing, "arr_bridge": prepare_bridge, "journey": prepare_journey,
           "stage_durations": prepare_durations, "kpi": prepare_kpi}


def prepare(w, model, base, cache, spec):
    return PREPARE[w["type"]](w, model, base, cache, spec)


# ---------------------------------------------------------------- HTML pieces (no JavaScript needed to read them)

def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def kpi_html(m):
    o, pattern = m["opts"], m["format"] or "0,0[.]00"
    labels = o.get("value_labels") or {}

    def show(v):
        if v is None:
            return "Not assessed"
        key = fmt.format_value(v, "0[.]00")
        return labels.get(key, fv(v, pattern))

    h = ['<div class="kpi">', f'<p class="kpi-value{" na" if o["value"] is None else ""}">{esc(show(o["value"]))}</p>']
    if o["value"] is None:
        h.append(f'<p class="kpi-target">{esc(o.get("missing") or "No value in the data")}</p>')
    src = ""
    if o.get("target_source"):  # the tile shows the evidence tag; the full source is in the hover title
        ts = str(o["target_source"])
        mt = re.match(r"\s*(\[[^\]]+\])\s*(.*)", ts)
        tag, rest = (mt.group(1), mt.group(2)) if mt else ("[source]", ts)
        src = f' <span class="tag" title="{esc(rest or tag)}">{esc(tag)}</span>'
        if rest:
            src += f'<span class="sr"> {esc(rest)}</span>'
    rng = o.get("target_range")
    if o["target"] is None and not rng:
        h.append('<p class="kpi-target">No target set</p>')
    else:
        tgt = (f"{fv(rng[0], pattern)}–{fv(rng[1], pattern)}" if rng else show(o["target"]))
        sep = ": " if labels else " "
        h.append(f'<p class="kpi-target">{esc(o["target_label"])}{sep}{esc(tgt)}{src}</p>')
        if o["gap"] is not None and not labels:
            rate = pattern.rstrip().endswith("%")
            word = "vs " + o["target_label"].lower()
            if rng and o["gap"] == 0:
                text = "inside the range"
            elif rate:  # a gap between two rates is in points, never a percent of a percent
                text = fmt.format_value(o["gap"], "+0.0") + " pts " + ("outside the range" if rng else word)
            else:
                sign = fv(o["gap"], pattern if pattern.startswith(("+", "(")) else "+" + pattern)
                rel = f" ({fmt.format_value(o['gap_pct'], '+0%')})" if o.get("gap_pct") is not None else ""
                text = sign + rel + " " + ("outside the range" if rng else word)
            # a period still running is judged on pace (the line below), so its gap stays neutral
            running = (o.get("elapsed") is not None and o["elapsed"] < 1) or o.get("neutral")
            cls = "flat" if running else {"ahead": "good", "on": "flat", "below": "bad"}.get(o["status"], "flat")
            h.append(f'<p class="kpi-gap {cls}">{esc(text)}</p>')
        elif labels and o["value"] is not None and o["target"] is not None:
            ok = abs(o["value"] - o["target"]) < 1e-9
            h.append(f'<p class="kpi-gap {"good" if ok else "bad"}">{"Meets the target" if ok else "Misses the target"}</p>')
    if o.get("pace_text"):
        h.append(f'<p class="kpi-pace">{esc(o["pace_text"])}</p>')
    if o.get("detail"):
        h.append(f'<p class="kpi-pace">{esc(o["detail"])}</p>')
    h.append('<div class="kpi-spark" aria-hidden="true"></div>')
    foot = " · ".join(x for x in (o.get("period"), ("Source: " + o["source"]) if o.get("source") else None) if x)
    if foot:
        h.append(f'<p class="kpi-foot">{esc(foot)}</p>')
    if o.get("explains"):
        h.append(f'<a class="kpi-link" href="#{esc(o["explains"])}">See the chart behind this ↓</a>')
    h.append("</div>")
    return "".join(h)


def local_select_html(m):
    o = m["opts"]
    if o.get("local") == "period":
        opts = [(p, p) for p in o["periods"]]
        label = "Period"
    elif o.get("local") == "account":
        opts = [(a["id"], a["name"] if a["name"] == a["id"] else f"{a['name']} ({a['id']})") for a in o["accounts"]]
        label = "Account"
    else:
        return ""
    sid = f"{m['id']}-sel"
    h = [f'<div class="local" hidden><label for="{esc(sid)}">{label}</label><select id="{esc(sid)}">']
    for v, text in opts:
        h.append(f'<option value="{esc(v)}"{" selected" if v == o["selected"] else ""}>{esc(text)}</option>')
    h.append("</select></div>")
    return "".join(h)


def warnings_html(m):
    return "".join(f'<p class="warn" role="note">{esc(x)}</p>' for x in m.get("warnings") or [])
