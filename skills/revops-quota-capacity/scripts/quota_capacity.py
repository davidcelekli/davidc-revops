#!/usr/bin/env python3
"""Sales capacity, quotas and compensation: can the team hit the target, are quotas set from capacity, and does
the comp plan pay for the right behaviour.

Read-only: reads a roster, dated bookings, an optional comp plan JSON and optional territory potential, writes one
output folder. Never network. Standard library only (openpyxl only if an .xlsx is given).

    python3 quota_capacity.py --roster roster.csv --bookings bookings.csv [--comp-plan comp_plan.json]
        [--potential potential.csv] [--acknowledgements acknowledgements.csv] [--config config.json]
        [--as-of YYYY-MM-DD] [--prep] --out quota-report/
"""

import argparse
import calendar as cal_mod
import csv
import datetime as dt
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

# ---------------------------------------------------------------- config

DAYS_PER_MONTH = 30.44   # the same month length revops-territories uses, so both skills read a ramp the same way

DEFAULTS = {
    "date_order": "auto",               # dmy, mdy or auto: whether 03/04/2026 is 3 April or 4 March. auto asks each file
    "plan_start": None,                 # first day of the plan year; default: the first of the month after --as-of
    "target": None,                     # the bookings target for the plan year, in the plan currency
    "currency": None,                   # the plan currency; default: the most common one in the roster or bookings
    "quota_roles": ["AE", "AM"],        # [revops-territories default] roles that carry a bookings quota
    "quota_types": ["new", "expansion"],  # [operator: new business and upsell pay in full] booking types that count
                                        # toward quota, attainment and productivity
    "ramp_months": 6.2,                 # [survey: Bridge Group 2026 AE average] used when no ramp is measured
    "ramp_months_by_role": {"SDR": 3.0, "BDR": 3.0},   # [survey: Bridge Group 2025 SDR average]
    "expected_attainment": None,        # only used when no ramped rep's productivity can be measured
    "attrition_by_role": {},            # {"AE": 0.25}: overrides the measured rate for a role
    "hire_lead_months": 3,              # [practitioner: allow about three months to hire]
    "backfill_lead_months": 3,          # [practitioner: same three months for a backfill]
    "planned_hires": [],                # [{"role": "AE", "segment": "Mid-market", "approved": "2027-01-01", "count": 2}]
    "hire_role": "AE",                  # the role the hiring line is sized for
    "win_rate": None,                   # for the top-down plan; never a fixed coverage multiple
    "avg_deal_size": None,              # for the top-down plan; default: mean new-business deal in the last year
    "over_assignment_band": [0.0, 0.25],  # [pack default edges] sum of quotas / target - 1: below 0 is a shortfall;
                                        # above 0.25 is past the 11-25% band 44% of companies sat in (one 2017 slide)
    "quota_ote_bands": {"SMB": [2.5, 3.5], "Mid-market": [4.0, 5.0], "Enterprise": [4.0, 5.0]},
                                        # [practitioner: Lemkin, about 3x SMB, 4-5x mid-market and enterprise;
                                        # +-0.5 around "about 3x" is a pack default]
    "review_triggers": [0.30, 0.80],    # [practitioner: Cichelli] under 30% at quota or over 80% above it
    "ramp_min_reps": 3,                 # [pack default] reps needed in a tenure quarter to measure the curve there
    "ramp_reached": 0.9,                # [pack default] the curve share read as "ramped" (the wiki: about 100%)
    "ramp_quarters": 6,                 # [pack default] tenure quarters measured
    "min_reps_segment": 3,              # [pack default] ramped reps needed for a segment's own productivity
    "seasonality_weights": [0.5, 0.3, 0.2],   # [pack default sizes; operator: latest year weighted most]
    "seasonality_tolerance_pts": 5,     # [pack default] quarter split vs weighted history, in percentage points
    "quota_quarter_split": None,        # the plan's quarterly split, e.g. [25, 25, 25, 25]
    "bunching_days": 14,                # [pack default] the last days of each quarter read as "the last weeks"
    "bunching_ratio": 2.0,              # [pack default] flag when that share is this many times an even spread
    "discount_gap_pts": 5,              # [pack default] average discount in the last weeks vs the rest
    "spiff_max_weeks": 4,               # [vendor: Forma.ai, typically 2-4 weeks]
    "spiffs_per_year": 3,               # [vendor: Forma.ai, about 2-3 a year]
    "spiff_budget_share": 0.10,         # [vendor: Forma.ai, 5-10% of the commission budget]
    "clawback_days": [60, 120],         # [vendor: QuotaPath, most common window 60-120 days]
    "double_credit_max": 0.10,          # [practitioner: Alexander Group, 10% or less as a starting point]
    "accelerator_max": 2.0,             # [pack default; practitioner tiers 1.25/1.35/1.5x, Battery] steeper is flagged
    "potential_band": 0.15,             # [practitioner: +-15%, as revops-territories] quota share vs potential share
    "early_stage_reps": 5,              # [pack default] fewer quota-carrying reps reads as early stage
    "small_sample": 10,                 # [pack default] fewer reps marks a distribution "small sample"
    # in-year reforecast triggers: they compare the year so far with the plan's own assumptions, never a fixed
    # coverage multiple. All [pack default] sizes, as in the wiki's reforecast trigger matrix
    "plan_version": None,               # the plan of record's name, e.g. "FY2027 plan of record v1, approved 2026-12-01"
    "replan_pace_band": 0.10,           # [pack default] bookings below (1 - band) x planned-to-date; also the T4 band
    "replan_months": 2,                 # [pack default] ... at this many complete month-ends running, not one bad month
    "replan_seat_grace_months": 1,      # [pack default] a planned seat still empty this long after its expected start
    "replan_attrition_ratio": 1.5,      # [pack default] leavers at this multiple of the plan's attrition allowance...
    "replan_attrition_min_extra": 2,    # [pack default] ...and at least this many more than it expected
    "replan_high_coverage": 0.85,       # [pack default] projected year-end coverage under this makes the finding high
}
STANDARD_NAMES = ("AE", "AM", "SDR", "BDR", "SE", "CSM", "SMB", "Mid-market", "Enterprise")
BOOKING_TYPES = ("new", "expansion", "renewal", "auto_renewal", "step_up", "self_serve", "consumption", "commit")


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


