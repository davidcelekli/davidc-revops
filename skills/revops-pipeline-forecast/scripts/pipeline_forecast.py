#!/usr/bin/env python3
"""Check pipeline health, list deal risks and forecast the quarter several ways, from CRM exports.
Read-only: reads files, writes a report folder.

Standard library only (openpyxl for .xlsx if installed). No network.

    python3 pipeline_forecast.py --opportunities opps.csv --targets targets.csv \
        [--stage-history stage_history.csv] [--close-date-history close_dates.csv] \
        [--snapshots snapshots.csv] [--forecast-calls calls.csv] \
        [--as-of 2026-11-30] [--fiscal-year-start 1] [--config config.json] --out pipeline-report/

Writes to --out:
  report.md               data readiness, health, coverage, forecast, risks, accuracy, stage notes,
                          weekly agenda, recommendation candidates
  deal_risks.csv          open deals with at least one risk reason, ranked by amount x risk points
  forecast.csv            each forecast method's number with its basis
  stage_conversion.csv    per-stage reach, skip share, conversion, win probability, median days
  pipeline_summary.json   the numbers behind the report

Missing inputs make the checks that need them "not assessed"; nothing is guessed.
Exit codes: 0 ok, 1 bad input.
"""

import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

ALIASES = {
    "id": ["opportunity_id", "opp_id", "deal_id", "opportunity", "id"],
    "account": ["account", "account_name", "company"],
    "owner": ["owner", "opportunity_owner", "rep", "sales_rep"],
    "amount": ["amount", "arr", "acv", "deal_value", "value"],
    "stage": ["stage", "stage_name", "deal_stage"],
    "created": ["created_date", "created", "create_date", "created_at"],
    "close_date": ["close_date", "closed_date", "expected_close_date", "close"],
    "status": ["status", "outcome", "state"],
    "loss_reason": ["loss_reason", "lost_reason", "closed_lost_reason", "reason"],
    "forecast_category": ["forecast_category", "forecast_category_name", "category"],
    "next_step": ["next_step", "next_steps"],
    "next_step_date": ["next_step_date", "next_step_due"],
    "last_activity": ["last_activity_date", "last_activity", "last_activity_at"],
    "segment": ["segment", "market_segment"],
    "source": ["source", "lead_source"],
    "original_close_date": ["original_close_date", "first_close_date"],
    "push_count": ["push_count", "close_date_pushes", "pushes"],
    "probability": ["probability", "stage_probability", "probability_pct"],
    "stage_entered": ["stage_entered_date", "stage_entered", "days_in_stage_start"],
    "decision_maker": ["decision_maker", "decision_maker_contact", "economic_buyer", "has_decision_maker",
                       "economic_buyer_identified"],
    "contact_role": ["contact_role", "contact_roles", "primary_contact_role", "contact_title", "primary_contact_title"],
    "next_meeting": ["next_meeting_date", "next_meeting", "next_meeting_at"],
    # stage history
    "entered": ["entered_date", "entered", "entered_at", "date"],
    # close-date history
    "changed_at": ["changed_at", "change_date", "edited_at"],
    "push_reason": ["push_reason", "reason", "comment", "change_reason", "push_comment"],
    # snapshots
    "snapshot_date": ["snapshot_date", "snapshot", "as_of"],
    # targets
    "period": ["period", "quarter", "fiscal_quarter"],
    "period_start": ["period_start", "start_date"],
    "target": ["target", "quota", "plan"],
    # forecast calls
    "forecast": ["forecast", "forecast_call", "call", "commit_call"],
    "actual": ["actual", "actual_bookings"],
    "call_date": ["call_date", "submitted_at", "called_on"],
}

DEFAULT_CONFIG = {
    "fiscal_year_start_month": 1,
    "history_quarters": 4,
    "min_stage_n": 30,
    "segment_min_n": 10,
    "win_rate_basis": "broad",
    "rule_of_thumb_coverage": 3.0,
    "week3_days": [14, 20],
    "aging_warn": 1.5,
    "aging_flag": 2.0,
    "push_days": 21,
    "repeat_push_count": 3,
    "commit_activity_days": 14,
    "commit_close_goal": 0.90,
    "commit_stage_min": 0.5,
    "rep_commit_min_n": 10,
    "accuracy_goal": 0.10,
    "bias_flag": 0.10,
    "bias_min_periods": 3,
    "max_stages": 8,
    "skip_flag": 0.5,
    "skip_min_n": 10,
    "swing_share": 0.10,
    "alpha": 0.05,
    "median_min_n": 10,
    "commit_min_n": 20,
    "audit_missing_share": 0.05,
    "scrub_trigger": 5,
    "source_min_n": 10,
    "source_concentration": 0.6,
    "push_reason_missing_flag": 0.5,
    "call_swing_flag": 0.25,
    "call_swing_min_calls": 3,
    "stage_order": [],
    "lost_stage_words": ["disqualified", "dead", "cancelled", "canceled", "not won", "won't pursue", "unqualified",
                         "abandoned"],
    "decision_maker_words": ["economic buyer", "decision maker", "ceo", "cfo", "coo", "cro", "cto", "cio", "chief",
                             "president", "vp", "vice president", "head", "director", "owner", "founder"],
    "seller_activity_words": ["sent", "scheduled", "demo", "call", "meeting", "email", "presented",
                              "delivered", "contacted"],
    "risk_points": {"out_of_quarter": 3, "pushed": 2, "repeated_push": 2, "aged_flag": 3, "aged_warn": 1,
                    "no_next_step": 2, "next_step_overdue": 1, "close_past": 2, "commit_quiet": 3,
                    "commit_weak_rate": 1, "commit_early_stage": 2, "no_decision_maker": 2,
                    "commit_no_meeting": 2},
}

NO_DECISION = re.compile(r"no[\s_-]*decision", re.I)
WON = re.compile(r"(?<!not )\bwon\b(?!['\u2019]t)")
CORE_LOST = ["lost", "no decision"]   # always count as lost, whatever the config says


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


# ---------- config ----------

def merge_config(user):
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    for k, v in (user or {}).items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


POSITIVE_INTS = ("scrub_trigger", "history_quarters", "min_stage_n", "segment_min_n", "median_min_n", "push_days", "repeat_push_count",
                 "commit_activity_days", "rep_commit_min_n", "commit_min_n", "bias_min_periods", "max_stages", "skip_min_n",
                 "source_min_n", "call_swing_min_calls")
FRACTIONS = ("commit_close_goal", "commit_stage_min", "accuracy_goal", "bias_flag", "skip_flag", "swing_share",
             "alpha", "audit_missing_share", "source_concentration", "push_reason_missing_flag", "call_swing_flag")


def check_config(cfg):
    """None if the config is usable, else a message naming the bad key."""
    try:
        if not 1 <= int(cfg["fiscal_year_start_month"]) <= 12:
            return "fiscal_year_start_month must be 1-12"
        for k in POSITIVE_INTS:
            if int(cfg[k]) != cfg[k] or cfg[k] < 1:
                return f"{k} must be a whole number of 1 or more"
        for k in FRACTIONS:
            if not 0 <= float(cfg[k]) <= 1:
                return f"{k} must be a fraction between 0 and 1"
        if not 1 <= cfg["aging_warn"] <= cfg["aging_flag"]:
            return "aging_warn must be at least 1 and no more than aging_flag"
        a, b = cfg["week3_days"]
        if not 0 <= a <= b <= 91:
            return "week3_days must be [first day, last day] within the quarter"
        if cfg["win_rate_basis"] not in ("narrow", "broad"):
            return "win_rate_basis must be 'narrow' or 'broad'"
        if float(cfg["rule_of_thumb_coverage"]) <= 0:
            return "rule_of_thumb_coverage must be positive"
    except (KeyError, TypeError, ValueError) as e:
        return f"bad value ({e})"
    return None


# ---------- input ----------

