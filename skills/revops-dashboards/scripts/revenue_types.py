#!/usr/bin/env python3
"""The revenue widget types. Each is computed here in Python, so the page only draws what the
numbers already say and the table view and no-JavaScript view show the same figures.

  pacing           cumulative period-to-date actual, the expected pace to period end (from past
                   periods' cumulative share by day, linear only when there is no history), a
                   projection from today along that pace, and labelled lines for the forecast tiers
                   and the target
  arr_bridge       starting ARR, new, expansion, contraction, churn, ending ARR per period; checks that
                   the bridge adds up and states NRR and GRR with their window (trailing 12 months by
                   default, or one period, or a cohort retention file)
  journey          one account's touchpoints on channel lanes over time, with milestone lines and
                   shaded stages; an in-card selector picks the account
  stage_durations  median days between milestones across accounts (a horizontal bar)
  kpi              one tile: value, target, gap, pace, a sparkline or bullet, period, window and source
  board_metrics    net new ARR, SaaS quick ratio, magic number, CAC payback, burn multiple and Rule of 40
                   from the ARR bridge plus an optional finance CSV, each with the formula variant and window
                   it uses (drawn as a table); with cash, headcount, customer counts, LTV or CAC in the finance
                   file, also runway, ARR per employee, logo churn rate, LTV and LTV:CAC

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

TYPES = ("pacing", "arr_bridge", "journey", "stage_durations", "kpi", "board_metrics")
TYPE_KEYS = {
    "pacing": {"x", "y", "period", "current", "tiers", "tier_labels", "target", "target_label", "period_label", "x_label",
               "y_label"},
    "arr_bridge": {"period", "start", "new", "expansion", "contraction", "churn", "end", "tolerance", "window",
                   "retention"},
    "journey": {"account", "time", "channel", "direction", "subject", "person", "milestones", "accounts", "channels",
                "default_account", "deals"},
    "stage_durations": {"account", "time", "milestones", "accounts"},
    "kpi": {"value", "target", "agg", "x", "where", "spark", "explains", "period", "source", "target_source",
            "target_label", "elapsed", "period_label", "delta_good", "target_range", "value_labels", "missing", "detail",
            "neutral", "window", "definition", "target_window", "no_target"},
    "board_metrics": {"period", "finance", "selected"},
}
REQUIRED = {"pacing": ("x", "y"), "arr_bridge": (), "journey": (), "stage_durations": (), "kpi": ("value",),
            "board_metrics": ()}
# BI export visualization (None: HTML only), default size, minimum size: as build_dashboard.TYPE_SIZE
TYPE_SIZE = {"pacing": (None, 6, 8, 3, 6), "arr_bridge": ("CHART", 6, 8, 3, 6), "journey": (None, 12, 9, 6, 7),
             "stage_durations": (None, 6, 6, 3, 5), "kpi": (None, 2, 5, 2, 4), "board_metrics": (None, 12, 6, 6, 4)}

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


def _read(base, rel, cache, plain=False):
    if os.path.isabs(rel) or re.match(r"^[A-Za-z]:[\\/]", rel):
        raise InputError(f"'{rel}' must be a path relative to the spec file")
    path = os.path.normpath(os.path.join(base, rel))
    root = os.path.realpath(base)
    if os.path.commonpath([root, os.path.realpath(path)]) != root:
        raise InputError(f"'{rel}' must stay inside the spec's folder")
    if path not in cache:
        cache[path] = tables.read_table(path)
    if plain:
        return cache[path]
    if ("dates", path) not in cache:
        cache[("dates", path)] = _one_order(cache[path], os.path.basename(rel))
    return cache[("dates", path)]


def _one_order(tbl, name):
    """The table with its numeric dates (25/03/2026) as ISO, in one day/month order for the file. A date that can't be
    read is left out; when the order can't be decided for more than 5% of the rows, the chart is refused."""
    cols = tables.dates_rule.date_columns(tbl["rows"])
    if not cols:
        return tbl
    rows = []
    copies = [dict(r) for r in tbl["rows"]]
    check = tables.dates_rule.check(copies, cols, name, tables.DATE_ORDER, others=tables.OTHER_FILES)
    if check["withhold"]:
        raise InputError(f"not assessed: {check['note']}")
    tables.dates_rule.settle(copies, check)
    for r in copies:
        for c in cols:
            if tables.dates_rule.NUMERIC.match(str(r.get(c) or "").strip()):
                d = tables.dates_rule.reading(r[c], check["order"])
                r[c] = d.isoformat() if d else ""
        rows.append(r)
    return {**tbl, "rows": rows, "date_note": tables.plain_dates(check["note"])}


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