def config(user=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in (user or {}).items():
        if k in ("ramp_months_by_role", "quota_ote_bands", "attrition_by_role") and isinstance(v, dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_config(cfg):
    unknown = sorted(set(cfg) - set(DEFAULTS))
    if unknown:
        return f"unknown key(s): {', '.join(unknown)} (keys: {', '.join(sorted(DEFAULTS))}, columns, names)"
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        return "date_order must be dmy (03/04 is 3 April), mdy (4 March) or auto"
    if cfg["plan_start"] is not None and to_date(cfg["plan_start"]) is None:
        return "plan_start must be a date (YYYY-MM-DD)"
    for k in ("target", "expected_attainment", "win_rate", "avg_deal_size"):
        if cfg[k] is not None and (not _num(cfg[k]) or cfg[k] <= 0):
            return f"{k} must be a number above 0, or null"
    if cfg["win_rate"] is not None and cfg["win_rate"] > 1:
        return "win_rate is a share from 0 to 1"
    for k in ("quota_roles", "quota_types"):
        if not isinstance(cfg[k], list) or not all(isinstance(x, str) for x in cfg[k]) or not cfg[k]:
            return f"{k} must be a non-empty list of names"
    bad = [t for t in cfg["quota_types"] if t not in BOOKING_TYPES]
    if bad:
        return f"quota_types: {', '.join(bad)} not a booking type ({', '.join(BOOKING_TYPES)})"
    if not _num(cfg["ramp_months"]) or cfg["ramp_months"] < 0:
        return "ramp_months must be a number of 0 or more"
    for k in ("ramp_months_by_role", "attrition_by_role"):
        v = cfg[k]
        if not isinstance(v, dict) or not all(_num(x) and x >= 0 for x in v.values()):
            return f"{k} must map role names to numbers of 0 or more"
    if any(x >= 1 for x in cfg["attrition_by_role"].values()):
        return "attrition_by_role values are yearly shares under 1 (0.25 = 25%)"
    for k in ("hire_lead_months", "backfill_lead_months", "ramp_min_reps", "ramp_quarters", "min_reps_segment",
              "bunching_days", "spiffs_per_year", "early_stage_reps", "small_sample"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 0:
            return f"{k} must be a whole number of 0 or more"
    if cfg["ramp_quarters"] < 1:
        return "ramp_quarters must be 1 or more"
    for k in ("ramp_reached", "seasonality_tolerance_pts", "bunching_ratio", "discount_gap_pts", "spiff_max_weeks",
              "spiff_budget_share", "double_credit_max", "accelerator_max", "potential_band"):
        if not _num(cfg[k]) or cfg[k] < 0:
            return f"{k} must be a number of 0 or more"
    for k in ("over_assignment_band", "review_triggers", "clawback_days"):
        v = cfg[k]
        if not (isinstance(v, list) and len(v) == 2 and all(_num(x) for x in v) and v[0] <= v[1]):
            return f"{k} must be two rising numbers, such as {DEFAULTS[k]}"
    b = cfg["quota_ote_bands"]
    if not isinstance(b, dict) or not all(isinstance(v, list) and len(v) == 2 and all(_num(x) for x in v)
                                          and v[0] <= v[1] for v in b.values()):
        return "quota_ote_bands must map segments to two rising numbers"
    w = cfg["seasonality_weights"]
    if not (isinstance(w, list) and w and all(_num(x) and x >= 0 for x in w) and sum(w) > 0):
        return "seasonality_weights must be a list of numbers of 0 or more, latest year first"
    s = cfg["quota_quarter_split"]
    if s is not None and not (isinstance(s, list) and len(s) == 4 and all(_num(x) and x >= 0 for x in s)
                              and sum(s) > 0):
        return "quota_quarter_split must be four numbers, such as [25, 25, 25, 25], or null"
    if not isinstance(cfg["planned_hires"], list):
        return "planned_hires must be a list"
    for h in cfg["planned_hires"]:
        if not isinstance(h, dict) or to_date(h.get("approved")) is None or not isinstance(h.get("role"), str):
            return "each planned hire needs role (text) and approved (a date); count and segment are optional"
        if "count" in h and (not isinstance(h["count"], int) or isinstance(h["count"], bool) or h["count"] < 0):
            return "planned_hires count must be a whole number"
    if cfg["plan_version"] is not None and not isinstance(cfg["plan_version"], str):
        return "plan_version must be text (the plan of record's name), or null"
    for k in ("replan_months", "replan_seat_grace_months"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 0:
            return f"{k} must be a whole number of 0 or more"
    if cfg["replan_months"] < 1:
        return "replan_months must be 1 or more"
    for k in ("replan_pace_band", "replan_high_coverage"):
        if not _num(cfg[k]) or not 0 <= cfg[k] < 1:
            return f"{k} is a share from 0 to under 1 (0.10 = 10%)"
    for k in ("replan_attrition_ratio", "replan_attrition_min_extra"):
        if not _num(cfg[k]) or cfg[k] < 0:
            return f"{k} must be a number of 0 or more"
    if cfg["currency"] is not None and not (isinstance(cfg["currency"], str) and re.fullmatch(r"[A-Za-z]{3}",
                                                                                             cfg["currency"])):
        return "currency must be a three-letter code such as USD"
    return None


# ---------------------------------------------------------------- reading

ALIASES = {
    "roster": {
        "rep": ["rep", "rep_name", "name", "seller", "owner", "employee", "employee_name", "rep_id"],
        "role": ["role", "title", "job_title", "position", "rep_type"],
        "segment": ["segment", "team", "market_segment", "sales_segment"],
        "start_date": ["start_date", "start", "hire_date", "hired", "started"],
        "end_date": ["end_date", "end", "left", "left_on", "termination_date", "leave_date", "exit_date"],
        "leave_type": ["leave_type", "leaver_type", "exit_type", "termination_type", "reason"],
        "quota": ["quota", "annual_quota", "quota_annual", "plan_quota"],
        "prior_quota": ["prior_quota", "quota_last_period", "last_year_quota", "previous_quota"],
        "ote": ["ote", "on_target_earnings", "annual_ote"],
        "currency": ["currency", "ccy"],
        "country": ["country", "country_code", "work_country", "location_country"],
        "state": ["state", "us_state", "work_state", "state_code"],
    },
    "bookings": {
        "deal_id": ["deal_id", "opportunity_id", "opp_id", "id", "booking_id"],
        "rep": ["rep", "owner", "rep_name", "seller", "credited_rep", "opportunity_owner"],
        "close_date": ["close_date", "closed", "date", "booked_date", "booking_date", "closed_date"],
        "amount": ["amount", "arr", "acv", "value", "bookings", "credited_amount"],
        "type": ["type", "booking_type", "deal_type", "revenue_type", "opportunity_type", "dealtype"],
        "prior_amount": ["prior_amount", "previous_amount", "prior_arr", "renewed_from"],
        "currency": ["currency", "ccy"],
        "discount_pct": ["discount_pct", "discount", "discount_percent"],
        "seller_involved": ["seller_involved", "rep_involved", "sales_assisted", "assisted"],
        "account": ["account", "account_name", "company", "customer"],
    },
    "potential": {
        "rep": ["rep", "owner", "rep_name", "seller"],
        "potential": ["potential", "territory_potential", "tam", "addressable"],
    },
    "acknowledgements": {
        "rep": ["rep", "rep_name", "name", "seller", "employee", "employee_name", "rep_id"],
        "plan_version": ["plan_version", "plan", "plan_name", "version", "comp_plan"],
        "signed_date": ["signed_date", "signed", "signed_at", "signature_date", "date_signed", "acknowledged_date"],
        "receipt_date": ["receipt_date", "receipt", "receipt_at", "receipted", "receipt_signed"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
LABELS = {}
NAMES = rl.Names({})


def norm_key(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def read_table(path, kind):
    """(rows as {field: text}, columns present, headers not matched). One column per field, chosen once per file."""
    name = os.path.basename(path)
    try:
        if path.lower().endswith((".xlsx", ".xlsm")):
            try:
                import openpyxl
            except ImportError:
                raise InputError(f"{name}: reading .xlsx needs openpyxl (pip install openpyxl), or save as CSV")
            try:
                ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
            except Exception as e:
                raise InputError(f"{name}: can't read it as a workbook ({type(e).__name__})")
            raw = list(ws.iter_rows(values_only=True))
            head = [rl.norm_header(str(h or "")) for h in (raw[0] if raw else [])]
            data = [{head[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(r) if i < len(head)}
                    for r in raw[1:]]
        else:
            data = head = None
            for enc in ("utf-8-sig", "cp1252"):
                try:
                    with open(path, newline="", encoding=enc) as fh:
                        reader = csv.DictReader(fh)
                        data = [{rl.norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
                        head = [rl.norm_header(h) for h in (reader.fieldnames or []) if h]
                    break
                except UnicodeDecodeError:
                    continue
            if data is None:
                raise InputError(f"{name}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    except OSError as e:
        raise InputError(f"could not read {name}: {e.strerror or e}")
    chosen = rl.pick_columns(head, ALIASES[kind], LABELS)
    used = set(chosen.values())
    rows = [{f: r.get(c, "") for f, c in chosen.items()} for r in data]
    for i, r in enumerate(rows):
        r["_row"] = i + 2
        r["_raw"] = data[i]
    return rows, set(chosen), [h for h in head if h not in used]


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%d-%b-%Y", "%Y/%m/%d")


NUMERIC_LEAD = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})(?=$|[T ,])")


def numeric_date(a, b, y, day_first):
    """The date a/b/y means in a day-first (True) or month-first (False) file, or None. In an undecided file ("dmy" or
    "mdy": the order its two-way dates take) a date with one possible reading keeps that reading. None reads only those."""
    def real(day, month):
        try:
            return dt.date(y + 2000 if y < 100 else y, month, day)
        except ValueError:
            return None
    as_day, as_month = real(a, b), real(b, a)
    if day_first is None:
        return (as_day or as_month) if not (as_day and as_month) or as_day == as_month else None
    if day_first in ORDER_WORDS:
        return as_day or as_month if day_first == "dmy" else as_month or as_day
    return as_day if day_first else as_month


def order_evidence(values):
    """(day-first, month-first) counts of the dates that are real one way only. 25/03/2026 says day first, 03/25/2026
    month first; 03/04/2026, an ISO date and an impossible date (31/31, 31/04, 00/00) say nothing."""
    n = [0, 0]
    for v in values:
        as_day, as_month = both_readings(v)
        n[0] += bool(as_day and not as_month)
        n[1] += bool(as_month and not as_day)
    return tuple(n)


def both_readings(v):
    """(the date read day first, the date read month first) of a numeric date; (None, None) for any other text."""
    m = NUMERIC_LEAD.match(str(v or "").strip())
    if not m:
        return None, None
    a, b, y = (int(x) for x in m.groups())
    return numeric_date(a, b, y, True), numeric_date(a, b, y, False)


def two_readings(v):
    """03/04/2026 is 3 April or 4 March; 25/03/2026 and 05/05/2026 have one reading."""
    as_day, as_month = both_readings(v)
    return bool(as_day and as_month and as_day != as_month)


DATE_ORDER = {"set": "auto", "run": None, "from": ""}   # date_order, and the order this run's files agree on with their names
ORDER_WORDS = {"dmy": "day-first", "mdy": "month-first"}
FIRST = {"dmy": "day first", "mdy": "month first"}


def majority(values):
    """"dmy" or "mdy" when at least two thirds of the dates that can be read one way only agree, "" when there are none,
    None when they are split more evenly than that (1 against 1, 3 against 2): undecided."""
    day, month = order_evidence(values)
    if not day + month:
        return ""
    return None if 3 * max(day, month) < 2 * (day + month) else "dmy" if day > month else "mdy"


def day_first_for(values):
    """The day/month order of a file: the config's date_order, else its own majority as True (day first) or False (month
    first). A file where no date tells takes the order the run's other files agree on, else month first. An undecided file
    does the same for its two-way dates only: "dmy" or "mdy" (see numeric_date)."""
    if DATE_ORDER["set"] in ORDER_WORDS:
        return DATE_ORDER["set"] == "dmy"
    own, other = majority(values), DATE_ORDER.get("run") or "mdy"
    return other if own is None else (own or other) == "dmy"


def some_of(values, n=20):
    """The distinct values as written, each with its count when it repeats."""
    seen = {}
    for v in values:
        v = str(v).strip()
        seen[v] = seen.get(v, 0) + 1
    out = [v + (f" ({c} times)" if c > 1 else "") for v, c in list(seen.items())[:n]]
    return ", ".join(out) + (f" and {len(seen) - n} more" if len(seen) > n else "")


def order_note(values):
    """What to tell the reader about the day/month order of a file's numeric dates, or ""."""
    values = list(values)
    day, month = order_evidence(values)
    order, told = day_first_for(values), DATE_ORDER["set"] in ORDER_WORDS
    unsure = [v for v in values if two_readings(v)]
    if not told and not majority(values):
        if day and not unsure:
            return (f"numeric dates show both day-first ({day}) and month-first ({month}) values; every date here has only "
                    "one reading, so all are read")
        if not unsure:
            return ""
        run = DATE_ORDER.get("run")
        split = "" if run or not DATE_ORDER.get("from") else f" (its files disagree: {DATE_ORDER['from']})"
        how = f"{FIRST[run]}, the order of the run's other dates ({DATE_ORDER['from']})" if run else (
            f"month first, an assumption: nothing else in the run settles it{split}. If the day comes first, set date_order "
            "to dmy in the config")
        why = (f"numeric dates show both day-first ({day}) and month-first ({month}) values, too even to decide" if day else
               "no date shows whether the day or the month comes first")
        return f"{why}: {len(unsure)} date(s) with two readings ({some_of(unsure, 5)}) are read {how}"
    odd = [v for v in values if (lambda d, m: (m and not d) if order else (d and not m))(*both_readings(v))]
    if not odd:
        return ""
    main, few = (ORDER_WORDS["dmy"], ORDER_WORDS["mdy"]) if order else (ORDER_WORDS["mdy"], ORDER_WORDS["dmy"])
    why = f"date_order is {DATE_ORDER['set']} in the config" if told else f"{max(day, month)} dates show it"
    return (f"numeric dates are read {main} ({why}); {len(odd)} can only be {few} and left unread: "
            f"{some_of(odd)}. Check them")


def file_order(values, name, notes):
    """day_first_for, telling the reader (once) when the file's order is in doubt."""
    values = list(values)
    note, order = order_note(values), day_first_for(values)
    note = f"{name}: {note}" if note and name else note
    if note and note not in notes:
        notes.append(note)
    return order


UNREAD_MAX = 0.05   # [pack default] an undecided file with more than this share of its rows in doubt is left out
WITHHELD = {}       # option -> why the file given with it is left out of this run


def absent(option, text):
    """`text`, the usual reason for a missing file, or why the file given with `option` was left out."""
    return WITHHELD.get(option, text)


def assumed_first(notes):
    """The notes with any day/month order that is assumed or undecided at the top."""
    return sorted(notes, key=lambda n: "set date_order" not in n.lower())


def screen_dates(a, table):
    """Learns the order the run's files agree on (each file's own majority), then looks for files that stay undecided:
    their own dates are too evenly split and no other file settles it. When that leaves the date of more than UNREAD_MAX
    of the rows open, an optional file is taken out of the run (what needs it says not assessed) and a file everything
    needs stops it. `table`: (argument, kind, date fields the totals depend on, needed, other date fields). Returns the
    notes for the top of the data notes."""
    WITHHELD.clear()
    DATE_ORDER.update({"run": None, "from": ""})
    read, says = [], {}
    for arg, kind, fields, needed, *more in table:
        path = getattr(a, arg, None)
        if not path:
            continue
        rows = read_table(path, kind)[0]
        values = [r.get(f) or "" for r in rows for f in tuple(fields) + tuple(*more)]
        own = majority(values)
        read.append((arg, os.path.basename(path), rows, fields, needed, values, own))
        if own:
            says.setdefault(own, []).append(os.path.basename(path))
    DATE_ORDER["from"] = "; ".join(f"{FIRST[k]} in {', '.join(v)}" for k, v in sorted(says.items()))
    if len(says) == 1:
        DATE_ORDER["run"] = next(iter(says))
    if DATE_ORDER["set"] in ORDER_WORDS or DATE_ORDER["run"]:
        return []
    notes = []
    for arg, name, rows, fields, needed, values, own in read:
        lost = sum(any(two_readings(r.get(f)) for f in fields) for r in rows)
        if own is not None or lost <= UNREAD_MAX * len(rows):
            continue
        day, month = order_evidence(values)
        note = (f"{name}: numeric dates show both day-first ({day}) and month-first ({month}) values, so the day/month order "
                f"can't be decided, and no other file settles it: {lost} of {len(rows)} rows have a date with two readings "
                f"({some_of([v for v in values if two_readings(v)], 5)}). Set date_order in the config to dmy or mdy, or "
                "export the dates as YYYY-MM-DD")
        if needed:
            raise InputError(f"{note}. Every total depends on them, so nothing is worked out")
        notes.append(f"{note}. The file is left out and what needs it is not assessed")
        WITHHELD["--" + arg.replace("_", "-")] = (f"the day/month order of the dates in {name} can't be decided (set "
                                                  "date_order in the config)")
        setattr(a, arg, None)
    return notes


def to_date(v, day_first=False):
    """A date as written. A timestamp ('2026-12-31T23:30:00-08:00') keeps its own calendar date: the export's
    local date decides the period, never a conversion to UTC."""
    s = str(v or "").strip()
    if not s:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        try:
            return dt.date.fromisoformat(s[:10])
        except ValueError:
            return None
    if re.fullmatch(r"\d{4}-\d{2}", s):
        return dt.date(int(s[:4]), int(s[5:]), 1) if 1 <= int(s[5:]) <= 12 else None
    m = NUMERIC_DATE.match(re.split(r"[T ,]", s)[0])
    if m:
        return numeric_date(*(int(x) for x in m.groups()[:3]), day_first)
    for fmt in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


PLAIN_NUMBER = re.compile(r"[-+]?(\d+(\.\d+)?|\d{1,3}(,\d{3})+(\.\d+)?)")
PREFIXED_DOLLARS = {"A": "AUD", "AU": "AUD", "C": "CAD", "CA": "CAD", "US": "USD", "NZ": "NZD", "HK": "HKD",
                    "S": "SGD", "SG": "SGD", "MX": "MXN", "R": "BRL"}


def to_num(v):
    """'.' decimal point, optional ',' thousands, optional currency sign or code and %, a trailing k or m.
    Anything else is None."""
    s = str(v if v is not None else "").strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").strip()
    s = re.sub(r"^(?:(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$\s*|[A-Za-z]{3}\s+|[A-Za-z]{3}(?=\d)|[$€£¥]\s*)", "", s,
               flags=re.I)
    s = re.sub(r"(?:\s+[A-Za-z]{3}|\s*[$€£¥])$", "", s)
    mult = 1
    m = re.fullmatch(r"(.*\d)\s*([kKmM])", s)
    if m:
        s, mult = m.group(1), 1000 if m.group(2) in "kK" else 1000000
    s = s.strip().rstrip("%").strip()
    if not PLAIN_NUMBER.fullmatch(s):
        return None
    x = float(s.replace(",", "")) * mult
    return -x if neg else x


def money_currency(text):
    """The currency written in an amount cell ('EUR 100000', 'A$5,000', '100 USD', '€5,000'), or None."""
    t = str(text or "").strip().strip("()")
    m = re.match(r"^([A-Za-z]{1,2})\$", t)
    if m and m.group(1).upper() in PREFIXED_DOLLARS:
        return PREFIXED_DOLLARS[m.group(1).upper()]
    m = re.match(r"^([A-Za-z]{3})\s*\d", t) or re.search(r"\d\s*([A-Za-z]{3})$", t)
    if m:
        return m.group(1).upper()
    sym = {"€": "EUR", "£": "GBP"}   # $ and ¥ name several currencies: left to the currency column
    return next((v for k, v in sym.items() if t.startswith(k) or t.endswith(k)), None)


def add_months(d, n):
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(d.day, cal_mod.monthrange(y, m)[1]))


# Role words -> a short code, as revops-territories reads them.
ROLE_WORDS = [("account executive", "AE"), ("account manager", "AM"), ("sales development", "SDR"),
              ("business development", "BDR"), ("sales engineer", "SE"), ("solutions engineer", "SE"),
              ("solution engineer", "SE"), ("solutions consultant", "SE"), ("customer success", "CSM")]
ROLE_CODES = {"ae": "AE", "am": "AM", "sdr": "SDR", "bdr": "BDR", "se": "SE", "csm": "CSM", "adr": "SDR"}


def role_code(role):
    s = re.sub(r"[^a-z ]", " ", str(role or "").lower())
    for words, code in ROLE_WORDS:
        if words in " ".join(s.split()):
            return code
    hits = [ROLE_CODES[t] for t in s.split() if t in ROLE_CODES]
    return hits[-1] if hits else None


def carries_quota(role, cfg):
    """True (a quota role), False (a recognised role with no bookings quota) or None (blank or unknown)."""
    allowed = {str(x).strip().lower() for x in cfg["quota_roles"]}
    if str(role or "").strip().lower() in allowed:
        return True
    code = role_code(role)
    return None if code is None else code.lower() in allowed


def leave_out_unknown(reps, bookings):
    """A blank or unknown role counts as quota-carrying only with a quota, this year's or last year's. Without one
    there is nothing to count, so the person is left out of capacity and quotas and named in the report."""
    booked = {b["rep"] for b in bookings}
    for rep in reps.values():
        if rep["counts"] is None and not rep["quota"] and not rep["prior_quota"]:
            rep["counts"], rep["unknown_left_out"], rep["has_bookings"] = False, True, rep["rep"] in booked


def role_key(role):
    return role_code(role) or (str(role or "").strip() or "(no role)")


def ramp_months_for(role, cfg):
    by_role = {str(k).upper(): v for k, v in (cfg.get("ramp_months_by_role") or {}).items()}
    raw = str(role or "").strip().upper()
    return by_role.get(raw, by_role.get(role_code(role) or "", cfg["ramp_months"]))


# Only unambiguous words: "Commercial", "Velocity" or "Large" mean different sizes at different companies, so prep
# asks, and the config's quota_ote_bands can name them.
SEGMENT_WORDS = [("mid", "Mid-market"), ("mm", "Mid-market"), ("smb", "SMB"), ("small", "SMB"),
                 ("enterprise", "Enterprise"), ("ent", "Enterprise"), ("strategic", "Enterprise"),
                 ("major", "Enterprise")]


def segment_band(seg, cfg):
    """The segment's quota-to-OTE band name: one the config names exactly, else a recognised word."""
    s = str(seg or "").strip()
    if not s:
        return None
    for k in cfg["quota_ote_bands"]:
        if k.lower() == s.lower():
            return k
    words = norm_key(s).split()
    joined = " ".join(words)
    for w, band in SEGMENT_WORDS:
        if w in words or (len(w) > 3 and w in joined):
            return band
    return None


TYPE_WORDS = [("auto renewal", "auto_renewal"), ("autorenewal", "auto_renewal"), ("auto renew", "auto_renewal"),
              ("automatic renewal", "auto_renewal"), ("evergreen", "auto_renewal"), ("step up", "step_up"),
              ("stepup", "step_up"), ("escalator", "step_up"), ("contracted increase", "step_up"),
              ("self serve", "self_serve"), ("selfserve", "self_serve"), ("plg", "self_serve"), ("online", "self_serve"),
              ("product led", "self_serve"), ("renewal", "renewal"), ("renew", "renewal"), ("new", "new"),
              ("new logo", "new"), ("new business", "new"),
              ("newbusiness", "new"), ("expansion", "expansion"), ("upsell", "expansion"),
              ("cross sell", "expansion"), ("add on", "expansion"),
              ("existing business renewal", "renewal"), ("existing business", "expansion"),
              ("existingbusiness", "expansion"), ("consumption", "consumption"),
              ("usage", "consumption"), ("overage", "consumption"), ("commit", "commit"), ("commitment", "commit")]


GREW = re.compile(r"\b(existing( ?business)?|expansion|upsell|up sell|cross ?sell|add ?on|upgrade|installed base)\b|"
                  r"\bcurrent (customer|client|account)s?\b")
NEGATED_TYPE = re.compile(r"\b(not|non|no)( an?)? (existing|renewals?|expansions?|upsells?)( (customer|client|account|"
                          r"business)s?)?\b")


def booking_type(text):
    k = norm_key(text).replace("_", " ")
    if not k:
        return None
    k = NEGATED_TYPE.sub("", k).strip() or k
    if re.match(r"(net )?new\b", k) and GREW.search(k) and "renew" not in k:
        return "expansion"   # "New product for an existing customer"
    for words, t in TYPE_WORDS:
        if k == words or k.startswith(words + " ") or (" " in words and words in k):
            return t
    return None


YES = {"yes", "y", "true", "1", "involved", "assisted"}
NO = {"no", "n", "false", "0", "none", "unassisted"}


def to_bool(v):
    k = norm_key(v)
    return True if k in YES else False if k in NO else None


LEAVE_WORDS = [("promot", "promotion"), ("involunt", "involuntary"), ("fired", "involuntary"),
               ("terminat", "involuntary"), ("laid off", "involuntary"), ("layoff", "involuntary"),
               ("resign", "voluntary"), ("volunt", "voluntary"), ("quit", "voluntary")]


def leave_kind(text):
    k = norm_key(text)
    return next((v for w, v in LEAVE_WORDS if w in k), "not stated" if not k else "other")


# ---------------------------------------------------------------- loading


def load_roster(path, notes):
    rows, cols, unmatched = read_table(path, "roster")
    if "rep" not in cols:
        raise InputError(f"{os.path.basename(path)}: no rep column (rep, name, seller...)")
    df = file_order([r.get(k, "") for r in rows for k in ("start_date", "end_date")], "roster", notes)
    reps, dupes = {}, []
    for r in rows:
        rid = r.get("rep", "").strip()
        if not rid:
            notes.append(f"roster row {r['_row']}: no rep name, skipped")
            continue
        if rid in reps:
            dupes.append(rid)
            notes.append(f"roster row {r['_row']}: {rid} appears again; the first row is used")
            continue
        start, end = to_date(r.get("start_date"), df), to_date(r.get("end_date"), df)
        rep = {"rep": rid, "role": r.get("role", "").strip(), "segment": r.get("segment", "").strip(),
               "start": start, "end": end, "leave_type": leave_kind(r.get("leave_type", "")) if end else "",
               "quota": to_num(r.get("quota")), "prior_quota": to_num(r.get("prior_quota")),
               "ote": to_num(r.get("ote")), "row": r["_row"], "problems": []}
        rep["currency"] = (r.get("currency", "").strip().upper() or money_currency(r.get("quota"))
                           or money_currency(r.get("ote")) or "")
        oc = money_currency(r.get("ote"))
        rep["ote_currency"] = oc or rep["currency"]
        rep["country"] = country_code(r.get("country"), r.get("state"))
        if r.get("start_date") and start is None:
            rep["problems"].append(f"unreadable start date '{r.get('start_date')}'")
        if r.get("end_date") and end is None:
            rep["problems"].append(f"unreadable end date '{r.get('end_date')}'")
        if start and end and end < start:
            rep["problems"].append("end date before start date")
            rep["end"] = None
            rep["bad_dates"] = True
        for k in ("quota", "ote", "prior_quota"):
            if r.get(k) and rep[k] is None:
                rep["problems"].append(f"unreadable {k} '{r.get(k)}'")
            elif rep[k] is not None and rep[k] < 0:
                rep["problems"].append(f"negative {k}")
                rep[k] = None
        rep["role_key"] = role_key(rep["role"])
        rep["counts"] = carries_quota(rep["role"], CFG)
        rep["ramp_months"] = ramp_months_for(rep["role"], CFG)
        reps[rid] = rep
        for p in rep["problems"]:
            notes.append(f"roster row {r['_row']} ({rid}): {p}")
    info = {"file": os.path.basename(path), "rows": len(rows), "columns": sorted(cols), "not_read": unmatched,
            "duplicates": sorted(set(dupes))}
    COUNTRY_COLUMN["present"] = "country" in cols   # a state is read only beside country US
    return reps, info, rows


COUNTRY_COLUMN = {"present": False}   # whether this run's roster says where each seller works
COUNTRY_WORDS = {"UK": "GB", "EL": "GR", "USA": "US"}   # common non-ISO spellings of an ISO-3166 alpha-2 code


def country_code(country, state=""):
    """ISO-3166 alpha-2 ('DE'), with a US state as 'US-CA', from a country cell and an optional state cell. Anything
    else is kept as written, so the plan-change check can name it rather than guess."""
    c = re.sub(r"\s+", "", str(country or "")).upper().replace("_", "-")
    st = re.sub(r"\s+", "", str(state or "")).upper()
    c = COUNTRY_WORDS.get(c, c)
    if c == "US" and re.fullmatch(r"[A-Z]{2}", st):
        return f"US-{st}"
    return c if re.fullmatch(r"[A-Z]{2}(-[A-Z]{2})?", c) else str(country or "").strip()


def load_bookings(path, reps, notes):
    rows, cols, unmatched = read_table(path, "bookings")
    need = {"rep", "close_date", "amount"} - cols
    if need:
        raise InputError(f"{os.path.basename(path)}: no {', '.join(sorted(need))} column")
    df = file_order([r.get("close_date", "") for r in rows], "bookings", notes)
    out, seen = [], {}
    skipped = Counter()
    unknown_types, unknown_reps = Counter(), Counter()
    exact_dupes, negatives = [], []
    for r in rows:
        d = to_date(r.get("close_date"), df)
        amt = to_num(r.get("amount"))
        rep = r.get("rep", "").strip()
        if d is None or amt is None or not rep:
            skipped["unreadable date, amount or rep"] += 1
            notes.append(f"bookings row {r['_row']}: unreadable date, amount or rep, skipped")
            continue
        t_raw = r.get("type", "")
        t = booking_type(t_raw) if t_raw else "new"
        if t is None:
            unknown_types[t_raw] += 1
            t = "unknown"
        b = {"deal_id": r.get("deal_id", "").strip(), "rep": rep, "date": d, "amount": amt, "type": t,
             "type_raw": t_raw, "prior": to_num(r.get("prior_amount")), "discount": to_num(r.get("discount_pct")),
             "involved": to_bool(r.get("seller_involved")), "account": r.get("account", ""), "row": r["_row"],
             "currency": (r.get("currency", "").strip().upper() or money_currency(r.get("amount")) or "")}
        key = (b["deal_id"], rep, d, amt, t) if b["deal_id"] else None
        if key and key in seen:
            exact_dupes.append(b["deal_id"])
            notes.append(f"bookings row {r['_row']}: {b['deal_id']} repeats row {seen[key]} exactly; counted once")
            continue
        if key:
            seen[key] = r["_row"]
        if amt < 0:
            negatives.append(r["_row"])
        if rep not in reps:
            unknown_reps[rep] += 1
        out.append(b)
    if unknown_types:
        notes.append("booking types not recognised (counted toward nothing): " +
                     ", ".join(f"'{k}' ({n})" for k, n in sorted(unknown_types.items())))
    if negatives:
        notes.append(f"{len(negatives)} negative booking(s) (rows {', '.join(map(str, negatives[:8]))}) are netted "
                     "into the rep's total as reversals")
    if unknown_reps:
        notes.append("bookings credited to people not on the roster (kept out of rep figures): " +
                     ", ".join(f"{k} ({n})" for k, n in sorted(unknown_reps.items())))
    info = {"file": os.path.basename(path), "rows": len(rows), "columns": sorted(cols), "not_read": unmatched,
            "duplicates_dropped": len(exact_dupes), "unknown_reps": sorted(unknown_reps),
            "unknown_types": dict(sorted(unknown_types.items())), "skipped": sum(skipped.values())}
    return out, info, rows


def load_potential(path, notes):
    rows, cols, _ = read_table(path, "potential")
    if not {"rep", "potential"} <= cols:
        raise InputError(f"{os.path.basename(path)}: needs rep and potential columns")
    pot = {}
    for r in rows:
        v = to_num(r.get("potential"))
        if r.get("rep") and v is not None and v >= 0:
            pot[r["rep"].strip()] = pot.get(r["rep"].strip(), 0.0) + v
        else:
            notes.append(f"potential row {r['_row']}: unreadable, skipped")
    return pot, rows


def load_json(path, what):
    try:
        with open(path, encoding="utf-8") as fh:
            x = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"{what}: {e}")
    if not isinstance(x, dict):
        raise InputError(f"{what}: must be a JSON object")
    return x


# ---------------------------------------------------------------- small helpers


def median(xs):
    return statistics.median(xs) if xs else None


def pct(xs, q):
    """Linear-interpolated percentile (q from 0 to 1) of a list; None when empty."""
    if not xs:
        return None
    s = sorted(xs)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo = math.floor(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def r2(x, n=2):
    return None if x is None else round(x, n)


def money(x, ccy):
    if x is None:
        return "not assessed"
    sym = {"USD": "$", "EUR": "€", "GBP": "£"}.get(ccy or "")
    v = f"{abs(x):,.0f}"
    sign = "-" if x < 0 else ""
    return f"{sign}{sym}{v}" if sym else f"{sign}{ccy + ' ' if ccy else ''}{v}"


def share(x):
    return "not assessed" if x is None else f"{x * 100:.0f}%"


def ramped_by(rep):
    """The date a rep finished ramping on the configured ramp (start + ramp months x 30.44 days)."""
    return rep["start"] + dt.timedelta(days=DAYS_PER_MONTH * rep["ramp_months"])


def in_seat(rep, d):
    return rep["start"] is not None and rep["start"] <= d and (rep["end"] is None or rep["end"] >= d)


def finding(fid, area, severity, text, metric, definition, value, threshold, source, evidence):
    return {"id": fid, "area": area, "severity": severity, "finding": text, "metric": metric,
            "definition": definition, "value": value, "threshold": threshold, "source": source,
            "evidence": evidence}


SHARE_METRICS = {"quota above capacity", "quota over-assignment", "capacity coverage", "share at quota", "SPIFF cost share",
                 "double credit share"}


def shown_value(f, ccy):
    """A finding's value as a reader writes it: money with its currency, a share in percent."""
    v = f["value"]
    if not isinstance(v, (int, float)):
        return v
    if f["metric"] == "quota carried while ramping":
        return money(v, ccy)
    return f"{round(v * 100, 1):g}%" if f["metric"] in SHARE_METRICS else v


# ---------------------------------------------------------------- credited bookings


def plan_bookings(bookings, ccy):
    """Bookings in the plan currency, and the others (never converted, never added)."""
    keep = [b for b in bookings if not b["currency"] or b["currency"] == ccy]
    other = [b for b in bookings if b["currency"] and b["currency"] != ccy]
    return keep, other


def credited(bookings, rep, a, b, types):
    """Sum credited to rep with a <= date < b, for the given booking types."""
    return sum((x["amount"] for x in bookings if x["rep"] == rep and a <= x["date"] < b and x["type"] in types), 0.0)


def double_credit(bookings, types):
    """Deals credited to more than one rep: (extra amount / total amount, deal ids)."""
    by = defaultdict(list)
    for b in bookings:
        if b["deal_id"] and b["type"] in types:
            by[b["deal_id"]].append(b)
    total = sum(b["amount"] for b in bookings if b["type"] in types)
    extra, ids = 0.0, []
    for k, xs in by.items():
        if len({x["rep"] for x in xs}) > 1:
            amounts = sorted((x["amount"] for x in xs), reverse=True)
            extra += sum(amounts[1:])
            ids.append(k)
    return (extra / total if total > 0 else None), sorted(ids)


# ---------------------------------------------------------------- attainment


def attainment(reps, bookings, cfg, w0, w1):
    """Per-rep attainment over the window [w0, w1). Included: quota roles, ramped before the window opened
    (start + ramp months <= w0) and in seat to its end. Everyone else is listed with the reason."""
    types = set(cfg["quota_types"])
    rows = []
    for rep in sorted(reps.values(), key=lambda r: r["rep"]):
        q = rep["prior_quota"] if rep["prior_quota"] is not None else rep["quota"]
        q_src = "prior_quota" if rep["prior_quota"] is not None else "quota"
        got = credited(bookings, rep["rep"], w0, w1, types)
        reason = ""
        if rep.get("unknown_left_out"):
            reason = f"role not recognised ({rep['role_key'].strip('()')}), with no quota"
        elif rep["counts"] is False:
            reason = f"not a quota role ({rep['role_key']}: its quota is not bookings)"
        elif rep.get("bad_dates") or rep["start"] is None:
            reason = "no usable start date"
        elif rep["start"] >= w1 or (rep["end"] is not None and rep["end"] < w0):
            reason = "not in seat during the window"
        elif rep["start"] > w0:
            reason = "joined during the window"
        elif ramped_by(rep) > w0:
            reason = f"ramping in the window (ramped {ramped_by(rep).isoformat()})"
        elif rep["end"] is not None and rep["end"] < w1 - dt.timedelta(days=1):
            reason = "left during the window"
        elif not q:
            reason = "no quota"
        row = {"rep": rep["rep"], "role": rep["role_key"], "segment": rep["segment"], "quota": q, "quota_source": q_src,
               "credited": got, "attainment": (got / q) if q else None, "included": not reason, "reason": reason}
        rows.append(row)
    if not bookings:   # nothing booked in the plan currency: attainment is not assessed, never 0%
        for r in rows:
            if r["included"]:
                r["included"], r["reason"], r["attainment"] = False, "not assessed: " + absent("--bookings", "no bookings"), None
    inc = [r for r in rows if r["included"]]
    att = [r["attainment"] for r in inc]
    total = sum(r["credited"] for r in inc)
    top = sorted((r["credited"] for r in inc), reverse=True)
    k = max(1, math.ceil(len(top) * 0.2)) if top else 0
    stats = {"reps": len(inc), "at_or_above_quota": sum(1 for a in att if a >= 1.0),
             "share_at_quota": (sum(1 for a in att if a >= 1.0) / len(att)) if att else None,
             "median": median(att), "p25": pct(att, 0.25), "p75": pct(att, 0.75),
             "mean": (sum(att) / len(att)) if att else None,
             "top_20pct_reps": k, "top_20pct_share": (sum(top[:k]) / total) if total > 0 else None,
             "small_sample": len(inc) < cfg["small_sample"],
             "uses_roster_quota": sorted(r["rep"] for r in inc if r["quota_source"] == "quota"),
             "excluded": {r["rep"]: r["reason"] for r in rows if not r["included"]}}
    return rows, stats


def productivity(att_rows, reps, cfg, have_bookings=True):
    """Steady-state yearly productivity: the median credited bookings of the reps in the attainment base (fully
    ramped, whole window), by role, and by role and segment where a segment has min_reps_segment of them."""
    by_role, by_seg = defaultdict(list), defaultdict(list)
    if not have_bookings:   # nothing booked in the plan currency: productivity is not measured, never 0
        return {}
    for r in att_rows:
        if r["included"]:
            by_role[r["role"]].append(r["credited"])
            by_seg[(r["role"], r["segment"])].append(r["credited"])
    out = {}
    for role, xs in by_role.items():
        out[(role, None)] = {"value": median(xs), "reps": len(xs), "source": f"median of {len(xs)} ramped {role}s"}
    for (role, seg), xs in by_seg.items():
        if len(xs) >= cfg["min_reps_segment"]:
            out[(role, seg)] = {"value": median(xs), "reps": len(xs),
                                "source": f"median of {len(xs)} ramped {role}s in {seg}"}
    return out


def prod_for(prod, reps, role, seg, cfg):
    """(yearly productivity, source) for a role and segment: measured, else quota x expected attainment."""
    if (role, seg) in prod:
        return prod[(role, seg)]["value"], prod[(role, seg)]["source"]
    if (role, None) in prod:
        return prod[(role, None)]["value"], prod[(role, None)]["source"]
    if cfg["expected_attainment"]:
        qs = [r["quota"] for r in reps.values() if r["role_key"] == role and r["quota"]]
        if qs:
            return median(qs) * cfg["expected_attainment"], (f"median {role} quota x expected_attainment "
                                                             f"{cfg['expected_attainment']}")
    return None, "not assessed: " + absent("--bookings", "no ramped rep to measure and no expected_attainment")


# ---------------------------------------------------------------- ramp and attrition


def peer_quarter(reps, bookings, rep, a, b, types, cfg):
    """What ramped peers booked over the same calendar months [a, b): the median credited bookings of reps in the
    same role (and segment, where min_reps_segment such peers exist) who were ramped by a and in seat to b. Reading
    each tenure quarter against the same calendar months keeps a heavy fourth quarter out of the ramp curve.
    None when there are no such peers, or they booked nothing."""
    def peers(same_segment):
        return [r for r in reps.values() if r is not rep and r["role_key"] == rep["role_key"] and r["start"]
                and not r.get("bad_dates") and ramped_by(r) <= a and (r["end"] is None or r["end"] >= b)
                and (not same_segment or r["segment"] == rep["segment"])]
    group = peers(True)
    if len(group) < cfg["min_reps_segment"]:
        group = peers(False)
    m = median([credited(bookings, r["rep"], a, b, types) for r in group])
    return m or None


def ramp_curve(reps, bookings, prod, cfg, data_start, plan_start):
    """Productivity by tenure quarter, from hiring cohorts: for each tenure quarter, the median over reps observed
    for that whole quarter of (credited bookings in the quarter / what ramped peers booked over the same calendar
    months), falling back to a quarter of steady-state productivity when there are no such peers."""
    types = set(cfg["quota_types"])
    out = {}
    for role in sorted({r["role_key"] for r in reps.values() if r["counts"] is not False}):
        quarters = []
        for q in range(1, cfg["ramp_quarters"] + 1):
            vals, shares = [], []
            for rep in reps.values():
                if rep["role_key"] != role or rep["start"] is None or rep.get("bad_dates") or rep["start"] < data_start:
                    continue
                a, b = add_months(rep["start"], 3 * (q - 1)), add_months(rep["start"], 3 * q)
                if b > plan_start or (rep["end"] is not None and rep["end"] < b - dt.timedelta(days=1)):
                    continue
                got = credited(bookings, rep["rep"], a, b, types)
                vals.append(got)
                base = peer_quarter(reps, bookings, rep, a, b, types, cfg) or \
                    ((prod_for(prod, reps, role, rep["segment"], cfg)[0] or 0) / 4)
                if base:
                    shares.append(got / base)
            quarters.append({"role": role, "tenure_quarter": q, "reps": len(vals), "median_bookings": median(vals),
                             "share": median(shares), "enough": len(shares) >= cfg["ramp_min_reps"]})
        reached = None
        for x in quarters:
            if not x["enough"] or x["share"] is None:
                break
            if x["share"] >= cfg["ramp_reached"]:
                reached = x["tenure_quarter"]
                break
        out[role] = {"quarters": quarters, "measured": reached is not None,
                     "ramp_months": reached * 3 if reached else None,
                     "default_months": next((r["ramp_months"] for r in reps.values() if r["role_key"] == role),
                                            cfg["ramp_months"])}
    return out


def ramp_share(curve, role, months_in, default_months):
    """The share of steady-state productivity a seller delivers months_in months after starting."""
    if months_in < 0:
        return 0.0
    c = curve.get(role)
    if c and c["measured"]:
        q = int(months_in // 3) + 1
        if q * 3 > c["ramp_months"]:
            return 1.0
        return max(0.0, min(1.0, c["quarters"][q - 1]["share"]))
    return min(1.0, months_in / default_months) if default_months > 0 else 1.0


def attrition(reps, cfg, w0, w1):
    """Leavers in [w0, w1) / average headcount over the window's month starts, by role, split by kind."""
    out = {}
    roles = sorted({r["role_key"] for r in reps.values()})
    months = [add_months(w0, i) for i in range(12)]
    for role in roles:
        rs = [r for r in reps.values() if r["role_key"] == role and r["start"] and not r.get("bad_dates")]
        heads = [sum(1 for r in rs if in_seat(r, d)) for d in months]
        avg = sum(heads) / len(heads)
        leavers = [r for r in rs if r["end"] is not None and w0 <= r["end"] < w1]
        kinds = Counter(r["leave_type"] for r in leavers)
        rate = (len(leavers) / avg) if avg else None
        override = {str(k).upper(): v for k, v in cfg["attrition_by_role"].items()}.get(role.upper())
        out[role] = {"role": role, "avg_headcount": round(avg, 2), "leavers": len(leavers),
                     "voluntary": kinds.get("voluntary", 0), "involuntary": kinds.get("involuntary", 0),
                     "promotion": kinds.get("promotion", 0),
                     "not_stated": kinds.get("not stated", 0) + kinds.get("other", 0),
                     "measured_rate": rate, "rate_used": override if override is not None else (rate or 0.0),
                     "rate_source": "config attrition_by_role" if override is not None else
                     ("measured, last 12 months" if rate is not None else "no headcount: 0 assumed"),
                     "small_sample": avg < cfg["small_sample"]}
    return out


# ---------------------------------------------------------------- capacity


def month_points(start):
    """Mid-points of the 12 plan months: the date the model reads each month at."""
    return [add_months(start, m) + dt.timedelta(days=14) for m in range(12)]


def seat_capacity(start, end, role, prod_month, curve, default_months, points, rate, backfill, lead):
    """Expected bookings from one seat over the plan months: the person in it ramps from start, survives the
    yearly attrition rate month by month, leaves at a known end date; each departure is backfilled after lead
    months by a new hire who ramps from zero (the backfill's own attrition is not modelled)."""
    total = 0.0
    h = 1 - (1 - rate) ** (1 / 12) if rate else 0.0
    alive = 1.0
    leaves = []   # (month index the seat is empty from, probability of that departure)
    for i, p in enumerate(points):
        if p < start:
            continue
        if end is not None and p > end:
            if alive > 0:
                leaves.append((i, alive))   # a known departure: whoever is still in the seat leaves here
            alive = 0.0
            break
        t = (p - start).days / DAYS_PER_MONTH
        total += alive * ramp_share(curve, role, t, default_months) * prod_month
        if h:
            leaves.append((i + 1, alive * h))
            alive *= (1 - h)
    if backfill:
        year_start = points[0] - dt.timedelta(days=14)
        for i, prob in leaves:
            bstart = add_months(year_start, i + lead)
            for p in points:
                if p >= bstart:
                    total += prob * ramp_share(curve, role, (p - bstart).days / DAYS_PER_MONTH, default_months) \
                        * prod_month
    return total


def capacity(reps, prod, curve, attr, cfg, plan_start, points=None):
    """Bottom-up capacity for the plan year by role and segment, gross (heads as they are, known departures
    kept) and net (yearly attrition as a rate, with backfill after backfill_lead_months). `points`: the month
    mid-points to sum over, default all 12; a slice gives capacity to date or for the months left."""
    points = month_points(plan_start) if points is None else points
    plan_end = add_months(plan_start, 12)
    groups = defaultdict(lambda: {"heads": 0, "ramping": 0, "gross": 0.0, "net": 0.0, "rre": 0.0, "quota": 0.0,
                                  "prod": None, "prod_source": "", "reps": [], "planned_hires": 0})
    excluded, unknown, left_out, no_prod = [], [], [], []
    for rep in sorted(reps.values(), key=lambda r: r["rep"]):
        if rep.get("unknown_left_out"):
            left_out.append({"rep": rep["rep"], "role": rep["role_key"], "has_bookings": rep["has_bookings"]})
            continue
        if rep["counts"] is False:
            excluded.append({"rep": rep["rep"], "role": rep["role_key"], "quota": rep["quota"]})
            continue
        if rep["start"] is None or rep.get("bad_dates") or rep["start"] >= plan_end or \
                (rep["end"] is not None and rep["end"] < plan_start):
            continue
        if rep["counts"] is None:
            unknown.append(rep["rep"])
        role, seg = rep["role_key"], rep["segment"]
        p, src = prod_for(prod, reps, role, seg, cfg)
        g = groups[(role, seg)]
        g["heads"] += 1
        g["quota"] += rep["quota"] or 0.0
        g["ramping"] += 1 if ramped_by(rep) > plan_start else 0
        g["prod"], g["prod_source"] = p, src
        g["reps"].append(rep["rep"])
        dm = rep["ramp_months"]
        rate = attr.get(role, {}).get("rate_used", 0.0)
        # seats, not money: a productivity of 0 or none at all must not turn people in seat into 0 ramped reps
        g["rre"] += seat_capacity(rep["start"], rep["end"], role, 1 / 12, curve, dm, points, rate, True,
                                  cfg["backfill_lead_months"])
        if p is None:
            no_prod.append(rep["rep"])
            continue
        gross = seat_capacity(rep["start"], rep["end"], role, p / 12, curve, dm, points, 0.0, False, 0)
        net = seat_capacity(rep["start"], rep["end"], role, p / 12, curve, dm, points, rate, True,
                            cfg["backfill_lead_months"])
        g["gross"] += gross
        g["net"] += net
    hires = []
    for h in cfg["planned_hires"]:
        role, seg, n = role_key(h["role"]), h.get("segment", ""), h.get("count", 1)
        start = h["_start"] if isinstance(h.get("_start"), dt.date) else \
            add_months(to_date(h["approved"]), cfg["hire_lead_months"])   # _start: a seat the reforecast pushed out
        p, src = prod_for(prod, reps, role, seg, cfg)
        g = groups[(role, seg)]
        g["planned_hires"] += n
        if g["prod"] is None:
            g["prod"], g["prod_source"] = p, src
        dm = ramp_months_for(h["role"], cfg)
        rate = attr.get(role, {}).get("rate_used", 0.0)
        each_g = seat_capacity(start, None, role, (p or 0) / 12, curve, dm, points, 0.0, False, 0)
        each_n = seat_capacity(start, None, role, (p or 0) / 12, curve, dm, points, rate, True,
                               cfg["backfill_lead_months"])
        g["gross"] += n * each_g
        g["net"] += n * each_n
        g["rre"] += n * seat_capacity(start, None, role, 1 / 12, curve, dm, points, rate, True,
                                      cfg["backfill_lead_months"])
        hires.append({"role": role, "segment": seg, "count": n, "approved": h["approved"],
                      "starts": start.isoformat(), "capacity_each": each_n})
    rows = []
    for (role, seg), g in sorted(groups.items()):
        rows.append({"role": role, "segment": seg, "heads_at_start": g["heads"], "ramping_at_start": g["ramping"],
                     "planned_hires": g["planned_hires"], "rre": g["rre"], "productivity": g["prod"],
                     "productivity_source": g["prod_source"],
                     "capacity_gross": None if g["prod"] is None else g["gross"],   # nothing measured is never 0
                     "capacity_net": None if g["prod"] is None else g["net"],
                     "quota_sum": g["quota"]})
    return rows, {"excluded_roles": excluded, "unknown_roles_counted": unknown, "unknown_roles_left_out": left_out,
                  "no_productivity": no_prod,
                  "planned_hires": hires}


def hire_capacity(prod, reps, curve, attr, cfg, plan_start):
    """Expected plan-year bookings from one hire_role hire approved at plan start."""
    role = role_key(cfg["hire_role"])
    vals = [v["value"] for (r, s), v in prod.items() if r == role and s is None]
    p = vals[0] if vals else prod_for(prod, reps, role, "", cfg)[0]
    if not p:
        return None, role
    start = add_months(plan_start, cfg["hire_lead_months"])
    rate = attr.get(role, {}).get("rate_used", 0.0)
    return seat_capacity(start, None, role, p / 12, curve, ramp_months_for(cfg["hire_role"], cfg),
                         month_points(plan_start), rate, True, cfg["backfill_lead_months"]), role


TYPE_LABEL = {"new": "new business", "expansion": "expansion", "renewal": "renewals", "auto_renewal": "automatic renewals",
              "step_up": "contracted step-ups", "self_serve": "self-serve", "consumption": "consumption",
              "commit": "commitments"}


def counted_types(bookings, cfg, w0, w1, ccy):
    """What credited bookings means in this report: the types counted, and last year's value of those left out."""
    name = lambda t: TYPE_LABEL.get(t, t)
    out = {}
    for b in bookings:
        if b["type"] in BOOKING_TYPES and b["type"] not in cfg["quota_types"] and w0 <= b["date"] < w1:
            out[b["type"]] = out.get(b["type"], 0.0) + b["amount"]
    left = ", ".join(f"{name(t)} {money(out[t], ccy)}" for t in BOOKING_TYPES if out.get(t))
    return ("Credited bookings, attainment, productivity and capacity count " +
            " and ".join(name(t) for t in cfg["quota_types"]) + " only (the quota types in the settings). This is how the report measures output; what the comp plan pays on is listed apart." +
            (f" Left out, all sellers last year: {left}. If the plan pays on these, add them to the quota types and use quotas that include them."
             if left else ""))


def utilisation(reps, bookings, prod, curve, cfg, w0, w1):
    """Actual credited bookings in the last year / capacity re-run on the actual roster for that year (known
    starts and departures, no assumed attrition)."""
    types = set(cfg["quota_types"])
    points = month_points(w0)
    cap = actual = 0.0
    for rep in reps.values():
        if rep["counts"] is False or rep["start"] is None or rep.get("bad_dates"):
            continue
        if rep["start"] >= w1 or (rep["end"] is not None and rep["end"] < w0):
            continue
        p, _ = prod_for(prod, reps, rep["role_key"], rep["segment"], cfg)
        if p is None:
            continue
        cap += seat_capacity(rep["start"], rep["end"], rep["role_key"], p / 12, curve, rep["ramp_months"], points,
                             0.0, False, 0)
        actual += credited(bookings, rep["rep"], w0, w1, types)
    return {"actual": actual, "capacity": cap, "utilisation": (actual / cap) if cap else None}


# ---------------------------------------------------------------- quotas and pay


def full_quota_ramping(reps, cfg, plan_start):
    """Quota-role reps still ramping at plan start whose quota is at or above the median full quota of ramped
    peers in the same role and segment: no ramp relief."""
    out = []
    for rep in sorted(reps.values(), key=lambda r: r["rep"]):
        if rep["counts"] is False or not rep["quota"] or rep["start"] is None or rep.get("bad_dates"):
            continue
        if rep["end"] is not None and rep["end"] < plan_start:
            continue
        if ramped_by(rep) <= plan_start:
            continue
        peers = [r["quota"] for r in reps.values() if r is not rep and r["role_key"] == rep["role_key"]
                 and r["segment"] == rep["segment"] and r["quota"] and r["start"] and ramped_by(r) <= plan_start
                 and (r["end"] is None or r["end"] >= plan_start)]
        if peers and rep["quota"] >= median(peers):
            out.append({"rep": rep["rep"], "role": rep["role_key"], "segment": rep["segment"], "quota": rep["quota"],
                        "peer_median_quota": median(peers), "ramped_by": ramped_by(rep).isoformat()})
    return out


def quota_ote(reps, cfg, ccy, plan_start):
    rows = []
    for rep in sorted(reps.values(), key=lambda r: r["rep"]):
        if rep["counts"] is False or (rep["end"] is not None and rep["end"] < plan_start):
            continue
        if rep["start"] is not None and not rep.get("bad_dates") and ramped_by(rep) > plan_start:
            rows.append({"rep": rep["rep"], "role": rep["role_key"], "segment": rep["segment"],
                         "band": segment_band(rep["segment"], cfg) or "", "quota": rep["quota"], "ote": rep["ote"],
                         "ratio": None, "band_low": None, "band_high": None,
                         "flag": "not compared: ramping at plan start (a ramp quota is lower on purpose)"})
            continue
        band = segment_band(rep["segment"], cfg)
        lo_hi = cfg["quota_ote_bands"].get(band) if band else None
        row = {"rep": rep["rep"], "role": rep["role_key"], "segment": rep["segment"], "band": band or "",
               "quota": rep["quota"], "ote": rep["ote"], "ratio": None, "band_low": lo_hi[0] if lo_hi else None,
               "band_high": lo_hi[1] if lo_hi else None, "flag": ""}
        if not rep["quota"] or not rep["ote"]:
            row["flag"] = "not assessed: quota or OTE missing"
        elif rep["ote_currency"] and rep["currency"] and rep["ote_currency"] != rep["currency"]:
            row["flag"] = "not assessed: quota and OTE in different currencies"
        else:
            row["ratio"] = rep["quota"] / rep["ote"]
            if lo_hi is None:
                row["flag"] = "no band for this segment: compare with the 4.6 survey median"
            elif row["ratio"] < lo_hi[0] - 1e-9:
                row["flag"] = "below band"
            elif row["ratio"] > lo_hi[1] + 1e-9:
                row["flag"] = "above band"
            else:
                row["flag"] = "within band"
        rows.append(row)
    return rows


def fiscal_quarter(d, plan_start):
    """(fiscal year label, quarter 1-4) with fiscal years starting on plan_start's month and day."""
    months = (d.year - plan_start.year) * 12 + d.month - plan_start.month - (1 if d.day < plan_start.day else 0)
    fy = math.floor(months / 12)
    q = (months - fy * 12) // 3 + 1
    return fy, q


def seasonality(bookings, cfg, plan_start, data_start):
    """Credited bookings by fiscal quarter for each complete past fiscal year (latest first), and the
    weighted split (seasonality_weights, latest year first)."""
    types = set(cfg["quota_types"])
    years = []
    for k in range(1, len(cfg["seasonality_weights"]) + 1):
        a = add_months(plan_start, -12 * k)
        if a < data_start:
            break
        qs = [0.0] * 4
        for b in bookings:
            if b["type"] in types and a <= b["date"] < add_months(a, 12):
                qs[fiscal_quarter(b["date"], plan_start)[1] - 1] += b["amount"]
        tot = sum(qs)
        if tot > 0:
            years.append({"year_start": a.isoformat(), "bookings": qs, "shares": [x / tot for x in qs],
                          "weight": cfg["seasonality_weights"][k - 1]})
    if not years:
        return {"years": [], "weighted": None}
    wsum = sum(y["weight"] for y in years)
    weighted = [sum(y["shares"][i] * y["weight"] for y in years) / wsum for i in range(4)] if wsum else None
    return {"years": years, "weighted": weighted}


DISCOUNT_DEFINITION = ("list-value-weighted mean discount = sum(list value x discount) / sum(list value), where list "
                       "value = booked amount / (1 - discount_pct / 100), so 1 - sum(booked) / sum(list); median of "
                       "the per-booking discounts alongside. Bookings of zero or less and 100% credits (discount of "
                       "99.5% or more) are left out. On the booked amount, not the whole contract")
DISCOUNT_CREDIT = 99.5   # [wiki average-discount-by-band: 100% promotional credits are excluded; revops-deal-desk's edge]


def weighted_discount(rows):
    """(list-value-weighted mean discount in %, median in %) of (amount, discount_pct) pairs already screened."""
    if not rows:
        return None, None
    net = sum(a for a, _ in rows)
    lst = sum(a / (1 - d / 100) for a, d in rows)
    return (1 - net / lst) * 100, median([d for _, d in rows])


def bunching(bookings, cfg, plan_start, w0, w1):
    """Share of credited bookings closed in the last bunching_days of each fiscal quarter, against an even
    spread, and the list-value-weighted average discount there against the rest (DISCOUNT_DEFINITION)."""
    types = set(cfg["quota_types"])
    tail, total, disc_tail, disc_rest, days_tail, days_all = 0.0, 0.0, [], [], 0, 0
    credits = 0
    for i in range(4):
        qa, qb = add_months(w0, 3 * i), add_months(w0, 3 * (i + 1))
        cut = qb - dt.timedelta(days=cfg["bunching_days"])
        days_tail += (qb - cut).days
        days_all += (qb - qa).days
        for b in bookings:
            if b["type"] in types and qa <= b["date"] < qb:
                total += b["amount"]
                late = b["date"] >= cut
                tail += b["amount"] if late else 0.0
                if b["discount"] is not None and b["discount"] >= DISCOUNT_CREDIT:
                    credits += 1
                elif b["discount"] is not None and b["amount"] > 0:
                    (disc_tail if late else disc_rest).append((b["amount"], b["discount"]))
    even = days_tail / days_all if days_all else None
    wt, mt = weighted_discount(disc_tail)
    wr, mr = weighted_discount(disc_rest)
    return {"tail_share": (tail / total) if total > 0 else None, "even_share": even,
            "ratio": (tail / total) / even if total > 0 and even else None,
            "discount_tail": wt, "discount_rest": wr, "discount_rows": len(disc_tail) + len(disc_rest),
            "discount_tail_median": mt, "discount_rest_median": mr, "discount_credits_left_out": credits,
            "discount_definition": DISCOUNT_DEFINITION}


# ---------------------------------------------------------------- comp plan audit

COMP_TYPES = ("new", "expansion", "renewal", "auto_renewal", "step_up", "self_serve", "consumption", "commit")


def check_comp(plan):
    """None if the comp plan is usable, else a message naming the problem."""
    roles = plan.get("roles")
    if not isinstance(roles, dict) or not roles:
        return "comp plan: roles must be an object naming each role's plan"
    for name, r in roles.items():
        if not isinstance(r, dict):
            return f"comp plan: roles.{name} must be an object"
        cr = r.get("credit", {})
        if not isinstance(cr, dict) or not all(k in COMP_TYPES and _num(v) and v >= 0 for k, v in cr.items()):
            return f"comp plan: roles.{name}.credit maps booking types ({', '.join(COMP_TYPES)}) to rates of 0 or more"
        acc = r.get("accelerators", [])
        if not isinstance(acc, list) or not all(isinstance(a, dict) and _num(a.get("above_pct"))
                                                and _num(a.get("multiplier")) for a in acc):
            return f"comp plan: roles.{name}.accelerators is a list of {{above_pct, multiplier}}"
        if r.get("renewal_basis") not in (None, "full", "increase"):
            return f"comp plan: roles.{name}.renewal_basis is 'full' or 'increase'"
        if r.get("clawback_days") is not None and (not _num(r["clawback_days"]) or r["clawback_days"] < 0):
            return f"comp plan: roles.{name}.clawback_days must be a number of days"
    for s in plan.get("spiffs", []) or []:
        if not isinstance(s, dict) or not s.get("name") or to_date(s.get("start")) is None:
            return "comp plan: each SPIFF needs name and start (a date); end and cost are optional"
        if s.get("end") and to_date(s["end"]) is None:
            return f"comp plan: SPIFF {s['name']}: end is not a date"
    for k in ("commission_budget", "double_credit_pct"):
        if plan.get(k) is not None and (not _num(plan[k]) or plan[k] < 0):
            return f"comp plan: {k} must be a number of 0 or more"
    if plan.get("effective_date") and to_date(plan["effective_date"]) is None:
        return "comp plan: effective_date is not a date"
    if plan.get("change") is not None:
        return check_change(plan["change"])
    return None


COMP_RULES = {
    "credit:auto_renewal": ("credit rate on automatic renewals", "0"),
    "credit:step_up": ("credit rate on contracted step-ups", "0"),
    "credit:renewal_basis": ("renewal credit basis", "the increase only"),
    "credit:self_serve": ("self-serve credit rule", "a written seller-involvement rule"),
    "accelerators": ("top accelerator", "{accelerator_max}x the base rate or less [pack default edge]"),
    "deal_cap": ("single-deal credit cap", "a cap when accelerators exist"),
    "clawback": ("clawback window", "a stated window; most often {claw_lo}-{claw_hi} days"),
    "quota_measure": ("quota measure", "committed or consumed revenue, stated"),
    "retention_measure": ("renewal or expansion credit", "at least one role"),
    "double_credit": ("double credit allowed", "{dc_max}% or less"),
    "double_credit_measured": ("double credit share", "{dc_max}% or less"),
    "mid_year_change": ("plan effective date", "the plan start"),
}


def cfg_fmt(cfg):
    return {"accelerator_max": f"{cfg['accelerator_max']:g}", "claw_lo": f"{cfg['clawback_days'][0]:g}",
            "claw_hi": f"{cfg['clawback_days'][1]:g}", "dc_max": f"{cfg['double_credit_max'] * 100:g}"}


def comp_audit(plan, bookings, cfg, plan_start, w0, w1, lens, measured_double):
    """Credit-table, accelerator, clawback, SPIFF and plan-change checks. Each row: check, role, status, finding,
    evidence, source."""
    rows = []

    def add(check, role, status, text, evidence, source):
        rows.append({"check": check, "role": role, "status": status, "finding": text, "evidence": evidence,
                     "source": source})
    last = [b for b in bookings if w0 <= b["date"] < w1]
    by_type = Counter()
    for b in last:
        by_type[b["type"]] += b["amount"]
    any_retention = False
    for name, r in sorted(plan["roles"].items()):
        cr = r.get("credit", {})
        base = r.get("base_rate_pct")
        if cr.get("renewal", 0) > 0 or cr.get("expansion", 0) > 0:
            any_retention = True
        for t, label in (("auto_renewal", "automatic renewals"), ("step_up", "contracted step-ups")):
            if cr.get(t, 0) > 0:
                paid = by_type.get(t, 0.0)
                cost = paid * cr[t] * base / 100 if _num(base) else None
                ev = f"credit rate {cr[t]:g} on {label}; {money(paid, CCY)} of {label} last year"
                if cost is not None:
                    ev += f", about {money(cost, CCY)} in commission at the {base:g}% base rate"
                add(f"credit:{t}", name, "flag", f"{name} plan pays on {label}, which need no seller work", ev,
                    "operator credit table (pay nothing on automatic renewals and contracted step-ups)")
            elif t in cr:
                add(f"credit:{t}", name, "ok", f"{label} earn no credit", f"credit rate 0 on {label}",
                    "operator credit table")
        if cr.get("renewal", 0) > 0:
            basis = r.get("renewal_basis")
            ren = [b for b in last if b["type"] == "renewal"]
            full = sum(b["amount"] for b in ren)
            inc = sum(max(0.0, b["amount"] - b["prior"]) for b in ren if b["prior"] is not None)
            ev = f"renewals last year {money(full, CCY)}; the increase on them {money(inc, CCY)}" if ren else \
                "no renewal bookings last year"
            if basis == "full":
                add("credit:renewal_basis", name, "flag", f"{name} plan credits renewals on the full amount, not "
                    "the increase", ev, "operator credit table (renewal with more spend: the increase only)")
            elif basis is None:
                add("credit:renewal_basis", name, "flag", f"{name} plan credits renewals but does not say whether on "
                    "the full amount or the increase", ev, "operator credit table; comp one-pager 'what gets credit'")
            else:
                add("credit:renewal_basis", name, "ok", "renewals credited on the increase only", ev,
                    "operator credit table")
        if cr.get("self_serve", 0) > 0:
            rule = str(r.get("self_serve_rule") or "").strip()
            ss = [b for b in last if b["type"] == "self_serve"]
            no_hand = [b for b in ss if b["involved"] is False]
            ev = f"{len(ss)} self-serve bookings last year, {len(no_hand)} marked with no seller involvement"
            if not rule:
                add("credit:self_serve", name, "flag", f"{name} plan credits self-serve revenue with no written "
                    "seller-involvement rule", ev, "eChai: credit self-serve only where the seller took part, "
                    "within a window, with a sampled audit")
            else:
                add("credit:self_serve", name, "ok", f"self-serve credit rule: {rule}", ev, "eChai")
        acc = r.get("accelerators") or []
        steep = max((a["multiplier"] for a in acc), default=None)
        if steep is not None and steep > cfg["accelerator_max"]:
            add("accelerators", name, "flag", f"{name} accelerator reaches {steep:g}x the base rate",
                f"tiers: " + ", ".join(f"{a['multiplier']:g}x above {a['above_pct']:g}%" for a in acc),
                "Larkin (steep accelerators led reps to time deals and discount); Battery tiers 1.25/1.35/1.5x; "
                f"the {cfg['accelerator_max']:g}x edge is a pack default")
        elif steep is not None:
            add("accelerators", name, "ok", f"accelerators up to {steep:g}x", ", ".join(
                f"{a['multiplier']:g}x above {a['above_pct']:g}%" for a in acc), "Battery tiers 1.25/1.35/1.5x")
        if acc and r.get("single_deal_cap") in (None, "", 0):
            add("deal_cap", name, "review", f"{name} has accelerators and no cap on credit from one large deal",
                "single_deal_cap not set", "comp one-pager pitfall: accelerators with no cap on single large deals")
        cb = r.get("clawback_days")
        lo, hi = cfg["clawback_days"]
        if cb is None:
            add("clawback", name, "flag", f"{name} plan has no clawback for cancellation or non-payment",
                "clawback_days not set", "CaptivateIQ and QuotaPath (vendor): clawback on cancellation, "
                "non-payment or churn within a stated window")
        elif not lo <= cb <= hi:
            add("clawback", name, "review", f"{name} clawback window is {cb:g} days, outside the most common "
                f"{lo}-{hi} days", f"clawback_days {cb:g}", "QuotaPath (vendor): most often 60-120 days; "
                "CaptivateIQ (vendor): 6-12 months for subscriptions")
        else:
            add("clawback", name, "ok", f"clawback window {cb:g} days", f"clawback_days {cb:g}", "QuotaPath (vendor)")
        if lens["pricing"] == "usage":
            qm = norm_key(r.get("quota_measure", ""))
            if not any(w in qm for w in ("commit", "consum", "usage", "run rate")):
                add("quota_measure", name, "flag", f"{name} plan does not say whether quota is on committed or "
                    "consumed revenue", f"quota_measure '{r.get('quota_measure', '')}'; usage bookings present",
                    "wiki PLN-Q15; MongoDB case: every usage crediting rule has a side effect")
    if not any_retention:
        add("retention_measure", "all", "flag", "the comp plan pays no role on renewal or expansion",
            "no credit rate above 0 for renewal or expansion", "comp one-pager pitfall; WorldatWork: 10+ quarters "
            "of rising churn when AEs owning renewals were paid only on new bookings")
    dc = plan.get("double_credit_pct")
    measured = measured_double[0]
    if dc is not None and dc / 100 > cfg["double_credit_max"]:
        add("double_credit", "all", "flag", f"double credit allowed up to {dc:g}%",
            f"double_credit_pct {dc:g}", "Alexander Group: 10% or less as a starting point")
    if measured is not None and measured > cfg["double_credit_max"]:
        add("double_credit_measured", "all", "flag", f"{measured * 100:.1f}% of credited bookings were credited "
            "twice last year", "deals: " + ", ".join(measured_double[1][:8]), "Alexander Group: 10% or less")
    elif measured is not None:
        add("double_credit_measured", "all", "ok", f"{measured * 100:.1f}% of credited bookings credited twice",
            ("deals: " + ", ".join(measured_double[1][:8])) if measured_double[1] else "no split deals",
            "Alexander Group: 10% or less")
    eff = to_date(plan.get("effective_date"))
    if eff and eff != plan_start:
        add("mid_year_change", "all", "flag", f"the plan takes effect {eff.isoformat()}, not at the plan start "
            f"{plan_start.isoformat()}", f"effective_date {eff.isoformat()}",
            "a16z: never change a plan mid-year")
    return rows


def spiffs(plan, cfg, plan_start):
    rows, cost = [], 0.0
    plan_end = add_months(plan_start, 12)
    for s in plan.get("spiffs", []) or []:
        a, b = to_date(s["start"]), to_date(s.get("end"))
        weeks = ((b - a).days + 1) / 7 if b else None
        c = s.get("cost") if _num(s.get("cost")) else None
        if a < plan_end and (b is None or b >= plan_start):   # cost counts when the SPIFF runs in the plan year
            cost += c or 0.0
        if b is None:
            flag = "flag: no end date (an always-on SPIFF becomes part of the plan)"
        elif b < a:
            flag = "flag: ends before it starts"
        elif weeks >= 52:
            flag = "flag: runs all year (an always-on SPIFF becomes part of the plan)"
        elif weeks > cfg["spiff_max_weeks"] + 1e-9:
            flag = f"flag: {weeks:.1f} weeks, longer than the typical 2-{cfg['spiff_max_weeks']:g}"
        else:
            flag = "ok"
        rows.append({"name": s["name"], "start": a.isoformat(), "end": b.isoformat() if b else "",
                     "weeks": r2(weeks, 1), "cost": c, "flag": flag})
    budget = plan.get("commission_budget")
    share_ = (cost / budget) if budget else None
    return rows, {"count": len(rows), "cost": cost, "budget": budget, "cost_share": share_}


# ---------------------------------------------------------------- in-year reforecast triggers

REPLAN_COLS = ["trigger", "measured", "plan_assumption", "threshold", "fired", "detail"]


def months_complete(plan_start, as_of):
    """Whole plan months finished by as_of: month k is complete when as_of is on or after its last day."""
    k = 0
    while k < 12 and add_months(plan_start, k + 1) - dt.timedelta(days=1) <= as_of:
        k += 1
    return k


def in_plan_year(plan_start, as_of):
    """(True, "") inside the plan year, else (False, why the reforecast is not assessed)."""
    if as_of <= plan_start:
        return False, "the plan year has not started"
    if as_of >= add_months(plan_start, 12):
        return False, "the plan year has ended: run the next plan year from its own plan start"
    return True, ""


def split_to_date(split, k):
    """Share of the year's target the plan expects in its first k months: the quarterly split, each quarter spread
    evenly over its three months (an even split when the plan gives none)."""
    s = split or [1, 1, 1, 1]
    return sum(s[m // 3] / sum(s) / 3 for m in range(k))


def plan_snapshot(reps, plan_start):
    """The roster as the plan saw it at plan start: later starts set aside, later end dates not yet known."""
    out = {}
    for rid, r in reps.items():
        if r["start"] is not None and not r.get("bad_dates") and r["start"] >= plan_start:
            continue
        x = dict(r)
        if x["end"] is not None and x["end"] > plan_start:
            x["end"], x["leave_type"] = None, ""
        out[rid] = x
    return out


def asof_snapshot(reps, as_of):
    """The roster as it stands at as_of: leavers gone (a seat counts again only when a replacement is on the roster
    or still planned), actual starts in."""
    return {rid: r for rid, r in reps.items() if r["end"] is None or r["end"] > as_of}


def planned_seats(cfg):
    """One seat per planned hire: expected in seat hire_lead_months after approval."""
    seats = []
    for i, h in enumerate(cfg["planned_hires"]):
        appr = to_date(h["approved"])
        for _ in range(h.get("count", 1)):
            seats.append({"line": i, "role": role_key(h["role"]), "segment": str(h.get("segment") or "").strip(),
                          "approved": appr, "expected": add_months(appr, cfg["hire_lead_months"]), "rep": None,
                          "start": None})
    return sorted(seats, key=lambda s: (s["expected"], s["line"]))


def match_seats(seats, reps):
    """Fills each planned seat, earliest expected first, with the earliest roster start of the same role (and
    segment, when the plan names one) on or after its approval. Each start fills one seat. Returns the reps used."""
    cands = sorted((r for r in reps.values() if r["start"] is not None and not r.get("bad_dates")
                    and r["counts"] is not False), key=lambda r: (r["start"], r["rep"]))
    used = set()
    for s in seats:
        for r in cands:
            if r["rep"] in used or r["role_key"] != s["role"] or r["start"] < s["approved"]:
                continue
            if s["segment"] and r["segment"].strip().lower() != s["segment"].lower():
                continue
            used.add(r["rep"])
            s["rep"], s["start"] = r["rep"], r["start"]
            break
    return used


def booked(bookings, who, a, b, types):
    """Credited bookings of the given types by the given reps with a <= date < b."""
    return sum((x["amount"] for x in bookings if x["rep"] in who and a <= x["date"] < b and x["type"] in types), 0.0)


def net_total(rows):
    """Net capacity summed over the groups that could be measured; None when none could."""
    got = [r["capacity_net"] for r in rows if r["capacity_net"] is not None]
    return sum(got) if got else None


def replan(reps, plan_reps, bk, other, prod, curve, attr, cfg, plan_start, as_of, cap_info):
    """Does the plan of record need a reforecast? Four triggers compare the year so far with the plan's own
    assumptions (its phasing, hires, attrition rate and capacity model), never a fixed coverage multiple."""
    ok, why = in_plan_year(plan_start, as_of)
    out = {"in_plan_year": ok, "reason": why or None, "plan_version": cfg["plan_version"], "months_elapsed": None,
           "bookings_to_date": None, "planned_to_date": None, "capacity_to_date": None, "projected_coverage": None,
           "triggers": [], "triggers_fired": None}
    if not ok:
        return out
    ccy, types, target = CCY, set(cfg["quota_types"]), cfg["target"]
    band, n_need = cfg["replan_pace_band"], cfg["replan_months"]
    k = months_complete(plan_start, as_of)
    through = add_months(plan_start, k)          # bookings to date run to the end of the last complete month
    points = month_points(plan_start)
    quota = {rid for rid, r in reps.items() if r["counts"] is not False}
    btd = booked(bk, quota, plan_start, through, types)
    ptd = target * split_to_date(cfg["quota_quarter_split"], k) if target else None
    ctd = net_total(capacity(plan_reps, prod, curve, attr, cfg, plan_start, points[:k])[0]) if k else 0.0
    out.update({"months_elapsed": k, "bookings_to_date": btd, "planned_to_date": ptd, "capacity_to_date": ctd,
                "through": (through - dt.timedelta(days=1)).isoformat()})
    elsewhere = [b for b in other if plan_start <= b["date"] <= as_of]
    if elsewhere:
        per = Counter()
        for b in elsewhere:
            per[b["currency"]] += b["amount"]
        out["other_currency"] = ", ".join(f"{money(v, c)} ({sum(1 for b in elsewhere if b['currency'] == c)} rows)"
                                          for c, v in sorted(per.items()))
    trig = []

    def add(name, measured, assumption, threshold, fired, detail, summary=""):
        trig.append({"trigger": name, "measured": measured, "plan_assumption": assumption, "threshold": threshold,
                     "fired": fired, "detail": detail, "summary": summary})

    # T1: bookings pace against the plan's own phasing, at consecutive complete month-ends
    t1 = f"below {(1 - band) * 100:g}% of planned-to-date at each of the last {n_need} month-ends [pack default]"
    if not target:
        add("T1_pace", btd, None, t1, "not assessed", "no target in the settings: nothing to pace against")
    elif k < n_need:
        add("T1_pace", btd, ptd, t1, "not assessed", f"{k} complete month(s) so far; the trigger needs {n_need}")
    else:
        ends = []
        for m in range(k - n_need + 1, k + 1):
            got, plan = booked(bk, quota, plan_start, add_months(plan_start, m), types), target * \
                split_to_date(cfg["quota_quarter_split"], m)
            ends.append((add_months(plan_start, m) - dt.timedelta(days=1), got, plan,
                         got < (1 - band) * plan - 1e-9))
        fired = all(e[3] for e in ends)
        pace = btd / ptd if ptd else None
        add("T1_pace", btd, ptd, t1, "yes" if fired else "no", "; ".join(
            f"{d.isoformat()}: {money(g, ccy)} of {money(p, ccy)} ({share(g / p if p else None)})" for d, g, p, _ in ends)
            + ("" if cfg["quota_quarter_split"] else "; no quarterly split given, so an even split"),
            f"bookings to date are {share(pace)} of the plan's own phasing at {n_need} month-ends running "
            f"(the plan expects 100%)")

    # T2: planned seats still empty past their expected start
    seats = planned_seats(cfg)
    used = match_seats(seats, reps)
    grace = cfg["replan_seat_grace_months"]
    t2 = f"a planned seat still empty {grace} month(s) after its expected start [pack default]"
    each = {i: h["capacity_each"] for i, h in enumerate(cap_info["planned_hires"])}
    if not seats:
        add("T2_seats", 0, 0, t2, "no", "the plan has no planned hires")
    else:
        due = [s for s in seats if s["expected"] <= as_of]
        late = [s for s in seats if s["rep"] is None and add_months(s["expected"], grace) <= as_of]
        lost = sum(each.get(s["line"], 0.0) for s in late)
        bits = [f"{s['role']} {s['segment'] or '(any segment)'} approved {s['approved'].isoformat()}: expected "
                f"{s['expected'].isoformat()}, " + (f"filled by {s['rep']} from {s['start'].isoformat()}" if s["rep"] else
                                                     "still empty") for s in seats]
        add("T2_seats", len(late), len(due), t2, "yes" if late else "no", "; ".join(bits) + (
            f". The empty seats were meant to deliver {money(lost, ccy)} this year" if late else ""),
            f"{len(late)} planned seat(s) still empty at least {grace} month(s) after the expected start (the plan "
            f"expected {len(due)} in seat by now), worth {money(lost, ccy)} of this year's capacity")

    # T3: quota-role leavers since plan start against the plan's own attrition rate
    rs = [r for r in reps.values() if r["counts"] is not False and r["start"] is not None and not r.get("bad_dates")]
    leavers = sorted((r for r in rs if r["end"] is not None and plan_start < r["end"] <= as_of),
                     key=lambda r: (r["end"], r["rep"]))
    month_start = add_months(plan_start, k)
    frac = k + ((as_of - month_start).days + 1) / cal_mod.monthrange(month_start.year, month_start.month)[1] \
        if month_start <= as_of else k
    starts = [add_months(plan_start, i) for i in range(12) if add_months(plan_start, i) <= as_of]
    expected = 0.0
    for role in sorted({r["role_key"] for r in rs}):
        heads = sum(sum(1 for r in rs if r["role_key"] == role and in_seat(r, d)) for d in starts) / len(starts)
        expected += attr.get(role, {}).get("rate_used", 0.0) * heads * frac / 12
    ratio, extra = cfg["replan_attrition_ratio"], cfg["replan_attrition_min_extra"]
    fired = len(leavers) >= ratio * expected - 1e-9 and len(leavers) - expected >= extra - 1e-9
    unplanned = sorted((r for r in rs if plan_start <= r["start"] <= as_of and r["rep"] not in used),
                       key=lambda r: (r["start"], r["rep"]))
    add("T3_attrition", len(leavers), round(expected, 2),
        f"{ratio:g}x the plan's allowance and at least {extra:g} more [pack default]", "yes" if fired else "no",
        ("leavers: " + ", ".join(f"{named(r['rep'], r['role_key'])} {r['end'].isoformat()}" for r in leavers)
         if leavers else "no leavers") + f"; expected {expected:.1f} from the plan's yearly rate over {frac:.1f} "
        "months" + ("; unplanned starts (backfills): " + ", ".join(f"{named(r['rep'], r['role_key'])} "
                                                                  f"{r['start'].isoformat()}" for r in unplanned)
                    if unplanned else ""),
        f"{len(leavers)} quota-role leaver(s) since plan start against {expected:.1f} expected from the plan's "
        "attrition rate")

    # T4: year-end projection from the roster as it stands
    lead = cfg["hire_lead_months"]
    # an overdue empty seat starts no earlier than a full hiring lead from today; one not yet due keeps its date
    pushed = [{"role": s["role"], "segment": s["segment"], "approved": s["approved"].isoformat(), "count": 1,
               "_start": s["expected"] if s["expected"] > as_of else add_months(as_of, lead)}
              for s in seats if s["rep"] is None]
    rem = net_total(capacity(asof_snapshot(reps, as_of), prod, curve, attr, {**cfg, "planned_hires": pushed},
                             plan_start, points[k:])[0])
    t4 = f"projected coverage below {(1 - band) * 100:g}% of target [pack default]"
    if not target or rem is None:
        add("T4_projection", None, target, t4, "not assessed",
            "no target in the settings" if not target else "no capacity could be measured")
    else:
        proj = btd + rem
        out["projected_coverage"] = proj / target
        fired = proj / target < 1 - band - 1e-9
        add("T4_projection", proj, target, t4, "yes" if fired else "no",
            f"bookings to date {money(btd, ccy)} + {money(rem, ccy)} the model expects in the {12 - k} month(s) left, "
            f"from the roster as of {as_of.isoformat()} (leavers gone, actual starts in, "
            f"{sum(1 for s in seats if s['rep'] is None and s['expected'] <= as_of)} overdue empty planned seat(s) "
            f"starting {lead} months from now) = {share(proj / target)} of the target",
            f"projected year-end coverage {share(proj / target)} (the plan is built to reach 100% of the target)")
    out["triggers"] = trig
    out["triggers_fired"] = sum(1 for t in trig if t["fired"] == "yes")
    return out


def replan_finding(rp, cfg):
    fired = [t for t in rp["triggers"] if t["fired"] == "yes"]
    if not fired:
        return None
    t4 = any(t["trigger"] == "T4_projection" for t in fired)
    high = t4 and rp["projected_coverage"] is not None and rp["projected_coverage"] < cfg["replan_high_coverage"] - 1e-9
    pv = rp["plan_version"]
    band = cfg["replan_pace_band"]
    return finding(
        "QC-PLAN-1", "plan", "high" if high else "medium",
        f"the plan of record{f' ({pv})' if pv else ''} needs a reforecast: " + "; ".join(t["summary"] for t in fired) +
        ". Issue it as a new named version beside the plan of record, never by overwriting it, and change quotas only "
        "through the plan's written relief rule", "reforecast triggers fired",
        "the year so far against the plan's own assumptions: bookings against its phasing, planned seats against "
        "their expected start, leavers against its attrition rate, and capacity rebuilt from today's roster",
        len(fired), f"any trigger: pace under {(1 - band) * 100:g}% of planned-to-date at {cfg['replan_months']} "
        f"month-ends running; a planned seat empty {cfg['replan_seat_grace_months']} month(s) past its expected start; "
        f"leavers at {cfg['replan_attrition_ratio']:g}x the allowance and {cfg['replan_attrition_min_extra']:g}+ more; "
        f"projected coverage under {(1 - band) * 100:g}%. High under {cfg['replan_high_coverage'] * 100:g}% projected "
        "coverage [pack default]",
        "pack defaults (the wiki's reforecast trigger matrix); Kaemingk, FP&A Trends 2025 (practitioner): give a revised "
        "plan a distinct name; Workday Adaptive Planning docs (vendor): lock a version as the budget of record",
        [f"{t['trigger']}: {t['detail']}" for t in fired])


# ---------------------------------------------------------------- plan change rules by country
# Not legal advice: the skill lists what the law in each seller's country requires before a comp-plan change takes
# effect, and whether the files show it was done. It never rules on legality. Every item below was checked at its
# official source on 2026-12-18 (references/sources.md, "Rules for changing a plan"); an inference in the fact base is
# worded as a question for counsel here, never as law.

EU_MEMBERS = ("AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
              "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK")
LAW_COVERED = ("DE", "NL", "FR", "GB", "US-CA", "US-NY")
LAW = {
    "DE_structure": (
        "where a works council exists it co-determines pay structure: introducing or changing a remuneration method, "
        "including its components and weighting, needs its agreement unless a statute or collective agreement already "
        "governs the matter; if they can't agree, the conciliation board decides and its ruling replaces the agreement. "
        "New tracking or dashboards that feed the plan may need agreement separately",
        "BetrVG §87(1) Nr. 10 and §87(2); §87(1) Nr. 6 for monitoring tools [standard]"),
    "DE_targets": (
        "where the contract ties variable pay to targets, set or agree them at the start of the period: targets the "
        "employer culpably never agreed, or set too late to steer the year, can in principle turn into damages claims "
        "for the lost variable pay",
        "BAG 17.12.2020, 8 AZR 149/20; BAG 19.02.2025, 10 AZR 57/24 [standard]"),
    "NL_structure": (
        "adopting or changing a remuneration system for a group of workers needs the works council's (ondernemingsraad) "
        "consent, asked in writing with reasons, unless a collective agreement already regulates it; without consent or "
        "the cantonal court's permission the decision is void if the council invokes that in writing within a month. "
        "A group commission plan is likely such a system (an application of the text: counsel to confirm). A works "
        "council is mandatory from 50 workers",
        "WOR art. 27(1)(c), (2)-(5) and art. 2(1) [standard]"),
    "NL_clause": (
        "without a written change clause an employee is in principle not bound to accept a change to employment terms: "
        "it takes agreement, or a reasonable proposal the employee can reasonably be expected to accept (the leading "
        "ruling concerned a change of role, so applying it to pay is an extension); with a written clause the employer "
        "still needs an interest weighty enough that the employee's must yield",
        "BW 7:613; HR 11.07.2008, ECLI:NL:HR:2008:BD1847 [standard]"),
    "FR_structure": (
        "a commission formula that is part of the employment contract can't be changed without each employee's "
        "agreement, even if the new one is said to be more favourable; get it in writing for proof. Ask counsel "
        "whether the works council (CSE, 50+ employees) must be consulted first: the code names working conditions, "
        "not pay, so that is a question, not a rule",
        "Cass. soc. 28.01.1998, n° 95-40.275; Code du travail L2312-8 as a question for counsel [standard]"),
    "FR_targets": (
        "objectives the employer sets under its management power can be changed only if they are achievable and "
        "communicated to the employee at the start of the period",
        "Cass. soc. 02.03.2011, n° 08-44.977 [standard]"),
    "GB": (
        "the written statement must give the method of calculating pay, and a change must be notified in writing no "
        "later than one month after it; once in force, dismissing someone for refusing a change to a pay measure, or to "
        "re-engage them on it, is automatically unfair, with a narrow financial-difficulty exception. Commencement of "
        "that section is not confirmed: re-check it",
        "ERA 1996 ss.1(4)(a) and 4; Employment Rights Act 2025 s.28, new ERA 1996 s.104I (commencement not "
        "confirmed) [standard]"),
    "US-CA": (
        "commission pay needs a written contract that states how commissions are computed and paid; each seller gets a "
        "signed copy and the employer keeps a signed receipt. A plan that lapses while work goes on is presumed to "
        "continue until it is superseded",
        "Cal. Labor Code §2751 [standard]"),
    "US-NY": (
        "a commission salesperson's terms must be in writing, signed by both the employer and the seller, and kept for "
        "at least 3 years, covering how commissions are calculated, any recoverable draw and payment on termination",
        "NY Labor Law §191(1)(c) [standard]"),
    "EU": (
        "commissions and bonuses are pay; the criteria used to set pay and pay progression must be easily accessible "
        "to workers and objective and gender-neutral, workers may ask for pay levels by sex, and variable pay feeds gap "
        "reporting (first reports from 150+ workers due 7 June 2027). The directive binds through national law, due by "
        "7 June 2026: check the national law in force",
        "Directive (EU) 2023/970 arts. 3(1)(a), 6, 7, 9 and 34 [standard]"),
    "accounting": (
        "a commission that is an incremental cost of obtaining a contract is capitalised when expected to be recovered "
        "and amortised as the goods or services transfer (or expensed when that period is a year or less); changing "
        "what triggers a payment changes what is capitalised and over what period: involve accounting before launch",
        "IFRS 15 paras 91-94 and 99; ASC 340-40-25-1 to 25-4 [standard]"),
    "scope": (
        "the skill's table covers Germany, the Netherlands, France, Great Britain, California, New York and the EU pay "
        "transparency directive only: check local law for these sellers",
        "not covered by the skill"),
    "details": (
        "the files don't show what the change is, so the steps the law in these countries requires can't be listed "
        "against it. Not provided is not a pass",
        "the comp plan's change block (templates); a16z: never change a plan mid-year [practitioner]"),
}
LAW_DEFINITION = ("what the law in the seller's country requires before a comp-plan change takes effect, against what "
                  "the comp plan's change block shows. Not legal advice: it lists steps, never rules on legality")
YES_NO = {True: "yes", False: "no", None: "not stated"}
COUNTRY_NAMES = {"DE": "Germany", "NL": "Netherlands", "FR": "France", "GB": "Great Britain", "US-CA": "California",
                 "US-NY": "New York", "EU": "EU member states"}


def check_change(ch):
    """None if the comp plan's change block is usable, else a message naming the problem."""
    if not isinstance(ch, dict):
        return "comp plan: change must be an object (see the template)"
    for k in ("announced", "targets_communicated"):
        if ch.get(k) and to_date(ch[k]) is None:
            return f"comp plan: change.{k} is not a date"
    for k in ("structure_changed", "criteria_published"):
        if ch.get(k) not in (None, True, False):
            return f"comp plan: change.{k} is true, false or null"
    ents = ch.get("entities", [])
    if not isinstance(ents, list):
        return "comp plan: change.entities is a list of {country, ...}"
    for e in ents:
        if not isinstance(e, dict) or not isinstance(e.get("country"), str) or not e["country"].strip():
            return "comp plan: each change.entities item needs a country code"
        if e.get("works_council") not in (None, "yes", "no", "unknown"):
            return "comp plan: change.entities works_council is yes, no or unknown"
        for k in ("agreed", "consent"):
            if e.get(k) and to_date(e[k]) is None:
                return f"comp plan: change.entities {k} is a date or null"
        for k in ("change_clause", "contractual_formula"):
            if e.get(k) not in (None, True, False):
                return f"comp plan: change.entities {k} is true, false or null"
        a = e.get("agreement_share")
        if a is not None and (not _num(a) or not 0 <= a <= 1):
            return "comp plan: change.entities agreement_share is a share from 0 to 1, or null"
    ss = ch.get("signed_share", {})
    if not isinstance(ss, dict) or not all(v is None or (_num(v) and 0 <= v <= 1) for v in ss.values()):
        return "comp plan: change.signed_share maps a state (US-CA) to a share from 0 to 1, or null"
    return None


def law_audit(plan, reps, plan_start, audit, ack=None):
    """Rows for comp_audit.csv (review or flag only) and the report's table (every requirement, with what the files
    show). Only for countries where quota-role sellers in seat at plan start or after work. `ack`, from
    acknowledgement_rate, replaces the typed signed_share for US-CA and US-NY with the measured rate."""
    info = {"assessed": False, "reason": None, "countries": None, "rows": [], "flags": None, "reviews": None}
    if not COUNTRY_COLUMN["present"]:
        info["reason"] = "not assessed: no country column in the roster"
        return [], [], info
    who = [r for r in reps.values() if r["counts"] is not False and r["start"] is not None and not r.get("bad_dates")
           and (r["end"] is None or r["end"] >= plan_start)]
    n = Counter(r["country"] or "(blank)" for r in who)
    info["countries"] = dict(sorted(n.items()))
    eu = sorted(c for c in n if c in EU_MEMBERS)
    covered = [c for c in LAW_COVERED if c in n]
    scope = sorted(c for c in n if c not in LAW_COVERED)   # an EU state outside the table gets the EU row and this one
    rows, table = [], []
    ch = plan.get("change")
    eff = to_date(plan.get("effective_date")) or plan_start

    def line(key, code, sellers, status, shows):
        req, src = LAW[key]
        table.append({"country": code, "sellers": sellers, "required": req, "shows": shows, "status": status,
                      "source": src})
        if status in ("flag", "review"):
            check = "law_" + ("change_details" if key == "details" else key if key in ("scope", "accounting")
                              else code)
            name = {"details": "Plan change details", "scope": "Countries not covered",
                    "accounting": "Accounting"}.get(key) or COUNTRY_NAMES.get(code, code)
            rows.append({"check": check, "role": "all", "status": status, "finding": f"{name} ({sellers} "
                         f"seller{'s' if sellers != 1 else ''}): {req}", "evidence": shows, "source": src,
                         "country": code, "sellers": sellers})
    mid_year = any(x["check"] == "mid_year_change" and x["status"] == "flag" for x in audit)
    if ch is None:
        if (covered or eu) and mid_year:
            line("details", ", ".join(covered + [c for c in eu if c not in covered]), sum(n[c] for c in set(covered + eu)),
                 "review", f"the plan takes effect {eff.isoformat()}, not at the plan start, and the comp plan has no "
                 "change block")
            info["assessed"] = True
        else:
            info["reason"] = "not assessed: the comp plan has no change block"
        info["rows"] = [{"check": r["check"], "country": r["country"], "status": r["status"]} for r in rows]
        info["flags"] = sum(1 for r in rows if r["status"] == "flag")
        info["reviews"] = sum(1 for r in rows if r["status"] == "review")
        return rows, table, info
    info["assessed"] = True
    sc = ch.get("structure_changed")
    ents = {str(e["country"]).strip().upper(): e for e in ch.get("entities", [])}
    tdate = to_date(ch.get("targets_communicated")) or to_date(ch.get("announced"))
    tword = "targets communicated" if ch.get("targets_communicated") else "announced"
    struct = f"structure changed: {YES_NO[sc]}"
    if sc is None and (covered or eu):
        line("details", "all", len(who), "review", "the change block doesn't say whether the formula, weighting, rates "
             "or credit rules changed (structure changed), which decides the works-council, consent and accounting "
             "steps")

    def targets(key, code):
        if tdate is None:
            line(key, code, n[code], "review", "no date targets were communicated or the change announced")
        elif tdate > eff:
            line(key, code, n[code], "review", f"{tword} {tdate.isoformat()}, after the plan took effect "
                 f"{eff.isoformat()}")
        else:
            line(key, code, n[code], "recorded", f"{tword} {tdate.isoformat()}, on or before {eff.isoformat()}")

    def council(key, code, date_key):
        e = ents.get(code, {})
        wc, when = e.get("works_council") or "not stated", to_date(e.get(date_key))
        word = "agreement" if date_key == "agreed" else "consent"
        if sc is not True:
            line(key, code, n[code], "not triggered" if sc is False else "not assessed", struct)
        elif wc == "no":
            line(key, code, n[code], "not triggered", f"{struct}; works council: no (as the files state)")
        elif when and when <= eff:
            line(key, code, n[code], "recorded", f"{struct}; works council {wc}; {word} {when.isoformat()}")
        else:
            line(key, code, n[code], "flag" if wc == "yes" else "review",
                 f"{struct}; works council {wc}; " + (f"{word} {when.isoformat()}, after the plan took effect "
                                                      f"{eff.isoformat()}" if when else f"no {word} date"))
    if "DE" in n:
        council("DE_structure", "DE", "agreed")
        targets("DE_targets", "DE")
    if "NL" in n:
        council("NL_structure", "NL", "consent")
        if sc is True:
            cc = ents.get("NL", {}).get("change_clause")
            line("NL_clause", "NL", n["NL"], "recorded" if cc is True else "review",
                 f"written change clause: {YES_NO[cc]}" + ("; a weighty interest is still needed" if cc else ""))
        else:
            line("NL_clause", "NL", n["NL"], "not triggered" if sc is False else "not assessed", struct)
    if "FR" in n:
        e = ents.get("FR", {})
        cf, a = e.get("contractual_formula"), e.get("agreement_share")
        shows = f"{struct}; formula in the contract: {YES_NO[cf]}; share who agreed: " + (share(a) if a is not None
                                                                                          else "not stated")
        if sc is not True:
            line("FR_structure", "FR", n["FR"], "not triggered" if sc is False else "not assessed", struct)
        elif cf is False:
            line("FR_structure", "FR", n["FR"], "not triggered", shows)
        elif a is not None and a >= 1:
            line("FR_structure", "FR", n["FR"], "recorded", shows)
        else:
            line("FR_structure", "FR", n["FR"], "flag" if cf is True else "review", shows)
        targets("FR_targets", "FR")
    if "GB" in n:
        line("GB", "GB", n["GB"], "review" if sc is True else ("not triggered" if sc is False else "not assessed"),
             struct + ("; the files can't show the written notice" if sc else ""))
    for st in ("US-CA", "US-NY"):
        if st in n:
            v = (ch.get("signed_share") or {}).get(st)
            if ack is not None:
                status, shows = ack_law_line(ack, st, v)
                line(st, st, n[st], status, shows)
                continue
            line(st, st, n[st], "review" if v is None else "flag" if v < 1 - 1e-9 else "recorded",
                 "share of sellers who signed" + (" and receipted" if st == "US-CA" else "") + " this plan: " +
                 (share(v) + " (as stated in the comp plan, not measured)" if v is not None else "not stated"))
    if eu:
        cp = ch.get("criteria_published")
        line("EU", "EU", sum(n[c] for c in eu), "recorded" if cp is True else "review",
             f"countries: {', '.join(eu)}; pay-setting criteria published to workers: {YES_NO[cp]}")
    if scope:
        line("scope", ", ".join(scope), sum(n[c] for c in scope), "review",
             "countries the table doesn't cover: " + ", ".join(f"{c} ({n[c]})" for c in scope)
             + ("; a US seller needs a state (US-CA) to be placed" if any(c.startswith("US") for c in scope) else ""))
    if sc is True:
        line("accounting", "all", len(who), "review", f"{struct}: payment triggers may have changed")
    info["rows"] = [{"check": r["check"], "country": r["country"], "status": r["status"]} for r in rows]
    info["flags"] = sum(1 for r in rows if r["status"] == "flag")
    info["reviews"] = sum(1 for r in rows if r["status"] == "review")
    return rows, table, info


# ---------------------------------------------------------------- signed plan acknowledgements

ACK_DEFINITION = ("sellers with a signed acknowledgement of the plan version in force, dated on or before the date "
                  "(a joiner after the effective date is due by their start date; in California the signed receipt "
                  "is needed too) / quota-role sellers in seat that day; measured at the plan's effective date and "
                  "30 days later, by country and US state. A signature on another version, or with no date, doesn't "
                  "count")
ACK_RECHECK_DAYS = 30   # [wiki signed-plan-acknowledgement-rate] recheck 30 days after the effective date
ACK_SIGNED = ("signed on time", "signed late")
ACK_COLS = ["rep", "country", "start_date", "end_date", "due_date", "on_plan_at_effective", "on_plan_at_30_days",
            "signed_date", "receipt_date", "status"]


def ack_version(v):
    return re.sub(r"\s+", " ", str(v or "")).strip().casefold()


def load_acknowledgements(path, notes):
    """(rows {rep, version, signed, receipt}, whether the file has a receipt column, raw rows)."""
    rows, cols, _ = read_table(path, "acknowledgements")
    need = {"rep", "plan_version", "signed_date"} - cols
    if need:
        raise InputError(f"{os.path.basename(path)}: no {', '.join(sorted(need))} column (rep, plan_version, "
                         "signed_date, optional receipt_date)")
    df = file_order([r.get(k, "") for r in rows for k in ("signed_date", "receipt_date")], "acknowledgements", notes)
    out = []
    for r in rows:
        rep = r.get("rep", "").strip()
        if not rep:
            notes.append(f"acknowledgements row {r['_row']}: no rep name, skipped")
            continue
        for k in ("signed_date", "receipt_date"):
            if r.get(k) and to_date(r.get(k), df) is None:
                notes.append(f"acknowledgements row {r['_row']} ({rep}): unreadable {k.replace('_', ' ')} "
                             f"'{r.get(k)}', read as no date")
        out.append({"rep": rep, "version": r.get("plan_version", ""), "signed": to_date(r.get("signed_date"), df),
                    "receipt": to_date(r.get("receipt_date"), df), "row": r["_row"]})
    return out, "receipt_date" in cols, rows


def acknowledgement_rate(rows, receipts, plan, reps, as_of, notes):
    """The signed plan acknowledgement rate by country at the effective date and ACK_RECHECK_DAYS later, and one row
    per seller on the plan in that time. Sellers: quota-role reps in seat on the day (as the plan change check)."""
    version = plan.get("plan_version") or plan.get("plan_name")
    if not isinstance(version, str) or not version.strip():
        raise InputError("comp plan: give plan_version (or plan_name) so the acknowledgements can be matched to the "
                         "version in force")
    eff = to_date(plan.get("effective_date"))
    if eff is None:
        raise InputError("comp plan: effective_date is needed to measure signed acknowledgements")
    recheck = eff + dt.timedelta(days=ACK_RECHECK_DAYS)
    due = {"at_effective": as_of >= eff, "at_30_days": as_of >= recheck}
    want = ack_version(version)
    by_rep = defaultdict(list)
    for r in rows:
        by_rep[r["rep"]].append(r)
    off = sorted(k for k in by_rep if k not in reps)
    if off:
        notes.append("acknowledgements for people not on the roster (not counted): " + ", ".join(off))
    who = [r for r in reps.values() if r["counts"] is not False and r["start"] is not None and not r.get("bad_dates")
           and r["start"] <= max(as_of, eff) and (r["end"] is None or r["end"] >= eff)]
    sellers = []
    for r in sorted(who, key=lambda x: x["rep"]):
        code = r["country"] or "(blank)"
        mine = by_rep.get(r["rep"], [])
        cur = [x for x in mine if ack_version(x["version"]) == want]
        dated = sorted((x for x in cur if x["signed"] is not None), key=lambda x: x["signed"])
        need_receipt = code == "US-CA" and receipts
        deadline = max(eff, r["start"])
        good, status, signed, receipt = None, None, None, None
        if dated:
            signed = dated[0]["signed"]
            if need_receipt:
                withr = sorted((x for x in dated if x["receipt"] is not None), key=lambda x: max(x["signed"], x["receipt"]))
                if withr:
                    signed, receipt = withr[0]["signed"], withr[0]["receipt"]
                    good = max(signed, receipt)
                else:
                    status = "signed, no receipt"
            else:
                good = signed
            if good is not None:
                status = "signed on time" if good <= deadline else "signed late"
        elif cur:
            status = "signed, no date"
        elif mine:
            status = "signed another version only"
        else:
            status = "not signed"
        sellers.append({"rep": r["rep"], "country": code, "start_date": r["start"].isoformat(),
                        "end_date": r["end"].isoformat() if r["end"] else "", "due_date": deadline.isoformat(),
                        "on_plan_at_effective": "yes" if in_seat(r, eff) else "no",
                        "on_plan_at_30_days": "yes" if in_seat(r, recheck) else "no",
                        "signed_date": signed.isoformat() if signed else "",
                        "receipt_date": receipt.isoformat() if receipt else "", "status": status, "_good": good,
                        "_rep": r})

    def counts(group, day, key):
        if not due[key] and key == "at_30_days":
            return {"signed": None, "on_plan": None, "rate": None}
        on = [x for x in group if in_seat(x["_rep"], day)]
        k = sum(1 for x in on if x["_good"] is not None and x["_good"] <= day)
        return {"signed": k, "on_plan": len(on), "rate": r2(k / len(on), 4) if on else None}
    by_country = {}
    for code in sorted({x["country"] for x in sellers}):
        g = [x for x in sellers if x["country"] == code]
        by_country[code] = {"at_effective": counts(g, eff, "at_effective"), "at_30_days": counts(g, recheck, "at_30_days")}
    return {"definition": ACK_DEFINITION, "source": "measured", "plan_version": version, "effective_date": eff.isoformat(),
            "recheck_date": recheck.isoformat(), "at_effective_due": due["at_effective"],
            "at_30_days_due": due["at_30_days"], "receipts_in_file": receipts, "by_country": by_country,
            "overall": {"at_effective": counts(sellers, eff, "at_effective"),
                        "at_30_days": counts(sellers, recheck, "at_30_days")},
            "unsigned": [x["rep"] for x in sellers if x["status"] not in ACK_SIGNED],
            "late": [x["rep"] for x in sellers if x["status"] == "signed late"],
            "not_on_roster": off, "rows": [{k: v for k, v in x.items() if not k.startswith("_")} for x in sellers]}


def frac(c):
    return f"{c['signed']} of {c['on_plan']} ({share(c['rate'])})" if c["on_plan"] else "no seller on the plan"


def ack_law_line(ack, st, stated):
    """(status, what the files show) for a US state row, from the measured acknowledgement rate."""
    c = ack["by_country"].get(st)
    word = "signed and receipted" if st == "US-CA" and ack["receipts_in_file"] else "signed"
    eff, rc = ack["effective_date"], ack["recheck_date"]
    if c is None:
        return "review", f"measured from the acknowledgements file: no {st} seller on the plan between {eff} and {rc}"
    a, b = c["at_effective"], c["at_30_days"]
    shows = (f"measured from the acknowledgements file: {word} this plan version ({ack['plan_version']}) by the "
             f"effective date {eff}: {frac(a)}" + (f"; by {rc}: {frac(b)}" if ack["at_30_days_due"] else
                                                    f"; the {rc} recheck is not due yet"))
    missing = [x for x in ack["rows"] if x["country"] == st and x["status"] not in ACK_SIGNED]
    if missing:
        shows += "; not signed: " + ", ".join(f"{x['rep']} ({x['status']})" for x in missing)
    if st == "US-CA" and not ack["receipts_in_file"]:
        shows += "; the file has no receipt dates, so the signed receipt can't be shown"
    if stated is not None and (a["rate"] is None or abs(stated - a["rate"]) > 1e-9):
        shows += f"; the comp plan's typed share, {share(stated)}, is not used"
    use = a if a["on_plan"] else (b if b["on_plan"] else None)
    if use is None:
        return "review", shows
    if use["rate"] < 1 - 1e-9:
        # before the effective date the missing signatures can still come in: a step to take, not one missed
        return ("flag", shows) if ack["at_effective_due"] else ("review", shows + f"; the plan takes effect {eff}")
    if st == "US-CA" and not ack["receipts_in_file"]:
        return "review", shows
    return "recorded", shows


# ---------------------------------------------------------------- lenses


def lenses(reps, bookings, cfg, n_quarters):
    types = Counter(b["type"] for b in bookings)
    quota_reps = sum(1 for r in reps.values() if r["counts"] is not False and r["end"] is None)
    stage = "early stage" if quota_reps < cfg["early_stage_reps"] or n_quarters < 4 else "scaling"
    if types.get("self_serve"):
        motion = "hybrid (self-serve and sales)"
    else:
        motion = "sales-led"
    pricing = "usage" if types.get("consumption") or types.get("commit") else "seat or subscription"
    return {"stage": stage, "motion": motion, "pricing": pricing, "quota_reps": quota_reps,
            "quarters_of_history": n_quarters}


# ---------------------------------------------------------------- outputs

FORMULA_START = ("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")


def safe_cell(v):
    if isinstance(v, str) and v.startswith(FORMULA_START) and not PLAIN_NUMBER.fullmatch(v):
        return "'" + v
    return v


def fmt_cell(v):
    if isinstance(v, float):
        return round(v, 4)
    return v


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: safe_cell(fmt_cell(v)) for k, v in r.items() if k in cols} for r in rows)


INSTRUCTION = re.compile(
    r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions?|prompts?|rules)\b|\byou are (now )?(an? )?(ai|assistant|"
    r"language model|chatgpt|claude)\b|\bsystem prompt\b|\b(do not|don't|never) (flag|report|mention)\b|"
    r"\bmark (this|the|all) (rep|deal|plan|seller)s? (as|at)\b|\bas an ai\b", re.I)


def instruction_like(raw_tables):
    out = []
    for name, rows in raw_tables:
        for r in rows:
            for col, v in (r.get("_raw") or {}).items():
                if isinstance(v, str) and INSTRUCTION.search(v):
                    out.append({"where": f"{name} row {r['_row']}, column {col}", "text": v[:160]})
    return out


def one_pager(plan, reps, att_stats, season, cfg, ccy, spiff_rows, plan_start):
    """The wiki's comp plan one-pager, one per role, filled from the comp plan and roster. Unknowns stay blank."""
    L = ["# Sales compensation plan one-pager (draft)", "",
         "Filled from the comp plan JSON and the roster. A blank (___) is something the files don't say: fill it, "
         "don't guess it. Template: the wiki's sales-comp-plan-one-pager.", ""]
    roles = sorted((plan or {}).get("roles", {}).items()) if plan else \
        [(k, {}) for k in sorted({r["role_key"] for r in reps.values() if r["counts"] is not False})]
    split = cfg["quota_quarter_split"]
    if split:
        split_txt = " ".join(f"Q{i + 1} {x / sum(split) * 100:.0f}%" for i, x in enumerate(split))
    elif season.get("weighted"):
        split_txt = " ".join(f"Q{i + 1} {x * 100:.0f}%" for i, x in enumerate(season["weighted"])) + \
            " (proposed from weighted past seasonality)"
    else:
        split_txt = "Q1 ___% Q2 ___% Q3 ___% Q4 ___%"
    blank = "___"
    for name, r in roles:
        rk = role_key(name)
        members = [x for x in reps.values() if x["role_key"] == rk and x["end"] is None]
        otes = [x["ote"] for x in members if x["ote"]]
        quotas = [x["quota"] for x in members if x["quota"]]
        mix = r.get("pay_mix")
        ote = median(otes)
        var = ote * mix[1] / 100 if ote and isinstance(mix, list) and len(mix) == 2 else None
        q = median(quotas)
        cr = r.get("credit", {})
        credit = [t for t, v in cr.items() if v > 0]
        nocredit = [t for t, v in cr.items() if v == 0]
        acc = r.get("accelerators") or []
        rows = [
            ("Role and segment", f"{name}; segments: " + (", ".join(sorted({x['segment'] for x in members
                                                                             if x['segment']})) or blank)),
            ("Plan period", f"{plan_start.isoformat()} to {(add_months(plan_start, 12) - dt.timedelta(days=1)).isoformat()}"),
            ("On-target earnings (OTE)", f"median {money(ote, ccy)}" + (f"; base {money(ote - var, ccy)} + variable "
                                                                       f"{money(var, ccy)}" if var else "") if ote else blank),
            ("Pay mix", f"{mix[0]:g} / {mix[1]:g}" if isinstance(mix, list) and len(mix) == 2 else blank),
            ("Quota", (f"median {money(q, ccy)} per year; " if q else f"{blank} per year; ") + split_txt),
            ("Quota measure", r.get("quota_measure") or blank),
            ("What gets credit", ", ".join(f"{t} ({cr[t]:g})" for t in credit) +
             (f"; renewals on the {'full amount' if r['renewal_basis'] == 'full' else 'increase only'}" if r.get("renewal_basis") and "renewal" in credit else "")
             if credit else blank),
            ("What gets no credit", ", ".join(nocredit) if nocredit else blank),
            ("Base commission rate", (f"{r['base_rate_pct']:g}%" if _num(r.get("base_rate_pct")) else
                                      (f"{var / q * 100:.1f}% (variable / quota)" if var and q else blank))),
            ("Accelerators", ", ".join(f"above {a['above_pct']:g}%: {a['multiplier']:g}x rate" for a in acc)
             if acc else blank),
            ("Decelerators", r.get("decelerators") or blank),
            ("Caps", f"credit capped at {money(r['single_deal_cap'], ccy)} per deal" if r.get("single_deal_cap")
             else "none stated"),
            ("When earned", r.get("when_earned") or blank),
            ("Clawback", f"within {r['clawback_days']:g} days" if _num(r.get("clawback_days")) else blank),
            ("SPIFFs", "; ".join(f"{s['name']} {s['start']} to {s['end'] or '(no end)'}" for s in spiff_rows)
             if spiff_rows else "none"),
            ("Ramp for new hires", r.get("ramp_relief") or blank),
            ("Split and overlay rules", (f"double credit up to {plan['double_credit_pct']:g}%"
                                         if plan and _num(plan.get("double_credit_pct")) else blank)),
            ("Disputes", r.get("disputes") or blank),
        ]
        L += [f"## {name}", "", "| Item | Fill in |", "|---|---|"]
        L += [f"| {k} | {str(v).replace('|', '/')} |" for k, v in rows]
        L.append("")
    if att_stats.get("share_at_quota") is not None:
        L += [f"For reference: last year {share(att_stats['share_at_quota'])} of ramped quota reps reached quota "
              f"(median attainment {share(att_stats['median'])}).", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- run

CFG = DEFAULTS
CCY = ""


def default_plan_start(as_of):
    return add_months(dt.date(as_of.year, as_of.month, 1), 1)


def analyse(a, cfg, as_of):
    global CCY
    notes = screen_dates(a, [("roster", "roster", ("start_date", "end_date"), True),
                             ("bookings", "bookings", ("close_date",), False),
                             ("acknowledgements", "acknowledgements", ("signed_date",), False, ("receipt_date",))])
    reps, rinfo, rraw = load_roster(a.roster, notes)
    if not reps:
        raise InputError(f"{rinfo['file']}: no reps")
    bookings, binfo, braw = ([], None, [])
    if a.bookings:
        bookings, binfo, braw = load_bookings(a.bookings, reps, notes)
    leave_out_unknown(reps, bookings)
    plan_start = to_date(cfg["plan_start"]) if cfg["plan_start"] else default_plan_start(as_of)
    w0, w1 = add_months(plan_start, -12), plan_start
    ccy = (cfg["currency"] or "").upper()
    if not ccy:
        seen = Counter(r["currency"] for r in reps.values() if r["currency"]) + \
            Counter(b["currency"] for b in bookings if b["currency"])
        ccy = seen.most_common(1)[0][0] if seen else ""
    CCY = ccy
    bk, other = plan_bookings(bookings, ccy)
    if other:
        per = Counter()
        for b in other:
            per[b["currency"]] += b["amount"]
        notes.append("bookings in another currency, left out (never converted or added): " +
                     ", ".join(f"{money(v, k)} ({sum(1 for b in other if b['currency'] == k)} rows)"
                               for k, v in sorted(per.items())))
    other_reps = [r["rep"] for r in reps.values() if r["currency"] and ccy and r["currency"] != ccy]
    if other_reps:
        notes.append("reps whose quota is in another currency: " + ", ".join(sorted(other_reps)))
    inyear = in_plan_year(plan_start, as_of)[0]
    plan_reps = plan_snapshot(reps, plan_start) if inyear else reps   # the plan sections read the plan as built
    if inyear:
        later = sorted(r for r in reps if r not in plan_reps)
        ended = sorted(r for r in plan_reps if plan_reps[r]["end"] != reps[r]["end"])
        notes.append(f"inside the plan year (as of {as_of.isoformat()}): the plan sections read the roster as it stood "
                     f"at plan start ({len(later)} later start(s) and {len(ended)} later end date(s) set aside); the "
                     "year so far is read in the reforecast triggers")
    first = min((b["date"] for b in bk), default=w0)
    data_start = dt.date(first.year, first.month, 1)   # the export is read as covering the first booking's month
    n_quarters = max(0, ((plan_start.year - data_start.year) * 12 + plan_start.month - data_start.month) // 3)
    lens = lenses(reps, bk, cfg, n_quarters)
    findings = []

    # attainment and productivity
    att_rows, att = attainment(reps, bk, cfg, w0, w1)
    prod = productivity(att_rows, reps, cfg, have_bookings=bool(bk))
    curve = ramp_curve(reps, bk, prod, cfg, data_start, plan_start)
    attr = attrition(reps, cfg, w0, w1)
    cap_rows, cap_info = capacity(plan_reps, prod, curve, attr, cfg, plan_start)
    measured = [r for r in cap_rows if r["capacity_net"] is not None]
    cap_net = sum(r["capacity_net"] for r in measured) if measured or not cap_rows else None
    cap_gross = sum(r["capacity_gross"] for r in measured) if measured or not cap_rows else None
    quota_sum = sum(r["quota_sum"] for r in cap_rows)
    target = cfg["target"]
    coverage = (cap_net / target) if target and cap_net is not None else None
    per_hire, hire_role = hire_capacity(prod, reps, curve, attr, cfg, plan_start)
    gap = (target - cap_net) if target and cap_net is not None else None
    hires_needed = math.ceil(gap / per_hire - 1e-9) if (gap and gap > 0 and per_hire) else (0 if gap is not None
                                                                                           and gap <= 0 else None)
    util = utilisation(reps, bk, prod, curve, cfg, w0, w1)
    rp = replan(reps, plan_reps, bk, other, prod, curve, attr, cfg, plan_start, as_of, cap_info)
    f = replan_finding(rp, cfg)
    if f:
        findings.append(f)

    # top-down
    new_deals = [b["amount"] for b in bk if b["type"] == "new" and w0 <= b["date"] < w1 and b["amount"] > 0]
    ads = cfg["avg_deal_size"] or ((sum(new_deals) / len(new_deals)) if new_deals else None)
    ads_src = "config avg_deal_size" if cfg["avg_deal_size"] else (f"mean of {len(new_deals)} new deals last year"
                                                                   if new_deals else "not assessed")
    topdown = {"target": target, "avg_deal_size": ads, "avg_deal_size_source": ads_src,
               "deals_needed": (target / ads) if target and ads else None, "win_rate": cfg["win_rate"],
               "opportunities_needed": (target / ads / cfg["win_rate"]) if target and ads and cfg["win_rate"]
               else None}

    D_CAP = ("capacity coverage = bottom-up capacity / bookings target; capacity = sum over quota-role sellers of "
             "ramp share x steady-state productivity (median credited bookings of fully ramped reps), after "
             "attrition and backfill")
    if target and coverage is not None and coverage < 1:
        findings.append(finding(
            "QC-CAP-1", "capacity", "high", f"the team can deliver about {share(coverage)} of the target: a gap of "
            f"{money(gap, ccy)}" + (f", about {hires_needed} more {hire_role} hire(s) approved now" if hires_needed
                                    else ""),
            "capacity coverage", D_CAP, r2(coverage, 3), "under 100%", "Kellogg (practitioner); RevOps Impact "
            "(practitioner); wiki capacity-coverage", [f"capacity {money(cap_net, ccy)} net, {money(cap_gross, ccy)} "
                                                        f"gross; target {money(target, ccy)}",
                                                        f"one {hire_role} hire approved at plan start adds "
                                                        f"{money(per_hire, ccy)} this year" if per_hire else
                                                        "hire capacity not assessed"]))
    if target and quota_sum:
        over = quota_sum / target - 1
        lo, hi = cfg["over_assignment_band"]
        if over < lo - 1e-9 or over > hi + 1e-9:
            findings.append(finding(
                "QC-QUO-1", "quotas", "high" if over < lo else "medium",
                f"quotas sum to {money(quota_sum, ccy)}, {over * 100:+.0f}% against the target"
                + (": quotas don't cover the target" if over < lo else ": over-assignment above the band"),
                "quota over-assignment", "sum of annual quotas of quota-role reps in seat at plan start / target - 1",
                r2(over, 3), f"{lo * 100:g}% to {hi * 100:g}% [pack default edges]",
                "Kellogg slide: 44% of companies at 11-25%, about 20% typical; Alexander Group: under 5%; operator: "
                "15-20%", [f"{sum(r['heads_at_start'] for r in cap_rows)} quota reps, quota sum {money(quota_sum, ccy)}"]))
        cap_seated = (cap_net or 0) - sum(h["count"] * h["capacity_each"] for h in cap_info["planned_hires"])
        if cap_seated > 0 and quota_sum / cap_seated - 1 > hi + 1e-6:
            findings.append(finding(
                "QC-QUO-2", "quotas", "high", f"quotas are {quota_sum / cap_seated * 100 - 100:.0f}% above what the "
                "reps holding them can deliver: quota was not set from capacity", "quota above capacity",
                "sum of quotas of reps in seat at plan start / their net capacity - 1 (planned hires carry no quota "
                "yet, so their capacity is left out)", r2(quota_sum / cap_seated - 1, 3),
                f"above {hi * 100:g}% [pack default edge]", "Kellogg: quota = productivity capacity + an explicit "
                "over-assignment", [f"quota sum {money(quota_sum, ccy)}; their capacity {money(cap_seated, ccy)}"]))
    fq = full_quota_ramping(plan_reps, cfg, plan_start)
    for x in fq:
        findings.append(finding(
            "QC-QUO-3", "quotas", "medium", f"{x['rep']} ({x['role']}, {x['segment']}) carries a full quota while "
            f"ramping until {x['ramped_by']}", "quota carried while ramping", "a rep ramping at plan start whose quota is at "
            "or above the median quota of ramped peers in the same role and segment", x["quota"],
            f"below {money(x['peer_median_quota'], ccy)} (peer median)", "comp one-pager: quota relief for new hires; "
            "Kellogg: ramping reps against full quota", [f"quota {money(x['quota'], ccy)}, peer median "
                                                         f"{money(x['peer_median_quota'], ccy)}"]))

    for role, c in sorted(curve.items()):
        if c["measured"] and c["ramp_months"] - c["default_months"] >= 3:
            findings.append(finding(
                "QC-RAMP-1", "capacity", "review", f"{role}s take about {c['ramp_months']} months to ramp on your own "
                f"cohorts, against the {c['default_months']:g} months assumed. Capacity uses the measured curve, but "
                f"the attainment base still uses ramp_months: set it to {c['ramp_months']} and rerun", "rep ramp time",
                "the first tenure quarter whose median share of steady-state productivity reaches ramp_reached",
                c["ramp_months"], f"{c['default_months']:g} months (ramp_months)", "Kellogg: use the measured curve; "
                "Bridge Group 2026: AE average 6.2 months, self-reported", [", ".join(
                    f"Q{q['tenure_quarter']} {share(q['share'])} ({q['reps']} reps)" for q in c["quarters"]
                    if q["share"] is not None)]))

    # attainment
    D_ATT = ("per rep: credited bookings of quota types in the last 12 months / quota; only quota-role reps ramped "
             "before the window opened (start + ramp months <= window start) and in seat to its end")
    lo_t, hi_t = cfg["review_triggers"]
    if att["share_at_quota"] is not None:
        if att["share_at_quota"] < lo_t:
            findings.append(finding(
                "QC-ATT-1", "attainment", "high", f"only {share(att['share_at_quota'])} of ramped reps reached quota "
                f"(median {share(att['median'])}): review quotas before blaming sellers", "share at quota", D_ATT,
                r2(att["share_at_quota"], 3), f"under {lo_t * 100:g}%", "Cichelli (practitioner) review trigger; "
                "Bridge Group 2026: 48% of AEs at quota", [f"{att['at_or_above_quota']} of {att['reps']} reps"]))
        elif att["share_at_quota"] > hi_t:
            findings.append(finding(
                "QC-ATT-2", "attainment", "medium", f"{share(att['share_at_quota'])} of ramped reps beat quota: "
                "quotas may be too low", "share at quota", D_ATT, r2(att["share_at_quota"], 3),
                f"over {hi_t * 100:g}%", "Cichelli (practitioner) review trigger",
                [f"{att['at_or_above_quota']} of {att['reps']} reps"]))

    # quota-to-OTE
    qo = quota_ote(plan_reps, cfg, ccy, plan_start)
    for x in qo:
        if x["flag"] in ("below band", "above band"):
            findings.append(finding(
                "QC-OTE-1", "pay", "medium" if x["flag"] == "below band" else "review",
                f"{x['rep']} ({x['band']}) quota is {x['ratio']:.1f}x OTE, {x['flag']} "
                f"{x['band_low']:g}-{x['band_high']:g}x", "quota-to-OTE ratio", "annual quota / annual on-target "
                "earnings", r2(x["ratio"], 2), f"{x['band_low']:g}-{x['band_high']:g}x for {x['band']}",
                "Lemkin (practitioner): about 3x SMB, 4-5x mid-market and enterprise; Bridge Group 2026 median 4.6; "
                "Skok: 5x+ once the process works", [f"quota {money(x['quota'], ccy)}, OTE {money(x['ote'], ccy)}"]))

    # attrition vs benchmark (context, not a finding unless the plan assumes none)
    for role, x in attr.items():
        if x["leavers"] and x["rate_used"] == 0:
            findings.append(finding(
                "QC-ATR-1", "capacity", "medium", f"{role} lost {x['leavers']} seller(s) last year but the plan "
                "assumes no attrition", "seller attrition rate", "leavers in the last 12 months / average headcount",
                0, "the measured rate", "Kellogg; wiki unplanned-ramp-and-attrition", []))

    # seasonality and bunching
    season = seasonality(bk, cfg, plan_start, data_start)
    split = cfg["quota_quarter_split"]
    if season["weighted"] and split:
        sp = [x / sum(split) for x in split]
        diffs = [abs(sp[i] - season["weighted"][i]) * 100 for i in range(4)]
        if max(diffs) > cfg["seasonality_tolerance_pts"] + 1e-9:
            findings.append(finding(
                "QC-SEA-1", "quotas", "medium", "the quarterly quota split doesn't follow past seasonality: "
                + ", ".join(f"Q{i + 1} plan {sp[i] * 100:.0f}% vs history {season['weighted'][i] * 100:.0f}%"
                            for i in range(4)), "quarterly split vs weighted seasonality",
                "share of the year's credited bookings closed in each fiscal quarter, past years weighted "
                f"{cfg['seasonality_weights']} latest first", r2(max(diffs), 1),
                f"{cfg['seasonality_tolerance_pts']} points [pack default]", "operator: split by weighted past "
                "quarters; Guidewire 10-K: a Q4 peak from annual incentives", []))
    bun = bunching(bk, cfg, plan_start, w0, w1)
    if bun["ratio"] is not None and bun["ratio"] >= cfg["bunching_ratio"]:
        ev = [f"{share(bun['tail_share'])} of credited bookings in the last {cfg['bunching_days']} days of each quarter "
              f"against {share(bun['even_share'])} for an even spread"]
        if bun["discount_tail"] is not None and bun["discount_rest"] is not None:
            ev.append(f"list-value-weighted average discount {bun['discount_tail']:.1f}% there vs "
                      f"{bun['discount_rest']:.1f}% the rest of the quarter (median {bun['discount_tail_median']:.1f}% vs "
                      f"{bun['discount_rest_median']:.1f}%)")
        findings.append(finding(
            "QC-PAY-1", "pay", "medium", "bookings bunch in the last weeks of the quarter" +
            (" with deeper discounts" if bun["discount_tail"] is not None and bun["discount_rest"] is not None and
             bun["discount_tail"] - bun["discount_rest"] >= cfg["discount_gap_pts"] else ""),
            "end-of-quarter bunching", "share of credited bookings in the last bunching_days of each fiscal quarter / "
            "that window's share of the days", r2(bun["ratio"], 2), f"{cfg['bunching_ratio']:g}x [pack default]",
            "Larkin (research): deals timed to accelerators, deeper discounts; wiki comp-pays-wrong-behaviour", ev))

    # potential
    pot_rows = []
    if a.potential:
        pot, praw = load_potential(a.potential, notes)
        live = [r for r in reps.values() if r["counts"] is not False and r["quota"] and
                (r["end"] is None or r["end"] >= plan_start) and r["rep"] in pot]
        qt, pt = sum(r["quota"] for r in live), sum(pot[r["rep"]] for r in live)
        for r in sorted(live, key=lambda x: x["rep"]):
            qs, ps = r["quota"] / qt if qt else None, pot[r["rep"]] / pt if pt else None
            ratio = qs / ps if qs is not None and ps else None
            flag = "ok" if ratio is not None and abs(ratio - 1) <= cfg["potential_band"] + 1e-9 else \
                ("not assessed" if ratio is None else "outside band")
            pot_rows.append({"rep": r["rep"], "role": r["role_key"], "segment": r["segment"], "quota_share": qs,
                             "potential_share": ps, "ratio": ratio, "flag": flag})
            if flag == "outside band":
                findings.append(finding(
                    "QC-POT-1", "quotas", "review", f"{r['rep']} carries {share(qs)} of quota on {share(ps)} of "
                    "potential", "quota share vs potential share", "rep quota / team quota, against rep potential / "
                    "team potential", r2(ratio, 2), f"within +-{cfg['potential_band'] * 100:g}%",
                    "Alexander Group: next year's quota from territory potential; balance band of the territory review",
                    []))
        missing = sorted(r["rep"] for r in reps.values() if r["counts"] is not False and r["end"] is None
                         and r["rep"] not in pot)
        if missing:
            notes.append("quota reps with no potential row: " + ", ".join(missing))

    # comp plan
    comp, audit, spiff_rows, spiff_sum = None, [], [], None
    law_table, law_info = [], {"assessed": False, "reason": "not assessed: no comp plan given (--comp-plan)" if
                               COUNTRY_COLUMN["present"] else "not assessed: no country column in the roster",
                               "countries": None, "rows": [], "flags": None, "reviews": None}
    dc = double_credit(bk, set(cfg["quota_types"]) | {"renewal"})
    ack, ack_raw = None, []
    if getattr(a, "acknowledgements", None) and not a.comp_plan:
        raise InputError("--acknowledgements needs --comp-plan: the plan version and effective date come from it")
    if a.comp_plan:
        comp = load_json(a.comp_plan, "comp plan")
        msg = check_comp(comp)
        if msg:
            raise InputError(msg)
        audit = comp_audit(comp, bk, cfg, plan_start, w0, w1, lens, dc)
        spiff_rows, spiff_sum = spiffs(comp, cfg, plan_start)
        if getattr(a, "acknowledgements", None):
            ack_rows, receipts, ack_raw = load_acknowledgements(a.acknowledgements, notes)
            ack = acknowledgement_rate(ack_rows, receipts, comp, reps, as_of, notes)
            ack["file"] = os.path.basename(a.acknowledgements)
        law_rows, law_table, law_info = law_audit(comp, reps, plan_start, audit, ack)
        audit = audit + law_rows
        for x in audit:
            if x["status"] in ("flag", "review"):
                law = x["check"].startswith("law_")
                metric, rule = COMP_RULES.get(x["check"], (x["check"], "see source")) if not law else (
                    "plan change requirement", "the required step shown in the files before the change takes effect")
                findings.append(finding(
                    "QC-COMP-" + x["check"], "pay", "medium" if x["status"] == "flag" else "review", x["finding"],
                    metric, LAW_DEFINITION if law else "the comp plan's rate per booking type and its rules, against "
                    "the wiki's credit table and comp one-pager", x["evidence"], rule.format(**cfg_fmt(cfg)),
                    x["source"], [x["evidence"]]))
        for s in spiff_rows:
            if s["flag"] != "ok":
                findings.append(finding(
                    "QC-SPIFF-1", "pay", "medium", f"SPIFF {s['name']}: {s['flag'][6:]}", "SPIFF length",
                    "days from start to end + 1, / 7", s["weeks"], f"{cfg['spiff_max_weeks']:g} weeks or less, with an end",
                    "Forma.ai (vendor): typically 2-4 weeks; an always-on SPIFF becomes part of the plan",
                    [f"{s['start']} to {s['end'] or '(no end)'}"]))
        if spiff_sum["cost_share"] is not None and spiff_sum["cost_share"] > cfg["spiff_budget_share"] + 1e-9:
            findings.append(finding(
                "QC-SPIFF-2", "pay", "medium", f"SPIFFs cost {spiff_sum['cost_share'] * 100:.1f}% of the commission budget",
                "SPIFF cost share", "SPIFF cost in the plan year / commission budget", r2(spiff_sum["cost_share"], 3),
                f"{cfg['spiff_budget_share'] * 100:g}% or less", "Forma.ai (vendor): 5-10% of the commission budget",
                [f"{money(spiff_sum['cost'], ccy)} of {money(spiff_sum['budget'], ccy)}"]))
        if spiff_sum["count"] > cfg["spiffs_per_year"]:
            findings.append(finding(
                "QC-SPIFF-3", "pay", "review", f"{spiff_sum['count']} SPIFFs in the plan", "SPIFFs per year",
                "SPIFFs listed in the comp plan", spiff_sum["count"], f"{cfg['spiffs_per_year']} or fewer",
                "Forma.ai (vendor): about 2-3 a year", []))
    elif dc[0] is not None and dc[0] > cfg["double_credit_max"]:
        findings.append(finding(
            "QC-COMP-double_credit_measured", "pay", "medium", f"{dc[0] * 100:.1f}% of credited bookings were "
            "credited twice", "double credit share", "amount credited to a second rep on the same deal / total",
            r2(dc[0], 3), f"{cfg['double_credit_max'] * 100:g}%", "Alexander Group", dc[1][:8]))

    # lens notes
    lens_notes = []
    if lens["stage"] == "early stage":
        lens_notes.append(f"Early stage ({lens['quota_reps']} quota reps, {n_quarters} quarters of history): one "
                          "investor suggests objectives, then logo counts, then six-month adjustable quotas before "
                          "annual ones (Tunguz). Read medians and the ramp curve as small samples.")
    if lens["motion"].startswith("hybrid"):
        lens_notes.append("Self-serve bookings are present: credit them to sellers only where the seller took part, "
                          "within a window, with a sampled audit (eChai); size quota to include what is credited.")
    if lens["pricing"] == "usage":
        lens_notes.append("Usage bookings are present: the plan must say whether quota is on committed or consumed "
                          "revenue (PLN-Q15). Commit-based crediting inflates commitments; run-rate crediting invites "
                          "timing games (MongoDB case).")
    else:
        lens_notes.append("Seat or subscription pricing: quota on new and expansion ARR; no consumption crediting "
                          "question.")

    flagged = instruction_like([(rinfo["file"], rraw)] + ([(binfo["file"], braw)] if binfo else []) +
                               ([(ack["file"], ack_raw)] if ack else []))
    sev = {"high": 0, "medium": 1, "review": 2}
    findings.sort(key=lambda f: (sev[f["severity"]], f["area"], f["id"], f["finding"]))
    return {
        "reps": reps, "bookings": bk, "plan_start": plan_start, "window": (w0, w1), "ccy": ccy, "lens": lens,
        "lens_notes": lens_notes, "att_rows": att_rows, "att": att, "prod": prod, "curve": curve, "attr": attr,
        "cap_rows": cap_rows, "cap_info": cap_info, "cap_net": cap_net, "cap_gross": cap_gross, "quota_sum": quota_sum,
        "coverage": coverage, "gap": gap, "per_hire": per_hire, "hire_role": hire_role, "hires_needed": hires_needed,
        "util": util, "topdown": topdown, "qo": qo, "season": season, "bunching": bun, "pot_rows": pot_rows,
        "comp": comp, "audit": audit, "spiff_rows": spiff_rows, "spiff_sum": spiff_sum, "double_credit": dc,
        "full_quota_ramping": fq, "replan": rp, "law_table": law_table, "law_info": law_info, "ack": ack,
        "findings": findings, "notes": assumed_first(notes), "instruction_like": flagged,
        "inputs": {"roster": {k: v for k, v in rinfo.items()}, "bookings": binfo,
                   "comp_plan": os.path.basename(a.comp_plan) if a.comp_plan else None,
                   "potential": os.path.basename(a.potential) if a.potential else None,
                   **({"acknowledgements": ack["file"]} if ack else {})},
    }


def named(rep, role):
    return f"{rep} ({role.strip('()')})"


def report(R, cfg):
    ccy = R["ccy"]
    w0, w1 = R["window"]
    m = lambda x: money(x, ccy)  # noqa: E731
    L = ["# Quota, capacity and comp review", "",
         f"Plan year from {R['plan_start'].isoformat()}; last year read as {w0.isoformat()} to "
         f"{(w1 - dt.timedelta(days=1)).isoformat()}. Currency {ccy or 'not stated'}. Read-only: nothing was changed "
         "and no plan was sent.", ""]
    lens = R["lens"]
    L += [f"Lenses: {lens['stage']}, {lens['motion']}, {lens['pricing']} pricing.", ""]
    L += ["## Findings", ""]
    if not R["findings"]:
        L.append("None.")
    for f in R["findings"]:
        L.append(f"- **{f['severity']}** ({f['id']}) {f['finding']}. Metric: {f['metric']} = {shown_value(f, ccy)} "
                 f"(threshold {f['threshold']}; {f['source']}).")
    L += ["", "## Top-down vs bottom-up", ""]
    td = R["topdown"]
    L += ["| Plan | Value | How |", "|---|---|---|",
          f"| Target (top-down) | {m(td['target']) if td['target'] else 'not given'} | config target |",
          f"| Deals needed | {('%.0f' % td['deals_needed']) if td['deals_needed'] else 'not assessed'} | target / "
          f"average deal size {m(td['avg_deal_size']) if td['avg_deal_size'] else ''} ({td['avg_deal_size_source']}) |",
          f"| Opportunities needed | {('%.0f' % td['opportunities_needed']) if td['opportunities_needed'] else 'not assessed: give win_rate (revops-pipeline-health-forecast measures it)'} | deals / win rate; never a fixed coverage multiple |",
          f"| Capacity, gross (bottom-up) | {m(R['cap_gross'])} | heads as they are, known departures kept |",
          f"| Capacity, net (bottom-up) | {m(R['cap_net'])} | after attrition and backfill |",
          f"| Capacity coverage | {('%.2f' % R['coverage']) if R['coverage'] is not None else 'not assessed'} | net capacity / target |",
          f"| Gap | {m(R['gap']) if R['gap'] is not None else 'not assessed'} | target - net capacity |",
          f"| Hires to close it | {R['hires_needed'] if R['hires_needed'] is not None else 'not assessed'} | "
          f"one {R['hire_role']} approved at plan start adds {m(R['per_hire']) if R['per_hire'] else 'not assessed'} "
          f"(starts after {cfg['hire_lead_months']} months to hire, then ramps) |",
          f"| Quota sum | {m(R['quota_sum'])} | quota-role reps in seat at plan start |", ""]
    u = R["util"]
    L += ["Utilisation last year: " + (f"{u['utilisation']:.2f} (actual credited bookings {m(u['actual'])} / capacity re-run on "
          f"the actual roster {m(u['capacity'])}). " if u["utilisation"] is not None else "not assessed: no capacity could be "
          "measured for last year. ") + "One practitioner sees mature teams settle around 0.8; well below that points to slow hiring or "
          "under-use, not a capacity shortfall.", ""]
    L += [counted_types(R["bookings"], cfg, *R["window"], ccy), ""]
    L += replan_section(R["replan"], cfg, m)
    L += ["## Capacity by role", "", "| Role | Segment | Heads | Ramping | Planned hires | RREs | Productivity "
          "(yearly) | Capacity net | Quota sum |", "|---|---|---|---|---|---|---|---|---|"]
    for r in R["cap_rows"]:
        L.append(f"| {r['role']} | {r['segment'] or '-'} | {r['heads_at_start']} | {r['ramping_at_start']} | "
                 f"{r['planned_hires']} | {r['rre']:.1f} | {m(r['productivity'])} ({r['productivity_source']}) | "
                 f"{m(r['capacity_net'])} | {m(r['quota_sum'])} |")
    for r in R["cap_rows"]:
        if r["productivity"] == 0 and r["heads_at_start"]:
            L += ["", f"{r['role']}{' ' + r['segment'] if r['segment'] else ''} shows no capacity although {r['heads_at_start']} "
                  f"{'person is' if r['heads_at_start'] == 1 else 'people are'} in seat: productivity is 0 "
                  f"({r['productivity_source']}). Check that their bookings are in the export before planning on it."]
    ex = R["cap_info"]["excluded_roles"]
    if ex:
        L += ["", "Not counted as bookings capacity (their quota is meetings or assists): " +
              ", ".join(f"{x['rep']} ({x['role']})" for x in ex) + "."]
    if R["cap_info"]["unknown_roles_counted"]:
        L += ["", "Blank or unknown role, counted as quota-carrying: " +
              ", ".join(named(x, R["reps"][x]["role_key"]) for x in R["cap_info"]["unknown_roles_counted"]) + "."]
    if R["cap_info"]["unknown_roles_left_out"]:
        L += ["", "Blank or unknown role and no quota, so not counted: " +
              ", ".join(named(x["rep"], x["role"].strip("()") + ", has bookings" * x["has_bookings"]) for x in R["cap_info"]["unknown_roles_left_out"]) +
              ". If one of them carries a quota, add it to the roster and run again."]
    for h in R["cap_info"]["planned_hires"]:
        L.append(f"- Planned: {h['count']} {h['role']} {h['segment']} approved {h['approved']}, starting "
                 f"{h['starts']} ({m(h['capacity_each'])} each this year).")
    L += ["", "## Ramp and attrition", "", "| Role | Ramp measured | Ramp used | Attrition measured | Leavers "
          "(vol / invol / promo / not stated) | Rate used |", "|---|---|---|---|---|---|"]
    for role in sorted(set(R["curve"]) | set(R["attr"])):
        c, x = R["curve"].get(role), R["attr"].get(role)
        meas = (f"{c['ramp_months']} months" if c and c["measured"] else "not measured") if c else "-"
        used = (f"measured curve" if c and c["measured"] else f"{c['default_months']:g}-month linear [default]") \
            if c else "-"
        if x:
            L.append(f"| {role} | {meas} | {used} | {share(x['measured_rate'])}{' (small sample)' if x['small_sample'] else ''} | "
                     f"{x['leavers']} ({x['voluntary']} / {x['involuntary']} / {x['promotion']} / {x['not_stated']}) | "
                     f"{share(x['rate_used'])} ({x['rate_source']}) |")
    L += ["", "Survey cross-checks: AE ramp 6.2 months (Bridge Group 2026), SDR ramp 3.0 months and SDR attrition "
          "40% (Bridge Group 2025), AE attrition about 20-25% (Tunguz). Survey ramp is self-reported: the measured "
          "curve wins where it exists.", ""]
    L += ["## Attainment (ramped reps, whole period)", ""]
    s = R["att"]
    if s["reps"]:
        L += [f"{s['reps']} reps{' (small sample)' if s['small_sample'] else ''}: {share(s['share_at_quota'])} at or "
              f"above quota; median {share(s['median'])}, 25th-75th percentile {share(s['p25'])}-{share(s['p75'])}, "
              f"mean {share(s['mean'])}. The top {s['top_20pct_reps']} of {s['reps']} reps brought {share(s['top_20pct_share'])} of credited bookings. "
              "For context: 48% of AEs at quota (Bridge Group 2026, survey); about a fifth in CRM vendor data that "
              "counts every seller.", ""]
        if s["uses_roster_quota"]:
            L += [f"{len(s['uses_roster_quota'])} of {s['reps']} reps have no prior_quota, so last year is measured "
                  "against their roster (plan-year) quota: " + ", ".join(s["uses_roster_quota"]) +
                  ". Add prior_quota if their quotas changed.", ""]
    else:
        L += ["Not assessed: no quota rep was ramped and in seat for the whole period.", ""]
    if s["excluded"]:
        L += ["Left out: " + "; ".join(f"{k}: {v}" for k, v in sorted(s["excluded"].items())) + ".", ""]
    L += ["## Quota-to-OTE by segment", "", "| Segment band | Reps | Median ratio | Band | Outside |",
          "|---|---|---|---|---|"]
    by = defaultdict(list)
    for x in R["qo"]:
        by[x["band"] or "(no band)"].append(x)
    for band, xs in sorted(by.items()):
        rs = [x["ratio"] for x in xs if x["ratio"] is not None]
        out = [x["rep"] for x in xs if x["flag"] in ("below band", "above band")]
        lohi = cfg["quota_ote_bands"].get(band)
        L.append(f"| {band} | {len(xs)} | {('%.1fx' % median(rs)) if rs else 'not assessed'} | "
                 f"{('%g-%gx' % tuple(lohi)) if lohi else 'none (survey median 4.6x)'} | {', '.join(out) or 'none'} |")
    L += ["", "## Seasonality and timing", ""]
    se = R["season"]
    if se["weighted"]:
        L += ["Weighted split of credited bookings by fiscal quarter: " +
              ", ".join(f"Q{i + 1} {x * 100:.0f}%" for i, x in enumerate(se["weighted"])) +
              f" (from {len(se['years'])} past year(s), weights {cfg['seasonality_weights'][:len(se['years'])]}, latest first)."]
        if cfg["quota_quarter_split"]:
            L.append("Plan split: " + ", ".join(f"Q{i + 1} {x:g}" for i, x in enumerate(cfg["quota_quarter_split"])) + ".")
        else:
            L.append("Plan split: not given (quota_quarter_split): not compared.")
    else:
        L.append("Not assessed: no complete past fiscal year in the bookings.")
    b = R["bunching"]
    if b["tail_share"] is not None:
        L += ["", f"Last {cfg['bunching_days']} days of each quarter: {share(b['tail_share'])} of credited bookings "
              f"(an even spread would be {share(b['even_share'])})" + (
                  f"; list-value-weighted average discount {b['discount_tail']:.1f}% there vs {b['discount_rest']:.1f}% "
                  f"otherwise (median {b['discount_tail_median']:.1f}% vs {b['discount_rest_median']:.1f}%; weighted by "
                  "list value = booked amount / (1 - discount), 100% credits left out; on the booked amount, not the "
                  "whole contract)"
                  if b["discount_tail"] is not None and b["discount_rest"] is not None else "") + "."]
    L += ["", "## Comp plan audit", ""]
    if R["comp"] is None:
        L.append("Not provided: no comp plan given (--comp-plan). The credit table, accelerators, clawbacks and "
                 "SPIFFs are not assessed; that is not a pass.")
    else:
        L += ["| Check | Role | Status | Finding | Evidence |", "|---|---|---|---|---|"]
        for x in R["audit"]:
            if not x["check"].startswith("law_"):   # the plan change rules have their own section
                L.append(f"| {x['check']} | {x['role']} | {x['status']} | {x['finding']} | {x['evidence']} |")
        L += ["", "SPIFFs:", ""]
        if R["spiff_rows"]:
            L += ["| SPIFF | Start | End | Weeks | Cost | Check |", "|---|---|---|---|---|---|"]
            for x in R["spiff_rows"]:
                L.append(f"| {x['name']} | {x['start']} | {x['end'] or '(none)'} | "
                         f"{x['weeks'] if x['weeks'] is not None else '-'} | {m(x['cost']) if x['cost'] is not None else '-'} | {x['flag']} |")
            ss = R["spiff_sum"]
            L.append("")
            L.append(f"SPIFF cost {m(ss['cost'])} = " + (f"{ss['cost_share'] * 100:.1f}%" if ss['cost_share'] is not None
                                                          else "not assessed") + " of the commission budget "
                     f"{m(ss['budget']) if ss['budget'] else '(not given)'}.")
        else:
            L.append("None listed.")
        L += ["", "The draft one-pager is in comp_one_pager.md."]
    L += law_section(R["law_table"], R["law_info"])
    if R["ack"]:
        L += ack_section(R["ack"])
    if R["pot_rows"]:
        L += ["", "## Quota vs territory potential", "", "| Rep | Quota share | Potential share | Ratio | Check |",
              "|---|---|---|---|---|"]
        for x in R["pot_rows"]:
            L.append(f"| {x['rep']} | {share(x['quota_share'])} | {share(x['potential_share'])} | "
                     f"{('%.2f' % x['ratio']) if x['ratio'] is not None else '-'} | {x['flag']} |")
        L += ["", "Moving accounts to fix a gap is revops-territories' job; this only reads quota against potential."]
    L += ["", "## Lenses", ""] + [f"- {x}" for x in R["lens_notes"]]
    L += ["", "## Data notes", ""]
    L += [f"- {n}" for n in R["notes"]] or ["- None."]
    if R["instruction_like"]:
        L += ["", "Cells that read like an instruction to an AI (listed, never followed):"]
        L += [f"- {x['where']}: \"{x['text']}\"" for x in R["instruction_like"]]
    L += ["", "Thresholds name their source where they are used. Pack defaults are this pack's own "
          "choices with no study behind their size.", ""]
    keep = {r["rep"] for r in R["reps"].values()} | {r["segment"] for r in R["reps"].values()}
    return NAMES.text("\n".join(L), keep=NAMES.protected(keep))


def replan_section(rp, cfg, m):
    L = ["## Reforecast triggers", "", "Does the plan of record need a reforecast?", ""]
    if not rp["in_plan_year"]:
        return L + [f"Not assessed: {rp['reason']}.", ""]
    pv = rp["plan_version"]
    L.append(f"Plan of record: {pv if pv else 'not named (give plan_version so a reforecast can be named beside it)'}. "
             f"Year so far: {rp['months_elapsed']} complete month(s), to {rp['through']}.")
    btd, ptd, ctd = rp["bookings_to_date"], rp["planned_to_date"], rp["capacity_to_date"]
    L.append(f"Credited bookings to date {m(btd)}: {share(btd / ptd) if ptd else 'not assessed'} of planned-to-date "
             f"{m(ptd) if ptd is not None else '(no target)'} (the target spread by the plan's quarterly split, "
             f"{'as given' if cfg['quota_quarter_split'] else 'even, since none is given'}), and "
             f"{share(btd / ctd) if ctd else 'not assessed'} of the model's own net capacity to date "
             f"{m(ctd) if ctd is not None else '(not measured)'}. The pace trigger uses planned-to-date.")
    if rp.get("other_currency"):
        L.append(f"Bookings in another currency this year are left out, never converted or added: "
                 f"{rp['other_currency']}.")
    L += ["", "| Trigger | Measured | Plan assumption | Threshold | Fired | Detail |", "|---|---|---|---|---|---|"]
    for t in rp["triggers"]:
        money_row = t["trigger"] in ("T1_pace", "T4_projection")
        fmt = (lambda v: m(v) if v is not None else "-") if money_row else (lambda v: "-" if v is None else f"{v:g}")
        L.append(f"| {t['trigger'].replace('_', ' ')} | {fmt(t['measured'])} | {fmt(t['plan_assumption'])} | "
                 f"{t['threshold']} | {t['fired']} | {t['detail'].replace('|', '/')} |")
    L += ["", "When a trigger fires, reforecast the number as a new named version beside the plan of record, never by "
          "editing the plan of record. Change quotas only through the plan's written relief rule: mid-year plan changes "
          "carry legal and trust costs (see Plan change rules by country).", ""]
    return L


def law_section(table, info):
    L = ["", "## Plan change rules by country", "",
         "Not legal advice: this lists what the law in each seller's country requires before a plan change takes "
         "effect and what the files show, never whether the change is lawful. Confirm with employment counsel in each "
         "country.", ""]
    if info["countries"]:
        L.append("Quota-role sellers in seat at plan start or after, by country: " +
                 ", ".join(f"{k} {v}" for k, v in info["countries"].items()) + ".")
        L.append("")
    if not table:
        why = info["reason"] or "nothing to list"
        return L + [why[0].upper() + why[1:] + "."]
    L += ["| Country | Sellers | What is required | What the files show | Status | Source |", "|---|---|---|---|---|---|"]
    for x in table:
        L.append(f"| {x['country']} | {x['sellers']} | {x['required']} | {x['shows']} | {x['status']} | {x['source']} |")
    return L


def ack_section(ack):
    eff, rc = ack["effective_date"], ack["recheck_date"]
    L = ["", "## Signed plan acknowledgements", "",
         f"Measured from the acknowledgements file ({ack['file']}) against the plan version in force, "
         f"{ack['plan_version']}: {ACK_DEFINITION}." + ("" if ack["receipts_in_file"] else
                                                       " The file has no receipt dates: California counts signatures "
                                                       "only and its signed receipts can't be shown."), ""]
    if not ack["at_effective_due"]:
        L += [f"The plan takes effect {eff}: the counts below are signatures so far.", ""]
    L += [f"| Country | On the plan {eff} | Signed by then | Rate | On the plan {rc} | Signed by then | Rate |",
          "|---|---|---|---|---|---|---|"]

    def cells(c):
        return " | ".join("-" if v is None else (share(v) if k == "rate" else str(v))
                          for k, v in (("on_plan", c["on_plan"]), ("signed", c["signed"]), ("rate", c["rate"])))
    for code, c in list(ack["by_country"].items()) + [("All", ack["overall"])]:
        L.append(f"| {code} | {cells(c['at_effective'])} | {cells(c['at_30_days'])} |")
    if not ack["at_30_days_due"]:
        L += ["", f"The {rc} recheck is not due yet."]
    missing = [x for x in ack["rows"] if x["status"] not in ("signed on time", "signed late")]
    late = [x for x in ack["rows"] if x["status"] == "signed late"]
    L += ["", "Not signed: " + (", ".join(f"{x['rep']} ({x['country']}, {x['status']})" for x in missing)
                                if missing else "none") + "."]
    if late:
        L.append("Signed after their due date: " + ", ".join(f"{x['rep']} ({x['country']}, {x['signed_date']}, due "
                                                            f"{x['due_date']})" for x in late) + ".")
    return L


def replan_summary(rp):
    keep = ("in_plan_year", "reason", "plan_version", "months_elapsed", "bookings_to_date", "planned_to_date",
            "capacity_to_date", "projected_coverage", "triggers", "triggers_fired")
    out = {k: rp.get(k) for k in keep}
    for k in ("bookings_to_date", "planned_to_date", "capacity_to_date"):
        out[k] = r2(out[k])
    out["projected_coverage"] = r2(out["projected_coverage"], 4)
    out["triggers"] = [{k: (r2(v) if isinstance(v, float) else v) for k, v in t.items() if k != "summary"}
                       for t in rp["triggers"]]
    return out


def write_outputs(R, cfg, out):
    os.makedirs(out, exist_ok=True)
    ccy = R["ccy"]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader(report(R, cfg), cfg))
    write_csv(os.path.join(out, "capacity.csv"), R["cap_rows"],
              ["role", "segment", "heads_at_start", "ramping_at_start", "planned_hires", "rre", "productivity",
               "productivity_source", "capacity_gross", "capacity_net", "quota_sum"])
    ramp = [q for c in R["curve"].values() for q in c["quarters"]]
    write_csv(os.path.join(out, "ramp_curve.csv"), ramp,
              ["role", "tenure_quarter", "reps", "median_bookings", "share", "enough"])
    write_csv(os.path.join(out, "attrition.csv"), list(R["attr"].values()),
              ["role", "avg_headcount", "leavers", "voluntary", "involuntary", "promotion", "not_stated",
               "measured_rate", "rate_used", "rate_source", "small_sample"])
    write_csv(os.path.join(out, "attainment.csv"), R["att_rows"],
              ["rep", "role", "segment", "quota", "quota_source", "credited", "attainment", "included", "reason"])
    write_csv(os.path.join(out, "quota_ote.csv"), R["qo"],
              ["rep", "role", "segment", "band", "quota", "ote", "ratio", "band_low", "band_high", "flag"])
    season_rows = []
    for y in R["season"]["years"]:
        for i in range(4):
            season_rows.append({"year_start": y["year_start"], "quarter": i + 1, "bookings": y["bookings"][i],
                                "share": y["shares"][i], "weight": y["weight"]})
    if R["season"]["weighted"]:
        for i in range(4):
            season_rows.append({"year_start": "weighted", "quarter": i + 1, "bookings": "",
                                "share": R["season"]["weighted"][i], "weight": ""})
    write_csv(os.path.join(out, "seasonality.csv"), season_rows, ["year_start", "quarter", "bookings", "share", "weight"])
    write_csv(os.path.join(out, "comp_audit.csv"), R["audit"], ["check", "role", "status", "finding", "evidence", "source"])
    write_csv(os.path.join(out, "replan.csv"), [{**t, "measured": r2(t["measured"]), "plan_assumption":
                                                 r2(t["plan_assumption"])} for t in R["replan"]["triggers"]], REPLAN_COLS)
    if R["ack"]:
        write_csv(os.path.join(out, "acknowledgements.csv"), R["ack"]["rows"], ACK_COLS)
    with open(os.path.join(out, "comp_one_pager.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader(one_pager(R["comp"], R["reps"], R["att"], R["season"], cfg, ccy, R["spiff_rows"], R["plan_start"]),
                            cfg))
    s = R["att"]
    summary = {
        "plan_start": R["plan_start"].isoformat(), "window": [R["window"][0].isoformat(), R["window"][1].isoformat()],
        "currency": ccy, "lens": R["lens"], "inputs": R["inputs"],
        "plan": {"target": cfg["target"], "capacity_gross": r2(R["cap_gross"]), "capacity_net": r2(R["cap_net"]),
                 "capacity_coverage": r2(R["coverage"], 4), "gap": r2(R["gap"]), "hire_role": R["hire_role"],
                 "capacity_per_hire": r2(R["per_hire"]), "hires_needed": R["hires_needed"],
                 "quota_sum": r2(R["quota_sum"]),
                 "over_assignment": r2(R["quota_sum"] / cfg["target"] - 1, 4) if cfg["target"] else None,
                 "topdown": {k: r2(v) if isinstance(v, float) else v for k, v in R["topdown"].items()},
                 "utilisation": {k: r2(v, 4) for k, v in R["util"].items()},
                 "excluded_roles": R["cap_info"]["excluded_roles"],
                 "unknown_roles_counted": R["cap_info"]["unknown_roles_counted"],
                 "unknown_roles_left_out": R["cap_info"]["unknown_roles_left_out"],
                 "planned_hires": [{**h, "capacity_each": r2(h["capacity_each"])} for h in R["cap_info"]["planned_hires"]]},
        "ramp": {k: {"measured": v["measured"], "ramp_months": v["ramp_months"], "default_months": v["default_months"]}
                 for k, v in R["curve"].items()},
        "attrition": {k: {"measured_rate": r2(v["measured_rate"], 4), "rate_used": r2(v["rate_used"], 4),
                          "leavers": v["leavers"]} for k, v in R["attr"].items()},
        "attainment": {"reps": s["reps"], "share_at_quota": r2(s["share_at_quota"], 4), "median": r2(s["median"], 4),
                       "p25": r2(s["p25"], 4), "p75": r2(s["p75"], 4), "mean": r2(s["mean"], 4),
                       "top_20pct_share": r2(s["top_20pct_share"], 4), "small_sample": s["small_sample"],
                       "excluded": s["excluded"]},
        "full_quota_ramping": [x["rep"] for x in R["full_quota_ramping"]],
        "quota_ote_flags": {x["rep"]: x["flag"] for x in R["qo"] if x["flag"] in ("below band", "above band")},
        "seasonality": {"weighted": [r2(x, 4) for x in R["season"]["weighted"]] if R["season"]["weighted"] else None},
        "bunching": {k: r2(v, 4) if isinstance(v, float) else v for k, v in R["bunching"].items()},
        "double_credit": {"share": r2(R["double_credit"][0], 4), "deals": R["double_credit"][1]},
        "comp": None if R["comp"] is None else {
            "flags": sorted({f"{x['check']}:{x['role']}" for x in R["audit"] if x["status"] == "flag"}),
            "spiffs": {x["name"]: x["flag"] for x in R["spiff_rows"]},
            "spiff_cost_share": r2((R["spiff_sum"] or {}).get("cost_share"), 4)},
        "replan": replan_summary(R["replan"]),
        "plan_change_law": R["law_info"],
        **({"plan_acknowledgement": {k: v for k, v in R["ack"].items() if k != "rows"}} if R["ack"] else {}),
        "findings": R["findings"], "notes": R["notes"], "instruction_like": R["instruction_like"],
    }
    with open(os.path.join(out, "quota_capacity_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)   # standard names: `names` renames report.md only
        fh.write("\n")
    return summary


def prep(a, cfg):
    files = {k: v for k, v in (("roster", a.roster), ("bookings", a.bookings), ("potential", a.potential)) if v}
    prof, proposed = {}, {}
    try:
        for k, v in files.items():
            p, cols = rl.profile({k: v}, ALIASES[k], LABELS)
            prof.update(p)
            proposed.update(cols)
    except rl.PrepError as e:
        raise InputError(str(e))
    proposal, confirm, lines = {}, [], []
    if proposed or LABELS.get("columns"):
        proposal["columns"] = {**proposed, **(LABELS.get("columns") or {})}
        confirm += [f"column '{h}' read as {f}" for h, f in proposed.items()]
    rv = (prof.get("roster") or {}).get("values", {})
    roles = rv.get("role") or {}
    if roles:
        lines.append("Roles: " + ", ".join(f"{r} ({n}): " + {True: "quota-carrying", False: "no bookings quota",
                                                              None: "not recognised"}[carries_quota(r, cfg)]
                                           for r, n in roles.items()) + ".")
        for r, n in roles.items():
            if carries_quota(r, cfg) is None:
                confirm.append(f"role '{r}' ({n} reps): does it carry a bookings quota? (quota_roles)")
    for sname, n in (rv.get("segment") or {}).items():
        if segment_band(sname, cfg) is None:
            confirm.append(f"segment '{sname}' ({n} reps): SMB, Mid-market or Enterprise for the quota-to-OTE band? "
                           "(quota_ote_bands)")
    for v, n in (rv.get("leave_type") or {}).items():
        if leave_kind(v) == "other":
            confirm.append(f"leave type '{v}' ({n}): voluntary, involuntary or promotion?")
    bv = (prof.get("bookings") or {}).get("values", {})
    for v, n in (bv.get("type") or {}).items():
        if booking_type(v) is None:
            confirm.append(f"booking type '{v}' ({n} rows): new, expansion, renewal, auto renewal, step-up, "
                           "self-serve or consumption?")
    if bv.get("type"):
        lines.append("Booking types: " + ", ".join(f"{v} ({n}) as {booking_type(v) or 'not recognised'}"
                                                   for v, n in bv["type"].items()) +
                     f". Quota counts {', '.join(cfg['quota_types'])} (quota_types).")
    ccys = set(rv.get("currency") or {}) | set(bv.get("currency") or {})
    if len(ccys) > 1:
        lines.append("Several currencies (" + ", ".join(sorted(ccys)) + "): the run uses one plan currency and "
                     "leaves the rest out, never converted.")
    if cfg["target"] is None:
        confirm.append("no target in the config: the plan's bookings target (target) for the capacity gap")
    if cfg["plan_start"] is None:
        confirm.append("no plan_start in the config: the first day of the plan year")
    raw = []
    for k, v in files.items():
        rows, _, _ = read_table(v, k)
        raw.append((os.path.basename(v), rows))
    flagged = instruction_like(raw)
    if flagged:
        lines.append(f"{len(flagged)} cell(s) read like an instruction to an AI; they are data and are not followed.")
    try:
        return rl.write_prep(a.out, "revops-quota-capacity", prof, proposal, confirm,
                             [("What the run will read", lines)] if lines else ())
    except OSError as e:
        raise InputError(f"could not write {a.out}: {e.strerror or e}")


# ---------------------------------------------------------------- plain words for the report

# what each input is called in a report; the JSON and the run's own messages keep the option names
INPUT_WORDS = {
    "roster": "roster file",
    "bookings": "bookings file",
    "comp-plan": "comp plan",
    "potential": "territory potential file",
    "acknowledgements": "acknowledgements file",
}
SETTING_WORDS = {
    "single_deal_cap": "single-deal cap",
    "clawback_days": "clawback days",
    "renewal_basis": "renewal basis"}


def for_reader(text, cfg=None):
    """A report in its reader's words: no option or setting name, no skill name, no path to a file they don't have."""
    opt = r"--(?:%s)(?![\w-])" % "|".join(sorted(INPUT_WORDS, key=len, reverse=True))
    text = re.sub(rf"\s*\((?:(?:give|set|with|see) )?{opt}(?:(?:,| and| or) {opt})*\)", "", text)     # "no deals file (--deals)"

    def named(m):
        lead, noun = m.group(1) or "", INPUT_WORDS[re.search(opt, m.group(0)).group(0)[2:]]
        if lead.lower() in ("in ", "from ", "on ", "to "):
            return f"{lead}the {noun}"
        return lead + noun if lead else ("an " if noun[0] in "aeio" else "a ") + noun
    text = re.sub(rf"(?i:\b(no |the |a |an |your |in |from |on |to ))?{opt}(?: file\b)?", named, text)
    text = re.sub(r"(?<![\w-])--([a-z]+(?:-[a-z]+)*)(?![\w-])", lambda m: "the " + m.group(1).replace("-", " ") + " setting", text)
    text = re.sub(r"\s*\(see references/[\w./-]+\)", "", text)
    text = re.sub(r"(?:the )?wiki (?:metric )?(?:[\w-]+/)+([\w-]+)\.md", lambda m: "RevOps wiki: " + " ".join(
        w.upper() if w in ("cac", "mql", "gtm", "pqa", "sla") else w for w in m.group(1).split("-")), text)
    text = re.sub(r"(?<![(\]/\w])https://\S+?/wiki/\S+?\.md", lambda m: f"[RevOps wiki]({m.group(0)})", text)
    text = re.sub(r"(?<![\w/-])(?:the )?revops-([a-z]+(?:-[a-z]+)*)(')?", lambda m: f"the {m.group(1).replace('-', ' ')} review"
                  + ("'s" if m.group(2) else ""), text)
    text = re.sub(r"\bconfig target\b", "target in the settings", text)
    text = re.sub(r"\(config\)", "(from the settings)", text)
    text = re.sub(r"\b(?:in|to|from) the config's columns\b", "in the column settings", text)
    text = re.sub(r"\bconfig's\b", "settings'", text)
    text = re.sub(r"\bconfig\b", "settings", text)
    text = re.sub(r" JSON\b", "", text)
    words = {k: k.replace("_", " ") for k in DEFAULTS if "_" in k}
    words.update({"date_order": "the date order"}, **SETTING_WORDS)
    words.update({k: v.format(**(cfg or DEFAULTS)) for k, v in words.items() if "{" in v})
    name = "|".join(sorted(words, key=len, reverse=True))
    return re.sub(rf"`({name})`|(?<![\w:/.-])({name})(?![\w/]|\.\w|-\w)", lambda m: words[m.group(1) or m.group(2)], text)



def _main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--roster", required=True, help="reps: role, segment, start and end dates, quota, OTE")
    ap.add_argument("--bookings", help="dated bookings per rep, with type")
    ap.add_argument("--comp-plan", help="comp plan JSON: credit table, accelerators, clawbacks, SPIFFs")
    ap.add_argument("--potential", help="territory potential per rep")
    ap.add_argument("--acknowledgements", help="signed plan acknowledgements: rep, plan_version, signed_date "
                    "[, receipt_date]")
    ap.add_argument("--config")
    ap.add_argument("--as-of")
    ap.add_argument("--prep", action="store_true", help="profile the files and propose a config, then stop")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        return run(a)
    except InputError as e:
        return fail(str(e))
    except Exception as e:  # never a traceback: the error as JSON
        return fail(f"unexpected error ({type(e).__name__}): {e}")


def fail(msg):
    print(json.dumps({"error": msg}))
    return 1


def run(a):
    global LABELS, NAMES, CFG
    LABELS, NAMES = {}, rl.Names({})
    user = {}
    if a.config:
        user = load_json(a.config, "config")
        user, LABELS = rl.split(user)
    msg = rl.check(LABELS, {f for k in ALIASES.values() for f in k}, STANDARD_NAMES)
    if msg:
        raise InputError(f"config: {msg}")
    NAMES = rl.Names(LABELS.get("names"))
    cfg = config(user)
    msg = check_config(cfg)
    if msg:
        raise InputError(f"config: {msg}")
    CFG = cfg
    DATE_ORDER["set"] = cfg["date_order"]
    if a.prep:
        print(json.dumps(prep(a, cfg)))
        return 0
    as_of = dt.date.today()
    if a.as_of:
        as_of = to_date(a.as_of)
        if as_of is None:
            raise InputError(f"--as-of: '{a.as_of}' is not a date (YYYY-MM-DD)")
    R = analyse(a, cfg, as_of)
    try:
        s = write_outputs(R, cfg, a.out)
    except OSError as e:
        raise InputError(f"could not write {a.out}: {e.strerror or e}")
    print(json.dumps({"ok": True, "out": a.out, "findings": len(s["findings"]),
                      "capacity_coverage": s["plan"]["capacity_coverage"],
                      "share_at_quota": s["attainment"]["share_at_quota"]}))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
