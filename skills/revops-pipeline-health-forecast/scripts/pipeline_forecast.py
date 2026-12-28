#!/usr/bin/env python3
"""Check pipeline health, list deal risks and forecast the quarter several ways, from CRM exports.
Read-only: reads files, writes a report folder.

Standard library only (openpyxl for .xlsx if installed). No network.

    python3 pipeline_forecast.py --opportunities opps.csv --targets targets.csv \
        [--stage-history stage_history.csv] [--close-date-history close_dates.csv] \
        [--snapshots snapshots.csv] [--forecast-calls calls.csv] \
        [--call-calendar calendar.csv] [--field-history field_history.csv] [--actions-log actions.csv] \
        [--as-of 2026-11-30] [--fiscal-year-start 1] [--config config.json] --out pipeline-report/

Writes to --out:
  report.md               data readiness, health, coverage, forecast, risks, accuracy, stage notes,
                          weekly agenda, recommendation candidates
  deal_risks.csv          open deals with at least one risk reason, ranked by amount x risk points
  forecast.csv            each forecast method's number with its basis
  stage_conversion.csv    per-stage reach, skip share, conversion, win probability, median days, intervals
  losses_by_reason.csv    lost deals by reason (and competitor), overall and per segment, source and owner
  stage_path_diff.csv     won vs lost deals' stage moves over the same early window
  close_date_push_rate.csv  share of open deals pushed into a later month or quarter, and past due, by rep and stage
                          (only with close-date history, snapshots or a first close date)
  call_trajectory.csv     each rep's first, middle and latest call per completed quarter vs the result
  pipeline_summary.json   the numbers behind the report
  cutoff_compliance.csv, category_conversion.csv, category_rule_breaks.csv, review_actions.csv
                          forecast-call discipline, only with --call-calendar, --field-history or --actions-log

Missing inputs make the checks that need them "not assessed"; nothing is guessed.
Exit codes: 0 ok, 1 bad input.
"""

import argparse
import csv
import datetime as dt
import importlib
import importlib.util
import json
import math
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

def _beside(name):
    """A module of this folder, also when this file itself was loaded by its path."""
    try:
        return importlib.import_module(name)
    except ImportError:
        spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod


fdisc = _beside("forecast_discipline")
dates_rule = _beside("date_order")
revops_profile = _beside("revops_profile")
close_crm = _beside("close_export")

ALIASES = {
    "id": ["opportunity_id", "opp_id", "deal_id", "opportunity", "id", "hs_object_id"],
    "account": ["account", "account_name", "company", "lead_name"],
    "owner": ["owner", "opportunity_owner", "rep", "sales_rep", "hubspot_owner_id", "user_name"],
    "amount": ["amount", "arr", "acv", "deal_value", "value"],
    "currency": ["currency", "currency_code", "currencyisocode", "currency_iso_code", "deal_currency_code",
                 "deal_currency", "amount_currency", "value_currency"],
    "stage": ["stage", "stage_name", "deal_stage", "dealstage", "status_label"],
    "created": ["created_date", "created", "create_date", "created_at", "createdate", "date_created"],
    "close_date": ["close_date", "closed_date", "expected_close_date", "close", "closedate", "date_won"],
    "status": ["status", "outcome", "state", "status_type"],
    "loss_reason": ["loss_reason", "lost_reason", "closed_lost_reason", "reason"],
    "forecast_category": ["forecast_category", "forecast_category_name", "category"],
    "next_step": ["next_step", "next_steps"],
    "next_step_date": ["next_step_date", "next_step_due"],
    "last_activity": ["last_activity_date", "last_activity", "last_activity_at"],
    "segment": ["segment", "market_segment"],
    "type": ["type", "opportunity_type", "opp_type", "deal_type", "record_type", "dealtype"],
    "pricing_model": ["pricing_model", "pricing", "revenue_model", "billing_model", "price_model"],
    "committed_amount": ["committed_amount", "commit_amount", "committed_arr", "minimum_commitment",
                         "committed_value"],
    "source": ["source", "lead_source"],
    "original_close_date": ["original_close_date", "first_close_date"],
    "push_count": ["push_count", "close_date_pushes", "pushes"],
    "probability": ["probability", "stage_probability", "probability_pct"],
    "stage_entered": ["stage_entered_date", "stage_entered", "days_in_stage_start"],
    "decision_maker": ["decision_maker", "decision_maker_contact", "economic_buyer", "has_decision_maker",
                       "economic_buyer_identified"],
    "contact_role": ["contact_role", "contact_roles", "primary_contact_role", "contact_title", "primary_contact_title"],
    "next_meeting": ["next_meeting_date", "next_meeting", "next_meeting_at"],
    "competitor": ["competitor", "competitor_name", "primary_competitor", "lost_to", "lost_to_competitor"],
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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its siblings, also under python -I
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES, table='opportunities')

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
    "push_days": 30,
    "repeat_push_count": 3,
    "commit_push_count": 2,
    "commit_activity_days": 14,
    "stale_activity_days": 30,
    "commit_close_goal": 0.90,
    "commit_stage_min": 0.5,
    "rep_commit_min_n": 10,
    "accuracy_goal": 0.10,
    "accuracy_snapshot_day": 21,
    # usage-based and hybrid pricing: "usage" or "hybrid" for deals with no pricing_model value; null = seat
    "pricing_model": None,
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
    "small_sample_n": 30,
    "path_window": 3,
    "simulation_runs": 10000,
    "simulation_seed": 7,
    "tracking_signal_flag": 4.0,
    "loss_reason_min_count": 5,
    "stage_order": [],
    "lost_stage_words": ["dead", "cancelled", "canceled", "not won", "won't pursue", "abandoned"],
    # exclusions, not losses (GitLab's stage design): records that were never real deals
    "excluded_stage_words": ["duplicate", "junk", "spam", "invalid"],
    # qualified out: excluded before acceptance; with acceptance_stage set, a deal that reached it is a loss
    "unqualified_stage_words": ["unqualified", "disqualified"],
    "acceptance_stage": None,
    # sales velocity counts open deals at or past this stage (wiki: qualified opportunities); null = acceptance_stage,
    # else a stage named "Qualified", else every open deal (and the report says so)
    "qualified_stage": None,
    # an entry cohort with more than this share still open at the stage hasn't run a full cycle yet
    "cohort_open_flag": 0.2,
    "decision_maker_words": ["economic buyer", "decision maker", "ceo", "cfo", "coo", "cro", "cto", "cio", "chief",
                             "president", "vp", "vice president", "head", "director", "owner", "founder"],
    "seller_activity_words": ["sent", "scheduled", "demo", "call", "meeting", "email", "presented",
                              "delivered", "contacted"],
    "risk_points": {"out_of_quarter": 3, "pushed": 2, "repeated_push": 2, "aged_flag": 3, "aged_warn": 1,
                    "no_next_step": 2, "next_step_overdue": 1, "close_past": 2, "commit_quiet": 3,
                    "commit_weak_rate": 1, "commit_early_stage": 2, "no_decision_maker": 2,
                    "commit_no_meeting": 2, "commit_pushed": 2, "stale_activity": 1},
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


# ---------- the user's own names ----------
# Inside, a forecast category is always one of MEANINGS. The user's names only change what is read
# (columns, forecast_categories) and what is shown (category_names). These keys are optional and absent by
# default, so a run without them is unchanged. `--prep` proposes them from the user's own files.
MEANINGS = ("commit", "best case", "pipeline", "omitted", "closed")
LABEL_KEYS = ("columns", "forecast_categories", "category_names", "names")
LABELS = {"columns": {}, "forecast_categories": {}, "category_names": {}}


def cat_key(v):
    return re.sub(r"[\s_-]+", " ", (v or "").strip().lower())


def set_labels(cfg):
    LABELS["columns"] = {norm_header(k): v for k, v in (cfg.get("columns") or {}).items()}
    LABELS["forecast_categories"] = {cat_key(k): v for k, v in (cfg.get("forecast_categories") or {}).items()}
    # "names" is the pack-wide key ({"Commit": "Will close"}); category_names is this skill's own spelling
    LABELS["category_names"] = {**{cat_key(k): v for k, v in (cfg.get("names") or {}).items()},
                                **dict(cfg.get("category_names") or {})}


def check_labels(cfg):
    for k in LABEL_KEYS:
        if k in cfg and not isinstance(cfg[k], dict):
            return f"{k} must be an object"
    for head, canon in (cfg.get("columns") or {}).items():
        if canon not in ALIASES:
            return f"columns: '{head}' maps to '{canon}', which is not a field this skill reads (fields: {', '.join(sorted(ALIASES))})"
    for val, meaning in (cfg.get("forecast_categories") or {}).items():
        if meaning not in MEANINGS:
            return f"forecast_categories: '{val}' maps to '{meaning}'; use one of {', '.join(MEANINGS)}"
    seen = {}
    both = {**{cat_key(k): v for k, v in (cfg.get("names") or {}).items()}, **(cfg.get("category_names") or {})}
    for meaning, name in both.items():
        if meaning not in MEANINGS:
            return f"category_names: '{meaning}' is not a category meaning; use one of {', '.join(MEANINGS)}"
        if not isinstance(name, str) or not name.strip():
            return f"category_names: the name for '{meaning}' must be non-empty text"
        other = cat_key(name)
        if other in MEANINGS and other != meaning:
            return f"category_names: '{name}' is the standard name of another category ({other}); pick a different name"
        if other in seen:
            return f"category_names: '{name}' is used for both '{seen[other]}' and '{meaning}'"
        seen[other] = meaning
    return None


def method_name(method):
    """A forecast method as the report shows it. The method itself stays fixed: dashboards look it up."""
    return method.replace("roll-up: commit", "roll-up: " + nm("commit", "commit")) \
        .replace("roll-up: best case", "roll-up: " + nm("best case", "best case"))


def nm(meaning, default):
    """The user's name for a category meaning, or the text this report has always used at that spot."""
    return LABELS["category_names"].get(meaning, default)


POSITIVE_INTS = ("scrub_trigger", "history_quarters", "min_stage_n", "segment_min_n", "median_min_n", "push_days", "repeat_push_count", "commit_push_count",
                 "commit_activity_days", "stale_activity_days", "rep_commit_min_n", "commit_min_n", "bias_min_periods", "max_stages", "skip_min_n",
                 "source_min_n", "call_swing_min_calls", "small_sample_n", "path_window", "simulation_runs",
                 "simulation_seed", "loss_reason_min_count", "accuracy_snapshot_day")
FRACTIONS = ("commit_close_goal", "commit_stage_min", "accuracy_goal", "bias_flag", "skip_flag", "swing_share",
             "alpha", "audit_missing_share", "source_concentration", "push_reason_missing_flag", "call_swing_flag",
             "cohort_open_flag")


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
        if cfg["path_window"] < 2:
            return "path_window must be 2 or more (a transition needs two stage entries)"
        if float(cfg["tracking_signal_flag"]) <= 0:
            return "tracking_signal_flag must be positive"
        if cfg["pricing_model"] not in (None, "seat", "usage", "hybrid"):
            return "pricing_model must be null, 'seat', 'usage' or 'hybrid'"
        if cfg["acceptance_stage"] is not None and not isinstance(cfg["acceptance_stage"], str):
            return "acceptance_stage must be a stage name"
        if cfg["qualified_stage"] is not None and not isinstance(cfg["qualified_stage"], str):
            return "qualified_stage must be a stage name"
        if dates_rule.problem(cfg.get("date_order")):
            return dates_rule.problem(cfg.get("date_order"))
        for k in ("excluded_stage_words", "unqualified_stage_words"):
            if not isinstance(cfg[k], list) or not all(isinstance(w, str) for w in cfg[k]):
                return f"{k} must be a list of words"
        problem = check_labels(cfg)
        if problem:
            return problem
        problem = check_coverage_rule(cfg)
        if problem:
            return problem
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
    # The user's own column names (config "columns") win over the built-in aliases.
    chosen = {canon: h for h, canon in LABELS["columns"].items() if h in head}
    for canon, names in ALIASES.items():
        if canon in chosen:
            continue
        hit = next((n for n in names if n in head), None)
        if hit:
            chosen[canon] = hit
    try:
        data, notes = close_crm.convert(head, data, chosen, LABELS["columns"])
    except close_crm.CloseExportError as e:
        raise InputError(f"{os.path.basename(path)}: {e}")
    if stats is not None:
        stats["notes"].extend(notes)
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
    return {"parse_failures": Counter(), "mixed_date_formats": [], "date_checks": [], "date_withheld": {}, "joined": {}, "notes": [], "unmatched": {}, "encodings": {}}


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%d-%b-%Y",
                "%d-%b-%y", "%Y/%m/%d")


def detect_date_order(values):
    """(day_first, mixed) for dates like 03/04/2026 (date_order.py): day_first is True, False, or None when neither order
    has two thirds of the dates that are real one way only. No evidence reads month first."""
    day_n, month_n = dates_rule.votes(values)
    order = dates_rule.decide(day_n, month_n)
    return (None if order is None else order == "dmy"), bool(day_n and month_n)


def file_date_order(rows, fields, label, stats, needed=None):
    """One day/month order for the whole file: the config's date_order, else its own dates, else the other files'
    (stats["other_files"]), else month first. Returns True for day first; what the reader must know goes to
    stats["date_checks"]."""
    c = dates_rule.settle(rows, dates_rule.check(rows, fields, label, stats.get("stated_order") or "auto", needed=needed,
                                                 others=stats.get("other_files")))
    dates_rule.drop(rows, c)
    for r in rows if c["columns_withheld"] else []:
        r["_cols"] = r.get("_cols", set()) - set(c["columns_withheld"])
    if c["day_votes"] and c["month_votes"]:
        stats["mixed_date_formats"].append(label)
    if c["note"]:
        stats["date_checks"].append(c)
    stats["date_withheld"][label] = c["withhold"]
    return c["order"] == "dmy"


DATE_WORDS = (   # date_order's notes name the setting, for whoever runs this; a report's reader gets the question instead
    (r'Set "\w+" in the config to "dmy" \(day first\) or "mdy" \(month first\), or export', "Say which comes first, the day or the month, or export"),
    (r'If that is wrong, set "\w+" in the config\.', "If that is wrong, say which comes first, the day or the month."),
    (r"\(as set in the config\)", "(the order you gave)"),
    (r'The columns may be written in different orders: "\w+": "auto" reads each its own way\.',
     "The columns may be written in different orders: if so, ask for each to be read its own way."))


def plain_dates(text):
    for pattern, words in DATE_WORDS:
        text = re.sub(pattern, words, text)
    return text


def undecided_note(label, stats):
    """Why a file's totals are withheld, or None: too many of its dates have two readings and no file settles them."""
    c = next((x for x in stats["date_checks"] if x["file"] == label and x["withhold"]), None)
    return c and f"{label.replace('_', ' ')}: not assessed, the dates can't be read. {c['note']}"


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
        return dates_rule.reading(f"{a}/{b}/{y}", None if day_first is None else "dmy" if day_first else "mdy")
    for fmt in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


# Amounts are read one way across the pack: '.' is the decimal point and ',' groups thousands. A value that
# could mean two different numbers (a comma decimal, or '€1.200' / 'GBP 1.200' where a currency mark makes
# '.' look like a thousands separator) is not read, so it is counted as unread instead of becoming a number
# a thousand times too small. A bare '1.200' has no such mark and is read as 1.2. Accounting negatives
# '(1,200)', a Unicode minus, currency symbols and ISO codes, a trailing '%', and Excel's '1.2E+06' are read.
AMOUNT_NUMBER = re.compile(r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?|[-+]?\.\d+(?:[eE][-+]?\d+)?")
CURRENCY_CODES = ("AED AUD BRL CAD CHF CNY CZK DKK EUR GBP HKD HUF ILS INR JPY KRW MXN NOK NZD PLN RON SAR SEK "
                  "SGD TRY USD ZAR")
# Any other ISO 4217-style code in capitals ('THB 1,200', '1200 IDR') is read too; the list above is also read in
# lower case. Capitalised words that are not currencies ('NET 30', 'DUE 15') are not codes.
NOT_CURRENCY = ("NET", "DUE", "EOM", "QTY", "PCS", "FTE", "TBD", "TBC", "ARR", "MRR", "ACV", "TCV", "YOY", "QOQ")
_CODE = ("(?:(?i:" + "|".join(CURRENCY_CODES.split()) + ")|(?!(?:" + "|".join(NOT_CURRENCY) + r")\b)[A-Z]{3})")
MONEY_MARKS = re.compile(r"(?:(?P<pre_code>" + _CODE + r")\s*|(?P<pre_sym>[$€£¥₩])\s*)?(?P<core>.*?)"
                         r"(?:\s*(?P<post_code>" + _CODE + r")|\s*(?P<post_sym>[$€£¥₩]))?")
DOT_GROUPING = re.compile(r"[-+]?[1-9]\d{0,2}(?:\.\d{3})+")


def plain_number(v):
    """A number from '1,200.50', '$1,200', 'USD 900', '(1,200)', '−50', '12%' or '1.2E+06'; None when the
    text is empty, not a number, or ambiguous ('1.200,50', '1,20', '€1.200', '1.5k', 'Net 30')."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    s = str(v).strip().replace("−", "-").replace(" ", " ").replace("_", "")
    neg = len(s) > 1 and s[0] == "(" and s[-1] == ")"
    if neg:
        s = s[1:-1].strip()
    sign = ""
    if s[:1] in ("+", "-"):
        sign, s = s[0], s[1:].strip()
        if neg:
            return None
    mm = MONEY_MARKS.fullmatch(s)
    if mm is None:                     # e.g. a line break inside the cell: a note, not an amount
        return None
    core = mm.group("core").strip()
    if core.endswith("%"):
        core = core[:-1].strip()
    marked = any(mm.group(g) for g in ("pre_code", "pre_sym", "post_code", "post_sym"))
    if marked and DOT_GROUPING.fullmatch(core):
        return None
    if not core or not AMOUNT_NUMBER.fullmatch(core):
        return None
    if sign and core[0] in "+-":
        return None
    x = float(core.replace(",", ""))
    if not math.isfinite(x):
        return None
    if sign == "-":
        x = -x
    x = -x if neg else x
    return x + 0.0                     # '(0)' is 0.0, not -0.0


# A$, US$ and the other prefixed dollars the renewals skill reads; other letters before $ stay and fail to read
PREFIXED_DOLLAR = re.compile(r"(?i)(?<![A-Za-z])(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$")


def to_num(v):
    """A number with '.' as the decimal point and optional ',' thousands, after a currency sign or code (A$, US$ and
    the other prefixed dollars the renewals skill reads; ZZ$ is not one). Comma decimals, space thousands
    and suffixes like 'k' are ambiguous, so they return None (a parse failure), never a guess."""
    if isinstance(v, str):
        v = PREFIXED_DOLLAR.sub("$", v)   # 'A$1,200' and 'MX$900' read like '$1,200' and '$900'
    return plain_number(v)


def parse_dates(rows, field, label, stats, day_first="auto"):
    if day_first == "auto":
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


HUBSPOT_CLOSED = re.compile(r"\bclosed(won|lost)\b")   # HubSpot's internal stage names


NOT_WON = re.compile(r"\b(closed ?)?(not ?won|unwon)\b")


def _text(s):
    t = re.sub(r"[\s_\-/]+", " ", (s or "").strip().lower())
    return HUBSPOT_CLOSED.sub(r"closed \1", NOT_WON.sub("not won", t))


def is_won_text(s):
    """'won' as a whole word, not in 'not won' or "won't"."""
    return bool(WON.search(_text(s)))


def is_lost_text(s, cfg=None):
    t = _text(s)
    words = CORE_LOST + list((cfg or DEFAULT_CONFIG)["lost_stage_words"])
    return any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in words)


def exclusion_kind(s, cfg=None):
    """'not a deal' (duplicate, junk ...), 'unqualified' (unqualified, disqualified) or None."""
    t = _text(s)
    if not t:
        return None
    cfg = cfg or DEFAULT_CONFIG
    for kind, key in (("not a deal", "excluded_stage_words"), ("unqualified", "unqualified_stage_words")):
        if any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in cfg.get(key) or []):
            return kind
    return None


def is_exit_stage(name, cfg=None):
    """A stage that ends a deal (won, lost, disqualified, duplicate, closed ...): never part of the funnel."""
    return is_won_text(name) or is_lost_text(name, cfg) or bool(exclusion_kind(name, cfg)) or \
        bool(re.search(r"\bclosed\b", _text(name)))


def norm_status(status, stage, reason, cfg=None):
    """(won|lost|open|excluded, no_decision, recognised). Status wins; a blank status falls back to the stage
    name. Duplicate, junk and unqualified records are 'excluded': not deals, so neither wins nor losses."""
    st, nd, ok = _norm_status(status, stage, reason, cfg)
    if st == "won":
        return st, nd, ok
    # a loss reason excludes only with a never-a-deal word: "Unqualified - no budget" on a lost deal is a real loss
    if exclusion_kind(status, cfg) or (st == "lost" and (exclusion_kind(stage, cfg)
                                                        or exclusion_kind(reason, cfg) == "not a deal")) \
            or (st == "open" and not _text(status) and exclusion_kind(stage, cfg)):
        return "excluded", False, True
    return st, nd, ok


def deal_exclusion(status, stage, reason, cfg=None):
    """The exclusion kind of an excluded deal: 'not a deal' wins over 'unqualified'."""
    kinds = {exclusion_kind(x, cfg) for x in (status, stage)} | ({"not a deal"} if exclusion_kind(reason, cfg) == "not a deal"
                                                                 else set())
    kinds -= {None}
    return "not a deal" if "not a deal" in kinds else "unqualified" if kinds else None


def _norm_status(status, stage, reason, cfg=None):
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


STANDARD_CATEGORIES = {"commit": "commit", "committed": "commit", "best case": "best case", "bestcase": "best case",
                       "upside": "best case", "most likely": "best case", "pipeline": "pipeline",
                       "omitted": "omitted", "omit": "omitted", "closed": "closed", "closed won": "closed",
                       "won": "closed"}
NEGATED = re.compile(r"\b(un|non|not|no)\s?commit", re.I)


def guess_category(s):
    """(meaning, how) for a normalised category value without a config entry. how is 'standard' for a
    standard name, 'guess' for a word match, or None when the value is left as its own category."""
    if s in STANDARD_CATEGORIES:
        return STANDARD_CATEGORIES[s], "standard"
    if "commit" in s and not NEGATED.search(s):   # "Uncommitted" and "Non-commit" are not Commit
        return "commit", "guess"
    if "best" in s or "upside" in s or "most likely" in s:
        return "best case", "guess"
    if "omit" in s:
        return "omitted", "guess"
    if "closed" in s or s == "won":
        return "closed", "guess"
    if "pipe" in s:
        return "pipeline", "guess"
    return s, None


def norm_category(c):
    s = cat_key(c)
    if not s:
        return ""
    if s in LABELS["forecast_categories"]:
        return LABELS["forecast_categories"][s]
    return guess_category(s)[0]


OPP_DATES = ("created", "close_date", "original_close_date", "next_step_date", "last_activity", "stage_entered",
             "next_meeting")


def load_deals(rows, cfg, stats):
    day_first = file_date_order(rows, OPP_DATES, "opportunities", stats, needed=("created", "close_date"))
    if undecided_note("opportunities", stats) and stats["date_checks"][-1]["columns_withheld"] != ["created"]:
        # every total here rests on the close dates; without created dates the rest still stands
        raise InputError(undecided_note("opportunities", stats))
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
            "segment": r.get("segment", ""), "type": r.get("type", ""), "source": r.get("source", ""), "amount": amount[i],
            "stage": r.get("stage", ""), "status": status, "no_decision": nd,
            "category": norm_category(r.get("forecast_category")), "created": dates["created"][i],
            "close": dates["close_date"][i], "original_close": dates["original_close_date"][i],
            "push_count": None if pushes[i] is None else int(pushes[i]), "next_step": r.get("next_step", ""),
            "next_step_date": dates["next_step_date"][i], "last_activity": dates["last_activity"][i],
            "probability": prob[i], "stage_entered": dates["stage_entered"][i],
            "contact_role": r.get("contact_role", ""), "decision_maker": r.get("decision_maker", ""),
            "next_meeting": dates["next_meeting"][i], "loss_reason": r.get("loss_reason", ""),
            "competitor": r.get("competitor", ""),
            "exclusion": deal_exclusion(r.get("status"), r.get("stage"), r.get("loss_reason"), cfg)
            if status == "excluded" else None})
        if _text(r.get("status")) in ("", "closed") and status == "lost" and not is_lost_text(r.get("stage"), cfg) \
                and not NO_DECISION.search(r.get("stage") or "") and _text(r.get("stage")) in ("closed", ""):
            bare_closed += 1
    stats["usage"] = usage_lens(rows, deals, cfg, stats)
    stats["unknown_status"] = unknown
    if bare_closed:
        stats["notes"].append(f'{bare_closed} deals say only "Closed", with no won or lost outcome; they are counted as lost.')
    return deals


def pricing_kind(v):
    t = _text(v)
    return "hybrid" if "hybrid" in t else "usage" if re.search(r"usage|consumption|metered|pay as you go", t) else \
        "seat" if t else None


def usage_lens(rows, deals, cfg, stats):
    """Usage-based and hybrid deals count only their committed amount toward coverage and the forecast: a signed
    commitment is bookings, expected consumption is not (RevOps Impact; wiki usage-forecast-as-bookings).
    Rewrites the deal amount in place and returns the summary block, or None when no deal is usage-priced."""
    committed = parse_nums(rows, "committed_amount", "opportunities.committed_amount", stats)
    default = pricing_kind(cfg.get("pricing_model"))
    n = missing = 0
    left = total = 0.0
    for r, d, c in zip(rows, deals, committed):
        kind = pricing_kind(r.get("pricing_model")) or default
        if kind not in ("usage", "hybrid"):
            continue
        n += 1
        d["pricing_model"] = kind
        if c is None:
            missing += 1
            continue
        expected = d["amount"] or 0.0
        d["expected_amount"], d["amount"] = expected, c
        total += c
        left += max(0.0, expected - c)
    if not n:
        return None
    return {"usage_deals": n, "committed_total": round(total, 2), "consumption_left_out": round(left, 2),
            "missing_committed": missing}


def by_amount(deals, oid):
    """The deal's own (committed) amount, for a usage snapshot row whose expected amount was zero."""
    return next((amt(d) for d in deals if d["id"] == oid), 0.0)


def is_stale(d, as_of, cfg):
    """No activity in stale_activity_days (an activity date after the as-of date is unknown, never stale)."""
    if d.get("activity_unknown"):
        return False
    return not d["last_activity"] or (as_of - d["last_activity"]).days > cfg["stale_activity_days"]


def amt(d):
    return d["amount"] or 0.0


# ---------- fiscal quarters ----------

def add_months(d, n):
    y, m0 = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m0 + 1, 1)