def same_period(a, b):
    """FY2027-Q1 and 2027-Q1 name the same quarter: the FY only says the year doesn't start in January."""
    a, b = (re.sub(r"^FY(?=\d{4}-?Q)", "", str(x if x is not None else "").strip(), flags=re.I) for x in (a, b))
    return a == b


def quarter_label(d, fy_start=1):
    """2026-Q1 for calendar quarters, FY2027-Q1 when the fiscal year starts in another month (as in the other skills)."""
    k = (d.month - fy_start) % 12
    fy = d.year + (1 if fy_start != 1 and d.month >= fy_start else 0)
    return f"{'' if fy_start == 1 else 'FY'}{fy}-Q{k // 3 + 1}"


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
            for k in ("window", "definition", "target_window"):
                if w.get(k) is not None and not isinstance(w[k], str):
                    errors.append(f"{name}: '{k}' must be text")
            if not errors:
                errors += window_errors(w, name, base, cache, spec)
            return errors
        if not isinstance(w.get("data"), str) or not w.get("data"):
            return [f"{name}: needs 'data', a CSV or XLSX path relative to the spec"]
        tbl = _read(base, w["data"], cache)
        if t == "board_metrics":
            for k in BRIDGE_COLS:
                _col(tbl, k, k, w["data"])
            if w.get("finance") is not None:
                if not isinstance(w["finance"], str):
                    errors.append(f"{name}: 'finance' is a CSV path with period, sm_expense, net_burn, "
                                  "gross_margin_pct, revenue and free_cash_flow columns, and optionally cash, "
                                  "headcount, customers_start, customers_churned, ltv, cac and churn_basis (any may "
                                  "be missing)")
                else:
                    _read(base, w["finance"], cache)
            return errors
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
            if w.get("window") is not None and w["window"] not in WINDOWS:
                errors.append(f"{name}: window is one of {', '.join(sorted(WINDOWS))} (NRR and GRR are trailing "
                              "12 months by default)")
            if w.get("retention") is not None:
                if not isinstance(w["retention"], str):
                    errors.append(f"{name}: 'retention' is a CSV path with period, nrr_pct and grr_pct columns")
                else:
                    rt_ = _read(base, w["retention"], cache)
                    for c in ("nrr_pct", "grr_pct"):
                        _col(rt_, c, "retention", w["retention"])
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
        if pc and not same_period(r.get(pc), period):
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
    cur = next((p for p in bounds if same_period(p, cur)), cur)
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

# NRR and GRR windows. The wiki's cohort NRR and GRR are trailing 12 months (net-revenue-retention.md,
# gross-revenue-retention.md: SaaS Capital 2025, Datadog 10-K 2025); one period alone is allowed but labelled.
WINDOWS = {"trailing_12_months": "trailing", "trailing_4": "trailing", "period": "period"}
PER_YEAR = {"quarter": 4, "month": 12}


def _retention_file(w, base, cache):
    """{period: (nrr, grr, window text)} from a cohort retention CSV (the figures replace the bridge estimate)."""
    rel = w["retention"]
    tbl = _read(base, rel, cache)
    pc = _first_col(tbl, ("period", "quarter", "month"))
    nc, gc = _col(tbl, "nrr_pct", "retention", rel), _col(tbl, "grr_pct", "retention", rel)
    wc = _first_col(tbl, ("window",))
    out = {}
    for r in tbl["rows"]:
        out[str(r.get(pc))] = (tables.to_num(r.get(nc)), tables.to_num(r.get(gc)),
                               str(r.get(wc) or "").strip() if wc else "")
    # GRR can't pass 100%, so a grr_pct column that never exceeds 1 almost surely holds fractions (0.901 = 90.1%).
    # Warned, not converted: the column is named _pct and other widgets read the same file as it is.
    grr = [v[1] for v in out.values() if v[1] is not None]
    if grr and all(0 < g <= FRACTION_MAX for g in grr):
        out[None] = (f"{rel}: grr_pct never passes 1, so nrr_pct and grr_pct look like fractions (0.9 for 90%); "
                     "give them as percents (90), or every figure from this file reads 100 times too small.")
    return out