def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def read_table(path, label=None, stats=None):
    """Rows as {canonical field: text}. Each canonical field comes from ONE column, chosen once per file
    (the first alias present), so a blank cell never falls back to another column."""
    label = label or os.path.basename(path)
    try:
        if path.lower().endswith((".xlsx", ".xlsm")):
            try:
                import openpyxl
            except ImportError:
                raise InputError(f"{path}: reading .xlsx needs openpyxl (pip install openpyxl), or save as CSV")
            ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                return []
            head = [norm_header(str(h)) for h in rows[0]]
            data = [{head[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(r) if i < len(head)}
                    for r in rows[1:]]
        else:
            for enc in ("utf-8-sig", "cp1252"):
                try:
                    with open(path, newline="", encoding=enc) as fh:
                        reader = csv.DictReader(fh)
                        data = [{norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
                        head = [norm_header(h) for h in (reader.fieldnames or []) if h]
                    break
                except UnicodeDecodeError:
                    if enc == "cp1252":
                        raise InputError(f"{path}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
                    continue
            if enc == "cp1252" and stats is not None:
                stats["encodings"].setdefault("cp1252", []).append(label)
    except OSError as e:
        raise InputError(f"could not read {path}: {e.strerror or e}")
    chosen = {}
    for canon, names in ALIASES.items():
        hit = next((n for n in names if n in head), None)
        if hit:
            chosen[canon] = hit
    if stats is not None:
        used = set(chosen.values())
        unmatched = [h for h in head if h not in used]
        if unmatched:
            stats["unmatched"][label] = unmatched
    cols = set(chosen)
    out = []
    for r in data:
        rec = {"_cols": cols}
        for canon, col in chosen.items():
            if r.get(col, "") != "":
                rec[canon] = r[col]
        out.append(rec)
    return out


def columns(rows):
    found = set()
    for r in rows:
        found |= r.get("_cols", set())
    return found


def new_stats():
    return {"parse_failures": Counter(), "mixed_date_formats": [], "notes": [], "unmatched": {}, "encodings": {}}


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%d-%b-%Y",
                "%d-%b-%y", "%Y/%m/%d")


def detect_date_order(values):
    """(day_first, mixed) for dates like 03/04/2026: day-first if any first part is over 12 and no second part is."""
    day_ev = month_ev = False
    for v in values:
        mm = NUMERIC_DATE.match(str(v).strip())
        if mm:
            a, b = int(mm.group(1)), int(mm.group(2))
            day_ev |= a > 12
            month_ev |= b > 12
    return (day_ev and not month_ev), (day_ev and month_ev)


def file_date_order(rows, fields, label, stats):
    """One day/month order for the whole file, from every date column in it."""
    vals = [r.get(f) for r in rows for f in fields if r.get(f)]
    day_first, mixed = detect_date_order(vals)
    if mixed:
        stats["mixed_date_formats"].append(label)
    return day_first


def to_date(v, day_first=False):
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        try:
            return dt.date.fromisoformat(s[:10])
        except ValueError:
            return None
    mm = NUMERIC_DATE.match(s)
    if mm:
        a, b, y = int(mm.group(1)), int(mm.group(2)), int(mm.group(3))
        y += 2000 if y < 100 else 0
        day, month = (a, b) if day_first else (b, a)
        try:
            return dt.date(y, month, day)
        except ValueError:
            return None
    for fmt in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


PLAIN_NUMBER = re.compile(r"[-+]?(\d+(\.\d+)?|\d{1,3}(,\d{3})+(\.\d+)?)")


def to_num(v):
    """A number with '.' as the decimal point and optional ',' thousands. Comma decimals, space thousands
    and suffixes like 'k' are ambiguous, so they return None (a parse failure), never a guess."""
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").strip()
    s = re.sub(r"^(?:[A-Za-z]{3}\s*|[$€£¥]\s*)", "", s)
    s = re.sub(r"(?:\s*[A-Za-z]{3}|\s*[$€£¥])$", "", s)
    s = s.strip().rstrip("%").strip()
    if not PLAIN_NUMBER.fullmatch(s):
        return None
    x = float(s.replace(",", ""))
    return -x if neg else x


def parse_dates(rows, field, label, stats, day_first=None):
    if day_first is None:
        day_first = file_date_order(rows, [field], label, stats)
    out = []
    for r in rows:
        v = r.get(field)
        d = to_date(v, day_first) if v else None
        if v and d is None:
            stats["parse_failures"][label] += 1
        out.append(d)
    return out


def parse_nums(rows, field, label, stats):
    out = []
    for r in rows:
        v = r.get(field)
        x = to_num(v)
        if v not in (None, "") and x is None:
            stats["parse_failures"][label] += 1
        out.append(x)
    return out


def norm_fractions(values):
    """Probabilities as fractions. If every value is <= 1 they already are (returns True)."""
    vals = [v for v in values if v is not None]
    if vals and all(v <= 1 for v in vals):
        return list(values), True
    return [None if v is None else v / 100 for v in values], False


def _text(s):
    return re.sub(r"[\s_\-/]+", " ", (s or "").strip().lower())


def is_won_text(s):
    """'won' as a whole word, not in 'not won' or "won't"."""
    return bool(WON.search(_text(s)))


def is_lost_text(s, cfg=None):
    t = _text(s)
    words = CORE_LOST + list((cfg or DEFAULT_CONFIG)["lost_stage_words"])
    return any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in words)


def is_exit_stage(name, cfg=None):
    """A stage that ends a deal (won, lost, disqualified, closed ...): never part of the funnel."""
    return is_won_text(name) or is_lost_text(name, cfg) or bool(re.search(r"\bclosed\b", _text(name)))


def norm_status(status, stage, reason, cfg=None):
    """(won|lost|open, no_decision, recognised). Status wins; a blank status falls back to the stage name."""
    s = _text(status)
    nd = any(NO_DECISION.search(x or "") for x in (status, stage, reason))
    if s:
        if is_lost_text(s, cfg) or NO_DECISION.search(status):
            return "lost", nd, True
        if is_won_text(s):
            return "won", False, True
        if s in ("open", "active", "in progress", "pipeline"):
            return "open", False, True
        if s == "closed":
            return ("won", False, True) if is_won_text(stage) else ("lost", nd, True)
    if is_lost_text(stage, cfg):
        return "lost", nd, True
    if is_won_text(stage):
        return "won", False, True
    if _text(stage) == "closed":   # an exit stage with no outcome: counted as lost and noted by the caller
        return "lost", nd, True
    return "open", False, not s


def norm_category(c):
    s = re.sub(r"[\s_-]+", " ", (c or "").strip().lower())
    if not s:
        return ""
    if "commit" in s:
        return "commit"
    if "best" in s or "upside" in s or "most likely" in s:
        return "best case"
    if "omit" in s:
        return "omitted"
    if "closed" in s or s == "won":
        return "closed"
    if "pipe" in s:
        return "pipeline"
    return s


OPP_DATES = ("created", "close_date", "original_close_date", "next_step_date", "last_activity", "stage_entered",
             "next_meeting")


def load_deals(rows, cfg, stats):
    day_first = file_date_order(rows, OPP_DATES, "opportunities", stats)
    dates = {f: parse_dates(rows, f, "opportunities." + f, stats, day_first)
             for f in OPP_DATES}
    amount = parse_nums(rows, "amount", "opportunities.amount", stats)
    pushes = parse_nums(rows, "push_count", "opportunities.push_count", stats)
    prob, was_fraction = norm_fractions(parse_nums(rows, "probability", "opportunities.probability", stats))
    if any(p is not None for p in prob):
        stats["notes"].append("CRM probability column read as " + ("fractions (all values were 1 or less)."
                                                                  if was_fraction else "percentages."))
    deals = []
    unknown = bare_closed = 0
    for i, r in enumerate(rows):
        status, nd, ok = norm_status(r.get("status"), r.get("stage"), r.get("loss_reason"), cfg)
        unknown += 0 if ok else 1
        deals.append({
            "id": r.get("id", ""), "account": r.get("account", ""), "owner": r.get("owner", ""),
            "segment": r.get("segment", ""), "source": r.get("source", ""), "amount": amount[i],
            "stage": r.get("stage", ""), "status": status, "no_decision": nd,
            "category": norm_category(r.get("forecast_category")), "created": dates["created"][i],
            "close": dates["close_date"][i], "original_close": dates["original_close_date"][i],
            "push_count": None if pushes[i] is None else int(pushes[i]), "next_step": r.get("next_step", ""),
            "next_step_date": dates["next_step_date"][i], "last_activity": dates["last_activity"][i],
            "probability": prob[i], "stage_entered": dates["stage_entered"][i],
            "contact_role": r.get("contact_role", ""), "decision_maker": r.get("decision_maker", ""),
            "next_meeting": dates["next_meeting"][i]})
        if _text(r.get("status")) in ("", "closed") and status == "lost" and not is_lost_text(r.get("stage"), cfg) \
                and not NO_DECISION.search(r.get("stage") or "") and _text(r.get("stage")) in ("closed", ""):
            bare_closed += 1
    stats["unknown_status"] = unknown
    if bare_closed:
        stats["notes"].append(f'{bare_closed} deals say only "Closed", with no won or lost outcome; they are counted as lost.')
    return deals


def amt(d):
    return d["amount"] or 0.0


# ---------- fiscal quarters ----------

def add_months(d, n):
    y, m0 = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m0 + 1, 1)


def fiscal_quarter(day, fy_start):
    """(label, start, end). The fiscal year is named for the calendar year in which it ends."""
    start_year = day.year if day.month >= fy_start else day.year - 1
    fy = start_year if fy_start == 1 else start_year + 1
    q = (day.month - fy_start) % 12 // 3 + 1
    start = add_months(dt.date(start_year, fy_start, 1), 3 * (q - 1))
    end = add_months(start, 3) - dt.timedelta(days=1)
    return f"{fy}-Q{q}", start, end


def quarter_from_label(text, fy_start):
    s = str(text or "").upper()
    month = re.fullmatch(r"\s*(\d{4})[-/](\d{1,2})\s*", s)   # a calendar month such as 2026-10
    if month and 1 <= int(month.group(2)) <= 12:
        return fiscal_quarter(dt.date(int(month.group(1)), int(month.group(2)), 1), fy_start)
    q = re.search(r"Q([1-4])", s)
    y = re.search(r"(?<!\d)(\d{4}|\d{2})(?!\d)", re.sub(r"Q[1-4]", " ", s))
    if not q or not y:
        return None
    fy = int(y.group(1))
    fy += 2000 if fy < 100 else 0
    start_year = fy if fy_start == 1 else fy - 1
    start = add_months(dt.date(start_year, fy_start, 1), 3 * (int(q.group(1)) - 1))
    return fiscal_quarter(start, fy_start)


def shift_quarter(label, n, fy_start):
    _, start, _ = quarter_from_label(label, fy_start)
    return fiscal_quarter(add_months(start, 3 * n), fy_start)


# ---------- stage history ----------

def build_history(rows, stats, cfg=None):
    """{opp id: [(stage, date), ...]} sorted by date; exit stages (won, lost, disqualified ...) dropped.
    Same-day entries are put in funnel order later by order_ties()."""
    day_first = file_date_order(rows, ["entered"], "stage_history", stats)
    dates = parse_dates(rows, "entered", "stage_history.entered", stats, day_first)
    hist = defaultdict(list)
    for r, d in zip(rows, dates):
        if r.get("id") and r.get("stage") and d and not is_exit_stage(r["stage"], cfg):
            hist[r["id"]].append((r["stage"], d))
    for k in hist:
        hist[k].sort(key=lambda x: x[1])
    return dict(hist)


def infer_stage_order(hist):
    """Order stages by how often each is entered strictly before the others (pairwise wins). Same-day pairs
    say nothing about order and are ignored; remaining ties go alphabetically, so file order never matters."""
    stages, before = set(), Counter()
    for entries in hist.values():
        first = {}
        for s, d in entries:
            stages.add(s)
            first[s] = min(d, first.get(s, d))
        for a in first:
            for b in first:
                if a != b and first[a] < first[b]:
                    before[(a, b)] += 1
    score = {s: sum(1 for t in stages if t != s and before[(s, t)] > before[(t, s)]) for s in stages}
    return sorted(stages, key=lambda s: (-score[s], s))


def order_ties(hist, order):
    """Sort each deal's entries by date, then funnel position. Returns (history, number of same-day pairs)."""
    idx = {s: i for i, s in enumerate(order)}
    fixed, ties = {}, 0
    for k, entries in hist.items():
        e = sorted(entries, key=lambda x: (x[1], idx.get(x[0], len(idx)), x[0]))
        ties += sum(1 for a, b in zip(e, e[1:]) if a[1] == b[1])
        fixed[k] = e
    return fixed, ties


def stage_order_for(cfg, hist, deals):
    if cfg.get("stage_order"):
        return list(cfg["stage_order"]), "config"
    if hist:
        return infer_stage_order(hist), "inferred from stage history"
    seen = []
    for d in deals:
        if d["status"] == "open" and d["stage"] and d["stage"] not in seen:
            seen.append(d["stage"])
    if seen and all(re.match(r"^\d+", s) for s in seen):
        return sorted(seen, key=lambda s: int(re.match(r"^\d+", s).group(0))), "numeric prefix"
    return seen, "file order (unknown: add stage_order to the config)"


def stage_table(hist, deals_by_id, order, cfg):
    """Per stage, over closed deals with history: reached, entered, skipped share, conversion, win probability."""
    idx = {s: i for i, s in enumerate(order)}
    reached, entered, won, later, skipped = Counter(), Counter(), Counter(), Counter(), Counter()
    for oid, entries in hist.items():
        d = deals_by_id.get(oid)
        if not d or d["status"] == "open":
            continue
        got = {s for s, _ in entries if s in idx}
        if not got:
            continue
        top = max(idx[s] for s in got)
        for s in order:
            if idx[s] <= top:
                reached[s] += 1
                won[s] += d["status"] == "won"
                if s in got:
                    entered[s] += 1
                if idx[s] < top:
                    later[s] += 1
                    skipped[s] += s not in got
    rows = []
    for i, s in enumerate(order):
        nxt = order[i + 1] if i + 1 < len(order) else None
        rows.append({
            "order": i + 1, "stage": s, "reached": reached[s], "entered": entered[s],
            "skipped_share": round(skipped[s] / later[s], 3) if later[s] else None,
            "conversion_to_next": round(reached[nxt] / reached[s], 3) if nxt and reached[s] else None,
            "win_probability": round(won[s] / reached[s], 3) if reached[s] else None,
            "trusted": reached[s] >= cfg["min_stage_n"]})
    return rows


def visits(entries, d):
    """[(stage, days)] for completed stage visits; a closed deal's last stage ends at its close date."""
    out = []
    for i, (s, start) in enumerate(entries):
        if i + 1 < len(entries):
            end = entries[i + 1][1]
        elif d and d["status"] != "open" and d["close"] and d["close"] >= start:
            end = d["close"]
        else:
            continue
        if not out or out[-1][0] != s or i == 0:
            out.append((s, (end - start).days))
    return out


def stage_medians(hist, deals_by_id, order, cfg):
    """Median completed days per stage, and per (stage, segment) where the segment has enough visits."""
    by_stage, by_seg = defaultdict(list), defaultdict(list)
    for oid, entries in hist.items():
        d = deals_by_id.get(oid)
        if not d or d["status"] == "open":
            continue
        for s, days in visits(entries, d):
            by_stage[s].append(days)
            if d.get("segment"):
                by_seg[(s, d["segment"])].append(days)
    med = {(s, None): statistics.median(v) for s, v in by_stage.items() if len(v) >= cfg["median_min_n"]}
    med.update({k: statistics.median(v) for k, v in by_seg.items() if len(v) >= cfg["segment_min_n"]})
    return med


def aging_level(days, median, cfg):
    if days is None or not median:
        return ""
    r = days / median
    return "flag" if r >= cfg["aging_flag"] else "warn" if r >= cfg["aging_warn"] else ""


# ---------- metrics ----------

def win_rates(closed, cfg, nd_known):
    won = [d for d in closed if d["status"] == "won"]
    lost = [d for d in closed if d["status"] == "lost" and not d["no_decision"]]
    nd = [d for d in closed if d["status"] == "lost" and d["no_decision"]]

    def rate(a, b):
        return round(a / b, 4) if b else None

    out = {"won": len(won), "lost": len(lost), "no_decision": len(nd) if nd_known else None,
           "narrow": rate(len(won), len(won) + len(lost)),
           "narrow_value": rate(math.fsum(map(amt, won)), math.fsum(map(amt, won + lost))),
           "broad": rate(len(won), len(won) + len(lost) + len(nd)) if nd_known else None,
           "broad_value": rate(math.fsum(map(amt, won)), math.fsum(map(amt, won + lost + nd))) if nd_known else None}
    basis = cfg["win_rate_basis"] if (cfg["win_rate_basis"] == "narrow" or nd_known) else "narrow"
    out["used"] = basis
    out["used_count"] = out[basis]
    out["used_value"] = out[basis + "_value"]
    return out


def target_coverage(conversion):
    return 1 / conversion if conversion else None


def coverage(target, won, open_pipe, target_cov):
    out = {"target": target, "won": won, "open_pipeline": open_pipe, "total": None, "to_go": None,
           "target_met": False, "target_coverage": target_cov, "needed_pipeline": None, "gap": None}
    if not target:
        return out
    to_go = target - won
    out["total"] = open_pipe / target
    if to_go <= 0:
        out["target_met"] = True
        out["needed_pipeline"] = 0
        out["gap"] = 0
        return out
    out["to_go"] = open_pipe / to_go
    if target_cov:
        out["needed_pipeline"] = target_cov * to_go
        out["gap"] = max(0.0, out["needed_pipeline"] - open_pipe)
    return out


def velocity(n_open, avg_won, win_rate, cycle_days):
    if not (n_open and avg_won and win_rate and cycle_days):
        return None
    return n_open * avg_won * win_rate / cycle_days


def net_new(deals, labels, fy):
    rows = []
    for lab in labels:
        _, qs, qe = quarter_from_label(lab, fy)
        created = math.fsum(amt(d) for d in deals if d["created"] and qs <= d["created"] <= qe)
        removed = math.fsum(amt(d) for d in deals if d["status"] == "lost" and d["close"] and qs <= d["close"] <= qe)
        rows.append({"quarter": lab, "created": created, "removed": removed, "net": created - removed})
    return rows


def slip(first_close, close, pushes, cfg, fy):
    if not first_close or not close:
        return None
    days = (close - first_close).days
    out_q = close > first_close and fiscal_quarter(close, fy)[0] != fiscal_quarter(first_close, fy)[0]
    return {"days": days, "out_of_quarter": out_q, "pushes": pushes,
            "flagged": days >= cfg["push_days"] or out_q,
            "repeated": pushes is not None and pushes >= cfg["repeat_push_count"]}


def pushes_from_timeline(timeline):
    tl = sorted(timeline, key=lambda x: x[0])
    if not tl:
        return None, 0
    pushes = sum(1 for a, b in zip(tl, tl[1:]) if b[1] > a[1])
    return tl[0][1], pushes


def waterfall(start, end, outcomes, qs, qe):
    """Pipeline movement for deals closing in [qs, qe]. start/end: {id: {amount, close, status, category}}.
    outcomes: {id: (won|lost, close date, amount)} for deals closed in the period."""
    def in_scope(r):
        return r and r["status"] == "open" and r["close"] and qs <= r["close"] <= qe and r.get("category") != "omitted"
    w = Counter()
    for oid in set(start) | set(end) | set(outcomes):
        s_row, e_row = start.get(oid), end.get(oid)
        s = s_row["amount"] if in_scope(s_row) else 0
        e = e_row["amount"] if in_scope(e_row) else 0
        out = outcomes.get(oid)
        w["start"] += s
        if s == 0:
            base = out[2] if out else e
            if not base:
                continue
            w["pulled_in" if s_row else "new"] += base
        else:
            base = s
        if out:
            final = out[2] if out[0] == "won" else base
            w["won" if out[0] == "won" else "lost"] += final
        elif e:
            final = e
            w["end"] += e
        else:
            w["pushed_out"] += base
            continue
        w["increased" if final > base else "decreased"] += abs(final - base)
    keys = ("start", "new", "pulled_in", "increased", "decreased", "won", "lost", "pushed_out", "end")
    return {k: w[k] for k in keys}


def category_rates(closed):
    by = defaultdict(lambda: [0, 0])
    for d in closed:
        c = d.get("category_at_close", d["category"])
        if c and c not in ("closed", "omitted"):
            by[c][0] += d["status"] == "won"
            by[c][1] += 1
    return {c: {"rate": w / n, "n": n, "won": w} for c, (w, n) in by.items() if n}


def biased_basis(basis):
    """True when the report itself says this conversion basis runs low or high."""
    return "win rate" in basis or "runs high" in basis


def forecast(won_to_date, open_q, stage_prob, cat_rates, conversion, conversion_basis, rep_call,
             prob_label="stage's historical win probability"):
    """Several forecasts for one period. Range: commit (low) to best case (high). Point: median of the model
    methods (stage, category, conversion), leaving out any the report labels as biased; spread: their min
    and max. outside_range says when the point falls below the commit or above the best-case roll-up."""
    has_cat = any(d["category"] for d in open_q) or (not open_q and cat_rates is not None)
    commit = math.fsum(amt(d) for d in open_q if d["category"] == "commit")
    best = math.fsum(amt(d) for d in open_q if d["category"] == "best case")
    pipe = math.fsum(amt(d) for d in open_q)
    rows = []

    def add(method, value, basis, n):
        rows.append({"method": method, "amount": None if value is None else round(value, 2), "basis": basis,
                     "open_deals": n if value is not None else None})

    def unrated(deals, rates, key):
        miss = [d for d in deals if d[key] not in rates]
        return (f"; {len(miss)} open deals ({money(math.fsum(map(amt, miss)))}) have no rate for their "
                f"{key} and count as 0" if miss else ""), len(miss)

    n_commit = sum(d["category"] == "commit" for d in open_q)
    n_best = sum(d["category"] == "best case" for d in open_q)
    add("closed won to date", won_to_date, "won deals closed in the period so far", 0)
    add("rep roll-up: commit", won_to_date + commit if has_cat else None,
        "closed won + open deals marked Commit", n_commit)
    add("rep roll-up: best case", won_to_date + commit + best if has_cat else None,
        "closed won + Commit + Best case (cumulative)", n_commit + n_best)
    add("rep call", rep_call, "sum of each rep's latest call for the period", None)
    sw, missing, note = None, {}, ""
    if stage_prob:
        sw = won_to_date + math.fsum(amt(d) * stage_prob.get(d["stage"], 0) for d in open_q)
        note, missing["stage"] = unrated(open_q, stage_prob, "stage")
    add("stage-weighted", sw, f"closed won + each open deal x its {prob_label}" + note, len(open_q))
    cw, note = None, ""
    if cat_rates and has_cat:
        rate = {c: (v["rate"] if isinstance(v, dict) else v) for c, v in cat_rates.items()}
        cw = won_to_date + math.fsum(amt(d) * rate.get(d["category"], 0) for d in open_q)
        note, missing["category"] = unrated(open_q, rate, "category")
    add("category-weighted", cw, "closed won + each open deal x its forecast category's historical close rate" + note,
        len(open_q))
    hc = won_to_date + pipe * conversion if conversion else None
    hc_biased = hc is not None and biased_basis(conversion_basis)
    add("historical conversion", hc, f"closed won + open pipeline x {conversion_basis}" +
        ("; a lifetime rate ignores how far deals have got, so it runs low late in a quarter"
         if "win rate" in conversion_basis else "") +
        ("; left out of the point estimate" if hc_biased else ""), len(open_q))
    used = [v for v in (sw, cw) if v is not None] + ([hc] if hc is not None and not hc_biased else [])
    models = sorted(used)
    point = statistics.median(models) if models else None
    low = won_to_date + commit if has_cat else None
    high = won_to_date + commit + best if has_cat else None
    outside = None
    if point is not None and low is not None:
        outside = "below" if point < low - 0.005 else "above" if point > high + 0.005 else None
    call = rep_call if rep_call is not None else low
    return {"rows": rows, "low": low, "high": high, "point": point,
            "spread": [models[0], models[-1]] if models else None, "n_models": len(models),
            "excluded": ["historical conversion"] if hc_biased else [], "outside_range": outside,
            "call_vs_model": (call - point) if (call is not None and point is not None) else None,
            "call_basis": "rep call" if rep_call is not None else "commit roll-up", "open_pipeline": pipe,
            "unrated": missing}


def accuracy(actual, fc):
    return None if not actual else 1 - abs(actual - fc) / actual


def bias(actual, fc):
    return None if not actual else (fc - actual) / actual


T95 = {1: 12.71, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
       12: 2.179, 15: 2.131, 20: 2.086, 30: 2.042}


def t95(df):
    """Two-sided 95% t critical value (table; 1.96 above 30 degrees of freedom)."""
    if df > 30:
        return 1.96
    return T95[min(k for k in T95 if k >= df)]


def two_proportion_p(x1, n1, x2, n2):
    """Two-sided p-value of a two-proportion z-test (pooled). None when either group is empty."""
    if not n1 or not n2:
        return None
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    z = (x1 / n1 - x2 / n2) / se
    return math.erfc(abs(z) / math.sqrt(2))


def latest_calls(calls):
    """One call per rep and period: the one with the latest call date; on the same date, the higher call
    (so the result never depends on row order)."""
    best = {}
    for c in calls:
        key = (c["owner"], c["period"])
        rank = (c.get("call_date") or dt.date.min, c.get("forecast") or 0.0)   # same-day tie: the higher call
        if key not in best or rank > best[key][0]:
            best[key] = (rank, c)
    return [v[1] for v in best.values()]


def rep_accuracy(calls, actual, completed, cfg):
    """Per rep over completed periods, one (latest) call per period: mean accuracy, mean bias, WAPE and a
    verdict. A rep is flagged only with bias_min_periods quarters, a mean beyond bias_flag, and either the
    same sign every quarter or a 95% interval that excludes zero."""
    by_rep = defaultdict(list)
    tf = ta = 0.0
    skipped_zero = 0
    for c in sorted(latest_calls(calls), key=lambda c: (c["owner"], c["period"])):
        if c["period"] not in completed or c.get("forecast") is None:
            continue
        a = actual.get((c["owner"], c["period"]), 0.0)
        if not a:
            skipped_zero += 1
            continue
        by_rep[c["owner"]].append((a, c["forecast"]))
        tf += c["forecast"]
        ta += a
    reps = []
    for rep, pairs in sorted(by_rep.items()):
        accs = [accuracy(a, f) for a, f in pairs]
        biases = [bias(a, f) for a, f in pairs]
        n, b = len(pairs), statistics.mean(biases)
        half = t95(n - 1) * statistics.stdev(biases) / math.sqrt(n) if n >= 2 else None
        same_sign = all(x > 0 for x in biases) or all(x < 0 for x in biases)
        clear = n >= cfg["bias_min_periods"] and abs(b) > cfg["bias_flag"] and \
            (same_sign or (half is not None and abs(b) > half))
        verdict = ("over-optimistic" if b > 0 else "under-calling") if clear else \
            "no clear bias yet" if abs(b) > cfg["bias_flag"] or n < cfg["bias_min_periods"] else "within the bias limit"
        reps.append({"owner": rep, "periods": n, "accuracy": round(statistics.mean(accs), 4), "bias": round(b, 4),
                     "interval": None if half is None else [round(b - half, 4), round(b + half, 4)],
                     "wape": round(sum(abs(a - f) for a, f in pairs) / sum(a for a, _ in pairs), 4),
                     "verdict": verdict, "over_optimistic": clear and b > 0, "under_calling": clear and b < 0})
    return {"reps": reps, "team_bias": round((tf - ta) / ta, 4) if ta else None,
            "team_accuracy": round(1 - abs(ta - tf) / ta, 4) if ta else None, "skipped_zero_actual": skipped_zero}


def stage_design_notes(stages, rows, regressions, cfg):
    notes = []
    if len(stages) > cfg["max_stages"]:
        notes.append(f"{len(stages)} open stages. Guides suggest 5-7; above {cfg['max_stages']} reps can't tell "
                     "neighbouring stages apart.")
    for r in rows:
        if r.get("skipped_share") is not None and r["skipped_share"] >= cfg["skip_flag"] and \
                r["reached"] >= cfg["skip_min_n"]:
            notes.append(f"{r['stage']}: {r['skipped_share']:.0%} of deals that got past it never entered it. "
                         "Drop it, merge it, or make it a checklist item inside another stage.")
    words = [w.lower() for w in cfg["seller_activity_words"]]
    activity = [s for s in stages if any(re.search(r"\b" + re.escape(w) + r"\b", s.lower()) for w in words)]
    if activity:
        notes.append("Named for seller activity, not a buyer commitment: " + ", ".join(activity) +
                     ". Redefine each by what the buyer has verified (e.g. 'economic buyer approved the ROI case').")
    if regressions:
        notes.append(f"Deals moved back to an earlier stage {regressions} times. Either the exit criteria are "
                     "unclear or stages are being used as tasks.")
    return notes


def group_win_rates(closed, key, cfg, nd_known):
    """Win rate per value of `key` (source, segment ...), with n; a group under source_min_n is 'too few'."""
    groups = defaultdict(list)
    for d in closed:
        groups[d.get(key) or "(blank)"].append(d)
    out = []
    for g in sorted(groups):
        w = win_rates(groups[g], cfg, nd_known)
        out.append({"group": g, "n": len(groups[g]), "won": w["won"], "win_rate": w["used_count"],
                    "win_rate_value": w["used_value"], "enough": len(groups[g]) >= cfg["source_min_n"]})
    return out


def open_by_group(deals, key, target):
    """Open pipeline per group for one quarter, with its share and its part of total coverage."""
    groups = defaultdict(list)
    for d in deals:
        groups[d.get(key) or "(blank)"].append(d)
    total = math.fsum(map(amt, deals))
    return [{"group": g, "open_deals": len(groups[g]), "open_pipeline": math.fsum(map(amt, groups[g])),
             "share": round(math.fsum(map(amt, groups[g])) / total, 4) if total else None,
             "coverage": math.fsum(map(amt, groups[g])) / target if target else None}
            for g in sorted(groups)]


def not_rising(order, probs):
    """{stage: earlier stage} for each stage whose win probability is below that of an earlier stage
    (the earlier stage named is the one with the highest probability)."""
    out, best, best_stage = {}, None, None
    for st in order:
        p = probs.get(st)
        if p is None:
            continue
        if best is not None and p < best:
            out[st] = best_stage
        if best is None or p > best:
            best, best_stage = p, st
    return out


def call_trajectory(calls, actual, completed, cfg):
    """Per rep and completed quarter: first, middle and latest call, each against the result, and the swing
    (largest minus smallest call, over the result). 'late_moving' needs call_swing_min_calls calls."""
    by = defaultdict(list)
    for c in calls:
        if c["period"] in completed and c.get("forecast") is not None:
            by[(c["owner"], c["period"])].append(c)
    out = []
    for (owner, period) in sorted(by):
        cs = sorted(by[(owner, period)], key=lambda c: (c.get("call_date") or dt.date.min, c["forecast"]))
        a = actual.get((owner, period), 0.0)
        vals = [c["forecast"] for c in cs]
        first, mid, latest = vals[0], vals[(len(vals) - 1) // 2], vals[-1]

        def vs(x):
            return round((x - a) / a, 4) if a else None
        swing = round((max(vals) - min(vals)) / a, 4) if a else None
        out.append({"owner": owner, "period": period, "calls": len(vals), "first": first, "mid": mid, "latest": latest,
                    "actual": a, "first_vs_actual": vs(first), "mid_vs_actual": vs(mid), "latest_vs_actual": vs(latest),
                    "swing": swing, "late_moving": len(vals) >= cfg["call_swing_min_calls"] and swing is not None
                    and swing > cfg["call_swing_flag"]})
    return out


# ---------- formatting ----------

def money(x):
    return "not assessed" if x is None else f"${x:,.0f}"


def pct(x, digits=0):
    return "not assessed" if x is None else f"{x:.{digits}%}"


def ratio(x):
    return "not assessed" if x is None else f"{x:.1f}x"


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def num_txt(x):
    return "-" if x is None else f"{x:.1f}".rstrip("0").rstrip(".")


def signed(x):
    return "0%" if abs(x) < 0.005 else f"{x:+.0%}"


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def err(msg, **extra):
    print(json.dumps({"error": msg, **extra}))
    return 1


# ---------- main ----------

REQUIRED = {"id": "opportunity ID", "amount": "amount", "stage": "stage", "created": "created date",
            "close_date": "close date"}
QUESTIONS = {
    "close_past": "Is this deal still alive? If so, what is the real close date, and who on the buyer side confirmed it?",
    "out_of_quarter": "What changed on the buyer's side when the date moved out of the quarter, and who agreed the new date?",
    "repeated_push": "This date has moved several times. What would make the buyer sign by the current date?",
    "pushed": "Why did the close date move, and what has the buyer agreed to do before the new date?",
    "commit_quiet": "When did we last speak to the buyer, and what did they commit to on that call?",
    "aged_flag": "What does the buyer need to do to move this to the next stage, and by when?",
    "aged_warn": "What does the buyer need to do to move this to the next stage, and by when?",
    "no_next_step": "What is the next meeting with the buyer, and is it in their calendar?",
    "next_step_overdue": "The next step date has passed. Did it happen, and what is the new one?",
    "commit_early_stage": "What has the economic buyer agreed to that makes this a commit at this stage?",
    "commit_weak_rate": "What has the economic buyer agreed to in writing?",
    "no_decision_maker": "Who signs, and when did we last speak to them about this deal?",
    "commit_no_meeting": "When is the next meeting with the buyer, and is it in their calendar?",
}


def main():
    try:
        return run()
    except InputError as e:
        return err(str(e))
    except Exception as e:  # never show a traceback: report the error as JSON
        return err(f"unexpected error ({type(e).__name__}): {e}")


def run():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--opportunities", required=True)
    ap.add_argument("--targets", required=True)
    ap.add_argument("--stage-history")
    ap.add_argument("--close-date-history")
    ap.add_argument("--snapshots")
    ap.add_argument("--forecast-calls")
    ap.add_argument("--as-of")
    ap.add_argument("--fiscal-year-start", type=int)
    ap.add_argument("--config")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    user_cfg = {}
    if a.config:
        try:
            with open(a.config, encoding="utf-8") as fh:
                user_cfg = json.load(fh)
        except (OSError, ValueError) as e:
            return err(f"config could not be read: {e}")
    cfg = merge_config(user_cfg)
    if a.fiscal_year_start:
        cfg["fiscal_year_start_month"] = a.fiscal_year_start
    problem = check_config(cfg)
    if problem:
        return err(f"config: {problem}")
    fy = int(cfg["fiscal_year_start_month"])

    stats = new_stats()
    raw = read_table(a.opportunities, "opportunities", stats)
    if not raw:
        return err("opportunities file has no rows")
    found = columns(raw)
    missing = [REQUIRED[k] for k in REQUIRED if k not in found]
    if missing:
        return err("opportunities file is missing required columns", missing_columns=missing,
                   columns_found=sorted(found), columns_not_matched=stats["unmatched"].get("opportunities", []))
    traw = read_table(a.targets, "targets", stats)
    tcols = columns(traw)
    if not traw or "target" not in tcols or not ({"period", "period_start"} & tcols):
        return err("targets file needs a target column and a period (e.g. 2026-Q4) or period_start column",
                   missing_columns=[c for c in ("target", "period") if c not in tcols],
                   columns_not_matched=stats["unmatched"].get("targets", []))

    deals_all = load_deals(raw, cfg, stats)
    seen, deals, dupes, no_id = set(), [], 0, 0
    for d in deals_all:
        if not d["id"]:
            no_id += 1
            continue
        if d["id"] in seen:
            dupes += 1
            continue
        seen.add(d["id"])
        deals.append(d)

    hrows = read_table(a.stage_history, "stage_history", stats) if a.stage_history else []
    hist = build_history(hrows, stats, cfg) if hrows else {}
    snaps_raw = read_table(a.snapshots, "snapshots", stats) if a.snapshots else []
    cdh_raw = read_table(a.close_date_history, "close_date_history", stats) if a.close_date_history else []
    calls_raw = read_table(a.forecast_calls, "forecast_calls", stats) if a.forecast_calls else []
    not_assessed = []
    for label, rows_, need in (("Stage history", hrows, ("id", "stage", "entered")),
                               ("Snapshots", snaps_raw, ("id", "snapshot_date", "amount", "close_date")),
                               ("Close-date history", cdh_raw, ("id", "close_date", "changed_at")),
                               ("Forecast calls", calls_raw, ("forecast",))):
        gone = [c for c in need if rows_ and c not in columns(rows_)]
        if gone:
            key = label.lower().replace(" ", "_").replace("-", "_")
            not_assessed.append(f"{label}: the file has rows but no {', '.join(gone)} column (columns not matched: "
                                f"{', '.join(stats['unmatched'].get(key, [])) or 'none'}).")

    if a.as_of:
        as_of = to_date(a.as_of)
        if not as_of:
            return err(f"--as-of '{a.as_of}' is not a date; use YYYY-MM-DD")
    else:
        cands = [d["created"] for d in deals if d["created"]] + \
                [d["close"] for d in deals if d["close"] and d["status"] != "open"] + \
                [x for e in hist.values() for _, x in e]
        if not cands:
            return err("no parseable dates in the opportunities file; pass --as-of")
        as_of = max(cands)

    # ----- snapshots and close-date history, cut at as-of -----
    snaps = defaultdict(dict)
    snaps_after = 0
    if snaps_raw:
        day_first = file_date_order(snaps_raw, ["snapshot_date", "close_date"], "snapshots", stats)
        sd = parse_dates(snaps_raw, "snapshot_date", "snapshots.snapshot_date", stats, day_first)
        sc = parse_dates(snaps_raw, "close_date", "snapshots.close_date", stats, day_first)
        sa = parse_nums(snaps_raw, "amount", "snapshots.amount", stats)
        for r, d0, c0, a0 in zip(snaps_raw, sd, sc, sa):
            if d0 and d0 > as_of:
                snaps_after += 1
            elif d0 and r.get("id"):
                st, _, _ = norm_status(r.get("status"), r.get("stage"), "", cfg)
                snaps[d0][r["id"]] = {"amount": a0 or 0.0, "close": c0, "status": st,
                                      "category": norm_category(r.get("forecast_category")), "stage": r.get("stage", "")}
    snap_dates = sorted(snaps)
    timeline = defaultdict(list)
    for sdate in snap_dates:
        for oid, r in snaps[sdate].items():
            if r["close"]:
                timeline[oid].append((sdate, r["close"]))
    cdh_after = 0
    cdh_rows = []
    tl_cut = {r.get("id") for r, d0 in zip(snaps_raw, sd) if d0 and d0 > as_of} if snaps_raw else set()
    if cdh_raw:
        day_first = file_date_order(cdh_raw, ["changed_at", "close_date"], "close_date_history", stats)
        ch = parse_dates(cdh_raw, "changed_at", "close_date_history.changed_at", stats, day_first)
        cc = parse_dates(cdh_raw, "close_date", "close_date_history.close_date", stats, day_first)
        for r, t0, c0 in zip(cdh_raw, ch, cc):
            if t0 and t0 > as_of:
                cdh_after += 1
                tl_cut.add(r.get("id"))
            elif r.get("id") and t0 and c0:
                timeline[r["id"]].append((t0, c0))
                cdh_rows.append((r["id"], t0, c0, bool(r.get("push_reason"))))
    hist_after = sum(1 for e in hist.values() for _, x in e if x > as_of)
    hist_cut = {k for k, e in hist.items() if any(x > as_of for _, x in e)}
    hist = {k: v for k, v in ((k, [(s, x) for s, x in e if x <= as_of]) for k, e in hist.items()) if v}

    # ----- stage order and same-day ties -----
    ties = 0
    if hist:
        order, order_src = stage_order_for(cfg, hist, deals)
        hist, ties = order_ties(hist, order)

    # ----- each deal's state as at as-of -----
    rebuild = {"dropped_created_after": 0, "reopened_closed_after": 0}
    kept = []
    for d in deals:
        if d["created"] and d["created"] > as_of:
            rebuild["dropped_created_after"] += 1
            continue
        reopened = d["status"] != "open" and d["close"] and d["close"] > as_of
        if reopened:
            rebuild["reopened_closed_after"] += 1
            d.update(status="open", no_decision=False)
        if reopened or (d["status"] == "open" and (d["id"] in hist_cut or d["id"] in tl_cut)):
            snap = next((snaps[s][d["id"]] for s in reversed(snap_dates) if d["id"] in snaps[s]), None)
            entries = hist.get(d["id"])
            if reopened or d["id"] in hist_cut:   # stage: stage history, else the latest snapshot
                d["stage"] = entries[-1][0] if entries else snap["stage"] if snap else "unknown at as-of"
            if snap and reopened:
                d.update(category=snap["category"], amount=snap["amount"])
            elif reopened and d["category"] == "closed":
                d["category"] = ""
            tl = sorted(timeline.get(d["id"], []) + ([(dt.date.min, d["original_close"])] if d["original_close"] else []))
            if tl:
                d["close"] = tl[-1][1]
            elif snap and snap["close"]:
                d["close"] = snap["close"]
        d["activity_unknown"] = bool(d["last_activity"] and d["last_activity"] > as_of)
        if d["activity_unknown"]:
            d["last_activity"] = None
        kept.append(d)
    deals = kept
    by_id = {d["id"]: d for d in deals}
    if not hist:
        order, order_src = stage_order_for(cfg, hist, deals)
    for oid in list(timeline):   # the close date first set on the deal, if the export has it, starts the timeline
        d = by_id.get(oid)
        if d and d["original_close"]:
            timeline[oid].append((dt.date.min, d["original_close"]))
    push_reasons = None
    if not cdh_raw:
        not_assessed.append("Pushes without a reason: no close-date history.")
    elif "push_reason" not in columns(cdh_raw):
        not_assessed.append("Pushes without a reason: no reason column in the close-date history "
                            "(reason, push_reason or comment).")
    else:
        pushes = without = 0
        for oid, t0, c0, has_reason in cdh_rows:
            if oid not in by_id:
                continue
            prior = [c for w, c in sorted(timeline[oid]) if w < t0]
            if prior and c0 > prior[-1]:
                pushes += 1
                without += not has_reason
        push_reasons = {"pushes": pushes, "without_reason": without,
                        "share": round(without / pushes, 4) if pushes else None}

    cur_label, cq_start, cq_end = fiscal_quarter(as_of, fy)
    nxt_label, nq_start, nq_end = shift_quarter(cur_label, 1, fy)
    hq = cfg["history_quarters"]
    hist_labels = [shift_quarter(cur_label, -k, fy)[0] for k in range(hq, 0, -1)]
    win_start = quarter_from_label(hist_labels[0], fy)[1]
    closed_all = [d for d in deals if d["status"] != "open" and d["close"] and d["close"] <= as_of]
    closed = [d for d in closed_all if win_start <= d["close"] < cq_start]
    quarters_with_history = len({fiscal_quarter(d["close"], fy)[0] for d in closed_all if d["close"] < cq_start})
    open_deals = [d for d in deals if d["status"] == "open"]
    live = [d for d in open_deals if d["category"] != "omitted"]
    owner_known = "owner" in found
    if not owner_known:
        not_assessed.append("Rep coverage, rep commit rates and forecast accuracy by rep: no owner column in the "
                            "opportunities file.")

    nd_known = "loss_reason" in found or any(d["no_decision"] for d in deals)

    # ----- hygiene -----
    oidx = {s: i for i, s in enumerate(order)}
    regressions = 0
    for entries in hist.values():
        seq = [(oidx[s], x) for s, x in entries if s in oidx]
        regressions += sum(1 for (i, x), (j, y) in zip(seq, seq[1:]) if j < i and y > x)
    hyg = {
        "duplicate_ids": dupes,
        "missing_id": no_id,
        "open_past_close": [d["id"] for d in open_deals if d["close"] and d["close"] < as_of],
        "zero_or_missing_amount": [d["id"] for d in deals if not d["amount"]],
        "missing_close_date": [d["id"] for d in deals if not d["close"]],
        "missing_owner": [d["id"] for d in deals if not d["owner"]] if owner_known else None,
        "unknown_status": stats["unknown_status"],
        "stage_regressions": regressions if hist else None,
        "same_day_stage_ties": ties if hist else None,
        "open_stage_not_in_order": sorted({d["stage"] for d in open_deals if order and d["stage"] not in oidx}),
    }

    # ----- win rate, cycle -----
    wr = win_rates(closed, cfg, nd_known)
    if not nd_known:
        not_assessed.append("Broad win rate: no loss reason or status marks no-decisions.")
    won_hist = [d for d in closed if d["status"] == "won"]
    cycle = statistics.median([(d["close"] - d["created"]).days for d in won_hist if d["created"]]) \
        if any(d["created"] for d in won_hist) else None

    # ----- stage conversion -----
    stab, medians, stage_prob, prob_conflicts = [], {}, None, []
    crm_by_stage = defaultdict(list)
    for d in live:
        if d["probability"] is not None:
            crm_by_stage[d["stage"]].append(d["probability"])
    crm_prob = {s_: statistics.median(v) for s_, v in crm_by_stage.items()}
    if hist:
        closed_ids = {d["id"] for d in closed}
        hist_window = {k: v for k, v in hist.items() if k in closed_ids or by_id.get(k, {}).get("status") == "open"}
        stab = stage_table(hist_window, by_id, order, cfg)
        medians = stage_medians(hist_window, by_id, order, cfg)
        stage_prob = {r["stage"]: r["win_probability"] for r in stab if r["win_probability"] is not None}
        for r in stab:
            r["median_days"] = medians.get((r["stage"], None))
            ods = [d for d in live if d["stage"] == r["stage"]]
            r["open_deals"] = len(ods)
            r["open_amount"] = math.fsum(map(amt, ods))
        prob_src = "own history (stage history file)"
        prob_label = "stage's historical win probability (from your stage history)"
    elif crm_prob:
        stage_prob = dict(crm_prob)
        prob_conflicts = sorted(s for s, v in crm_by_stage.items() if len(set(v)) > 1)
        prob_src = "CRM probability column (not calibrated on history)"
        prob_label = "stage's median CRM probability column value (not calibrated on history)"
        not_assessed.append("Stage conversion and days in stage: no stage history. The stage-weighted forecast uses "
                            "the median of the CRM probability column per stage.")
    else:
        prob_src = prob_label = None
        not_assessed.append("Stage conversion, days in stage and the stage-weighted forecast: no stage history.")

    hist_not_rising = not_rising(order, {r["stage"]: r["win_probability"] for r in stab}) if stab else None
    for r in stab:
        r["below_earlier_stage"] = (hist_not_rising or {}).get(r["stage"], "")
    crm_not_rising = not_rising(order, crm_prob) if crm_prob else None
    hist_probs = {r["stage"]: r["win_probability"] for r in stab}

    # category each closed deal carried before it closed, from snapshots when available
    if snap_dates:
        for d in closed:
            prior = [s for s in snap_dates if s < d["close"] and d["id"] in snaps[s]]
            if prior:
                d["category_at_close"] = snaps[prior[-1]][d["id"]]["category"]

    # ----- conversion for coverage -----
    conv_rows, conversion, conv_basis = [], None, None
    w3a, w3b = cfg["week3_days"]
    for lab in hist_labels:
        _, qs, qe = quarter_from_label(lab, fy)
        cands = [s for s in snap_dates if qs + dt.timedelta(days=w3a) <= s <= qs + dt.timedelta(days=w3b)]
        if not cands:
            continue
        s0 = cands[0]
        pipe = math.fsum(r["amount"] for r in snaps[s0].values()
                   if r["status"] == "open" and r["close"] and qs <= r["close"] <= qe and r["category"] != "omitted")
        won_q = math.fsum(amt(d) for d in closed_all if d["status"] == "won" and qs <= d["close"] <= qe)
        if pipe:
            conv_rows.append({"quarter": lab, "snapshot": s0.isoformat(), "pipeline": pipe, "won": won_q,
                              "conversion": won_q / pipe})
    if conv_rows:
        conversion = statistics.mean(r["conversion"] for r in conv_rows)
        conv_basis = f"week-3 pipeline conversion, mean of {len(conv_rows)} quarter(s)"
    elif wr["used_value"]:
        conversion = wr["used_value"]
        conv_basis = f"{wr['used']} win rate by value, the fallback when there are no week-3 snapshots"
    tcov = target_coverage(conversion)

    # same point in past quarters: share of the open in-quarter pipeline that then closed won that quarter
    same_rows = []
    offset = (as_of - cq_start).days
    for lab in hist_labels:
        _, qs, qe = quarter_from_label(lab, fy)
        near = [s for s in snap_dates if qs <= s <= qe and abs((s - qs).days - offset) <= 7]
        if not near:
            continue
        s0 = min(near, key=lambda s: abs((s - qs).days - offset))
        rows_ = {k: r for k, r in snaps[s0].items()
                 if r["status"] == "open" and r["close"] and qs <= r["close"] <= qe and r["category"] != "omitted"}
        pipe = math.fsum(r["amount"] for r in rows_.values())
        won_after = math.fsum(amt(by_id[k]) for k in rows_ if k in by_id and by_id[k]["status"] == "won"
                        and by_id[k]["close"] and s0 < by_id[k]["close"] <= qe)
        if pipe:
            same_rows.append({"quarter": lab, "snapshot": s0.isoformat(), "conversion": won_after / pipe})
    if same_rows:
        fc_conv = statistics.mean(r["conversion"] for r in same_rows)
        fc_basis = (f"the share of open pipeline at the same point in {len(same_rows)} past quarter(s) "
                    "that closed won that quarter")
    else:
        fc_conv, fc_basis = conversion, conv_basis or ""
        if conv_rows:   # a week-3 rate counts bookings from deals created after week 3, so it overstates this
            fc_basis += "; there was no snapshot at this point in past quarters, so this runs high"

    # ----- targets and coverage -----
    tdates = parse_dates(traw, "period_start", "targets.period_start", stats,
                         file_date_order(traw, ["period_start"], "targets", stats))
    tvals = parse_nums(traw, "target", "targets.target", stats)
    team_t, rep_t = defaultdict(float), defaultdict(float)
    for r, d0, v in zip(traw, tdates, tvals):
        q = quarter_from_label(r["period"], fy) if r.get("period") else (fiscal_quarter(d0, fy) if d0 else None)
        if not q or v is None:
            stats["parse_failures"]["targets.period"] += 0 if q else 1
            continue
        (rep_t if r.get("owner") else team_t)[(r.get("owner"), q[0])] += v
    for (rep, lab), v in list(rep_t.items()):
        if (None, lab) not in team_t:
            team_t[("sum", lab)] += v

    def team_target(lab):
        return team_t.get((None, lab)) or team_t.get(("sum", lab))

    def in_q(d, qs, qe):
        return d["close"] and qs <= d["close"] <= qe

    cov = {}
    for key, lab, qs, qe in (("current", cur_label, cq_start, cq_end), ("next", nxt_label, nq_start, nq_end)):
        won_q = math.fsum(amt(d) for d in closed_all if d["status"] == "won" and in_q(d, qs, qe))
        pipe = math.fsum(amt(d) for d in live if in_q(d, qs, qe))
        c = coverage(team_target(lab), won_q, pipe, tcov)
        c["period"] = lab
        c["late"] = key == "current" and (as_of - qs).days > w3b and not c["target_met"] and tcov is not None
        if c["late"]:
            c["needed_pipeline"] = c["gap"] = None   # target coverage is a start-of-quarter measure
        c["reps"] = []
        for (rep, l2), t in sorted(rep_t.items()):
            if l2 == lab and owner_known:
                rw = math.fsum(amt(d) for d in closed_all if d["status"] == "won" and d["owner"] == rep and in_q(d, qs, qe))
                rp = math.fsum(amt(d) for d in live if d["owner"] == rep and in_q(d, qs, qe))
                rc = coverage(t, rw, rp, tcov)
                rc["owner"] = rep
                c["reps"].append(rc)
        cov[key] = c
    for key in ("current", "next"):
        if cov[key]["target"] is None:
            not_assessed.append(f"Coverage for {cov[key]['period']}: no target for that period.")

    # ----- by source and by segment -----
    def by_group(key):
        res = {"open": {}}
        for k_, lab, qs, qe in (("current", cur_label, cq_start, cq_end), ("next", nxt_label, nq_start, nq_end)):
            res["open"][k_] = open_by_group([d for d in live if in_q(d, qs, qe)], key, team_target(lab))
        return res
    by_source = by_segment = None
    if "source" in found:
        by_source = by_group("source")
        by_source["win_rates"] = group_win_rates(closed, "source", cfg, nd_known)
        overall = open_by_group(live, "source", None)
        top = max(overall, key=lambda r: (r["share"] or 0, r["group"]), default=None)
        by_source["concentrated"] = {"source": top["group"], "share": top["share"]} \
            if top and top["share"] is not None and top["share"] > cfg["source_concentration"] else None
    else:
        not_assessed.append("By source: no source column in the opportunities file.")
    if "segment" in found:
        by_segment = by_group("segment")

    # ----- velocity and net new -----
    segs = sorted({d["segment"] for d in deals if d["segment"]}) if "segment" in found else []
    vel = []
    for seg in [None] + segs:
        cl = [d for d in closed if seg is None or d["segment"] == seg]
        op = [d for d in live if seg is None or d["segment"] == seg]
        w = win_rates(cl, cfg, nd_known)
        wn = [d for d in cl if d["status"] == "won"]
        avg = statistics.mean(map(amt, wn)) if wn else None
        cyc = statistics.median([(d["close"] - d["created"]).days for d in wn if d["created"]]) \
            if any(d["created"] for d in wn) else None
        enough = len(cl) >= cfg["segment_min_n"]
        vel.append({"segment": seg or "all", "open_deals": len(op), "avg_won": avg, "win_rate": w["used_count"],
                    "cycle_days": cyc, "closed_n": len(cl), "enough": enough,
                    "velocity_per_day": velocity(len(op), avg, w["used_count"], cyc) if enough else None})
    nn = net_new(deals, hist_labels + [cur_label], fy)

    # ----- aging -----
    aging = {"warn": 0, "flag": 0, "basis": None}
    for d in open_deals:
        d["age_level"], d["days_in_stage"], d["stage_median"] = "", None, None
    if hist:
        aging["basis"] = (f"days in current stage vs the stage median from {cfg['median_min_n']}+ completed visits, "
                          f"by segment where it has {cfg['segment_min_n']}+")
        for d in open_deals:
            entries = hist.get(d["id"], [])
            cur = [x for s, x in entries if s == d["stage"]]
            start = cur[-1] if cur else d["stage_entered"]
            if not start:
                continue
            d["days_in_stage"] = (as_of - start).days
            d["stage_median"] = medians.get((d["stage"], d["segment"])) or medians.get((d["stage"], None))
            d["age_level"] = aging_level(d["days_in_stage"], d["stage_median"], cfg)
    elif cycle:
        aging["basis"] = "approximate: deal age since created vs the median won cycle (no stage history)"
        for d in open_deals:
            if d["created"]:
                d["days_in_stage"] = (as_of - d["created"]).days
                d["stage_median"] = cycle
                d["age_level"] = aging_level(d["days_in_stage"], cycle, cfg)
    else:
        not_assessed.append("Aging: no stage history and no won deals to compare deal age against.")
    for d in open_deals:
        if d["age_level"]:
            aging[d["age_level"]] += 1

    # ----- slippage -----
    fields_ok = "original_close_date" in found or "push_count" in found
    slip_basis = None
    if timeline:
        slip_basis = "dated: " + " and ".join(x for x, on in (("snapshots", snap_dates), ("close-date history", cdh_raw)) if on) + \
            ("; push count and first close date for deals without history (approximate)" if fields_ok else "")
    elif fields_ok:
        slip_basis = "approximate"
    else:
        not_assessed.append("Slippage: no close-date history, snapshots, push count or original close date.")
    slippage = {"basis": slip_basis, "flagged": 0, "out_of_quarter": 0, "repeated": 0, "historical": None,
                "dated_deals": 0}
    for d in deals:
        d["slip"] = None
        if timeline.get(d["id"]):
            first, pushes = pushes_from_timeline(timeline[d["id"]])
            d["slip"] = slip(first, d["close"], pushes, cfg, fy)
            slippage["dated_deals"] += d["status"] == "open"
        elif fields_ok:
            d["slip"] = slip(d["original_close"] or d["close"], d["close"], d["push_count"], cfg, fy)
    for d in open_deals:
        s = d["slip"]
        if s:
            slippage["flagged"] += s["flagged"]
            slippage["out_of_quarter"] += s["out_of_quarter"]
            slippage["repeated"] += s["repeated"]
    if slip_basis:
        hs = [d for d in closed if d["slip"]]
        p_ = [d for d in hs if d["slip"]["flagged"]]
        np_ = [d for d in hs if not d["slip"]["flagged"]]
        if len(p_) >= cfg["segment_min_n"] and len(np_) >= cfg["segment_min_n"]:
            xp, xo = sum(d["status"] == "won" for d in p_), sum(d["status"] == "won" for d in np_)
            pv = two_proportion_p(xp, len(p_), xo, len(np_))
            slippage["historical"] = {"pushed_n": len(p_), "pushed_win": xp / len(p_), "other_n": len(np_),
                                      "other_win": xo / len(np_), "p_value": pv,
                                      "verdict": ("no clear difference" if pv is None or pv >= cfg["alpha"] else
                                                  "pushed deals win less" if xp / len(p_) < xo / len(np_) else
                                                  "pushed deals win more")}

    # ----- waterfall -----
    wf = None
    if len(snap_dates) >= 2:
        starts = [s for s in snap_dates if cq_start <= s <= as_of]
        ends = [s for s in snap_dates if s <= as_of]
        if starts and ends and ends[-1] > starts[0]:
            outcomes = {d["id"]: (d["status"], d["close"], amt(d)) for d in closed_all
                        if starts[0] <= d["close"] <= ends[-1] and in_q(d, cq_start, cq_end)}
            wf = waterfall(snaps[starts[0]], snaps[ends[-1]], outcomes, cq_start, cq_end)
            wf.update({"from": starts[0].isoformat(), "to": ends[-1].isoformat()})
    if not wf:
        not_assessed.append("Waterfall: needs at least two weekly snapshots inside the current quarter.")

    # ----- commit quality and category rates -----
    crates = category_rates(closed) if closed else {}
    cq = None
    if "commit" in crates:
        rep_rates = {}
        for rep in sorted({d["owner"] for d in closed if d["owner"]}) if owner_known else []:
            rr = category_rates([d for d in closed if d["owner"] == rep]).get("commit")
            if rr and rr["n"] >= cfg["rep_commit_min_n"]:
                rep_rates[rep] = rr
        cq = {"rate": crates["commit"]["rate"], "n": crates["commit"]["n"],
              "enough": crates["commit"]["n"] >= cfg["commit_min_n"],
              "below_goal": crates["commit"]["rate"] < cfg["commit_close_goal"] and crates["commit"]["n"] >= cfg["commit_min_n"],
              "source": "category at last snapshot before close" if snap_dates else
              "forecast category still on the closed deal, so approximate",
              "reps": {k: {"rate": round(v["rate"], 3), "n": v["n"]} for k, v in rep_rates.items()}}
    elif closed:
        not_assessed.append("Commit close rate: closed deals carry no Commit category (export shows only Closed or nothing).")
    else:
        not_assessed.append("Commit close rate: no closed deals in the history window.")

    # ----- forecast -----
    calls = []
    if calls_raw:
        cd = parse_dates(calls_raw, "call_date", "forecast_calls.call_date", stats,
                         file_date_order(calls_raw, ["call_date"], "forecast_calls", stats))
        cf = parse_nums(calls_raw, "forecast", "forecast_calls.forecast", stats)
        ca = parse_nums(calls_raw, "actual", "forecast_calls.actual", stats)
        for r, d0, f0, a0 in zip(calls_raw, cd, cf, ca):
            q = quarter_from_label(r.get("period"), fy) if r.get("period") else (fiscal_quarter(d0, fy) if d0 else None)
            if q and f0 is not None and r.get("owner"):
                calls.append({"owner": r["owner"], "period": q[0], "forecast": f0, "actual": a0, "call_date": d0})
            else:
                stats["parse_failures"]["forecast_calls rows (no owner, period or amount)"] += 1
    cur_calls = {c["owner"]: c["forecast"] for c in latest_calls(calls) if c["period"] == cur_label}
    rep_call = math.fsum(cur_calls.values()) if cur_calls else None
    has_cat = "forecast_category" in found
    if not has_cat:
        not_assessed.append("Rep roll-up and category-weighted forecast: no forecast category column.")
    fcs = {}
    for key, lab, qs, qe in (("current", cur_label, cq_start, cq_end), ("next", nxt_label, nq_start, nq_end)):
        oq = [d for d in live if in_q(d, qs, qe)]
        won_q = math.fsum(amt(d) for d in closed_all if d["status"] == "won" and in_q(d, qs, qe))
        f = forecast(won_q, oq if has_cat else [dict(d, category="") for d in oq], stage_prob,
                     crates or None, fc_conv, fc_basis, rep_call if key == "current" else None,
                     prob_label or "stage's historical win probability")
        f["period"] = lab
        if stage_prob is not None and key == "current":
            f["gap_drivers"] = sorted(
                ({"id": d["id"], "account": d["account"], "owner": d["owner"], "stage": d["stage"], "amount": amt(d),
                  "stage_probability": stage_prob.get(d["stage"]), "shortfall": amt(d) * (1 - stage_prob.get(d["stage"], 0))}
                 for d in oq if d["category"] == "commit"), key=lambda x: (-x["shortfall"], x["id"]))[:5]
        fcs[key] = f

    # ----- accuracy -----
    acc = None
    if calls and not owner_known:
        calls = []   # accuracy by rep needs owners on the deals; reported under Not assessed
    elif calls:
        actual = defaultdict(float)
        for d in closed_all:
            if d["status"] == "won":
                actual[(d["owner"], fiscal_quarter(d["close"], fy)[0])] += amt(d)
        for c in calls:
            if c["actual"] is not None:
                actual[(c["owner"], c["period"])] = c["actual"]
        completed = {c["period"] for c in calls if quarter_from_label(c["period"], fy)[2] < as_of}
        acc = rep_accuracy(calls, actual, completed, cfg)
        acc["periods"] = sorted(completed)
        trajectory = call_trajectory(calls, actual, completed, cfg)
    elif not a.forecast_calls:
        not_assessed.append("Forecast accuracy and bias: no past forecast calls supplied.")

    trajectory = trajectory if calls else None

    # ----- deal risks -----
    pts = cfg["risk_points"]
    activity_known = "last_activity" in found
    nextstep_known = bool({"next_step", "next_step_date"} & found)
    if not activity_known:
        not_assessed.append("Commit deals with no recent activity: no last activity date column.")
    if not nextstep_known:
        not_assessed.append("Next step checks: no next step or next step date column.")
    dm_flag_known, dm_role_known, meet_known = "decision_maker" in found, "contact_role" in found, "next_meeting" in found
    dm_known = dm_flag_known or dm_role_known
    if not dm_known:
        not_assessed.append("No decision-maker contact: no contact role or title column, and no decision-maker column.")
    if not meet_known:
        not_assessed.append("Commit with no next meeting: no next meeting date column.")
    dm_words = [w.lower() for w in cfg["decision_maker_words"]]
    risks = []
    for d in open_deals:
        reasons = []
        p_stage = stage_prob.get(d["stage"]) if stage_prob else None
        if d["close"] and d["close"] < as_of:
            reasons.append(("close_past", f"close date {d['close']} has passed"))
        s = d["slip"]
        if s:
            if s["out_of_quarter"]:
                reasons.append(("out_of_quarter", f"pushed out of the quarter ({s['days']} days later than first set)"))
            elif s["days"] >= cfg["push_days"]:
                reasons.append(("pushed", f"close date pushed {s['days']} days"))
            if s["repeated"]:
                reasons.append(("repeated_push", f"close date pushed {s['pushes']} times"))
        if d["age_level"]:
            reasons.append(("aged_" + d["age_level"], f"{d['days_in_stage']} days in stage, "
                                                      f"{d['days_in_stage'] / d['stage_median']:.1f}x the median of {d['stage_median']:g}"))
        if nextstep_known:
            if ("next_step" in found and not d["next_step"]) or ("next_step_date" in found and not d["next_step_date"]):
                reasons.append(("no_next_step", "no next step or next step date"))
            elif d["next_step_date"] and d["next_step_date"] < as_of:
                reasons.append(("next_step_overdue", f"next step date {d['next_step_date']} has passed"))
        if d["category"] == "commit":
            if activity_known and not d["activity_unknown"] and (not d["last_activity"] or (as_of - d["last_activity"]).days > cfg["commit_activity_days"]):
                days = (as_of - d["last_activity"]).days if d["last_activity"] else None
                reasons.append(("commit_quiet", f"commit with no activity in {days} days" if days is not None
                                else "commit with no recorded activity"))
            if cq and cq["enough"]:
                rr = cq["reps"].get(d["owner"])
                rate, who = (rr["rate"], f"{d['owner']}'s commit deals") if rr else (cq["rate"], "commit deals here")
                if rate < cfg["commit_close_goal"]:
                    reasons.append(("commit_weak_rate", f"commit, but {who} have closed at {rate:.0%} "
                                                        f"(goal {cfg['commit_close_goal']:.0%}+)"))
            if p_stage is not None and p_stage < cfg["commit_stage_min"]:
                reasons.append(("commit_early_stage", f"commit at a stage that has won {p_stage:.0%} of the time"))
            if meet_known and (not d["next_meeting"] or d["next_meeting"] < as_of):
                reasons.append(("commit_no_meeting", "commit with no next meeting booked"))
        if dm_known and d["category"] in ("commit", "best case"):
            flag = _text(d["decision_maker"])
            role = _text(d["contact_role"])
            has_dm = (dm_flag_known and flag not in ("", "no", "false", "n", "0", "none", "unknown", "tbd")) or \
                (dm_role_known and any(re.search(r"\b" + re.escape(w) + r"\b", role) for w in dm_words))
            if not has_dm:
                reasons.append(("no_decision_maker", "no decision-maker contact on the deal"))
        if reasons:
            score = sum(pts.get(k, 1) for k, _ in reasons)
            top = max(reasons, key=lambda r: pts.get(r[0], 1))[0]
            risks.append({"opportunity_id": d["id"], "account": d["account"], "owner": d["owner"],
                          "segment": d["segment"], "stage": d["stage"], "forecast_category": d["category"],
                          "amount": amt(d), "close_date": d["close"].isoformat() if d["close"] else "",
                          "risk_points": score, "risk_value": round(amt(d) * score, 2),
                          "reasons": "; ".join(t for _, t in reasons), "review_question": QUESTIONS[top],
                          "_keys": [k for k, _ in reasons]})
    risks.sort(key=lambda r: (-r["risk_value"], r["opportunity_id"]))
    for i, r in enumerate(risks, 1):
        r["rank"] = i

    # ----- stage design -----
    notes = stage_design_notes(order, stab, regressions if hist else 0, cfg) if order else []
    skipped = [r["stage"] for r in stab if r.get("skipped_share") is not None and
               r["skipped_share"] >= cfg["skip_flag"] and r["reached"] >= cfg["skip_min_n"]]
    words = [w.lower() for w in cfg["seller_activity_words"]]
    activity_stages = [s for s in order if any(re.search(r"\b" + re.escape(w) + r"\b", s.lower()) for w in words)]

    # ----- write outputs -----
    os.makedirs(a.out, exist_ok=True)
    rfields = ["rank", "opportunity_id", "account", "owner", "segment", "stage", "forecast_category", "amount",
               "close_date", "risk_points", "risk_value", "reasons", "review_question"]
    write_csv(os.path.join(a.out, "deal_risks.csv"), risks, rfields)
    frows = []
    for key in ("current", "next"):
        f = fcs[key]
        for r in f["rows"]:
            frows.append({"period": f["period"], "method": r["method"],
                          "amount": "" if r["amount"] is None else r["amount"],
                          "open_deals": "" if r["open_deals"] is None else r["open_deals"],
                          "basis": r["basis"] if r["amount"] is not None else "not assessed"})
        frows.append({"period": f["period"], "method": "range low (commit)", "amount": "" if f["low"] is None else f["low"],
                      "basis": "rep roll-up commit"})
        frows.append({"period": f["period"], "method": "range high (best case)", "amount": "" if f["high"] is None else f["high"],
                      "basis": "rep roll-up best case"})
        frows.append({"period": f["period"], "method": "point estimate", "amount": "" if f["point"] is None else round(f["point"], 2),
                      "basis": f"median of {f['n_models']} model method(s)" if f["point"] is not None else "not assessed"})
    write_csv(os.path.join(a.out, "forecast.csv"), frows, ["period", "method", "amount", "open_deals", "basis"])
    write_csv(os.path.join(a.out, "stage_conversion.csv"), stab,
              ["order", "stage", "reached", "entered", "skipped_share", "conversion_to_next", "win_probability",
               "trusted", "median_days", "open_deals", "open_amount", "below_earlier_stage"])

    # ----- recommendations -----
    recs = []
    nq = cov["next"]
    if nq["gap"]:
        past = [r["created"] for r in nn if r["quarter"] != cur_label]
        avg_created = statistics.mean(past) if past else None
        recs.append({"when": "this quarter", "what": f"Have {money(nq['needed_pipeline'])} of pipeline closing in {nxt_label} "
                     f"by week 3 of {nxt_label} (day {w3b}); {money(nq['gap'])} more than today",
                     "why": f"{nxt_label} has {money(nq['open_pipeline'])} of pipeline against a {money(nq['target'])} target "
                     f"({ratio(nq['total'])}); your target coverage is {ratio(tcov)}"
                     + (", from 1 / win rate because there are no week-3 snapshots. That is a different measure from "
                        "week-3 conversion (it counts each deal's whole life, not the pipeline a quarter starts with), "
                        "so treat the number as a rough guide" if not conv_rows else
                        f", from {conv_basis}")
                     + (f". You created {money(avg_created)} per quarter on average over the last {len(past)} quarter(s), "
                        "created per quarter being the pace to compare with" if avg_created is not None else ""),
                     "measure": f"{nxt_label} coverage, checked weekly to week 3", "owner": "sales leader and marketing", "effort": "L"})
    if cq and cq["below_goal"]:
        recs.append({"when": "this week", "what": "Apply a written commit test (authority to buy, confirmed timeline, mutual "
                     "action plan started, purchase process understood, reason to buy now) and move commit deals that fail it to best case",
                     "why": f"commit deals have closed at {cq['rate']:.0%} over {cq['n']} deals, against a {cfg['commit_close_goal']:.0%}+ expectation",
                     "measure": "commit close rate per quarter", "owner": "sales leader", "effort": "S", "decision": True})
    no_next = [r for r in risks if "no_next_step" in r["_keys"]]
    if no_next:
        recs.append({"when": "this week", "what": "Give every open deal a dated next step agreed with the buyer, or close it lost",
                     "why": f"{len(no_next)} open deals ({money(math.fsum(r['amount'] for r in no_next))}) have no next step",
                     "measure": "open deals without a dated next step", "owner": "reps and managers", "effort": "S"})
    if hyg["open_past_close"]:
        recs.append({"when": "this week", "what": "Fix or close open deals whose close date has passed",
                     "why": f"{len(hyg['open_past_close'])} open deals have a close date before {as_of}",
                     "measure": "open deals with a past close date", "owner": "reps", "effort": "S"})
    over = [r for r in (acc or {}).get("reps", []) if r["over_optimistic"]]
    if over:
        names = ", ".join(r["owner"] for r in over)
        recs.append({"when": "this quarter", "what": f"Review forecast calls with {names} and their manager; show the call next "
                     f"to their own history until the bias is inside {cfg['bias_flag']:.0%}",
                     "why": "; ".join(f"{r['owner']} called {r['bias']:+.0%} above actual on average over {r['periods']} quarters"
                                      for r in over), "measure": "per-rep bias each quarter", "owner": "sales leader",
                     "effort": "S"})
    for s in skipped:
        share = next(r["skipped_share"] for r in stab if r["stage"] == s)
        recs.append({"when": "this quarter", "what": f"Drop or merge the {s} stage", "why": f"{share:.0%} of deals that passed it skipped it",
                     "measure": "number of stages and stage skip rate", "owner": "RevOps", "effort": "S", "decision": True})
    if activity_stages:
        recs.append({"when": "this quarter", "what": "Rewrite exit criteria for " + ", ".join(activity_stages) +
                     " as things the buyer verifies", "why": "these stages are named for what the seller did, so they move "
                     "without the buyer moving", "measure": "stage-to-stage conversion stability quarter to quarter",
                     "owner": "RevOps and sales leader", "effort": "M", "decision": True})
    if aging["flag"] + slippage["flagged"] >= cfg["scrub_trigger"]:
        recs.append({"when": "this quarter", "what": "Scrub aged and pushed deals in weeks 2, 5 and 8 of each quarter",
                     "why": f"{aging['flag']} deals are at {cfg['aging_flag']:g}x their stage median or more and {slippage['flagged']} were "
                     f"pushed {cfg['push_days']}+ days or out of the quarter",
                     "measure": "aged and pushed deal count at each scrub", "owner": "RevOps", "effort": "S"})
    if stage_prob and prob_src.startswith("own"):
        untrusted = [r["stage"] for r in stab if not r["trusted"]]
        recs.append({"when": "this quarter", "what": "Replace the CRM's stage probabilities with the calibrated ones in "
                     "stage_conversion.csv and recalibrate each quarter",
                     "why": "probabilities should come from many deals, not defaults or rep guesses" +
                     (f"; {', '.join(untrusted)} still have under {cfg['min_stage_n']} closed deals, so treat them as indicative" if untrusted else ""),
                     "measure": "stage-weighted forecast error vs actual", "owner": "RevOps", "effort": "S", "decision": True})
    conc = (by_source or {}).get("concentrated")
    if conc:
        recs.append({"when": "this quarter", "what": f"Build a second pipeline source alongside {conc['source']}",
                     "why": f"{conc['source']} holds {conc['share']:.0%} of open pipeline (flag above "
                     f"{cfg['source_concentration']:.0%}), so a dip in that one source moves every quarter's coverage",
                     "measure": "largest source's share of open pipeline", "owner": "sales leader and marketing",
                     "effort": "M", "decision": True})
    if push_reasons and push_reasons["share"] is not None and push_reasons["share"] > cfg["push_reason_missing_flag"]:
        recs.append({"when": "this quarter", "what": "Make a reason required whenever a close date moves later",
                     "why": f"{push_reasons['share']:.0%} of close-date pushes ({push_reasons['without_reason']} of "
                     f"{push_reasons['pushes']}) have no reason, so slippage can't be traced to a cause",
                     "measure": "share of pushes with a reason", "owner": "RevOps", "effort": "S"})
    if not snap_dates:
        recs.append({"when": "this quarter", "what": "Save a weekly pipeline snapshot (ID, amount, stage, close date, category)",
                     "why": "without snapshots, close-date pushes can't be dated and the waterfall and week-3 conversion can't be measured",
                     "measure": "weeks of snapshots on file", "owner": "RevOps", "effort": "S"})
    week = 0
    for r in recs:
        if r["when"] == "this week":
            week += 1
            if week > 3:
                r["when"] = "this quarter"
    recs.sort(key=lambda r: r["when"] != "this week")

    # ----- summary json -----
    indicative = quarters_with_history < hq or len(closed) < cfg["min_stage_n"]
    summary = {
        "as_of": as_of.isoformat(), "fiscal_year_start_month": fy, "current_quarter": cur_label, "next_quarter": nxt_label,
        "config": cfg, "rows": {"opportunities": len(raw), "stage_history": len(hrows), "snapshots": len(snaps_raw),
                                "close_date_history": len(cdh_raw), "forecast_calls": len(calls_raw), "targets": len(traw),
                                "stage_history_after_as_of": hist_after, "snapshots_after_as_of": snaps_after,
                                "close_date_history_after_as_of": cdh_after},
        "as_of_rebuild": rebuild,
        "unmatched_columns": {k: v for k, v in stats["unmatched"].items() if v},
        "encodings": {k: v for k, v in stats["encodings"].items() if v},
        "history": {"quarters_with_closed_deals": quarters_with_history, "window": hist_labels, "closed_in_window": len(closed),
                    "indicative_only": indicative},
        "parse_failures": dict(stats["parse_failures"]), "mixed_date_formats": stats["mixed_date_formats"],
        "hygiene": {k: (len(v) if isinstance(v, list) and k != "open_stage_not_in_order" else v) for k, v in hyg.items()},
        "stage_order": {"stages": order, "source": order_src},
        "win_rate": wr, "median_won_cycle_days": cycle, "stage_probability_source": prob_src,
        "probability_conflicts": prob_conflicts,
        "coverage": {"conversion": conversion, "conversion_basis": conv_basis, "target_coverage": tcov,
                     "rule_of_thumb": cfg["rule_of_thumb_coverage"], "week3": conv_rows, **cov},
        "velocity": vel, "net_new": nn, "aging": aging, "slippage": slippage, "waterfall": wf,
        "commit_quality": cq, "category_rates": crates, "forecast": fcs, "accuracy": acc,
        "call_trajectory": trajectory, "by_source": by_source, "by_segment": by_segment, "push_reasons": push_reasons,
        "probability_not_rising": {"history": hist_not_rising, "crm": crm_not_rising},
        "risks": {"count": len(risks), "amount": math.fsum(r["amount"] for r in risks)},
        "stage_design": {"notes": notes, "skipped_stages": skipped, "seller_activity_stages": activity_stages,
                         "stage_count": len(order)},
        "not_assessed": not_assessed, "recommendations": recs,
    }
    with open(os.path.join(a.out, "pipeline_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)

    # ----- report -----
    L = ["# Pipeline and forecast report", "",
         f"Data as of {as_of}. Fiscal year starts in month {fy}. Current quarter {cur_label} ({cq_start} to {cq_end}); "
         f"next quarter {nxt_label}. A fiscal year is named for the calendar year in which it ends, so with a "
         f"start month of {fy} the quarter starting {cq_start} is {cur_label}.", ""]
    L += ["## Data readiness", "",
          f"- Opportunities: {plural(len(raw), 'row')}, {plural(len(deals), 'unique ID')} ({len(open_deals)} open, "
          f"{sum(d['status'] == 'won' for d in deals)} won, {sum(d['status'] == 'lost' for d in deals)} lost).",
          f"- Optional files: stage history {plural(len(hrows), 'row')}, snapshots {plural(len(snaps_raw), 'row')}, "
          f"close-date history {plural(len(cdh_raw), 'row')}, forecast calls {plural(len(calls_raw), 'row')}; "
          f"targets {plural(len(traw), 'row')}.",
          "- Optional columns missing: " + (", ".join(sorted(k for k in ("status", "loss_reason", "forecast_category",
                                                                          "next_step", "next_step_date", "last_activity",
                                                                          "segment", "owner", "original_close_date",
                                                                          "push_count", "contact_role", "next_meeting")
                                                       if k not in found)) or "none") + "."]
    dates = [d["created"] for d in deals if d["created"]] + [d["close"] for d in deals if d["close"]]
    if dates:
        L.append(f"- Dates run from {min(dates)} to {max(dates)}.")
    L.append(f"- Closed history: {quarters_with_history} quarter(s) with closed deals before {cur_label}; "
             f"{len(closed)} deals closed in the {hq}-quarter window ({hist_labels[0]} to {hist_labels[-1]}).")
    if indicative:
        L.append(f"- **Indicative only:** fewer than {hq} quarters of closed history or fewer than {cfg['min_stage_n']} closed deals.")
    if stats["parse_failures"]:
        L.append("- Values that could not be read (left blank, not guessed): " +
                 ", ".join(f"{k} {v}" for k, v in sorted(stats["parse_failures"].items()) if v) + ".")
    if stats["mixed_date_formats"]:
        L.append("- **Mixed day-first and month-first dates** in: " + ", ".join(stats["mixed_date_formats"]) +
                 ". Check these columns; ambiguous dates were read month-first.")
    for k, v in sorted(stats["unmatched"].items()):
        if v:
            L.append(f"- Columns not recognised in {k.replace('_', ' ')} (ignored; rename to use): {', '.join(v)}.")
    if stats["encodings"].get("cp1252"):
        L.append("- Read as Windows-1252 text, not UTF-8: " + ", ".join(stats["encodings"]["cp1252"]) + ".")
    if rebuild["dropped_created_after"] or rebuild["reopened_closed_after"] or hist_after or snaps_after or cdh_after:
        L.append(f"- Rebuilt as at {as_of}: {rebuild['dropped_created_after']} deals created later left out, "
                 f"{rebuild['reopened_closed_after']} deals closed later counted as open at their stage then; "
                 f"{hist_after + snaps_after + cdh_after} later history rows ignored.")
    if ties:
        L.append(f"- {ties} same-day stage changes were put in funnel order (the file can't say which came first).")
    if prob_conflicts:
        L.append("- CRM probability differs between deals in the same stage for: " + ", ".join(prob_conflicts) +
                 ". The median per stage is used.")
    if stats["unknown_status"]:
        L.append(f"- {stats['unknown_status']} deals have a status that isn't open, won or lost; they are treated as open.")
    for n_ in stats["notes"]:
        L.append(f"- {n_}")
    L.append(f"- Stage order: {', '.join(order) or 'none found'} ({order_src}).")
    if not_assessed:
        L += ["", "Not assessed (input missing):", ""] + [f"- {x}" for x in not_assessed]

    L += ["", "## Hygiene", "",
          f"- Duplicate IDs: {dupes} (first row kept). Rows with no ID: {no_id} (left out).",
          f"- Open deals with a close date in the past: {len(hyg['open_past_close'])}.",
          f"- Deals with zero or missing amount: {len(hyg['zero_or_missing_amount'])}.",
          f"- Deals with no close date: {len(hyg['missing_close_date'])}."]
    if hyg["missing_owner"] is not None:
        L.append(f"- Deals with no owner: {len(hyg['missing_owner'])}.")
    L.append(f"- Moves back to an earlier stage: {regressions}." if hist else "- Stage order check: not assessed (no stage history).")
    if hyg["open_stage_not_in_order"]:
        L.append("- Open deals in stages missing from the stage order: " + ", ".join(hyg["open_stage_not_in_order"]) + ".")
    if dupes or no_id or len(hyg["zero_or_missing_amount"]) > cfg["audit_missing_share"] * max(1, len(deals)):
        L.append("- Data problems are big enough to run a full CRM data audit before trusting the numbers below.")

    L += ["", "## Win rate", ""]
    if wr["narrow"] is None:
        L.append("Not assessed: no closed deals in the history window.")
    else:
        L += [f"- Narrow (won / won + lost): **{pct(wr['narrow'])}** by count, {pct(wr['narrow_value'])} by value "
              f"({wr['won']} won, {wr['lost']} lost).",
              (f"- Broad (counting {wr['no_decision']} no-decisions): **{pct(wr['broad'])}** by count, {pct(wr['broad_value'])} by value."
               if wr["broad"] is not None else "- Broad (counting no-decisions): not assessed."),
              f"- Used below: the **{wr['used']}** rate. No-decisions use up pipeline, so leaving them out flatters coverage.",
              f"- Median won cycle: {num_txt(cycle)} days." if cycle is not None else "- Median won cycle: not assessed."]

    L += ["", "## Stage conversion", ""]
    if stab:
        L += [f"From {stab[0]['reached'] if stab else 0} deals closed in the window that have stage history. 'Reached' counts deals that entered the stage or any later one, so a skipped stage doesn't "
              f"break the funnel. Stages with under {cfg['min_stage_n']} closed deals are indicative only.", "",
              "| Stage | Reached | Entered | Skipped | To next | Win probability | Median days | Trusted |", "|---|---|---|---|---|---|---|---|"]
        for r in stab:
            L.append(f"| {r['stage']} | {r['reached']} | {r['entered']} | {pct(r['skipped_share']) if r['skipped_share'] is not None else '-'} | "
                     f"{pct(r['conversion_to_next']) if r['conversion_to_next'] is not None else '-'} | {pct(r['win_probability'])} | "
                     f"{num_txt(r['median_days'])} | {'yes' if r['trusted'] else 'no'} |")
    else:
        L.append("Not assessed: no stage history." + (" The stage-weighted forecast uses the CRM's probabilities, which "
                                                     "are often placeholders." if stage_prob else ""))

    L += ["", "## Coverage", "",
          (f"Target coverage = 1 / your own conversion ({conv_basis}) = **{ratio(tcov)}**. " if tcov else
           "Target coverage: not assessed (no closed history to measure your own conversion). ") +
          f"The common {cfg['rule_of_thumb_coverage']:g}x rule is shown for reference only.", "",
          "| Quarter | Target | Won so far | Open pipeline | Total coverage | To-go coverage | Your target | Gap |",
          "|---|---|---|---|---|---|---|---|"]
    for key in ("current", "next"):
        c = cov[key]
        to_go = "target met" if c["target_met"] else ratio(c["to_go"])
        gap = "past week 3: use the forecast" if c["late"] else money(c["gap"])
        L.append(f"| {c['period']} | {money(c['target'])} | {money(c['won'])} | {money(c['open_pipeline'])} | "
                 f"{ratio(c['total'])} | {to_go} | {ratio(tcov)} | {gap} |")
    L += ["", "Target coverage applies to the pipeline at week 3 of a quarter, so the gap is shown for the current quarter "
          f"only up to day {w3b}. Pipeline created in the first weeks of {nxt_label} still counts toward its week-3 coverage."]
    for key in ("current", "next"):
        if cov[key]["reps"]:
            L += ["", f"By rep, {cov[key]['period']}: " + "; ".join(
                f"{r['owner']} {ratio(r['total'])}" + (" (met)" if r["target_met"] else "") for r in cov[key]["reps"]) + "."]

    L += ["", "## Pipeline by source and segment", ""]
    if by_source:
        L += [f"Win rate by source ({wr['used']} rate, deals closed {hist_labels[0]} to {hist_labels[-1]}); sources with "
              f"under {cfg['source_min_n']} closed deals are shown as too few. Sources differ in deal size, segment "
              "and cycle, so a gap here is a question to look into, not proof one source is better.", "",
              "| Source | Closed n | Win rate | By value |", "|---|---|---|---|"]
        for r in by_source["win_rates"]:
            L.append(f"| {r['group']} | {r['n']} | " + (f"{pct(r['win_rate'])} | {pct(r['win_rate_value'])} |"
                                                        if r["enough"] else "too few | - |"))
    else:
        L.append("- By source: not assessed (no source column).")
    for label_, grp in (("Source", by_source), ("Segment", by_segment)):
        if not grp:
            continue
        L += ["", f"Open pipeline by {label_.lower()} (coverage = that {label_.lower()}'s open pipeline / the quarter's "
              "target, so the rows add up to total coverage):", "",
              f"| {label_} | {cur_label} open | Share | Coverage | {nxt_label} open | Share | Coverage |",
              "|---|---|---|---|---|---|---|"]
        cur = {r["group"]: r for r in grp["open"]["current"]}
        nxt = {r["group"]: r for r in grp["open"]["next"]}
        for g in sorted(set(cur) | set(nxt)):
            c_, n_ = cur.get(g), nxt.get(g)
            L.append(f"| {g} | " + " | ".join(
                f"{money(x['open_pipeline'])} | {pct(x['share']) if x['share'] is not None else '-'} | "
                f"{ratio(x['coverage']) if x['coverage'] is not None else '-'}" if x else "$0 | - | -"
                for x in (c_, n_)) + " |")
    if by_source:
        conc = by_source["concentrated"]
        L += ["", f"- **{conc['source']} holds {conc['share']:.0%} of all open pipeline**, above the "
              f"{cfg['source_concentration']:.0%} flag: coverage depends on one source." if conc else
              f"- No source holds more than {cfg['source_concentration']:.0%} of open pipeline."]

    L += ["", "## Velocity and pipeline creation", "",
          "Velocity = open deals x average won deal x win rate / median cycle days. Segments with under "
          f"{cfg['segment_min_n']} closed deals are not scored.", "",
          "| Segment | Open deals | Avg won deal | Win rate | Cycle days | Closed n | $ per day |", "|---|---|---|---|---|---|---|"]
    for v in vel:
        L.append(f"| {v['segment']} | {v['open_deals']} | {money(v['avg_won']) if v['avg_won'] else '-'} | "
                 f"{pct(v['win_rate']) if v['win_rate'] is not None else '-'} | {num_txt(v['cycle_days'])} | "
                 f"{v['closed_n']} | {money(v['velocity_per_day']) if v['velocity_per_day'] else 'too few'} |")
    L += ["", "Net new pipeline (created minus lost in the quarter; wins are conversion, not removal):", "",
          "| Quarter | Created | Lost | Net |", "|---|---|---|---|"]
    for r in nn:
        L.append(f"| {r['quarter']}{' (to date)' if r['quarter'] == cur_label else ''} | {money(r['created'])} | "
                 f"{money(r['removed'])} | {money(r['net'])} |")

    L += ["", "## Aging and slippage", ""]
    L.append(f"- Aging ({aging['basis']}): {aging['flag']} open deals at {cfg['aging_flag']:g}x the median or more, "
             f"{aging['warn']} more at {cfg['aging_warn']:g}x." if aging["basis"] else "- Aging: not assessed.")
    if slip_basis:
        L.append(f"- Slippage ({'approximate: from push count and first close date, pushes not dated' if slip_basis == 'approximate' else slip_basis}): "
                 f"{slippage['flagged']} open deals pushed {cfg['push_days'] // 7}+ weeks or out of the quarter "
                 f"({slippage['out_of_quarter']} out of the quarter); {slippage['repeated']} pushed {cfg['repeat_push_count']}+ times.")
        h = slippage["historical"]
        if h:
            L.append(f"- In your closed history, pushed deals won {h['pushed_win']:.0%} (n={h['pushed_n']}) vs "
                     f"{h['other_win']:.0%} for the rest (n={h['other_n']}): {h['verdict']} in your data "
                     f"(two-proportion test, p={h['p_value']:.2f}; a difference counts at p<{cfg['alpha']:g}).")
    else:
        L.append("- Slippage: not assessed.")
    if push_reasons and push_reasons["pushes"]:
        L.append(f"- {push_reasons['share']:.0%} of close-date pushes ({push_reasons['without_reason']} of "
                 f"{push_reasons['pushes']}) have no reason in the close-date history.")
    elif push_reasons:
        L.append("- Pushes without a reason: no close-date pushes in the history.")
    else:
        L.append("- Pushes without a reason: not assessed (" + ("no reason column in the close-date history)."
                                                             if cdh_raw else "no close-date history)."))
    if wf:
        L += ["", f"Waterfall for {cur_label}, {wf['from']} to {wf['to']} (deals created and closed inside the period count "
              "in New and in Won or Lost):", "", "| Start | New | Pulled in | Increased | Decreased | Won | Lost | Pushed out | End |",
              "|---|---|---|---|---|---|---|---|---|",
              "| " + " | ".join(money(wf[k]) for k in ("start", "new", "pulled_in", "increased", "decreased", "won",
                                                       "lost", "pushed_out", "end")) + " |"]
    else:
        L.append("- Waterfall: not assessed (needs at least two weekly snapshots inside the quarter).")

    L += ["", "## Forecast", ""]
    for key in ("current", "next"):
        f = fcs[key]
        L += [f"### {f['period']}{' (current)' if key == 'current' else ' (next)'}", "",
              "| Method | Amount | Open deals | Basis |", "|---|---|---|---|"]
        for r in f["rows"]:
            L.append(f"| {r['method']} | {money(r['amount'])} | {'-' if r['open_deals'] is None else r['open_deals']} | "
                     f"{r['basis'] if r['amount'] is not None else '-'} |")
        L.append("")
        if f["low"] is not None:
            L.append(f"- Range: **{money(f['low'])}** (commit) to **{money(f['high'])}** (best case).")
        else:
            L.append("- Range: not assessed (no forecast categories).")
        if f["point"] is not None:
            L.append(f"- Point estimate: **{money(f['point'])}**, the median of {f['n_models']} model method(s); "
                     f"they span {money(f['spread'][0])} to {money(f['spread'][1])}. Rates come from {len(closed)} deals "
                     f"closed in {hist_labels[0]} to {hist_labels[-1]}" + (" (indicative only)." if indicative else "."))
        else:
            L.append("- Point estimate: not assessed (no stage history, category history or conversion rate).")
        if f["point"] is not None and f.get("outside_range"):
            edge = "below the commit roll-up" if f["outside_range"] == "below" else "above the best-case roll-up"
            L.append(f"- The model point is **{edge}**. The models and the reps disagree; that gap is the forecast "
                     "conversation for this quarter, deal by deal, before either number is sent up.")
        if f.get("excluded"):
            L.append("- Left out of the point estimate because this report labels it as biased: " +
                     ", ".join(f["excluded"]) + ".")
        if f["call_vs_model"] is not None and key == "current":
            L.append(f"- The {f['call_basis']} is {money(abs(f['call_vs_model']))} "
                     f"{'above' if f['call_vs_model'] > 0 else 'below'} the model point.")
        if f.get("gap_drivers"):
            L.append("- Commit deals driving the gap (amount x (1 - stage win probability)): " + "; ".join(
                f"{g['id']} {g['account']} {money(g['amount'])} at {g['stage']} ({pct(g['stage_probability'])})"
                for g in f["gap_drivers"]) + ".")
        L.append("")

    L += ["## Commit quality", ""]
    if cq:
        L.append(f"- Commit deals closed at **{cq['rate']:.0%}** (n={cq['n']}; {cq['source']}). "
                 + (f"Indicative only: under {cfg['commit_min_n']} closed commit deals, so no deal is flagged on it."
                    if not cq["enough"] else f"Below the {cfg['commit_close_goal']:.0%} a commit should close at."
                    if cq["below_goal"] else f"At or above the {cfg['commit_close_goal']:.0%} goal."))
        if cq["reps"]:
            L.append(f"- By rep ({cfg['rep_commit_min_n']}+ closed commit deals): " + ", ".join(f"{k} {v['rate']:.0%} (n={v['n']})"
                                                                       for k, v in cq["reps"].items()) + ".")
        rates = ", ".join(f"{c} {v['rate']:.0%} (n={v['n']})" for c, v in sorted(crates.items()))
        L.append(f"- Close rate by category: {rates}.")
    else:
        L.append("Not assessed: closed deals don't carry the forecast category they held." if closed else
                 "Not assessed: no closed deals in the history window.")

    L += ["", "## Deal risks", "",
          (f"{len(risks)} open deals ({money(math.fsum(r['amount'] for r in risks))}) have at least one risk reason. "
           "Full list with a review question per deal: `deal_risks.csv`, ranked by amount x risk points."
           if risks else "No open deal has a risk reason among the checks that could run (see Not assessed)."), ""]
    for r in risks[:10]:
        L.append(f"- {r['opportunity_id']} ({r['account']}, {r['owner']}, {r['stage']}, {money(r['amount'])}): {r['reasons']}. "
                 f"Ask: {r['review_question']}")

    L += ["", "## Forecast accuracy and bias", ""]
    if acc and acc["reps"]:
        L += [f"Accuracy = 1 - |actual - forecast| / actual; bias = (forecast - actual) / actual. Completed quarters only "
              f"({', '.join(acc['periods'])}). Goal: within {cfg['accuracy_goal']:.0%} of actual.", "",
              f"A rep is flagged only with {cfg['bias_min_periods']}+ quarters, a mean bias beyond "
              f"{cfg['bias_flag']:.0%}, and the same direction every quarter or a 95% interval that excludes zero.", "",
              "| Rep | Quarters | Accuracy | Bias | 95% interval | WAPE | Verdict |", "|---|---|---|---|---|---|---|"]
        for r in acc["reps"]:
            iv = f"{signed(r['interval'][0])} to {signed(r['interval'][1])}" if r.get("interval") else "-"
            L.append(f"| {r['owner']} | {r['periods']} | {r['accuracy']:.0%} | {signed(r['bias'])} | {iv} | "
                     f"{r['wape']:.0%} | {r['verdict']} |")
        if acc["team_bias"] is not None:
            L += ["", f"Team bias {signed(acc['team_bias'])}, team accuracy {pct(acc['team_accuracy'])}. Team numbers can look "
                  "fine while individual reps are far off, so read the rows."]
        if acc["skipped_zero_actual"]:
            L.append(f"{acc['skipped_zero_actual']} calls had zero actual bookings, so accuracy is undefined for them and they were left out.")
    if trajectory:
        L += ["", f"Calls through the quarter (first, middle and latest call vs the result). Swing = largest minus "
              f"smallest call, over the result; with {cfg['call_swing_min_calls']}+ calls, a swing above "
              f"{cfg['call_swing_flag']:.0%} is a late-moving forecast. Accuracy above uses the latest call.", "",
              "| Rep | Quarter | Calls | First | Middle | Latest | Actual | First vs actual | Middle vs actual | "
              "Latest vs actual | Swing | Flag |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in trajectory:
            f_ = (lambda x: "-" if x is None else signed(x))
            L.append(f"| {r['owner']} | {r['period']} | {r['calls']} | {money(r['first'])} | {money(r['mid'])} | "
                     f"{money(r['latest'])} | {money(r['actual'])} | {f_(r['first_vs_actual'])} | {f_(r['mid_vs_actual'])} | "
                     f"{f_(r['latest_vs_actual'])} | {'-' if r['swing'] is None else pct(r['swing'])} | "
                     f"{'late-moving forecast' if r['late_moving'] else ''} |")
        late = sorted({r["owner"] for r in trajectory if r["late_moving"]})
        if late:
            L += ["", "Late-moving forecast: " + ", ".join(late) + ". Their early calls were far from where they ended; "
                  "ask what they learned late and whether it could have been known earlier."]
    if not (acc and acc["reps"]):
        if a.forecast_calls and not owner_known:
            L.append("Not assessed: forecast calls were supplied, but the opportunities file has no owner column, "
                     "so actual bookings can't be matched to reps.")
        elif a.forecast_calls:
            L.append("Not assessed: no forecast calls for completed quarters.")
        else:
            L.append("Not assessed: no past forecast calls supplied.")

    L += ["", "## Stage design notes", ""]
    for kind, nr, probs in (("Historical win probability", hist_not_rising, hist_probs),
                            ("CRM probability", crm_not_rising, crm_prob)):
        if nr:
            L.append(f"- {kind} falls as stages advance: " + "; ".join(
                f"{st} ({pct(probs[st])}) is below {e} ({pct(probs[e])})" for st, e in nr.items()) +
                ". Check the stage order and the exit criteria; a later stage should win at least as often.")
    L += [f"- {n_}" for n_ in notes] or ["- No issues found in stage count, skips or naming." if stab else
                                         "- Not assessed: needs stage history to see skipped stages."]

    L += ["", "## Weekly review agenda", ""]
    wk = as_of - dt.timedelta(days=7)
    new_wk = [d for d in deals if d["created"] and wk < d["created"] <= as_of]
    moved = sum(1 for e in hist.values() for _, x in e if wk < x <= as_of)
    closed_wk = [d for d in closed_all if wk < d["close"] <= as_of]
    to_go_amt = (cov["current"]["target"] or 0) - cov["current"]["won"]
    cur_open = sorted((d for d in live if in_q(d, cq_start, cq_end)), key=lambda d: (-amt(d), d["id"]))
    swing = [d for d in cur_open if to_go_amt > 0 and amt(d) >= cfg["swing_share"] * to_go_amt][:5] or cur_open[:3]
    L += [f"1. **What changed since {wk}:** {len(new_wk)} deals created ({money(math.fsum(map(amt, new_wk)))}), "
          + (f"{moved} stage moves, " if hist else "")
          + 
          f"{sum(d['status'] == 'won' for d in closed_wk)} won and {sum(d['status'] == 'lost' for d in closed_wk)} lost."
          + ("" if snap_dates else " Week-over-week changes in amount and close date need snapshots."),
          "2. **Swing deals:** " + ("; ".join(f"{' '.join(x for x in (d['id'], d['account']) if x)} {money(amt(d))} ({d['stage']}, {d['category'] or 'no category'})"
                                              for d in swing) or "none open this quarter") + ".",
          "3. **Call vs model:** " + (f"{fcs['current']['call_basis']} {money(fcs['current']['rows'][3]['amount'] if fcs['current']['rows'][3]['amount'] is not None else fcs['current']['low'])} "
                                      f"vs model {money(fcs['current']['point'])}. Go through the commit deals listed under Forecast."
                                      if fcs["current"]["call_vs_model"] is not None else "not assessed."),
          (f"4. **Aged and pushed deals:** aged {aging['flag'] if aging['basis'] else 'not assessed'}; "
           f"pushed {slippage['flagged'] if slip_basis else 'not assessed'}. "
           + ("Take the top of `deal_risks.csv` and ask each deal's review question." if risks else "No deal has a risk reason.")),
          f"5. **Next quarter's pipeline:** {money(nq['open_pipeline'])} closing in {nxt_label}"
          + (f", {ratio(nq['total'])} of its target" if nq["total"] is not None else " (no target for it)")
          + (f" vs your {ratio(tcov)}" if tcov else "")
          + (f"; {money(nq['gap'])} more needed in {nxt_label} by week 3." if nq["gap"] else "."),
          "6. **No next step, no deal:** any deal without a dated next step with the buyer gets one this week or is closed lost."]

    L += ["", "## Recommendation candidates", "", "The agent turns these into the final recommendations (see SKILL.md).", ""]
    for r in recs:
        dec = " **(decision for you)**" if r.get("decision") else ""
        L.append(f"- **{r['when']}:** {r['what']}{dec}. Why: {r['why']}. Measure: {r['measure']}. "
                 f"Owner: {r['owner']}. Effort: {r['effort']}.")
    if not recs:
        L.append("- None triggered by the data.")
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print(json.dumps({"out": os.path.abspath(a.out), "as_of": as_of.isoformat(), "open": len(open_deals),
                      "risks": len(risks), "not_assessed": len(not_assessed)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