def fiscal_quarter(day, fy_start):
    """(label, start, end): 2026-Q1 for calendar quarters, FY2027-Q1 when the fiscal year starts in another month (named
    for the calendar year in which it ends, as in the other skills)."""
    start_year = day.year if day.month >= fy_start else day.year - 1
    fy = start_year if fy_start == 1 else start_year + 1
    q = (day.month - fy_start) % 12 // 3 + 1
    start = add_months(dt.date(start_year, fy_start, 1), 3 * (q - 1))
    end = add_months(start, 3) - dt.timedelta(days=1)
    return f"{'' if fy_start == 1 else 'FY'}{fy}-Q{q}", start, end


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

def apply_exclusions(deals, hist, order, cfg):
    """Take excluded records out of every rate and of open pipeline. With acceptance_stage set and stage
    history, an Unqualified/Disqualified deal that had reached that stage (or a later one) is a loss, as
    GitLab allows Unqualified only before acceptance. Returns (deals kept, summary)."""
    acc = cfg.get("acceptance_stage")
    idx = {s_: i for i, s_ in enumerate(order or [])}
    kept, out = [], Counter()
    for d in deals:
        if d["status"] != "excluded":
            kept.append(d)
            continue
        entries = hist.get(d["id"]) or []
        if d.get("exclusion") == "unqualified" and acc in idx and \
                any(s_ in idx and idx[s_] >= idx[acc] for s_, _ in entries):
            d["status"] = "lost"
            d["after_acceptance"] = True
            out["after_acceptance_counted_lost"] += 1
            kept.append(d)
            continue
        out["excluded"] += 1
        out["excluded_" + ("not_a_deal" if d.get("exclusion") == "not a deal" else "unqualified")] += 1
    info = {"excluded": out["excluded"], "not_a_deal": out["excluded_not_a_deal"],
            "unqualified": out["excluded_unqualified"],
            "after_acceptance_counted_lost": out["after_acceptance_counted_lost"],
            "acceptance_stage": acc if acc in idx else None,
            "acceptance_stage_unknown": bool(acc) and acc not in idx,
            "open_stage_values": dict(sorted(Counter(d["stage"] or "(blank)" for d in kept
                                                     if d["status"] == "open").items()))}
    return kept, info


def accepted_on(entries, order, stage):
    """The day a deal was accepted: its first entry to the acceptance stage or any later one. None when it never
    got that far (the wiki starts the sales cycle at a stamped acceptance date, so nothing stands in for it)."""
    idx = {s_: i for i, s_ in enumerate(order or [])}
    if stage not in idx:
        return None
    days = [day for s_, day in entries if s_ in idx and idx[s_] >= idx[stage]]
    return min(days) if days else None


def sales_cycle(closed, hist, order, cfg):
    """Median days to close for won and for lost deals (wiki metrics/sales-cycle-length.md). The clock starts at
    acceptance when acceptance_stage is set and stage history is given, else at the created date. Sets d["cycle"]."""
    acc = cfg.get("acceptance_stage")
    on = bool(hist) and acc in (order or [])
    out = {"start": f"entry to {acc} or a later stage" if on else "created date"}
    for d in closed:
        start = accepted_on(hist.get(d["id"], []), order, acc) if on else d["created"]
        d["cycle"] = (d["close"] - start).days if start and d["close"] else None
    for st in ("won", "lost"):
        ds = [d for d in closed if d["status"] == st]
        got = [d["cycle"] for d in ds if d["cycle"] is not None]
        born = [(d["close"] - d["created"]).days for d in ds if d["created"] and d["close"]]
        out.update({f"{st}_median": statistics.median(got) if got else None, f"{st}_n": len(got),
                    f"{st}_without_start": len(ds) - len(got), f"{st}_same_day": sum(1 for x in got if x == 0),
                    f"{st}_median_from_created": statistics.median(born) if born else None})
    return out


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
    return seen, "file order (unknown: say what order your stages run in)"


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
            "won": won[s], "win_probability": round(won[s] / reached[s], 3) if reached[s] else None,
            "trusted": reached[s] >= cfg["min_stage_n"]})
        conv = ci(reached[nxt], reached[s]) if nxt else (None, None)
        winp = ci(won[s], reached[s])
        rows[-1].update({"conversion_n": reached[s] if nxt else None, "conversion_low": conv[0], "conversion_high": conv[1],
                         "win_probability_low": winp[0], "win_probability_high": winp[1],
                         "small_sample": reached[s] < cfg["small_sample_n"]})
    return rows


def entry_cohorts(hist, deals_by_id, order, start, end, cfg):
    """The wiki's cohort view of stage conversion (metrics/opportunity-stage-conversion.md): per stage, the deals that
    reached it (entered it or a later stage, so a skipped stage is passed on the day of the later entry) on a day in
    [start, end), followed to the as-of date whatever their close date. advanced = reached a later stage; open = still
    open without having advanced; by value uses each deal's current amount."""
    idx = {s_: i for i, s_ in enumerate(order)}
    n = len(order)
    cnt = {k: [0] * n for k in ("entered", "advanced", "open", "won", "lost")}
    val = {k: [0.0] * n for k in ("entered", "advanced")}
    for oid, entries in hist.items():
        d = deals_by_id.get(oid)
        if not d or d["status"] not in ("won", "lost", "open"):
            continue
        got = [(idx[s_], day) for s_, day in entries if s_ in idx]
        if not got:
            continue
        top = max(i for i, _ in got)
        for i in range(top + 1):
            day = min(x for j, x in got if j >= i)
            if not start <= day < end:
                continue
            a = amt(d)
            cnt["entered"][i] += 1
            val["entered"][i] += a
            if i < top:
                cnt["advanced"][i] += 1
                val["advanced"][i] += a
            else:
                cnt[d["status"]][i] += 1
    rows = []
    for i, s_ in enumerate(order):
        e, adv, op = cnt["entered"][i], cnt["advanced"][i], cnt["open"][i]
        last = i + 1 == n
        lo, hi = ci(adv, e) if e and not last else (None, None)
        rows.append({"order": i + 1, "stage": s_, "entered": e, "advanced": None if last else adv, "open": op,
                     "won_without_advancing": cnt["won"][i], "lost_without_advancing": cnt["lost"][i],
                     "conversion": round(adv / e, 3) if e and not last else None,
                     "conversion_low": lo, "conversion_high": hi,
                     "conversion_value": round(val["advanced"][i] / val["entered"][i], 3)
                     if val["entered"][i] and not last else None,
                     "entered_amount": val["entered"][i], "advanced_amount": None if last else val["advanced"][i],
                     "open_share": round(op / e, 3) if e else None,
                     "maturing": bool(e) and op / e > cfg["cohort_open_flag"],
                     "small_sample": e < cfg["small_sample_n"]})
    return rows


def qualified_cut(cfg, order):
    """The stage from which an open deal counts as qualified for sales velocity, and where that came from."""
    for key, source in (("qualified_stage", "setting"), ("acceptance_stage", "acceptance stage")):
        if cfg.get(key) and cfg[key] in order:
            return cfg[key], source
    named = [s_ for s_ in order if re.search(r"(?<![a-z])qualif", _text(s_)) and not re.search(r"(un|dis|pre)\s*qualif", _text(s_))]
    return (named[0], "stage name") if len(named) == 1 else (None, None)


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


def km_quantiles(obs):
    """Kaplan-Meier (product-limit) estimate from [(days, event)], event False = still open (censored).
    median / p75: the first day the share not yet done falls to 50% / 25%; None when not reached."""
    out = {"n": len(obs), "events": sum(1 for _, e in obs if e), "censored": sum(1 for _, e in obs if not e),
           "median": None, "p75": None}
    at_risk, surv = len(obs), 1.0
    by_day = defaultdict(lambda: [0, 0])
    for t, e in obs:
        by_day[t][0 if e else 1] += 1
    for t in sorted(by_day):
        done, cens = by_day[t]
        if done:
            surv *= 1 - done / at_risk
            if out["median"] is None and surv <= 0.5:
                out["median"] = t
            if out["p75"] is None and surv <= 0.25:
                out["p75"] = t
        at_risk -= done + cens
    return out


def stage_time_km(hist, deals_by_id, as_of):
    """{stage: km_quantiles} over every visit: a visit ends at the next stage entry or a closed deal's close
    date; an open deal's current visit is censored at the as-of date."""
    obs = defaultdict(list)
    for oid, entries in hist.items():
        d = deals_by_id.get(oid)
        if not d:
            continue
        seq = [e for i, e in enumerate(entries) if i == 0 or e[0] != entries[i - 1][0]]
        for i, (s, start) in enumerate(seq):
            if i + 1 < len(seq):
                obs[s].append(((seq[i + 1][1] - start).days, True))
            elif d["status"] != "open" and d["close"] and d["close"] >= start:
                obs[s].append(((d["close"] - start).days, True))
            elif d["status"] == "open" and as_of >= start:
                obs[s].append(((as_of - start).days, False))
    return {s: km_quantiles(v) for s, v in obs.items()}


def aging_level(days, median, cfg):
    if days is None or not median:
        return ""
    r = days / median
    return "flag" if r >= cfg["aging_flag"] else "warn" if r >= cfg["aging_warn"] else ""


# ---------- metrics ----------

def wilson(x, n, z=1.96):
    """95% Wilson score interval for x successes in n trials; None when n is 0."""
    if not n:
        return None
    p = x / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def ci(x, n):
    """(low, high) of the Wilson interval, rounded for output; (None, None) when n is 0."""
    w = wilson(x, n)
    return (round(w[0], 4), round(w[1], 4)) if w else (None, None)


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
    sizes = {"narrow": len(won) + len(lost), "broad": len(won) + len(lost) + len(nd) if nd_known else None}
    for k in ("narrow", "broad", "used"):
        n = sizes[basis if k == "used" else k]
        out[k + "_n"] = n
        out[k + "_low"], out[k + "_high"] = ci(len(won), n or 0)
    out["used_small_sample"] = (out["used_n"] or 0) < cfg["small_sample_n"]
    return out


def id_key(v):
    """An ID to join on. Salesforce writes the same record as 15 characters or as 18, where the last 3 only check the
    upper case of the first 15: an 18-character ID whose check holds is joined on its first 15."""
    s = str(v or "").strip()
    if re.fullmatch(r"[A-Za-z0-9]{18}", s):
        tail = "".join("ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"[sum(1 << k for k, ch in enumerate(s[i:i + 5]) if "A" <= ch <= "Z")]
                       for i in (0, 5, 10))
        if s[15:].upper() == tail:
            return s[:15]
    return s


def join_ids(rows, ids, label, stats):
    """Write each row's ID the way the opportunity export does, and record the share of rows that join it. ids: {id_key:
    ID in the export}."""
    n = hit = 0
    for r in rows:
        if r.get("id"):
            n += 1
            own = ids.get(id_key(r["id"]))
            hit += own is not None
            r["id"] = own or r["id"]
    if n:
        stats["joined"][label] = {"rows": n, "matched": hit, "matched_share": round(hit / n, 4)}


JOIN_MIN = 0.9   # [pack default] below this share of a snapshot's pipeline found in the export, it isn't used


def joined_share(snap, ids):
    """Share of a snapshot's open pipeline value (of its rows when it has no value) whose deals are in the export."""
    rows = [(k, r) for k, r in snap.items() if r["status"] == "open"] or list(snap.items())
    total = math.fsum(r["amount"] for _k, r in rows)
    if total <= 0:
        return sum(k in ids for k, _r in rows) / len(rows) if rows else 1.0
    return math.fsum(r["amount"] for k, r in rows if k in ids) / total


def in_quarter_open(snap, qs, qe):
    """{id: row} of the deals open in a snapshot with a close date in the quarter: the pipeline at a fixed point."""
    return {k: r for k, r in snap.items()
            if r["status"] == "open" and r["close"] and qs <= r["close"] <= qe and r["category"] != "omitted"}


def fixed_point_conversion(snap, s0, qs, qe, by_id, won_deals):
    """What became of the pipeline open at a fixed point: the share of its value that closed won by quarter end
    (wiki metrics/pipeline-coverage.md), at the snapshot's amounts on both sides. Wins of the quarter that were not in
    it are given apart: created after the snapshot, pulled in from a later quarter, or won before it. None when the
    snapshot holds no pipeline for the quarter. won_deals: deals closed won in the quarter."""
    rows = in_quarter_open(snap, qs, qe)
    pipe = math.fsum(r["amount"] for r in rows.values())
    if not pipe:
        return None
    hit = [k for k in rows if k in by_id and by_id[k]["status"] == "won" and by_id[k]["close"]
           and qs <= by_id[k]["close"] <= qe]
    rest = [d for d in won_deals if d["id"] not in rows]
    parts = {"late": 0.0, "before": 0.0, "pulled": 0.0}
    for d in rest:
        parts["late" if d["created"] and d["created"] > s0 else "before" if d["close"] <= s0 else "pulled"] += amt(d)
    if rest and not any(d["created"] for d in by_id.values()):      # created later or pulled in can't be told apart
        parts["late"] = parts["pulled"] = None
    kept = math.fsum(rows[k]["amount"] for k in hit)
    total = math.fsum(map(amt, won_deals))
    return {"pipeline": pipe, "won": total, "won_from_pipeline": kept, "conversion": kept / pipe,
            "won_created_later": parts["late"], "won_before_snapshot": parts["before"], "won_pulled_in": parts["pulled"],
            "bookings_to_pipeline": total / pipe}


def deals_behind_call(f):
    """Which deal list speaks to the gap between the call and the model: below the model, the open deals the model
    counts on outside commit; otherwise the commit deals most likely to fall short. None when that list is empty."""
    key = "model_deals" if (f.get("call_vs_model") or 0) < 0 else "gap_drivers"
    return key if f.get(key) else None


def target_coverage(conversion):
    return 1 / conversion if conversion else None


def coverage(target, won, open_pipe, target_cov):
    out = {"target": target, "won": won, "open_pipeline": open_pipe, "total": None, "to_go": None,
           "target_met": False, "target_coverage": target_cov, "needed_pipeline": None, "gap": None,
           "won_plus_open": None}
    if not target:
        return out
    to_go = target - won
    out["total"] = open_pipe / target          # open coverage (the key keeps its old name)
    out["won_plus_open"] = (won + open_pipe) / target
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


# ---------- a stated coverage rule (optional) ----------
# The company's own rule (--coverage-target, or coverage_target / coverage_target_by_segment in the config) is
# compared with the coverage each segment's own history implies. Absent by default (not in DEFAULT_CONFIG), so
# a run without it is unchanged. Wiki: failure-modes/fixed-coverage-rule.md and metrics/pipeline-coverage.md.
COVERAGE_RULE_TOLERANCE = 0.25   # [pack default] a stated multiple more than 25% off the implied one differs


def _positive_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def check_coverage_rule(cfg):
    if "coverage_target" in cfg and cfg["coverage_target"] is not None and not _positive_number(cfg["coverage_target"]):
        return "coverage_target must be a positive number (the multiple you hold pipeline to, e.g. 3)"
    seg = cfg.get("coverage_target_by_segment")
    if seg is not None and (not isinstance(seg, dict) or not all(_positive_number(v) for v in seg.values())):
        return "coverage_target_by_segment must map each segment to a positive multiple, e.g. {\"Enterprise\": 4}"
    tol = cfg.get("coverage_rule_tolerance")
    if tol is not None and (not _positive_number(tol) or tol >= 1):
        return "coverage_rule_tolerance must be a fraction between 0 and 1"
    return None