def _bridge_retention(periods, vals, i, mode, as_of, fy_start=1):
    """(nrr, grr, window text, why None) for period i from bridge totals."""
    p = periods[i]
    st = vals[i]["start"]
    if mode == "period":
        if not st:
            return None, None, f"{p} only", "no starting ARR"
        v = vals[i]
        return (round((st + v["expansion"] - v["contraction"] - v["churn"]) / st * 100, 1),
                round((st - v["contraction"] - v["churn"]) / st * 100, 1), f"{p} only, not annualised", None)
    word = period_word(p)
    n = PER_YEAR.get(word)
    if n is None:
        return None, None, "", "the period length is unknown, so a 12-month window can't be built (set window: period)"
    if i + 1 < n:
        return None, None, "", f"needs {n} {word}s of history for a trailing 12-month figure (has {i + 1})"
    first = periods[i - n + 1]
    st = vals[i - n + 1]["start"]
    if not st:
        return None, None, "", f"no starting ARR in {first}"
    exp, con, chu = (sum(vals[j][k] for j in range(i - n + 1, i + 1)) for k in ("expansion", "contraction", "churn"))
    b = period_bounds(p, fy_start)
    if as_of and b and b[0] <= as_of < b[1]:
        window = f"trailing {n} {word}s ({first} to {p}, {p} to {as_of.isoformat()} only)"
    else:
        window = f"trailing 12 months ({first} to {p})"
    return round((st + exp - con - chu) / st * 100, 1), round((st - con - chu) / st * 100, 1), window, None


def prepare_bridge(w, model, base, cache, spec):
    tbl = _read(base, w["data"], cache)
    pc = (_col(tbl, w["period"], "period", w["data"]) if w.get("period")
          else _first_col(tbl, ("period", "quarter", "month")))
    cols = {k: _col(tbl, w.get(k) or k, k, w["data"]) for k in BRIDGE_COLS}
    pattern = w.get("format") or "$0,0"
    tol = float(w.get("tolerance") if w.get("tolerance") is not None else 1.0)
    mode = WINDOWS.get(w.get("window") or "trailing_12_months", "trailing")
    as_of = _date(spec.get("as_of"))
    fy_start = int(spec.get("fiscal_year_start_month") or 1)
    rows, metrics, periods, warnings, vals = [], {}, [], [], []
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
        vals.append(dict(v, contraction=con, churn=chu))
        for step, val, kind in zip(BRIDGE_STEPS, (v["start"], v["new"], v["expansion"], -con, -chu, v["end"]),
                                   ("total", "up", "up", "down", "down", "total")):
            rows.append([p, step, _num(val), kind])
        metrics[p] = {"start": v["start"], "end": v["end"], "off": off if abs(off) > tol else 0}
    if not periods:
        raise InputError(f"{w['data']}: no period has all six bridge figures")
    cohort = _retention_file(w, base, cache) if w.get("retention") else None
    if cohort and cohort.get(None):
        warnings.append(cohort.pop(None))
    for i, p in enumerate(periods):
        mt = metrics[p]
        if cohort is not None:
            nrr, grr, wtxt = cohort.get(p, (None, None, ""))
            window = f"{wtxt or 'window not stated'}, from {w['retention']}"
            why = None if nrr is not None else f"no figure in {w['retention']}"
        else:
            nrr, grr, window, why = _bridge_retention(periods, vals, i, mode, as_of, fy_start=fy_start)
        lead = f"{p}: " + (f"NRR {rate_text(nrr)}, GRR {rate_text(grr)} ({window})" if nrr is not None
                           else f"NRR and GRR not shown: {why}")
        mt.update({"nrr": nrr, "grr": grr, "window": window,
                   "text": f"{lead}; ARR went from {fv(mt['start'], pattern)} to {fv(mt['end'], pattern)}."})
    if cohort is None and mode == "trailing":
        model["notes"].append("NRR and GRR here come from bridge totals: movements of customers who joined inside the "
                              "window count too, and GRR is netted on totals rather than capped per customer. Give "
                              "'retention' (a cohort file) for the exact figures.")
    sel = periods[-1]
    line = metrics[sel]["text"]
    model["so_what"] = (model["so_what"] + " " + line).strip() if model["so_what"] else line
    model["warnings"] = warnings
    model["opts"].update({"periods": periods, "selected": sel, "metrics": metrics, "local": "period",
                          "totals": [BRIDGE_STEPS[0], BRIDGE_STEPS[-1]], "y_label": "ARR"})
    model["data"] = {"cols": ["period", "step", "value", "kind"], "rows": rows}
    model["table"] = [{"key": "period", "label": "Period"}, {"key": "step", "label": "Step"},
                      {"key": "value", "label": "Amount", "num": True, "format": pattern}]
    return model


# ---------------------------------------------------------------- board metrics
# Formulas and variants copied from the RevOps wiki's metric pages (see references/sources.md). Each row says
# which variant it uses, because the sources disagree on the revenue term and the window.
FINANCE_COLS = {"sm": ("sm_expense", "sales_marketing", "s_m", "sm", "sales_and_marketing"),
                "burn": ("net_burn", "burn"), "gm": ("gross_margin_pct", "gross_margin", "gm_pct"),
                "revenue": ("revenue", "total_revenue"), "fcf": ("free_cash_flow", "fcf"),
                # board metrics from the wiki's reporting-dashboards page: shown only when one of these is present
                "cash": ("cash", "cash_balance", "ending_cash", "cash_end"),
                "headcount": ("headcount", "employees", "fte", "ftes", "employee_count"),
                "cust_start": ("customers_start", "logos_start", "customers_at_start", "start_customers"),
                "cust_churned": ("customers_churned", "churned_customers", "logos_churned", "churned_logos"),
                "ltv": ("ltv", "customer_lifetime_value", "lifetime_value"), "cac": ("cac", "customer_acquisition_cost")}
EXTRA_INPUTS = ("cash", "headcount", "cust_start", "cust_churned", "ltv", "cac")
# The last day a finance row's figures cover. Only this makes a period "still running": as_of alone does not, since a
# finance file closed for the quarter is often read before the quarter ends (the sample: a full 2026-Q4 seen on
# 2026-11-30).
THROUGH_COLS = ("through_date", "data_through", "through", "period_through", "to_date")
# Units rule [pack default]: a gross margin at or below this is a fraction (0.74 = 74%); above it, a percent.
FRACTION_MAX = 1.0
BASIS_COLS = ("churn_basis", "ltv_basis", "basis")
BOARD_FORMULAS = {
    "Net new ARR": ("new + expansion − contraction − churn = ending − starting ARR", "the period"),
    "SaaS quick ratio": ("(new + expansion) ÷ (contraction + churn)", "the period"),
    "Magic number": ("net new ARR ÷ S&M expense of the prior period (ARR version; S&M lagged one period)",
                     "the period, S&M from the one before"),
    # the label names the revenue term: revops-marketing-performance's CAC payback is on new-customer ARR
    "CAC payback (net new ARR)": ("prior-period S&M ÷ (net new ARR × gross margin) × 12, in months (public-company "
                                  "version, on net new ARR; the RevOps wiki also lists a "
                                  "new-customer ARR version, which gives different months)",
                                  "the period, S&M from the one before"),
    "Burn multiple": ("net burn ÷ net new ARR, same period; not defined when net new ARR is zero or negative",
                      "the period"),
    "Rule of 40": ("ARR growth % + free cash flow margin %, both over the same trailing 12 months (FCF variant; "
                   "some boards use EBITDA margin)", "trailing 12 months"),
    "Runway": ("cash ÷ average monthly net burn (the period's net burn ÷ the months its figures cover), in months; "
               "undrawn financing not counted", "cash at the end of the period, burn over the period"),
    "ARR per employee": ("ending ARR ÷ employees at the end of the period (contractors as the finance file counts "
                         "them)", "end of the period"),
    "Logo churn rate": ("customers at the start that churned ÷ customers at the start; joiners left out. A quarterly "
                        "or annual rate isn't comparable with a monthly one", "the period"),
    "Customer lifetime value": ("the finance file's LTV (gross profit over the customer lifetime), shown only with "
                                "the churn basis it rests on", "as the basis states"),
    "LTV:CAC": ("LTV ÷ CAC, same customers and period; only as good as the LTV and its churn basis",
                "as the basis states"),
}