def coverage_rule(cfg, team_conv, team_basis, team_why, closed, closed_all, snaps, week3_snaps, by_id, segments, nd_known):
    """None without a stated rule. Otherwise one row for the team (when coverage_target is set) and one per
    segment that a rule applies to (its own coverage_target_by_segment value, else coverage_target), each with
    the stated multiple, the multiple its own history implies (1 / the share of week-3 pipeline that closed won
    where snapshots allow, else 1 / win rate by value) and a verdict. 'differs' lists the rows more than the tolerance apart."""
    team = cfg.get("coverage_target")
    by_seg = cfg.get("coverage_target_by_segment") or {}
    if team is None and not by_seg:
        return None
    tol = cfg.get("coverage_rule_tolerance") or COVERAGE_RULE_TOLERANCE
    min_n = cfg["segment_min_n"]

    def judge(scope, stated, source, conv, basis, n, why=None):
        row = {"scope": scope, "stated": stated, "stated_source": source, "implied": None, "basis": basis,
               "closed_n": n, "difference": None, "verdict": "not assessed", "why": why}
        if why is None and conv:
            implied = 1 / conv
            diff = stated / implied - 1
            row.update(implied=round(implied, 4), difference=round(diff, 4),
                       verdict="in line" if abs(diff) <= tol + 1e-9 else
                       "above what its own history implies" if diff > 0 else "below what its own history implies")
        elif why is None:
            row["why"] = "nothing won: " + ("0% of its week-3 pipeline" if "week-3" in basis else "no won value in its closed history")
        return row

    rows = []
    if team is not None:
        rows.append(judge("all", team, "coverage_target", team_conv, team_basis or "", len(closed),
                          None if team_conv else team_why))
    for seg in segments:
        stated = by_seg.get(seg, team)
        if stated is None:
            continue
        cl = [d for d in closed if d["segment"] == seg]
        src = "coverage_target_by_segment" if seg in by_seg else "coverage_target"
        if len(cl) < min_n:
            rows.append(judge(seg, stated, src, None, "", len(cl),
                              f"fewer than {min_n} closed deals in this segment"))
            continue
        quarters = []
        for qs, qe, s0 in week3_snaps:
            row = fixed_point_conversion(
                {k: r for k, r in snaps[s0].items() if k in by_id and by_id[k]["segment"] == seg}, s0, qs, qe, by_id,
                [d for d in closed_all if d["status"] == "won" and d["segment"] == seg and qs <= d["close"] <= qe])
            if row:
                quarters.append(row["conversion"])
        if quarters:
            conv = statistics.mean(quarters)
            basis = f"week-3 pipeline conversion, mean of {len(quarters)} quarter(s)"
        else:
            conv = win_rates(cl, cfg, nd_known)["used_value"]
            basis = ("win rate by value, the fallback when there are no week-3 snapshots (1 / win rate leaves out "
                     "slipped deals, so read it as indicative)")
        rows.append(judge(seg, stated, src, conv, basis, len(cl)))
    assessed = sum(1 for r in rows if r["verdict"] != "not assessed")
    return {"tolerance": tol, "tolerance_source": "config" if cfg.get("coverage_rule_tolerance") else "pack default",
            "rows": rows, "differs": [r for r in rows if r["verdict"].startswith(("above", "below"))],
            "assessed": assessed or None, "segments_not_found": sorted(k for k in by_seg if k not in segments),
            "method": "implied coverage = 1 / the share of week-3 pipeline that closed won in past quarters "
                      "(else 1 / win rate by value); wiki failure-modes/fixed-coverage-rule.md, metrics/pipeline-coverage.md"}


def coverage_rule_report(cr):
    L = ["", "## Stated coverage rule", "",
         "Your stated coverage multiple against the coverage each scope's own history implies: 1 / the share of "
         "week-3 pipeline that closed won in past quarters, or 1 / win rate by value without snapshots. The RevOps "
         "wiki (pages Fixed coverage rule and Pipeline coverage) sets coverage from that history, separately by segment, rather than one fixed multiple such as 3x. A stated multiple more than "
         f"{cr['tolerance']:.0%} off the implied one is flagged "
         f"[{'your setting' if cr['tolerance_source'] == 'config' else cr['tolerance_source']}].", "",
         "| Scope | Stated | Implied by own history | Difference | Verdict | Basis |", "|---|---|---|---|---|---|"]
    for r in cr["rows"]:
        diff = "-" if r["difference"] is None else f"{r['difference']:+.0%}"
        verdict = r["verdict"] + (f" ({r['why']})" if r["why"] else "")
        L.append(f"| {r['scope']} | {ratio(r['stated'])} | {ratio(r['implied'])} | {diff} | {verdict} | "
                 f"{r['basis'] or '-'} |")
    if cr["differs"]:
        L += ["", "- **" + "; ".join(f"{r['scope']}: {ratio(r['stated'])} stated vs {ratio(r['implied'])} implied"
                                     for r in cr["differs"]) + "**. Below the implied multiple, plans end up short; "
              "above it, they are padded or the pipeline needs cleaning before anyone asks for more."]
    if cr["segments_not_found"]:
        L.append("- Segments in the rule but not in the data: " + ", ".join(cr["segments_not_found"]) + ".")
    return L


def velocity(n_open, avg_won, win_rate, cycle_days):
    if not (n_open and avg_won and win_rate and cycle_days):
        return None
    return n_open * avg_won * win_rate / cycle_days


def net_new(deals, labels, fy):
    """Created, lost and net per quarter; created and net are None when no deal has a created date."""
    rows, dated = [], any(d["created"] for d in deals) or not deals
    for lab in labels:
        _, qs, qe = quarter_from_label(lab, fy)
        created = math.fsum(amt(d) for d in deals if d["created"] and qs <= d["created"] <= qe) if dated else None
        removed = math.fsum(amt(d) for d in deals if d["status"] == "lost" and d["close"] and qs <= d["close"] <= qe)
        rows.append({"quarter": lab, "created": created, "removed": removed, "net": None if created is None else created - removed})
    return rows


def slip(first_close, close, pushes, cfg, fy):
    if not first_close or not close:
        return None
    days = (close - first_close).days
    out_q = close > first_close and fiscal_quarter(close, fy)[0] != fiscal_quarter(first_close, fy)[0]
    later_month = close > first_close and (close.year, close.month) != (first_close.year, first_close.month)
    return {"days": days, "out_of_quarter": out_q, "pushes": pushes, "later_month": later_month,
            "flagged": days >= cfg["push_days"] or out_q or later_month,
            "repeated": pushes is not None and pushes >= cfg["repeat_push_count"]}


FIRST_SNAPSHOT_DAYS = 31   # [pack default] a snapshot this soon after creation shows the first close date set
PUSH_RATE_HEAD = ["scope", "group", "open_deals", "pushed_later_period", "push_rate", "past_due", "past_due_rate",
                  "pushes", "pushes_per_deal", "first_date_unknown"]


def push_rates(open_deals, as_of, groups):
    """Wiki metrics/close-date-push-rate.md, over all open deals: the share whose close date is now in a later month
    or quarter than the first one set, the share whose close date has passed, and pushes per deal; then by group.
    A deal with no first close date can't be seen to have moved: it stays in the denominator and is counted, so the
    push rate is then a floor."""
    def row(scope, group, ds):
        # a move to a later period that was seen counts even when the first date of all is not known
        known = [d for d in ds if d["slip"] and (d["first_close_known"] or d["slip"]["later_month"] or
                                                 d["slip"]["out_of_quarter"])]
        counted = [d["slip"]["pushes"] for d in ds if d["slip"] and d["slip"]["pushes"] is not None]
        moved = sum(1 for d in known if d["slip"]["later_month"] or d["slip"]["out_of_quarter"])
        late = sum(1 for d in ds if d["close"] and d["close"] < as_of)
        return {"scope": scope, "group": group, "open_deals": len(ds), "pushed_later_period": moved if known else None,
                "push_rate": round(moved / len(ds), 4) if known else None, "past_due": late,
                "past_due_rate": round(late / len(ds), 4), "pushes": sum(counted) if counted else None,
                "pushes_per_deal": round(sum(counted) / len(counted), 2) if counted else None,
                "first_date_unknown": len(ds) - len(known)}
    if not open_deals:
        return []
    rows = [row("all", "all", open_deals)]
    for scope, key in groups:
        for g in sorted({d[key] or "(blank)" for d in open_deals}):
            rows.append(row(scope, g, [d for d in open_deals if (d[key] or "(blank)") == g]))
    return rows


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
    for oid in sorted(set(start) | set(end) | set(outcomes), key=str):  # fixed order: float sums must not vary by run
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
    return {c: dict(zip(("rate", "n", "won", "low", "high"), (w / n, n, w) + ci(w, n))) for c, (w, n) in by.items() if n}


def snapshot_category_rates(snaps, snap_dates, labels, fy, week3, by_id, owner=None):
    """Category conversion from a fixed point: deals in each category at the week-3 snapshot of each past quarter,
    with a close date in that quarter, and what became of them by quarter end: won, lost, or pushed (still open,
    or closed after the quarter). rate = won / all, by count; value_rate by snapshot amount. A pushed deal is a
    slip, so this is lower than a closed-only rate (Salesloft's slip rate; Kellogg's week-3 snapshot)."""
    by = defaultdict(lambda: {"won": 0, "lost": 0, "pushed": 0, "value": 0.0, "won_value": 0.0, "quarters": set()})
    for lab in labels:
        _, qs, qe = quarter_from_label(lab, fy)
        cands = [s_ for s_ in snap_dates if qs + dt.timedelta(days=week3[0]) <= s_ <= qs + dt.timedelta(days=week3[1])]
        if not cands:
            continue
        for oid, r in snaps[cands[0]].items():
            d = by_id.get(oid)
            c = r["category"]
            if not d or r["status"] != "open" or not c or c in ("closed", "omitted") or not r["close"] \
                    or not qs <= r["close"] <= qe or (owner is not None and d["owner"] != owner):
                continue
            done = d["status"] in ("won", "lost") and d["close"] and d["close"] <= qe
            out = d["status"] if done else "pushed"
            b = by[c]
            b[out] += 1
            b["value"] += r["amount"]
            b["won_value"] += r["amount"] if out == "won" else 0.0
            b["quarters"].add(lab)
    rates = {}
    for c, b in by.items():
        n = b["won"] + b["lost"] + b["pushed"]
        if n:
            rates[c] = {"rate": b["won"] / n, "n": n, "won": b["won"], "lost": b["lost"], "pushed": b["pushed"],
                        "value_rate": round(b["won_value"] / b["value"], 4) if b["value"] else None,
                        "quarters": len(b["quarters"]), **dict(zip(("low", "high"), ci(b["won"], n)))}
    return rates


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
        f"closed won + open deals marked {nm('commit', 'Commit')}", n_commit)
    add("rep roll-up: best case", won_to_date + commit + best if has_cat else None,
        f"closed won + {nm('commit', 'Commit')} + {nm('best case', 'Best case')} (cumulative)", n_commit + n_best)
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


def call_won_check(call, won, rep_calls, rep_won):
    """A call below what has already closed won in the period can't happen: the call is stale or wrong. Team: the
    summed call against won to date (None without a call). Reps: each rep's latest call against their own won."""
    out = {"call_below_won": None, "call_below_won_detail": None, "reps_call_below_won": []}
    if call is not None:
        out["call_below_won"] = call < won - 0.005
        out["call_below_won_detail"] = {"call": round(call, 2), "won_to_date": round(won, 2),
                                        "short_by": round(max(0.0, won - call), 2)}
    for owner in sorted(rep_calls):
        c, w = rep_calls[owner], rep_won.get(owner, 0.0)
        if c < w - 0.005:
            out["reps_call_below_won"].append({"owner": owner, "call": round(c, 2), "won": round(w, 2),
                                               "short_by": round(w - c, 2)})
    return out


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


def loss_reasons(lost, group_keys, competitor_known, cfg=None):
    """Lost deals by reason (and competitor, when the export has that column). 'all' rows: count, amount and
    share of all losses. Group rows (one per group_keys value, e.g. segment): the reason's share of that group's
    losses against its pooled share everywhere else, as 'N of M', the difference and a two-proportion p-value.
    A group row is tested when both sides have small_sample_n+ losses and the cell has loss_reason_min_count+
    deals; it stands out when its share is higher and p < alpha / (number of tested rows), Bonferroni across
    every tested row, as revops-stage-conversion does for stage conversion."""
    cfg = cfg or DEFAULT_CONFIG

    def key(d):
        reason = d.get("loss_reason") or ("No decision" if d.get("no_decision") else "(blank)")
        return reason, (d.get("competitor") or "") if competitor_known else ""

    total, total_amt = len(lost), math.fsum(map(amt, lost))
    count, amount = Counter(key(d) for d in lost), defaultdict(float)
    for d in lost:
        amount[key(d)] += amt(d)
    rows = []
    for k in sorted(count, key=lambda k: (-count[k], k)):
        rows.append({"group_by": "all", "group": "all", "reason": k[0], "competitor": k[1], "lost_count": count[k],
                     "lost_amount": round(amount[k], 2), "share": round(count[k] / total, 4),
                     "share_text": f"{count[k]} of {total}",
                     "amount_share": round(amount[k] / total_amt, 4) if total_amt else None})
    for gk in group_keys:
        groups = defaultdict(list)
        for d in lost:
            groups[d.get(gk) or "(blank)"].append(d)
        for g in sorted(groups):
            m_, here = len(groups[g]), Counter(key(d) for d in groups[g])
            for k in sorted(here, key=lambda k: (-here[k], k)):
                n_, rest_n, rest_m = here[k], count[k] - here[k], total - m_
                share, rest = n_ / m_, (rest_n / rest_m if rest_m else None)
                rows.append({"group_by": gk, "group": g, "reason": k[0], "competitor": k[1], "lost_count": n_,
                             "lost_amount": round(math.fsum(amt(d) for d in groups[g] if key(d) == k), 2),
                             "share": round(share, 4), "share_text": f"{n_} of {m_}",
                             "rest_share": None if rest is None else round(rest, 4),
                             "rest_text": f"{rest_n} of {rest_m}" if rest_m else "",
                             "differential": None if rest is None else round(share - rest, 4),
                             "p_value": two_proportion_p(n_, m_, rest_n, rest_m),
                             "small_sample": m_ < cfg["small_sample_n"]})
                r = rows[-1]
                r["tested"] = (not r["small_sample"] and rest_m >= cfg["small_sample_n"] and r["p_value"] is not None
                               and n_ >= cfg["loss_reason_min_count"])
    tests = sum(1 for r in rows if r.get("tested"))
    for r in rows:
        r.setdefault("tested", False)
        r["stands_out"] = bool(r["tested"] and r["p_value"] < cfg["alpha"] / tests and (r["differential"] or 0) > 0)
    return rows


def loss_reason_meta(rows, cfg):
    """The multiple-test correction behind loss_reasons' stands_out flags, for the summary and the report."""
    tests = sum(1 for r in rows if r.get("tested"))
    return {"tests": tests, "alpha": cfg["alpha"], "threshold": cfg["alpha"] / tests if tests else None,
            "correction": "Bonferroni", "min_count": cfg["loss_reason_min_count"],
            "min_group_losses": cfg["small_sample_n"], "stands_out": sum(1 for r in rows if r.get("stands_out"))}


def path_diff(hist, deals_by_id, ids, k, cfg):
    """Won vs lost over the same early window: each closed deal's first k stage entries, counted only for deals
    with at least k + 1 entries, so the stage a deal closed from never enters the window (leakage guard) and
    both groups are compared over the same number of steps. Per transition: share of won and of lost deals
    that made it, the difference, Wilson intervals and a two-proportion p-value."""
    seen = {"won": Counter(), "lost": Counter()}
    size = Counter()
    short = 0
    for oid in sorted(ids):
        d, entries = deals_by_id.get(oid), hist.get(oid)
        if not d or d["status"] not in ("won", "lost") or not entries:
            continue
        names = [s for i, (s, _) in enumerate(entries) if i == 0 or s != entries[i - 1][0]]
        if len(names) < k + 1:
            short += 1
            continue
        size[d["status"]] += 1
        window = names[:k]
        for t in {(a, b) for a, b in zip(window, window[1:])}:
            seen[d["status"]][t] += 1
    rows = []
    wn, ln = size["won"], size["lost"]
    for t in set(seen["won"]) | set(seen["lost"]):
        w, l_ = seen["won"][t], seen["lost"][t]
        ws, ls = (w / wn if wn else None), (l_ / ln if ln else None)
        wl, ll = ci(w, wn), ci(l_, ln)
        rows.append({"transition": f"{t[0]} -> {t[1]}", "won_count": w, "won_n": wn,
                     "won_share": None if ws is None else round(ws, 4), "lost_count": l_, "lost_n": ln,
                     "lost_share": None if ls is None else round(ls, 4),
                     "difference": None if ws is None or ls is None else round(ws - ls, 4), "n": w + l_,
                     "won_low": wl[0], "won_high": wl[1], "lost_low": ll[0], "lost_high": ll[1],
                     "p_value": two_proportion_p(w, wn, l_, ln),
                     "small_sample": min(wn, ln) < cfg["small_sample_n"]})
    rows.sort(key=lambda r: (-abs(r["difference"] or 0), r["transition"]))
    # a move made by the same share of won and lost deals (under half a point apart) can't tell them apart
    same = sum(1 for r in rows if r["difference"] is not None and abs(r["difference"]) < 0.005)
    return rows, {"won": wn, "lost": ln, "excluded_short": short, "window": k, "no_difference": same}


def simulate(won_to_date, items, runs, seed):
    """Seeded Monte Carlo: in each run every open deal (id, amount, probability) wins with its probability.
    Deals are taken in ID order, so the result never depends on row order. P10/P50/P90 by nearest rank."""
    rng = random.Random(seed)
    deals_ = sorted(items)
    totals = sorted(won_to_date + math.fsum(a for _, a, p in deals_ if rng.random() < p) for _ in range(runs))

    def q(x):
        return round(totals[max(0, math.ceil(x * runs) - 1)], 2)
    return {"p10": q(0.1), "p50": q(0.5), "p90": q(0.9), "mean": round(math.fsum(totals) / runs, 2),
            "runs": runs, "seed": seed, "open_deals": len(deals_)}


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


def early_calls(calls, cfg, fy):
    """One call per rep and period: the call standing on day accuracy_snapshot_day of the quarter (the latest one
    dated on or before it). With no call by then, the first later call, marked late; with no dated call, the
    undated one (the higher if several), marked undated. Accuracy is judged on this early call, because the
    last call of a quarter flatters accuracy (Balderton; wiki metrics/forecast-accuracy)."""
    groups = defaultdict(list)
    for c in calls:
        groups[(c["owner"], c["period"])].append(c)
    out = []
    for (owner, period), cs in groups.items():
        q = quarter_from_label(period, fy)
        cutoff = q[1] + dt.timedelta(days=cfg["accuracy_snapshot_day"] - 1) if q else None
        dated = [c for c in cs if c.get("call_date")]
        by = [c for c in dated if cutoff and c["call_date"] <= cutoff]
        if by:
            pick = dict(max(by, key=lambda c: (c["call_date"], c.get("forecast") or 0.0)), pick="early")
        elif dated:
            pick = dict(min(dated, key=lambda c: (c["call_date"], -(c.get("forecast") or 0.0))), pick="late")
        else:
            pick = dict(latest_calls(cs)[0], pick="undated")
        out.append(pick)
    return out


def rep_accuracy(calls, actual, completed, cfg, pick=latest_calls):
    """Per rep over completed periods, one (latest) call per period: mean accuracy, mean bias, WAPE and a
    verdict. A rep is flagged only with bias_min_periods quarters, a mean beyond bias_flag, and either the
    same sign every quarter or a 95% interval that excludes zero."""
    by_rep = defaultdict(list)
    tf = ta = 0.0
    skipped_zero = 0
    for c in sorted(pick(calls), key=lambda c: (c["owner"], c["period"])):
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
        errors = [f - a for a, f in pairs]
        mad = statistics.mean(abs(e) for e in errors)
        ts = round(math.fsum(errors) / mad, 2) if mad else 0.0
        ts_flag = abs(ts) > cfg["tracking_signal_flag"]
        direction = ("over" if ts > 0 else "under") if ts_flag else None
        if direction and not clear:
            # a flagged tracking signal is a steady drift in one direction: the verdict says so instead of
            # contradicting the flag (over_optimistic / under_calling still need the bias test above)
            word = "high" if direction == "over" else "low"
            verdict = (f"within the bias limit; calls run persistently {word} (tracking signal)"
                       if verdict == "within the bias limit" else
                       f"{verdict}; calls run persistently {word} (tracking signal)")
        reps.append({"owner": rep, "periods": n, "accuracy": round(statistics.mean(accs), 4), "bias": round(b, 4),
                     "interval": None if half is None else [round(b - half, 4), round(b + half, 4)],
                     "wape": round(sum(abs(a - f) for a, f in pairs) / sum(a for a, _ in pairs), 4),
                     "verdict": verdict, "over_optimistic": clear and b > 0, "under_calling": clear and b < 0,
                     "tracking_signal": ts, "tracking_flag": ts_flag, "tracking_direction": direction})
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
                    "win_rate_value": w["used_value"], "enough": len(groups[g]) >= cfg["source_min_n"],
                    "rate_n": w["used_n"], "low": w["used_low"], "high": w["used_high"],
                    "small_sample": (w["used_n"] or 0) < cfg["small_sample_n"]})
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


def type_kind(t):
    """new business, expansion, renewal or other, read from the deal type's words."""
    x = _text(t)
    if re.search(r"renew", x):
        return "renewal"
    if re.search(r"expan|upsell|up sell|cross ?sell|add ?on|upgrade|upgrad", x):
        return "expansion"
    if re.search(r"\bnew\b|new business|new logo|acquisition", x):
        return "new business"
    return "other"