def prepare_board(w, model, base, cache, spec):
    tbl = _read(base, w["data"], cache)
    pc = (_col(tbl, w["period"], "period", w["data"]) if w.get("period")
          else _first_col(tbl, ("period", "quarter", "month")))
    cols = {k: _col(tbl, k, k, w["data"]) for k in BRIDGE_COLS}
    periods, bridge = [], {}
    for r in tbl["rows"]:
        v = {k: tables.to_num(r.get(c)) for k, c in cols.items()}
        if all(x is not None for x in v.values()):
            p = str(r.get(pc))
            periods.append(p)
            bridge[p] = dict(v, contraction=abs(v["contraction"]), churn=abs(v["churn"]))
    if not periods:
        raise InputError(f"{w['data']}: no period has all six bridge figures")
    fin, extra = {}, False
    if w.get("finance"):
        ft = _read(base, w["finance"], cache)
        fpc = _first_col(ft, ("period", "quarter", "month"))
        fcols = {k: _first_col(ft, names) for k, names in FINANCE_COLS.items()}
        bcol = _first_col(ft, BASIS_COLS)
        tcol = _first_col(ft, THROUGH_COLS)
        extra = any(fcols[k] for k in EXTRA_INPUTS)
        for r in ft["rows"]:
            fin[str(r.get(fpc))] = {k: (tables.to_num(r.get(c)) if c else None) for k, c in fcols.items()}
            fin[str(r.get(fpc))]["basis"] = str(r.get(bcol) or "").strip() if bcol else ""
            fin[str(r.get(fpc))]["through"] = _date(r.get(tcol)) if tcol else None
            fin[str(r.get(fpc))]["through_raw"] = str(r.get(tcol) or "").strip() if tcol else ""
    sel = str(w.get("selected") or periods[-1])
    if sel not in bridge:
        raise InputError(f"{w['data']}: no bridge row for {sel}")
    i = periods.index(sel)
    prev = periods[i - 1] if i else None
    b = bridge[sel]
    f, fp = fin.get(sel, {}), fin.get(prev, {}) if prev else {}
    pattern = w.get("format") or "$0,0"
    nn = b["end"] - b["start"]
    rows = []
    fy_start = int(spec.get("fiscal_year_start_month") or 1)
    cover = period_coverage(sel, f.get("through"), _date(spec.get("as_of")), fy_start, raw=f.get("through_raw") or "",
                            has_finance=bool(w.get("finance")))

    def add(name, value, inputs):
        formula, window = BOARD_FORMULAS[name]
        rows.append([name, value, formula, window.replace("the period", sel) + cover["suffix"], inputs])

    def need(what, *vals):
        return None if all(v is not None for v in vals) else f"needs {what} in the finance file"

    add("Net new ARR", fv(nn, pattern), f"ARR bridge {sel}")
    losses = b["contraction"] + b["churn"]
    add("SaaS quick ratio", fmt.format_value((b["new"] + b["expansion"]) / losses, "0.0[0]") if losses
        else "not defined (no contraction or churn)", f"ARR bridge {sel}")
    sm_prev = fp.get("sm")
    miss = need(f"S&M for {prev}", sm_prev) if prev else f"needs the period before {sel}"
    add("Magic number", "not computed" if miss or not w.get("finance") else
        (fmt.format_value(nn / sm_prev, "0.00") if sm_prev else "not defined (no S&M)"),
        (miss or f"net new ARR {sel}; S&M {prev}") if w.get("finance") else "needs a finance file (S&M by period)")
    gm, gm_note = margin_pct(f.get("gm"))
    miss = (need(f"S&M for {prev} and gross margin for {sel}", sm_prev, gm) if prev
            else f"needs the period before {sel}")
    if not w.get("finance") or miss:
        val = "not computed"
    elif nn <= 0:
        val = "not defined (net new ARR is zero or negative)"
    elif gm <= 0:
        val = "not defined (gross margin is zero or negative)"
    else:
        val = fmt.format_value(sm_prev / (nn * gm / 100) * 12, "0.0") + " months"
    add("CAC payback (net new ARR)", val,
        (miss or f"S&M {prev}; gross margin {rate_text(gm)} ({sel}{gm_note})")
        if w.get("finance") else "needs a finance file (S&M and gross margin)")
    burn = f.get("burn")
    miss = need(f"net burn for {sel}", burn)
    if not w.get("finance") or miss:
        val = "not computed"
    elif nn <= 0:
        val = "not defined (net new ARR is zero or negative)"
    elif burn <= 0:
        val = "not burning (net burn is zero or negative)"
    else:
        val = fmt.format_value(burn / nn, "0.00") + "x"
    add("Burn multiple", val, (miss or f"net burn {sel}") if w.get("finance") else "needs a finance file (net burn)")
    n = PER_YEAR.get(period_word(sel))
    win = periods[i - n + 1:i + 1] if n and i + 1 >= n else None
    if not w.get("finance"):
        val, inputs = "not computed", "needs a finance file (revenue and free cash flow)"
    elif not win:
        val, inputs = "not computed", f"needs 12 months of bridge and finance rows to {sel}"
    else:
        rev = [fin.get(p, {}).get("revenue") for p in win]
        fcf = [fin.get(p, {}).get("fcf") for p in win]
        start = bridge[win[0]]["start"]
        if any(x is None for x in rev + fcf) or not sum(rev) or not start:
            val, inputs = "not computed", f"needs revenue and free cash flow for {win[0]} to {sel}"
        else:
            score = (b["end"] / start - 1) * 100 + sum(fcf) / sum(rev) * 100
            val, inputs = fmt.format_value(score, "0.0") + "%", f"ARR {win[0]} start to {sel} end; FCF and revenue " \
                                                                  f"{win[0]} to {sel}"
    add("Rule of 40", val, inputs)
    if extra:
        _board_extras(add, b, f, sel, pattern, cover)
    model["type"] = "table"   # drawn by the table machinery; the numbers are computed here
    keys = ["metric", "value", "formula", "window", "inputs"]
    model["data"] = {"cols": keys, "rows": rows}
    model["table"] = [{"key": "metric", "label": "Metric"}, {"key": "value", "label": "Value"},
                      {"key": "formula", "label": "Formula (variant used)", "wide": True},
                      {"key": "window", "label": "Window"}, {"key": "inputs", "label": "Inputs", "wide": True}]
    shown = [f"{r[0]} {r[1]}" for r in rows
             if not r[1].startswith(("not computed", "not defined", "not burning", "not assessed"))]
    line = f"{sel}: " + "; ".join(shown) + "." if shown else ""
    model["so_what"] = (model["so_what"] + " " + line).strip() if model["so_what"] else line
    return model


def margin_pct(v):
    """(gross margin in percent, note) from a finance cell given as 74, "74%" or 0.74. At or below FRACTION_MAX
    the value is a fraction: the gross_margin alias is accepted, and finance files often hold fractions there."""
    if v is None or v > FRACTION_MAX or v <= 0:
        return v, ""
    return v * 100, f"; given as {fmt.format_value(v, '0.0[00]')}, read as a fraction"


def period_coverage(sel, through, as_of, fy_start=1, raw="", has_finance=True):
    """How much of the selected period its finance row covers, decided once for every board row. A period is still
    running only when the finance file's through date falls before the period's last day; as_of inside the period
    is said but changes nothing, because a finance row usually holds the whole period's figures."""
    out = {"partial": False, "suffix": "", "run": None, "total": None, "note": ""}
    bounds = period_bounds(sel, fy_start)
    if not bounds:
        return out
    total = (bounds[1] - bounds[0]).days + 1
    full = f"{sel} read as a full {period_word(sel) or 'period'}"
    if through and bounds[0] <= through < bounds[1]:
        run = (through - bounds[0]).days + 1
        out.update(partial=True, run=run, total=total,
                   suffix=f"; {sel} to {through.isoformat()} only, per the finance file's through date",
                   note=f" ({run} of {total} days, to {through.isoformat()})")
    elif through and through < bounds[0]:
        out["suffix"] = f"; {full}: its through_date {through.isoformat()} is before the {period_word(sel)} starts"
    elif raw and not through:
        out["suffix"] = f"; {full}: its through_date '{raw}' is not a date"
    elif not through and as_of and bounds[0] <= as_of < bounds[1]:
        why = ("but the finance file has no through_date saying its figures stop early" if has_finance
               else "and the bridge row is taken to hold the whole period")
        out["suffix"] = f"; {full}: as_of {as_of.isoformat()} falls inside it, {why}"
    return out