def type_split(closed, closed_all, live, quarters, type_t, tcov, cfg, nd_known):
    """Win rate and coverage per deal type. Coverage uses the type's own target (targets with a type column)."""
    types = sorted({d["type"] or "(blank)" for d in closed + live})
    out = {}
    for t in types:
        cl = [d for d in closed if (d["type"] or "(blank)") == t]
        w = win_rates(cl, cfg, nd_known)
        cov = {}
        for key, lab, qs, qe in quarters:
            won_q = math.fsum(amt(d) for d in closed_all if d["status"] == "won" and (d["type"] or "(blank)") == t
                              and d["close"] and qs <= d["close"] <= qe)
            pipe = math.fsum(amt(d) for d in live if (d["type"] or "(blank)") == t and d["close"] and qs <= d["close"] <= qe)
            c = coverage(type_t.get((t, lab)), won_q, pipe, tcov)
            c["period"] = lab
            cov[key] = c
        out[t] = {"kind": type_kind(t), "closed_n": len(cl), "won": w["won"], "win_rate": w["used_count"],
                  "win_rate_n": w["used_n"], "win_rate_low": w["used_low"], "win_rate_high": w["used_high"],
                  "small_sample": (w["used_n"] or 0) < cfg["small_sample_n"], "coverage": cov}
    return out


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

# The run's currency, set once from --currency, a currency column or the signs on the amounts (resolve_currency).
# None keeps the old "$". Only these three have a sign here; any other currency is written as its code.
CURRENCY = {"code": None}
SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£"}
# a sign in front of an amount that names one currency; a bare $ names no country, so it states no currency
SIGN_CURRENCY = {"€": "EUR", "£": "GBP", "¥": "JPY", "₩": "KRW", "US$": "USD", "AU$": "AUD", "A$": "AUD", "CA$": "CAD",
                 "C$": "CAD", "NZ$": "NZD", "HK$": "HKD", "SG$": "SGD", "S$": "SGD", "MX$": "MXN", "R$": "BRL"}
CODE = re.compile(r"[A-Z]{3}")


def cell_currency(v):
    """The currency an amount cell names by its sign or code ('€1,200', 'MX$900', '1200 EUR'), or None."""
    s = str(v or "").strip().strip("()").strip()
    if to_num(s) is None:
        return None
    m = re.match(r"(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$|[€£¥₩]", s, re.I)
    if m:
        return SIGN_CURRENCY.get(m.group(0).upper())
    m = re.match(r"([A-Za-z]{3})\s*[\d.]", s) or re.search(r"[\d.]\s*([A-Za-z]{3})$", s)
    return m.group(1).upper() if m else None


def norm_currency(v):
    v = str(v or "").strip().upper()
    return v if CODE.fullmatch(v) else None


def resolve_currency(rows, flag=None):
    """The run's currency: --currency first, else the one currency the currency column or the amounts' signs
    state. Two or more stated currencies are 'mixed': the skill adds amounts as written, so the dashboard and
    report show no sign and say so. Returns {code, source, found, mixed, conflict}."""
    col = {norm_currency(r.get("currency")) for r in rows} - {None}
    signs = {cell_currency(r.get("amount")) for r in rows} - {None}
    found = sorted(col | signs)
    if flag:
        code = norm_currency(flag)
        return {"code": code, "source": "--currency", "found": found, "mixed": False,
                "conflict": [c for c in found if c != code]}
    if len(found) == 1:
        return {"code": found[0], "source": "currency column" if col else "amount signs", "found": found,
                "mixed": False, "conflict": []}
    return {"code": None, "source": "not stated" if not found else "several stated", "found": found,
            "mixed": len(found) > 1, "conflict": []}


def money(x):
    if x is None:
        return "not assessed"
    code = CURRENCY["code"]
    if code is None or code in SYMBOL:
        return f"{SYMBOL.get(code, '$') if not CURRENCY.get('mixed') else ''}{x:,.0f}"
    return f"{code} {x:,.0f}"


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


def safe_cell(v):
    """A text cell a spreadsheet would read as a formula (starts with = + - @, tab or CR) gets a leading '.
    Numbers are left alone."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def ci_txt(low, high, n, small_n):
    """'95% CI 23-30%, n=568', with 'small sample' under small_n."""
    if low is None:
        return f"n={n or 0}"
    return f"95% CI {low:.0%}-{high:.0%}, n={n}" + ("; small sample" if n < small_n else "")


def in_cell(rate, low, high, n, small_n):
    """A rate with its interval for a table cell: '20% (17-23%)', marked when the sample is small."""
    if rate is None:
        return "-"
    return f"{rate:.0%} ({low:.0%}-{high:.0%})" + (" small sample" if n is not None and n < small_n else "")


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: safe_cell(v) for k, v in r.items()} for r in rows)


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
    "stale_activity": "Nobody has spoken to the buyer in a month. Is this deal still alive, or should it be closed?",
    "commit_pushed": "This commit date has moved more than once. Has the buyer confirmed the new date, and should it stay in commit?",
}


# ---------- prep: learn the user's own names before the first run ----------

PREP_FILES = (("opportunities", "opportunities"), ("targets", "targets"), ("stage_history", "stage history"),
              ("close_date_history", "close-date history"), ("snapshots", "snapshots"),
              ("forecast_calls", "forecast calls"))
PROFILE_FIELDS = ("forecast_category", "segment", "stage", "status", "source")


def suggest_field(header):
    """The field an unmatched header most likely holds, or None. Only a close spelling of a known alias counts."""
    import difflib
    names = {n: canon for canon, ns in ALIASES.items() for n in ns}
    hit = difflib.get_close_matches(header, list(names), n=1, cutoff=0.8)
    if hit:
        return names[hit[0]]
    words = set(header.split("_"))
    abbrev = {"fcst": "forecast_category", "cat": "forecast_category", "seg": "segment", "amt": "amount",
              "acv": "amount", "arr": "amount", "close": "close_date", "owner": "owner", "rep": "owner"}
    for w, canon in abbrev.items():
        if w in words:
            return canon
    return None


def headers_as_written(path):
    """{normalised header: header as the file writes it}, for proposing columns in the user's spelling."""
    try:
        if path.lower().endswith((".xlsx", ".xlsm")):
            import openpyxl
            ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
            first = next(ws.iter_rows(values_only=True), ())
        else:
            with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
                first = next(csv.reader(fh), [])
    except Exception:   # the read above already reported any problem with the file
        return {}
    return {norm_header(str(h)): str(h).strip() for h in first if h is not None}