def _board_extras(add, b, f, sel, pattern, cover):
    """Runway, ARR per employee, logo churn rate, LTV and LTV:CAC from the finance file's own inputs. Nothing is
    estimated: a missing input is "not assessed", and LTV is shown only with the churn basis it rests on."""
    na = "not assessed"
    cash, burn = f.get("cash"), f.get("burn")
    n = PER_YEAR.get(period_word(sel))
    months = 12 // n if n else None
    to_date = ""
    if months and cover["partial"]:   # the finance row stops before the period ends: its burn covers those days only
        months = months * cover["run"] / cover["total"]
        to_date = cover["note"]
    if cash is None or burn is None:
        add("Runway", na, f"needs cash and net burn for {sel} in the finance file")
    elif not months:
        add("Runway", na, f"needs a quarter or month period label to turn {sel}'s burn into a monthly rate")
    elif burn <= 0:
        add("Runway", "not burning (net burn is zero or negative)", f"cash and net burn {sel}")
    else:
        monthly = burn / months
        add("Runway", fmt.format_value(cash / monthly, "0.0") + " months",
            f"cash {fv(cash, pattern)} at the end of {sel}; net burn {fv(monthly, pattern)} a month over {sel}"
            + to_date)
    hc = f.get("headcount")
    add("ARR per employee", fv(b["end"] / hc, pattern) if hc else na,
        f"ending ARR {sel}; headcount {fmt.format_value(hc, '0,0')}" if hc
        else f"needs headcount for {sel} in the finance file")
    s0, ch = f.get("cust_start"), f.get("cust_churned")
    add("Logo churn rate", fmt.format_value(ch / s0 * 100, "0.0") + "%" if s0 and ch is not None else na,
        f"customers at the start {fmt.format_value(s0, '0,0')}, churned {fmt.format_value(ch, '0,0')} in {sel}"
        if s0 and ch is not None else f"needs customers_start and customers_churned for {sel} in the finance file")
    ltv, cac, basis = f.get("ltv"), f.get("cac"), f.get("basis") or ""
    if ltv is None:
        add("Customer lifetime value", na, f"needs LTV for {sel} in the finance file, with its churn basis")
    elif not basis:
        add("Customer lifetime value", na, "needs the churn basis behind LTV (a churn_basis column)")
    else:
        add("Customer lifetime value", fv(ltv, pattern), f"LTV {sel}; churn basis: {basis}")
    if ltv is None or not cac:
        add("LTV:CAC", na, f"needs LTV and CAC for {sel} in the finance file, with the LTV's churn basis")
    elif not basis:
        add("LTV:CAC", na, "needs the churn basis behind LTV (a churn_basis column)")
    else:
        add("LTV:CAC", fmt.format_value(ltv / cac, "0.0") + "x",
            f"LTV {fv(ltv, pattern)} ÷ CAC {fv(cac, pattern)}, {sel}; churn basis: {basis}")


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
    """{(account, kind, date): deal ID} from a milestones file with an opportunity column (revops-stage-conversion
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
    """{deal ID: (created, days created to close or None)} from a per-deal file (revops-stage-conversion'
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


# ---------------------------------------------------------------- metric windows

WINDOW_SAME = {"ttm": "trailing 12 months", "ltm": "trailing 12 months", "trailing twelve months": "trailing 12 months",
               "last 12 months": "trailing 12 months", "trailing 12 months": "trailing 12 months",
               "trailing_12_months": "trailing 12 months", "trailing 4 quarters": "trailing 12 months",
               "trailing_4": "trailing 12 months", "12 months": "trailing 12 months", "annual": "trailing 12 months",
               "year": "trailing 12 months", "quarterly": "quarter", "quarter": "quarter", "one quarter": "quarter",
               "monthly": "month", "month": "month", "point in time": "point in time"}
RETENTION = re.compile(r"\b(nrr|grr|ndr|net (?:revenue|dollar) retention|gross (?:revenue|dollar) retention|"
                       r"net (?:revenue|dollar) expansion)\b", re.I)


def is_retention(w):
    return bool(RETENTION.search(" ".join(str(x) for x in (w.get("title"), w.get("value")) if x)
                                 .replace("_pct", "").replace("_", " ")))


def window_key(text):
    """A window written any of the usual ways, reduced to one key ('trailing 12 months', 'quarter', ...)."""
    t = re.sub(r"\s+", " ", str(text or "").strip().lower())
    t = re.sub(r"\s*\(.*\)$", "", t)
    return WINDOW_SAME.get(t, t) if t else ""


def _last_window(base, rel, cache, where, xcol=None):
    tbl = _read(base, rel, cache)
    wc = _first_col(tbl, ("window",))
    if not wc:
        return ""
    rows = _where(tbl["rows"], where)
    if xcol:
        xc = _first_col(tbl, (xcol,))
        rows = sorted(rows, key=lambda r: str(r.get(xc))) if xc else rows
    vals = [str(r.get(wc) or "").strip() for r in rows if str(r.get(wc) or "").strip()]
    return vals[-1] if vals else ""


def kpi_windows(w, base, cache, spec):
    """(tile window, window in its data, target window): text as written, '' when not stated. A 'window' column in
    the tile's data is read for NRR/GRR tiles only: in a retention file it describes the retention columns, not
    the logo counts next to them."""
    data_w = (_last_window(base, w["data"], cache, w.get("where"), w.get("x"))
              if w.get("data") and is_retention(w) else "")
    tg, tgt_w = w.get("target"), w.get("target_window") or ""
    if not tgt_w and isinstance(tg, dict) and isinstance(tg.get("data"), str):
        tgt_w = _last_window(base, tg["data"], cache, tg.get("where"))
    elif not tgt_w and isinstance(tg, str) and tg.startswith("targets."):
        block = (spec.get("targets") or {}).get(tg[8:])
        tgt_w = str(block.get("window") or "") if isinstance(block, dict) else ""
    elif not tgt_w and isinstance(tg, str) and w.get("data"):
        tgt_w = data_w
    return str(w.get("window") or ""), data_w, tgt_w


def window_errors(w, name, base, cache, spec):
    tile, data_w, tgt_w = kpi_windows(w, base, cache, spec)
    errors = []
    if tile and data_w and window_key(tile) != window_key(data_w):
        errors.append(f"{name}: the tile says its window is '{tile}' but its data says '{data_w}'")
    value_w = tile or data_w
    if w.get("target") is not None and value_w and tgt_w and window_key(value_w) != window_key(tgt_w):
        errors.append(f"{name}: the value is over '{value_w}' but the target is over '{tgt_w}': compare like with "
                      "like (restate the value or the target on one window)")
    return errors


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
    tile_w, data_w, tgt_w = kpi_windows(w, base, cache, spec)
    window = tile_w or data_w
    model.setdefault("warnings", [])
    if not window and is_retention(w):
        model["warnings"].append(
            "Window not stated: say whether this is one quarter or trailing 12 months (the usual NRR/GRR window) "
            "before reading it against a target or a benchmark.")
    model["opts"].update({"window": window or None, "target_window": tgt_w or None,
                          "definition": w.get("definition")})
    model["opts"].update({"value": value, "target": target, "gap": gap, "gap_pct": gap_pct, "pace_text": pace,
                          "status": status, "elapsed": w.get("elapsed"), "spark": spark,
                          "target_source": source, "period": w.get("period"), "source": w.get("source"),
                          "explains": w.get("explains"), "target_label": w.get("target_label") or "Target",
                          "delta_good": w.get("delta_good", "up"), "target_range": rng,
                          "value_labels": w.get("value_labels"), "missing": w.get("missing"), "detail": w.get("detail"),
                          "neutral": bool(w.get("neutral")), "no_target": w.get("no_target")})
    model["data"] = {"cols": ["value", "target"], "rows": [[_clean(value), _clean(target)]]}
    model["table"] = [{"key": "value", "label": "Value", "num": True, "format": pattern},
                      {"key": "target", "label": model["opts"]["target_label"], "num": True, "format": pattern}]
    return model


def _clean(v):
    if v is None:
        return None
    return int(v) if float(v).is_integer() else round(v, 6)


PREPARE = {"pacing": prepare_pacing, "arr_bridge": prepare_bridge, "journey": prepare_journey,
           "stage_durations": prepare_durations, "kpi": prepare_kpi, "board_metrics": prepare_board}


def prepare(w, model, base, cache, spec):
    out = PREPARE[w["type"]](w, model, base, cache, spec)
    files = {os.path.normpath(os.path.join(base, v)) for v in w.values() if isinstance(v, str)}
    for path in sorted(files):
        note = (cache.get(("dates", path)) or {}).get("date_note")
        if note and note not in model["notes"]:
            model["notes"].append(note)
    return out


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
        # no_target says why there is none, so the line never contradicts a target shown elsewhere on the page
        h.append(f'<p class="kpi-target">{esc(o.get("no_target") or "No target set")}</p>')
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
    if o.get("definition"):
        h.append(f'<p class="kpi-pace">Definition: {esc(o["definition"])}</p>')
    h.append('<div class="kpi-spark" aria-hidden="true"></div>')
    foot = " · ".join(x for x in (o.get("period"), o.get("window"), ("Source: " + o["source"]) if o.get("source")
                                  else None) if x)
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