def prep(a):
    """Profile the files and propose a config in the user's own names. Deterministic; changes nothing.
    The agent running the skill reviews the proposal (and asks the user about anything unclear) before the run."""
    os.makedirs(a.out, exist_ok=True)
    files, values = {}, {f: Counter() for f in PROFILE_FIELDS}
    proposed_cols, written = {}, {}
    for key, label in PREP_FILES:
        path = getattr(a, key, None)
        if not path:
            continue
        stats = new_stats()
        rows = read_table(path, key, stats)
        found = sorted(columns(rows))
        unmatched = stats["unmatched"].get(key, [])
        written.update(headers_as_written(path))
        sugg = {h: suggest_field(h) for h in unmatched}
        for h, canon in sugg.items():
            if canon and canon not in found and canon not in proposed_cols.values():
                proposed_cols[h] = canon
        files[key] = {"file": os.path.basename(path), "rows": len(rows), "fields_found": found,
                      "headers_not_matched": unmatched, "suggested": {h: c for h, c in sugg.items() if c}}
    # Read the values again with the proposed column names applied, so a renamed column still gets profiled.
    given = dict(LABELS["columns"])
    LABELS["columns"] = {**proposed_cols, **given}
    for key in ("opportunities", "snapshots"):
        if getattr(a, key, None):
            for r in read_table(getattr(a, key), key):
                for f in PROFILE_FIELDS:
                    if r.get(f):
                        values[f][r[f]] += 1
    LABELS["columns"] = given
    # Each distinct forecast category, what it is taken to mean, and how sure that is.
    cats, mapping, by_meaning = [], {}, defaultdict(Counter)
    for raw, n in sorted(values["forecast_category"].items(), key=lambda x: (-x[1], x[0])):
        k = cat_key(raw)
        if k in LABELS["forecast_categories"]:
            meaning, how = LABELS["forecast_categories"][k], "config"
        else:
            meaning, how = guess_category(k)
            if how is None:
                meaning = None
        cats.append({"value": raw, "deals": n, "meaning": meaning, "how": how or "unmapped"})
        if meaning:
            mapping[raw] = meaning
            if meaning != "closed":
                by_meaning[meaning][raw] += n
    # Show each meaning under the user's most common name for it.
    names = {m: c.most_common(1)[0][0] for m, c in sorted(by_meaning.items())}
    names.update(LABELS["category_names"])
    proposal = {}
    if proposed_cols or LABELS["columns"]:
        # under the header as the file writes it ("Fcst Cat"); the run reads either spelling
        proposal["columns"] = {**{written.get(h, h): c for h, c in proposed_cols.items()},
                               **{h: c for h, c in LABELS["columns"].items()}}
    if mapping:
        proposal["forecast_categories"] = mapping
    if names:
        proposal["category_names"] = names
    open_q = [c for c in cats if c["how"] in ("guess", "unmapped")]
    out = {"files": files, "forecast_categories": cats,
           "values": {f: dict(sorted(values[f].items(), key=lambda x: (-x[1], x[0]))[:40]) for f in PROFILE_FIELDS
                      if f != "forecast_category"},
           "proposed_config": proposal,
           "to_confirm": [f"forecast category '{c['value']}' ({c['deals']} rows): "
                          + (f"read as {c['meaning']} from its wording" if c["meaning"] else "meaning unknown")
                          for c in open_q] +
                         [f"column '{written.get(h, h)}' read as {c}" for h, c in proposed_cols.items()]}
    with open(os.path.join(a.out, "prep.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    with open(os.path.join(a.out, "config.proposed.json"), "w", encoding="utf-8") as fh:
        json.dump(proposal, fh, indent=2)
    L = ["# Prep: your data, in your words", "",
         "Nothing was analysed yet. This lists what the files call things, so the run can use your names.", "",
         "## Forecast categories", ""]
    if cats:
        L += ["| Your value | Rows (opportunities + snapshots) | Read as | How |", "|---|---|---|---|"]
        L += [f"| {c['value']} | {c['deals']} | {c['meaning'] or '(own category)'} | {c['how']} |" for c in cats]
    else:
        L.append("No forecast category column found.")
    L += ["", "## Columns", ""]
    for key, f in files.items():
        L.append(f"- {key} ({f['file']}, {f['rows']} rows): read {', '.join(f['fields_found']) or 'nothing'}"
                 + (f"; not matched: {', '.join(f['headers_not_matched'])}" if f["headers_not_matched"] else ""))
    for f in ("segment", "stage"):
        if out["values"].get(f):
            L += ["", f"## {f.capitalize()} values (used as written)", "",
                  ", ".join(f"{v} ({n})" for v, n in out["values"][f].items())]
    L += ["", "## To confirm before the run", ""]
    L += [f"- {t}" for t in out["to_confirm"]] or ["- Nothing: every value matched a standard name or your config."]
    with open(os.path.join(a.out, "prep.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print(json.dumps({"ok": True, "prep": os.path.join(a.out, "prep.md"),
                      "proposed_config": os.path.join(a.out, "config.proposed.json"),
                      "to_confirm": len(out["to_confirm"])}))
    return 0


# ---------- forecast-call discipline (only with --call-calendar, --field-history or --actions-log) ----------
CUTOFF_DAYS_BEFORE_CALL = 1   # [pack default]: no source sets the cutoff time; the wiki says only "before the call"


def discipline(a, cfg, stats, raw, found, deals, by_id, open_deals, snaps, snap_dates, hist_labels, fy, as_of):
    """Cutoff compliance per call, category conversion per quarter, Commit rule breaks and carried-forward actions.
    Definitions: references/method.md, "Forecast-call discipline"."""
    days_before = cfg.get("cutoff_days_before_call", CUTOFF_DAYS_BEFORE_CALL)
    if not isinstance(days_before, int) or days_before < 0:
        raise InputError("config: cutoff_days_before_call must be a whole number of 0 or more")
    notes = []
    cal_raw = read_table(a.call_calendar, "call_calendar", stats) if a.call_calendar else []
    if cal_raw and "call_date" not in columns(cal_raw):
        raise InputError("call calendar needs a call_date column (one row per forecast call; optional cutoff)")
    df = file_date_order(cal_raw, ["call_date", "cutoff"], "call_calendar", stats)
    if undecided_note("call_calendar", stats):
        notes.append("CRM update cutoff compliance: " + undecided_note("call_calendar", stats))
        cal_raw = []
    calls = list(zip(parse_dates(cal_raw, "call_date", "call_calendar.call_date", stats, df),
                     parse_dates(cal_raw, "cutoff", "call_calendar.cutoff", stats, df)))
    bad_cut = sum(1 for c, k in calls if c and k and k > c)
    if bad_cut:
        raise InputError(f"call calendar: {bad_cut} cutoff(s) fall after their call date")
    schedule = fdisc.call_schedule(calls, as_of, days_before)

    # what changed, and when: field history first, else the opportunities file's last-modified date
    fh_raw = read_table(a.field_history, "field_history", stats) if a.field_history else []
    changes, other_fields, after = None, 0, 0
    if fh_raw:
        fcols = columns(fh_raw)
        when = "changed_at" if "changed_at" in fcols else "created" if "created" in fcols else None
        if "id" not in fcols or not when:
            raise InputError("field history needs opportunity_id and changed_at columns (and ideally field)")
        join_ids(fh_raw, {id_key(i): i for i in by_id}, "field_history", stats)
        dates_ = parse_dates(fh_raw, when, "field_history." + when, stats)
        changes = defaultdict(list)
        if undecided_note("field_history", stats):
            notes.append("CRM update cutoff compliance: " + undecided_note("field_history", stats))
            changes, fh_raw = None, []
        for r, d0 in zip(fh_raw, dates_):
            if not d0 or not r.get("id"):
                continue
            if d0 > as_of:
                after += 1
            elif "field" in fcols and not fdisc.field_kind(r.get("field")):
                other_fields += 1
            else:
                changes[r["id"]].append(d0)
        if "field" not in fcols and changes is not None:
            notes.append("The field history has no field column, so every change counts, including automations'.")
    last_mod = None
    if changes is None and "last_modified" in found:
        lm = parse_dates(raw, "last_modified", "opportunities.last_modified", stats)
        last_mod = {r.get("id"): d0 for r, d0 in zip(raw, lm) if r.get("id") and d0}
    comp = None
    if not cal_raw:
        notes.append("CRM update cutoff compliance: not assessed: no call calendar (the date of each forecast call).")
    elif not schedule:
        notes.append(f"CRM update cutoff compliance: not assessed: no call on or before {as_of}.")
    elif changes is None and last_mod is None:
        notes.append("CRM update cutoff compliance: Not assessed: no field history (when each field was changed) and no "
                     "last-modified column in the opportunities file.")
    else:
        comp = fdisc.cutoff_compliance(schedule, by_id, snaps, snap_dates, changes, last_mod)

    conv = None
    if snap_dates:
        conv = fdisc.category_conversion(snaps, snap_dates, hist_labels, lambda lab: quarter_from_label(lab, fy)[1:],
                                         cfg["week3_days"], by_id)
        if not conv["rows"]:
            conv = None
    if conv is None:
        notes.append("Category conversion by quarter: not assessed: needs weekly pipeline snapshots covering "
                     "week 3 of past quarters.")

    ns_known = "next_step" in found
    breaks = fdisc.category_rule_breaks(open_deals, as_of, ns_known)
    for r in breaks:
        r["amount"] = amt(by_id[r["opportunity_id"]])

    act = None
    act_raw = read_table(a.actions_log, "actions_log", stats) if a.actions_log else []
    if act_raw:
        acols = columns(act_raw)
        if "call_date" not in acols or "action" not in acols:
            raise InputError("actions log needs call_date and action columns (plus owner, due, done)")
        da = file_date_order(act_raw, ["call_date", "due"], "actions_log", stats)
    if act_raw and undecided_note("actions_log", stats):
        notes.append("Review actions: " + undecided_note("actions_log", stats))
    elif act_raw:
        cds = parse_dates(act_raw, "call_date", "actions_log.call_date", stats, da)
        dues = parse_dates(act_raw, "due", "actions_log.due", stats, da)
        items = []
        for r, c, due in zip(act_raw, cds, dues):
            done, done_on = fdisc.read_done(r.get("done"), lambda v: to_date(v, da))
            items.append({"call_date": c, "action": r.get("action", ""), "owner": r.get("owner", ""), "due": due,
                          "done": done, "done_on": done_on})
        call_dates = [c for c, _ in calls] if cal_raw else [i["call_date"] for i in items]
        act = fdisc.review_actions(items, call_dates, as_of)
    elif a.actions_log:
        notes.append("Review actions: the actions log has no rows.")

    recs = []
    if breaks:
        ns = sum(r["rule"] == "no next step" for r in breaks)
        past = sum(r["rule"] == "close date past" for r in breaks)
        why = (f"{ns} open {nm('commit', 'Commit')} deals have no next step and {past} a close date already past"
               if ns_known else f"{past} open {nm('commit', 'Commit')} deals have a close date already past (no next "
                                "step column, so that rule was not assessed)")
        recs.append({"when": "this week", "discipline": True, "decision": True,
                     "what": f"Give each {nm('commit', 'Commit')} deal a dated next step, and move {nm('commit', 'Commit')} "
                             "deals whose close date has passed down a category until the buyer reconfirms the date",
                     "why": why + ", so the category isn't following its rules",
                     "measure": f"{nm('commit', 'Commit')} deals breaking a rule at the next call", "owner": "sales managers",
                     "effort": "S"})
    if act and (act["carried_unowned"] or act["carried_overdue"]):
        recs.append({"when": "this week", "discipline": True,
                     "what": f"Open the next forecast call with the {act['carried_forward_open']} actions carried forward; "
                             "give each one owner and a due date, or drop it",
                     "why": f"{act['carried_unowned']} carried-forward actions have no owner and {act['carried_overdue']} "
                            "are past their due date",
                     "measure": "share of actions done by the next call", "owner": "the call's chair", "effort": "S"})
    if comp and any(r["changed_after_cutoff"] for r in comp["calls"]):
        late = sum(r["changed_after_cutoff"] for r in comp["calls"])
        recs.append({"when": "this quarter", "discipline": True, "decision": True,
                     "what": "Hold a written CRM update cutoff before each forecast call and run the call from a snapshot "
                             "taken at the cutoff; changes after it count next week",
                     "why": f"{late} in-scope deals were changed after the cutoff, up to the call, so the call ran "
                            "on data that moved under it",
                     "measure": "CRM update cutoff compliance per call, by rep", "owner": "RevOps (sets it) and sales "
                     "managers (enforce it)", "effort": "S"})

    files = [("cutoff_compliance.csv",
              ([dict(r, owner="all") for r in comp["calls"]] +
               [{"call_date": "all assessed calls", "owner": o["owner"], "assessed": o["assessed"],
                 "updated": o["updated"], "share": o["share"], "changed_after_cutoff": o["changed_after_cutoff"],
                 "changed_only_after_cutoff": o["changed_only_after_cutoff"],
                 "basis": comp["basis"]} for o in comp["by_owner"]])
              if comp else [],
              ["call_date", "cutoff", "previous_cutoff", "owner", "basis", "scope_basis", "in_scope",
               "new_since_last_cutoff", "assessed", "updated", "not_updated", "share", "changed_after_cutoff", "changed_only_after_cutoff", "unknown",
               "commit_past_close", "not_updated_ids"]),
             ("category_conversion.csv", conv["rows"] if conv else [],
              ["quarter", "snapshot", "category", "deals", "won", "count_rate", "value", "won_value", "value_rate"]),
             ("category_rule_breaks.csv", breaks, ["opportunity_id", "owner", "amount", "close_date", "rule"]),
             ("review_actions.csv", act["rows"] if act else [],
              ["call_date", "action", "owner", "due", "done", "status", "carried_forward", "flags"])]
    return {"settings": {"cutoff_days_before_call": days_before, "scope": "Commit and Best case deals open at the cutoff",
                         "forecast_fields": "close date, amount, stage, forecast category, next step, last reviewed"},
            "calls_on_calendar": len(cal_raw), "calls_assessed_window": [c.isoformat() for c, _, _ in schedule],
            "field_history": {"rows": len(fh_raw), "other_fields": other_fields, "after_as_of": after} if fh_raw else None,
            "cutoff_compliance": comp, "category_conversion": conv,
            "category_rules": {"next_step_known": ns_known, "breaks": breaks}, "actions": act, "notes": notes,
            "recs": recs, "files": files,
            "rows": {"call_calendar": len(cal_raw), "field_history": len(fh_raw), "actions_log": len(act_raw)}}


def discipline_lines(disc, cfg):
    C, B = nm("commit", "Commit"), nm("best case", "Best case")
    L = ["## Forecast-call discipline", "",
         "Is the weekly forecast call run on current data, do the categories follow their rules, and are the actions "
         "agreed in the call done? No published benchmark exists for these measures: read them against your own "
         "trend.", ""]
    comp = disc["cutoff_compliance"]
    if comp:
        L += [f"**CRM update cutoff compliance** ({comp['basis']}): of the {C} and {B} deals open at each cutoff, the "
              "share whose close date, amount, stage, category or next step changed (or was marked reviewed) since the "
              "previous cutoff. Deals created since the previous cutoff are left out of the share. The cutoff is "
              + (f"the calendar's, or {plural(disc['settings']['cutoff_days_before_call'], 'day')} before the call where "
                 "it gives none [pack default].") + " Full list: `cutoff_compliance.csv`.", "",
              f"| Call | Cutoff | In scope | New since last cutoff | Updated by the cutoff | Share | Changed after the "
              f"cutoff, up to the call | {C} past close date |",
              "|---|---|---|---|---|---|---|---|"]
        for r in comp["calls"]:
            L.append(f"| {r['call_date']} | {r['cutoff']} | {r['in_scope']} | {r['new_since_last_cutoff']} | "
                     f"{r['updated']} of {r['assessed']} | {pct(r['share'])} | {r['changed_after_cutoff']} | "
                     f"{r['commit_past_close']} |")
        lt = comp["latest"]
        L += ["", f"- Latest call {lt['call_date']}: {pct(lt['share'])}; average of the last "
                  f"{min(4, len(comp['calls']))} calls {pct(comp['four_call_average'])}."]
        if comp["by_owner"]:
            L.append("- By rep, all assessed calls: " + ", ".join(
                f"{o['owner']} {pct(o['share'])} ({o['updated']} of {o['assessed']}"
                + (f"; {o['changed_after_cutoff']} changed after the cutoff" if o["changed_after_cutoff"] else "")
                + ")" for o in comp["by_owner"]) + ".")
        if comp["basis"] == "last-modified date":
            L.append("- Approximate: a record's last-modified date also changes when automations run, so this runs high, "
                     "and it holds one date per deal, so only the latest call can be assessed"
                     + (f" ({', '.join(comp['skipped_calls'])} not assessed)" if comp["skipped_calls"] else "")
                     + f". {lt['unknown']} deals changed after the cutoff can't be told apart. Export field history "
                       "for the forecast fields instead.")
        fh = disc["field_history"]
        if fh and fh["other_fields"]:
            L.append(f"- {fh['other_fields']} field-history rows changed other fields (description, owner, automation "
                     "fields) and were not counted as updates.")
        if any(r["scope_basis"].startswith("current") for r in comp["calls"]):
            L.append("- Without a snapshot at the cutoff, scope uses each deal's current category: approximate.")
        if any(r["changed_after_cutoff"] for r in comp["calls"]):
            only = [r["changed_only_after_cutoff"] for r in comp["calls"] if r["changed_only_after_cutoff"] is not None]
            L.append("- Deals changed after the cutoff and up to the call mean the number moved under the call"
                     + (f" ({sum(r['changed_after_cutoff'] for r in comp['calls'])} in all; {sum(only)} of them had "
                        "not been updated before it)" if only else "")
                     + ". A deal also updated before the cutoff is in both counts; the late change counts as an "
                       "update for the next call.")
    L += [f"- {n}" for n in disc["notes"] if n.startswith("CRM update")]
    conv = disc["category_conversion"]
    L += [""]
    if conv:
        L += [f"**Category conversion by quarter:** {C} and {B} at the week-3 snapshot, closed won by quarter end, by "
              "value and by count. Deals added to a category after the snapshot aren't counted. "
              "`category_conversion.csv`.", "", f"| Quarter | {C} | {B} |", "|---|---|---|"]
        for q in dict.fromkeys(r["quarter"] for r in conv["rows"]):
            cell = {}
            for r in conv["rows"]:
                if r["quarter"] == q:
                    cell[r["category"]] = (f"{pct(r['value_rate'])} by value; {pct(r['count_rate'])} by count "
                                           f"({r['won']} of {r['deals']})" if r["deals"] else "-")
            L.append(f"| {q} | {cell['commit']} | {cell['best case']} |")
        if conv["out_of_order"]:
            L += ["", f"- {C} converted no better than {B} in {', '.join(conv['out_of_order'])}, by value and by count: "
                      "the categories aren't separating deals as their rules say."]
        if conv["mixed"]:
            L += ["", f"- In {', '.join(conv['mixed'])} {C} converted no better than {B} by one measure but not the "
                      "other: ask whether one large deal decided it."]
    else:
        L += [f"- {n}" for n in disc["notes"] if n.startswith("Category conversion")]
    rb = disc["category_rules"]
    L += ["", f"**{C} rules:** an open {C} deal needs a next step and a close date still ahead."]
    ns = [r for r in rb["breaks"] if r["rule"] == "no next step"]
    past = [r for r in rb["breaks"] if r["rule"] == "close date past"]
    if rb["next_step_known"]:
        L.append(f"- {len(ns)} with no next step" + (": " + ", ".join(r["opportunity_id"] for r in ns) if ns else "") + ".")
    else:
        L.append("- No next step: not assessed: no next step column in the opportunities file.")
    L.append(f"- {len(past)} with a close date already past" +
             (": " + ", ".join(f"{r['opportunity_id']} ({r['close_date']})" for r in past) if past else "") + ".")
    if rb["breaks"]:
        L.append("- `category_rule_breaks.csv` lists them with owner and amount.")
    act = disc["actions"]
    L += ["", "**Actions from forecast calls:**"]
    if act:
        L.append(f"- {act['actions']} actions, {act['open']} open as of the as-of date; {act['carried_forward_open']} "
                 f"carried forward (still open at the next call), of which {act['carried_unowned']} have no owner and "
                 f"{act['carried_overdue']} are past their due date. Open with no due date: {act['no_due_date']}.")
        if act["done_by_next_call"] is not None:
            L.append(f"- Done by the next call: {pct(act['done_by_next_call'])} of {act['measured']} (the wiki's "
                     "suggested completion measure; no source benchmarks it).")
        flagged = [r for r in act["rows"] if r["carried_forward"] == "yes" and r["status"] in ("open", "overdue")
                   and r["flags"]]
        for r in flagged[:10]:
            L.append(f"- {r['call_date']}: {r['action']} ({r['owner'] or 'no owner'}; due {r['due'] or 'none'}): "
                     f"{r['flags']}.")
        L.append("- Every action: `review_actions.csv`.")
    else:
        why = next((n[len("Review actions: "):] for n in disc["notes"] if n.startswith("Review actions: ")), None)
        L.append("- Not assessed: no actions log (a list with the call date, action, owner, due date and done date)." if not why else
                 "- Not assessed: " + why.replace("actions log: not assessed, ", ""))
    return L


def _main():
    try:
        return run()
    except InputError as e:
        return err(str(e))
    except Exception as e:  # never show a traceback: report the error as JSON
        return err(f"unexpected error ({type(e).__name__}): {e}")


def run():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--opportunities", required=True)
    ap.add_argument("--targets")
    ap.add_argument("--stage-history")
    ap.add_argument("--close-date-history")
    ap.add_argument("--snapshots")
    ap.add_argument("--forecast-calls")
    ap.add_argument("--call-calendar", help="forecast-call calendar: call_date and optional cutoff per call")
    ap.add_argument("--field-history", help="opportunity field history: opportunity_id, field, changed_at")
    ap.add_argument("--actions-log", help="actions from forecast calls: call_date, action, owner, due, done")
    ap.add_argument("--as-of")
    ap.add_argument("--fiscal-year-start", type=int)
    ap.add_argument("--currency", help="ISO code of the amounts (e.g. EUR) when the export has no currency column")
    ap.add_argument("--config")
    ap.add_argument("--coverage-target", type=float,
                    help="your stated pipeline coverage rule (e.g. 3); per segment: coverage_target_by_segment in --config")
    ap.add_argument("--prep", action="store_true",
                    help="profile the files and propose a config in the user's own names, then stop")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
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
    if a.coverage_target is not None:
        cfg["coverage_target"] = a.coverage_target
    problem = check_config(cfg)
    if problem:
        return err(f"config: {problem}")
    set_labels(cfg)
    if "names" in cfg:   # recorded under one key, which the dashboards read
        cfg.pop("names")
        cfg["category_names"] = dict(LABELS["category_names"])
    if a.prep:
        return prep(a)
    if not a.targets:
        return err("--targets is required (only --prep runs without it)")
    fy = int(cfg["fiscal_year_start_month"])

    # forecast-call discipline: only with its inputs (or the config key), so other runs are unchanged
    disc_on = bool(a.call_calendar or a.field_history or a.actions_log or cfg.get("forecast_discipline"))
    if disc_on:
        for k, v in fdisc.ALIASES.items():
            ALIASES[k] = ALIASES.get(k, []) + [x for x in v if x not in ALIASES.get(k, [])]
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

    if a.currency and not norm_currency(a.currency):
        return err(f"--currency: '{a.currency}' is not a three-letter ISO code such as USD or EUR")
    cur_check = resolve_currency(raw, a.currency)
    CURRENCY.update(code=cur_check["code"], mixed=cur_check["mixed"])
    hrows = read_table(a.stage_history, "stage_history", stats) if a.stage_history else []
    snaps_raw = read_table(a.snapshots, "snapshots", stats) if a.snapshots else []
    cdh_raw = read_table(a.close_date_history, "close_date_history", stats) if a.close_date_history else []
    calls_raw = read_table(a.forecast_calls, "forecast_calls", stats) if a.forecast_calls else []
    stats["stated_order"] = cfg.get("date_order")
    stats["other_files"] = dates_rule.agreed({
        "opportunities": raw, "targets": traw, "stage_history": hrows, "snapshots": snaps_raw, "close_date_history": cdh_raw,
        "forecast_calls": calls_raw, **{k: read_table(getattr(a, k), k) for k in ("call_calendar", "field_history", "actions_log")
                                        if getattr(a, k, None)}})
    deals_all = load_deals(raw, cfg, stats)
    found = columns(raw)            # without a date column the set order doesn't fit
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
    export_ids = {d["id"] for d in deals}
    by_key = {id_key(i): i for i in export_ids}
    for label, rows_ in (("stage_history", hrows), ("snapshots", snaps_raw), ("close_date_history", cdh_raw)):
        join_ids(rows_, by_key, label, stats)
        j = stats["joined"].get(label)
        if j and not j["matched"]:
            not_assessed.append(f"{label.replace('_', ' ').capitalize()}: the IDs don't join: none of its {j['rows']} rows "
                                "has an ID that is in the opportunity export, so the file was not used. Export both "
                                "with the same record ID.")
            rows_.clear()
        elif j and j["matched_share"] < JOIN_MIN:
            stats["notes"].append(f"{label.replace('_', ' ').capitalize()}: only {j['matched']} of {j['rows']} rows "
                                  f"({j['matched_share']:.0%}) have an ID that is in the opportunity export.")
    hist = build_history(hrows, stats, cfg) if hrows else {}
    if undecided_note("stage_history", stats):
        not_assessed.append(undecided_note("stage_history", stats))
        hist, hrows = {}, []

    if a.as_of:
        as_of = to_date(a.as_of)
        if not as_of:
            return err(f"--as-of '{a.as_of}' is not a date; use YYYY-MM-DD")
    else:
        cands = [d["created"] for d in deals if d["created"]] + \
                [d["close"] for d in deals if d["close"] and d["status"] in ("won", "lost")] + \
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
        if undecided_note("snapshots", stats):
            not_assessed.append(undecided_note("snapshots", stats))
            sd = [None] * len(sd)
        for r, d0, c0, a0 in zip(snaps_raw, sd, sc, sa):
            if d0 and d0 > as_of:
                snaps_after += 1
            elif d0 and r.get("id"):
                st, _, _ = norm_status(r.get("status"), r.get("stage"), "", cfg)
                snaps[d0][r["id"]] = {"amount": a0 or 0.0, "close": c0, "status": st,
                                      "category": norm_category(r.get("forecast_category")), "stage": r.get("stage", "")}
    # usage and hybrid deals: snapshot amounts on the same committed basis as the deal (committed / expected)
    usage_ratio = {d["id"]: (d["amount"] / d["expected_amount"] if d["expected_amount"] else None)
                   for d in deals if d.get("expected_amount") is not None}
    for rows_ in snaps.values():
        for oid, r in rows_.items():
            if oid in usage_ratio:
                r["amount"] = (r["amount"] * usage_ratio[oid] if usage_ratio[oid] is not None
                               else by_amount(deals, oid))
    unjoined = {s: share for s, share in ((s, joined_share(x, export_ids)) for s, x in snaps.items()) if share < JOIN_MIN}
    for s in unjoined:       # its deals can't be followed to their outcome: they would all look lost
        del snaps[s]
    if unjoined:
        not_assessed.append(f"Snapshots: {len(unjoined)} of {len(unjoined) + len(snaps)} were not used because their IDs "
                            f"don't join the opportunity export: {min(unjoined.values()):.0%} to "
                            f"{max(unjoined.values()):.0%} of their open pipeline was found there "
                            f"({JOIN_MIN:.0%} needed). Export both with the same record ID.")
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
        if undecided_note("close_date_history", stats):
            not_assessed.append(undecided_note("close_date_history", stats))
            ch, cdh_raw = [], []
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
    # nothing after the outcome is part of the path: a closed deal's entries after its close date are left out
    closed_on = {d["id"]: d["close"] for d in deals if d["status"] in ("won", "lost") and d["close"]}
    hist_after_close = sum(1 for k, e in hist.items() for _, x in e if k in closed_on and x > closed_on[k])
    hist = {k: v for k, v in ((k, [(s, x) for s, x in e if k not in closed_on or x <= closed_on[k]])
                              for k, e in hist.items()) if v}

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
        # a never-a-deal record (duplicate, junk) is not reopened: it was never pipeline. Unqualified ones are,
        # like lost deals: they were real candidates before the as-of date
        reopened = d["status"] != "open" and d["close"] and d["close"] > as_of and \
            not (d["status"] == "excluded" and d.get("exclusion") == "not a deal")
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
    deals, excl = apply_exclusions(kept, hist, order if hist else [], cfg)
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
    cycles = sales_cycle(closed, hist, order if hist else [], cfg)
    cycle = cycles["won_median"]
    if cfg["acceptance_stage"] and cycles["start"] == "created date":
        not_assessed.append("Sales cycle from acceptance: " + ("acceptance_stage is not in the stage order" if hist else
                            "no stage history") + ", so the cycle runs from the created date and includes time "
                            "before qualification.")
    if cycle is not None and cycle <= 0 and (cycles["won_median_from_created"] or 0) > 0:
        not_assessed.append(f"Sales cycle from acceptance: {cycles['won_same_day']} of {cycles['won_n']} won deals reached "
                            f"{cfg['acceptance_stage']} on the day they closed, so acceptance was logged at close and the "
                            "median is 0 days. Velocity is left blank. From the created date the median is "
                            f"{num_txt(cycles['won_median_from_created'])} days.")
    # Kaplan-Meier time to win: won deals closed in the window are events; open deals are censored at their age
    ttw = km_quantiles([((d["close"] - d["created"]).days, True) for d in won_hist if d["created"]] +
                       [((as_of - d["created"]).days, False) for d in live if d["created"]])
    ttw["won_only_median"] = cycles["won_median_from_created"]   # the same clock as the estimate beside it
    ttw["small_sample"] = ttw["n"] < cfg["small_sample_n"]

    # ----- losses by reason -----
    lost_all = [d for d in closed_all if d["status"] == "lost"]
    competitor_known = "competitor" in found
    loss_rows, loss_meta = None, None
    if "loss_reason" in found or competitor_known:
        loss_rows = loss_reasons(lost_all, [k for k in ("segment", "source", "owner") if k in found], competitor_known, cfg)
        loss_meta = loss_reason_meta(loss_rows, cfg)
    else:
        not_assessed.append("Losses by reason: no loss reason or competitor column.")

    # ----- stage conversion -----
    stab, medians, stage_prob, prob_conflicts = [], {}, None, []
    cohorts = None
    pdiff, pmeta = [], None
    crm_by_stage = defaultdict(list)
    for d in live:
        if d["probability"] is not None:
            crm_by_stage[d["stage"]].append(d["probability"])
    crm_prob = {s_: statistics.median(v) for s_, v in crm_by_stage.items()}
    if hist:
        closed_ids = {d["id"] for d in closed}
        hist_window = {k: v for k, v in hist.items() if k in closed_ids or by_id.get(k, {}).get("status") == "open"}
        stab = stage_table(hist_window, by_id, order, cfg)
        # the wiki's cohort view: every deal by the day it reached the stage in the history quarters, open ones too
        crow = entry_cohorts(hist, by_id, order, win_start, cq_start, cfg)
        cohorts = {"from": win_start.isoformat(), "to": (cq_start - dt.timedelta(days=1)).isoformat(),
                   "open_flag": cfg["cohort_open_flag"], "rows": crow,
                   "definition": "deals that entered the stage (or a later one) in the window, followed to the as-of "
                                 "date: advanced / entered, by count and by current amount"}
        for r, c in zip(stab, crow):
            r.update({"cohort_entered": c["entered"], "cohort_advanced": c["advanced"], "cohort_open": c["open"],
                      "cohort_conversion": c["conversion"], "cohort_conversion_low": c["conversion_low"],
                      "cohort_conversion_high": c["conversion_high"], "cohort_conversion_value": c["conversion_value"],
                      "cohort_maturing": c["maturing"]})
        medians = stage_medians(hist_window, by_id, order, cfg)
        skm = stage_time_km(hist_window, by_id, as_of)
        stage_prob = {r["stage"]: r["win_probability"] for r in stab if r["win_probability"] is not None}
        for r in stab:
            r["median_days"] = medians.get((r["stage"], None))
            ods = [d for d in live if d["stage"] == r["stage"]]
            r["open_deals"] = len(ods)
            r["open_amount"] = math.fsum(map(amt, ods))
            k_ = skm.get(r["stage"], km_quantiles([]))
            r.update(km_median_days=k_["median"], km_p75_days=k_["p75"], km_n=k_["n"], km_censored=k_["censored"])
        pdiff, pmeta = path_diff(hist, by_id, closed_ids, cfg["path_window"], cfg)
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
    if not hist:
        not_assessed.append("Won vs lost stage paths: no stage history.")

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
    conv_why = "no closed history to measure your own conversion"
    week3_snaps = []   # (quarter start, end, week-3 snapshot) per history quarter, for the stated coverage rule
    w3a, w3b = cfg["week3_days"]
    for lab in hist_labels:
        _, qs, qe = quarter_from_label(lab, fy)
        cands = [s for s in snap_dates if qs + dt.timedelta(days=w3a) <= s <= qs + dt.timedelta(days=w3b)]
        if not cands:
            continue
        s0 = cands[0]
        week3_snaps.append((qs, qe, s0))
        row = fixed_point_conversion(snaps[s0], s0, qs, qe, by_id,
                                     [d for d in closed_all if d["status"] == "won" and qs <= d["close"] <= qe])
        if row:
            conv_rows.append({"quarter": lab, "snapshot": s0.isoformat(), **row})
    all_bookings = statistics.mean(r["bookings_to_pipeline"] for r in conv_rows) if conv_rows else None
    if conv_rows:
        conversion = statistics.mean(r["conversion"] for r in conv_rows)
        conv_basis = f"week-3 pipeline conversion, mean of {len(conv_rows)} quarter(s)"
    elif wr["used_value"]:
        conversion = wr["used_value"]
        conv_basis = f"{wr['used']} win rate by value, the fallback when there are no week-3 snapshots"
    elif closed:
        conv_why = f"none of the {plural(len(closed), 'deal')} closed in the window was won with an amount"
    if not conv_rows and (unjoined or stats["joined"].get("snapshots", {}).get("matched") == 0):
        conversion, conv_basis = None, None          # no stand-in: the file that measures it is there but doesn't join
        conv_why = "the snapshots' IDs don't join the opportunity export, see Data readiness"
    elif conversion == 0:
        conv_why = (f"none of the pipeline open at week 3 closed won in the quarter, in {len(conv_rows)} quarter(s): at 0% "
                    "no coverage multiple covers the target")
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
        rows_ = in_quarter_open(snaps[s0], qs, qe)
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
        if conv_rows and offset > w3b:   # later in the quarter, the good deals have already closed
            fc_basis += "; there was no snapshot at this point in past quarters, so this runs high"

    # ----- targets and coverage -----
    tdates = parse_dates(traw, "period_start", "targets.period_start", stats,
                         file_date_order(traw, ["period_start"], "targets", stats))
    if undecided_note("targets", stats) and not (stats["date_checks"][-1]["columns_withheld"] or any(r.get("period") for r in traw)):
        raise InputError(undecided_note("targets", stats))
    tvals = parse_nums(traw, "target", "targets.target", stats)
    team_t, rep_t, type_t = defaultdict(float), defaultdict(float), defaultdict(float)
    for r, d0, v in zip(traw, tdates, tvals):
        q = quarter_from_label(r["period"], fy) if r.get("period") else (fiscal_quarter(d0, fy) if d0 else None)
        if not q or v is None:
            stats["parse_failures"]["targets.period"] += 0 if q else 1
            continue
        if r.get("type") and not r.get("owner"):   # a target for one deal type
            type_t[(r["type"], q[0])] += v
            continue
        (rep_t if r.get("owner") else team_t)[(r.get("owner"), q[0])] += v
    for (rep, lab), v in list(rep_t.items()):
        if (None, lab) not in team_t:
            team_t[("sum", lab)] += v
    for (typ, lab), v in list(type_t.items()):
        if (None, lab) not in team_t and ("sum", lab) not in team_t:
            team_t[("types", lab)] += v

    def team_target(lab):
        return team_t.get((None, lab)) or team_t.get(("sum", lab)) or team_t.get(("types", lab))

    def in_q(d, qs, qe):
        return d["close"] and qs <= d["close"] <= qe

    cov = {}
    for key, lab, qs, qe in (("current", cur_label, cq_start, cq_end), ("next", nxt_label, nq_start, nq_end)):
        won_q = math.fsum(amt(d) for d in closed_all if d["status"] == "won" and in_q(d, qs, qe))
        pipe = math.fsum(amt(d) for d in live if in_q(d, qs, qe))
        c = coverage(team_target(lab), won_q, pipe, tcov)
        c["period"] = lab
        if "last_activity" in found:   # coverage with stale deals removed (no activity in stale_activity_days)
            stale = math.fsum(amt(d) for d in live if in_q(d, qs, qe) and is_stale(d, as_of, cfg))
            c.update(stale_pipeline=stale, open_pipeline_not_stale=pipe - stale,
                     total_not_stale=(pipe - stale) / c["target"] if c["target"] else None)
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
    by_type = None
    if "type" in found:
        types = type_split(closed, closed_all, live, (("current", cur_label, cq_start, cq_end),
                                                      ("next", nxt_label, nq_start, nq_end)),
                           type_t, tcov, cfg, nd_known)
        by_type = {"types": types, "blended": len(types) > 1,
                   "typed_targets": bool(type_t)}
    by_source = by_segment = None
    if "source" in found:
        by_source = by_group("source")
        by_source["win_rates"] = group_win_rates(closed, "source", cfg, nd_known)
        overall = open_by_group(live, "source", None)
        top = max(overall, key=lambda r: (r["share"] or 0, r["group"]), default=None)
        by_source["concentrated"] = {"source": top["group"], "share": top["share"]} \
            if top and top["share"] is not None and top["share"] > cfg["source_concentration"] else None
        by_source["largest"] = {"source": top["group"], "share": top["share"]} if top else None
        # the same flag per quarter shown: one quarter can hang on one source while all open pipeline does not
        by_source["concentrated_quarters"] = [
            {"period": per, "source": r["group"], "share": r["share"], "open_pipeline": r["open_pipeline"]}
            for k_, per in (("current", cur_label), ("next", nxt_label))
            for r in by_source["open"][k_] if r["share"] is not None and r["share"] > cfg["source_concentration"]]
    else:
        not_assessed.append("By source: no source column in the opportunities file.")
    if "segment" in found:
        by_segment = by_group("segment")
    cov_rule = coverage_rule(cfg, conversion, conv_basis, conv_why, closed, closed_all, snaps, week3_snaps, by_id,
                             sorted({d["segment"] for d in closed + live if d["segment"]}) if "segment" in found else [],
                             nd_known)

    # ----- velocity and net new -----
    # wiki metrics/sales-velocity.md: qualified opportunities only, and each deal type apart
    segs = sorted({d["segment"] for d in deals if d["segment"]}) if "segment" in found else []
    # a cut needs a known stage order: the file order of open stages could put Negotiation before Qualified
    order_known = order_src in ("config", "inferred from stage history", "numeric prefix")
    q_stage, q_source = qualified_cut(cfg, order) if order_known else (None, None)
    q_idx = {s_: i for i, s_ in enumerate(order)}

    def qualified(d):
        return q_stage is None or (d["stage"] in q_idx and q_idx[d["stage"]] >= q_idx[q_stage])
    kinds = sorted({type_kind(d["type"]) for d in closed + live}) if "type" in found else []
    blended = len(kinds) > 1
    vel, vel_type = [], []
    for seg, kind in [(None, None)] + [(x, None) for x in segs] + [(None, k) for k in kinds if blended]:
        cl = [d for d in closed if (seg is None or d["segment"] == seg) and (kind is None or type_kind(d["type"]) == kind)]
        op = [d for d in live if (seg is None or d["segment"] == seg) and (kind is None or type_kind(d["type"]) == kind)]
        qop = [d for d in op if qualified(d)]
        w = win_rates(cl, cfg, nd_known)
        wn = [d for d in cl if d["status"] == "won"]
        avg = statistics.mean(map(amt, wn)) if wn else None
        days = [d["cycle"] for d in wn if d["cycle"] is not None]
        cyc = statistics.median(days) if days else None
        enough = len(cl) >= cfg["segment_min_n"]
        (vel if kind is None else vel_type).append({"segment": seg or "all", "deal_type": kind or "all", "blended": blended and kind is None,
                    "open_deals": len(op), "qualified_open_deals": len(qop),
                    "avg_won": avg, "win_rate": w["used_count"],
                    "cycle_days": cyc, "closed_n": len(cl), "enough": enough,
                    "velocity_per_day": velocity(len(qop), avg, w["used_count"], cyc) if enough else None,
                    "win_rate_n": w["used_n"], "win_rate_low": w["used_low"], "win_rate_high": w["used_high"]})
    vel_basis = {"qualified_stage": q_stage, "source": q_source,
                 "open_counted": "qualified" if q_stage else "all open",
                 "open_not_qualified": sum(1 for d in live if not qualified(d)),
                 "open_stage_not_in_order": sum(1 for d in live if q_stage and d["stage"] not in q_idx),
                 "by_type": blended, "types": kinds,
                 "definition": "qualified open deals x average won deal x win rate / median won cycle days, "
                               "per deal type when the data has one"}
    vel_basis["order_known"] = order_known
    if not q_stage:
        not_assessed.append("Velocity from qualified deals: " + (
            "no stage marks a deal as qualified (none is named Qualified and none was set)" if order_known else
            "the stage order is unknown (no stage history and none given), so no stage can mark a deal as qualified")
            + ", so every open deal counts, qualified or not.")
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
    dated_changes = {oid for oid, *_ in cdh_rows}
    for d in deals:
        d["slip"] = None
        # a snapshot shows the close date on its day: the first one set only if the deal was new then
        tl = timeline.get(d["id"])
        d["first_close_known"] = bool(d["original_close"] or d["id"] in dated_changes or (
            tl and d["created"] and (min(tl)[0] - d["created"]).days <= FIRST_SNAPSHOT_DAYS))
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
    prates = push_rates(open_deals, as_of, (("owner", "owner"),) * bool(owner_known) + (("stage", "stage"),))
    slippage["push_rate"] = prates[0] if prates else None
    if slip_basis:
        hs = [d for d in closed if d["slip"]]
        p_ = [d for d in hs if d["slip"]["flagged"]]
        np_ = [d for d in hs if not d["slip"]["flagged"]]
        if len(p_) >= cfg["segment_min_n"] and len(np_) >= cfg["segment_min_n"]:
            xp, xo = sum(d["status"] == "won" for d in p_), sum(d["status"] == "won" for d in np_)
            pv = two_proportion_p(xp, len(p_), xo, len(np_))
            slippage["historical"] = {"pushed_n": len(p_), "pushed_win": xp / len(p_), "other_n": len(np_),
                                      "other_win": xo / len(np_), "p_value": pv,
                                      "pushed_interval": list(ci(xp, len(p_))), "other_interval": list(ci(xo, len(np_))),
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
    snap_rates = snapshot_category_rates(snaps, snap_dates, hist_labels, fy, cfg["week3_days"], by_id) \
        if snap_dates else {}
    from_snap = "commit" in snap_rates
    crates = snap_rates if from_snap else (category_rates(closed) if closed else {})
    # weights for the category forecast and the simulation: a snapshot rate only on commit_min_n+ deals, else the
    # closed-deal rate (it runs high, but a rate on two deals swings the forecast more), else the thin snapshot rate
    weight_rates, weight_basis = dict(crates), {c: ("snapshot" if from_snap else "closed deals") for c in crates}
    if from_snap:
        closed_rates = category_rates(closed) if closed else {}
        for c, v in snap_rates.items():
            if v["n"] < cfg["commit_min_n"] and c in closed_rates:
                weight_rates[c], weight_basis[c] = closed_rates[c], "closed deals (under %d at week 3)" % cfg["commit_min_n"]
    cq = None
    if "commit" in crates:
        rep_rates = {}
        for rep in sorted({d["owner"] for d in closed if d["owner"]}) if owner_known else []:
            rr = (snapshot_category_rates(snaps, snap_dates, hist_labels, fy, cfg["week3_days"], by_id, owner=rep)
                  if from_snap else category_rates([d for d in closed if d["owner"] == rep])).get("commit")
            if rr and rr["n"] >= cfg["rep_commit_min_n"]:
                rep_rates[rep] = rr
        cq = {"rate": crates["commit"]["rate"], "n": crates["commit"]["n"],
              "low": crates["commit"]["low"], "high": crates["commit"]["high"],
              "enough": crates["commit"]["n"] >= cfg["commit_min_n"],
              "below_goal": crates["commit"]["rate"] < cfg["commit_close_goal"] and crates["commit"]["n"] >= cfg["commit_min_n"],
              "basis": "snapshot" if from_snap else "closed deals",
              "won": crates["commit"].get("won"), "lost": crates["commit"].get("lost"),
              "pushed": crates["commit"].get("pushed"), "value_rate": crates["commit"].get("value_rate"),
              "source": (f"{nm('commit', 'commit')} at the week-3 snapshot of {crates['commit']['quarters']} past "
                         f"quarter(s), won by quarter end; {crates['commit']['pushed']} pushed past the quarter and "
                         f"{crates['commit']['lost']} lost count as slips") if from_snap else
              ("category at last snapshot before close" if snap_dates else
               "forecast category still on the closed deal, so approximate") +
              "; closed deals only, so deals pushed out of the quarter never count and this runs high",
              "reps": {k: {"rate": round(v["rate"], 3), "n": v["n"], "low": v["low"], "high": v["high"]}
                       for k, v in rep_rates.items()}}
    elif closed:
        not_assessed.append(f"{nm('commit', 'Commit')} close rate: closed deals carry no {nm('commit', 'Commit')} category (export shows only Closed or nothing).")
    else:
        not_assessed.append(f"{nm('commit', 'Commit')} close rate: no closed deals in the history window.")

    # ----- forecast -----
    calls = []
    calls_after = calls_undated = 0
    if calls_raw:
        cd = parse_dates(calls_raw, "call_date", "forecast_calls.call_date", stats,
                         file_date_order(calls_raw, ["call_date"], "forecast_calls", stats))
        if undecided_note("forecast_calls", stats):
            not_assessed.append(undecided_note("forecast_calls", stats))
            calls_raw, cd = [], []
        cf = parse_nums(calls_raw, "forecast", "forecast_calls.forecast", stats)
        ca = parse_nums(calls_raw, "actual", "forecast_calls.actual", stats)
        for r, d0, f0, a0 in zip(calls_raw, cd, cf, ca):
            if a.as_of and d0 and d0 > as_of:   # a call made after an explicit as-of was not known then
                calls_after += 1
                continue
            q = quarter_from_label(r.get("period"), fy) if r.get("period") else (fiscal_quarter(d0, fy) if d0 else None)
            if a.as_of and not d0 and q and q[2] >= as_of:
                # An undated call for a quarter still open at the as-of may have been made after it (in a
                # backtest, the quarter-end call), so it cannot stand in as what the rep said then.
                calls_undated += 1
                continue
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
                     weight_rates or None, fc_conv, fc_basis, rep_call if key == "current" else None,
                     prob_label or "stage's historical win probability")
        f["period"] = lab
        if key == "current":
            rep_won = defaultdict(float)
            for d in closed_all:
                if d["status"] == "won" and in_q(d, qs, qe) and d["owner"]:
                    rep_won[d["owner"]] += amt(d)
            f.update(call_won_check(rep_call, won_q, cur_calls if owner_known else {}, rep_won))
        else:
            f.update(call_won_check(None, won_q, {}, {}))
        # simulated range: each open deal wins with its historical stage (else category) win probability
        sim_rates, sim_by = None, None
        if stage_prob and prob_src.startswith("own"):
            sim_rates, sim_by = stage_prob, "stage"
        elif crates and has_cat:
            sim_rates, sim_by = {c: v["rate"] for c, v in weight_rates.items()}, "category"
        f["simulation"] = None
        if sim_rates is not None:
            sim = simulate(won_q, [(d["id"], amt(d), sim_rates.get(d[sim_by], 0.0)) for d in oq],
                           cfg["simulation_runs"], cfg["simulation_seed"])
            miss = [d for d in oq if d[sim_by] not in sim_rates]
            sim.update(by=sim_by, unrated=len(miss),
                       p10_above_best_case=f["high"] is not None and sim["p10"] > f["high"] + 0.005)
            f["simulation"] = sim
            f["rows"].append({"method": "simulated (P50)", "amount": sim["p50"], "open_deals": len(oq), "p10": sim["p10"],
                              "p90": sim["p90"],
                              "basis": f"closed won + {sim['runs']:,} seeded runs (seed {sim['seed']}) in which each open deal "
                                       f"wins with its {sim_by}'s historical win probability; P10 {money(sim['p10'])}, "
                                       f"P90 {money(sim['p90'])}; not back-tested; not in the point estimate"
                                       + (f"; {len(miss)} open deals have no rate and never win" if miss else "")})
        if stage_prob is not None and key == "current":
            # two lists for two questions: commit deals most likely to fall short (a call above the model), and the
            # open deals outside commit the model still counts on (a call below it: the call may leave them out)
            f["gap_drivers"] = sorted(
                ({"id": d["id"], "account": d["account"], "owner": d["owner"], "stage": d["stage"], "amount": amt(d),
                  "stage_probability": stage_prob.get(d["stage"]), "shortfall": amt(d) * (1 - stage_prob.get(d["stage"], 0))}
                 for d in oq if d["category"] == "commit"), key=lambda x: (-x["shortfall"], x["id"]))[:5]
            f["model_deals"] = sorted(
                ({"id": d["id"], "account": d["account"], "owner": d["owner"], "stage": d["stage"], "amount": amt(d),
                  "category": d["category"], "stage_probability": stage_prob[d["stage"]],
                  "expected": amt(d) * stage_prob[d["stage"]]}
                 for d in oq if d["category"] != "commit" and amt(d) * (stage_prob.get(d["stage"]) or 0) > 0), key=lambda x: (-x["expected"], x["id"]))[:5]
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
        acc = rep_accuracy(calls, actual, completed, cfg, pick=lambda cs: early_calls(cs, cfg, fy))
        picked = [c for c in early_calls(calls, cfg, fy) if c["period"] in completed]
        latest = rep_accuracy(calls, actual, completed, cfg)
        acc.update(basis=f"call standing on day {cfg['accuracy_snapshot_day']} of the quarter",
                   late_first_calls=sum(c["pick"] == "late" for c in picked),
                   undated_calls=sum(c["pick"] == "undated" for c in picked),
                   latest_call={"team_bias": latest["team_bias"], "team_accuracy": latest["team_accuracy"],
                                "reps": {r["owner"]: {"accuracy": r["accuracy"], "bias": r["bias"]}
                                         for r in latest["reps"]},
                                "note": "the last call of the quarter flatters accuracy; shown for comparison only"})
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
        not_assessed.append(f"{nm('commit', 'Commit')} deals with no recent activity: no last activity date column.")
    if not nextstep_known:
        not_assessed.append("Next step checks: no next step or next step date column.")
    dm_flag_known, dm_role_known, meet_known = "decision_maker" in found, "contact_role" in found, "next_meeting" in found
    dm_known = dm_flag_known or dm_role_known
    if not dm_known:
        not_assessed.append("No decision-maker contact: no contact role or title column, and no decision-maker column.")
    if not meet_known:
        not_assessed.append(f"{nm('commit', 'Commit')} with no next meeting: no next meeting date column.")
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
            elif s["days"] >= cfg["push_days"] or s.get("later_month"):
                reasons.append(("pushed", f"close date pushed {s['days']} days"
                                + (" into a later month" if s["days"] < cfg["push_days"] else "")))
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
        if activity_known and d["category"] != "commit" and is_stale(d, as_of, cfg):
            days = (as_of - d["last_activity"]).days if d["last_activity"] else None
            reasons.append(("stale_activity", f"no activity in {days} days" if days is not None else "no recorded activity"))
        if d["category"] == "commit" and s and ((s["pushes"] or 0) >= cfg["commit_push_count"] or s["out_of_quarter"]):
            reasons.append(("commit_pushed", f"{nm('commit', 'commit')} pushed {s['pushes'] or 0} times"
                            + (" and out of the quarter" if s["out_of_quarter"] else "")
                            + "; reconfirm the date with the buyer or move it down a category"))
        if d["category"] == "commit":
            if activity_known and not d["activity_unknown"] and (not d["last_activity"] or (as_of - d["last_activity"]).days > cfg["commit_activity_days"]):
                days = (as_of - d["last_activity"]).days if d["last_activity"] else None
                reasons.append(("commit_quiet", f"{nm('commit', 'commit')} with no activity in {days} days" if days is not None
                                else f"{nm('commit', 'commit')} with no recorded activity"))
            if cq and cq["enough"]:
                rr = cq["reps"].get(d["owner"])
                rate, who = (rr["rate"], f"{d['owner']}'s {nm('commit', 'commit')} deals") if rr else (cq["rate"], f"{nm('commit', 'commit')} deals here")
                if rate < cfg["commit_close_goal"]:
                    reasons.append(("commit_weak_rate", f"{nm('commit', 'commit')}, but {who} have closed at {rate:.0%} "
                                                        f"(goal {cfg['commit_close_goal']:.0%}+)"))
            if p_stage is not None and p_stage < cfg["commit_stage_min"]:
                reasons.append(("commit_early_stage", f"{nm('commit', 'commit')} at a stage that has won {p_stage:.0%} of the time"))
            if meet_known and (not d["next_meeting"] or d["next_meeting"] < as_of):
                reasons.append(("commit_no_meeting", f"{nm('commit', 'commit')} with no next meeting booked"))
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
                          "segment": d["segment"], "stage": d["stage"], "forecast_category": nm(d["category"], d["category"]),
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
                          "basis": r["basis"] if r["amount"] is not None else "not assessed",
                          "p10": r.get("p10", ""), "p90": r.get("p90", "")})
        frows.append({"period": f["period"], "method": "range low (commit)", "amount": "" if f["low"] is None else f["low"],
                      "basis": f"rep roll-up {nm('commit', 'commit')}"})
        frows.append({"period": f["period"], "method": "range high (best case)", "amount": "" if f["high"] is None else f["high"],
                      "basis": f"rep roll-up {nm('best case', 'best case')}"})
        frows.append({"period": f["period"], "method": "point estimate", "amount": "" if f["point"] is None else round(f["point"], 2),
                      "basis": f"median of {f['n_models']} model method(s)" if f["point"] is not None else "not assessed"})
    write_csv(os.path.join(a.out, "forecast.csv"), frows, ["period", "method", "amount", "open_deals", "basis", "p10", "p90"])
    write_csv(os.path.join(a.out, "stage_conversion.csv"), stab,
              ["order", "stage", "reached", "entered", "skipped_share", "conversion_to_next", "win_probability",
               "trusted", "median_days", "open_deals", "open_amount", "below_earlier_stage", "conversion_n",
               "conversion_low", "conversion_high", "win_probability_low", "win_probability_high", "small_sample",
               "km_median_days", "km_p75_days", "km_n", "km_censored", "won", "cohort_entered", "cohort_advanced",
               "cohort_open", "cohort_conversion", "cohort_conversion_low", "cohort_conversion_high",
               "cohort_conversion_value", "cohort_maturing"])
    if slip_basis and prates:
        write_csv(os.path.join(a.out, "close_date_push_rate.csv"), prates, PUSH_RATE_HEAD)
    write_csv(os.path.join(a.out, "losses_by_reason.csv"), loss_rows or [],
              ["group_by", "group", "reason", "competitor", "lost_count", "lost_amount", "share", "share_text",
               "amount_share", "rest_share", "rest_text", "differential", "p_value", "small_sample", "tested",
               "stands_out"])
    write_csv(os.path.join(a.out, "call_trajectory.csv"), trajectory or [],
              ["owner", "period", "calls", "first", "mid", "latest", "actual", "first_vs_actual", "mid_vs_actual",
               "latest_vs_actual", "swing", "late_moving"])
    write_csv(os.path.join(a.out, "stage_path_diff.csv"), pdiff,
              ["transition", "won_count", "won_n", "won_share", "lost_count", "lost_n", "lost_share", "difference", "n",
               "won_low", "won_high", "lost_low", "lost_high", "p_value", "small_sample"])

    # ----- recommendations -----
    recs = []
    nq = cov["next"]
    if nq["gap"]:
        past = [r["created"] for r in nn if r["quarter"] != cur_label and r["created"] is not None]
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
        recs.append({"when": "this week", "what": f"Apply a written {nm('commit', 'commit')} test (authority to buy, confirmed timeline, mutual "
                     f"action plan started, purchase process understood, reason to buy now) and move {nm('commit', 'commit')} deals that fail it to {nm('best case', 'best case')}",
                     "why": f"commit deals have closed at {cq['rate']:.0%} over {cq['n']} deals, against a {cfg['commit_close_goal']:.0%}+ expectation",
                     "measure": f"{nm('commit', 'commit')} close rate per quarter", "owner": "sales leader", "effort": "S", "decision": True})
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
                     f"pushed {cfg['push_days']}+ days, into a later month or out of the quarter",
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
                     "why": f"{conc['source']} holds {conc['share']:.0%} of all open pipeline (flag above "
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
    disc = None
    if disc_on:
        disc = discipline(a, cfg, stats, raw, found, deals, by_id, open_deals, snaps, snap_dates, hist_labels, fy, as_of)
        recs += disc.pop("recs")
        for name, rows_, fields in disc.pop("files"):
            write_csv(os.path.join(a.out, name), rows_, fields)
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
        "currency": cur_check["code"], "currency_check": cur_check,
        "config": cfg, "rows": {"opportunities": len(raw), "stage_history": len(hrows), "snapshots": len(snaps_raw),
                                "close_date_history": len(cdh_raw), "forecast_calls": len(calls_raw), "targets": len(traw),
                                "stage_history_after_as_of": hist_after, "snapshots_after_as_of": snaps_after,
                                "close_date_history_after_as_of": cdh_after,
                                **({"forecast_calls_after_as_of": calls_after} if calls_after else {}),
                                **({"forecast_calls_undated_set_aside": calls_undated} if calls_undated else {})},
        "as_of_rebuild": rebuild,
        "unmatched_columns": {k: v for k, v in stats["unmatched"].items() if v},
        "encodings": {k: v for k, v in stats["encodings"].items() if v},
        "history": {"quarters_with_closed_deals": quarters_with_history, "window": hist_labels, "closed_in_window": len(closed),
                    "indicative_only": indicative},
        "parse_failures": dict(stats["parse_failures"]), "mixed_date_formats": stats["mixed_date_formats"],
        "date_order": [dates_rule.public(c) for c in stats["date_checks"]], "id_join": stats["joined"],
        "hygiene": {k: (len(v) if isinstance(v, list) and k != "open_stage_not_in_order" else v) for k, v in hyg.items()},
        "stage_order": {"stages": order, "source": order_src},
        "win_rate": wr, "exclusions": excl, "by_type": by_type, "usage": stats.get("usage"), "median_won_cycle_days": cycle, "sales_cycle": cycles, "stage_probability_source": prob_src,
        "probability_conflicts": prob_conflicts,
        "coverage": {"conversion": conversion, "conversion_basis": conv_basis, "target_coverage": tcov, "target_coverage_why_not": None if tcov else conv_why,
                     # the quarter's whole bookings / week-3 pipeline: deals created after week 3 lift it
                     "bookings_to_pipeline": all_bookings, "all_bookings_coverage": target_coverage(all_bookings),
                     "rule_of_thumb": cfg["rule_of_thumb_coverage"], "week3": conv_rows, **cov},
        "velocity": vel, "velocity_by_type": vel_type, "velocity_basis": vel_basis,
        "stage_conversion_basis": "stage_conversion.csv reached, conversion_to_next and win_probability: closed deals in "
                                  "the history quarters with stage history (a close-date cohort; the win probability "
                                  "weights the stage forecast). The wiki's entry cohort is stage_cohorts and the cohort_* "
                                  "columns.", "stage_cohorts": cohorts, "net_new": nn, "aging": aging, "slippage": slippage, "waterfall": wf,
        "commit_quality": cq, "category_rates": crates, "category_weight_basis": weight_basis or None, "forecast": fcs, "accuracy": acc,
        "call_trajectory": trajectory, "by_source": by_source, "by_segment": by_segment, "push_reasons": push_reasons,
        "probability_not_rising": {"history": hist_not_rising, "crm": crm_not_rising},
        "risks": {"count": len(risks), "amount": math.fsum(r["amount"] for r in risks)},
        "stage_design": {"notes": notes, "skipped_stages": skipped, "seller_activity_stages": activity_stages,
                         "stage_count": len(order)},
        "not_assessed": not_assessed, "recommendations": recs,
        "time_to_win": ttw, "losses_by_reason": loss_rows, "loss_reason_tests": loss_meta, "stage_path_diff": {"meta": pmeta, "rows": len(pdiff)} if pmeta else None,
        "data_checks": {"dropped": {"stage entry after the deal closed": hist_after_close}},
    }
    if cov_rule is not None:   # only with a stated rule, so other runs are unchanged
        summary["coverage_rule"] = cov_rule
    if disc is not None:
        summary["rows"].update(disc.pop("rows"))
        summary["forecast_discipline"] = disc
    with open(os.path.join(a.out, "pipeline_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)

    # ----- report -----
    L = ["# Pipeline and forecast report", "",
         f"Data as of {as_of}. Fiscal year starts in month {fy}. Current quarter {cur_label} ({cq_start} to {cq_end}); "
         f"next quarter {nxt_label}. A fiscal year is named for the calendar year in which it ends, so with a "
         f"start month of {fy} the quarter starting {cq_start} is {cur_label}.", ""]
    L += ["## Data readiness", "",
          *[f"- **Dates:** {c['note']}" for c in dates_rule.first(stats["date_checks"])],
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
    if cur_check["mixed"]:
        L.append(f"- **Amounts in {len(cur_check['found'])} currencies** ({', '.join(cur_check['found'])}) are added as "
                 "written, not converted: totals, coverage and the forecast mix them. Convert to one currency, or "
                 "run once per currency, before relying on any amount.")
    elif cur_check["conflict"]:
        L.append(f"- Amounts read as {cur_check['code']} (the currency you gave), but the export also states "
                 f"{', '.join(cur_check['conflict'])}: check that every amount is in {cur_check['code']}.")
    elif cur_check["code"]:
        L.append(f"- Amounts are in {cur_check['code']} ({'the currency you gave' if cur_check['source'] == '--currency' else 'from the ' + cur_check['source']}).")
    else:
        L.append("- No currency stated (no currency column, no sign on the amounts, and none given): amounts are shown with $.")
    dates = [d["created"] for d in deals if d["created"]] + [d["close"] for d in deals if d["close"]]
    if dates:
        L.append(f"- Dates run from {min(dates)} to {max(dates)}.")
    L.append(f"- Closed history: {quarters_with_history} quarter(s) with closed deals before {cur_label}; "
             f"{len(closed)} deals closed in the {hq}-quarter window ({hist_labels[0]} to {hist_labels[-1]}).")
    if stats.get("usage"):
        u = stats["usage"]
        L.append(f"- Usage-based or hybrid pricing on {plural(u['usage_deals'], 'deal')}: coverage, win value and the "
                 f"forecast use the committed amount only ({money(u['committed_total'])}); {money(u['consumption_left_out'])} "
                 "of expected consumption above the commitments is left out. Forecast consumption as a range from usage "
                 "history, not from pipeline."
                 + (f" {u['missing_committed']} usage deals have no committed amount, so their full amount is used; add "
                    "the committed amount to separate bookings from expected consumption." if u["missing_committed"] else ""))
    if by_type is None:
        L.append("- Deal type: not assessed (no deal type column). Win rate, coverage and the forecast blend new "
                 "business, expansion and renewal, which close at very different rates; add a type column to split them.")
    elif by_type["blended"]:
        L.append(f"- Win rate, coverage and the forecast below are blended across deal types "
                 f"({', '.join(by_type['types'])}); see By deal type for each one.")
    if excl["excluded"] or excl["after_acceptance_counted_lost"]:
        L.append(f"- {plural(excl['excluded'], 'record')} left out as not deals ({excl['not_a_deal']} duplicate or junk, "
                 f"{excl['unqualified']} unqualified or disqualified): they are neither wins nor losses and are not open "
                 "pipeline." + (f" {excl['after_acceptance_counted_lost']} marked unqualified after reaching "
                                f"{excl['acceptance_stage']} are counted as lost." if excl["after_acceptance_counted_lost"]
                                else "" if excl["acceptance_stage"] else
                                " To count a disqualification after acceptance as a loss, say at which stage a deal counts as accepted."))
    if excl["acceptance_stage_unknown"]:
        L.append(f"- The acceptance stage you gave, '{cfg['acceptance_stage']}', is not in the stage order, so every unqualified record "
                 "was left out.")
    if excl["open_stage_values"]:
        L.append("- Stage values read as open: " + ", ".join(f"{k} ({v})" for k, v in excl["open_stage_values"].items())
                 + ". If any of these is really closed, say whether it means lost or not a real deal.")
    if indicative:
        L.append(f"- **Indicative only:** fewer than {hq} quarters of closed history or fewer than {cfg['min_stage_n']} closed deals.")
    if stats["parse_failures"]:
        L.append("- Values that could not be read (left blank, not guessed): " +
                 ", ".join(f"{k} {v}" for k, v in sorted(stats["parse_failures"].items()) if v) + ".")
    for k, v in sorted(stats["unmatched"].items()):
        if v:
            L.append(f"- Columns not recognised in {k.replace('_', ' ')} (ignored; rename to use): {', '.join(v)}.")
    if stats["encodings"].get("cp1252"):
        L.append("- Read as Windows-1252 text, not UTF-8: " + ", ".join(stats["encodings"]["cp1252"]) + ".")
    if rebuild["dropped_created_after"] or rebuild["reopened_closed_after"] or hist_after or snaps_after or cdh_after \
            or calls_after:
        L.append(f"- Rebuilt as at {as_of}: {rebuild['dropped_created_after']} deals created later left out, "
                 f"{rebuild['reopened_closed_after']} deals closed later counted as open at their stage then; "
                 f"{hist_after + snaps_after + cdh_after + calls_after} later history rows ignored"
                 + (f" ({calls_after} of them forecast calls made after {as_of})" if calls_after else "") + ".")
    if calls_undated:
        L.append(f"- {calls_undated} forecast calls with no call date were set aside: they are for a quarter still "
                 f"open on {as_of}, so they may have been made after it. Add call_date to use them.")
    if hist_after_close:
        L.append(f"- stage entry after the deal closed: {hist_after_close} (left out: nothing after the outcome counts "
                 "toward conversion, time in stage or paths).")
    if ties:
        L.append(f"- {ties} same-day stage changes were put in funnel order (the file can't say which came first).")
    if prob_conflicts:
        L.append("- CRM probability differs between deals in the same stage for: " + ", ".join(prob_conflicts) +
                 ". The median per stage is used.")
    if stats["unknown_status"]:
        L.append(f"- {stats['unknown_status']} deals have a status that isn't open, won or lost; they are treated as open.")
    for n_ in stats["notes"]:
        L.append(f"- {n_}")
    L.append(f"- Stage order: {', '.join(order) or 'none found'} ({'the order you gave' if order_src == 'config' else order_src}).")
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
        L += [f"- Narrow (won / won + lost): **{pct(wr['narrow'])}** by count "
              f"({ci_txt(wr['narrow_low'], wr['narrow_high'], wr['narrow_n'], cfg['small_sample_n'])}), "
              f"{pct(wr['narrow_value'])} by value ({wr['won']} won, {wr['lost']} lost).",
              (f"- Broad (counting {wr['no_decision']} no-decisions): **{pct(wr['broad'])}** by count "
               f"({ci_txt(wr['broad_low'], wr['broad_high'], wr['broad_n'], cfg['small_sample_n'])}), {pct(wr['broad_value'])} by value."
               if wr["broad"] is not None else "- Broad (counting no-decisions): not assessed."),
              f"- Intervals are 95% Wilson intervals on the count; under {cfg['small_sample_n']} deals a rate is marked "
              "small sample.",
              f"- Used below: the **{wr['used']}** rate. No-decisions use up pipeline, so leaving them out flatters coverage.",
              f"- Median won cycle: {num_txt(cycle)} days from {cycles['start']} to close (n={cycles['won_n']})"
              + (f"; lost deals {num_txt(cycles['lost_median'])} (n={cycles['lost_n']})" if cycles["lost_n"] else "")
              + (f". From the created date it is {num_txt(cycles['won_median_from_created'])} days. "
                 f"{plural(cycles['won_without_start'], 'won deal')} never entered that stage or a later one and "
                 f"{'is' if cycles['won_without_start'] == 1 else 'are'} left out"
                 if cycles["start"] != "created date" else "")
              + "." if cycle is not None else "- Median won cycle: not assessed."]

    L += ["", "## Losses by reason", ""]
    if loss_rows is None:
        L.append("Not assessed: no loss reason or competitor column.")
    elif not lost_all:
        L.append("No lost deals up to the as-of date.")
    else:
        span = sorted(d["close"] for d in lost_all)
        top = [r for r in loss_rows if r["group_by"] == "all"]
        L += [f"Every deal closed lost from {span[0]} to {span[-1]} ({len(lost_all)} deals, {money(math.fsum(map(amt, lost_all)))}). "
              "Full table, with each reason's share by segment, source and owner against the rest: `losses_by_reason.csv`.", "",
              "| Reason | " + ("Competitor | " if competitor_known else "") + "Lost | Amount | Share |",
              "|---|" + ("---|" if competitor_known else "") + "---|---|---|"]
        for r in top[:12]:
            L.append(f"| {r['reason']} | " + (f"{r['competitor'] or '-'} | " if competitor_known else "") +
                     f"{r['lost_count']} | {money(r['lost_amount'])} | {r['share_text']} ({pct(r['share'])}) |")
        if len(top) > 12:
            L.append(f"| {len(top) - 12} more in the CSV | | | |" if not competitor_known else f"| {len(top) - 12} more in the CSV | | | | |")
        stand = sorted((r for r in loss_rows if r.get("stands_out")),
                       key=lambda r: (-r["differential"], r["group_by"], r["group"], r["reason"]))
        lm = loss_meta
        test_txt = (f"two-proportion test against everywhere else, tested only where the group and the rest each have "
                    f"{lm['min_group_losses']}+ losses and the group has {lm['min_count']}+ deals with that reason; "
                    + (f"Bonferroni correction over the {plural(lm['tests'], 'test')} run, so a difference counts at "
                       f"p<{lm['alpha']:g}/{lm['tests']} = {lm['threshold']:.2g}" if lm["tests"] else
                       "Bonferroni correction over the tests run; none had enough deals to run"))
        L.append("")
        if stand:
            L.append(f"Reasons that stand out in one group (share of that group's losses vs everywhere else; {test_txt}). "
                     "A question to look into, not a cause:")
            L.append("")
            for r in stand[:5]:
                who = r["reason"] + (f" ({r['competitor']})" if r["competitor"] else "")
                L.append(f"- {r['group_by'].capitalize()} {r['group']}: {who} is {r['share_text']} losses ({pct(r['share'])}) "
                         f"vs {r['rest_text']} elsewhere ({pct(r['rest_share'])}).")
        else:
            L.append(f"No reason stands out in one segment, source or owner ({test_txt}).")

    L += ["", "## Stage conversion", ""]
    if stab:
        L += [f"From {stab[0]['reached'] if stab else 0} deals closed in the window that have stage history. 'Reached' counts deals that entered the stage or any later one, so a skipped stage doesn't "
              f"break the funnel. Stages with under {cfg['min_stage_n']} closed deals are indicative only. Rates show "
              "their 95% Wilson interval; n is the Reached column. Median days uses completed visits of closed deals "
              "(the aging cutoffs use it); 'incl. open' is a Kaplan-Meier estimate that also counts deals still in the "
              "stage today, so it is longer when deals sit.", "",
              "| Stage | Reached | Entered | Skipped | To next | Win probability | Median days | Median incl. open | "
              "P75 incl. open | Trusted |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in stab:
            L.append(f"| {r['stage']} | {r['reached']} | {r['entered']} | {pct(r['skipped_share']) if r['skipped_share'] is not None else '-'} | "
                     f"{in_cell(r['conversion_to_next'], r['conversion_low'], r['conversion_high'], r['conversion_n'], cfg['small_sample_n'])} | "
                     f"{in_cell(r['win_probability'], r['win_probability_low'], r['win_probability_high'], r['reached'], cfg['small_sample_n'])} | "
                     f"{num_txt(r['median_days'])} | {num_txt(r['km_median_days'])} | {num_txt(r['km_p75_days'])} | "
                     f"{'yes' if r['trusted'] else 'no'} |")
        L += ["", "The table above follows deals by when they closed, which leaves out deals still open and favours fast "
              "closers; its win probability weights the stage forecast."]
        if cohorts:
            L += ["", f"**Conversion by entry cohort** (the preferred view): deals that entered each stage (or a later one) "
                  f"from {cohorts['from']} to {cohorts['to']}, followed to today whatever their close date. To next = "
                  "advanced / entered, by count (95% interval) and by value (amount advanced / amount entered, at today's "
                  f"amounts). A stage where over {cohorts['open_flag']:.0%} of the cohort is still open there hasn't run a "
                  "full cycle yet: read its rate as a floor.", "",
                  "| Stage | Entered | Advanced | Still open there | To next (count) | To next (value) | Full cycle run |",
                  "|---|---|---|---|---|---|---|"]
            for c in cohorts["rows"]:
                L.append(f"| {c['stage']} | {c['entered']} | {'-' if c['advanced'] is None else c['advanced']} | {c['open']} | "
                         f"{in_cell(c['conversion'], c['conversion_low'], c['conversion_high'], c['entered'], cfg['small_sample_n']) if c['advanced'] is not None else '-'} | "
                         f"{pct(c['conversion_value']) if c['conversion_value'] is not None else '-'} | "
                         f"{'no, still maturing' if c['maturing'] else 'yes'} |")
    else:
        L.append("Not assessed: no stage history." + (" The stage-weighted forecast uses the CRM's probabilities, which "
                                                     "are often placeholders." if stage_prob else ""))

    L += ["", "## Won vs lost stage paths", ""]
    if not pmeta:
        L.append("Not assessed: no stage history.")
    elif not pdiff:
        L.append(f"No closed deal in the window has {pmeta['window'] + 1}+ stage entries, so there is nothing to compare.")
    else:
        L += [f"Deals closed in the window, compared over the same early window: their first {pmeta['window']} stage "
              f"entries ({pmeta['won']} won, {pmeta['lost']} lost). Only deals with {pmeta['window'] + 1}+ entries count, so "
              f"the stage a deal closed from never enters the window; {pmeta['excluded_short']} shorter paths are left out. "
              "Share = deals that made the move. Full table: `stage_path_diff.csv`. Associated with winning, not proof "
              "it causes it."]
        differ = [r for r in pdiff if not (r["difference"] is not None and abs(r["difference"]) < 0.005)]
        if not differ:
            L += ["", f"Every move in the first {pmeta['window']} stage entries ({len(pdiff)} in all, in the CSV) was made "
                  "by the same share of won and lost deals, so the early path doesn't tell won from lost here."]
        else:
            if pmeta.get("no_difference"):
                L[-1] += (f" {pmeta['no_difference']} moves made by the same share of won and lost deals are left out "
                          "of the table below (they are in the CSV).")
            L += ["", "| Move | Won | Lost | Difference | p |", "|---|---|---|---|---|"]
        for r in differ[:8]:
            pv = "-" if r["p_value"] is None else f"{r['p_value']:.2f}"
            L.append(f"| {r['transition']} | {in_cell(r['won_share'], r['won_low'], r['won_high'], r['won_n'], cfg['small_sample_n'])} | "
                     f"{in_cell(r['lost_share'], r['lost_low'], r['lost_high'], r['lost_n'], cfg['small_sample_n'])} | "
                     f"{'-' if r['difference'] is None else signed(r['difference'])} | {pv} |")

    L += ["", "## Coverage", "",
          (f"Target coverage = 1 / your own conversion ({conv_basis}) = **{ratio(tcov)}**. " if tcov else
           f"Target coverage: not assessed ({conv_why}). ") +
          f"The common {cfg['rule_of_thumb_coverage']:g}x rule is shown for reference only.", ""]
    if conv_rows:
        L += ["Only deals open in the week-3 snapshot count on both sides. Wins that were not in it are shown apart: they "
              "help the quarter, but pipeline you hold at week 3 did not produce them.", "",
              "| Quarter | Open at week 3 | Won from it | Share | Won, created later | Won, pulled in | "
              "Won before week 3 |", "|---|---|---|---|---|---|---|"]
        L += [f"| {r['quarter']} | {money(r['pipeline'])} | {money(r['won_from_pipeline'])} | {pct(r['conversion'])} | "
              f"{money(r['won_created_later'])} | {money(r['won_pulled_in'])} | {money(r['won_before_snapshot'])} |"
              for r in conv_rows]
        all_cov = ratio(target_coverage(all_bookings))
        L += ["", f"Week-3 pipeline / all bookings of those quarters would give {all_cov}: "
              + ("the same, as hardly any of those bookings came from outside that pipeline." if all_cov == ratio(tcov) else
                 "a lower bar that only holds if as much is created and won inside the quarter again."), ""]
    L += [          "Open coverage = open pipeline / target. Won + open coverage = (won so far + open pipeline) / target. "
          "To-go coverage = open pipeline / (target - won so far).", "",
          "| Quarter | Target | Won so far | Open pipeline | Open coverage | Won + open coverage | To-go coverage | "
          "Your target | Gap |",
          "|---|---|---|---|---|---|---|---|---|"]
    for key in ("current", "next"):
        c = cov[key]
        to_go = "target met" if c["target_met"] else ratio(c["to_go"])
        gap = "none: target met" if c["target_met"] else "past week 3: use the forecast" if c["late"] else money(c["gap"])
        L.append(f"| {c['period']} | {money(c['target'])} | {money(c['won'])} | {money(c['open_pipeline'])} | "
                 f"{ratio(c['total'])} | {ratio(c['won_plus_open'])} | {to_go} | {ratio(tcov)} | {gap} |")
    L += ["", "Target coverage applies to the pipeline at week 3 of a quarter, so the gap is shown for the current quarter "
          f"only up to day {w3b}. Pipeline created in the first weeks of {nxt_label} still counts toward its week-3 coverage."]
    for key in ("current", "next"):
        c = cov[key]
        if c.get("stale_pipeline"):
            L += ["", f"{c['period']}: {money(c['stale_pipeline'])} of the open pipeline has had no activity in "
                  f"{cfg['stale_activity_days']} days." +
                  (f" Without it, open coverage is {ratio(c['total_not_stale'])}." if c["total_not_stale"] is not None else "")]
    for key in ("current", "next"):
        if cov[key]["reps"]:
            L += ["", f"By rep, open coverage, {cov[key]['period']}: " + "; ".join(
                f"{r['owner']} {ratio(r['total'])}" + (" (met)" if r["target_met"] else "") for r in cov[key]["reps"]) + "."]

    if cov_rule is not None:
        L += coverage_rule_report(cov_rule)

    L += ["", "## Pipeline by source and segment", ""]
    if by_source:
        L += [f"Win rate by source ({wr['used']} rate, deals closed {hist_labels[0]} to {hist_labels[-1]}); sources with "
              f"under {cfg['source_min_n']} closed deals are shown as too few. Sources differ in deal size, segment "
              "and cycle, so a gap here is a question to look into, not proof one source is better.", "",
              "| Source | Closed n | Win rate (95% CI) | By value |", "|---|---|---|---|"]
        for r in by_source["win_rates"]:
            L.append(f"| {r['group']} | {r['n']} | " + (
                f"{in_cell(r['win_rate'], r['low'], r['high'], r['rate_n'], cfg['small_sample_n'])} | {pct(r['win_rate_value'])} |"
                if r["enough"] else "too few | - |"))
    else:
        L.append("- By source: not assessed (no source column).")
    for label_, grp in (("Source", by_source), ("Segment", by_segment)):
        if not grp:
            continue
        L += ["", f"Open pipeline by {label_.lower()} (coverage = that {label_.lower()}'s open pipeline / the quarter's "
              "target, so the rows add up to open coverage):", "",
              f"| {label_} | {cur_label} open | Share | Coverage | {nxt_label} open | Share | Coverage |",
              "|---|---|---|---|---|---|---|"]
        cur = {r["group"]: r for r in grp["open"]["current"]}
        nxt = {r["group"]: r for r in grp["open"]["next"]}
        for g in sorted(set(cur) | set(nxt)):
            c_, n_ = cur.get(g), nxt.get(g)
            L.append(f"| {g} | " + " | ".join(
                f"{money(x['open_pipeline'])} | {pct(x['share']) if x['share'] is not None else '-'} | "
                f"{ratio(x['coverage']) if x['coverage'] is not None else '-'}" if x else f"{money(0)} | - | -"
                for x in (c_, n_)) + " |")
    if by_source:
        conc, big, bar = by_source["concentrated"], by_source.get("largest"), cfg["source_concentration"]
        L += ["", f"- **{conc['source']} holds {conc['share']:.0%} of all open pipeline** (every close date), above "
              f"the {bar:.0%} flag: coverage depends on one source." if conc else
              f"- Across all open pipeline (every close date), no source holds more than {bar:.0%}" +
              (f" (largest: {big['source']}, {big['share']:.0%})." if big and big["share"] is not None else ".")]
        L += [f"- **{q['source']} holds {q['share']:.0%} of {q['period']} open pipeline** ({money(q['open_pipeline'])}), "
              f"above the {bar:.0%} flag: that quarter's coverage depends on one source."
              for q in by_source.get("concentrated_quarters") or []]

    vb = vel_basis
    qual_txt = (f"qualified open deals (at {vb['qualified_stage']} or later" +
                (", read from the stage's name" if vb["source"] == "stage name" else "") + f"; {vb['open_not_qualified']} "
                "open deals at an earlier stage, or a stage outside the order, are left out)" if vb["qualified_stage"] else
                "open deals (" + ("no stage marks a deal as qualified" if vb["order_known"] else "the stage order is unknown")
                + ", so every open deal counts, qualified or not)")
    L += ["", "## Velocity and pipeline creation", "",
          f"Velocity = {qual_txt} x average won deal x win rate / median cycle days. Segments and deal types with under "
          f"{cfg['segment_min_n']} closed deals are not scored."
          + (" Each deal type has its own row with its own win rate, deal size and cycle: renewals and expansion win more "
             "often and close faster, so the 'all' rows mix all types together and overstate new business."
             if vb["by_type"] else ""), "",
          "| Segment | Deal type | Open deals | Qualified open | Avg won deal | Win rate (95% CI) | Cycle days | Closed n | Velocity per day |",
          "|---|---|---|---|---|---|---|---|---|"]
    for v in vel + vel_type:
        L.append(f"| {v['segment']} | {v['deal_type']}{' (blended)' if v['blended'] else ''} | {v['open_deals']} | "
                 f"{v['qualified_open_deals']} | {money(v['avg_won']) if v['avg_won'] else '-'} | "
                 f"{in_cell(v['win_rate'], v['win_rate_low'], v['win_rate_high'], v['win_rate_n'], cfg['small_sample_n'])} | {num_txt(v['cycle_days'])} | "
                 f"{v['closed_n']} | {money(v['velocity_per_day']) if v['velocity_per_day'] else 'not assessed' if v['enough'] else 'too few'} |")
    L += ["", "Net new pipeline (created minus lost in the quarter; wins are conversion, not removal):", "",
          "| Quarter | Created | Lost | Net |", "|---|---|---|---|"]
    for r in nn:
        L.append(f"| {r['quarter']}{' (to date)' if r['quarter'] == cur_label else ''} | {money(r['created'])} | "
                 f"{money(r['removed'])} | {money(r['net'])} |")

    L += ["", "## Aging and slippage", ""]
    L.append(f"- Aging ({aging['basis']}): {aging['flag']} open deals at {cfg['aging_flag']:g}x the median or more, "
             f"{aging['warn']} more at {cfg['aging_warn']:g}x." if aging["basis"] else "- Aging: not assessed.")
    if ttw["events"]:
        L.append(f"- Time to win (Kaplan-Meier: {ttw['events']} won deals closed in the window, plus {ttw['censored']} open "
                 "deals counted as not won yet at their age today; lost deals left out): median "
                 + (f"{num_txt(ttw['median'])} days" if ttw["median"] is not None else "not reached")
                 + ", P75 " + (f"{num_txt(ttw['p75'])} days" if ttw["p75"] is not None else "not reached")
                 + f" (n={ttw['n']}" + ("; small sample" if ttw["small_sample"] else "") + "). "
                 + f"The won-only median is {num_txt(ttw['won_only_median'])} days. The won-only median runs short, because "
                 "deals that have waited a long time are not in it; this one runs long to the extent today's open deals "
                 "will be lost. The aging cutoffs still use completed visits; the stage table shows both.")
    else:
        L.append("- Time to win: not assessed (no won deals with a created date in the window).")
    if slip_basis:
        L.append(f"- Slippage ({'approximate: from push count and first close date, pushes not dated' if slip_basis == 'approximate' else slip_basis}): "
                 f"{slippage['flagged']} open deals pushed {cfg['push_days']}+ days, into a later month or out of the quarter "
                 f"({slippage['out_of_quarter']} out of the quarter); {slippage['repeated']} pushed {cfg['repeat_push_count']}+ times.")
        pr = slippage["push_rate"]
        if pr and pr["push_rate"] is not None:
            L.append(f"- Close-date push rate: {'at least ' if pr['first_date_unknown'] else ''}{pct(pr['push_rate'])} of open "
                     f"deals ({pr['pushed_later_period']} of {pr['open_deals']}) now close in a later month or quarter than "
                     f"first set; {pct(pr['past_due_rate'])} ({pr['past_due']}) are past their close date"
                     + (f"; {pr['pushes_per_deal']:g} pushes per deal" if pr["pushes_per_deal"] is not None else "")
                     + (f". {plural(pr['first_date_unknown'], 'open deal')} with no first close date can't be seen to have "
                        "moved" if pr["first_date_unknown"] else "")
                     + ". No source gives a healthy rate. By rep and stage: `close_date_push_rate.csv`.")
        h = slippage["historical"]
        if h:
            L.append(f"- In your closed history, pushed deals won {h['pushed_win']:.0%} "
                     f"({ci_txt(*h['pushed_interval'], h['pushed_n'], cfg['small_sample_n'])}) vs "
                     f"{h['other_win']:.0%} for the rest ({ci_txt(*h['other_interval'], h['other_n'], cfg['small_sample_n'])}): {h['verdict']} in your data "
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
            L.append(f"| {method_name(r['method'])} | {money(r['amount'])} | {'-' if r['open_deals'] is None else r['open_deals']} | "
                     f"{r['basis'] if r['amount'] is not None else '-'} |")
        L.append("")
        if f["low"] is not None:
            L.append(f"- Range: **{money(f['low'])}** ({nm('commit', 'commit')}) to **{money(f['high'])}** ({nm('best case', 'best case')}).")
        else:
            L.append("- Range: not assessed (no forecast categories).")
        if f["point"] is not None:
            L.append(f"- Point estimate: **{money(f['point'])}**, the median of {f['n_models']} model method(s); "
                     f"they span {money(f['spread'][0])} to {money(f['spread'][1])}. Rates come from {len(closed)} deals "
                     f"closed in {hist_labels[0]} to {hist_labels[-1]}" + (" (indicative only)." if indicative else "."))
        else:
            L.append("- Point estimate: not assessed (no stage history, category history or conversion rate).")
        if f["point"] is not None and f.get("outside_range"):
            edge = f"below the {nm('commit', 'commit')} roll-up" if f["outside_range"] == "below" else f"above the {nm('best case', 'best-case')} roll-up"
            L.append(f"- The model point is **{edge}**. The models and the reps disagree; that gap is the forecast "
                     "conversation for this quarter, deal by deal, before either number is sent up.")
        sim = f.get("simulation")
        if sim:
            L.append(f"- Simulated range: P10 **{money(sim['p10'])}**, P50 {money(sim['p50'])}, P90 **{money(sim['p90'])}** "
                     f"({sim['runs']:,} runs, seed {sim['seed']}; each open deal wins with its {sim['by']}'s historical win "
                     "probability). It assumes every open deal either wins in the period or not at all, so it ignores slippage and "
                     "runs high late in a quarter. "
                     "The simulation has not been back-tested, so treat P10-P90 as the spread the rates imply, "
                     "not a calibrated interval. It is not part of the point estimate.")
            if sim.get("p10_above_best_case"):
                L.append(f"- **Simulated P10 ({money(sim['p10'])}) is above the best-case roll-up ({money(f['high'])}).** "
                         f"Nine runs in ten close more than reps have put in {nm('commit', 'commit')} and "
                         f"{nm('best case', 'best case')}: either reps are leaving winnable deals out of best case, or "
                         "the historical rates run high for these deals (the simulation ignores slippage). Check the "
                         "largest deals outside best case before trusting either number.")
        if f.get("excluded"):
            L.append("- Left out of the point estimate because this report labels it as biased: " +
                     ", ".join(f["excluded"]) + ".")
        if f.get("call_below_won"):
            dd = f["call_below_won_detail"]
            L.append(f"- **The rep call ({money(dd['call'])}) is below what has already closed won this quarter "
                     f"({money(dd['won_to_date'])}).** A call can't be lower than bookings already in, so the call is "
                     "stale or wrong. Get a fresh call before comparing it with anything.")
        if f.get("reps_call_below_won"):
            L.append("- Rep calls below their own closed won this quarter (stale or wrong calls): " + "; ".join(
                f"{r['owner']} called {money(r['call'])} with {money(r['won'])} already won"
                for r in f["reps_call_below_won"]) + ".")
        if f["call_vs_model"] is not None and key == "current":
            L.append(f"- The {f['call_basis']} is {money(abs(f['call_vs_model']))} "
                     f"{'above' if f['call_vs_model'] > 0 else 'below'} the model point.")
        kind = deals_behind_call(f)
        if kind == "model_deals":
            L.append(f"- Open deals outside {nm('commit', 'commit')} that the model still counts on (expected value = amount x stage "
                     "win probability); the call may leave them out: " + "; ".join(
                f"{g['id']} {g['account']} {money(g['expected'])} of {money(g['amount'])} at {g['stage']} "
                f"({pct(g['stage_probability'])})" for g in f["model_deals"]) + ".")
        elif kind:
            L.append(f"- {nm('commit', 'Commit')} deals most likely to fall short (expected shortfall = amount x (1 - stage win "
                     "probability)): " + "; ".join(
                f"{g['id']} {g['account']} {money(g['shortfall'])} of {money(g['amount'])} at {g['stage']} "
                f"({pct(g['stage_probability'])})" for g in f["gap_drivers"]) + ".")
        L.append("")

    L += [f"## {nm('commit', 'Commit')} quality", ""]
    if cq:
        L.append(f"- {nm('commit', 'Commit')} deals closed at **{cq['rate']:.0%}** "
                 f"({ci_txt(cq['low'], cq['high'], cq['n'], cfg['small_sample_n'])}; {cq['source']}). "
                 + (f"Indicative only: under {cfg['commit_min_n']} closed {nm('commit', 'commit')} deals, so no deal is flagged on it."
                    if not cq["enough"] else f"Below the {cfg['commit_close_goal']:.0%} a {nm('commit', 'commit')} should close at."
                    if cq["below_goal"] else f"At or above the {cfg['commit_close_goal']:.0%} goal."))
        if cq["reps"]:
            L.append(f"- By rep ({cfg['rep_commit_min_n']}+ closed {nm('commit', 'commit')} deals): " + ", ".join(
                f"{k} {v['rate']:.0%} ({ci_txt(v['low'], v['high'], v['n'], cfg['small_sample_n'])})" for k, v in cq["reps"].items()) + ".")
        rates = ", ".join(f"{nm(c, c)} {v['rate']:.0%} ({ci_txt(v['low'], v['high'], v['n'], cfg['small_sample_n'])})"
                          for c, v in sorted(crates.items()))
        L.append(f"- Close rate by category: {rates}.")
        thin = sorted(c for c, b in weight_basis.items() if b.startswith("closed deals (under"))
        if thin:
            L.append(f"- The category forecast weights {', '.join(nm(c, c) for c in thin)} by the closed-deal rate: "
                     f"under {cfg['commit_min_n']} such deals at week 3, too few to weight on.")
    else:
        L.append("Not assessed: closed deals don't carry the forecast category they held." if closed else
                 "Not assessed: no closed deals in the history window.")

    if by_type:
        L += ["", "## By deal type", "",
              "New business, expansion and renewal close at very different rates, so each is read on its own. Coverage "
              "uses the type's own target when the targets file has a type column.", "",
              "| Type | Read as | Closed | Win rate | Won this quarter | Open this quarter | Target | Coverage |",
              "|---|---|---|---|---|---|---|---|"]
        for t, v in by_type["types"].items():
            c = v["coverage"]["current"]
            L.append(f"| {t} | {v['kind']} | {v['closed_n']} | "
                     f"{in_cell(v['win_rate'], v['win_rate_low'], v['win_rate_high'], v['win_rate_n'], cfg['small_sample_n'])} | "
                     f"{money(c['won'])} | {money(c['open_pipeline'])} | {money(c['target']) if c['target'] else '-'} | "
                     f"{ratio(c['total']) if c['total'] is not None else '-'} |")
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
              f"Each rep is scored on the {acc['basis']} (the week-3 call), not the last call: the last call, made when "
              "most deals have closed, flatters accuracy."
              + (f" {acc['late_first_calls']} rep-quarters had no call by then, so their first call is used." if
                 acc["late_first_calls"] else "")
              + (f" {acc['undated_calls']} rep-quarters had only undated calls; those are used as given." if
                 acc["undated_calls"] else "")
              + (f" Scored on the last call instead, team bias would be {signed(acc['latest_call']['team_bias'])}."
                 if acc["latest_call"]["team_bias"] is not None else ""), "",
              f"A rep is flagged only with {cfg['bias_min_periods']}+ quarters, a mean bias beyond "
              f"{cfg['bias_flag']:.0%}, and the same direction every quarter or a 95% interval that excludes zero.", "",
              f"Tracking signal = sum of (call - actual) / mean absolute error, over the same quarters; beyond "
              f"±{cfg['tracking_signal_flag']:g} it is flagged. It can't exceed the number of quarters, so a flag needs "
              f"{int(cfg['tracking_signal_flag']) + 1}+ quarters.", "",
              "| Rep | Quarters | Accuracy | Bias | 95% interval | WAPE | Tracking signal | Verdict |",
              "|---|---|---|---|---|---|---|---|"]
        for r in acc["reps"]:
            iv = f"{signed(r['interval'][0])} to {signed(r['interval'][1])}" if r.get("interval") else "-"
            L.append(f"| {r['owner']} | {r['periods']} | {r['accuracy']:.0%} | {signed(r['bias'])} | {iv} | "
                     f"{r['wape']:.0%} | {r['tracking_signal']:+.1f}{' (flag)' if r['tracking_flag'] else ''} | {r['verdict']} |")
        if acc["team_bias"] is not None:
            L += ["", f"Team bias {signed(acc['team_bias'])}, team accuracy {pct(acc['team_accuracy'])}. Team numbers can look "
                  "fine while individual reps are far off, so read the rows."]
        if acc["skipped_zero_actual"]:
            L += ["", f"{acc['skipped_zero_actual']} calls had zero actual bookings, so accuracy is undefined for them and "
                  "they were left out."]
    else:
        if a.forecast_calls and not owner_known:
            L.append("Not assessed: forecast calls were supplied, but the opportunities file has no owner column, "
                     "so actual bookings can't be matched to reps.")
        elif a.forecast_calls:
            L.append("Not assessed: no forecast calls for completed quarters"
                     + (" with bookings above 0." if acc and acc["skipped_zero_actual"] else "."))
        else:
            L.append("Not assessed: no past forecast calls supplied.")
    if trajectory:
        zero = [r for r in trajectory if not r["actual"] and not any((r["first"], r["mid"], r["latest"]))]
        shown = [r for r in trajectory if r not in zero]
        cap = 40
        L += ["", "## Forecast calls through the quarter", "",
              f"Each rep's first, middle and latest call against the result, per completed quarter. Swing = largest minus "
              f"smallest call, over the result; with {cfg['call_swing_min_calls']}+ calls, a swing above "
              f"{cfg['call_swing_flag']:.0%} is a late-moving forecast. Accuracy above uses the week-3 call. All "
              f"{len(trajectory)} rep-quarters are in `call_trajectory.csv`."
              + (f" {len(zero)} rep-quarters with every call and the result at 0 are left out of the table below."
                 if zero else "")
              + (f" The table shows the first {cap} of {len(shown)}." if len(shown) > cap else "")]
        if shown:
            L += ["", "| Rep | Quarter | Calls | First | Middle | Latest | Actual | First vs actual | Middle vs actual | "
                  "Latest vs actual | Swing | Flag |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
            f_ = (lambda x: "-" if x is None else signed(x))
            for r in shown[:cap]:
                L.append(f"| {r['owner']} | {r['period']} | {r['calls']} | {money(r['first'])} | {money(r['mid'])} | "
                         f"{money(r['latest'])} | {money(r['actual'])} | {f_(r['first_vs_actual'])} | {f_(r['mid_vs_actual'])} | "
                         f"{f_(r['latest_vs_actual'])} | {'-' if r['swing'] is None else pct(r['swing'])} | "
                         f"{'late-moving forecast' if r['late_moving'] else '-'} |")
        late = sorted({r["owner"] for r in trajectory if r["late_moving"]})
        if late:
            L += ["", "Late-moving forecast: " + ", ".join(late) + ". Their early calls were far from where they ended; "
                  "ask what they learned late and whether it could have been known earlier."]

    if disc is not None:
        L += [""] + discipline_lines(disc, cfg)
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
    L += [f"1. **What changed since {wk}:** " + (f"{len(new_wk)} deals created ({money(math.fsum(map(amt, new_wk)))}), "
                                                  if any(d["created"] for d in deals) else "deals created not assessed, ")
          + (f"{moved} stage moves, " if hist else "")
          + 
          f"{sum(d['status'] == 'won' for d in closed_wk)} won and {sum(d['status'] == 'lost' for d in closed_wk)} lost."
          + ("" if snap_dates else " Week-over-week changes in amount and close date need snapshots."),
          "2. **Swing deals:** " + ("; ".join(f"{' '.join(x for x in (d['id'], d['account']) if x)} {money(amt(d))} ({d['stage']}, {nm(d['category'], d['category']) or 'no category'})"
                                              for d in swing) or "none open this quarter") + ".",
          "3. **Call vs model:** " + (f"{fcs['current']['call_basis']} {money(fcs['current']['rows'][3]['amount'] if fcs['current']['rows'][3]['amount'] is not None else fcs['current']['low'])} "
                                      f"vs model {money(fcs['current']['point'])}. "
                                      + ("The call is below what has already closed won: get a fresh call first. "
                                         if fcs["current"].get("call_below_won") else "")
                                      + {"model_deals": "Go through the open deals listed under Forecast.",
                                         "gap_drivers": f"Go through the {nm('commit', 'commit')} deals listed under Forecast.",
                                         None: (f"No open deal outside {nm('commit', 'commit')} explains the difference" if (fcs["current"].get("call_vs_model") or 0) < 0 else
                                                f"No {nm('commit', 'commit')} deal is open to back the difference")
                                               + ": ask each rep for an updated call."
                                         }[deals_behind_call(fcs["current"])]
                                      if fcs["current"]["call_vs_model"] is not None else "not assessed."),
          (f"4. **Aged and pushed deals:** aged {aging['flag'] if aging['basis'] else 'not assessed'}; "
           f"pushed {slippage['flagged'] if slip_basis else 'not assessed'}. "
           + ("Take the top of `deal_risks.csv` and ask each deal's review question." if risks else "No deal has a risk reason.")),
          f"5. **Next quarter's pipeline:** {money(nq['open_pipeline'])} closing in {nxt_label}"
          + (f", {ratio(nq['total'])} of its target" if nq["total"] is not None else " (no target for it)")
          + (f" vs your {ratio(tcov)}" if tcov else "")
          + (f"; {money(nq['gap'])} more needed in {nxt_label} by week 3." if nq["gap"] else "."),
          "6. **No next step, no deal:** any deal without a dated next step with the buyer gets one this week or is closed lost."]

    L += ["", "## Recommendation candidates", ""]
    for r in recs:
        dec = " **(decision for you)**" if r.get("decision") else ""
        L.append(f"- **{r['when']}:** {r['what']}{dec}. Why: {r['why']}. Measure: {r['measure']}. "
                 f"Owner: {r['owner']}. Effort: {r['effort']}.")
    if not recs:
        L.append("- None triggered by the data.")
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(plain_dates("\n".join(L) + "\n"))
    print(json.dumps({"out": os.path.abspath(a.out), "as_of": as_of.isoformat(), "open": len(open_deals),
                      "risks": len(risks), "not_assessed": len(not_assessed)}, indent=1))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
