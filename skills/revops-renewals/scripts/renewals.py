#!/usr/bin/env python3
"""Renewal calendar, notice deadlines, auto-renew traps, uplift caps, account risk and retention from contract files.

Read-only: reads CSV/XLSX exports and revops-contract-extract fields.json folders, writes one output folder. Never
network. Standard library only (openpyxl only if an .xlsx is given).

    python3 renewals.py --contracts contracts.csv [--doc-extract DIR] [--arr-movements arr_movements.csv]
        [--signals health_signals.csv] [--contacts contacts.csv] [--usage usage.csv] [--signals-long long.csv]
        [--profile profile.json] [--opportunities opportunities.csv] [--as-of YYYY-MM-DD] [--config config.json]
        [--prep] --out renewals-report/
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

DEFAULTS = {
    "date_order": "auto",               # dmy, mdy or auto: whether 03/04/2026 is 3 April or 4 March. auto asks each file
    "buckets": [30, 60, 90],            # [pack default] T-30 / T-60 / T-90 days before renewal
    "trap_window_days": 30,             # [pack default] notice deadline within this many days is a trap
    "notice_soon_days": 14,             # [pack default] "Notices due soon": deadlines within this many days
    "notice_horizon_days": 180,         # [wiki: renewal work starts T-120, T-180 for large renewals] a missing notice
                                        # period is listed by hand when the renewal is this close (or the last bucket)
    "successor_gap_days": 45,           # [pack default] a later contract starting this close to the end renews it
    "successor_min_share": 0.5,         # [pack default] ... if it is at least this share of the old annual value
    "uplift_tolerance_pct": 0.05,       # [pack default] percentage points of rounding allowed over the cap
    "champion_roles": ["champion", "executive sponsor", "exec sponsor", "sponsor"],
    "champion_inactive_days": 60,       # [pack default] no activity for more than this many days
    "health_weights": {"usage": 30, "seat_utilisation": 25, "support": 20, "nps": 15, "late_payment": 10,
                       "champion": 20},  # [pack default] see method.md
    "health_green": 80,                 # [pack default]
    "health_red": 60,                   # [pack default] under this is red
    "health_min_coverage": 0.5,         # [pack default] share of the weight that must be present for a band
    "support_tickets": [0, 2],          # [pack default] 0 open = 100, 1-2 = 70, 3+ = 30
    "late_days": [0, 30],               # [pack default] 0 days late = 100, 1-30 = 50, 31+ = 10
    "champion_left_is_risk": True,      # [pack default] a champion or sponsor who left puts the account at risk
    "backtest_lead_days": 120,          # [operator, via the wiki's health-score-churn-lift] the band is read this
                                        # many days before each outcome (renewal work starts at T-120)
    "backtest_min_churns": 10,          # [pack default; the wiki: tens of churns give a wide margin] fewer churns
                                        # tested is a "small sample" verdict
    "backtest_auc_bar": 0.7,            # [practitioner, simulated: Hackernoon 2026] AUC of about 0.7 or more is useful
    "backtest_min_tenure_months": 4,    # [company: PostHog scores only after 4 months of paying] newer accounts left out
    "burn_fast": 1.2,                   # [pack default; the wiki: "well above 1"] burn ratio that opens an early renewal
    "burn_slow": 0.8,                   # [pack default] burn ratio under which the renewal is at risk of shrinking
    "burn_window_months": 3,            # [filing: MongoDB annualises 90 days for direct customers] run-out rate window
    "burn_runout_margin_days": 30,      # [pack default] a run-out this many days or fewer before renewal is on pace
    "fiscal_year_start_month": 1,       # [setting] 1 = calendar quarters; 2 = the fiscal year starts in February, ...
    "adoption_window_days": 30,         # [wiki: a rolling 30 or 90 days] the window "in active use" is counted over
    "adoption_min_activity": 1,         # [pack default] qualifying actions in the window that make a unit active
    "adoption_onboarding_days": 90,     # [pack default] accounts this new are judged on onboarding, not on depth
    "contact_quiet_days": 60,           # [wiki: no logged meeting in the last 60-90 days] the lower bound
    "contact_gap_days": 90,             # [wiki: the same] the upper bound: the account counts as not in contact
    "meeting_types": ["meeting", "call", "qbr", "ebr", "business review", "check in", "kickoff", "onsite", "demo",
                      "workshop", "training", "zoom", "google meet", "teams", "webex", "event", "video", "1:1",
                      "one on one", "sync", "site visit"],   # [pack default] activity types that are a conversation, not an email
    "segment_rank_min_accounts": 10,    # [pack default] a segment with fewer accounts is ranked against the whole company
    "renewal_opp_lead_days": 120,       # [operator via the wiki: renewal work starts 120 days out; pack default as the
                                        # lead-time threshold, no benchmark exists] under this is "Created late"
    "renewal_opp_horizon_days": 180,    # [wiki: renewals due in the next two quarters] which renewals are checked
    "small_sample": 30,                 # [pack default] rates under this n are marked "small sample"
}
STANDARD_NAMES = ("T-30", "T-60", "T-90", "Later", "Past renewal", "Missed window", "Deadline close", "At risk if business days", "Over cap",
                  "Uplift not applied", "Within cap", "Below escalator", "Early renewal", "Slow burn", "On pace",
                  "Commitment used up", "Pay as you go", "Green", "Yellow", "Red", "Champion", "Executive sponsor")


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


def config(user=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in (user or {}).items():
        if k == "health_weights" and isinstance(v, dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


# Keys an older version read: accepted and ignored, with a note in the back-test paragraph.
RETIRED = {"backtest_horizon_months": "backtest_horizon_months is no longer used: the back-test reads each band "
                                      "backtest_lead_days before the outcome"}


def check_config(cfg):
    unknown = sorted(set(cfg) - set(DEFAULTS) - set(RETIRED))
    if unknown:
        return f"unknown key(s): {', '.join(unknown)} (keys: {', '.join(sorted(DEFAULTS))}, columns, names)"
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        return "date_order must be dmy (03/04 is 3 April), mdy (4 March) or auto"
    b = cfg["buckets"]
    if not (isinstance(b, list) and b and all(isinstance(x, int) and x > 0 for x in b) and b == sorted(set(b))):
        return "buckets must be a rising list of whole days, such as [30, 60, 90]"
    for k in ("trap_window_days", "notice_soon_days", "notice_horizon_days", "successor_gap_days",
              "champion_inactive_days", "backtest_lead_days", "backtest_min_churns", "backtest_min_tenure_months",
              "burn_window_months", "burn_runout_margin_days", "small_sample", "renewal_opp_lead_days",
              "renewal_opp_horizon_days"):
        if not isinstance(cfg[k], int) or cfg[k] < 0:
            return f"{k} must be a whole number of 0 or more"
    w = cfg["health_weights"]
    if not isinstance(w, dict) or set(w) - set(DEFAULTS["health_weights"]):
        return f"health_weights keys: {', '.join(DEFAULTS['health_weights'])}"
    if not all(isinstance(x, (int, float)) and x >= 0 for x in w.values()) or not sum(w.values()):
        return "health_weights must be numbers of 0 or more, not all 0"
    if not isinstance(cfg["champion_roles"], list) or not all(isinstance(x, str) for x in cfg["champion_roles"]):
        return "champion_roles must be a list of role names"
    fy = cfg["fiscal_year_start_month"]
    if isinstance(fy, bool) or not isinstance(fy, int) or not 1 <= fy <= 12:
        return "fiscal_year_start_month must be a month number from 1 to 12"
    if cfg["adoption_window_days"] not in (30, 90) or isinstance(cfg["adoption_window_days"], bool):
        return "adoption_window_days must be 30 or 90"
    if not isinstance(cfg["adoption_min_activity"], (int, float)) or isinstance(cfg["adoption_min_activity"], bool) \
            or cfg["adoption_min_activity"] <= 0:
        return "adoption_min_activity must be a number above 0"
    for k in ("adoption_onboarding_days", "segment_rank_min_accounts", "contact_quiet_days", "contact_gap_days"):
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], int) or cfg[k] < 0:
            return f"{k} must be a whole number of 0 or more"
    if cfg["contact_quiet_days"] > cfg["contact_gap_days"]:
        return "contact_quiet_days must not exceed contact_gap_days"
    if not isinstance(cfg["meeting_types"], list) or not all(isinstance(x, str) and x.strip() for x in cfg["meeting_types"]):
        return "meeting_types must be a list of activity types"
    if cfg["burn_window_months"] < 1:
        return "burn_window_months must be 1 or more"
    for k in ("health_green", "health_red", "health_min_coverage", "uplift_tolerance_pct", "backtest_auc_bar",
              "burn_fast", "burn_slow"):
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], (int, float)) or cfg[k] < 0:
            return f"{k} must be a number of 0 or more"
    if cfg["burn_slow"] > cfg["burn_fast"] or cfg["backtest_auc_bar"] > 1:
        return "burn_slow must not exceed burn_fast, and backtest_auc_bar is from 0 to 1"
    if cfg["health_red"] > cfg["health_green"] or cfg["health_min_coverage"] > 1:
        return "health_red must not exceed health_green, and health_min_coverage is a share from 0 to 1"
    for k in ("support_tickets", "late_days"):
        v = cfg[k]
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                                            for x in v) and v[0] <= v[1]):
            return f"{k} must be two rising numbers, such as {DEFAULTS[k]}"
    v = cfg["successor_min_share"]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1:
        return "successor_min_share must be a share from 0 to 1"
    if not isinstance(cfg["champion_left_is_risk"], bool):
        return "champion_left_is_risk must be true or false"
    return None


# ---------------------------------------------------------------- reading

ALIASES = {
    "contracts": {
        "account": ["account", "account_name", "customer", "customer_name", "company", "client"],
        "account_id": ["account_id", "customer_id", "company_id"],
        "contract_id": ["contract_id", "contract", "agreement_id", "contract_number", "id"],
        "start_date": ["start", "start_date", "contract_start", "subscription_start", "effective_date"],
        "end_date": ["end", "end_date", "contract_end", "subscription_end", "expiry_date", "expiration_date"],
        "renewal_date": ["renewal_date", "renewal", "next_renewal", "next_renewal_date"],
        "term_months": ["term_months", "term", "term_length", "contract_term"],
        "auto_renew": ["auto_renew", "auto_renewal", "autorenew", "evergreen"],
        "notice_days": ["notice_days", "notice_period", "notice_period_days", "notice"],
        "notice_basis": ["notice_basis", "notice_day_type", "notice_unit"],
        "annual_value": ["annual_value", "arr", "acv", "annual_amount", "annual_contract_value", "annual_fee"],
        "uplift_cap_pct": ["uplift_cap_pct", "uplift_cap", "price_uplift_cap", "price_increase_cap", "escalator_cap"],
        "escalator_pct": ["escalator_pct", "escalator", "price_escalator", "annual_escalator", "annual_increase_pct",
                          "contracted_increase_pct"],
        "commitment": ["commitment", "committed_amount", "usage_commitment", "commit_amount", "prepaid_credits",
                       "credit_commitment", "minimum_commitment"],
        "pricing_model": ["pricing_model", "pricing", "billing_model", "price_model"],
        "commitment_period": ["commitment_period", "commit_period", "minimum_reset", "commitment_reset", "reset",
                              "grant_period", "credit_grant_period"],
        "renewal_price": ["renewal_quote", "renewal_price", "planned_renewal_price", "renewal_plan", "planned_arr",
                          "renewal_amount"],
        "currency": ["currency", "currency_code"],
        "owner": ["owner", "account_owner", "csm", "renewal_owner"],
        "status": ["status", "contract_status", "renewal_status"],
        "documents": ["documents", "document", "doc", "doc_folder"],
        "renews_contract": ["renews_contract", "renews", "previous_contract", "replaces", "prior_contract"],
        "product": ["product", "product_line", "plan", "sku"],
        "notes": ["notes", "note", "comments"],
    },
    "movements": {
        "account": ["account", "account_name", "customer", "account_id", "customer_id"],
        "month": ["month", "period", "date"],
        "starting": ["starting", "starting_arr", "start_arr", "opening_arr", "beginning_arr", "start"],
        "new": ["new", "new_arr"],
        "expansion": ["expansion", "expansion_arr", "upsell"],
        "contraction": ["contraction", "contraction_arr", "downsell"],
        "churn": ["churn", "churn_arr", "churned_arr"],
        "currency": ["currency", "currency_code"],
        "churn_reason": ["churn_reason", "churn_code", "churn_type", "reason_code", "loss_reason"],
    },
    "usage": {
        "account": ["account", "account_name", "customer", "account_id", "customer_id"],
        "contract_id": ["contract_id", "contract", "agreement_id"],
        "month": ["month", "period", "date", "usage_date", "usage_month"],
        "consumed": ["consumed", "usage", "usage_amount", "consumption", "credits_used", "spend", "usage_spend",
                     "amount"],
    },
    "signals": {
        "account": ["account", "account_name", "customer", "account_id"],
        "date": ["date", "month", "as_of", "snapshot_date"],
        "logins_30d": ["logins_30d", "logins", "logins_last_30d", "active_days_30d"],
        "logins_prev_30d": ["logins_prev_30d", "logins_prior_30d", "logins_previous_30d"],
        "seats_used": ["seats_used", "active_users", "users_active", "licenses_used"],
        "seats_purchased": ["seats_purchased", "seats", "licensed_seats", "licenses"],
        "open_tickets": ["open_tickets", "support_tickets", "tickets_open", "tickets"],
        "nps": ["nps", "nps_score", "likelihood_to_recommend"],
        "days_late": ["days_late", "payment_late_days", "late_days", "days_past_due"],
    },
    "signals_long": {
        "account": ["account", "account_name", "customer", "account_id"],
        "date": ["date", "month", "as_of", "snapshot_date"],
        "signal": ["signal", "metric", "signal_name", "measure"],
        "value": ["value", "signal_value", "metric_value"],
    },
    "opportunities": {
        "opportunity_id": ["opportunity_id", "opp_id", "opportunity", "deal_id", "id"],
        "account": ["account", "account_name", "customer", "account_id"],
        "type": ["type", "opportunity_type", "deal_type", "dealtype"],
        "stage": ["stage", "deal_stage", "dealstage", "status"],
        "created_date": ["created_date", "created", "create_date", "created_at", "createdate"],
        "close_date": ["close_date", "closed_date", "closedate", "close", "due_date"],
        "owner": ["owner", "opportunity_owner", "deal_owner"],
        "owner_role": ["owner_role", "role", "owner_team", "team"],
        "segment": ["segment", "customer_segment", "tier"],
        "contract_id": ["contract_id", "contract", "renews_contract"],
        "churn_reason": ["churn_reason", "loss_reason", "lost_reason", "closed_lost_reason", "reason"],
        "churn_outcome": ["churn_outcome", "renewal_outcome", "outcome"],
        "churn_flag": ["avoidable", "avoidable_or_unavoidable", "churn_flag", "churn_type"],
        "churn_explanation": ["churn_explanation", "explanation", "churn_detail", "loss_detail", "churn_notes"],
        "first_activity_date": ["first_activity_date", "first_activity", "first_activity_at", "first_touch_date",
                                "first_worked_date", "first_renewal_activity", "first_renewal_activity_date"],
    },
    "adoption": {
        "account": ["account", "account_name", "customer", "account_id"],
        "date": ["date", "as_of", "snapshot_date", "period_end", "window_end"],
        "unit": ["unit", "unit_type", "measure"],
        "item": ["item", "product", "use_case", "integration", "module", "key_name"],
        "bought": ["bought", "units_bought", "licensed", "licensed_seats", "seats_purchased", "entitled"],
        "active": ["active", "units_active", "active_units", "active_seats", "in_use"],
        "activity": ["activity", "qualifying_actions", "actions", "events"],
        "window_days": ["window_days", "window"],
        "environment": ["environment", "env"],
        "onboarding": ["onboarding", "in_onboarding"],
    },
    "activity": {
        "account": ["account", "account_name", "customer", "account_id"],
        "date": ["date", "activity_date", "meeting_date", "held_at", "occurred_at", "start_time"],
        "type": ["type", "activity_type", "channel", "kind"],
        "status": ["status", "outcome", "result"],
    },
    "contacts": {
        "account": ["account", "account_name", "customer", "account_id"],
        "contact": ["contact", "name", "contact_name", "full_name"],
        "role": ["role", "contact_role", "relationship"],
        "last_activity": ["last_activity", "last_activity_date", "last_contacted", "last_touch"],
        "left": ["left", "left_company", "departed", "has_left", "contact_status", "status"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
FIELDS = sorted({f for a in ALIASES.values() for f in a})
LABELS = {}
NAMES = rl.Names({})


def norm_header(h):
    return rl.norm_header(h)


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
            head = [norm_header(str(h or "")) for h in (raw[0] if raw else [])]
            data = [{head[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(r) if i < len(head)}
                    for r in raw[1:]]
        else:
            data = head = None
            for enc in ("utf-8-sig", "cp1252"):
                try:
                    with open(path, newline="", encoding=enc) as fh:
                        reader = csv.DictReader(fh)
                        data = [{norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
                        head = [norm_header(h) for h in (reader.fieldnames or []) if h]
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


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})"
                          r"(?:(?:,\s*|[T ]\s*)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:[ap]\.?m\.?)?)?$", re.I)   # with or without a time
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


def date_note(values):
    """{"date_note": ...} for a file's info when its day/month order is in doubt, else {}."""
    note = order_note(values)
    return {"date_note": note} if note else {}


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
    m = NUMERIC_DATE.match(s)
    if m:
        return numeric_date(*(int(x) for x in m.groups()[:3]), day_first)
    for fmt in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


PLAIN_NUMBER = re.compile(r"[-+]?(\d+(\.\d+)?|\d{1,3}(,\d{3})+(\.\d+)?)")


def to_num(v):
    """'.' decimal point, optional ',' thousands, optional currency sign or code and %. Anything else is None."""
    s = str(v if v is not None else "").strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").strip()
    s = re.sub(r"^(?:(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$\s*|[A-Za-z]{3}\s*|[$€£¥₩]\s*)", "", s, flags=re.I)
    s = re.sub(r"(?:\s*[A-Za-z]{3}|\s*[$€£¥₩])$", "", s)
    s = s.strip().rstrip("%").strip()
    if not PLAIN_NUMBER.fullmatch(s):
        return None
    x = float(s.replace(",", ""))
    return -x if neg else x


YES = {"yes", "y", "true", "1", "auto", "auto renew", "auto renews", "automatic", "evergreen"}
NO = {"no", "n", "false", "0", "manual", "none", "no auto renew"}


def to_bool(v):
    k = norm_key(v)
    return True if k in YES else False if k in NO else None


def add_months(d, n):
    """d moved n months, the day clamped to the month's length (Jan 31 + 1 month = Feb 28 or 29)."""
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(d.day, cal_mod.monthrange(y, m)[1]))


def month_end(d):
    return d.day == cal_mod.monthrange(d.year, d.month)[1]


def term_end(start, months):
    """Last day of a term of whole months: the day before start + months, kept at month end when it falls there
    (Mar 1 + 1 month ends Mar 31; Jan 31 + 1 month ends Feb 28; Feb 29 2024 + 12 ends Feb 28 2025)."""
    d0 = start - dt.timedelta(days=1)
    t = add_months(d0, months)
    return dt.date(t.year, t.month, cal_mod.monthrange(t.year, t.month)[1]) if month_end(d0) else t


DURATION = re.compile(r"^\s*([-+]?\d+(?:\.\d+)?)\s*(?:(business|working|calendar)\s+)?(d|days?|wks?|weeks?|mos?|mths?|months?|"
                      r"yrs?|years?)?\.?\s*$", re.I)
MAX_NOTICE_DAYS = 3650
MAX_TERM_MONTHS = 1200


def parse_duration(text):
    """(number, unit) with unit days, business_days or months; None when the text isn't a duration we can read."""
    m = DURATION.match(str(text or ""))
    if not m:
        return None
    n, qual, unit = float(m.group(1)), (m.group(2) or "").lower(), (m.group(3) or "").lower()
    if qual == "calendar":
        return (n, "calendar_days") if unit and unit[0] == "d" else None
    biz = qual
    if not unit:
        return (n, "business_days" if biz else "") if not biz else None
    if unit[0] == "d" or unit.startswith("w"):
        return (n * 7 if unit.startswith("w") else n, "business_days" if biz and unit[0] == "d" else "days") \
            if not (biz and unit.startswith("w")) else None
    if biz:
        return None
    return (n * 12 if unit.startswith("y") else n, "months")


PREFIXED_DOLLARS = {"A": "AUD", "AU": "AUD", "C": "CAD", "CA": "CAD", "US": "USD", "NZ": "NZD", "HK": "HKD",
                    "S": "SGD", "SG": "SGD", "MX": "MXN", "R": "BRL"}


def money_currency(text):
    """The currency written in an amount cell ('EUR 100000', 'A$5,000', '100 USD'), or None."""
    t = str(text or "").strip().strip("()")
    m = re.match(r"^([A-Za-z]{1,2})\$", t)
    if m and m.group(1).upper() in PREFIXED_DOLLARS:
        return PREFIXED_DOLLARS[m.group(1).upper()]
    m = re.match(r"^([A-Za-z]{3})\b", t) or re.search(r"\b([A-Za-z]{3})$", t)
    if m:
        return m.group(1).upper()
    sym = {"€": "EUR", "£": "GBP", "₩": "KRW"}   # $ and ¥ name several currencies: left to the currency column
    return next((v for k, v in sym.items() if t.startswith(k) or t.endswith(k)), None)


# ---------------------------------------------------------------- values with their source

def found(value, source, confidence="", flags=None, note="", **extra):
    return {"status": "found", "value": value, "source": source, "confidence": confidence, "flags": list(flags or []),
            "note": note, **extra}


def missing(status, source, note):
    return {"status": status, "value": None, "source": source, "confidence": "", "flags": [], "note": note}


def usable(v):
    return v is not None and v["status"] in ("found", "computed")


def show(v):
    """A value for a table cell: the value, or why there is none."""
    if v is None:
        return "not assessed"
    if usable(v):
        x = v["value"]
        if v.get("display"):
            return v["display"]
        if isinstance(x, bool):
            return "yes" if x else "no"
        if isinstance(x, dt.date):
            return x.isoformat()
        if isinstance(x, float) and x.is_integer():
            return int(x)
        return x
    if v["status"] == "conflict":
        return "conflict: " + conflict_text(v)
    return f"{v['status']} ({v['note']})" if v.get("note") else v["status"]


def conflict_text(v):
    """'5 (a.pdf p.1; b.pdf p.2) vs 7 (c.pdf p.1)': each distinct value once, with every source that gives it."""
    groups = []
    for c in v["candidates"]:
        g = next((g for g in groups if same(g[0], c["value"])), None)
        if g is None:
            groups.append((c["value"], [c["source"]]))
        else:
            g[1].append(c["source"])
    return " vs ".join(f"{fmt_value(x)} ({'; '.join(srcs)})" for x, srcs in groups)


def fmt_value(x):
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, dt.date):
        return x.isoformat()
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)


def check_note(v, field):
    """What a person should check about a value: a weak reading, flags, a computed value."""
    if v is None:
        return []
    out = []
    if v["status"] == "conflict":
        for c in v["candidates"]:
            if c.get("confidence") == "weak":
                out.append(f"{field}: weak reading ({c['source']})")
            out += [f"{field}: {x} ({c['source']})" for x in c.get("flags") or []]
        return out
    if v["status"] == "found" and v.get("confidence") == "weak":
        out.append(f"{field}: weak reading ({v['source']})")
    for f in v.get("flags") or []:
        out.append(f"{field}: {f} ({v['source']})")
    if v.get("amended_to"):
        out.append(v["amended_to"])
    if v["status"] == "found" and v.get("note") and v.get("check_note"):
        out.append(f"{field}: {v['note']}")
    return out


# ---------------------------------------------------------------- contracts

CSV_FIELDS = ("start_date", "end_date", "renewal_date", "term_months", "auto_renew", "notice_days", "notice_basis",
              "annual_value", "uplift_cap_pct", "renewal_price", "currency", "escalator_pct", "commitment")
DATE_FIELDS = ("start_date", "end_date", "renewal_date")
NUM_FIELDS = ("term_months", "notice_days", "annual_value", "uplift_cap_pct", "renewal_price", "escalator_pct",
              "commitment")
RENEWED = {"renewed", "renewal signed", "renewal closed", "renewal won", "auto renewed", "renewed early"}
ENDED = {"cancelled", "canceled", "terminated", "churned", "non renewed", "not renewing", "lost", "closed lost",
         "ended", "expired", "nonrenewed", "not renewed", "did not renew", "will not renew", "won t renew", "non renewal"}
# a renewal's outcome, as CRMs write it: the negated forms are read first, so "Closed - Not Won" is lost
NOT_RENEWED = re.compile(r"\b(lost|lose|closedlost|churn(ed|ing)?|cancell?(ed|ing|ation)?|terminated|declined|withdrawn|lapsed)\b|"
                         r"\b(not|non|never|no|un|didn t|did not|won t|will not|doesn t|isn t)( be| been| to| closed)? ?"
                         r"(won|renew(ed|al|ing)?)\b|\bwon t\b")
IS_RENEWED = re.compile(r"\b(won|closedwon|renewed|signed|booked)\b")
STILL_OPEN = re.compile(r"\b(yet|to be|awaiting|pending|expected|due|not signed|unsigned|not booked|decision|risk)\b")


AFTER_WON = re.compile(r"(\b(?:won|closedwon|renewed|signed|booked)\b.*?) (?:awaiting|pending) (?!.*\b(?:sign\w*|approval|decision|"
                       r"contract|confirmation|legal|review)\b)\w.*")      # "Closed Won - awaiting PO" is won


def renewal_outcome(stage):
    """"won", "lost" or "" (open, or a stage not known) for an opportunity's stage."""
    k = norm_key(stage)
    if k in ("closed", "complete", "completed", "closed completed"):
        return "won"
    if re.search(r"\b(not|never) yet\b|\bnot (been )?\w+ yet\b", k):
        return ""
    if NOT_RENEWED.search(k) and not re.search(r"\brisk\b", k):
        return "lost"
    k = AFTER_WON.sub(r"\1", k)
    return "won" if IS_RENEWED.search(k) and not STILL_OPEN.search(k) else ""


def basis_of(text):
    k = norm_key(text)
    if k in ("calendar", "calendar days", "days", "calendar day"):
        return "calendar"
    if k in ("business", "business days", "working", "working days", "business day"):
        return "business"
    return None


def load_contracts(path, labels=None):
    """Contracts from a CSV/XLSX export, every field as a value with its source."""
    rows, cols, unmatched = read_table(path, "contracts")
    name = os.path.basename(path)
    if rows and "account" not in cols:
        raise InputError(f"{name}: no account column (looked for: {', '.join(ALIASES['contracts']['account'])})")
    dates = [r.get(f, "") for r in rows for f in DATE_FIELDS]
    day_first = day_first_for(dates)
    out = []
    for r in rows:
        src = f"{name} row {r['_row']}"
        c = {"contract_id": r.get("contract_id") or f"row {r['_row']}", "account": r.get("account", ""),
             "account_id": r.get("account_id", ""), "owner": r.get("owner", ""), "status_text": r.get("status", ""),
             "documents": [x.strip() for x in re.split(r"[;|]", r.get("documents", "")) if x.strip()],
             "fields": {}, "sources": [name], "conflicts": []}
        for f in CSV_FIELDS:
            if f not in cols:
                c["fields"][f] = missing("not assessed", name, f"no {f} column in {name}")
                continue
            text = r.get(f, "")
            if text == "":
                c["fields"][f] = missing("not found", src, f"blank in {name}")
                continue
            extra = {}
            if f in DATE_FIELDS:
                v = to_date(text, day_first)
            elif f in ("notice_days", "term_months"):
                v, why, extra = duration_value(f, text)
                if v is None:
                    c["fields"][f] = missing("not assessed", src, why)
                    continue
            elif f in NUM_FIELDS:
                v = to_num(text)
                if f in ("annual_value", "renewal_price", "commitment") and money_currency(text):
                    extra = {"currency": money_currency(text)}
            elif f == "auto_renew":
                v = to_bool(text)
            elif f == "notice_basis":
                v = basis_of(text)
            else:
                v = text.upper() if f == "currency" else text
            if v is None:
                c["fields"][f] = missing("not assessed", src, f"unreadable value '{text}'")
            else:
                c["fields"][f] = found(v, src, **extra)
        c["renews"] = r.get("renews_contract", "")
        c["product"] = r.get("product", "")
        c["pricing_model"] = r.get("pricing_model", "")
        c["commitment_period"] = r.get("commitment_period", "")
        c["_raw"] = r["_raw"]
        out.append(c)
    return out, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched,
                 "raw": rows, **date_note(dates)}


def duration_value(field, text):
    """(value, why not, extras) for a notice period (days) or a term (months)."""
    d = parse_duration(text)
    if d is None:
        return None, f"unreadable value '{text}' (units read: days, business days, weeks, months, years)", {}
    n, unit = d
    if field == "term_months":
        if unit in ("days", "business_days", "calendar_days"):
            return None, f"term '{text}' is in days or weeks; give it in months", {}
        if not 0 < n <= MAX_TERM_MONTHS:
            return None, f"implausible term '{text}'", {}
        return n, "", {}
    return notice_value(n, unit, text)


def notice_value(n, unit, text):
    if n < 0:
        return None, f"negative notice period '{text}'", {}
    if (n * 31 if unit == "months" else n) > MAX_NOTICE_DAYS:
        return None, f"implausible notice period '{text}' (over 10 years)", {}
    if unit == "months":
        return n, "", {"unit": "months", "display": f"{fmt_value(n)} months"}
    if unit == "business_days":
        return n, "", {"basis": "business"}
    if unit == "calendar_days":
        return n, "", {"basis": "calendar"}
    return n, "", {}


# ---------------------------------------------------------------- revops-contract-extract fields.json

DOC_FIELDS = {"renewal_date": "renewal_date", "end_date": "end_date", "start_date": "start_date",
              "term_length": "term_months", "auto_renewal": "auto_renew", "notice_period": "notice_days",
              "price_uplift_cap": "uplift_cap_pct", "arr": "annual_value", "price_escalator": "escalator_pct",
              "usage_commitment": "commitment"}
DOC_OPTIONAL = {"price_escalator", "usage_commitment"}   # newer doc-extract fields: an older fields.json lacks them
RANK = {"exact-label": 0, "": 0, "pattern": 1, "weak": 2}


def doc_value(field, raw):
    """A doc-extract value as this skill's type, or None."""
    if field in DATE_FIELDS:
        return to_date(raw) if isinstance(raw, str) else None
    if field == "auto_renew":
        return raw if isinstance(raw, bool) else None
    if isinstance(raw, bool):
        return None
    return to_num(raw) if isinstance(raw, str) else float(raw) if isinstance(raw, (int, float)) else None


def doc_candidate(field, c, doc):
    v = doc_value(field, c.get("value"))
    src = f"{doc} p.{c.get('page', '?')}" + (f", {c['confidence']}" if c.get("confidence") else "")
    return v, src


def fields_files(path):
    if os.path.isfile(path):
        return [path]
    out = []
    for root, dirs, files in os.walk(path):
        dirs.sort()
        if "fields.json" in files:
            out.append(os.path.join(root, "fields.json"))
    return sorted(out)


def load_doc_extract(path):
    """One record per fields.json: this skill's fields with page citations, confidence, flags and conflicts."""
    if not os.path.exists(path):
        raise InputError(f"{os.path.basename(path)}: not found")
    docs = []
    for fp in fields_files(path):
        try:
            with open(fp, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"{os.path.basename(os.path.dirname(fp))}/fields.json: not readable JSON ({e})")
        if not isinstance(data, dict) or not isinstance(data.get("fields"), list):
            raise InputError(f"{os.path.basename(os.path.dirname(fp))}/fields.json: not a revops-contract-extract fields file")
        doc = (data.get("document") or {}).get("name") or os.path.basename(os.path.dirname(fp))
        folder = os.path.basename(os.path.dirname(fp))
        by = {f.get("name"): f for f in data["fields"] if isinstance(f, dict)}
        out = {"doc": doc, "folder": folder, "fields": {}, "texts": [], "notes": [],
               "ignored_lines": data.get("ignored_on_instruction_like_lines") or 0}
        cust = by.get("customer_name") or {}
        out["account"] = cust.get("value") if cust.get("status") == "found" and isinstance(cust.get("value"), str) else ""
        for f in data["fields"]:
            if isinstance(f, dict) and isinstance(f.get("text"), str):
                out["texts"].append((f.get("name", ""), f["text"]))
        for dname, field in DOC_FIELDS.items():
            f = by.get(dname)
            if f is None and dname in DOC_OPTIONAL:
                continue
            if f is None:
                out["fields"][field] = missing("not assessed", doc, f"{dname} not in {doc}'s fields.json")
                continue
            if f.get("status") != "found":
                st = f.get("status") if f.get("status") in ("not found", "not assessed") else "not assessed"
                out["fields"][field] = missing(st, doc, f.get("note") or f"{dname} {st} in {doc}")
                continue
            flags = [x for x in (f.get("flags") or []) if isinstance(x, str)]
            if field in ("annual_value", "commitment") and any(x.startswith("per_unit") for x in flags):
                out["fields"][field] = missing("not assessed", doc, f"a per-unit price in {doc} p.{f.get('page', '?')}, "
                                               "not an annual amount")
                continue
            if any(x.startswith("ambiguous") for x in flags):
                out["fields"][field] = missing("not assessed", doc, f"two readings in {doc} p.{f.get('page', '?')}: "
                                               + "; ".join(flags))
                continue
            v, src = doc_candidate(field, f, doc)
            if v is None:
                out["fields"][field] = missing("not assessed", doc, f"unreadable value {f.get('value')!r} in {doc}")
                continue
            unit_extra = {}
            if field == "notice_days":
                nv, why, unit_extra = notice_value(v, "months" if f.get("unit") == "months" else "days",
                                                   f.get("value"))
                if nv is None:
                    out["fields"][field] = missing("not assessed", doc, why)
                    continue
            if field == "term_months" and not 0 < v <= MAX_TERM_MONTHS:
                out["fields"][field] = missing("not assessed", doc, f"implausible term {f.get('value')!r} in {doc}")
                continue
            val = found(v, src, f.get("confidence", ""), flags, f.get("note", ""))
            val.update({k: x for k, x in unit_extra.items() if k != "basis"})
            val["check_note"] = bool(f.get("note"))
            if field == "notice_days":
                val["basis"] = "business" if f.get("unit") == "business_days" else "calendar"
                out["fields"]["notice_basis"] = found(val["basis"], src, f.get("confidence", ""))
            if field == "annual_value" and f.get("currency"):
                out["fields"]["currency"] = found(str(f["currency"]).upper(), src, f.get("confidence", ""))
            others = []
            def unit_of(x):
                return {"business_days": "business days", "months": "months"}.get(x.get("unit"), "days")

            for c in f.get("conflicts") or []:
                cv, csrc = doc_candidate(field, c, doc)
                if cv is None:
                    continue
                if field == "notice_days" and same(cv, v) and unit_of(c) != unit_of(f):
                    cv = f"{fmt_value(cv)} {unit_of(c)}"   # the same number in another unit is a different period
                if not same(cv, v):
                    others.append({"value": cv, "source": csrc, "confidence": c.get("confidence", ""),
                                   "flags": c.get("flags") or []})
            if others:
                shown = f"{fmt_value(v)} {unit_of(f)}" if field == "notice_days" else v
                val = {"status": "conflict", "value": None, "source": doc, "confidence": "", "flags": flags,
                       "note": "", "candidates": [{"value": shown, "source": src, "confidence": val["confidence"],
                                                    "flags": flags}] + others}
            out["fields"][field] = val
        end = out["fields"].get("end_date")
        if end is not None and end["status"] in ("not found", "not assessed"):
            for d in data.get("derived") or []:
                if isinstance(d, dict) and d.get("name") == "end_date" and to_date(d.get("value")):
                    out["fields"]["end_date"] = {"status": "computed", "value": to_date(d["value"]),
                                                 "source": f"{doc}, from {' + '.join(d.get('from') or [])}",
                                                 "confidence": "", "flags": [],
                                                 "note": f"{d.get('method', 'derived')} ({doc})"}
                    changed = next((x for x in data["derived"] if isinstance(x, dict) and
                                    x.get("name") == "end_date_as_amended" and to_date(x.get("value"))), None)
                    if changed is not None:
                        # Both dates are shown: an amendment nobody has confirmed as signed does not move the renewal.
                        out["fields"]["end_date"]["note"] += f"; {changed['value']} if the amendment is signed"
                        out["fields"]["end_date"]["amended_to"] = (f"end_date {d['value']} under the original terms, "
                                                                   f"{changed['value']} under the amendment; "
                                                                   "confirm it is signed")
                        out["notes"].append(f"{doc}: the end date is {d['value']} under the original terms and "
                                            f"{changed['value']} under the amendment; confirm it is signed")
        for dv in data.get("deleted_values") or []:
            if isinstance(dv, dict) and dv.get("field") in DOC_FIELDS:
                out["notes"].append(f"{doc} p.{dv.get('page', '?')}: a tracked deletion struck {dv.get('display')} "
                                    f"from {DOC_FIELDS[dv['field']]}")
        docs.append(out)
    return docs


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 1e-6
    if isinstance(a, str) and isinstance(b, str):
        return norm_key(a) == norm_key(b)
    return a == b


MERGED = CSV_FIELDS


def merge_field(values):
    """One value from several sources. Two different values make a conflict: every candidate is kept."""
    cands = []
    for v in values:
        if v is None:
            continue
        if v["status"] == "conflict":
            cands += v["candidates"]
        elif usable(v):
            cands.append({"value": v.get("display") or v["value"], "source": v["source"], "confidence": v.get("confidence", ""),
                          "flags": v.get("flags") or [], "_v": v})
    if cands:
        distinct = []
        for c in cands:
            if not any(same(c["value"], d["value"]) for d in distinct):
                distinct.append(c)
        if len(distinct) > 1:
            return {"status": "conflict", "value": None, "source": "", "confidence": "", "flags": [], "note": "",
                    "candidates": [{k: c[k] for k in ("value", "source", "confidence", "flags")} for c in cands]}
        whole = [c["_v"] for c in cands if "_v" in c]
        if whole:
            best = sorted(whole, key=lambda v: (v["status"] == "computed", RANK.get(v.get("confidence", ""), 1)))[0]
            best = dict(best)
            if len(cands) > 1:
                best["also"] = [c["source"] for c in cands if c["source"] != best["source"]]
            return best
        c = cands[0]
        return found(c["value"], c["source"], c["confidence"], c["flags"])
    vs = [v for v in values if v is not None]
    if not vs:
        return missing("not assessed", "", "no source")
    st = "not found" if any(v["status"] == "not found" for v in vs) else "not assessed"
    return missing(st, "", "; ".join(dict.fromkeys(v["note"] for v in vs if v.get("note"))))


def merge_documents(contracts, docs):
    """Attach each document to its contract (the contracts file's documents column, else the only contract for that
    account); documents left over make one contract per customer. Values are merged, never chosen between."""
    taken = set()
    attached = defaultdict(list)
    for i, c in enumerate(contracts):
        want = {norm_key(x) for x in c["documents"]}
        for j, d in enumerate(docs):
            if want & {norm_key(d["folder"]), norm_key(d["doc"]), norm_key(os.path.splitext(d["doc"])[0])}:
                attached[i].append(j)
                taken.add(j)
    by_acct = defaultdict(list)
    for i, c in enumerate(contracts):
        by_acct[norm_key(c["account"])].append(i)
    left = []
    for j, d in enumerate(docs):
        if j in taken:
            continue
        hits = by_acct.get(norm_key(d["account"])) if d["account"] else None
        if hits and len(hits) == 1:
            attached[hits[0]].append(j)
            d["matched_by"] = "account name"
        else:
            left.append(j)
    out = []
    for i, c in enumerate(contracts):
        js = attached.get(i, [])
        out.append(merge_into(c, [docs[j] for j in js]) if js else c)
    groups = defaultdict(list)
    for j in left:
        d = docs[j]
        groups[norm_key(d["account"]) if d["account"] else "doc:" + d["folder"]].append(d)
    for key in sorted(groups, key=lambda k: groups[k][0]["folder"]):
        ds = groups[key]
        base = {"contract_id": ds[0]["folder"], "account": ds[0]["account"] or f"not found ({ds[0]['doc']})",
                "account_id": "", "owner": "", "status_text": "", "documents": [], "fields": {}, "sources": [],
                "conflicts": []}
        out.append(merge_into(base, ds))
    return out


def merge_into(c, docs):
    c = dict(c)
    fields = {}
    for f in MERGED:
        vals = [c["fields"].get(f)] + [d["fields"].get(f) for d in docs]
        vals = [v for v in vals if v is not None]
        # a missing column in the contracts file says nothing about what the documents say
        if any(usable(v) or v["status"] == "conflict" for v in vals):
            vals = [v for v in vals if usable(v) or v["status"] == "conflict"]
        fields[f] = merge_field(vals)
        if f == "notice_days" and usable(fields[f]) and fields[f].get("basis") is None:
            b = [v.get("basis") for v in vals if usable(v) and v.get("basis")]
            if b:
                fields[f]["basis"] = b[0]
    c["fields"] = fields
    c["sources"] = list(c["sources"]) + [d["doc"] for d in docs]
    c["doc_notes"] = [n for d in docs for n in d["notes"]]
    c["matched_by"] = [d["doc"] + " by account name" for d in docs if d.get("matched_by")]
    return c


def conflicts(contracts):
    """Every field with more than one value: listed for a person to settle, never resolved here."""
    out = []
    for c in contracts:
        for f in MERGED:
            v = c["fields"].get(f)
            if v is not None and v["status"] == "conflict":
                out.append({"contract_id": c["contract_id"], "account": c["account"], "field": f,
                            "values": conflict_text(v)})
    return out


# ---------------------------------------------------------------- calendar

def bucket_of(days, cfg):
    if days < 0:
        return "Past renewal"
    for b in cfg["buckets"]:
        if days <= b:
            return f"T-{b}"
    return "Later"


def renewal_of(c):
    """(renewal date value, how it was found)."""
    f = c["fields"]
    rd, ed = f.get("renewal_date"), f.get("end_date")
    if rd is not None and rd["status"] == "conflict":
        return rd, "conflicting values"
    if usable(rd):
        return rd, f"renewal date ({rd['source']})" + (" computed" if rd["status"] == "computed" else "")
    if ed is not None and ed["status"] == "conflict":
        return ed, "conflicting values"
    if usable(ed):
        how = "computed: " + ed["note"] if ed["status"] == "computed" else f"end date ({ed['source']})"
        return ed, how
    sd, tm = f.get("start_date"), f.get("term_months")
    if usable(sd) and usable(tm) and float(tm["value"]).is_integer():
        try:
            d = term_end(sd["value"], int(tm["value"]))
        except (OverflowError, ValueError):
            return missing("not assessed", "", "start date + term falls outside the calendar"), ""
        v = {"status": "computed", "value": d, "source": f"{sd['source']}; {tm['source']}", "confidence": "",
             "flags": [], "note": "start date + term months - 1 day"}
        return v, "computed: start date + term months - 1 day (month end kept)"
    worst = [x for x in (rd, ed) if x is not None]
    status = "not found" if any(x["status"] == "not found" for x in worst) else "not assessed"
    notes = "; ".join(dict.fromkeys(x["note"] for x in worst if x.get("note")))
    return missing(status, "", "no renewal date, end date or start date + term" + (f": {notes}" if notes else "")), ""


def successor_of(c, all_contracts, renewal, cfg):
    """(successor id or None, near misses to confirm). A later contract renews this one when it names it
    (renews_contract), or when it starts within successor_gap_days of the renewal, isn't cancelled, is the same
    product (when products are given) and is worth at least successor_min_share of this one's annual value."""
    gap = dt.timedelta(days=cfg["successor_gap_days"])
    key = norm_key(c["account_id"] or c["account"])
    near = []
    for o in all_contracts:
        if o is c or norm_key(o["account_id"] or o["account"]) != key:
            continue
        ended = norm_key(o["status_text"]) in ENDED
        if o.get("renews") and norm_key(o["renews"]) == norm_key(c["contract_id"]) and not ended:
            return o["contract_id"], []
        s = o["fields"].get("start_date")
        o_ren = o.get("_renewal")
        if not (usable(s) and renewal - gap <= s["value"] <= renewal + gap and o_ren is not None and usable(o_ren)
                and o_ren["value"] > renewal):
            continue
        cv, ov = c["fields"].get("annual_value"), o["fields"].get("annual_value")
        why = []
        if ended:
            why.append(f"status {o['status_text']}")
        if c.get("product") and o.get("product") and norm_key(c["product"]) != norm_key(o["product"]):
            why.append("another product")
        if not (usable(cv) and usable(ov)):
            why.append("annual values missing")
        elif ov["value"] < cfg["successor_min_share"] * cv["value"]:
            why.append(f"worth {fmt_value(ov['value'])} against {fmt_value(cv['value'])}")
        if not why:
            return o["contract_id"], []
        near.append(f"{o['contract_id']} starts near the renewal but doesn't clearly renew it ({', '.join(why)}): "
                    "confirm status")
    return None, near


def calendar(contracts, as_of, cfg):
    """One row per contract, soonest renewal first."""
    for c in contracts:
        c["_renewal"], c["_renewal_how"] = renewal_of(c)
    # successor_of only looks at the same account's contracts: hand it those, in file order, instead of every
    # contract, so the search grows with the account's contracts rather than with the whole file squared
    by_account = {}
    for c in contracts:
        by_account.setdefault(norm_key(c["account_id"] or c["account"]), []).append(c)
    rows = []
    for c in contracts:
        f = c["fields"]
        ren, how = c["_renewal"], c["_renewal_how"]
        row = {"contract_id": c["contract_id"], "account": c["account"], "owner": c["owner"], "_c": c,
               "renewal_date": show(ren) if not usable(ren) else ren["value"].isoformat(),
               "renewal_date_source": how, "days_to_renewal": "", "bucket": "", "status": "open"}
        st = norm_key(c["status_text"])
        days = (ren["value"] - as_of).days if usable(ren) else None
        same_account = by_account[norm_key(c["account_id"] or c["account"])]
        succ, near = successor_of(c, same_account, ren["value"], cfg) if usable(ren) else (None, [])
        if st in RENEWED:
            row["status"] = "renewed (status column)"
        elif st in ENDED:
            row["status"] = f"ended (status column: {c['status_text']})"
        elif succ:
            row["status"] = f"renewed (successor {succ})"
        elif days is not None and days < 0:
            row["status"] = "past renewal: confirm status"
        if days is not None:
            row["days_to_renewal"] = days
            if row["status"] == "open" or row["status"].startswith("past renewal"):
                row["bucket"] = bucket_of(days, cfg)
        # notice deadline
        nd, nb, ar = f.get("notice_days"), f.get("notice_basis"), f.get("auto_renew")
        row["auto_renew"] = show(ar)
        row["notice_days"] = show(nd)
        checks = []
        basis, assumed = None, False
        if usable(nb):
            basis = nb["value"]
            if usable(nd) and (nd.get("basis") and nd["basis"] != basis or nd.get("unit") == "months" and
                               basis == "business"):
                basis = "conflict"
        elif nb is not None and nb["status"] == "conflict":
            basis = "conflict"
        elif usable(nd):
            basis = nd.get("basis") or "calendar"
            assumed = not nd.get("basis") and nd.get("unit") != "months"
        row["notice_basis"] = basis or show(nb)
        row["notice_deadline"], row["days_to_deadline"] = "", ""
        if nd is not None and nd["status"] == "conflict" or basis == "conflict" or (ren["status"] == "conflict"):
            row["deadline_status"] = "not assessed: conflicting values"
        elif not usable(nd):
            row["deadline_status"] = f"{nd['status']}: notice period ({nd.get('note') or 'no value'})" if nd else \
                "not assessed: no notice period"
        elif basis == "business":
            row["deadline_status"] = "not computed: business days, count with the contract's calendar"
        elif not usable(ren):
            row["deadline_status"] = "not assessed: no renewal date"
        else:
            dl = add_months(ren["value"], -int(nd["value"])) if nd.get("unit") == "months" else \
                ren["value"] - dt.timedelta(days=int(round(nd["value"])))
            row["notice_deadline"] = dl.isoformat()
            row["deadline_status"] = BASIS_UNKNOWN if assumed else "computed"
            row["days_to_deadline"] = (dl - as_of).days
        for k in ("annual_value", "currency", "uplift_cap_pct", "renewal_price"):
            row[k] = show(f.get(k))
        if usable(f.get("annual_value")) and not usable(f.get("currency")):
            row["currency"] = f["annual_value"].get("currency") or ""
        for k in ("renewal_date", "end_date", "auto_renew", "notice_days", "notice_basis", "annual_value",
                  "uplift_cap_pct", "renewal_price"):
            checks += check_note(f.get(k), k)
        if ren is not None and ren["status"] == "computed":
            checks += [x for x in check_note(f.get("start_date"), "start_date") + check_note(f.get("term_months"),
                                                                                        "term_months")]
        if st and st not in RENEWED | ENDED | {"active", "open"}:
            checks.append(f"status '{c['status_text']}' not read as renewed or ended")
        if row["status"] == "open":
            checks = passed_note(row, f) + checks
        elif row["status"].startswith("past renewal") and row["days_to_deadline"] != "":
            checks.insert(0, f"renewal date and notice deadline both passed (deadline {-row['days_to_deadline']} "
                             "days ago): confirm status")
        row["checks"] = "; ".join(dict.fromkeys(checks + near))
        row["sources"] = "; ".join(dict.fromkeys(c["sources"]))
        rows.append(row)
    rows.sort(key=lambda r: (not (is_open(r) or r["status"].startswith("past renewal")), r["days_to_renewal"] == "",
                             r["days_to_renewal"] if r["days_to_renewal"] != "" else 0, r["account"], r["contract_id"]))
    return rows


CALENDAR_COLS = ["contract_id", "account", "owner", "status", "renewal_date", "renewal_date_source", "days_to_renewal",
                 "bucket", "auto_renew", "notice_days", "notice_basis", "notice_deadline", "deadline_status",
                 "days_to_deadline", "annual_value", "currency", "uplift_cap_pct", "renewal_price", "checks", "sources"]


BASIS_UNKNOWN = "computed: latest possible if calendar days; earlier if business days"


def passed_note(row, f):
    """An open contract whose notice deadline (or its rough business-day reading) is already behind the as-of date."""
    d = row["days_to_deadline"]
    if d != "" and d < 0:
        return [f"notice deadline passed {-d} days ago" + (" (latest possible date)" if row["deadline_status"] ==
                                                           BASIS_UNKNOWN else "")]
    biz, left = rough_business(row, f)
    if biz is not None and left < 0:
        return [f"business-day notice deadline roughly {biz.isoformat()} has probably passed ({-left} days ago; "
                "holidays ignored): count it"]
    return []


def rough_business(row, f):
    """(rough deadline, days left) for business-day notice with a renewal date: notice days x 7/5 back, rounded up,
    holidays ignored. (None, None) otherwise."""
    if not (row["deadline_status"].startswith("not computed: business days") and row["days_to_renewal"] != ""):
        return None, None
    ren = dt.date.fromisoformat(row["renewal_date"])
    biz = business_guess(ren, f["notice_days"]["value"])
    return biz, row["days_to_renewal"] - (ren - biz).days


def business_guess(renewal, n):
    """Deadline if the notice were n business days: n x 7/5 calendar days back, rounded up, holidays ignored."""
    return renewal - dt.timedelta(days=math.ceil(n * 7 / 5))


def is_open(row):
    return row["status"] == "open"


def traps(rows, cfg):
    """Auto-renewing open contracts whose notice deadline is within the window or already passed."""
    out, by_hand = [], []
    win = cfg["trap_window_days"]
    for r in rows:
        if not is_open(r):
            continue
        base = {"contract_id": r["contract_id"], "account": r["account"], "owner": r["owner"],
                "renewal_date": r["renewal_date"], "days_to_renewal": r["days_to_renewal"],
                "annual_value": r["annual_value"], "currency": r["currency"]}
        biz = as_of = None
        if r["deadline_status"].startswith("not computed: business days"):
            n = r["_c"]["fields"]["notice_days"]["value"]
            why = f"{fmt_value(n)} business days' notice: count back from the renewal date with the contract's calendar"
            if r["days_to_renewal"] != "":
                ren = dt.date.fromisoformat(r["renewal_date"])
                as_of = ren - dt.timedelta(days=r["days_to_renewal"])
                biz = business_guess(ren, n)
                why += f" (roughly {biz.isoformat()}: {fmt_value(n)} x 7/5 calendar days, rounded up, holidays ignored)"
            by_hand.append({**base, "why": why + ("" if r["auto_renew"] == "yes" else f"; auto-renew: {r['auto_renew']}")})
            if r["auto_renew"] == "yes" and biz is not None and (biz - as_of).days <= win:
                bd = (biz - as_of).days
                when = f"passed {-bd} days ago" if bd < 0 else f"in {bd} days"
                out.append({**base, "trap": "At risk if business days", "notice_deadline": "", "days_to_deadline": "",
                            "_sort": bd,
                            "what": f"{fmt_value(n)} business days' notice: the deadline is roughly {biz.isoformat()} "
                                    f"({when}; notice days x 7/5, rounded up, holidays ignored); count it exactly with "
                                    "the contract's calendar"})
            continue
        if r["deadline_status"] == BASIS_UNKNOWN:
            n = r["_c"]["fields"]["notice_days"]["value"]
            ren = dt.date.fromisoformat(r["renewal_date"])
            as_of = ren - dt.timedelta(days=r["days_to_renewal"])
            biz = business_guess(ren, n)
            by_hand.append({**base, "why": f"notice basis not stated: {fmt_value(n)} calendar days gives "
                                           f"{r['notice_deadline']}, the latest possible date; {fmt_value(n)} business "
                                           f"days would be about {biz.isoformat()} ({fmt_value(n)} x 7/5 calendar days, "
                                           "rounded up, holidays ignored). Read the contract's notice clause"
                                           + ("" if r["auto_renew"] == "yes" else f"; auto-renew: {r['auto_renew']}")})
        if r["auto_renew"] == "no":
            continue
        horizon = max(cfg["buckets"][-1], cfg["notice_horizon_days"])
        no_notice = "notice period" in r["deadline_status"] and r["days_to_renewal"] != "" \
            and r["days_to_renewal"] <= horizon
        if r["auto_renew"] != "yes":   # auto-renew not found, not assessed or in conflict
            d = r["days_to_deadline"]
            if no_notice:
                by_hand.append({**base, "why": "notice period " + r["deadline_status"].split(":")[0] +
                                               f" and auto-renew {r['auto_renew'].split(' (')[0]}: if it renews on its "
                                               "own, any notice may already be due; read the contract's renewal clause"})
            elif r["deadline_status"].startswith("computed") and d <= win:
                by_hand.append({**base, "why": f"auto-renew {r['auto_renew'].split(' (')[0]}: if it renews on its own, "
                                               f"the notice deadline {'passed' if d < 0 else 'is'} {r['notice_deadline']}"})
            continue
        if r["deadline_status"].startswith("computed"):
            d = r["days_to_deadline"]
            note = "; notice basis not stated: this is the latest possible date, earlier if business days" \
                if biz else ""
            if d < 0:
                out.append({**base, "trap": "Missed window", "notice_deadline": r["notice_deadline"],
                            "days_to_deadline": d,
                            "what": f"the notice deadline passed {-d} days ago; it renews on {r['renewal_date']} "
                                    "unless the contract allows otherwise" + note})
            elif d <= win:
                out.append({**base, "trap": "Deadline close", "notice_deadline": r["notice_deadline"],
                            "days_to_deadline": d,
                            "what": ("notice is due today" if d == 0 else f"notice is due in {d} days") + note})
            elif biz is not None and (biz - as_of).days <= win:
                bd = (biz - as_of).days
                when = f"passed {-bd} days ago" if bd < 0 else f"in {bd} days"
                out.append({**base, "trap": "At risk if business days", "notice_deadline": r["notice_deadline"],
                            "days_to_deadline": d,
                            "what": f"the notice basis is not stated; if it is business days the deadline is about "
                                    f"{biz.isoformat()} ({when}; notice days x 7/5, rounded up, holidays ignored)"})
        elif r["deadline_status"] == "not assessed: conflicting values":
            by_hand.append({**base, "why": "conflicting values for the renewal date or notice period"})
        elif no_notice:
            by_hand.append({**base, "why": "notice period " + r["deadline_status"].split(":")[0] +
                                           ": read the contract's renewal clause"})
    for x in out:
        x.setdefault("_sort", x["days_to_deadline"])
    out.sort(key=lambda x: (x["_sort"], x["account"]))
    return {"traps": out, "count_by_hand": by_hand}


def missed_windows(rows):
    """Open contracts (not renewed or cancelled) whose notice deadline has passed while the renewal date has not,
    whatever their auto-renew value; soonest renewal first."""
    out = [r for r in rows if is_open(r) and r["days_to_deadline"] != "" and r["days_to_deadline"] < 0
           and r["days_to_renewal"] != "" and r["days_to_renewal"] >= 0]
    return sorted(out, key=lambda r: (r["days_to_renewal"], r["account"], r["contract_id"]))


def notices_due(rows, cfg):
    """Open contracts whose notice deadline falls within notice_soon_days (today included); soonest first."""
    n = cfg["notice_soon_days"]
    out = [r for r in rows if is_open(r) and r["days_to_deadline"] != "" and 0 <= r["days_to_deadline"] <= n]
    return sorted(out, key=lambda r: (r["days_to_deadline"], r["account"], r["contract_id"]))


# ---------------------------------------------------------------- uplift

def uplift(rows, cfg):
    """Contractual cap vs planned renewal price, per open contract; ARR at stake per bucket and currency."""
    out, stake = [], {}
    tol = float(cfg["uplift_tolerance_pct"])
    for r in rows:
        if not (is_open(r) or r["status"].startswith("past renewal")):
            continue
        f = r["_c"]["fields"]
        cur, plan, cap = f.get("annual_value"), f.get("renewal_price"), f.get("uplift_cap_pct")
        esc = f.get("escalator_pct")
        cur_ccy = r["currency"] or ""
        row = {"contract_id": r["contract_id"], "account": r["account"], "owner": r["owner"],
               "renewal_date": r["renewal_date"], "bucket": r["bucket"], "currency": cur_ccy,
               "annual_value": show(cur), "renewal_price": show(plan), "uplift_pct": "", "uplift_cap_pct": show(cap),
               "escalator_pct": esc["value"] if usable(esc) else "",
               "flag": "", "over_cap_amount": "", "allowed_uplift_amount": "", "short_of_escalator_amount": "",
               "cap_source": "; ".join(x["source"] for x in (cap, esc) if usable(x)), "checks": ""}
        checks = check_note(cap, "uplift_cap_pct") + check_note(plan, "renewal_price") + check_note(esc, "escalator_pct")
        if esc is not None and esc["status"] == "conflict":
            checks.append("conflicting values for the escalator: not used")
        if usable(cur) and usable(cap):
            row["allowed_uplift_amount"] = round(cur["value"] * cap["value"] / 100, 2)
        col = f.get("currency")
        ccys = sorted({x for x in (col["value"] if usable(col) else None, (cur or {}).get("currency"),
                                   (plan or {}).get("currency")) if x})
        if not usable(cur):
            row["flag"] = why_not(cur, "annual value")
        elif not usable(plan):
            row["flag"] = why_not(plan, "planned renewal price")
        elif len(ccys) > 1:
            row["flag"] = f"not assessed: currency mismatch ({' vs '.join(ccys)})"
            row["allowed_uplift_amount"] = row["allowed_uplift_amount"] if usable(col) else ""
        else:
            pct = (plan["value"] / cur["value"] - 1) * 100 if cur["value"] else None
            row["uplift_pct"] = round(pct, 2) if pct is not None else ""
            if pct is None:
                row["flag"] = "not assessed: annual value is 0"
            elif usable(esc) and pct < esc["value"] - tol:
                # an escalator is a required increase: a quote below it leaves money the contract already gives
                row["flag"] = "Below escalator"
                row["short_of_escalator_amount"] = round(cur["value"] * (1 + esc["value"] / 100) - plan["value"], 2)
            elif not usable(cap):
                row["flag"] = why_not(cap, "uplift cap")
            elif pct > cap["value"] + tol:
                row["flag"] = "Over cap"
                row["over_cap_amount"] = round(plan["value"] - cur["value"] * (1 + cap["value"] / 100), 2)
            elif pct <= tol and cap["value"] > 0:
                row["flag"] = "Uplift not applied"
            else:
                row["flag"] = "Within cap"
        row["checks"] = "; ".join(dict.fromkeys(checks))
        out.append(row)
        if r["bucket"] and usable(cur):
            k = (r["bucket"], cur_ccy)
            s = stake.setdefault(k, {"bucket": r["bucket"], "currency": cur_ccy, "contracts": 0, "annual_value": 0.0,
                                     "allowed_uplift": 0.0, "allowed_contracts": 0, "planned": 0.0, "planned_contracts": 0})
            s["contracts"] += 1
            s["annual_value"] += cur["value"]
            if row["allowed_uplift_amount"] != "":
                s["allowed_uplift"] += row["allowed_uplift_amount"]
                s["allowed_contracts"] += 1
            if usable(plan):
                s["planned"] += plan["value"]
                s["planned_contracts"] += 1
    order = ["Past renewal"] + [f"T-{b}" for b in cfg["buckets"]] + ["Later"]
    at = sorted(stake.values(), key=lambda s: (order.index(s["bucket"]), s["currency"]))
    for s in at:
        for k in ("annual_value", "allowed_uplift", "planned"):
            s[k] = round(s[k], 2)
    return {"rows": out, "at_stake": at}


def why_not(v, what):
    if v is None:
        return f"not assessed: {what}"
    if v["status"] == "conflict":
        return f"not assessed: conflicting values for {what}"
    return f"{v['status']}: {what}" + (f" ({v['note']})" if v.get("note") else "")


UPLIFT_COLS = ["contract_id", "account", "owner", "renewal_date", "bucket", "currency", "annual_value", "renewal_price",
               "uplift_pct", "uplift_cap_pct", "escalator_pct", "flag", "over_cap_amount", "allowed_uplift_amount",
               "short_of_escalator_amount", "cap_source", "checks"]


# ---------------------------------------------------------------- usage commitments

def load_usage(path):
    """Metered usage per account (or contract) and month, in the commitment's unit (money or credits). Daily rows add
    up into their month."""
    rows, cols, unmatched = read_table(path, "usage")
    name = os.path.basename(path)
    for need in ("month", "consumed"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (looked for: {', '.join(ALIASES['usage'][need])})")
    if rows and not ({"account", "contract_id"} & cols):
        raise InputError(f"{name}: no account or contract_id column")
    out, bad = defaultdict(float), 0
    dates = [r.get("month", "") for r in rows]
    day_first = day_first_for(dates)
    for r in rows:
        m, v = to_date(r.get("month", ""), day_first), to_num(r.get("consumed", ""))
        if m is None or v is None or v < 0:
            bad += 1
            continue
        key = ("contract", r["contract_id"]) if r.get("contract_id") else ("account", norm_key(r.get("account", "")))
        out[(key, dt.date(m.year, m.month, 1))] += v
    return out, {"file": name, "rows": len(rows), "unreadable_rows": bad, "columns": sorted(cols),
                 "not_matched": unmatched, "raw": rows,
                  **date_note(dates)}


USAGE_COLS = ["contract_id", "account", "owner", "renewal_date", "currency", "pricing", "commitment", "consumed",
              "consumed_pct", "term_elapsed_pct", "burn_ratio", "daily_rate", "projected_run_out", "flag", "what",
              "commitment_period", "period_start", "period_end"]
NO_PERIOD = "term (whole term: no commitment period given)"


def period_kind(text):
    """term, annual or monthly from a commitment-period cell ("" when blank, None when unreadable); the same words
    revops-billing-collections reads."""
    k = norm_key(text)
    if k in ("term", "contract", "whole term", "full term", "total", ""):
        return "term" if k else ""
    if k in ("annual", "annually", "yearly", "year", "per year", "12 months"):
        return "annual"
    if k in ("monthly", "month", "per month"):
        return "monthly"
    return None


def grant_period(c, start, ren, m):
    """(label, first day, day after the last, problem) of the commitment period holding month m: the contract year
    when the commitment is granted a year at a time (wiki commitment-burn-rate: measure against the current year's
    grant), else the whole term from start to renewal date. A monthly minimum or an unreadable period is not
    assessed, as in revops-billing-collections."""
    raw = c.get("commitment_period", "") or ""
    kind = period_kind(raw)
    if kind is None:
        return "", None, None, (f"not assessed: commitment period '{raw.strip()}' is not term, annual or monthly")
    if kind == "monthly":
        return "monthly", None, None, ("not assessed: a monthly minimum resets each month, so there is no grant to "
                                       "burn over a year or a term")
    if kind == "annual":
        k = 0
        while add_months(start, 12 * (k + 1)) <= m:
            k += 1
        return "annual", add_months(start, 12 * k), min(add_months(start, 12 * (k + 1)), ren), None
    return ("term" if kind else NO_PERIOD), start, ren, None


def usage_burn(rows, usage, as_of, cfg):
    """Commitment burn per open contract: (consumed / committed) / (days elapsed / days in term), with the run-out date
    projected from the last burn_window_months of usage. Fast burn or a run-out before the renewal opens an early
    renewal; slow burn puts the renewal's size at risk; pay-as-you-go has no commitment to burn."""
    if usage is None:
        return {"status": "not assessed: " + absent("--usage", "no usage file (give --usage to check commitment burn)"), "rows": []}
    out = []
    win = cfg["burn_window_months"]
    for r in rows:
        if not is_open(r):
            continue
        c, f = r["_c"], r["_c"]["fields"]
        model = norm_key(c.get("pricing_model", ""))
        months = {m: v for (k, m), v in usage.items() if k == ("contract", r["contract_id"])} or \
            {m: v for (k, m), v in usage.items() if k == ("account", norm_key(r["account"]))}
        com = f.get("commitment")
        by_account = not any(k == ("contract", r["contract_id"]) for (k, _m) in usage)
        if not months and not usable(com):
            continue
        if model in ("seat", "seats", "per seat", "subscription", "flat"):
            continue
        row = {"contract_id": r["contract_id"], "account": r["account"], "owner": r["owner"],
               "renewal_date": r["renewal_date"], "currency": r["currency"] or "", "pricing": "",
               "commitment": show(com) if com is not None else "", "consumed": "", "consumed_pct": "",
               "term_elapsed_pct": "", "burn_ratio": "", "daily_rate": "", "projected_run_out": "", "flag": "",
               "what": "", "commitment_period": "", "period_start": "", "period_end": ""}
        through = max(months) if months else None
        if through is not None and through >= dt.date(as_of.year, as_of.month, 1):
            through = add_months(dt.date(as_of.year, as_of.month, 1), -1)   # whole months only
        recent = [m for m in sorted(months) if through and add_months(through, -win) < m <= through]
        days = sum(cal_mod.monthrange(m.year, m.month)[1] for m in recent)
        rate_d = sum(months[m] for m in recent) / days if days else None
        if not usable(com) and not (com and com["status"] == "not found") and "pay" not in model:
            row["flag"] = why_not(com, "commitment") + " (a blank commitment cell reads as pay as you go)"
            out.append(row)
            continue
        if not usable(com):
            row["pricing"] = "pay as you go"
            row["flag"] = "Pay as you go"
            prev = [m for m in sorted(months) if through and add_months(through, -2 * win) < m <= add_months(through, -win)]
            trend = ""
            if prev and recent and sum(months[m] for m in prev):
                ch = (sum(months[m] for m in recent) / sum(months[m] for m in prev) - 1) * 100
                trend = f"; the last {win} months are {ch:+.0f}% on the {win} before"
            row["what"] = f"no commitment to burn: watch the consumption trend{trend}"
            out.append(row)
            continue
        row["pricing"] = "usage commitment"
        start = f.get("start_date")
        twins = [x for x in rows if is_open(x) and norm_key(x["account"]) == norm_key(r["account"])
                 and usable(x["_c"]["fields"].get("commitment"))]
        if months and by_account and len(twins) > 1:
            row["flag"] = (f"not assessed: the usage file gives this account's usage, and it has {len(twins)} open "
                           "contracts with a commitment; add a contract_id column so usage is not counted twice")
            out.append(row)
            continue
        ren = dt.date.fromisoformat(r["renewal_date"]) if r["renewal_date"] else None
        if not months:
            row["flag"] = "not assessed: no usage rows for this account"
        elif not usable(start) or ren is None:
            row["flag"] = "not assessed: no " + ("start date" if not usable(start) else "renewal date") + \
                " to place the term"
        else:
            label, st, ren, problem = grant_period(c, start["value"], ren, through)
            row["commitment_period"] = label
            if problem:
                row["flag"] = problem
                out.append(row)
                continue
            yearly = label == "annual"
            first = min(m for (_k, m) in usage)
            lost = [x for x in month_range(dt.date(st.year, st.month, 1), through) if x < first]
            if yearly and lost:   # as revops-billing-collections: a grant year the file doesn't cover can't be burned
                row["flag"] = ("not assessed: the usage file does not cover " +
                               ", ".join(month_label(x) for x in lost[:3]) + (" ..." if len(lost) > 3 else "") +
                               " of the grant year")
                out.append(row)
                continue
            row.update({"period_start": st.isoformat(), "period_end": (ren - dt.timedelta(days=1)).isoformat()})
            end_through = min(add_months(through, 1) - dt.timedelta(days=1), as_of)
            used = sum(v for m, v in months.items() if dt.date(st.year, st.month, 1) <= m <= through)
            term_days, elapsed = (ren - st).days, (end_through - st).days + 1
            if term_days <= 0 or elapsed <= 0:
                row["flag"] = "not assessed: the usage does not fall inside the term"
            else:
                share_used, share_time = used / com["value"], elapsed / term_days
                ratio = round(share_used / share_time, 2)
                row.update({"consumed": round(used, 2), "consumed_pct": round(100 * share_used, 1),
                            "term_elapsed_pct": round(100 * share_time, 1), "burn_ratio": ratio,
                            "daily_rate": round(rate_d, 2) if rate_d else ""})
                run_out = None
                if used >= com["value"]:
                    row["flag"] = "Commitment used up"
                    grant = "year's grant" if yearly else "commitment"
                    row["what"] = (f"{round(100 * share_used)}% of the {grant} used with {round(100 * (1 - share_time))}% of the "
                                   f"{'grant year' if yearly else 'term'} left: overage now; open the early "
                                   "renewal with a bigger commitment")
                else:
                    if rate_d:
                        run_out = end_through + dt.timedelta(days=math.ceil((com["value"] - used) / rate_d))
                        row["projected_run_out"] = run_out.isoformat()
                    margin = cfg["burn_runout_margin_days"]
                    if ratio >= cfg["burn_fast"] or (run_out is not None and (ren - run_out).days > margin):
                        row["flag"] = "Early renewal"
                        row["what"] = (f"burn ratio {ratio}" + (f"; at the last {win} months' pace the commitment "
                                       f"runs out {run_out.isoformat()}, {(ren - run_out).days} days before the "
                                       + ("grant year ends" if yearly else "renewal") if run_out is not None and (ren - run_out).days > margin else "") +
                                       ": open an early renewal with a bigger commitment before it runs out")
                    elif ratio <= cfg["burn_slow"]:
                        row["flag"] = "Slow burn"
                        row["what"] = (f"burn ratio {ratio}: about {round(100 * (1 - min(1, ratio)))}% of the "
                                       "commitment may go unused; plan adoption now, the renewal may shrink"
                                       " (check rollover terms)")
                    else:
                        row["flag"] = "On pace"
                        row["what"] = f"burn ratio {ratio}"
        out.append(row)
    order = ["Commitment used up", "Early renewal", "Slow burn", "On pace", "Pay as you go"]
    out.sort(key=lambda x: (order.index(x["flag"]) if x["flag"] in order else len(order), x["renewal_date"] or "9",
                            x["account"]))
    return {"status": "assessed" if out else "no open contract has a commitment or usage rows", "rows": out}


# ---------------------------------------------------------------- contacts and champions

LEFT_WORDS = {"yes", "y", "true", "1", "left", "departed", "gone", "no longer at company", "left company", "former"}


def load_contacts(path):
    rows, cols, unmatched = read_table(path, "contacts")
    name = os.path.basename(path)
    if rows and "account" not in cols:
        raise InputError(f"{name}: no account column")
    dates = [r.get("last_activity", "") for r in rows]
    day_first = day_first_for(dates)
    for r in rows:
        r["_last"] = to_date(r.get("last_activity", ""), day_first)
        r["_left"] = norm_key(r.get("left", "")) in LEFT_WORDS
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows,
                  **date_note(dates)}


def is_champion_role(role, cfg):
    k = norm_key(role)
    return any(re.search(rf"\b{re.escape(norm_key(t))}\b", k) for t in cfg["champion_roles"] if norm_key(t))


def champion_flags(contacts, as_of, cfg):
    """Champions and sponsors who left, or show no activity for more than champion_inactive_days."""
    flags, unknown, by_acct = [], [], {}
    n = cfg["champion_inactive_days"]
    for r in contacts:
        if not is_champion_role(r.get("role", ""), cfg):
            continue
        acct = r.get("account", "")
        st = by_acct.setdefault(norm_key(acct), {"account": acct, "left": [], "inactive": [], "active": []})
        who = r.get("contact") or "(no name)"
        base = {"account": acct, "contact": who, "role": r.get("role", ""), "last_activity":
                r["_last"].isoformat() if r["_last"] else ""}
        days = (as_of - r["_last"]).days if r["_last"] else None
        if r["_left"]:
            flags.append({**base, "flag": "left", "days_inactive": days if days is not None else ""})
            st["left"].append(who)
        elif days is None:
            unknown.append({**base, "why": "no activity date"})
        elif days > n:
            flags.append({**base, "flag": "inactive", "days_inactive": days})
            st["inactive"].append(f"{who}, {days} days")
        else:
            st["active"].append(who)
    flags.sort(key=lambda f: (f["flag"] != "left", f["account"], f["contact"]))
    return {"flags": flags, "not_assessed": unknown, "by_account": by_acct}


# ---------------------------------------------------------------- health

SIGNALS = ("usage", "seat_utilisation", "support", "nps", "late_payment", "champion")
SIGNAL_NUMS = ("logins_30d", "logins_prev_30d", "seats_used", "seats_purchased", "open_tickets", "nps", "days_late")


def load_signals(path):
    rows, cols, unmatched = read_table(path, "signals")
    name = os.path.basename(path)
    if rows and "account" not in cols:
        raise InputError(f"{name}: no account column")
    dates = [r.get("date", "") for r in rows]
    day_first = day_first_for(dates)
    for r in rows:
        r["_date"] = to_date(r.get("date", ""), day_first)
        for k in SIGNAL_NUMS:
            r["_" + k] = to_num(r.get(k, ""))
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched,
                  "dated": "date" in cols, "raw": rows,
                  **date_note(dates)}


def signal_scores(r, cfg):
    """Each signal on 0-100, or None when its inputs are missing."""
    s = {}
    cur, prev = r.get("_logins_30d"), r.get("_logins_prev_30d")
    if cur is not None and prev is not None:
        s["usage"] = 100.0 if prev <= 0 and cur > 0 else 0.0 if prev <= 0 else min(1.0, cur / prev) * 100
    used, bought = r.get("_seats_used"), r.get("_seats_purchased")
    if used is not None and bought:
        s["seat_utilisation"] = min(1.0, max(0.0, used / bought)) * 100
    t = r.get("_open_tickets")
    if t is not None:
        lo, hi = cfg["support_tickets"]
        s["support"] = 100.0 if t <= lo else 70.0 if t <= hi else 30.0
    n = r.get("_nps")
    if n is not None:
        s["nps"] = 100.0 if n >= 9 else 60.0 if n >= 7 else 10.0
    late = r.get("_days_late")
    if late is not None:
        lo, hi = cfg["late_days"]
        s["late_payment"] = 100.0 if late <= lo else 50.0 if late <= hi else 10.0
    return s


def champion_score(st):
    if st is None:
        return None
    if st["left"]:
        return 0.0
    if st["active"]:
        return 100.0
    if st["inactive"]:
        return 40.0
    return None


def combine(scores, cfg):
    w = cfg["health_weights"]
    total = sum(w.values())
    have = {k: v for k, v in scores.items() if v is not None and w.get(k, 0) > 0}
    wsum = sum(w[k] for k in have)
    if not wsum:
        return None, 0.0, "not assessed: no signals"
    score = round(sum(w[k] * v for k, v in have.items()) / wsum, 1)
    cov = round(wsum / total, 3)
    if cov < cfg["health_min_coverage"]:
        band = f"not assessed: signals cover {cov:.0%} of the weight"
    else:
        band = "Green" if score >= cfg["health_green"] else "Yellow" if score >= cfg["health_red"] else "Red"
    return score, cov, band


def latest_signals(rows, as_of):
    """{account: the latest row on or before as_of}; undated rows count as current."""
    best = {}
    for r in rows:
        d = r["_date"]
        if d is not None and d > as_of:
            continue
        k = norm_key(r.get("account", ""))
        old = best.get(k)
        if old is None or (d or dt.date.min) >= (old["_date"] or dt.date.min):
            best[k] = r
    return best


NEW_BAND = "not scored: new account"


def new_accounts(rows, signal_dates, moves, as_of, cfg):
    """(accounts that have paid for fewer than backtest_min_tenure_months by their first ARR month in the movements, which
    get no score or band; {account: start} where only a recent first contract suggests it). The second keep their score:
    the contract may be a renewal of one the file doesn't show, and a hidden Red is worse than one to check."""
    def young(d):
        return add_months(d, cfg["backtest_min_tenure_months"]) > as_of
    first = {}
    for m in moves or []:
        if (m["starting"] or 0) > 0 or m["new"] > 0:
            d = (m["month"], (m["starting"] or 0) > 0)
            if m["key"] not in first or d[0] < first[m["key"]][0] or (d[0] == first[m["key"]][0] and d[1]):
                first[m["key"]] = d
    starts, renewed, maybe = defaultdict(list), set(), {}
    for r in rows:
        st = r["_c"]["fields"].get("start_date")
        k = norm_key(r["account"])
        starts[k].append(st["value"] if usable(st) else None)
        if r["_c"].get("renews"):
            renewed.add(k)
    # an upsell booked as "new" opens the movements of an old customer: an older contract or signal says so
    out = {k for k, (month, held) in first.items() if not held and young(month) and not any(
        d is not None and not young(d) for d in list(starts.get(k, ())) + list(signal_dates.get(k, ())))}
    for k, ds in starts.items():
        if k not in first and k not in renewed and None not in ds and young(min(ds)) and not any(
                not young(d) for d in signal_dates.get(k, ())):
            maybe[k] = min(ds)
    return out, maybe


def health(signal_rows, champ, as_of, cfg, new=()):
    """{account: {score, band, coverage, signals}} from each account's latest snapshot."""
    out = {}
    by_acct = (champ or {}).get("by_account", {})
    latest = latest_signals(signal_rows, as_of)
    keys = list(latest) + [k for k in by_acct if k not in latest]
    for k in keys:
        r = latest.get(k)
        sc = signal_scores(r, cfg) if r else {}
        sc["champion"] = champion_score(by_acct.get(k))
        score, cov, band = combine(sc, cfg)
        if k in new:
            score, band = None, NEW_BAND
        name = r.get("account") if r else by_acct[k]["account"]
        out[name] = {"score": score, "coverage": cov, "band": band, "as_of": r["_date"].isoformat()
                     if r and r["_date"] else "", "signals": {s: (round(sc[s], 1) if sc.get(s) is not None else None)
                                                             for s in SIGNALS}}
    return out


def at_risk(rows, hl, champ, cfg, reds=None, maybe_new=None, trust_bands=True):
    """Accounts that are red, or whose champion or sponsor left or went quiet; with the soonest open renewal."""
    by_acct = (champ or {}).get("by_account", {})
    soon = {}
    for r in rows:
        if is_open(r) or r["status"].startswith("past renewal"):
            soon.setdefault(norm_key(r["account"]), []).append(r)
    out = []
    names = {norm_key(a): a for a in hl}
    for k in sorted(set(names) | set(by_acct)):
        h = hl.get(names.get(k)) if k in names else None
        st = by_acct.get(k) or {"left": [], "inactive": []}
        reasons = []
        if h and h["band"] == "Red":
            since = (maybe_new or {}).get(k)
            reasons.append(f"health {h['score']} (red)" + (
                f"; first contract on file started {since.isoformat()}: if it is a new customer, the score means little yet"
                if since else ""))
        if st["left"] and cfg["champion_left_is_risk"]:
            reasons.append("champion left: " + ", ".join(st["left"]))
        if st["inactive"]:
            reasons.append("champion inactive: " + "; ".join(st["inactive"]))
        if not reasons or k not in soon:   # no open contract: nothing left to renew
            continue
        rs = sorted(soon[k], key=lambda r: (r["days_to_renewal"] == "", r["days_to_renewal"] or 0))
        first = rs[0] if rs else None
        vals = defaultdict(float)
        for r in rs:
            if isinstance(r["annual_value"], (int, float)):
                vals[r["currency"]] += r["annual_value"]
        then = [r["annual_value"] for r in rs if first and r["renewal_date"] == first["renewal_date"]
                and r["currency"] == first["currency"] and isinstance(r["annual_value"], (int, float))]
        acct = names.get(k) or st.get("account") or (first["account"] if first else k)
        band = h["band"] if h else "not assessed: no signals"
        # a single signal scoring under the red line (the champion's own score aside) counts as a kind of signal
        weak = [f"{s} {fmt_value(v)}" for s, v in ((h or {}).get("signals") or {}).items()
                if s != "champion" and v is not None and v < (reds or {}).get(k, cfg["health_red"])] \
            if band != "Red" or not trust_bands else []
        if weak:
            reasons.append("weak signal: " + ", ".join(weak))
        signals = bool(trust_bands and h and h["band"] == "Red") + bool(st["left"] and cfg["champion_left_is_risk"]) + \
            bool(st["inactive"]) + bool(weak)   # kinds of signal, not contacts: two quiet champions are one
        # a band the back-test says not to act on yet puts no account in "action" by itself; the low signals under it can
        if not trust_bands:
            signals += max(0, len(weak) - 1)
        act = (trust_bands and band in ("Red", "Yellow")) or bool(st["left"] and cfg["champion_left_is_risk"]) or signals >= 2
        out.append({"account": acct, "tier": "action" if act else "watch",
                    "health_score": h["score"] if h and h["score"] is not None else "",
                    "band": band, "coverage": h["coverage"] if h else "",
                    "reasons": "; ".join(reasons),
                    "renewal_date": first["renewal_date"] if first else "",
                    "days_to_renewal": first["days_to_renewal"] if first else "",
                    "bucket": first["bucket"] if first else "", "owner": first["owner"] if first else "",
                    "annual_value": (round(next(iter(vals.values())), 2) if len(vals) == 1 else
                                     "; ".join(f"{round(v, 2)} {c}" for c, v in sorted(vals.items()))),
                    "currency": next(iter(vals)) if len(vals) == 1 else "",
                    "signals": "; ".join(f"{s} {v}" for s, v in (h["signals"].items() if h else []) if v is not None),
                    "signals_date": h["as_of"] if h else "",
                    "notice_window": notice_window(first)})
        if len(vals) == 1 and then and abs(sum(then) - sum(vals.values())) >= 0.01:
            out[-1]["renewing_then"] = round(sum(then), 2)   # only part of the account's value renews on that date
    out.sort(key=lambda x: (x["tier"] != "action", x["days_to_renewal"] == "",
                            x["days_to_renewal"] if x["days_to_renewal"] != "" else 0, x["account"]))
    return out


AT_RISK_COLS = ["account", "health_score", "band", "coverage", "reasons", "renewal_date", "days_to_renewal", "bucket",
                "owner", "annual_value", "currency", "signals", "signals_date", "tier", "notice_window"]


def risk_value(r):
    """The account's annual value over all its open contracts, and how much of it renews on the date shown."""
    t, part = money(r["annual_value"], r["currency"]), r.get("renewing_then")
    return t if part is None else f"{t} ({money(part, r['currency'])} renews then)"


def notice_window(r):
    """Whether the customer can still give notice on the soonest renewal (the vendor's save work matters most there)."""
    if r is None or r["days_to_deadline"] == "":
        return "not computed" + (f" ({r['deadline_status'].split(':')[0]})" if r and r["deadline_status"] else "")
    d = r["days_to_deadline"]
    return f"passed {r['notice_deadline']}" if d < 0 else f"open until {r['notice_deadline']} ({plural(d, 'day')})"


# ---------------------------------------------------------------- wilson

def wilson(x, n, z=1.96):
    """95% Wilson score interval for x of n; None when n is 0."""
    if not n:
        return None
    p = x / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def rate(x, n, small):
    """{x, n, pct, low, high, small_sample} with the interval in percent."""
    w = wilson(x, n)
    return {"x": x, "n": n, "pct": round(100 * x / n, 1) if n else None,
            "low": round(100 * w[0], 1) if w else None, "high": round(100 * w[1], 1) if w else None,
            "small_sample": bool(n < small)}


def rate_text(r):
    if not r or not r["n"]:
        return "n=0"
    return f"{r['pct']}% ({r['x']} of {r['n']}; 95% CI {r['low']}-{r['high']}%" + \
        ("; small sample)" if r["small_sample"] else ")")


# ---------------------------------------------------------------- retention

WIKI_URL = "https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/"

def load_movements(path):
    rows, cols, unmatched = read_table(path, "movements")
    name = os.path.basename(path)
    for need in ("account", "month"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (looked for: {', '.join(ALIASES['movements'][need])})")
    out, bad, negative, signs = Moves(), 0, [], {"contraction": set(), "churn": set()}
    dates = [r.get("month", "") for r in rows]
    day_first = day_first_for(dates)
    for r in rows:
        m = to_date(r.get("month", ""), day_first)
        amounts = {k: to_num(r.get(k, "")) for k in ("new", "expansion", "contraction", "churn")}
        start = to_num(r.get("starting", "")) if r.get("starting", "") != "" else None
        if m is None or any(r.get(k, "") != "" and v is None for k, v in amounts.items()):
            bad += 1
            continue
        neg = [k for k in ("new", "expansion") if (amounts[k] or 0) < 0] + (["starting"] if (start or 0) < 0 else [])
        if neg:   # an increase written negative can't be read safely: left out, never flipped
            negative.append(f"{r.get('account', '')} {r.get('month', '')} ({', '.join(neg)})")
            continue
        for k in signs:
            if amounts[k]:
                signs[k].add(amounts[k] > 0)
        out.append({"account": r.get("account", ""), "key": norm_key(r.get("account", "")),
                    "currencies": row_currencies(r), "month": dt.date(m.year, m.month, 1), "starting": start,
                    **{k: abs(v or 0.0) for k, v in amounts.items()}, "churn_reason": r.get("churn_reason", ""),
                    "_raw": r["_raw"], "_row": r["_row"]})
    if negative:
        out.notes.append(f"{len(negative)} movement row(s) left out: a negative new, expansion or starting value "
                         "(write decreases as contraction or churn): " + "; ".join(negative[:5]) +
                         (f"; and {len(negative) - 5} more" if len(negative) > 5 else ""))
    for k, seen in signs.items():
        if len(seen) > 1:
            out.notes.append(f"{k} is written with both signs in {name}; every value is read as a decrease of its size")
    return out, {"file": name, "rows": len(rows), "unreadable_rows": bad, "columns": sorted(cols),
                 "not_matched": unmatched, "has_starting": "starting" in cols, "raw": rows, **date_note(dates)}


SHARED_SIGNS = {"$": {"USD", "CAD", "AUD", "NZD", "HKD", "SGD", "MXN", "BRL"}, "¥": {"JPY", "CNY"}}


def row_currencies(r):
    """Currencies a movement row states: its currency column, or the codes and signs in its amount cells. A bare $ or
    ¥ names several currencies, so it is kept as the sign and resolved against the contracts later."""
    col = str(r.get("currency", "") or "").strip()
    if col:
        return {money_currency(col) or col.upper()}
    out = set()
    for k in ("starting", "new", "expansion", "contraction", "churn"):
        t = str(r.get(k, "") or "").strip().strip("()").strip()
        c = money_currency(t)
        if c:
            out.add(c)
        else:
            out.update(sign for sign in SHARED_SIGNS if t.startswith(sign) or t.endswith(sign))
    return out


def retention_currency(moves, contracts):
    """(currency or None, why retention can't be added up or None, notes). The movements' own currency wins; with
    none stated, the contracts of the accounts in the movements decide. Two currencies are never added."""
    book = defaultdict(set)
    for c in contracts:
        cur, av = c["fields"].get("currency"), c["fields"].get("annual_value")
        ccy = cur["value"] if usable(cur) else (av.get("currency") if usable(av) else None)
        if ccy:
            for k in {norm_key(c["account"]), norm_key(c.get("account_id") or "")} - {""}:
                book[k].add(ccy)
    every = set().union(*book.values()) if book else set()

    def resolve(t):
        hit = every & SHARED_SIGNS.get(t, set())
        return next(iter(hit)) if len(hit) == 1 else t

    stated = {resolve(t) for m in moves for t in m.get("currencies", ())}
    accts = {m["key"] for m in moves}
    if len(stated) > 1:
        return None, (f"the movements mix currencies ({', '.join(sorted(stated))}): amounts in different currencies "
                      "are never added, so retention is not assessed; run it once per currency"), []
    if stated:
        ccy = next(iter(stated))
        if ccy in SHARED_SIGNS:
            named, all_of = sorted(every & SHARED_SIGNS[ccy]), sorted(every)
            listed = lambda xs, w: w.join([", ".join(xs[:-1])] * (len(xs) > 1) + xs[-1:])  # noqa: E731
            return ccy, None, [f"the movements are written in {ccy} and which currency {ccy} means is not stated" +
                               (f" (the contracts use {listed(all_of, ' and ')}" +
                                (f", and {ccy} could be {listed(named, ' or ')}" if named != all_of else "") + ")"
                                if named else "") +
                               f": amounts are shown with {ccy} and added as one currency"]
        other = sorted(k for k in accts if book.get(k) and book[k] != {ccy})
        notes = []
        if other:
            names = sorted({m["account"] for m in moves if m["key"] in other})
            notes.append(f"{len(other)} account(s) in the movements have contracts in "
                         f"{', '.join(sorted(set().union(*(book[k] for k in other)) - {ccy}))} "
                         f"({', '.join(names[:5])}{', ...' if len(names) > 5 else ''}); their movements are written in "
                         f"{ccy}, so they are taken as already converted to {ccy} and added with the rest: check "
                         "the conversion was done before the export")
        return ccy, None, notes
    held = set().union(*(book[k] for k in accts if k in book)) if any(k in book for k in accts) else set()
    if len(held) > 1:
        return None, (f"the movements state no currency and the contracts of their accounts mix currencies "
                      f"({', '.join(sorted(held))}): amounts in different currencies are never added, so retention "
                      "is not assessed; give the movements a currency column or write each amount with its currency "
                      "(such as $ or €)"), []
    if held:
        ccy = next(iter(held))
        return ccy, None, [f"the movements state no currency: amounts are read in {ccy}, the currency of their "
                           "accounts' contracts"]
    return None, None, ["no currency is stated in the movements or the contracts, so amounts carry no currency"]


class Moves(list):
    """Movement rows, with notes about rows left out or read with care."""

    def __init__(self, *a):
        super().__init__(*a)
        self.notes = []


def month_label(d):
    return f"{d.year}-{d.month:02d}"


def quarter_label(d, fs=1):
    """2026-Q1 for calendar quarters; FY2027-Q1 when the fiscal year starts in another month (named by the calendar
    year it ends in, as in revops-marketing-performance)."""
    if fs == 1:
        return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
    return f"FY{d.year + (1 if d.month >= fs else 0)}-Q{(d.month - fs) % 12 // 3 + 1}"


def month_range(a, b):
    out = []
    while a <= b:
        out.append(a)
        a = add_months(a, 1)
    return out


def ratios(st, exp, con, chu):
    """NRR and GRR in percent, rounded as revops-dashboards' revenue_types.py rounds them."""
    if not st:
        return "", ""
    return round((st + exp - con - chu) / st * 100, 1) + 0.0, round((st - con - chu) / st * 100, 1) + 0.0   # never -0.0


def balances(moves):
    """Per account and month: (start balance or None if unknown, movements, end balance). Plus notes."""
    months = month_range(min(m["month"] for m in moves), max(m["month"] for m in moves))
    first = months[0]
    per = defaultdict(dict)
    names = {}
    for m in moves:
        names.setdefault(m["key"], m["account"])
        cell = per[m["key"]].setdefault(m["month"], {"starting": None, "new": 0.0, "expansion": 0.0,
                                                     "contraction": 0.0, "churn": 0.0})
        if m["starting"] is not None and cell["starting"] is None:
            cell["starting"] = m["starting"]
        for k in ("new", "expansion", "contraction", "churn"):
            cell[k] += m[k]
    notes, table, unknown = [], {}, []
    for k, cells in per.items():
        seen = sorted(cells)
        m0 = seen[0]
        c0 = cells[m0]
        if c0["starting"] is not None:
            bal = None if (m0 > first and c0["starting"] > 0) else 0.0
            if bal is None:
                unknown.append(f"{names[k]} (first row {month_label(m0)}, already holding ARR)")
        elif c0["new"] > 0 and not (c0["expansion"] or c0["contraction"] or c0["churn"]):
            bal = 0.0
        else:
            bal = None
            unknown.append(f"{names[k]} (first row {month_label(m0)}, no starting value, not a new customer)")
        row = {}
        for m in months:
            c = cells.get(m)
            if c and c["starting"] is not None:
                if bal is not None and m != m0 and abs(bal - c["starting"]) > 1.0:
                    notes.append(f"{names[k]} {month_label(m)}: starting {fmt_value(c['starting'])} doesn't match "
                                 f"the {fmt_value(round(bal, 2))} the earlier rows add up to; the starting value is used")
                bal = c["starting"]
            mv = c or {"new": 0.0, "expansion": 0.0, "contraction": 0.0, "churn": 0.0}
            end = None if bal is None else bal + mv["new"] + mv["expansion"] - mv["contraction"] - mv["churn"]
            row[m] = (bal, mv, end)
            bal = end
        table[k] = row
    if unknown:
        unknown.sort()
        notes.insert(0, f"opening ARR unknown for {len(unknown)} account{'s' if len(unknown) != 1 else ''}, so the "
                        "periods before their balance is known are not assessed (give a starting value for every "
                        "account in the first month): " + "; ".join(unknown[:5]) +
                        (f"; and {len(unknown) - 5} more" if len(unknown) > 5 else ""))
    mism = [n for n in notes[1 if unknown else 0:]]
    if len(mism) > 5:
        notes = notes[:1 if unknown else 0] + mism[:5] + [f"and {len(mism) - 5} more starting values that don't "
                                                           "match the rows before them"]
    return months, table, names, notes


# what each retention row's rates cover; "trailing 12 months" is the wiki's window for NRR and GRR (and the one
# a board-pack claim check accepts), the others are not comparable with annual benchmarks
WINDOWS = {"month": "month", "quarter": "quarter", "cohort": "since cohort start",
           "trailing_12m": "trailing 12 months"}


def period_row(grain, label, cohort, keys, table, ms, small, since=""):
    st = sum(table[k][ms[0]][0] or 0.0 for k in keys)
    unknown = [k for k in keys if any(table[k][m][0] is None for m in ms)]
    sums = {x: sum(table[k][m][1][x] for k in keys for m in ms) for x in ("new", "expansion", "contraction", "churn")}
    end = sum(table[k][ms[-1]][2] or 0.0 for k in keys)
    row = {"grain": grain, "period": label, "cohort": cohort, "quarters_since": since, "start": round(st, 2),
           **{x: round(v, 2) for x, v in sums.items()}, "end": round(end, 2), "window": WINDOWS[grain],
           "window_start": ms[0].isoformat(), "window_end": (add_months(ms[-1], 1) - dt.timedelta(days=1)).isoformat()}
    logos = [k for k in keys if (table[k][ms[0]][0] or 0) > 0.005]
    lost = [k for k in logos if (table[k][ms[-1]][2] or 0) <= 0.005]
    # GRR and NRR follow only the accounts holding ARR at the start; new ARR from one of them counts as expansion
    co = {x: sum(table[k][m][1][x] for k in logos for m in ms) for x in ("new", "expansion", "contraction", "churn")}
    co["expansion"] += co.pop("new")
    blank = {"bridge_nrr_pct": "", "bridge_grr_pct": "", "cohort_expansion": "", "cohort_contraction": "",
             "cohort_churn": ""}
    if unknown:
        row.update({"nrr_pct": "", "grr_pct": "", "logos_start": "", "logos_churned": "", "logo_churn_pct": "",
                    "logo_churn_low": "", "logo_churn_high": "", "revenue_churn_pct": "",
                    "status": f"not assessed: opening ARR unknown for {len(unknown)} account(s)", **blank})
        for x in ("start", "new", "expansion", "contraction", "churn", "end"):
            row[x] = ""
        return row
    nrr, _ = ratios(st, co["expansion"], co["contraction"], co["churn"])
    # an account can't lose more than it started with (expansion inside the period isn't gross retention)
    loss, churned = 0.0, 0.0
    for k in logos:
        s0 = table[k][ms[0]][0] or 0.0
        c, ch = (sum(table[k][m][1][x] for m in ms) for x in ("contraction", "churn"))
        loss += min(c + ch, s0)
        churned += min(ch, s0)
    _, grr = ratios(st, 0.0, loss, 0.0)
    bnrr, bgrr = ratios(st, sums["expansion"], sums["contraction"], sums["churn"])
    lr = rate(len(lost), len(logos), small)
    row.update({"bridge_nrr_pct": bnrr, "bridge_grr_pct": bgrr, "cohort_expansion": round(co["expansion"], 2),
                "cohort_contraction": round(co["contraction"], 2), "cohort_churn": round(co["churn"], 2)})
    row.update({"nrr_pct": nrr, "grr_pct": grr, "logos_start": len(logos), "logos_churned": len(lost),
                "logo_churn_pct": lr["pct"] if lr["pct"] is not None else "",
                "logo_churn_low": lr["low"] if lr["low"] is not None else "",
                "logo_churn_high": lr["high"] if lr["high"] is not None else "",
                "revenue_churn_pct": round(churned / st * 100, 1) if st else "",
                "status": "ok" + ("; small sample" if logos and lr["small_sample"] else "")})
    return row


def retention(moves, cfg):
    """GRR, NRR, logo and revenue churn by month, quarter and start cohort."""
    if not moves:
        return {"rows": [], "notes": ["no readable movement rows"], "months": []}
    months, table, names, notes = balances(moves)
    notes = list(getattr(moves, "notes", [])) + notes
    small, fs = cfg["small_sample"], cfg["fiscal_year_start_month"]
    keys = sorted(table)
    rows = [period_row("month", month_label(m), "", keys, table, [m], small) for m in months]
    quarters = defaultdict(list)
    for m in months:
        quarters[quarter_label(m, fs)].append(m)
    for q, ms in quarters.items():
        if len(ms) == 3:
            rows.append(period_row("quarter", q, "", keys, table, ms, small))
        else:
            notes.append(f"{q} is only partly in the file ({len(ms)} of 3 months), so it has no quarter row, and no cohort row ends in it")
    # trailing 12 months (the wiki's NRR and GRR window): at each whole quarter's end with 12 months of movements
    # behind it, the accounts holding ARR 12 months earlier, followed to that quarter's end
    for q, ms in quarters.items():
        if len(ms) == 3 and months.index(ms[-1]) >= 11:
            rows.append(period_row("trailing_12m", q, "", keys, table, months[months.index(ms[-1]) - 11:
                                                                            months.index(ms[-1]) + 1], small))
    # start cohorts: the quarter of an account's first new ARR; accounts holding ARR in the first month are
    # "before <first month>"; accounts whose opening is unknown are "start not found"
    first = months[0]
    cohorts = defaultdict(list)
    for k in keys:
        b0 = table[k][first][0]
        if any(table[k][m][0] is None for m in months):
            cohorts["start not found"].append(k)
            continue
        if b0 and b0 > 0.005:
            cohorts[f"before {month_label(first)}"].append(k)
            continue
        m_new = next((m for m in months if table[k][m][0] is not None and table[k][m][0] <= 0.005
                      and table[k][m][1]["new"] > 0), None)
        cohorts[quarter_label(m_new, fs) if m_new else "start not found"].append(k)
    qlist = list(quarters)
    whole = [q for q in qlist if len(quarters[q]) == 3]
    for c in sorted(cohorts, key=lambda c: (c == "start not found", not c.startswith("before"), c)):
        ks = cohorts[c]
        if c == "start not found":
            rows.append({"grain": "cohort", "period": "", "cohort": c, "quarters_since": "", "window": WINDOWS["cohort"],
                         "window_start": "", "window_end": "", "start": "", "new": "",
                         "expansion": "", "contraction": "", "churn": "", "end": "", "nrr_pct": "", "grr_pct": "",
                         "logos_start": len(ks), "logos_churned": "", "logo_churn_pct": "", "logo_churn_low": "",
                         "logo_churn_high": "", "revenue_churn_pct": "",
                         "status": "not assessed: " + ", ".join(sorted(names[k] for k in ks)[:5]) +
                                   (f" and {len(ks) - 5} more" if len(ks) > 5 else "")})
            continue
        if c.startswith("before"):
            base_m, later = first, whole
        else:
            qi = qlist.index(c)
            later = [q for q in qlist[qi + 1:] if q in whole]
            base_m = add_months(quarters[c][-1], 1)
            if not later:
                continue
        for q in later:
            ms = [m for m in months if base_m <= m <= quarters[q][-1]]
            since = qlist.index(q) - (0 if c.startswith("before") else qi)
            r = period_row("cohort", q, c, ks, table, ms, small, since)
            rows.append(r)
    return {"rows": rows, "notes": list(dict.fromkeys(notes)), "months": [month_label(m) for m in months],
            "accounts": {names[k] for k in keys}}


RETENTION_DEF = ("NRR = recurring revenue at the end of the 12 months from the accounts paying at the start (expansion, "
                 "contraction and churn counted) / their recurring revenue at the start; GRR = the same with expansion "
                 "left out and each account's losses capped at its starting amount. Accounts that joined inside the "
                 "window are left out. Cohort method and trailing 12-month window of the RevOps wiki's net and gross "
                 "revenue retention pages; quarterly figures cover one quarter and are not comparable with annual "
                 "benchmarks.")
RETENTION_WIKI = {"nrr": WIKI_URL + "metrics/net-revenue-retention.md",
                  "grr": WIKI_URL + "metrics/gross-revenue-retention.md"}


def retention_headline(ret):
    """The trailing 12-month NRR and GRR (the wiki's window) as of the latest quarter end that has one. Never the
    quarterly figure: with no 12-month window the headline is not assessed."""
    t12 = [r for r in ret["rows"] if r["grain"] == "trailing_12m"]
    ok = [r for r in t12 if r["status"].startswith("ok")]
    h = {"metric": "NRR and GRR", "window": WINDOWS["trailing_12m"], "period": None, "window_start": None,
         "window_end": None, "nrr_pct": None, "grr_pct": None, "start": None, "logos_start": None, "status": "",
         "definition": RETENTION_DEF, "sources": RETENTION_WIKI}
    if ok:
        r = ok[-1]
        h.update({k: r[k] for k in ("period", "window_start", "window_end", "nrr_pct", "grr_pct", "start",
                                    "logos_start", "status")})
    elif t12:
        h["status"] = t12[-1]["status"] + f" (12 months to the end of {t12[-1]['period']})"
    elif ret["rows"]:
        n = len(ret.get("months") or [])
        h["status"] = (f"not assessed: the movements cover {n} month{'s' if n != 1 else ''}; a 12-month figure needs "
                       "12 months of movements ending with a whole quarter")
    else:
        h["status"] = "not assessed: no retention figures"
    return h


RETENTION_COLS = ["grain", "period", "cohort", "quarters_since", "start", "new", "expansion", "contraction", "churn",
                  "end", "nrr_pct", "grr_pct", "logos_start", "logos_churned", "logo_churn_pct", "logo_churn_low",
                  "logo_churn_high", "revenue_churn_pct", "status", "bridge_nrr_pct", "bridge_grr_pct",
                  "cohort_expansion", "cohort_contraction", "cohort_churn", "currency", "window", "window_start",
                  "window_end"]


# ---------------------------------------------------------------- back-test

UNAVOIDABLE = re.compile(r"^\s*U\d\b|\bunavoidable\b|\bacquired\b|\bmerged\b|\bmerger\b|\bbankrupt|"
                         r"\bclosed down\b|\bout of business\b|\bwent under\b", re.I)


def is_unavoidable(reason):
    """Unavoidable churn: a U-code from the renewal playbook (U1 acquired ... U5 regulatory) or those words."""
    return bool(reason) and not re.match(r"^\s*A\d\b", reason) and bool(UNAVOIDABLE.search(reason))


def auc(pos, neg):
    """Area under the ROC curve for a risk score where LOWER means riskier: the chance a churned account scored below a
    renewed one (ties count half). 0.5 is a coin toss, 1.0 is perfect. None without both groups."""
    if not pos or not neg:
        return None
    wins = sum(1.0 if p < n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return round(wins / (len(pos) * len(neg)), 2)


def backtest(signal_rows, signal_info, moves, cfg, as_of):
    """Does the score separate churned from renewed accounts? The health-score-churn-lift method: for each outcome
    (a churn, or an account still holding ARR at the end of the movements file) read the band the account held a fixed
    lead (backtest_lead_days, 120) before it, then compare each band's churn rate with the base rate (lift), count
    missed churn (green, then churned) and false alarms (red, then stayed), and rank with AUC. The label comes from the
    result: separates, does not separate, or small sample. Champion status is current only, so it is left out."""
    no = "not tested on your data: "
    if not moves:
        return {"status": no + absent("--arr-movements", "no arr_movements file") + ", so there is no churn history to test "
                                                                                   "against"}
    if not signal_info.get("dated"):
        return {"status": no + "the signals have no dates, so no score can be placed before a churn"}
    months, table, names, _ = balances(moves)
    reasons = defaultdict(dict)
    for m in moves:
        if m.get("churn_reason"):
            reasons[m["key"]][m["month"]] = m["churn_reason"]
    lead = cfg["backtest_lead_days"]
    last_end = add_months(months[-1], 1) - dt.timedelta(days=1)
    first_arr = {}
    for k, row in table.items():
        for m in months:
            b, mv, e = row[m]
            if (b or 0) > 0.005 or (e or 0) > 0.005:
                first_arr[k] = None if m == months[0] and (b or 0) > 0.005 else m   # None: held ARR at the file start
                break
    outcomes, unavoidable = [], 0
    for k, row in table.items():
        churned = False
        for m in months:
            b, _, e = row[m]
            if b is not None and b > 0.005 and e is not None and e <= 0.005:
                churned = True
                if is_unavoidable(reasons[k].get(m, "")):
                    unavoidable += 1
                else:
                    outcomes.append((k, m, True))
        _, _, e = row[months[-1]]
        if not churned and e is not None and e > 0.005:
            outcomes.append((k, last_end, False))
    events = sum(1 for o in outcomes if o[2])
    if not events and not unavoidable:
        return {"status": no + "no churn in arr_movements"}
    snaps = defaultdict(list)
    for r in signal_rows:
        if r["_date"] is None or r["_date"] > as_of:
            continue
        sc = signal_scores(r, cfg)
        score, cov, band = combine(sc, cfg)
        snaps[norm_key(r.get("account", ""))].append((r["_date"], band, score, sc.get("usage")))
    for v in snaps.values():
        v.sort(key=lambda x: x[0])
    small = cfg["small_sample"]
    tested, unscored_churn, unscored_stay, too_new = [], 0, 0, 0
    for k, when, churned in outcomes:
        point = when - dt.timedelta(days=lead)
        start = first_arr.get(k)
        if start is not None and add_months(start, cfg["backtest_min_tenure_months"]) > point:
            too_new += 1
            continue
        near = [x for x in snaps.get(k, []) if point - dt.timedelta(days=92) < x[0] <= point]
        if not near:
            unscored_churn += churned
            unscored_stay += not churned
            continue
        tested.append({"account": names[k], "churned": churned, "band": near[-1][1], "score": near[-1][2],
                       "usage": near[-1][3], "snapshot": near[-1][0].isoformat()})
    base = {"retired": [RETIRED[k] for k in RETIRED if k in cfg],
            "file_months": [months[0].strftime("%Y-%m"), months[-1].strftime("%Y-%m")],
            "lead_days": lead, "churn_events": events, "unscored_churns": unscored_churn,
            "unscored_renewed": unscored_stay, "excluded_new": too_new, "excluded_unavoidable": unavoidable,
            "auc_bar": cfg["backtest_auc_bar"], "min_churns": cfg["backtest_min_churns"], "min_accounts": small}
    churned_tested = sum(t["churned"] for t in tested)
    base["churns_scored"] = churned_tested
    if not churned_tested:
        return {**base, "status": f"not confirmed on your data: none of the {events} churns has a score dated about "
                                  f"{lead} days before it", "accounts_tested": len(tested), "churned_tested": 0}
    banded = [t for t in tested if t["band"] in ("Green", "Yellow", "Red")]
    n, c = len(banded), sum(t["churned"] for t in banded)
    overall = c / n if n else None
    lift = {}
    for band in ("Green", "Yellow", "Red"):
        g = [t for t in banded if t["band"] == band]
        x = sum(t["churned"] for t in g)
        r = x / len(g) if g else None
        lift[band] = {"accounts": len(g), "churned": x, "churn_rate": rate(x, len(g), small),
                      "lift": round(r / overall, 2) if g and overall else None,
                      "share_of_churn": round(100 * x / c, 1) if c else None}
    score_auc = auc([t["score"] for t in banded if t["churned"]], [t["score"] for t in banded if not t["churned"]])
    usage = [t for t in tested if t["usage"] is not None]
    usage_auc = auc([t["usage"] for t in usage if t["churned"]], [t["usage"] for t in usage if not t["churned"]])
    red, green = lift["Red"]["lift"], lift["Green"]["lift"]
    if c < cfg["backtest_min_churns"] or n < small:
        verdict = "small sample"
    elif red is not None and red > 1 and green is not None and green < 1 and score_auc is not None \
            and score_auc >= cfg["backtest_auc_bar"]:
        verdict = "separates"
    else:
        verdict = "does not separate"
    if 2 * churned_tested < events:
        status = (f"partly tested: only {churned_tested} of {events} churns could be scored (fewer than half), so the "
                  f"score is not confirmed on your data; {verdict}")
    else:
        status = f"tested: {verdict}"
    return {**base, "status": status, "verdict": verdict, "accounts_tested": n, "churned_tested": c,
            "base_rate": rate(c, n, small), "lift": lift, "auc": score_auc, "usage_auc": usage_auc,
            "missed_churn": sum(1 for t in banded if t["churned"] and t["band"] == "Green"),
            "false_alarms": sum(1 for t in banded if not t["churned"] and t["band"] == "Red"),
            "no_band": len(tested) - n}


def backtest_text(bt):
    """The back-test paragraph: counts, the lift table in words, AUC against the bar, the usage-only baseline, and the
    verdict the numbers give."""
    note = "".join(f" Note: {r}." for r in bt.get("retired", []))
    if "lift" not in bt:
        return f"Back-test: {bt['status']}." + note
    lead = bt["lead_days"]
    t = (f"Back-test on your history (each account's band {lead} days before its outcome: a churn, or still holding "
         f"ARR at the end of the movements file): {bt['accounts_tested']} accounts tested, {bt['churned_tested']} "
         f"churned; base rate {rate_text(bt['base_rate'])}, counting churns from {bt['file_months'][0]} to "
         f"{bt['file_months'][1]} (a longer file gives a higher base rate).")
    for band in ("Red", "Yellow", "Green"):
        x = bt["lift"][band]
        if x["accounts"] and x["lift"] is not None:
            t += (f" {band}: {x['churned']} of {x['accounts']} churned ({x['churn_rate']['pct']}%, lift "
                  f"{x['lift']:.2f}, {x['share_of_churn']}% of all churn).")
    t += (f" Missed churn (green at that snapshot, then churned): {bt['missed_churn']}; false alarms (red at that "
          f"snapshot, then stayed; not every account that was ever red): {bt['false_alarms']}.")
    if bt["auc"] is not None:
        t += (f" AUC {bt['auc']:.2f} (0.5 is a coin toss; about {bt['auc_bar']} or more is useful, a practitioner "
              "bar from simulated data).")
    if bt.get("usage_auc") is not None:
        t += f" The usage trend alone (logins this 30 days vs the last) scores AUC {bt['usage_auc']:.2f}"
        t += (": it does as well as the score, so use the simpler rule or rework the weights."
              if bt["auc"] is not None and bt["usage_auc"] >= bt["auc"] else ".")
    skipped = []
    if bt["excluded_unavoidable"]:
        skipped.append(f"{plural(bt['excluded_unavoidable'], 'unavoidable churn')} (U-codes, acquired, closed down)")
    if bt["excluded_new"]:
        skipped.append(f"{plural(bt['excluded_new'], 'account')} too new to score")
    if bt["unscored_churns"] or bt["unscored_renewed"]:
        skipped.append(f"{bt['unscored_churns'] + bt['unscored_renewed']} with no score dated about {lead} days "
                       f"before the outcome ({bt['unscored_churns']} of them churned)")
    if skipped:
        t += " Left out: " + "; ".join(skipped) + "."
    verdict = {"separates": "separates: red accounts churned more often than the base rate, green less, and the "
                            "ranking clears the AUC bar",
               "does not separate": "does not separate: treat the weights as a starting point and recalibrate them on "
                                    "this history before acting on the bands",
               "small sample": f"small sample: fewer than {bt['min_churns']} churns or {bt['min_accounts']} accounts tested, so the "
                               "figures are too uncertain to call; review each churned account against its score "
                               "history instead"}[bt["verdict"]]
    t += f" Verdict: {verdict}."
    if bt["status"].startswith("partly"):
        t += f" Only {bt['churns_scored']} of {bt['churn_events']} churns could be scored, so this is partly tested."
    t += " Champion status is current only, so the back-test leaves it out."
    return t + note


# ---------------------------------------------------------------- health matrix

# The health matrix fits the score to the business: which signals apply to its pricing, motion, segment and product
# type (the wiki's customer health score spec, customer-success inputs by model, segment pages), the start weights,
# bands with actions, and a calibration of every signal and of the whole score against churn and contraction at a
# fixed lead. With no profile and only the six built-in signals it scores exactly as the health score above; a stated
# profile or a long-format signals file makes it a fitted matrix, and the at-risk list then uses it.

WIKI = WIKI_URL
PROFILE_DIMS = {"pricing": ("seat", "usage", "hybrid", "services-heavy", "marketplace"),
                "motion": ("plg", "sales-led", "hybrid"),
                "segment": ("smb", "mid-market", "enterprise"),
                "product": ("application", "api", "data", "infrastructure")}
PROFILE_KEYS = set(PROFILE_DIMS) | {"key_integrations", "success_milestones", "signals", "weights",
                                    "contraction_share", "expansion_owner", "segments"}
SEGMENT_KEYS = (PROFILE_KEYS - {"expansion_owner", "segments"}) | {"labels", "bands"}   # what one segment may set
SEGMENT_COLUMN = {"segment": ["segment", "customer_segment", "account_segment", "company_segment", "market_segment"]}
SCALES = ("share", "trend", "percentile", "score")
MATRIX_DEFAULTS = {
    "custom_weight": 10,         # [pack default] start weight of a signal the catalogue doesn't know
    "contraction_share": 0.2,    # [pack default; the wiki: "downgraded below a set share of its value"] a month's
                                 # contraction of at least this share of the account's ARR counts as an outcome
    "auc_z": 1.96,               # [research: Hanley and McNeil 1982] an AUC within 0.5 +/- 1.96 standard errors
                                 # (the no-signal standard error for these group sizes) predicts nothing
}
SENTIMENT_WORDS = {"green": 100.0, "good": 100.0, "high": 100.0, "healthy": 100.0, "yellow": 60.0, "amber": 60.0,
                   "medium": 60.0, "neutral": 60.0, "red": 10.0, "poor": 10.0, "low": 10.0, "bad": 10.0,
                   "at risk": 10.0}


def _cat(id, label, group, applies, weight, scale, names, source, evidence, note, direction="higher", dated=True):
    return {"id": id, "label": label, "group": group, "applies": applies, "weight": weight, "scale": scale,
            "names": names, "source": WIKI + source, "evidence": evidence, "note": note, "direction": direction,
            "dated": dated}


# applies: None = every profile; else a list of alternatives, each {dimension: values} (all must hold), or
# {"given": key} (the profile lists that key). A dimension not stated never rules a signal out.
CATALOGUE = [
    _cat("usage", "Usage trend (logins this 30 days vs the last)", "Product use", None, 30, "built-in", (),
         "areas/customer-success.md", "operator",
         "logins are not adoption: count actions tied to the use case where you have them"),
    _cat("seat_utilisation", "Seat utilisation (seats used / bought)", "Adoption depth",
         [{"pricing": ("seat", "hybrid")}], 25, "built-in", (), "metrics/product-adoption-depth.md", "company",
         "the seat-subscription depth measure; one company counts first value at 10% of licences in use"),
    _cat("support", "Support load (open tickets)", "Support", None, 20, "built-in", (),
         "cases/operator-support-tiering-and-health-score.md", "operator",
         "test the direction: engaged customers often file more tickets, and small customers file most of them, "
         "so read it by tier (ticket count pointed the wrong way in one simulation)"),
    _cat("support_by_tier", "Support load within the account's value tier (open tickets ranked in its third)",
         "Support", None, 0, "percentile within tier", (), "cases/operator-support-tiering-and-health-score.md",
         "operator", "small customers filed most tickets in the operator case, so tickets are ranked against "
         "accounts of similar value; offered beside the plain count with weight 0 until the calibration supports it",
         direction="lower"),
    _cat("nps", "Willingness to recommend (NPS answer)", "Sentiment", None, 15, "built-in", (),
         "areas/customer-success.md", "operator", "contested: one investor says NPS is of little use for CS"),
    _cat("late_payment", "Payment behaviour (days late)", "Commercial", None, 10, "built-in", (),
         "templates/customer-health-score-spec.md", "pack default", "payment overdue; test the direction"),
    _cat("champion", "Champion or sponsor still there and active", "Relationship", None, 20, "built-in", (),
         "areas/customer-success.md", "practitioner",
         "losing the champion is a top churn cause in one investor's view; status is current only, so not tested",
         dated=False),
    _cat("commitment_burn", "Consumption vs commitment (burn ratio, capped at 1)", "Commercial",
         [{"pricing": ("usage", "hybrid")}], 25, "built-in", ("commitment_burn", "burn_ratio"),
         "metrics/commitment-burn-rate.md", "operator",
         "slow burn is the renewal risk; fast burn is an early-renewal signal, not extra health"),
    _cat("api_keys_active", "Active API keys", "Adoption depth",
         [{"product": ("api", "data", "infrastructure")}], 20, "trend", ("api_keys_active", "active_api_keys",
                                                                         "api_keys"),
         "metrics/product-adoption-depth.md", "operator", "API products: keys in use, products called, use cases"),
    _cat("products_used", "Products or modules in use", "Adoption depth",
         [{"product": ("api", "data", "infrastructure")}], 20, "percentile",
         ("products_used", "modules_used", "products_in_use"), "metrics/product-adoption-depth.md", "filing",
         "multi-product share is a depth measure (Datadog reports 2+, 4+, 6+ products)"),
    _cat("integrations_live", "Integrations live (share of the key integrations when listed)", "Adoption depth",
         [{"product": ("api", "data", "infrastructure")}, {"given": "key_integrations"}], 15, "percentile",
         ("integrations_live", "integrations", "integrations_connected"),
         "cases/operator-support-tiering-and-health-score.md", "operator",
         "the share of the customer's base connected through partner integrations was one company's input"),
    _cat("milestone_progress", "Success milestones reached (share)", "Outcomes",
         [{"pricing": ("services-heavy",)}, {"given": "success_milestones"}], 25, "share",
         ("milestone_progress", "milestones_reached"), "segments/services-heavy.md", "company",
         "services-heavy deals carry a named production milestone and a business metric"),
    _cat("active_users_trend", "Active users trend", "Product use", [{"motion": ("plg", "hybrid")}], 25, "trend",
         ("active_users", "weekly_active_users", "monthly_active_users", "active_users_trend"),
         "segments/plg.md", "company", "one product-led company scores engagement and stickiness"),
    _cat("plan_limit_used", "Expansion-ready usage (share of the plan limit used)", "Product use",
         [{"motion": ("plg", "hybrid")}], 10, "share", ("plan_limit_used", "plan_usage_share", "pqa_score"),
         "segments/plg.md", "survey", "product-qualified account signals decide when a human joins"),
    _cat("transaction_volume", "Transaction volume trend", "Product use", [{"pricing": ("marketplace",)}], 25,
         "trend", ("transaction_volume", "gmv", "payments_volume"), "segments/marketplace.md", "filing",
         "volume is reported alongside revenue where revenue follows it"),
    _cat("contacts_engaged", "Contacts engaged inside the client", "Relationship", None, 10, "percentile",
         ("contacts_engaged", "relationships", "active_contacts"), "areas/customer-success.md", "operator",
         "enterprise accounts need several relationships; one relationship is the warning sign"),
    _cat("csm_sentiment", "CSM sentiment (green / yellow / red or 0-100)", "Sentiment", None, 10, "score",
         ("csm_sentiment", "sentiment", "csm_risk"), "templates/customer-health-score-spec.md", "company",
         "circular input: the score can look predictive only because the CSM already knew; test with and without it"),
]
CAT = {c["id"]: c for c in CATALOGUE}
LONG_NAME = {norm_key(n): c["id"] for c in CATALOGUE for n in c["names"]}


def load_profile(path):
    """The business profile JSON, checked. Errors name the key."""
    try:
        with open(path, encoding="utf-8") as fh:
            p = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"profile: {e}")
    if not isinstance(p, dict):
        raise InputError("profile: must be a JSON object")
    check_profile(p, PROFILE_KEYS, "profile")
    segs = p.get("segments", {})
    if not isinstance(segs, dict) or not all(k.strip() and isinstance(v, dict) for k, v in segs.items()):
        raise InputError("profile: segments must be an object of {name: {the keys this segment overrides}}")
    taken = {}
    for name, b in segs.items():
        at = f"profile: segments.{name}"
        check_profile(b, SEGMENT_KEYS, at)
        labels = b.get("labels", [])
        if not (isinstance(labels, list) and all(isinstance(x, str) and seg_key(x) for x in labels)):
            raise InputError(f"{at}: labels must be a list of the names your files use for this segment")
        for x in [name] + labels:
            if taken.setdefault(seg_key(x), name) != name:
                raise InputError(f"{at}: '{x}' is already used by segments.{taken[seg_key(x)]}")
        bands = b.get("bands", {})
        odd = sorted(set(bands) - {"green", "red"}) if isinstance(bands, dict) else []
        if odd or not isinstance(bands, dict) or not all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and 0 < x <= 100 for x in bands.values()):
            raise InputError(f"{at}: " + (f"unknown key(s) in bands: {', '.join(odd)}; " if odd else "") +
                             "bands takes green and red, each above 0 and up to 100")
    return p


def company_profile(path):
    """The profile as the company's segments, for the "For a company like this" section of report.md: the audit's
    profile.json shape (checked here, and then not used for the health matrix), or this skill's own profile mapped
    onto the same segments (pricing, motion, segment, product; a value with no single segment is left out). None
    when this skill's own profile names no segment: load_profile still checks it."""
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"profile: {e}")
    try:
        return revops_profile.read(raw)
    except revops_profile.ProfileError as e:
        if revops_profile.is_audit_shape(raw):
            raise InputError(str(e))
        return None


def check_profile(p, keys, at):
    """The checks shared by the profile and each segment's block; `at` starts every message."""
    bad = sorted(set(p) - keys)
    if bad:
        raise InputError(f"{at}: unknown key(s) {', '.join(bad)} (keys: {', '.join(sorted(keys))})")
    for k, allowed in PROFILE_DIMS.items():
        if k in p and norm_key(str(p[k])).replace(" ", "-") not in allowed:
            raise InputError(f"{at}: {k} must be one of {', '.join(allowed)}")
        if k in p:
            p[k] = norm_key(str(p[k])).replace(" ", "-")
    for k in ("key_integrations", "success_milestones"):
        if k in p and not (isinstance(p[k], list) and all(isinstance(x, str) for x in p[k])):
            raise InputError(f"{at}: {k} must be a list of names")
    if "weights" in p and p["weights"] not in ("start", "recommended"):
        raise InputError(f"{at}: weights must be \"start\" or \"recommended\"")
    v = p.get("contraction_share", MATRIX_DEFAULTS["contraction_share"])
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 < v <= 1:
        raise InputError(f"{at}: contraction_share must be a share above 0, up to 1")
    sigs = p.get("signals", {})
    if not isinstance(sigs, dict):
        raise InputError(f"{at}: signals must be an object of {{signal: {{weight, direction, scale, label}}}}")
    for name, spec in sigs.items():
        odd = sorted(set(spec) - {"weight", "direction", "scale", "label"}) if isinstance(spec, dict) else []
        if odd or not isinstance(spec, dict):
            raise InputError(f"{at}: signals.{name}" + (f": unknown key(s) {', '.join(odd)}; it" if odd else "") +
                             " takes weight, direction, scale, label")
        w = spec.get("weight", 0)
        if isinstance(w, bool) or not isinstance(w, (int, float)) or w < 0:
            raise InputError(f"{at}: signals.{name}.weight must be a number of 0 or more")
        if spec.get("direction", "higher") not in ("higher", "lower"):
            raise InputError(f"{at}: signals.{name}.direction must be higher or lower (which is healthier)")
        if spec.get("scale", "percentile") not in SCALES:
            raise InputError(f"{at}: signals.{name}.scale must be one of {', '.join(SCALES)}")
    eo = p.get("expansion_owner")
    if eo is not None and not (isinstance(eo, str) or (isinstance(eo, dict) and all(
            isinstance(x, str) for x in eo.values()))):
        raise InputError(f"{at}: expansion_owner is a role, or {{segment: role}}")


def fits_profile(signal, dims):
    """True, False, or None (the catalogue doesn't know the signal). A signal fits when one of its alternatives holds;
    a dimension that is not stated or detected never rules a signal out."""
    c = CAT.get(signal)
    if c is None:
        return None
    if c["applies"] is None:
        return True
    for alt in c["applies"]:
        if "given" in alt:
            if dims.get(alt["given"], {}).get("value"):
                return True
        elif all(dims.get(k, {}).get("value") is None or dims[k]["value"] in v for k, v in alt.items()):
            return True
    return False


def ruled_out_by_stated(signal, dims):
    """The signal doesn't fit, and a stated (not detected) dimension is what rules it out."""
    c = CAT.get(signal)
    if c is None or fits_profile(signal, dims) is not False:
        return False
    keys = {k for alt in c["applies"] for k in alt if k in PROFILE_DIMS}
    return any(dims.get(k, {}).get("how") == "stated" for k in keys)


def fits_specifically(c, dims):
    """The profile calls for this signal: an alternative whose every dimension is known and matches, or a listed
    business specific it reads."""
    if c["applies"] is None:
        return False
    for alt in c["applies"]:
        if "given" in alt:
            if dims.get(alt["given"], {}).get("value"):
                return True
        elif all(dims.get(k, {}).get("value") in v for k, v in alt.items()):
            return True
    return False


PRICING_WORDS = (("hybrid", "hybrid"), ("commit plus", "hybrid"), ("services", "services-heavy"),
                 ("marketplace", "marketplace"), ("take rate", "marketplace"), ("usage", "usage"),
                 ("consumption", "usage"), ("pay as you go", "usage"), ("payg", "usage"), ("metered", "usage"),
                 ("credit", "usage"), ("seat", "seat"), ("licen", "seat"), ("user", "seat"),
                 ("subscription", "seat"), ("flat", "seat"))


def detect_profile(profile, rows, sig_info, long_names, usage):
    """Each dimension: stated in the profile, detected from the data (pricing and product only), or not stated."""
    dims = {}
    for k in PROFILE_DIMS:
        if profile and profile.get(k):
            dims[k] = {"value": profile[k], "how": "stated"}
    for k in ("key_integrations", "success_milestones"):
        dims[k] = {"value": list((profile or {}).get(k, [])), "how": "stated" if (profile or {}).get(k) else
                   "not stated"}
    if "pricing" not in dims:
        found = Counter()
        for r in rows:
            m = norm_key(r["_c"].get("pricing_model", ""))
            for w, v in PRICING_WORDS:
                if w in m:
                    found[v] += 1
                    break
        seats = {"seats_used", "seats_purchased"} <= set(sig_info.get("columns", []))
        commits = any(usable(r["_c"]["fields"].get("commitment")) for r in rows)
        if found:
            kinds = set(found)
            v = "hybrid" if {"seat", "usage"} <= kinds else found.most_common(1)[0][0]
            dims["pricing"] = {"value": v, "how": "detected: pricing_model column (" + ", ".join(
                f"{k} {n}" for k, n in found.most_common()) + ")"}
        elif commits or usage:
            v = "hybrid" if seats else "usage"
            dims["pricing"] = {"value": v, "how": "detected: " + ("commitments" if commits else "a usage file") +
                               (" and seat columns" if seats else "")}
        elif seats:
            dims["pricing"] = {"value": "seat", "how": "detected: seat columns in the signals"}
    if "product" not in dims:
        api = sorted(n for n in long_names if LONG_NAME.get(norm_key(n)) == "api_keys_active")
        if api:
            dims["product"] = {"value": "api", "how": f"detected: {api[0]} signal"}
    for k in PROFILE_DIMS:
        dims.setdefault(k, {"value": None, "how": "not stated"})
    return dims


def load_signals_long(path):
    """account, date, signal, value rows."""
    rows, cols, unmatched = read_table(path, "signals_long")
    name = os.path.basename(path)
    for need in ("account", "signal", "value"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (a long signals file has account, date, signal, value)")
    dates = [r.get("date", "") for r in rows]
    day_first = day_first_for(dates)
    for r in rows:
        r["_date"] = to_date(r.get("date", ""), day_first)
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched,
                  "dated": "date" in cols, "raw": rows,
                  **date_note(dates)}


def is_long_file(path):
    """A --signals file with signal and value columns and none of the wide signal columns is a long file."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            head = {norm_header(h) for h in (next(csv.reader(fh), []) or []) if h}
    except (OSError, UnicodeDecodeError):
        return False
    wide = {a for f in SIGNAL_NUMS for a in ALIASES["signals"][f]}
    has = lambda f: bool(head & {norm_header(a) for a in ALIASES["signals_long"][f]})  # noqa: E731
    return has("signal") and has("value") and not (head & {norm_header(a) for a in wide})


def burn_history(rows, usage):
    """{account key: [(month end, burn ratio)]} for every contract with a commitment, a start and a renewal date:
    (consumed so far / committed) / (days elapsed / days in the commitment period), month by month; the period is the
    contract year for a yearly grant, else the whole term (as usage_burn). The current burn and the back-test
    read the same series."""
    out = defaultdict(list)
    if not usage:
        return out
    commit_rows = [r for r in rows if usable(r["_c"]["fields"].get("commitment"))]
    per_acct = Counter(norm_key(r["account"]) for r in commit_rows)
    for r in commit_rows:
        f = r["_c"]["fields"]
        st, ren = f.get("start_date"), r["renewal_date"]
        if not usable(st) or not ren:
            continue
        st, ren = st["value"], dt.date.fromisoformat(ren)
        months = {m: v for (k, m), v in usage.items() if k == ("contract", r["contract_id"])}
        if not months:
            if per_acct[norm_key(r["account"])] > 1:
                continue     # usage by account for two commitments would count twice
            months = {m: v for (k, m), v in usage.items() if k == ("account", norm_key(r["account"]))}
        com = f["commitment"]["value"]
        if (ren - st).days <= 0 or not com or grant_period(r["_c"], st, ren, st)[3]:
            continue
        used, held = 0.0, None
        for m in sorted(months):
            if m < dt.date(st.year, st.month, 1) or m >= ren:
                continue
            _, ps, pe, _ = grant_period(r["_c"], st, ren, m)   # a yearly grant starts again each contract year
            if ps != held:
                used, held = 0.0, ps
            if m < dt.date(ps.year, ps.month, 1):
                continue
            used += months[m]
            end = add_months(m, 1) - dt.timedelta(days=1)
            elapsed, term = (end - ps).days + 1, (pe - ps).days
            if elapsed > 0 and term > 0:
                out[norm_key(r["account"])].append((end, round((used / com) / (elapsed / term), 3)))
    return out


def _score_text(v):
    n = to_num(v)
    if n is not None:
        return max(0.0, min(100.0, n))
    return SENTIMENT_WORDS.get(norm_key(v))


def value_tiers(rows):
    """{account key: low / middle / top} by the account's total annual value, split in thirds [pack default]; empty
    with fewer than 6 accounts carrying a value."""
    tot = defaultdict(float)
    for r in rows:
        if isinstance(r["annual_value"], (int, float)):
            tot[norm_key(r["account"])] += r["annual_value"]
    if len(tot) < 6:
        return {}
    order = sorted(tot, key=lambda k: (tot[k], k))
    n = len(order)
    return {k: ("low", "middle", "top")[min(2, 3 * i // n)] for i, k in enumerate(order)}


COMPANY_RANK = "percentile, ranked company-wide (few accounts in this segment)"


def pct_rank(n, vals):
    """Where n stands among vals (n is one of them), 0 to 100; 50 when it stands alone."""
    return 50.0 if len(vals) == 1 else 100.0 * (sum(x < n for x in vals) + 0.5 * (sum(x == n for x in vals) - 1)) / \
        (len(vals) - 1)


def long_values(long_rows):
    """{signal id: {date: {account key: number}}} of the long file."""
    out = defaultdict(lambda: defaultdict(dict))
    for r in long_rows:
        s, n = norm_key(r.get("signal", "")), to_num(r.get("value", ""))
        if s:
            out[LONG_NAME.get(s, s.replace(" ", "_"))][r["_date"]][norm_key(r.get("account", ""))] = n
    return {s: {d: [v for v in kv.values() if v is not None] for d, kv in by.items()} for s, by in out.items()}


def matrix_snapshots(sig_rows, long_rows, burn, dims, profile, cfg, tiers=None, wide=None):
    """{account key: {date or None: {signal: 0-100}}} from the wide signals, the long file (scaled per signal) and the
    burn series; plus {signal: spec} for each long signal and the display names. `wide` = (all signal rows, all long
    rows, all tiers): a segment with few accounts is ranked against the whole company, since the lower of two accounts
    is at 0 by construction."""
    few, all_long = cfg["segment_rank_min_accounts"], long_values(wide[1]) if wide else {}
    snaps = defaultdict(lambda: defaultdict(dict))
    names, specs = {}, {}
    for r in sig_rows:
        k = norm_key(r.get("account", ""))
        names.setdefault(k, r.get("account", ""))
        snaps[k][r["_date"]].update(signal_scores(r, cfg))
    if tiers:     # open tickets ranked within the account's value tier, on the same date; fewer is healthier
        by = defaultdict(list)
        for r in sig_rows:
            k = norm_key(r.get("account", ""))
            if r.get("_open_tickets") is not None and k in tiers:
                by[(r["_date"], tiers[k])].append((k, r["_open_tickets"]))
        size = defaultdict(int)
        for (d, _t), kv in by.items():
            size[d] += len(kv)
        pool = defaultdict(list)
        if wide and size and max(size.values()) < few:
            for r in wide[0]:
                k = norm_key(r.get("account", ""))
                if r.get("_open_tickets") is not None and k in wide[2]:
                    pool[(r["_date"], wide[2][k])].append(r["_open_tickets"])
            specs["support_by_tier"] = {"scale": COMPANY_RANK, "direction": "lower"}
        for (d, _t), kv in by.items():
            vals = [v for _, v in kv]
            for k, v in kv:
                snaps[k][d]["support_by_tier"] = round(100 - pct_rank(v, pool.get((d, wide[2][k])) if pool else vals), 6)
    for k, series in burn.items():
        for d, ratio in series:
            snaps[k][d]["commitment_burn"] = round(min(1.0, max(0.0, ratio)) * 100, 6)
    user = (profile or {}).get("signals", {})
    integ = {norm_key(x) for x in dims["key_integrations"]["value"]}
    miles = {norm_key(x) for x in dims["success_milestones"]["value"]}
    raw = defaultdict(lambda: defaultdict(dict))       # signal -> account -> date -> value text
    groups = defaultdict(lambda: defaultdict(dict))    # composite -> (account, date) -> {member: done}
    for r in long_rows:
        k = norm_key(r.get("account", ""))
        names.setdefault(k, r.get("account", ""))
        s = norm_key(r.get("signal", ""))
        if not s:
            continue
        if s in integ:
            groups["integrations_live"][(k, r["_date"])][s] = (to_num(r.get("value", "")) or 0) > 0
            continue
        if s in miles:
            groups["milestone_progress"][(k, r["_date"])][s] = (to_num(r.get("value", "")) or 0) > 0
            continue
        sid = LONG_NAME.get(s, s.replace(" ", "_"))
        raw[sid][k][r["_date"]] = r.get("value", "")
    for sid, members in (("integrations_live", integ), ("milestone_progress", miles)):
        for (k, d), done in groups[sid].items():
            snaps[k][d][sid] = round(100.0 * sum(done.get(m, False) for m in members) / len(members), 6)
        if groups[sid]:
            specs[sid] = {"scale": "share", "direction": "higher", "from": sorted(members)}
    for sid, per in raw.items():
        c = CAT.get(sid, {})
        u = user.get(sid, {})
        scale = u.get("scale") or (c.get("scale") if c.get("scale") not in (None, "built-in") else None) or \
            ("share" if sid == "commitment_burn" else "percentile")
        direction = u.get("direction") or c.get("direction", "higher")
        specs[sid] = {"scale": scale, "direction": direction}
        flip = direction == "lower"
        if scale == "percentile":
            by_date = defaultdict(list)
            for k, dv in per.items():
                for d, v in dv.items():
                    n = to_num(v)
                    if n is not None:
                        by_date[d].append((k, n))
            pool = all_long.get(sid) if wide and by_date and max(len(kv) for kv in by_date.values()) < few else None
            if pool:
                specs[sid]["scale"] = COMPANY_RANK
            for d, kv in by_date.items():
                vals = pool[d] if pool else [n for _, n in kv]
                for k, n in kv:
                    pr = pct_rank(n, vals)
                    snaps[k][d][sid] = round(100 - pr if flip else pr, 6)
        else:
            for k, dv in per.items():
                dated = sorted((d for d in dv if d is not None))
                for d, v in dv.items():
                    if scale == "score":
                        sc = _score_text(v)
                    elif scale == "share":
                        n = to_num(v)
                        sc = None if n is None else max(0.0, min(100.0, n * 100 if n <= 1 else n))
                    else:   # trend: this value against the one about a month earlier
                        n = to_num(v)
                        prev = [p for p in dated if d is not None and 20 <= (d - p).days <= 45]
                        pv = to_num(dv[prev[-1]]) if prev else None
                        if n is None or pv is None:
                            sc = None
                        elif flip:
                            sc = 100.0 if n <= 0 or pv <= 0 and n <= 0 else min(1.0, max(pv, 0) / n) * 100
                        else:
                            sc = 100.0 if pv <= 0 < n else 0.0 if pv <= 0 else min(1.0, max(n, 0) / pv) * 100
                    if sc is not None:
                        if flip and scale in ("score", "share"):
                            sc = 100 - sc
                        snaps[k][d][sid] = round(sc, 6)
    return snaps, specs, names


def matrix_weights(present, dims, profile, cfg, fitted, champ):
    """[{signal, weight, fits_profile, in_score, ...}] for every signal present (and the champion when contacts are
    given). Without a profile or long signals: the pack's health weights, unchanged."""
    out = []
    user = (profile or {}).get("signals", {})
    order = [s for s in SIGNALS if s in present or (s == "champion" and champ)] + \
        sorted(s for s in present if s not in SIGNALS)
    for s in order:
        c = CAT.get(s)
        fit = fits_profile(s, dims)
        if s in cfg["health_weights"]:
            w = cfg["health_weights"][s]
        elif not fitted:
            w = 0       # pack default mode: only the six built-in signals score
        elif c:
            w = c["weight"]
        else:
            w = MATRIX_DEFAULTS["custom_weight"]
        if fitted and ruled_out_by_stated(s, dims) and "weight" not in user.get(s, {}):
            w = 0
        if "weight" in user.get(s, {}):
            w = user[s]["weight"]
        out.append({"signal": s, "label": (user.get(s, {}).get("label") or (c or {}).get("label") or s),
                    "group": (c or {}).get("group", "Business-specific"), "weight": w, "fits_profile": fit,
                    "in_score": w > 0, "source": (c or {}).get("source", "your data (not in the wiki catalogue)"),
                    "evidence": (c or {}).get("evidence", "none"), "note": (c or {}).get("note", "")})
    return out


def latest_matrix(snaps, as_of):
    """{account key: ({signal: score}, latest date used)}: each signal's latest value on or before as_of; undated
    values count as current only when the signal has no dated value."""
    out = {}
    for k, by_date in snaps.items():
        cur, used = {}, {}
        for d in sorted((d for d in by_date if d is not None and d <= as_of)) + ([None] if None in by_date else []):
            for s, v in by_date[d].items():
                if d is None and s in cur:
                    continue
                cur[s], used[s] = v, d
        dates = [d for d in used.values() if d is not None]
        out[k] = (cur, max(dates) if dates else None)
    return out


def matrix_health(snaps, names, champ, weights, as_of, cfg, new=()):
    """The health() shape, scored with the matrix weights."""
    wcfg = dict(cfg, health_weights={w["signal"]: w["weight"] for w in weights})
    order = [w["signal"] for w in weights if w["weight"] > 0]
    by_acct = (champ or {}).get("by_account", {})
    latest = latest_matrix(snaps, as_of)
    out = {}
    for k in list(latest) + [k for k in by_acct if k not in latest]:
        sc, when = latest.get(k, ({}, None))
        sc = dict(sc)
        sc["champion"] = champion_score(by_acct.get(k))
        score, cov, band = combine({s: v for s, v in sc.items() if s in order}, wcfg) if order else \
            (None, 0.0, "not assessed: no signals")
        if k in new:
            score, band = None, NEW_BAND
        name = names[k] if k in names else by_acct[k]["account"]
        out[name] = {"score": score, "coverage": cov, "band": band, "as_of": when.isoformat() if when else "",
                     "signals": {s: (round(sc[s], 1) if sc.get(s) is not None else None) for s in order}}
    return out


def calib_outcomes(moves, share, only=None):
    """Outcomes for the calibration: avoidable churn, a month's contraction of at least `share` of the account's ARR,
    and accounts still holding ARR at the end of the file with neither (stayed). One outcome per account (the first
    event), as the back-test counts one per churn."""
    months, table, names, _ = balances(moves)
    reasons = defaultdict(dict)
    for m in moves:
        if m.get("churn_reason"):
            reasons[m["key"]][m["month"]] = m["churn_reason"]
    last_end = add_months(months[-1], 1) - dt.timedelta(days=1)
    first_arr, outcomes, unavoidable = {}, [], 0
    for k, row in table.items():
        if only is not None and k not in only:     # one segment's accounts, over the whole file's months
            continue
        for m in months:
            b, mv, e = row[m]
            if (b or 0) > 0.005 or (e or 0) > 0.005:
                first_arr[k] = None if m == months[0] and (b or 0) > 0.005 else m
                break
        event = False
        for m in months:
            b, mv, e = row[m]
            if b is None or b <= 0.005:
                continue
            if e is not None and e <= 0.005:
                if is_unavoidable(reasons[k].get(m, "")):
                    unavoidable += 1
                else:
                    outcomes.append((k, m, True, "churn"))
                event = True
            elif mv["contraction"] >= share * b:
                outcomes.append((k, m, True, "contraction"))
                event = True
            if event:
                break      # one outcome per account: the first churn or contraction
        _, _, e = row[months[-1]]
        if not event and e is not None and e > 0.005:
            outcomes.append((k, last_end, False, "stayed"))
    return months, names, first_arr, outcomes, unavoidable


def lowest_third_lift(pairs):
    """Churn rate of the lowest-scoring third over the rate of all: a scale-free lift for any signal."""
    if not pairs:
        return None
    base = sum(p for _, p in pairs) / len(pairs)
    size = left = max(1, math.ceil(len(pairs) / 3))
    groups, events = defaultdict(list), 0.0
    for v, p in pairs:
        groups[v].append(p)
    for v in sorted(groups):      # accounts tied at the cut share the places left, so row order can't decide
        take = min(left, len(groups[v]))
        events += take * sum(groups[v]) / len(groups[v])
        left -= take
    return round(events / size / base, 2) if base else None


def coin_toss_se(n_pos, n_neg):
    """Standard error of the AUC when a signal carries no information (the Mann-Whitney null), for these group sizes:
    sqrt((n_pos + n_neg + 1) / (12 n_pos n_neg)). About 0.1 for 12 churns among 40 accounts."""
    return math.sqrt((n_pos + n_neg + 1) / (12.0 * n_pos * n_neg)) if n_pos and n_neg else None


def calib_row(signal, pairs, cfg):
    """{accounts, events, AUC, lowest-third lift, coin-toss band, verdict} for one signal or score."""
    n, ev = len(pairs), sum(p for _, p in pairs)
    a = auc([v for v, p in pairs if p], [v for v, p in pairs if not p])
    se = coin_toss_se(ev, n - ev)
    gap = MATRIX_DEFAULTS["auc_z"] * se if se else None
    r = {"signal": signal, "accounts": n, "events": ev, "auc": a, "lift_lowest_third": lowest_third_lift(pairs),
         "coin_toss_band": [round(0.5 - gap, 2), round(0.5 + gap, 2)] if gap else None}
    if not n or a is None:
        r["verdict"] = "not tested"
    elif ev < cfg["backtest_min_churns"] or n < cfg["small_sample"]:
        r["verdict"] = "small sample"
    elif a < 0.5 - gap:
        r["verdict"] = "points the wrong way"
    elif a <= 0.5 + gap:
        r["verdict"] = "predicts nothing"
    else:
        r["verdict"] = "predicts"
    return r


def score_at_lead(points, wmap, cfg):
    """(score, event) for each tested outcome, scored with these weights (the champion left out: current only)."""
    w = {s: (0 if s == "champion" else v) for s, v in wmap.items()}
    wcfg = dict(cfg, health_weights=w or {"x": 1})
    out = []
    for near, pos in points:
        if not any(w.get(s, 0) > 0 for s in near):
            continue
        sc, _cov, band = combine({s: v for s, v in near.items() if w.get(s, 0) > 0}, wcfg)
        if sc is not None and band in ("Green", "Yellow", "Red"):
            out.append((sc, pos))
    return out


def calibrate(snaps, weights, moves, cfg, profile, excluded=(), only=None):
    """Each signal's and the whole score's AUC and lift against churn or contraction, read a fixed lead before each
    outcome, with the small-sample guards of the back-test; recommended weights from the excess AUC of the signals
    that predict, withheld when the history is too small."""
    lead = cfg["backtest_lead_days"]
    share = (profile or {}).get("contraction_share", MATRIX_DEFAULTS["contraction_share"])
    base = {"lead_days": lead, "outcome": f"churn, or a month's contraction of {round(100 * share)}% or more of "
            "the account's ARR", "contraction_share": share, "rows": [], "score": None,
            "recommended_weights": None, "small_sample": True}
    if not moves:
        return {**base, "status": "not tested on your data: " + absent("--arr-movements", "no arr_movements file"),
                "recommendation_note": "no history: keep the start weights"}
    months, names, first_arr, outcomes, unavoidable = calib_outcomes(moves, share, only)
    if not any(o[2] for o in outcomes):
        return {**base, "status": "not tested on your data: no churn or contraction in arr_movements",
                "recommendation_note": "no outcomes to test against: keep the start weights"}
    wmap = {w["signal"]: w["weight"] for w in weights}
    per_signal, points, too_new = defaultdict(list), [], 0
    events, unscored = Counter(), 0
    for k, when, pos, kind in outcomes:
        point = when - dt.timedelta(days=lead)
        start = first_arr.get(k)
        if start is not None and add_months(start, cfg["backtest_min_tenure_months"]) > point:
            too_new += 1
            continue
        near = {}
        for d in sorted(d for d in snaps.get(k, {}) if d is not None and point - dt.timedelta(days=92) < d <= point):
            near.update(snaps[k][d])
        for s, v in near.items():
            per_signal[s].append((v, pos))
        points.append((near, pos))
        if pos and score_at_lead([(near, pos)], wmap, cfg):
            events[kind] += 1
        elif pos:
            unscored += 1
    small_n, min_ev = cfg["small_sample"], cfg["backtest_min_churns"]
    row = lambda signal, pairs: calib_row(signal, pairs, cfg)  # noqa: E731
    score_pairs = score_at_lead(points, wmap, cfg)

    rows = []
    for w in weights:
        s = w["signal"]
        if s == "champion" or (CAT.get(s) and not CAT[s]["dated"]):
            rows.append({"signal": s, "accounts": 0, "events": 0, "auc": None, "lift_lowest_third": None,
                         "verdict": "not tested", "why": "current status only; no dated history"})
        else:
            rows.append(row(s, per_signal.get(s, [])))
    score = row("whole score", score_pairs)
    small = score["verdict"] in ("small sample", "not tested")
    out = {**base, "status": "tested", "events": dict(events), "excluded_unavoidable": unavoidable,
           "excluded_new": too_new, "events_without_score": unscored, "rows": rows, "score": score, "small_sample": small, "_points": points,
           "file_months": [months[0].strftime("%Y-%m"), months[-1].strftime("%Y-%m")]}
    tested = [r for r in rows if r["verdict"] not in ("not tested",)]
    best = max((r for r in tested if r["auc"] is not None), key=lambda r: r["auc"], default=None)
    if small:
        out["recommendation_note"] = (f"History too small to re-weight (fewer than {min_ev} churns or contractions, "
                                      f"or fewer than {small_n} accounts, at the {lead}-day lead): keep the start "
                                      "weights and review each churned account against its score history")
        return out
    # a signal with its own small sample (or untested) gets no recommendation and keeps its start weight
    excess = {r["signal"]: max(0.0, r["auc"] - 0.5) if r["verdict"] == "predicts" and r["signal"] not in excluded
              else 0.0 for r in tested if r["verdict"] != "small sample"}
    tot = sum(excess.values())
    if tot:
        out["recommended_weights"] = {s: round(100 * v / tot) for s, v in excess.items()}
        out["recommendation_note"] = (
            "Weights in proportion to each signal's AUC above a coin toss (0.5), only for signals that predict; "
            "signals that predict nothing, point the wrong way or do not fit the stated profile get 0; current-only "
            "signals (champion) and signals with too small a sample of their own keep their start weight. These are "
            "in-sample: check them on a later period before trusting them")
        if best and score["auc"] is not None and best["auc"] >= score["auc"]:
            out["recommendation_note"] += (f". {best['signal']} alone (AUC {best['auc']:.2f}) does as well as the "
                                           f"whole score (AUC {score['auc']:.2f}): the simpler rule is the better tool")
    else:
        out["recommendation_note"] = "No signal predicts churn or contraction on this history: keep the start " \
                                     "weights and look for better inputs"
    return out


BAND_ACTIONS = [
    {"band": "Green", "trigger": "none", "action": "normal cadence; look for expansion", "owner": "CSM",
     "within_days": ""},
    {"band": "Yellow", "trigger": "entered yellow, or fell 10+ points in 30 days", "action":
     "extra check-in; review the success plan", "owner": "CSM", "within_days": 14},
    {"band": "Red", "trigger": "entered red", "action": "risk plan with the manager; executive sponsor call",
     "owner": "CSM and CS manager", "within_days": 7},
    {"band": "Any", "trigger": "renewal within 120 days and not green", "action": "add to the renewal risk review",
     "owner": "renewal owner", "within_days": "weekly"},
]
SEGMENT_ACTIONS = {
    "smb": {"band": "Red (SMB)", "trigger": "entered red", "action": "automated email and in-product contact; a "
            "person from the pooled team joins on the risk trigger", "owner": "pooled CS", "within_days": 7},
    "enterprise": {"band": "Red (enterprise)", "trigger": "entered red, or the champion left",
                   "action": "executive sponsor call and a check of every relationship held in the account",
                   "owner": "CSM and CS manager", "within_days": 7},
    "usage": {"band": "Any (usage)", "trigger": "burn ratio 1.2+ or run-out before renewal",
              "action": "open the early-renewal talk with a bigger commitment", "owner": "account owner",
              "within_days": 14},
    "plg": {"band": "Any (PLG)", "trigger": "expansion-ready usage high and no owner", "action":
            "route the account to a person (product signals decide when a human joins)", "owner": "sales assist",
            "within_days": 7},
}


def build_matrix(rows, sig, sig_info, long_rows, long_info, usage, champ, profile, moves, as_of, cfg, legacy_hl,
                 only=None, company=None, new=(), wide=None):
    """The health matrix document, the health scores the at-risk list uses, and whether the matrix is fitted. For one
    segment: `only` is its account keys and `company` the company-wide document to fall back on."""
    fitted = bool(profile) or bool(long_rows)
    long_names = sorted({r.get("signal", "") for r in long_rows if r.get("signal")})
    dims = detect_profile(profile, rows, sig_info, long_names, usage)
    burn = burn_history(rows, usage)
    snaps, specs, names = matrix_snapshots(sig, long_rows, burn, dims, profile, cfg, value_tiers(rows), wide)
    if "support_by_tier" not in specs and any("support_by_tier" in v for by_date in snaps.values() for v in by_date.values()):
        specs["support_by_tier"] = {"scale": "percentile within tier (annual value thirds)", "direction": "lower"}
    present = {s for by_date in snaps.values() for v in by_date.values() for s in v}
    weights = matrix_weights(present, dims, profile, cfg, fitted, champ)
    for w in weights:
        sp = specs.get(w["signal"])
        w["scale"] = sp["scale"] if sp else ("built-in" if w["signal"] in SIGNALS or w["signal"] == "commitment_burn"
                                             else "percentile")
        w["direction"] = sp["direction"] if sp else ("test the direction" if w["signal"] in ("support",
                                                                                             "late_payment")
                                                     else "higher is healthier")
        if sp and sp.get("from"):
            w["from"] = sp["from"]
    user = (profile or {}).get("signals", {})
    excluded = {w["signal"] for w in weights if ruled_out_by_stated(w["signal"], dims) and
                "weight" not in user.get(w["signal"], {})}
    cal = calibrate(snaps, weights, moves, cfg, profile, excluded, only)
    flags = []
    ranked = [w["label"] for w in weights if w["scale"] == COMPANY_RANK]
    if ranked:
        flags.append({"kind": "note", "signal": "", "text": f"{', '.join(ranked)}: fewer than {cfg['segment_rank_min_accounts']} "
                      "accounts in this segment, so the percentile is the account's place in the whole company, not in the "
                      "segment (segment_rank_min_accounts)"})
    used = "start"
    points = cal.pop("_points", [])
    asked = (profile or {}).get("weights") == "recommended"
    if company is not None and cal["small_sample"]:
        borrowed = fall_back(cal, company, weights, excluded, profile, asked)
        if borrowed:
            used, asked = "recommended, company-wide", False
    if asked:
        if cal.get("recommended_weights"):
            used = "recommended"
            for w in weights:
                if w["signal"] in cal["recommended_weights"]:
                    w["weight"] = cal["recommended_weights"][w["signal"]]
                    w["in_score"] = w["weight"] > 0
            r = calib_row("score in use (recommended weights, in-sample)",
                          score_at_lead(points, {w["signal"]: w["weight"] for w in weights}, cfg), cfg)
            r.update(weights="recommended", note="in-sample: these weights were fitted on the same history, so this "
                     "row flatters them; check them on a later period")
            cal["score_in_use"] = r
        else:
            why = cal.get("recommendation_note", "there is no calibration")
            flags.append({"kind": "note", "signal": "", "text": "recommended weights were asked for, but "
                          + why[:1].lower() + why[1:] + "; the start weights are used"})
    if fitted:
        hl = matrix_health(snaps, names, champ, weights, as_of, cfg, new)
    else:
        hl = legacy_hl
    for w in weights:
        s, c = w["signal"], CAT.get(w["signal"])
        if w["fits_profile"] is False:
            why = ", ".join(f"{k} {dims[k]['value']}" for k in PROFILE_DIMS if dims[k]["value"] and any(
                k in alt for alt in (c["applies"] or [])))
            if ruled_out_by_stated(s, dims):
                flags.append({"kind": "mismatch", "signal": s, "text": f"{w['label']} is scored, but it does not fit "
                              f"this business ({why}); it is left out of the score" +
                              ("" if w["weight"] == 0 else " unless you weight it yourself (you did)")})
            else:
                flags.append({"kind": "mismatch", "signal": s, "text": f"{w['label']} may not fit this business "
                              f"({why}, detected, not confirmed): state the profile to fit the score"})
        if c and s in ("csm_sentiment",):
            flags.append({"kind": "note", "signal": s, "text": c["note"]})
        if s == "usage":
            flags.append({"kind": "note", "signal": s, "text": c["note"]})
    for c in CATALOGUE:
        if c["id"] in present or c["id"] == "champion" or not fits_specifically(c, dims):
            continue
        how = "stated" if any(dims[k]["how"] == "stated" for alt in c["applies"] for k in alt if k in PROFILE_DIMS) \
            or any("given" in alt for alt in c["applies"]) else "detected"
        add = ("give --usage with a commitment on each contract, or " if c["id"] == "commitment_burn" else "") + \
            f"add it as a long-format signal ({c['id']})" if c["names"] else \
            "add seats_used and seats_purchased to the health signals"
        flags.append({"kind": "missing", "signal": c["id"], "text": f"{c['label']} fits this business ({how} "
                      f"profile) but is not in your data: {add}"})
    if "commitment_burn" in present and not any(w["signal"] == "commitment_burn" and w["in_score"] for w in weights):
        flags.append({"kind": "note", "signal": "commitment_burn", "text": "commitment burn is available and calibrated "
                      "below, but not in the score: state pricing usage or hybrid in a profile to score it"})
    for r in cal["rows"]:
        if r["verdict"] == "predicts nothing":
            flags.append({"kind": "predicts nothing", "signal": r["signal"], "text": f"{r['signal']} predicts nothing "
                          f"on this history (AUC {r['auc']:.2f}, inside the coin-toss band "
                          f"{r['coin_toss_band'][0]}-{r['coin_toss_band'][1]} for this sample): drop it or rework it"})
        elif r["verdict"] == "points the wrong way":
            flags.append({"kind": "wrong direction", "signal": r["signal"], "text": f"{r['signal']} points the wrong "
                          f"way (AUC {r['auc']:.2f}, below the coin-toss band): accounts scoring better on it churned "
                          "more; test the reverse "
                          "direction before weighting it"})
    segment, pricing, motion = dims["segment"]["value"], dims["pricing"]["value"], dims["motion"]["value"]
    if segment == "enterprise" or (segment is None and cal.get("small_sample")):
        flags.append({"kind": "note", "signal": "", "text": "few renewals a year: keep the score simple and review "
                      "each churned account against its score history"})
    bands = list(BAND_ACTIONS)
    for key in (segment, "usage" if pricing in ("usage", "hybrid") else None, "plg" if motion in ("plg", "hybrid")
                else None):
        if key in SEGMENT_ACTIONS:
            bands.append(SEGMENT_ACTIONS[key])
    accounts = sorted(({"account": a, **h} for a, h in hl.items()),
                      key=lambda x: (x["score"] is None, x["score"] if x["score"] is not None else 0, x["account"]))
    tot = sum(w["weight"] for w in weights if w["in_score"])
    for w in weights:
        w["share_pct"] = round(100 * w["weight"] / tot, 1) if tot and w["in_score"] else 0.0
    doc = {"skill": "revops-renewals", "as_of": as_of.isoformat(),
           "mode": "fitted to your profile" if fitted else "pack default", "weights_used": used,
           "profile": {k: dims[k] for k in PROFILE_DIMS},
           "business_specifics": {k: dims[k]["value"] for k in ("key_integrations", "success_milestones")},
           "definition": {"unit": "account", "scale": "0-100",
                          "bands": {"Green": f"{cfg['health_green']}-100",
                                    "Yellow": f"{cfg['health_red']}-{cfg['health_green']}",
                                    "Red": f"0-{cfg['health_red']}"},
                          "refresh": "each run; keep monthly snapshots so the score can be tested",
                          "not_scored": f"accounts paying for fewer than {cfg['backtest_min_tenure_months']} months "
                                        "(left out of the calibration)",
                          "min_coverage": cfg["health_min_coverage"],
                          "outcome": cal["outcome"] + f", read {cfg['backtest_lead_days']} days ahead",
                          "owner_of_definition": "CS operations", "owner_of_actions": "the account's CSM"},
           "inputs": weights, "flags": flags, "bands": bands, "calibration": cal, "accounts": accounts,
           "inputs_read": {k: v for k, v in (("signals_long", {x: y for x, y in long_info.items() if x != "raw"}),)
                           if long_info}}
    return doc, hl, fitted


def fall_back(cal, company, weights, excluded, profile, asked):
    """A segment whose own history is too small: the company-wide calibration, labelled as such, and its recommended
    weights when the profile asks for recommended ones. True when the weights were borrowed."""
    cc = company["calibration"]
    ok = not cc["small_sample"]
    rec = cc.get("recommended_weights") if ok else None
    own = (profile or {}).get("_own_weights", set())        # weights the segment's own block states win
    new = {w["signal"]: 0 if w["signal"] in excluded else rec[w["signal"]] for w in weights
           if w["signal"] in rec and w["signal"] not in own} if rec else {}
    after = {w["signal"]: new.get(w["signal"], w["weight"]) for w in weights}
    use = bool(asked and new and any(after.values()))
    if use:
        for w in weights:
            w["weight"] = after[w["signal"]]
            w["in_score"] = w["weight"] > 0
    text = ("This segment's own history is too small to calibrate, so no weights are recommended for it. " +
            (f"Company-wide, all segments together, the score has AUC {cc['score']['auc']:.2f} ({cc['score']['verdict']}); "
             "that is not evidence about this segment" if ok else
             "The company-wide history is too small as well") +
            ("; the company-wide recommended weights are in use" if use else "; the start weights are in use"))
    if use:
        cal["recommendation_note"] = cal["recommendation_note"].replace("keep the start weights and review",
                                                                        "review")
    cal["fallback"] = {"source": "company-wide calibration" if ok else "none: company-wide history too small as well",
                       "score": cc["score"] if ok else None, "recommended_weights": rec, "weights_applied": use,
                       "text": text}
    return use


def seg_key(s):
    """A segment label for matching: case, spaces and punctuation don't count; letters of any script do."""
    return re.sub(r"[\W_]+", " ", str(s or "").casefold()).strip()


def segment_labels(rows, sig, long_rows, contacts, as_of):
    """({account key: {source: labels}}, {source: column}). Contracts: the open ones, else the latest that has a label.
    Signals: the latest date that has one (a customer that moved segment is not a conflict). Contacts: all."""
    out, cols = defaultdict(dict), {}
    for source, items in (("contracts", [(r["_c"].get("_raw") or {}, r["account"], r) for r in rows]),
                          ("signals", [(r["_raw"], r.get("account", ""), r) for r in sig]),
                          ("long signals", [(r["_raw"], r.get("account", ""), r) for r in long_rows]),
                          ("contacts", [(r["_raw"], r.get("account", ""), r) for r in contacts])):
        col = rl.pick_columns(sorted({h for raw, _, _ in items for h in raw}), SEGMENT_COLUMN, LABELS).get("segment")
        if not col:
            continue
        cols[source] = col
        per = defaultdict(list)
        for raw, account, r in items:
            label = str(raw.get(col) or "").strip()
            if not seg_key(label) or not norm_key(account):
                continue
            if source == "contracts":
                st = r["_c"]["fields"].get("start_date")
                when = (is_open(r), dt.date.min if is_open(r) or not usable(st) else st["value"])
            elif source == "contacts":
                when = 0
            else:
                if r["_date"] and r["_date"] > as_of:
                    continue
                when = r["_date"] or dt.date.min
            per[norm_key(account)].append((when, label))
        for k, xs in per.items():
            last = max(w for w, _ in xs)
            out[k][source] = sorted({x for w, x in xs if w == last})
    return out, cols


def assign_segments(keys, labels, blocks):
    """{account key: (block or None, label text, reason it uses the company-wide matrix, conflict)}."""
    to = {seg_key(x): name for name, b in blocks.items() for x in [name] + b.get("labels", [])}
    out = {}
    for k in keys:
        found_in = labels.get(k, {})
        seen = {}
        for xs in found_in.values():
            for x in xs:
                seen.setdefault(seg_key(x), x)
        names = sorted(seen.values())
        hit = {to.get(x) for x in seen}
        text = "; ".join(names)
        if not seen:
            out[k] = (None, "", "no segment", "")
        elif len(hit) == 1 and None not in hit:
            out[k] = (hit.pop(), text, "", "")
        elif len(seen) > 1:
            where = "; ".join(f"{src}: {', '.join(xs)}" for src, xs in found_in.items())
            out[k] = (None, text, "conflicting segments", where)
        else:
            out[k] = (None, text, "segment not in the profile", "")
    return out


def segment_profile(profile, block):
    """The company's profile with what the block names on top; signals are merged signal by signal, key by key."""
    p = {k: v for k, v in profile.items() if k not in ("segments", "signals")}
    p.update({k: v for k, v in block.items() if k not in ("labels", "bands", "signals")})
    sigs = {k: dict(v) for k, v in profile.get("signals", {}).items()}
    for k, v in block.get("signals", {}).items():
        sigs[k] = {**sigs.get(k, {}), **v}
    p["signals"] = sigs
    p["_own_weights"] = {k for k, v in block.get("signals", {}).items() if "weight" in v}
    return p


SEGMENT_CAUTION = ("Each segment has its own weights, percentiles and bands, so a score of 70 in one does not mean the "
                   "same risk as 70 in another. Compare bands across segments, not scores: the at-risk list is ranked "
                   "by band, then annual value")


def segment_differences(docs):
    """Signals that behave differently in two segments, when neither sample is small: one predicts and the other points
    the wrong way; or one predicts, the other shows nothing, and the gap between the two AUCs is itself beyond noise."""
    out, names = [], list(docs)
    tested = {n: {r["signal"]: r for r in d["calibration"]["rows"] if r["verdict"] in (
        "predicts", "predicts nothing", "points the wrong way")} for n, d in docs.items()}
    way = {n: {w["signal"]: w["direction"] for w in d["inputs"]} for n, d in docs.items()}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for s in [x for x in tested[a] if x in tested[b] and way[a][x] == way[b][x]]:
                hi, lo = sorted((a, b), key=lambda n: -tested[n][s]["auc"])
                x, y = tested[hi][s], tested[lo][s]
                if x["verdict"] != "predicts" or y["verdict"] == "predicts":
                    continue
                se = math.sqrt(sum(coin_toss_se(r["events"], r["accounts"] - r["events"]) ** 2 for r in (x, y)))
                wrong = y["verdict"] == "points the wrong way"
                if not wrong and x["auc"] - y["auc"] <= MATRIX_DEFAULTS["auc_z"] * se:
                    continue
                out.append({"signal": s, "kind": "opposite directions" if wrong else "predicts in one only",
                            "predicts_in": hi, "auc_predicts": x["auc"], "other": lo, "auc_other": y["auc"],
                            "text": f"{s} predicts in {hi} (AUC {x['auc']:.2f}, {x['events']} events in {x['accounts']} "
                                    f"accounts) but " + ("points the wrong way" if wrong else "predicts nothing") +
                                    f" in {lo} (AUC {y['auc']:.2f}, {y['events']} events in {y['accounts']} accounts): "
                                    "weight it by segment, not company-wide"})
    return out


ACCOUNT_COLS = ["account", "segment_label", "segment", "matrix_used", "why_company_wide", "score", "band", "coverage",
                "signals_date", "weights_used", "company_wide_score", "company_wide_band", "annual_value", "currency"]


def open_value(rows):
    """{account key: {currency: annual value of open and past-renewal contracts}}."""
    out = defaultdict(lambda: defaultdict(float))
    for r in rows:
        if (is_open(r) or r["status"].startswith("past renewal")) and isinstance(r["annual_value"], (int, float)):
            out[norm_key(r["account"])][r["currency"]] += r["annual_value"]
    return out


def build_segments(rows, sig, sig_info, long_rows, long_info, usage, champ, contacts, profile, moves, as_of, cfg,
                   company, hl, new=()):
    """One health matrix per segment beside the company-wide one: (the document, the scores with each account on its
    own matrix, {account key: row for health_accounts.csv}, {account key: red line})."""
    blocks = profile["segments"]
    labels, cols = segment_labels(rows, sig, long_rows, contacts, as_of)
    names = {}
    for a in [r["account"] for r in rows] + list(hl) + [m["account"] for m in moves or []]:
        names.setdefault(norm_key(a), a)
    seg = assign_segments(names, labels, blocks)
    by_key = {norm_key(a): (a, h) for a, h in hl.items()}
    docs, scores, reds = {}, dict(by_key), {}
    for name, block in blocks.items():
        only = {k for k, x in seg.items() if x[0] == name}
        mine = lambda xs: [r for r in xs if norm_key(r.get("account", "")) in only]  # noqa: E731
        bands = block.get("bands", {})
        c = dict(cfg, health_green=bands.get("green", cfg["health_green"]), health_red=bands.get("red",
                                                                                                cfg["health_red"]))
        if c["health_red"] >= c["health_green"]:
            raise InputError(f"profile: segments.{name}: the red band's line must be below the green one")
        r_, s_, l_ = mine(rows), mine(sig), mine(long_rows)
        info = dict(sig_info, columns=[x for x in sig_info.get("columns", []) if any(r.get(x) for r in s_)])
        ch = dict(champ, by_account={k: v for k, v in champ["by_account"].items() if k in only}) if champ else None
        doc, h, _ = build_matrix(r_, s_, info, l_, long_info, usage if burn_history(r_, usage) else None, ch,
                                 segment_profile(profile, block), moves, as_of, c, {}, only, company, new,
                                 (sig, long_rows, value_tiers(rows)))
        doc = {"segment": name, "labels": [name] + block.get("labels", []), "accounts_in_segment": len(only),
               **{k: v for k, v in doc.items() if k not in ("skill", "as_of", "inputs_read")}}
        doc["mode"] = "fitted to this segment"
        docs[name] = doc
        for a, x in h.items():
            scores[norm_key(a)] = (by_key.get(norm_key(a), (a,))[0], x)
            reds[norm_key(a)] = c["health_red"]
    value = open_value(rows)
    live = {k for k in by_key if k} | {norm_key(r["account"]) for r in rows if is_open(r) or r["status"].startswith("past renewal")}
    accounts = {}
    for k in sorted(live, key=lambda k: (names[k], k)):
        if not k:     # rows with no account name: nobody to act on
            continue
        block, label, why, _ = seg[k]
        h, co, v = scores.get(k, (None, None))[1], by_key.get(k, (None, None))[1], value.get(k, {})
        none = {"score": None, "band": "not assessed: no signals", "coverage": "", "as_of": ""}
        h, co = h or none, co or none
        accounts[k] = {
            "account": by_key.get(k, (names[k],))[0], "segment_label": label, "segment": block or "",
            "matrix_used": block or "company-wide", "why_company_wide": why,
            "score": "" if h["score"] is None else h["score"], "band": h["band"], "coverage": h["coverage"],
            "signals_date": h["as_of"], "weights_used": (docs[block] if block else company)["weights_used"],
            "company_wide_score": "" if co["score"] is None else co["score"], "company_wide_band": co["band"],
            "annual_value": round(next(iter(v.values())), 2) if len(v) == 1 else
            "; ".join(f"{round(x, 2)} {c}" for c, x in sorted(v.items())),
            "currency": next(iter(v)) if len(v) == 1 else ""}
    on_company = [{"account": x["account"], "label": x["segment_label"], "reason": x["why_company_wide"]}
                  for x in accounts.values() if not x["segment"]]
    unseen = sorted({m["key"] for m in moves or [] if not seg[m["key"]][0]})
    out = {"caution": SEGMENT_CAUTION, "columns_read": cols, "matrices": docs, "differences": segment_differences(docs),
           "company_wide_accounts": on_company,
           "company_wide_by_reason": dict(sorted(Counter(x["reason"] for x in on_company).items())),
           "unmapped_labels": dict(sorted(Counter(x["label"] for x in on_company if x["reason"] ==
                                                  "segment not in the profile").items())),
           "conflicts": [{"account": names[k], "found": x[3]} for k, x in sorted(seg.items()) if x[3]],
           "movement_accounts_without_segment": len(unseen),
           "limits": ["an account's segment today is applied to its whole history",
                      "segments are read from your files, never worked out from size",
                      "customers in arr_movements with no segment are in the company-wide calibration only; if they "
                      "are mostly churned ones, the segments' own history looks better than it was"]}
    return out, {a: h for a, h in scores.values()}, accounts, reds


def rank_by_band(risk, accounts):
    """At-risk accounts across segments: tier, then band, then one currency at a time, largest annual value first.
    Never by score: scores under different weights don't compare."""
    band = lambda r: next((i for i, b in enumerate(("Red", "Yellow", "not ")) if r["band"].startswith(b)),  # noqa: E731
                          3)
    risk.sort(key=lambda r: (r["tier"] != "action", band(r), not r["currency"], r["currency"],
                             -r["annual_value"] if isinstance(r["annual_value"], (int, float)) else 0, r["account"]))
    for i, r in enumerate(risk, 1):
        a = accounts.get(norm_key(r["account"]), {})
        r.update(risk_rank=i, segment=a.get("segment", ""), matrix_used=a.get("matrix_used", "company-wide"))


def segment_table(sg, company):
    """One line per matrix: the company-wide one first."""
    def line(name, d, n):
        cal, b = d["calibration"], d["definition"]["bands"]
        sc = cal.get("score") or {}
        own = (f"AUC {sc['auc']:.2f}, {sc['verdict']}" if cal["status"] == "tested" and sc.get("auc") is not None else
               cal["status"])
        fb = cal.get("fallback")
        return [name, str(n), ", ".join(f"{k} {v['value']}" for k, v in d["profile"].items() if v["value"]) or "-",
                ", ".join(f"{w['signal']} {w['share_pct']}%" for w in d["inputs"] if w["in_score"]) or "-",
                d["weights_used"], f"Green {b['Green']}, Red {b['Red']}",
                own + (f"; falls back to: {fb['source']}" if fb else "")]
    return table(["Matrix", "Accounts", "Profile", "Weights in the score", "Weights used", "Bands", "Calibration"],
                 [line("company-wide", company, len(company["accounts"]))] +
                 [line(n, d, d["accounts_in_segment"]) for n, d in sg["matrices"].items()])


def segment_notes(sg):
    """What differs between segments, who uses the company-wide matrix, and conflicts."""
    L = [f"- **behaves differently by segment**: {x['text']}" for x in sg["differences"]]
    for n, d in sg["matrices"].items():
        if not d["accounts_in_segment"]:
            L.append(f"- no account carries the segment {n} (labels read: {', '.join(d['labels'])})")
        elif d["calibration"].get("fallback"):
            L.append(f"- {n}: {d['calibration']['fallback']['text']}")
    if not sg["columns_read"]:
        L.append("- no segment column was found on contracts, signals or contacts, so every account uses the "
                 "company-wide matrix")
    by = sg["company_wide_by_reason"]
    if by:
        who = [x["account"] for x in sg["company_wide_accounts"]]
        L.append(f"- on the company-wide matrix: {plural(len(who), 'account')} (" + ", ".join(
            f"{k} {n}" for k, n in by.items()) + f"): {', '.join(who[:8])}{', ...' if len(who) > 8 else ''}")
    if sg["unmapped_labels"]:
        L.append("- labels to add to a segment's `labels` in the profile: " + ", ".join(
            f"{md_cell(k)} ({n})" for k, n in sg["unmapped_labels"].items()))
    L += [f"- conflicting segments for {x['account']} ({md_cell(x['found'])}): fix the records"
          for x in sg["conflicts"][:20]]
    if sg["movement_accounts_without_segment"]:
        L.append(f"- {plural(sg['movement_accounts_without_segment'], 'customer')} in arr_movements with no usable segment: "
                 "in the company-wide calibration only")
    return L


def segments_md(doc, accounts):
    sg = doc["segments"]
    L = ["", "## Segments", "", "Everything above is the company-wide matrix, over all accounts. " + sg["caution"] + ".",
         ""] + segment_table(sg, doc) + [""] + segment_notes(sg)
    L += ["", "### Every account and the matrix it uses", ""]
    L += table(["Account", "Segment label", "Matrix used", "Why company-wide", "Score", "Band", "Company-wide score"],
               [[x["account"], x["segment_label"], x["matrix_used"], x["why_company_wide"], fmt_value(x["score"]) if
                 x["score"] != "" else "", x["band"], fmt_value(x["company_wide_score"]) if
                 x["company_wide_score"] != "" else ""] for x in accounts.values()])
    for name, d in sg["matrices"].items():
        L += ["", f"## Segment: {name}", ""]
        if not d["accounts_in_segment"]:
            L.append("No account carries this segment.")
            continue
        body = matrix_md({**d, "as_of": doc["as_of"]})[2:]
        L += ["#" + x if x.startswith("## ") else x for x in body]
    return L


def matrix_md(doc):
    """health_matrix.md in the order of the wiki's customer health score spec."""
    L = ["# Customer health matrix", "",
         f"As of {doc['as_of']}. Mode: {doc['mode']}" + ("" if doc["mode"] != "pack default" else
                                                         " (no profile and only the built-in signals: the score "
                                                         "is the pack's health score; state a profile to fit it)") +
         f". Weights used: {doc['weights_used']}.", "", "## Profile", ""]
    L += table(["Dimension", "Value", "How"], [[k, v["value"] or "", v["how"]] for k, v in doc["profile"].items()])
    bs = doc["business_specifics"]
    if bs["key_integrations"] or bs["success_milestones"]:
        L += ["", f"Key integrations: {', '.join(bs['key_integrations']) or 'none listed'}. Success milestones: "
              f"{', '.join(bs['success_milestones']) or 'none listed'}."]
    d = doc["definition"]
    L += ["", "## 1. Definition", ""]
    L += table(["Item", "Value"], [["Unit scored", d["unit"]], ["Scale", d["scale"]],
                                   ["Bands", ", ".join(f"{b} {r}" for b, r in d["bands"].items())],
                                   ["Refresh", d["refresh"]], ["Not scored", d["not_scored"]],
                                   ["Band needs", f"{round(100 * d['min_coverage'])}% of the weight present"],
                                   ["Outcome it predicts", d["outcome"]],
                                   ["Owner of definition", d["owner_of_definition"]],
                                   ["Owner of actions", d["owner_of_actions"]]])
    L += ["", "## 2. Inputs and weights", ""]
    L += table(["Signal", "Group", "Weight", "Share", "Direction", "Scale", "Fits profile", "Source"],
               [[f"{w['label']} (`{w['signal']}`)", w["group"], fmt_value(w["weight"]),
                 f"{w['share_pct']}%" if w["in_score"] else "not in score", w["direction"], w["scale"],
                 {True: "yes", False: "no", None: "your signal"}[w["fits_profile"]],
                 f"[{w['evidence']}]({w['source']})" if w["source"].startswith("http") else w["source"]]
                for w in doc["inputs"]])
    L += ["", "Start weights are [pack default]: shapes to copy, not proven weights. The calibration below says "
          "which ones the history supports."]
    L += ["", "## Flags", ""]
    L += [f"- **{f['kind']}**: {f['text']}" for f in doc["flags"]] or ["None."]
    L += ["", "## 3. Bands and actions", ""]
    L += table(["Band", "Trigger", "Action", "Owner", "Within (days)"],
               [[b["band"], b["trigger"], b["action"], b["owner"], str(b["within_days"])] for b in doc["bands"]])
    cal = doc["calibration"]
    L += ["", "## 4. Calibration", ""]
    if cal.get("status") != "tested":
        L += [f"{cal['status']}. {cal['recommendation_note']}."]
    else:
        ev = cal["events"]
        L += [f"Each account's signals {cal['lead_days']} days before its outcome ({cal['outcome']}), movements "
              f"{cal['file_months'][0]} to {cal['file_months'][1]}: {ev.get('churn', 0)} churns and "
              f"{ev.get('contraction', 0)} contractions. Left out: {cal['excluded_unavoidable']} unavoidable churns, "
              f"{cal['excluded_new']} outcomes on accounts too new" +
              (f", {cal['events_without_score']} churns or contractions with too few signals at that date to score"
               if cal.get("events_without_score") else "") + ". AUC is the chance an account that churned or "
              "shrank scored below one that stayed (0.5 is a coin toss; about 0.7 or more is useful, a practitioner "
              "bar from simulated data). A signal predicts only when its AUC is outside the coin-toss band (0.5 plus "
              "or minus 1.96 no-signal standard errors for its sample). Lift is the event rate of the lowest-scoring "
              "third over the rate of all.", ""]
        rec = cal.get("recommended_weights") or {}
        L += table(["Signal", "Accounts", "Events", "AUC", "Lift (lowest third)", "Verdict", "Recommended weight"],
                   [[r["signal"], str(r["accounts"]), str(r["events"]),
                     f"{r['auc']:.2f}" if r["auc"] is not None else "", fmt_value(r["lift_lowest_third"]) if
                     r["lift_lowest_third"] is not None else "", r["verdict"],
                     str(rec[r["signal"]]) if r["signal"] in rec else ""]
                    for r in cal["rows"] + [cal["score"]] + ([cal["score_in_use"]] if cal.get("score_in_use") else [])])
        L += ["", f"Recommendation: {cal['recommendation_note']}."]
    if cal.get("fallback"):
        L += ["", cal["fallback"]["text"] + "."]
    L += ["", "## Accounts", ""]
    L += ["Every account with a signal, lowest score first. Snapshot is the latest signal date used: an old one "
          "usually means the account has already left (the at-risk list keeps only accounts with an open contract).",
          ""]
    L += table(["Account", "Score", "Band", "Coverage", "Snapshot", "Signals"],
               [[a["account"], fmt_value(a["score"]) if a["score"] is not None else "", a["band"],
                 fmt_value(a["coverage"]), a["as_of"], "; ".join(f"{s} {fmt_value(v)}" for s, v in a["signals"].items()
                                                     if v is not None)] for a in doc["accounts"]])
    return L


def matrix_calibration_line(doc):
    cal = doc["calibration"]
    if cal.get("status") != "tested":
        return f"Calibration of the health matrix: {cal['status']}."
    sc = cal["score"]
    t = (f"Calibration of the health matrix ({cal['lead_days']} days ahead, against {cal['outcome']}): the score with "
         "the start weights has AUC " + (f"{sc['auc']:.2f}" if sc["auc"] is not None else "n/a") +
         f" ({sc['verdict']})")
    u = cal.get("score_in_use")
    if u:
        t += (", and with the recommended weights now in use AUC " + (f"{u['auc']:.2f}" if u["auc"] is not None
                                                                     else "n/a") + " (in-sample: it flatters them)")
    return t + ". " + cal["recommendation_note"] + "."


def matrix_report(doc):
    """The report's short health-matrix section (fitted mode only); the full matrix is in health_matrix.md."""
    cal = doc["calibration"]
    ins = [w for w in doc["inputs"] if w["in_score"]]
    dims = ", ".join(f"{k} {v['value']}" for k, v in doc["profile"].items() if v["value"]) or "no dimension stated"
    L = ["## Health matrix", "",
         f"Fitted to your profile ({dims}); "
         f"weights used: {doc['weights_used']}. The at-risk list above uses this score. In the score: "
         + ", ".join(f"{w['signal']} {w['share_pct']}%" for w in ins) + ". Full matrix: health_matrix.md.", ""]
    for f in doc["flags"]:
        if f["kind"] != "note":
            L.append(f"- {f['kind']}: {f['text']}")
    if cal.get("status") == "tested":
        L += ["", matrix_calibration_line(doc)]
    else:
        L += ["", f"Calibration: {cal['status']}."]
    sg = doc.get("segments")
    if sg:
        L[2] = L[2].replace("The at-risk list above uses this score. ",
                            "This is the company-wide matrix; accounts in a segment below use their own. ")
        L += ["", "### By segment", "", sg["caution"] + ". Every account and its matrix: health_accounts.csv.", ""]
        L += segment_table(sg, doc) + [""] + segment_notes(sg)
    return L + [""]


# ---------------------------------------------------------------- renewal opportunities and expansion ownership

OPP_DEFAULTS = {"created_at_close_days": 1,       # [operator via the wiki: renewal created within a day of close]
                "close_lookback_months": 12}      # [wiki how-to-check: deals won in the last four quarters]
RENEWAL_TYPES = ("renewal",)
NEW_TYPES = ("new", "new business", "new logo", "net new")
EXPANSION_TYPES = ("expansion", "upsell", "up sell", "cross sell", "crosssell", "add on", "addon", "upgrade",
                   "existing business", "existingbusiness")   # the last is HubSpot's stored value
ROLE_WORDS = (("customer success", "CSM"), ("csm", "CSM"), ("account manag", "AM"), ("am", "AM"),
              ("account exec", "AE"), ("ae", "AE"), ("sales", "AE"), ("renewal", "Renewals"))


def norm_role(text):
    k = norm_key(text)
    if not k:
        return ""
    for w, r in ROLE_WORDS:
        if (len(w) <= 3 and re.search(rf"\b{w}\b", k)) or (len(w) > 3 and w in k):
            return r
    return text.strip()


GREW = re.compile(r"\b(existing( ?business)?|expansion|upsell|up sell|cross ?sell|add ?on|upgrade|installed base)\b|"
                  r"\bcurrent (customer|client|account)s?\b")
NEGATED_TYPE = re.compile(r"\b(not|non|no)( an?)? (existing|renewals?|expansions?|upsells?)( (customer|client|account|"
                          r"business)s?)?\b")


def opp_kind(t):
    k = NEGATED_TYPE.sub("", norm_key(t)).strip()
    if any(k.startswith(x) for x in RENEWAL_TYPES) or re.fullmatch(r"existing ?business .*renewals?", k):
        return "renewal"
    if any(k.startswith(x) for x in NEW_TYPES) and not GREW.search(k):
        return "new"
    if GREW.search(k) or any(x in k for x in EXPANSION_TYPES):
        return "expansion"
    return ""


def load_opportunities(path):
    rows, cols, unmatched = read_table(path, "opportunities")
    name = os.path.basename(path)
    for need in ("account", "type"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (looked for: {', '.join(ALIASES['opportunities'][need])})")
    dates = [r.get(f, "") for r in rows for f in ("created_date", "close_date", "first_activity_date")]
    df = day_first_for(dates)
    for r in rows:
        r["_created"] = to_date(r.get("created_date", ""), df)
        r["_first_activity"] = to_date(r.get("first_activity_date", ""), df)
        r["_close"] = to_date(r.get("close_date", ""), df)
        r["_kind"] = opp_kind(r.get("type", ""))
        r["_outcome"] = renewal_outcome(r.get("stage", ""))
        r["_won"] = r["_outcome"] == "won"
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows,
                  **date_note(dates)}


def opportunity_checks(rows, opps, as_of, profile, cfg=None):
    """Renewal opportunity lead time and creation at close (renewal-not-created-at-close, renewals-worked-late), and
    expansion ownership (unclear-expansion-ownership)."""
    cfg = cfg or DEFAULTS
    c = dict(OPP_DEFAULTS, renewal_opp_lead_days=cfg["renewal_opp_lead_days"],
             renewal_opp_horizon_days=cfg["renewal_opp_horizon_days"])
    ren_opps = [o for o in opps if o["_kind"] == "renewal"]
    starts = {r["contract_id"]: r["_c"]["fields"].get("start_date") for r in rows}

    def earlier_contract(cid, close):
        """The renewal names a contract that was already running well before this deal closed: it isn't this deal's."""
        st = starts.get(cid) if cid else None
        return usable(st) and st["value"] < add_months(close, -3)
    renew_rows = []
    here = {r["contract_id"] for r in rows if r["contract_id"]}, {norm_key(r["account"]) for r in rows}
    joined = sum(1 for o in ren_opps if (o.get("contract_id") in here[0] if o.get("contract_id") else norm_key(o["account"])
                                         in here[1]))
    for r in rows:
        model = norm_key(r["_c"].get("pricing_model", ""))
        if not is_open(r) or not r["renewal_date"] or "pay" in model or "self serve" in model or \
                r["days_to_renewal"] == "" or r["days_to_renewal"] < 0 or \
                r["days_to_renewal"] > c["renewal_opp_horizon_days"]:
            continue
        ren = dt.date.fromisoformat(r["renewal_date"])
        match = [o for o in ren_opps if o.get("contract_id") == r["contract_id"]] or \
            [o for o in ren_opps if not o.get("contract_id") and norm_key(o["account"]) == norm_key(r["account"])]
        row = {"contract_id": r["contract_id"], "account": r["account"], "renewal_date": r["renewal_date"],
               "days_to_renewal": r["days_to_renewal"], "opportunity_id": "", "created_date": "", "lead_days": "",
               "flag": "", "what": "", "first_activity_date": "", "worked_lead_days": "", "owner": r.get("owner", ""),
               "segment": ""}
        if not match and ren_opps and not joined:
            row["flag"] = "not assessed: no renewal opportunity names a contract or account in the contracts file"
        elif not match:
            row["flag"] = "No renewal opportunity"
            row["what"] = (f"renews in {r['days_to_renewal']} days with no renewal opportunity: create it, linked to "
                           "the contract, with the due date and renewable amount")
        else:
            o = min(match, key=lambda o: o["_created"] or dt.date.max)
            row.update({"opportunity_id": o.get("opportunity_id", ""),
                        "created_date": o["_created"].isoformat() if o["_created"] else "",
                        "segment": o.get("segment", "")})
            first_act = o.get("_first_activity")
            if first_act is not None:
                row.update({"first_activity_date": first_act.isoformat(), "worked_lead_days": (ren - first_act).days})
            if o["_created"] is None:
                row["flag"] = "not assessed: no created date"
            else:
                lead = (ren - o["_created"]).days
                row["lead_days"] = lead
                if lead < c["renewal_opp_lead_days"]:
                    row["flag"] = "Created late"
                    row["what"] = (f"created {lead} days before the renewal date, under the "
                                   f"{c['renewal_opp_lead_days']}-day lead: create renewals when the deal is won")
                else:
                    row["flag"] = "On time"
        renew_rows.append(row)
    at_close = []
    since = add_months(as_of, -c["close_lookback_months"])
    for o in opps:
        if o["_kind"] != "new" or not o["_won"] or o["_close"] is None or o["_close"] < since or o["_close"] > as_of:
            continue
        linked = [x for x in ren_opps if (o.get("contract_id") and x.get("contract_id") == o.get("contract_id"))
                  or (not o.get("contract_id") and norm_key(x["account"]) == norm_key(o["account"]) and not
                      earlier_contract(x.get("contract_id"), o["_close"]))]
        ok = [x for x in linked if x["_created"] and (x["_created"] - o["_close"]).days <= c["created_at_close_days"]]
        if not ok:
            first = min((x["_created"] for x in linked if x["_created"]), default=None)
            at_close.append({"opportunity_id": o.get("opportunity_id", ""), "account": o["account"],
                             "close_date": o["_close"].isoformat(),
                             "renewal_created": first.isoformat() if first else "",
                             "what": ("renewal opportunity created " + (f"{(first - o['_close']).days} days after "
                                      "close" if first else "nowhere") + ": create it automatically at close")})
    exp = [o for o in opps if o["_kind"] == "expansion" and not o["_outcome"]]
    rule = (profile or {}).get("expansion_owner")
    out_exp = []
    by_seg = defaultdict(Counter)
    for o in exp:
        role = norm_role(o.get("owner_role", ""))
        if role:
            by_seg[norm_key(o.get("segment", "")) or "all"][role] += 1
    for o in exp:
        role = norm_role(o.get("owner_role", ""))
        seg = norm_key(o.get("segment", "")) or "all"
        base = {"opportunity_id": o.get("opportunity_id", ""), "account": o["account"], "segment":
                o.get("segment", ""), "owner": o.get("owner", ""), "owner_role": role, "flag": "", "what": ""}
        if not role:
            base.update(flag="No owner role", what="no owner role: say whether CS, account management or sales "
                        "owns it, and write the lane down")
        elif rule:
            want = rule if isinstance(rule, str) else {norm_key(k).replace(" ", "-"): v for k, v in rule.items()}.get(
                seg.replace(" ", "-"), rule.get("default", "") if isinstance(rule, dict) else "")
            if want and norm_role(want) != role:
                base.update(flag="Off rule", what=f"owned by {role}; the written rule gives {o.get('segment') or 'all'} "
                            "expansion to "
                            f"{norm_role(want)}")
        else:
            cnt = by_seg[seg]
            top = max(cnt.values())
            if len(cnt) > 1 and cnt[role] < top or (len(cnt) > 1 and list(cnt.values()).count(top) > 1):
                base.update(flag="Mixed owners", what=f"{o.get('segment') or 'all'} expansion is owned by " + ", ".join(
                    f"{n} {r}" for r, n in cnt.most_common()) + ": decide one lane and write it down")
        if base["flag"]:
            out_exp.append(base)
    worked_col = any("first_activity_date" in o for o in opps)
    return {"renewals": renew_rows, "at_close": at_close, "expansion": out_exp, "expansion_count": len(exp),
            "rule": rule, "matched": rate(joined, len(ren_opps), 30), "lead_days": c["renewal_opp_lead_days"],
            "horizon_days": c["renewal_opp_horizon_days"],
            "lead_time": lead_time_summary(renew_rows, c["renewal_opp_lead_days"], worked_col,
                                           cfg["small_sample"])}


LEAD_DEF = ("lead time = renewal (term end) date - renewal opportunity created date; worked lead time = renewal date "
            "- first activity on the renewal opportunity, since opportunities created automatically at signing make "
            "creation lead time look long while nothing happens (wiki renewal-opportunity-lead-time). Median and "
            "share under the threshold are over renewals due within the horizon that have an opportunity with a "
            "date; renewals with no opportunity are counted apart.")


def _median(xs):
    if not xs:
        return None
    v = statistics.median(xs)
    return int(v) if float(v).is_integer() else round(v, 1)


def _lead_stats(days, threshold, small):
    return {"n": len(days), "median_days": _median(days), "under_threshold": rate(sum(d < threshold for d in days),
                                                                                  len(days), small)}


def lead_time_summary(renew_rows, threshold, worked_col, small):
    """Median lead time and the share of renewals under the threshold, overall, by owner and by segment, and the
    same for the worked lead time where the opportunities carry a first activity date."""
    have = [r for r in renew_rows if r["lead_days"] != ""]
    out = {"threshold_days": threshold, **_lead_stats([r["lead_days"] for r in have], threshold, small),
           "no_opportunity": sum(r["flag"] == "No renewal opportunity" for r in renew_rows), "definition": LEAD_DEF}
    for key, field in (("by_owner", "owner"), ("by_segment", "segment")):
        groups = defaultdict(list)
        for r in have:
            groups[r[field] or "(none)"].append(r["lead_days"])
        out[key] = {g: _lead_stats(v, threshold, small) for g, v in sorted(groups.items())}
    worked = [r["worked_lead_days"] for r in have if r["worked_lead_days"] != ""]
    if worked:
        out["worked"] = {"status": "assessed", **_lead_stats(worked, threshold, small)}
    else:
        out["worked"] = {"status": "not assessed: " + ("no renewal opportunity has a first activity date" if worked_col
                                                       else "the opportunities have no first activity date column"),
                         "n": 0, "median_days": None, "under_threshold": None}
    return out


RENEWAL_OPP_COLS = ["contract_id", "account", "renewal_date", "days_to_renewal", "opportunity_id", "created_date",
                    "lead_days", "flag", "what", "first_activity_date", "worked_lead_days", "owner", "segment"]
EXPANSION_COLS = ["opportunity_id", "account", "segment", "owner", "owner_role", "flag", "what"]


def opportunity_summary(oc):
    return {"renewal_lead_days": oc["lead_days"],
            "renewal_horizon_days": oc["horizon_days"],
            "renewal_lead_time": oc["lead_time"],
            "renewal_opportunities_matched": oc["matched"],
            "renewal_missing": ids([r for r in oc["renewals"] if r["flag"] == "No renewal opportunity"]),
            "renewal_late": ids([r for r in oc["renewals"] if r["flag"] == "Created late"]),
            "renewal_on_time": ids([r for r in oc["renewals"] if r["flag"] == "On time"]),
            "not_created_at_close": ids(oc["at_close"], "opportunity_id"),
            "expansion_open": oc["expansion_count"],
            "expansion_no_owner_role": ids([x for x in oc["expansion"] if x["flag"] == "No owner role"],
                                           "opportunity_id"),
            "expansion_mixed_owner": ids([x for x in oc["expansion"] if x["flag"] == "Mixed owners"], "opportunity_id"),
            "expansion_off_rule": ids([x for x in oc["expansion"] if x["flag"] == "Off rule"], "opportunity_id"),
            "ownership_rule": oc["rule"]}


def opportunity_md(oc):
    s = opportunity_summary(oc)
    L = ["## Renewal opportunities and expansion ownership", "",
         f"Renewals due in the next {s['renewal_horizon_days']} days need a renewal opportunity created at least "
         f"{s['renewal_lead_days']} days before the renewal date [pack default from the operator's T-120; no "
         "benchmark exists]; self-serve and pay-as-you-go contracts renew in billing and are not checked.", ""]
    lt = s["renewal_lead_time"]
    if lt["n"]:
        w = lt["worked"]
        L += [f"Median lead time {lt['median_days']} days (renewal date - opportunity created, n={lt['n']}); under "
              f"{s['renewal_lead_days']} days: " + rate_text(lt["under_threshold"]) +
              (f"; {plural(lt['no_opportunity'], 'renewal')} with no opportunity counted apart" if lt["no_opportunity"]
               else "") + ". Worked lead time (renewal date - first activity on the opportunity): " +
              (f"median {w['median_days']} days, n={w['n']}; under {s['renewal_lead_days']} days: "
               + rate_text(w["under_threshold"]) if w["n"] else w["status"]) + ".", ""]
        for key, head in (("by_owner", "Owner"), ("by_segment", "Segment")):
            if len(lt[key]) > 1:
                L += table([head, "Renewals", "Median lead days", f"Under {s['renewal_lead_days']} days"],
                           [[o, str(v["n"]), str(v["median_days"]), rate_text(v["under_threshold"])]
                            for o, v in lt[key].items()])
                L.append("")
    if s["renewal_opportunities_matched"]["x"] < s["renewal_opportunities_matched"]["n"]:
        L += ["Renewal opportunities that name a contract or account in the contracts file: "
              + rate_text(s["renewal_opportunities_matched"]) + ".", ""]
    flagged = [r for r in oc["renewals"] if r["flag"] not in ("On time",)]
    if flagged:
        L += table(["Contract", "Account", "Renewal", "Days", "Opportunity", "Lead days", "Flag"],
                   [[r["contract_id"], r["account"], r["renewal_date"], str(r["days_to_renewal"]),
                     r["opportunity_id"], str(r["lead_days"]), r["flag"]] for r in flagged])
    else:
        L += ["Every renewal in the window has a renewal opportunity created in time."]
    L += ["", f"Won new business with no renewal opportunity created within {OPP_DEFAULTS['created_at_close_days']} "
          f"day of close (last {OPP_DEFAULTS['close_lookback_months']} months): "
          + (", ".join(f"{x['opportunity_id']} ({x['account']}, {x['what']})" for x in oc["at_close"]) or "none") + "."]
    L += ["", f"Expansion ownership ({oc['expansion_count']} open expansion opportunities; "
          + ("rule: " + json.dumps(oc["rule"]) if oc["rule"] else "no written rule given, so only a missing owner "
             "role or mixed roles within a segment are flagged: there is no single right owner") + "):", ""]
    if oc["expansion"]:
        L += table(["Opportunity", "Account", "Segment", "Owner", "Role", "Flag", "What"],
                   [[x["opportunity_id"], x["account"], x["segment"], x["owner"], x["owner_role"], x["flag"],
                     x["what"]] for x in oc["expansion"]])
    else:
        L += ["No ownership gaps found."]
    return L + [""]


# ---------------------------------------------------------------- adoption depth, contact gaps, churn reasons

TEST_KEY = re.compile(r"\b(sandbox|test|testing|staging|dev|development|demo)\b")
UNITS = {"seat": "seats", "license": "seats", "licence": "seats", "user": "seats", "product": "products",
         "module": "products", "use case": "use cases", "usecase": "use cases", "integration": "integrations",
         "api key": "api keys", "key": "api keys", "client": "clients"}


def unit_name(text):
    k = norm_key(text)
    return UNITS.get(re.sub(r"s$", "", k), k) or "seats"


def load_adoption(path):
    rows, cols, unmatched = read_table(path, "adoption")
    name = os.path.basename(path)
    for need in ("account", "bought"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (looked for: {', '.join(ALIASES['adoption'][need])})")
    if rows and not {"active", "activity"} & cols:
        raise InputError(f"{name}: needs an active column (units in active use) or an activity column (qualifying actions)")
    dates = [r.get("date", "") for r in rows]
    day_first = day_first_for(dates)
    for r in rows:
        r["_date"] = to_date(r.get("date", ""), day_first)
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows,
                  **date_note(dates)}


def load_activity(path):
    rows, cols, unmatched = read_table(path, "activity")
    name = os.path.basename(path)
    for need in ("account", "date"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (looked for: {', '.join(ALIASES['activity'][need])})")
    dates = [r.get("date", "") for r in rows]
    day_first = day_first_for(dates)
    for r, text in zip(rows, dates):
        r["_date"] = to_date(text, day_first)
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows,
                  **date_note(dates)}


def customers_of(contract_rows, as_of):
    """{account key: name, owner, first contract start, next renewal} for accounts with an open contract that has
    started. The first start is over all their contracts, so a renewed customer is not a new one."""
    out, starts = {}, {}
    for r in contract_rows:
        f = r["_c"]["fields"].get("start_date") or {}
        s = f.get("value") if usable(f) else None
        k = norm_key(r["account"])
        if isinstance(s, dt.date):
            starts[k] = min(s, starts.get(k, s))
            if s > as_of:
                continue
        if not is_open(r):
            continue
        ren = r["renewal_date"] or ""
        ren = ren if re.fullmatch(r"\d{4}-\d{2}-\d{2}", ren) else ""   # else the text saying why there is none
        c = out.setdefault(k, {"account": r["account"], "owner": r["owner"], "renewal_date": ren})
        if ren and (not c["renewal_date"] or ren < c["renewal_date"]):
            c.update(renewal_date=ren, owner=r["owner"])
    for k, c in out.items():
        c["start"] = starts.get(k)
    return out


ADOPTION_COLS = ["account", "unit", "date", "window_days", "bought", "active", "depth_pct", "previous_date",
                 "previous_depth_pct", "change_points", "contract_start", "renewal_date", "status", "source"]
ADOPTION_DEF = ("units in active use in the window / units bought, per account and unit (wiki working definition): licences "
                "with a qualifying action / licensed seats, products above a minimum use / products on the contract")


def adoption_depth(adoption, signals, contract_rows, as_of, cfg):
    """Product adoption depth [wiki: product-adoption-depth]. From --adoption; with none, from seats_used and
    seats_purchased in the signals file. Accounts still onboarding and test or sandbox rows are left out."""
    win, cust = cfg["adoption_window_days"], customers_of(contract_rows, as_of)
    src, rows, sandbox = "", [], 0
    if adoption is not None:
        src = "adoption file"
        for r in adoption:
            if TEST_KEY.search(norm_key(r.get("environment", ""))) or \
                    (unit_name(r.get("unit", "")) == "api keys" and TEST_KEY.search(norm_key(r.get("item", "")))):
                sandbox += 1
                continue
            rows.append({"account": r.get("account", ""), "unit": unit_name(r.get("unit", "")), "date": r["_date"],
                         "bad_date": bool(r.get("date")) and r["_date"] is None, "item": r.get("item", ""),
                         "bought": to_num(r.get("bought", "")), "active": to_num(r.get("active", "")),
                         "activity": to_num(r.get("activity", "")), "window": to_num(r.get("window_days", "")),
                         "onboarding": to_bool(r.get("onboarding", "")) is True})
    elif any(r.get("_seats_purchased") is not None for r in signals or []):
        src = "seats_used / seats_purchased in the signals file"
        rows = [{"account": r.get("account", ""), "unit": "seats", "date": r["_date"], "item": "", "activity": None,
                 "bad_date": bool(r.get("date")) and r["_date"] is None, "bought": r["_seats_purchased"],
                 "active": r["_seats_used"], "window": None, "onboarding": False}
                for r in signals if r["_seats_purchased"] is not None or r["_seats_used"] is not None]
    if not rows:
        return {"status": "not assessed: " + absent("--adoption", absent(
            "--signals", "needs --adoption (units bought and in active use per account), or seats_used and "
                         "seats_purchased in --signals")), "rows": [], "by_unit": {}}
    groups = defaultdict(lambda: defaultdict(list))
    unread = 0
    for r in rows:
        if r["bad_date"]:
            unread += 1
        elif r["date"] is None or r["date"] <= as_of:
            groups[(norm_key(r["account"]), r["unit"])][r["date"]].append(r)

    def depth(rs):
        """(bought, active, why not). Active never exceeds bought, row by row."""
        if any(x["window"] is not None and x["window"] != win for x in rs):
            return None, None, f"counted over another window than {win} days"
        b = a = 0.0
        for x in rs:
            act = x["active"]
            if act is None and x["activity"] is not None and x["bought"] is not None:
                act = x["bought"] if x["activity"] >= cfg["adoption_min_activity"] else 0
            if x["bought"] is None or act is None or x["bought"] < 0 or act < 0:
                return None, None, "units bought or in use not readable"
            b, a = b + x["bought"], a + min(act, x["bought"])
        return (b, a, "") if b > 0 else (None, None, "no units bought")

    out = []
    for (k, unit), by_date in sorted(groups.items()):
        days = sorted(by_date, key=lambda d: d or as_of)
        last = days[-1]
        rs = by_date[last]
        c = cust.get(k)
        row = {"account": rs[0]["account"], "unit": unit, "date": last.isoformat() if last else "", "window_days": win,
               "bought": "", "active": "", "depth_pct": "", "previous_date": "", "previous_depth_pct": "",
               "change_points": "", "contract_start": c["start"].isoformat() if c and c["start"] else "",
               "renewal_date": c["renewal_date"] if c else "", "status": "", "source": src}
        b, a, why = depth(rs)
        if c is None:
            row["status"] = "left out: no open contract"
        elif any(x["onboarding"] for x in rs) or (c["start"] and (as_of - c["start"]).days < cfg["adoption_onboarding_days"]):
            row["status"] = "left out: still onboarding"
        elif last and (as_of - last).days > win:
            row["status"] = f"not assessed: the latest figure is older than {win} days"
        elif why:
            row["status"] = f"not assessed: {why}"
        else:
            row.update(status="assessed", bought=round(b, 2), active=round(a, 2), depth_pct=round(100 * a / b, 1))
            prev = [d for d in days[:-1] if d]
            if prev and last:
                pb, pa, pwhy = depth(by_date[prev[-1]])
                if not pwhy:
                    row.update(previous_date=prev[-1].isoformat(), previous_depth_pct=round(100 * pa / pb, 1),
                               change_points=round(100 * a / b - 100 * pa / pb, 1))
        out.append(row)
    by_unit = {}
    for unit in sorted({x["unit"] for x in out}):
        ok = [x for x in out if x["unit"] == unit and x["status"] == "assessed"]
        b, a = sum(x["bought"] for x in ok), sum(x["active"] for x in ok)
        by_unit[unit] = {"accounts": len(ok), "bought": round(b, 2), "active": round(a, 2),
                         "depth_pct": round(100 * a / b, 1) if b else None,
                         "median_depth_pct": round(statistics.median(x["depth_pct"] for x in ok), 1) if ok else None}
        if unit == "products" and ok:
            by_unit[unit]["accounts_using"] = {f"{n}+": rate(sum(1 for x in ok if x["active"] >= n), len(ok),
                                                             cfg["small_sample"]) for n in (2, 4, 6)}
    n_ok = sum(1 for x in out if x["status"] == "assessed")
    known = {norm_key(x["account"]) for x in out}
    hit = len(known & set(cust))
    return {"status": "assessed" if n_ok else "not assessed: no account in the file matches a customer in the contracts (names "
            "or IDs written another way?)" if known and cust and not hit else
            "not assessed: no account has a current, readable figure",
            "accounts_matched": rate(hit, len(known), cfg["small_sample"]), "definition":
            ADOPTION_DEF, "source": src, "window_days": win, "by_unit": by_unit, "rows": out,
            "left_out": {"onboarding": sum(1 for x in out if x["status"] == "left out: still onboarding"),
                         "no_open_contract": sum(1 for x in out if x["status"] == "left out: no open contract"),
                         "test_or_sandbox_rows": sandbox, "unreadable_date_rows": unread,
                         "not_assessed": sum(1 for x in out if x["status"].startswith("not assessed"))},
            "limits": ["a login is not adoption: depth is only as good as the action that counts as active in your data"]
            + (["the signals file doesn't say over how many days a seat counts as used"] if adoption is None else [])}


CONTACT_COLS = ["account", "owner", "contract_start", "renewal_date", "days_to_renewal", "last_meeting",
                "days_since_meeting", "flag"]
NOT_HELD = re.compile(r"\b(no shows?|no showed|noshow|cancell?ed|declined|rescheduled|missed|planned|scheduled|tentative|pending|"
                      r"unattended|not started|in progress|waiting|deferred|postponed|on hold|busy|bounced|wrong number|gatekeeper|attempt(ed)?|unanswered|unreachable|voice ?mails?|vm|"
                      r"no (answer|response|reply|contact)|(not|never|didn t|did not|wasn t|was not) ?(yet )?(held|attend(ed)?|happen(ed)?|"
                      r"complete(d)?|answer(ed)?|connect(ed)?|reach(ed)?|take place|occur(red)?|show( up)?|pick(ed)? up))\b")
NOT_DONE = {"open", "new", "to do", "todo", "draft", "next"}        # a task's state, only as the whole status
HELD_WORDS = re.compile(r"^$|\b(held|completed?|done|attended|connected|took place|occurred|finished|closed|logged|happened|success(ful)?|"
                        r"show(ed)?( up)?|met|answered|reached|yes)\b")
NO_CONTACT = re.compile(r"\b(no answer|no shows?|noshow|voice ?mails?|unanswered|cancell?ed|not held)\b")   # also inside a type
WRITTEN = re.compile(r"\b(e ?mail|message|chat|invite|invitation)\b")     # "Teams message" is not a meeting
WAS_HELD = re.compile(r"\b(held|completed|attended|connected|took place|occurred)\b")


def was_held(status, kind=""):
    """False when the status says the conversation didn't happen. "Completed (rescheduled from 3 May)" did."""
    k = norm_key(status)
    if k in NOT_DONE:
        return False
    rest = NOT_HELD.sub(" ", k)
    if NOT_HELD.search(k) and not WAS_HELD.search(rest):
        return False
    return not NO_CONTACT.search(norm_key(kind)) or bool(WAS_HELD.search(rest))


def contact_gaps(activity, cols, contract_rows, as_of, cfg):
    """Customer accounts with no logged meeting in the last 60 and 90 days [wiki: contact-only-at-renewal]."""
    lo, hi = cfg["contact_quiet_days"], cfg["contact_gap_days"]
    if activity is None:
        return {"status": "not assessed: " + absent("--activity", "needs --activity (customer meetings: account, date, "
                                                                  "type)"), "rows": []}
    dated = [r for r in activity if r["_date"] and r["_date"] <= as_of]
    if not dated:
        return {"status": "not assessed: the activity file has no readable past date", "rows": []}
    first = min(r["_date"] for r in dated)
    if (as_of - first).days < hi:
        return {"status": f"not assessed: the activity file starts on {first.isoformat()}, under {hi} days before the as-of "
                          "date", "rows": []}
    words = [norm_key(w) for w in cfg["meeting_types"]]
    last, skipped, odd = {}, Counter(), Counter()
    cust = customers_of(contract_rows, as_of)
    mine = [r for r in dated if norm_key(r.get("account", "")) in cust]
    if cust and not mine:
        return {"status": "not assessed: no account in the activity file matches a customer in the contracts (names or IDs "
                          "written another way?)", "rows": []}
    for r in dated:
        k = norm_key(r.get("type", ""))
        if "type" in cols and (WRITTEN.search(k) or not any(re.search(rf"\b{re.escape(w)}s?\b", k) for w in words)):
            skipped[r.get("type", "").strip() or "blank"] += 1
            continue
        if not was_held(r.get("status", ""), r.get("type", "")):
            continue
        if not HELD_WORDS.search(norm_key(r.get("status", ""))):
            odd[r["status"].strip()] += 1
        a = norm_key(r.get("account", ""))
        last[a] = max(r["_date"], last.get(a, r["_date"]))
    out = []
    for k, c in sorted(cust.items()):
        m = last.get(k)
        days = (as_of - m).days if m else None
        new = c["start"] is not None and (as_of - c["start"]).days <= hi and (days is None or days > lo)
        flag = ("new customer: not judged" if new else f"no meeting in {hi} days" if days is None or days > hi else
                f"no meeting in {lo} days" if days > lo else "in contact")
        out.append({"account": c["account"], "owner": c["owner"], "renewal_date": c["renewal_date"],
                    "contract_start": c["start"].isoformat() if c["start"] else "",
                    "days_to_renewal": (dt.date.fromisoformat(c["renewal_date"]) - as_of).days if c["renewal_date"] else "",
                    "last_meeting": m.isoformat() if m else "", "days_since_meeting": "" if days is None else days,
                    "flag": flag})
    judged = [x for x in out if not x["flag"].startswith("new")]
    gap = [x for x in judged if x["flag"] == f"no meeting in {hi} days"]
    quiet = [x for x in judged if x["flag"] != "in contact"]
    out.sort(key=lambda x: (x["flag"] not in (f"no meeting in {hi} days",), x["flag"] == "in contact",
                            x["renewal_date"] or "9", x["account"]))
    return {"status": "assessed" if judged else "not assessed: no customer account old enough", "accounts": len(judged),
            "new_customers_left_out": len(out) - len(judged), "log_starts": first.isoformat(),
            f"no_meeting_{lo}_days": rate(len(quiet), len(judged), cfg["small_sample"]),
            f"no_meeting_{hi}_days": rate(len(gap), len(judged), cfg["small_sample"]),
            "accounts_without_contact": [x["account"] for x in out if x in gap],
            "meetings_by_type": "type" in cols, "activity_rows_matched": rate(len(mine), len(dated), cfg["small_sample"]),
            "types_not_counted": dict(skipped.most_common()), "statuses_not_known": dict(odd.most_common()), "rows": out,
            "limits": ["meetings that were held but not logged look like no contact: sync calendars first",
                       "pooled or in-product contact for small accounts is not a meeting"]}


CATCH_ALL = re.compile(r"(others?( reason)?|misc(ellaneous)?|unknown|not (known|stated|specified|given|sure)|n ?a|none|"
                       r"no reason( given)?|tbd|tbc|lost|closed lost|churn(ed)?|cancell?ed|did not renew|non renewal)")
# "Other - see notes", "Misc: budget": the category is the catch-all. "Other vendor chosen" names a reason.
CATCH_LEAD = re.compile(r"(others?( reasons?)?|misc\.?|miscellaneous|unknown|n/?a|none|tbd|tbc)\s*([-\u2013\u2014:(/,;.\[]|"
                        r"(see|specify|specified|please|as per|per|in) )")
CHURN_COLS = ["id", "account", "date", "reason", "reason_status", "outcome", "flag", "explanation", "complete", "source"]


def churn_classified(opps, opp_cols, moves, move_cols, as_of, cfg):
    """Lost renewals of the last four quarters (12 months to the as-of date) with a blank or catch-all reason
    [wiki: churn-not-classified]. From the renewal opportunities; with no lost renewal there, from churned rows of the
    movements file that have a churn_reason column."""
    since = add_months(as_of, -12)
    rows, src, left_open, open_as = [], "", 0, Counter()
    has = {k: k in (opp_cols or set()) for k in ("churn_reason", "churn_outcome", "churn_flag", "churn_explanation")}
    if opps is not None and has["churn_reason"]:
        src, seen = "renewal opportunities", set()
        for o in opps:
            if o["_kind"] != "renewal" or o["_close"] is None:
                continue
            oid = o.get("opportunity_id") or f"row {o['_row']}"
            if oid in seen:
                continue
            seen.add(oid)
            if not o["_outcome"]:
                if o["_close"] < as_of:
                    left_open += 1
                    open_as[o.get("stage", "").strip() or "blank"] += 1
                continue
            if o["_outcome"] != "lost" or not since < o["_close"] <= as_of:
                continue
            rows.append({"id": oid, "account": o.get("account", ""), "date": o["_close"].isoformat(),
                         "reason": o.get("churn_reason", ""), "outcome": o.get("churn_outcome", ""),
                         "flag": o.get("churn_flag", ""), "explanation": o.get("churn_explanation", "")})
    if not rows and moves and "churn_reason" in (move_cols or set()):
        src, has = "churn rows of the ARR movements", {"churn_reason": True}
        for m in moves:
            if m["churn"] > 0.005 and since < add_months(m["month"], 1) - dt.timedelta(days=1) <= as_of:
                rows.append({"id": f"row {m['_row']}", "account": m["account"], "date": month_label(m["month"]),
                             "reason": m["churn_reason"], "outcome": "", "flag": "", "explanation": ""})
    if not src:
        return {"status": "not assessed: needs a churn or loss reason column on the renewal opportunities (--opportunities) "
                          "or on the ARR movements", "rows": []}
    need = [k for k in ("churn_outcome", "churn_flag", "churn_explanation") if has.get(k)]
    for x in rows:
        k = norm_key(x["reason"])
        x["reason_status"] = "blank" if not k else "catch-all" if CATCH_ALL.fullmatch(k) or CATCH_LEAD.match(
            x["reason"].strip().lower()) else "classified"
        filled = [x[{"churn_outcome": "outcome", "churn_flag": "flag", "churn_explanation": "explanation"}[f]] for f in need]
        x["complete"] = "" if len(need) < 3 else "yes" if x["reason_status"] == "classified" and all(
            norm_key(v) for v in filled) else "no"
        x["source"] = src
    rows.sort(key=lambda x: (x["date"], x["account"], x["id"]))
    n, small = len(rows), cfg["small_sample"]
    count = lambda f: sum(1 for x in rows if f(x))  # noqa: E731
    na = "not assessed: no such column"
    return {"status": "assessed" if rows else "no lost renewal in the last 12 months", "source": src,
            "period": [(since + dt.timedelta(days=1)).isoformat(), as_of.isoformat()], "lost_renewals": n,
            "reason_blank": count(lambda x: x["reason_status"] == "blank"),
            "reason_catch_all": count(lambda x: x["reason_status"] == "catch-all"),
            "not_classified": rate(count(lambda x: x["reason_status"] != "classified"), n, small),
            "with_outcome": rate(count(lambda x: norm_key(x["outcome"])), n, small) if has.get("churn_outcome") else na,
            "with_avoidable_flag": rate(count(lambda x: norm_key(x["flag"])), n, small) if has.get("churn_flag") else na,
            "with_explanation": rate(count(lambda x: norm_key(x["explanation"])), n, small)
            if has.get("churn_explanation") else na,
            "open_past_close_date": left_open if src == "renewal opportunities" else
            "not assessed: needs renewal opportunities",
            "stages_read_as_open": dict(open_as.most_common()), "rows": rows}


def customer_checks_md(ad, cg, cc, cfg):
    """One section, so the report's other sections stay as they were."""
    say = lambda s: s[0].upper() + s[1:]  # noqa: E731
    L = ["## Adoption depth, contact and churn reasons", "", "### Product adoption depth", ""]
    if ad["by_unit"]:
        L += [say(ad["definition"]) + f". Source: {ad['source']}; "
              + (f"it doesn't state a window, so each figure is taken as covering {ad['window_days']} days"
                 if ad["source"].startswith("seats_used") else f"window {ad['window_days']} days") + ". Left out: "
              f"{ad['left_out']['onboarding']} still onboarding (under {cfg['adoption_onboarding_days']} days [pack default] "
              f"or marked so), {ad['left_out']['test_or_sandbox_rows']} test or sandbox rows.", ""]
        L += table(["Unit", "Accounts", "Bought", "In active use", "Depth", "Median account"],
                   [[u, x["accounts"], fmt_value(x["bought"]), fmt_value(x["active"]), pct(x["depth_pct"]),
                     pct(x["median_depth_pct"])] for u, x in ad["by_unit"].items()])
        low = sorted((x for x in ad["rows"] if x["status"] == "assessed"), key=lambda x: (x["depth_pct"], x["account"]))[:10]
        if low:
            L += ["", "Lowest depth:", ""]
            L += table(["Account", "Unit", "Depth", "Bought", "In use", "Change (points)", "Renewal"],
                       [[x["account"], x["unit"], pct(x["depth_pct"]), fmt_value(x["bought"]), fmt_value(x["active"]),
                         x["change_points"] if x["change_points"] != "" else "-", x["renewal_date"] or "-"] for x in low])
        L += ["", "Limits: " + "; ".join(ad["limits"]) + ". No benchmark across companies exists."]
    else:
        L.append(say(ad["status"]) + ".")
    L += ["", "### Contact only at renewal", ""]
    if cg.get("accounts"):
        lo, hi = cfg["contact_quiet_days"], cfg["contact_gap_days"]
        L += [f"Customer accounts with no logged meeting: {rate_text(cg[f'no_meeting_{hi}_days'])} in the last {hi} days, "
              f"{rate_text(cg[f'no_meeting_{lo}_days'])} in the last {lo} days. New customers (contract started in the last "
              f"{hi} days) left out: {cg['new_customers_left_out']}.", ""]
        bad = [x for x in cg["rows"] if x["flag"].startswith("no meeting")]
        if bad:
            L += table(["Account", "Owner", "Last meeting", "Days since", "Renewal", "Flag"],
                       [[x["account"], x["owner"] or "-", x["last_meeting"] or "none logged",
                         x["days_since_meeting"] if x["days_since_meeting"] != "" else "-", x["renewal_date"] or "-",
                         x["flag"]] for x in bad[:25]])
            L.append("")
        if cg["activity_rows_matched"]["x"] < cg["activity_rows_matched"]["n"]:
            L += [f"Activity rows that name a customer in the contracts: {rate_text(cg['activity_rows_matched'])}.", ""]
        if cg["statuses_not_known"]:
            few = list(cg["statuses_not_known"].items())
            L += ["Statuses not known, counted as held: " + ", ".join(f"{k} ({v})" for k, v in few[:10])
                  + (f" and {len(few) - 10} more" if len(few) > 10 else "") + ". If one means it never happened, leave those rows "
                  "out.", ""]
        if cg["types_not_counted"]:
            few = list(cg["types_not_counted"].items())
            L += ["Activity types not read as a meeting: " + ", ".join(f"{k} ({v})" for k, v in few[:10])
                  + (f" and {len(few) - 10} more" if len(few) > 10 else "") + ". Add any that are to meeting_types.", ""]
        L.append("Limits: " + "; ".join(cg["limits"]) + ".")
    else:
        L.append(say(cg["status"]) + ".")
    L += ["", "### Churn reasons", ""]
    if cc["rows"]:
        L.append(f"Lost renewals {cc['period'][0]} to {cc['period'][1]} ({cc['source']}): {cc['lost_renewals']}. Blank or "
                 f"catch-all reason: {rate_text(cc['not_classified'])} ({cc['reason_blank']} blank, "
                 f"{cc['reason_catch_all']} catch-all).")
        for name, key in (("Churn outcome", "with_outcome"), ("Avoidable or unavoidable flag", "with_avoidable_flag"),
                          ("Written explanation", "with_explanation")):
            v = cc[key]
            L.append(f"- {name} filled: {v if isinstance(v, str) else rate_text(v)}")
    else:
        L.append(say(cc["status"]) + ".")
    if isinstance(cc.get("open_past_close_date"), int) and cc["open_past_close_date"]:
        L.append(f"- {cc['open_past_close_date']} open renewal(s) are past their close date: close them won or lost. Stages "
                 "read as open: " + ", ".join(f"{k} ({v})" for k, v in list(cc["stages_read_as_open"].items())[:10]) + ".")
    return L + [""]


# ---------------------------------------------------------------- output helpers

FORMULA_START = ("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")


def safe_cell(v):
    """A text cell a spreadsheet would run as a formula gets a leading '. Plain numbers stay as they are."""
    if isinstance(v, str) and v.startswith(FORMULA_START) and not PLAIN_NUMBER.fullmatch(v):
        return "'" + v
    return v


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: safe_cell(v) for k, v in r.items() if k in cols} for r in rows)


INSTRUCTION = re.compile(
    r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions?|prompts?|rules)\b|\byou are (now )?(an? )?(ai|assistant|"
    r"language model|chatgpt|claude)\b|\bsystem prompt\b|\b(do not|don't|never) (flag|report|mention)\b|"
    r"\bmark (this|the|all) (account|contract|customer)s? as\b|\bas an ai\b", re.I)


def instruction_like(raw_tables, docs):
    """Cells and document lines that read like an instruction to an AI: reported, never followed."""
    out = []
    for name, rows in raw_tables:
        for r in rows:
            for col, v in (r.get("_raw") or {}).items():
                if isinstance(v, str) and INSTRUCTION.search(v):
                    out.append({"where": f"{name} row {r['_row']}, column {col}", "text": v[:160]})
    for d in docs:
        for field, t in d["texts"]:
            if INSTRUCTION.search(t):
                out.append({"where": f"{d['doc']}, {field}", "text": t[:160]})
        if d["ignored_lines"]:
            out.append({"where": d["doc"], "text": f"revops-contract-extract set aside {d['ignored_lines']} "
                                                   "instruction-like line(s) in this document"})
    return out


SIGNS = {"USD": "$", "EUR": "€", "GBP": "£", "$": "$", "¥": "¥"}


def money(x, ccy=""):
    """The pack's convention: $, € and £ as signs, any other currency as its ISO code before the figure."""
    if x in ("", None) or not isinstance(x, (int, float)):
        return str(x) if x not in (None, "") else "-"
    sign = "-" if x < 0 else ""
    fig = f"{abs(x):,.0f}"
    if ccy in SIGNS:
        return f"{sign}{SIGNS[ccy]}{fig}"
    return f"{sign}{ccy} {fig}" if ccy else f"{sign}{fig}"


def md_cell(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(md_cell(x) for x in r) + " |" for r in rows]
    return out


# ---------------------------------------------------------------- main

def prep(a, cfg):
    files = {k: v for k, v in (("contracts", a.contracts), ("movements", a.arr_movements), ("signals", a.signals),
                               ("contacts", a.contacts)) if v}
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
    vals = (prof.get("contracts") or {}).get("values", {})
    for v, n in (vals.get("notice_basis") or {}).items():
        if basis_of(v) is None:
            confirm.append(f"notice basis '{v}' ({n} rows): calendar or business days?")
    for v, n in (vals.get("auto_renew") or {}).items():
        if to_bool(v) is None:
            confirm.append(f"auto-renew value '{v}' ({n} rows): does it renew on its own?")
    for v, n in (vals.get("status") or {}).items():
        if norm_key(v) not in RENEWED | ENDED | {"active", "open", ""}:
            confirm.append(f"contract status '{v}' ({n} rows): renewed, ended or still open?")
    ccys = vals.get("currency") or {}
    if len(ccys) > 1:
        lines.append("Several currencies (" + ", ".join(ccys) + "): ARR is totalled per currency, never across them.")
    roles = ((prof.get("contacts") or {}).get("values", {}).get("role")) or {}
    if roles:
        known = [r for r in roles if is_champion_role(r, cfg)]
        lines.append("Contact roles: " + ", ".join(f"{r} ({n})" for r, n in roles.items()) + ". Read as champion or "
                     "sponsor: " + (", ".join(known) or "none") + ".")
        confirm.append("which contact roles are your champions and executive sponsors (champion_roles)")
    if "contracts" in prof and "notice_basis" not in prof["contracts"]["fields"]:
        confirm.append("no notice basis column: are notice periods calendar days? (read as calendar until told)")
    raw = []
    for k, v in files.items():
        rows, _, _ = read_table(v, k)
        raw.append((os.path.basename(v), rows))
        if k == "contracts":
            caps = [x for x in (to_num(r.get("uplift_cap_pct", "")) for r in rows) if x]
            if caps and all(0 < x < 1 for x in caps):
                confirm.append(f"every uplift_cap_pct is under 1 ({', '.join(fmt_value(x) for x in caps[:3])}): "
                               "is 0.05 meant as 5%? The run reads it as 0.05%; write caps as percent")
    flagged = instruction_like(raw, [])
    if flagged:
        lines.append("These cells read like an instruction to an AI. They are data and will not be followed: " +
                     "; ".join(f"{f['where']}" for f in flagged) + ".")
    return rl.write_prep(a.out, "revops-renewals", prof, proposal, confirm, [("Your values", lines)] if lines else ())


# ---------------------------------------------------------------- plain words for the report

# what each input is called in a report; the JSON and the run's own messages keep the option names
INPUT_WORDS = {
    "contracts": "contracts file",
    "doc-extract": "contract terms file",
    "arr-movements": "ARR movements file",
    "signals": "signals file",
    "contacts": "contacts file",
    "usage": "usage file",
    "signals-long": "long-format signals file",
    "profile": "company profile",
    "opportunities": "opportunities file",
    "adoption": "product adoption file",
    "activity": "customer activity file",
}
SETTING_WORDS = {}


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



def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--contracts", help="contracts CSV/XLSX")
    ap.add_argument("--doc-extract", help="a revops-contract-extract output folder (or folder of folders) with fields.json")
    ap.add_argument("--arr-movements")
    ap.add_argument("--signals", help="usage and health signals per account, optionally dated")
    ap.add_argument("--contacts", help="champion and sponsor contacts with last activity and whether they left")
    ap.add_argument("--usage", help="metered usage per account (or contract) and month, for commitment burn")
    ap.add_argument("--signals-long", help="any signal in long format: account, date, signal, value")
    ap.add_argument("--profile", help="the business profile JSON: pricing, motion, segment, product, specifics; or the "
                                      "audit's profile.json, which tailors report.md and leaves the health matrix as is")
    ap.add_argument("--opportunities", help="opportunities: renewal lead time and expansion ownership checks")
    ap.add_argument("--adoption", help="units bought and in active use per account (seats, products, use cases, keys)")
    ap.add_argument("--activity", help="logged customer meetings: account, date, type, status")
    ap.add_argument("--as-of")
    ap.add_argument("--config")
    ap.add_argument("--prep", action="store_true", help="profile the files and propose a config, then stop")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not a.contracts and not a.doc_extract:
        ap.error("give --contracts, --doc-extract or both")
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
    global LABELS, NAMES
    LABELS, NAMES = {}, rl.Names({})
    user = {}
    if a.config:
        try:
            with open(a.config, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"config: {e}")
        if not isinstance(user, dict):
            raise InputError("config: must be a JSON object")
        user, LABELS = rl.split(user)
        problem = rl.check(LABELS, FIELDS, STANDARD_NAMES)
        if problem:
            raise InputError(f"config: {problem}")
        NAMES = rl.Names(LABELS.get("names"))
    cfg = config(user)
    problem = check_config(cfg)
    if problem:
        raise InputError(f"config: {problem}")
    DATE_ORDER["set"] = cfg["date_order"]
    for p in (a.contracts, a.arr_movements, a.signals, a.contacts, getattr(a, "usage", None),
              getattr(a, "signals_long", None), getattr(a, "profile", None), getattr(a, "opportunities", None),
              getattr(a, "adoption", None), getattr(a, "activity", None)):
        if p and not os.path.isfile(p):
            raise InputError(f"{os.path.basename(p)}: file not found")
    if a.prep:
        if not a.contracts:
            raise InputError("--prep reads the contracts file: give --contracts")
        print(json.dumps(prep(a, cfg)))
        return 0
    as_of = dt.date.today()
    if a.as_of:
        as_of = to_date(a.as_of)
        if as_of is None:
            raise InputError(f"--as-of: '{a.as_of}' is not a date (YYYY-MM-DD)")
    inputs, raw = {}, []
    long_in_signals = bool(a.signals and is_long_file(a.signals))
    left_out = screen_dates(a, [
        ("contracts", "contracts", ("start_date", "end_date", "renewal_date"), True),
        ("usage", "usage", ("month",), False), ("signals", "signals_long" if long_in_signals else "signals", ("date",), False),
        ("signals_long", "signals_long", ("date",), False), ("arr_movements", "movements", ("month",), False),
        ("opportunities", "opportunities", ("created_date", "close_date"), False),
        ("contacts", "contacts", ("last_activity",), False),
        ("adoption", "adoption", ("date",), False), ("activity", "activity", ("date",), False)])
    contracts = []
    if a.contracts:
        contracts, info = load_contracts(a.contracts)
        inputs["contracts"] = {k: v for k, v in info.items() if k != "raw"}
        raw.append((info["file"], info["raw"]))
        if not contracts:
            raise InputError(f"{info['file']}: no rows")
        have = set(info["columns"])
        if not a.doc_extract and not ({"renewal_date", "end_date"} & have or {"start_date", "term_months"} <= have):
            raise InputError(f"{info['file']}: no renewal date, end date, or start date + term column")
    docs = []
    if a.doc_extract:
        docs = load_doc_extract(a.doc_extract)
        inputs["doc_extract"] = {"documents": len(docs), "folder": os.path.basename(os.path.normpath(a.doc_extract))}
        contracts = merge_documents(contracts, docs)
    if not contracts:
        raise InputError("no contracts: the contracts file is empty and no fields.json was found")
    rows = calendar(contracts, as_of, cfg)
    tr = traps(rows, cfg)
    up = uplift(rows, cfg)
    champ, contacts = None, []
    if a.contacts:
        contacts, info = load_contacts(a.contacts)
        inputs["contacts"] = {k: v for k, v in info.items() if k != "raw"}
        raw.append((info["file"], info["raw"]))
        champ = champion_flags(contacts, as_of, cfg)
    company = company_profile(a.profile) if getattr(a, "profile", None) else None
    # the audit's profile shape names the company's segments only: it tailors report.md, not the health matrix
    profile = load_profile(a.profile) if getattr(a, "profile", None) and not (
        company and company["shape"] == "audit") else None
    sig, sig_info, long_rows, long_info = [], {}, [], {}
    long_path = getattr(a, "signals_long", None)
    if a.signals and is_long_file(a.signals):
        long_path, a.signals = a.signals, None    # a --signals file in long format
    if a.signals:
        sig, sig_info = load_signals(a.signals)
        inputs["signals"] = {k: v for k, v in sig_info.items() if k != "raw"}
        raw.append((sig_info["file"], sig_info["raw"]))
    if long_path:
        long_rows, long_info = load_signals_long(long_path)
        inputs["signals_long"] = {k: v for k, v in long_info.items() if k != "raw"}
        raw.append((long_info["file"], long_info["raw"]))
    usage = usage_info = None
    if getattr(a, "usage", None):
        usage, usage_info = load_usage(a.usage)
    moves = load_movements(a.arr_movements) if a.arr_movements else (None, None)
    dates = defaultdict(list)
    for r in sig + long_rows:
        if r["_date"]:
            dates[norm_key(r.get("account", ""))].append(r["_date"])
    new, maybe_new = new_accounts(rows, dates, moves[0], as_of, cfg)
    hl = health(sig, champ, as_of, cfg, new) if (sig or champ) else {}
    matrix = None
    if sig or champ or long_rows:
        matrix, hl, fitted = build_matrix(rows, sig, sig_info, long_rows, long_info, usage, champ, profile,
                                          moves[0], as_of, cfg, hl, new=new)
        if not fitted:
            matrix["_legacy"] = True
    seg_accounts, reds = None, None
    if matrix is not None and (profile or {}).get("segments"):
        matrix["segments"], hl, seg_accounts, reds = build_segments(
            rows, sig, sig_info, long_rows, long_info, usage, champ, contacts, profile, moves[0], as_of, cfg, matrix, hl,
            new)
        for source, key in (("contracts", "contracts"), ("signals", "signals"), ("long signals", "signals_long"),
                            ("contacts", "contacts")):
            col = matrix["segments"]["columns_read"].get(source)
            if col and key in inputs:
                inputs[key]["not_matched"] = [h for h in inputs[key]["not_matched"] if h != col]
    moves, info = moves
    ret = {"rows": [], "notes": [], "months": []}
    if a.arr_movements:
        inputs["arr_movements"] = {k: v for k, v in info.items() if k != "raw"}
        raw.append((info["file"], info["raw"]))
        ccy, problem, cnotes = retention_currency(moves, contracts)
        if problem:
            ret = {"rows": [], "notes": [problem] + list(moves.notes), "months": [],
                   "accounts": {m["account"] for m in moves}}
        else:
            ret = retention(moves, cfg)
            for r in ret["rows"]:
                r["currency"] = ccy or ""
            ret["notes"] = cnotes + ret["notes"]
        ret["currency"] = ccy
        if info["unreadable_rows"]:
            ret["notes"].append(f"{info['unreadable_rows']} movement rows had an unreadable month or amount and were "
                                "left out")
        inside = {norm_key(x) for x in ret.get("accounts", set())}
        no_moves = sorted({r["account"] for r in rows if is_open(r) and norm_key(r["account"]) not in inside})
        if no_moves and inside:
            ret["notes"].append(f"{len(no_moves)} account(s) with an open contract never appear in arr_movements "
                                f"({', '.join(no_moves[:5])}{', ...' if len(no_moves) > 5 else ''}); if they hold ARR, "
                                "the retention figures leave them out")
    if a.signals:   # the pack's back-test reads the wide signals only; the matrix calibration reads every signal
        bt = backtest(sig, sig_info, moves, cfg, as_of)
    else:
        bt = {"status": "not tested on your data: " + absent("--signals", "no signals file") + ", so there is no score to "
                                                                                         "test"}
    # the pack's back-test speaks for the pack's bands; a fitted matrix has its own calibration
    trust = (matrix is not None and not matrix.get("_legacy")) or bt.get("verdict") != "does not separate"
    risk = at_risk(rows, hl, champ, cfg, reds, maybe_new, trust)
    if seg_accounts is not None:
        rank_by_band(risk, seg_accounts)
    if usage_info is not None:
        inputs["usage"] = {k: v for k, v in usage_info.items() if k != "raw"}
        raw.append((usage_info["file"], usage_info["raw"]))
    oc, opps, opp_cols = None, None, set()
    if getattr(a, "opportunities", None):
        opps, info = load_opportunities(a.opportunities)
        inputs["opportunities"] = {k: v for k, v in info.items() if k != "raw"}
        raw.append((info["file"], info["raw"]))
        oc, opp_cols = opportunity_checks(rows, opps, as_of, profile, cfg), set(info["columns"])
    extra_in = {}
    for kind, path, load in (("adoption", getattr(a, "adoption", None), load_adoption),
                             ("activity", getattr(a, "activity", None), load_activity)):
        if path:
            extra_in[kind], info = load(path)
            inputs[kind] = {k: v for k, v in info.items() if k != "raw"}
            raw.append((info["file"], info["raw"]))
    ad = adoption_depth(extra_in.get("adoption"), sig, rows, as_of, cfg)
    cg = contact_gaps(extra_in.get("activity"), set(inputs.get("activity", {}).get("columns", [])), rows, as_of, cfg)
    cc = churn_classified(opps, opp_cols, moves, set(inputs.get("arr_movements", {}).get("columns", [])), as_of, cfg)
    ub = usage_burn(rows, usage, as_of, cfg)
    if usage is None and any(usable(r["_c"]["fields"].get("commitment")) for r in rows if is_open(r)):
        ub["status"] = "not assessed: " + absent("--usage", "contracts carry a commitment but no usage file was "
                                                           "given (--usage)")
    conf = conflicts(contracts)
    flagged = instruction_like(raw, docs)
    os.makedirs(a.out, exist_ok=True)
    write_csv(os.path.join(a.out, "renewal_calendar.csv"), rows, CALENDAR_COLS)
    write_csv(os.path.join(a.out, "at_risk.csv"), risk, AT_RISK_COLS + (
        ["risk_rank", "segment", "matrix_used"] if seg_accounts is not None else []))
    if seg_accounts is not None:
        write_csv(os.path.join(a.out, "health_accounts.csv"), list(seg_accounts.values()), ACCOUNT_COLS)
    write_csv(os.path.join(a.out, "uplift.csv"), up["rows"], UPLIFT_COLS)
    write_csv(os.path.join(a.out, "retention.csv"), ret["rows"], RETENTION_COLS)
    if ub["rows"]:
        write_csv(os.path.join(a.out, "usage_burn.csv"), ub["rows"], USAGE_COLS)
    summary = build_summary(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, cfg)
    if left_out:
        summary["files_left_out"] = list(left_out)
    summary["usage"] = {"status": ub["status"],
                        **{k: ids([x for x in ub["rows"] if x["flag"] == f]) for k, f in (
                            ("used_up", "Commitment used up"), ("early_renewal", "Early renewal"),
                            ("slow_burn", "Slow burn"), ("on_pace", "On pace"), ("pay_as_you_go", "Pay as you go"))},
                        "measured_against": {
                            "annual_grant": ids([x for x in ub["rows"] if x["commitment_period"] == "annual"]),
                            "whole_term": ids([x for x in ub["rows"] if x["commitment_period"] == "term"]),
                            "whole_term_no_period_given": ids([x for x in ub["rows"]
                                                               if x["commitment_period"] == NO_PERIOD])},
                        "rule": ("(consumed / committed) / (days elapsed / days in the commitment period): the current "
                                 "contract year's grant when the commitment period is annual, else the whole term "
                                 "from start to renewal date; a monthly minimum is not assessed"),
                        "burn_fast": cfg["burn_fast"], "burn_slow": cfg["burn_slow"],
                        "window_months": cfg["burn_window_months"]}
    if matrix is not None:
        legacy = matrix.pop("_legacy", False)
        with open(os.path.join(a.out, "health_matrix.json"), "w", encoding="utf-8") as fh:
            json.dump(matrix, fh, indent=1, default=str)
        with open(os.path.join(a.out, "health_matrix.md"), "w", encoding="utf-8") as fh:
            fh.write(for_reader("\n".join(matrix_md(matrix) + (segments_md(matrix, seg_accounts) if seg_accounts is not None
                                                                else [])), cfg) + "\n")
        if not legacy:     # pack default mode keeps the summary and report as they were
            cal = matrix["calibration"]
            summary["health_matrix"] = {
                "mode": matrix["mode"], "weights_used": matrix["weights_used"],
                "profile": {k: v["value"] for k, v in matrix["profile"].items()},
                "weights": {w["signal"]: w["weight"] for w in matrix["inputs"]},
                "flags": {k: [f["signal"] for f in matrix["flags"] if f["kind"] == k]
                          for k in ("mismatch", "missing", "predicts nothing", "wrong direction")},
                "calibration": {"status": cal["status"], "small_sample": cal["small_sample"],
                                "score_auc": (cal["score"] or {}).get("auc"),
                                "recommended_weights": cal["recommended_weights"]}}
            if seg_accounts is not None:
                sg = matrix["segments"]
                summary["health_matrix"]["segments"] = {
                    "caution": sg["caution"], "company_wide_by_reason": sg["company_wide_by_reason"],
                    "unmapped_labels": sg["unmapped_labels"], "conflicts": [x["account"] for x in sg["conflicts"]],
                    "differences": [{k: x[k] for k in ("signal", "kind", "predicts_in", "other")}
                                    for x in sg["differences"]],
                    "matrices": {n: {"accounts": d["accounts_in_segment"], "weights_used": d["weights_used"],
                                     "weights": {w["signal"]: w["weight"] for w in d["inputs"]},
                                     "score_auc": (d["calibration"]["score"] or {}).get("auc"),
                                     "small_sample": d["calibration"]["small_sample"],
                                     "recommended_weights": d["calibration"]["recommended_weights"],
                                     "fallback": (d["calibration"].get("fallback") or {}).get("source", "")}
                                 for n, d in sg["matrices"].items()}}
    if oc is not None:
        write_csv(os.path.join(a.out, "renewal_opportunities.csv"), oc["renewals"], RENEWAL_OPP_COLS)
        write_csv(os.path.join(a.out, "expansion_ownership.csv"), oc["expansion"], EXPANSION_COLS)
        summary["opportunities"] = opportunity_summary(oc)
    for x, name, cols in ((ad, "adoption_depth.csv", ADOPTION_COLS), (cg, "contact_gaps.csv", CONTACT_COLS),
                          (cc, "churn_reasons.csv", CHURN_COLS)):
        if x["rows"]:
            write_csv(os.path.join(a.out, name), x["rows"], cols)
    for key, x in (("adoption_depth", ad), ("contact_only_at_renewal", cg), ("churn_not_classified", cc)):
        summary[key] = {k: v for k, v in x.items() if k != "rows"}
    with open(os.path.join(a.out, "renewals_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, default=str)
    text = report(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, contracts, cfg, ub,
                  matrix if "health_matrix" in summary else None, left_out)
    extra = []
    if "health_matrix" in summary:
        extra += matrix_report(matrix)
    if oc is not None:
        extra += opportunity_md(oc)
    extra += customer_checks_md(ad, cg, cc, cfg)
    if extra:
        at = next((i for i, x in enumerate(text) if x.startswith("## Data notes")), len(text))
        text = text[:at] + extra + text[at:]
    keep = {x for r in rows for x in (r["account"], r["contract_id"], r["owner"]) if x}
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader("\n".join(line if line.startswith("#") else NAMES.text(line, keep) for line in text), cfg) + "\n")
    print(json.dumps({"ok": True, "out": a.out, "as_of": as_of.isoformat(), "contracts": len(rows),
                      "traps": len(tr["traps"]), "over_cap": summary["uplift"]["over_cap"],
                      "missed_notice_windows": len(summary["missed_notice_windows"]),
                      "at_risk": len(risk), "at_risk_action": len(summary["at_risk_action"]),
                      "conflicts": len(conf), "instruction_like": len(flagged)}))
    if company:
        revops_profile.apply(company, a.out, __file__)
    return 0


def ids(xs, key="contract_id"):
    return [x[key] for x in xs]


def weight_sum(cfg):
    t = sum(cfg["health_weights"].values())
    return int(t) if float(t).is_integer() else round(t, 2)


def build_summary(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, cfg):
    fresh = sorted(a for a, h in hl.items() if h["band"] == NEW_BAND)
    by_flag = defaultdict(list)
    for u in up["rows"]:
        by_flag[u["flag"]].append(u["contract_id"])
    buckets = Counter(r["bucket"] for r in rows if r["bucket"])
    q = [r for r in ret["rows"] if r["grain"] == "quarter" and r["status"].startswith("ok")]
    m = [r for r in ret["rows"] if r["grain"] == "month" and r["status"].startswith("ok")]
    t12 = [r for r in ret["rows"] if r["grain"] == "trailing_12m" and r["status"].startswith("ok")]
    return {
        "skill": "revops-renewals", "as_of": as_of.isoformat(), "inputs": inputs,
        "contracts": len(rows), "open": sum(is_open(r) for r in rows),
        "buckets": {b: buckets.get(b, 0) for b in ["Past renewal"] + [f"T-{x}" for x in cfg["buckets"]] + ["Later"]},
        "arr_at_stake": up["at_stake"],
        "missed_notice_windows": ids(missed_windows(rows)),
        "notices_due_soon": ids(notices_due(rows, cfg)), "notice_soon_days": cfg["notice_soon_days"],
        "traps": {"missed_window": ids([t for t in tr["traps"] if t["trap"] == "Missed window"]),
                  "deadline_close": ids([t for t in tr["traps"] if t["trap"] == "Deadline close"]),
                  "at_risk_if_business_days": ids([t for t in tr["traps"] if t["trap"] == "At risk if business days"]),
                  "count_by_hand": ids(tr["count_by_hand"]), "window_days": cfg["trap_window_days"]},
        "deadlines": {"computed": sum(r["deadline_status"].startswith("computed") for r in rows),
                      "basis_assumed": ids([r for r in rows if r["deadline_status"].startswith("computed:")]),
                      "business_days": ids([r for r in rows if r["deadline_status"].startswith("not computed")]),
                      "not_found": sum(r["deadline_status"].startswith("not found") for r in rows),
                      "not_assessed": sum(r["deadline_status"].startswith("not assessed") for r in rows)},
        "uplift": {"over_cap": by_flag.get("Over cap", []), "not_applied": by_flag.get("Uplift not applied", []),
                   "below_escalator": by_flag.get("Below escalator", []),
                   "within_cap": by_flag.get("Within cap", []),
                   "not_assessed": sum(1 for u in up["rows"] if u["flag"] not in ("Over cap", "Uplift not applied",
                                                                                  "Within cap", "Below escalator"))},
        "at_risk": ids(risk, "account"),
        "at_risk_action": ids([r for r in risk if r["tier"] == "action"], "account"),
        "watch_list": ids([r for r in risk if r["tier"] == "watch"], "account"),
        "at_risk_notice_open": ids([r for r in risk if r["tier"] == "action" and
                                    r["notice_window"].startswith("open")], "account"),
        "champion_flags": [{"account": f["account"], "contact": f["contact"], "flag": f["flag"]}
                           for f in (champ or {}).get("flags", [])],
        "health": {"accounts_scored": sum(1 for h in hl.values() if h["score"] is not None),
                   "bands": dict(Counter(h["band"] if h["band"] in ("Green", "Yellow", "Red") else "not assessed"
                                         for h in hl.values())),
                   "weights": cfg["health_weights"], "weights_sum": weight_sum(cfg), "backtest": bt,
                   **({"not_scored_new": fresh} if fresh else {})},
        "retention": {"headline": retention_headline(ret),
                      "trailing_12m": t12[-1] if t12 else None,
                      "quarterly": [{k: r[k] for k in ("period", "window", "nrr_pct", "grr_pct", "status")}
                                    for r in ret["rows"] if r["grain"] == "quarter"],
                      "currency": ret.get("currency"), "latest_month": m[-1] if m else None,
                      "latest_quarter": q[-1] if q else None, "notes": ret["notes"],
                      **({"quarters": f"fiscal, year starting in month {cfg['fiscal_year_start_month']}, named by the "
                                      "calendar year it ends in"} if cfg["fiscal_year_start_month"] != 1 else {})},
        "conflicts": conf, "instruction_like": flagged,
    }


def share(v, total):
    return f"{round(100 * v / total, 1):g}%"


def plural(n, word, many=None):
    return f"{n} {word if n == 1 else (many or word + 's')}"


def report(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, contracts, cfg, ub=None,
           matrix=None, unread_files=()):
    L = ["# Renewals", "",
         f"As of {as_of.isoformat()}. Read-only: nothing was changed in any system and no one was contacted.", ""]
    srcs = ", ".join(f"{k} ({v.get('file') or v.get('folder')}, {v.get('rows', v.get('documents'))} "
                     f"{'rows' if 'rows' in v else 'documents'})" for k, v in inputs.items())
    L += [f"Inputs: {srcs}.", ""]
    missed, due = missed_windows(rows), notices_due(rows, cfg)
    action = [r for r in risk if r["tier"] == "action"]
    watch = [r for r in risk if r["tier"] == "watch"]
    soon = cfg["notice_soon_days"]
    auto = sum(r["auto_renew"] == "yes" for r in missed)
    over = sum(u["flag"] == "Over cap" for u in up["rows"])
    unconfirmed = sum(r["status"].startswith("past renewal") for r in rows)
    hl12 = retention_headline(ret)
    L += [f"Summary: {plural(sum(is_open(r) for r in rows), 'open contract')}" +
          (f", plus {unconfirmed} past {'its' if unconfirmed == 1 else 'their'} renewal date with no renewal recorded "
           "(confirm status)" if unconfirmed else "") + "; "
          f"{plural(len(missed), 'missed notice window')}" + (f" ({auto} auto-renewing)" if missed else "") +
          f"; {plural(len(due), 'notice')} due in the next {soon} days; "
          f"{plural(len(action), 'account')} needing action and {len(watch)} on the watch list; "
          f"{plural(over, 'renewal quote')} over its uplift cap" + (
              f"; NRR {pct(hl12['nrr_pct'])} and GRR {pct(hl12['grr_pct'])} over the trailing 12 months to the end of "
              f"{hl12['period']}" if hl12["nrr_pct"] is not None else "") + ".", ""]
    # 1. missed notice windows
    L += ["## Missed notice windows", ""]
    if missed:
        L.append("Open contracts (not renewed or cancelled) whose notice deadline has passed while the renewal date "
                 "has not, soonest renewal first. Auto-renew yes: it renews on the renewal date unless the contract "
                 "allows otherwise; read its notice clause before telling anyone it can still be cancelled. Auto-renew "
                 "no: it won't renew on its own; check whether the contract asked for notice to renew on its terms.")
        L.append("")
        L += table(["Contract", "Account", "Renewal", "Notice deadline", "Days since deadline", "Auto-renew",
                    "Annual value"],
                   [[r["contract_id"], r["account"], r["renewal_date"],
                     r["notice_deadline"] + (" (latest possible)" if r["deadline_status"] == BASIS_UNKNOWN else ""),
                     -r["days_to_deadline"], r["auto_renew"], money(r["annual_value"], r["currency"])] for r in missed])
    else:
        L.append("None: no open contract has a notice deadline that has passed.")
    rough = [(r, *rough_business(r, r["_c"]["fields"])) for r in rows if is_open(r)]
    gone = [(r, b, d) for r, b, d in rough if b is not None and d < 0]
    if gone:
        L += ["", "Business-day notice that has probably passed too (roughly, holidays ignored; count it with the "
                  "contract's calendar): " + "; ".join(f"{r['contract_id']} {r['account']}, deadline about "
                                                       f"{b.isoformat()}, renews {r['renewal_date']}" for r, b, d in gone)
              + "."]
    L.append("")
    # 2. notices due soon
    L += ["## Notices due soon", ""]
    if due:
        L.append(f"Open contracts whose notice deadline falls in the next {soon} days [pack default], soonest first.")
        L.append("")
        L += table(["Contract", "Account", "Notice deadline", "Days left", "Renewal", "Auto-renew", "Annual value"],
                   [[r["contract_id"], r["account"],
                     r["notice_deadline"] + (" (latest possible)" if r["deadline_status"] == BASIS_UNKNOWN else ""),
                     r["days_to_deadline"], r["renewal_date"], r["auto_renew"], money(r["annual_value"], r["currency"])]
                    for r in due])
    else:
        L.append(f"None in the next {soon} days.")
    near = [(r, b, d) for r, b, d in rough if b is not None and 0 <= d <= soon]
    if near:
        L += ["", "Business-day notice that may fall in the same days (roughly, holidays ignored; count it): " +
              "; ".join(f"{r['contract_id']} {r['account']}, deadline about {b.isoformat()}" for r, b, d in near) + "."]
    L.append("")
    # 3. risk
    w = cfg["health_weights"]
    tot = weight_sum(cfg)
    L += ["## Accounts at risk", "",
          "Health score: each signal on 0-100, weighted " + ", ".join(f"{k} {fmt_value(v)} ({share(v, tot)})"
                                                                    for k, v in w.items()) +
          " [pack default, unsourced], over the signals each account has. " +
          ("The weights sum to 100." if tot == 100 else
           f"The weights sum to {tot}, not 100: each is relative, and an account's score is divided by the weights of "
           "the signals it has, so only the shares in brackets count.") +
          (f" The five usage, seat, support, NPS and payment weights make 100 and the champion's {fmt_value(w['champion'])} "
           "sits on top, so the back-test, which leaves the champion out, keeps the same base."
           if w.get("champion") and tot - w["champion"] == 100 else "") +
          " Green 80+, Yellow 60-79, Red under 60 [pack default]. Listed: red, or a champion or sponsor who left or went "
          f"quiet for more than {cfg['champion_inactive_days']} days [pack default].", ""]
    L.append(backtest_text(bt))
    L.append("")
    if matrix is not None:   # fitted: the list uses the matrix score, so say so in place of the pack's score
        ins = [x for x in matrix["inputs"] if x["in_score"]]
        L[-4:-1] = [
            "Score from the health matrix, fitted to your profile (see the Health matrix section below and "
            "health_matrix.md): each "
            "signal on 0-100, weighted " + ", ".join(f"{x['signal']} {fmt_value(x['weight'])} ({x['share_pct']}%)"
                                                     for x in ins) +
            f" (weights used: {matrix['weights_used']}), over the signals each account has. Green 80+, Yellow 60-79, "
            f"Red under 60 [pack default]. Listed: red, or a champion or sponsor who left or went quiet for more "
            f"than {cfg['champion_inactive_days']} days [pack default].", "",
            matrix_calibration_line(matrix) + " The pack's back-test of the built-in signals alone: " +
            (bt.get("status") or "") + "."]
        if matrix.get("segments"):
            L[-4:-4] = ["Accounts in a segment are scored with that segment's own matrix and bands (By segment, below); the "
                        "weights here are the company-wide ones, for accounts with no usable segment. " +
                        matrix["segments"]["caution"] + " (one currency at a time).", ""]
    trust = matrix is not None or bt.get("verdict") != "does not separate"
    if not trust:
        L += ["Because the back-test finds that the bands don't tell churn from renewal here, a red or yellow band alone puts "
              "no account in the action list, only the signals behind it do; the band is shown for information.", ""]
    if action:
        L.append(f"Needing action ({len(action)}): of the listed accounts, those that "
                 + ("are red or yellow, lost a champion or sponsor, or " if trust else "lost a champion or sponsor, or ") +
                 "show two kinds of signal (a quiet champion plus a single signal scoring under "
                 f"{fmt_value(cfg['health_red'])}" + ("" if trust else ", or two single signals under it") + "); " + ("red first, then the largest annual value" if matrix is not None and
                                                         matrix.get("segments") else "soonest renewal first") +
                 ". Notice window, read as the vendor: while it "
                 "is open the customer can still give notice, so the save work is most urgent there; once it has "
                 "passed, an auto-renewing contract renews unless its own terms say otherwise. Annual value adds up all the "
                 "account's open contracts; Renewal is the first of them.")
        L.append("")
        by_seg = matrix is not None and matrix.get("segments")
        L += table(["Account"] + (["Matrix"] if by_seg else []) +
                   ["Score", "Band", "Reasons", "Renewal", "Bucket", "Notice window", "Annual value"],
                   [[r["account"]] + ([r["matrix_used"]] if by_seg else []) +
                    [r["health_score"] if r["health_score"] != "" else "-", r["band"], r["reasons"],
                     r["renewal_date"] or "-", r["bucket"] or "-", r["notice_window"],
                     risk_value(r)]
                    for r in action])
    elif watch:
        L.append("No account needs action now.")
    elif not hl and not champ:
        L.append("Not assessed: " + absent("--contacts", absent("--signals", "no signals or contacts file")) + ".")
    else:
        L.append("No account is red or has a champion flag.")
    if watch:
        L += ["", f"Watch list: {plural(len(watch), 'more account')}, " + (
                  f"green or unscored, whose only signal is a champion or sponsor quiet for more than {cfg['champion_inactive_days']} days"
                  if trust else f"with one kind of signal only: a champion or sponsor quiet for more than "
                  f"{cfg['champion_inactive_days']} days, or a low health score") +
              ". They are under Watch list below and in at_risk.csv (tier watch)."]
    open_keys = {norm_key(r["account"]) for r in rows if is_open(r) or r["status"].startswith("past renewal")}
    closed_accts = sorted(a for a in hl if norm_key(a) not in open_keys)
    left_out = [a for a in closed_accts if hl[a]["band"] in ("Green", "Yellow", "Red")]
    unscored = len(closed_accts) - len(left_out)
    if closed_accts:
        have = lambda n: "has" if n == 1 else "have"  # noqa: E731
        L += ["", (f"{plural(len(left_out), 'scored account')} {have(len(left_out))} no open contract, so "
                   f"{'it is' if len(left_out) == 1 else 'they are'} left out of this list: "
                   f"{', '.join(left_out[:8])}{', ...' if len(left_out) > 8 else ''}." if left_out else "") +
              (" " if left_out and unscored else "") +
              (f"{unscored} {'more ' if left_out else ''}account{'' if unscored == 1 else 's'} with no open contract "
               f"{have(unscored)} no score{' either' if left_out else ''}: no signals, too few of them, or too new."
               if unscored else "")]
    fresh = sorted(a for a, h in hl.items() if h["band"] == NEW_BAND)
    if fresh:
        L += ["", f"Not scored: {plural(len(fresh), 'account')} paying for fewer than {cfg['backtest_min_tenure_months']} "
              f"months ({', '.join(fresh[:8])}{', ...' if len(fresh) > 8 else ''}): too new for a health score to mean "
              "anything; follow the onboarding plan instead."]
    if champ and champ["not_assessed"]:
        L += ["", "Champions not assessed (no activity date): " +
              ", ".join(f"{x['contact']} ({x['account']})" for x in champ["not_assessed"]) + "."]
    L.append("")
    # 4. calendar: open renewals only
    cal = [r for r in rows if is_open(r) or r["status"].startswith("past renewal")]
    past = [r for r in rows if r not in cal]
    L += ["## Renewal calendar", ""]
    order = [f"T-{b}" for b in cfg["buckets"]] + ["Later", "Past renewal"]
    cnt = Counter(r["bucket"] for r in cal if r["bucket"])
    L.append("Renewals by bucket (open contracts, plus Past renewal: past the renewal date with no renewal "
             "recorded) [pack default T-30/T-60/T-90]: " +
             ", ".join(f"{b} {cnt.get(b, 0)}" for b in order) + "." +
             (f" No renewal date, so in no bucket: {sum(not r['bucket'] for r in cal)}."
              if any(not r["bucket"] for r in cal) else "") +
             (f" Renewed and ended contracts ({len(past)}) are under Renewed and ended contracts below." if past else ""))
    L.append("Notice deadline = renewal date - notice days, for calendar-day notice (\"computed\"). Business-day "
             "notice gets no date: count it with the contract's own calendar. \"not found\" means a source was "
             "read and holds no value; \"not assessed\" means no deadline could be worked out, and its reason follows it, "
             "such as conflicting values (listed under Data notes), an unreadable notice period or no renewal date.")
    L.append("")
    if cal:
        L += table(["Renewal", "Days", "Bucket", "Account", "Contract", "Owner", "Auto-renew", "Notice deadline",
                    "Annual value", "Check"],
                   [[r["renewal_date"], r["days_to_renewal"], r["bucket"] or r["status"], r["account"],
                     r["contract_id"], r["owner"] or "-", r["auto_renew"], r["notice_deadline"] or r["deadline_status"],
                     money(r["annual_value"], r["currency"]), r["checks"] or "-"] for r in cal])
    else:
        L.append("No open renewals.")
    L.append("")
    # 5. traps
    L += ["## Auto-renew traps", "",
          f"Auto-renewing open contracts whose notice deadline has passed (Missed window) or falls within "
          f"{cfg['trap_window_days']} days (Deadline close) [pack default window]. With no notice basis, the calendar-day "
          "date is the latest possible one; if a business-day reading (notice days x 7/5, rounded up, holidays "
          "ignored) falls in the window or has passed, it is At risk if business days; a stated business-day "
          "notice is checked the same way, with no calendar date. A notice only works if it follows "
          "the contract's own notice terms (who, how, where).", ""]
    if tr["traps"]:
        L += table(["Trap", "Account", "Contract", "Notice deadline", "Renewal", "Annual value", "What"],
                   [[t["trap"], t["account"], t["contract_id"], t["notice_deadline"] or "count by hand", t["renewal_date"],
                     money(t["annual_value"], t["currency"]), t["what"]] for t in tr["traps"]])
    else:
        L.append("None found.")
    if tr["count_by_hand"]:
        L += ["", "Count by hand (no exact date is given):", ""]
        L += [f"- {t['account']} ({t['contract_id']}), renews {t['renewal_date']}: {t['why']}" for t in tr["count_by_hand"]]
    L.append("")
    # 6. uplift
    L += ["## Uplift", ""]
    order = ["Over cap", "Below escalator", "Uplift not applied", "Within cap"]
    flagged_up = [u for u in up["rows"] if u["flag"] in order]
    if flagged_up:
        L += ["A cap is a ceiling (the most the price may rise); an escalator is a required increase. Below escalator: "
              "the planned price is under what the contract already requires.", ""]
        L += table(["Flag", "Account", "Contract", "Annual value", "Planned", "Uplift", "Cap", "Escalator",
                    "Over cap by", "Short of escalator by", "Cap allows"],
                   [[u["flag"], u["account"], u["contract_id"], money(u["annual_value"], u["currency"]),
                     money(u["renewal_price"], u["currency"]), f"{u['uplift_pct']}%",
                     f"{u['uplift_cap_pct']}%" if isinstance(u["uplift_cap_pct"], (int, float)) else "-",
                     f"{fmt_value(u['escalator_pct'])}%" if u["escalator_pct"] != "" else "-",
                     money(u["over_cap_amount"], u["currency"]) if u["over_cap_amount"] != "" else "-",
                     money(u["short_of_escalator_amount"], u["currency"]) if u["short_of_escalator_amount"] != "" else "-",
                     money(u["allowed_uplift_amount"], u["currency"]) if u["allowed_uplift_amount"] != "" else "-"]
                    for u in sorted(flagged_up, key=lambda u: (order.index(u["flag"]), u["account"]))])
    else:
        L.append("No contract has both a planned renewal price and an uplift cap or escalator to compare.")
    rest = Counter(u["flag"].split(" (")[0] for u in up["rows"] if u not in flagged_up)
    if rest:
        L += ["", "Not compared: " + "; ".join(f"{k} ({n})" for k, n in sorted(rest.items())) + "."]
    L += ["", "ARR at stake by bucket (annual value of open contracts and of those past their renewal date with no "
                  "renewal recorded; each currency on its own):", ""]
    if up["at_stake"]:
        in_cal = sum(1 for r in rows if is_open(r) or r["status"].startswith("past renewal"))
        missing = in_cal - sum(x["contracts"] for x in up["at_stake"])
        L += table(["Bucket", "Currency", "Contracts", "Annual value", "Cap allows (contracts)", "Planned (contracts)"],
                   [[s["bucket"], s["currency"] or "-", s["contracts"], money(s["annual_value"]),
                     f"{money(s['allowed_uplift'])} ({s['allowed_contracts']})" if s["allowed_contracts"] else "no usable cap",
                     f"{money(s['planned'])} ({s['planned_contracts']})"]
                    for s in up["at_stake"]])
        if any(s["allowed_contracts"] < s["contracts"] for s in up["at_stake"]):
            L += ["", "Cap allows is the most the price may rise, added up over the contracts with a usable cap (their number "
                      "is in brackets). The other contracts have no cap on file or one that can't be used: that is not a cap of 0."]
        if missing:
            L += ["", f"{plural(missing, 'contract')} in the renewal calendar {'is' if missing == 1 else 'are'} not in "
                      "this table (no renewal date or no readable annual value)."]
    else:
        L.append("No open contract has both a renewal date and an annual value.")
    L.append("")
    # 6b. usage commitments
    if ub and (ub["rows"] or ub["status"].startswith("not assessed: contracts")):
        L += ["## Usage commitments", "",
              "Burn ratio = (consumed / committed) / (days elapsed / days in the commitment period); above 1 the "
              "commitment runs out before the period ends. Where a contract grants its commitment a year at a time "
              "(commitment period annual), the period is the current contract year and the commitment is that year's "
              "grant, as the commitment-burn-rate definition says for multi-year deals; with no commitment period "
              "given, the period is the whole term from start to renewal date, and the row says so. A monthly "
              f"minimum is not assessed here. Early renewal: ratio {fmt_value(cfg['burn_fast'])} or more, or a run-out date "
              f"(at the last {cfg['burn_window_months']} months' pace) before the period ends; Slow burn: "
              f"{fmt_value(cfg['burn_slow'])} or less [pack default thresholds; formula from the commitment-burn-rate "
              "working definition]. Pay-as-you-go accounts have no commitment to burn.", ""]
        if ub["rows"]:
            L += table(["Flag", "Account", "Contract", "Renewal", "Commitment", "Measured over", "Used",
                        "Period elapsed", "Burn ratio", "Runs out", "What"],
                       [[u["flag"], u["account"], u["contract_id"], u["renewal_date"] or "-",
                         money(u["commitment"], u["currency"]) if isinstance(u["commitment"], (int, float)) else "-",
                         (f"{u['period_start']} to {u['period_end']} (" + ("yearly grant" if u["commitment_period"] ==
                          "annual" else "whole term" + (", no period given" if u["commitment_period"] == NO_PERIOD
                                                        else "")) + ")") if u["period_start"] else "-",
                         f"{u['consumed_pct']}%" if u["consumed_pct"] != "" else "-",
                         f"{u['term_elapsed_pct']}%" if u["term_elapsed_pct"] != "" else "-",
                         u["burn_ratio"] if u["burn_ratio"] != "" else "-", u["projected_run_out"] or "-", u["what"]]
                        for u in ub["rows"]])
        else:
            L.append(ub["status"].capitalize() + ".")
        L.append("")
    # 7. watch list
    if watch:
        L += ["## Watch list", "",
              ("Green or unscored accounts whose only signal is a quiet champion or sponsor." if trust else
               "Accounts with one kind of signal only: a quiet champion or sponsor, or a low health score.") +
              " Worth a check-in before the renewal; not urgent on this evidence.", ""]
        L += table(["Account", "Score", "Band", "Reasons", "Renewal", "Bucket", "Annual value"],
                   [[r["account"], r["health_score"] if r["health_score"] != "" else "-", r["band"], r["reasons"],
                     r["renewal_date"] or "-", r["bucket"] or "-", risk_value(r)]
                    for r in watch])
        L.append("")
    # 8. retention
    L += ["## Retention", ""]
    ccy = ret.get("currency") or ""
    if not ret["rows"]:
        L.append("Not assessed: " + absent("--arr-movements", "no arr_movements file") + "." if not ret["notes"] else
                 "Not assessed.")
    else:
        h = retention_headline(ret)
        if h["nrr_pct"] is not None:
            L.append(f"**NRR {pct(h['nrr_pct'])} and GRR {pct(h['grr_pct'])}** over the trailing 12 months to the end of "
                     f"{h['period']} ({h['window_start']} to {h['window_end']}), on the {h['logos_start']} accounts that "
                     f"held {money(h['start'], ccy)} of ARR on {h['window_start']}" +
                     ("; small sample" if "small sample" in h["status"] else "") + ".")
        else:
            L.append(f"NRR and GRR: {h['status']}. The quarterly figures below cover one quarter each and are not "
                     "annual NRR or GRR.")
        L += ["", "NRR = recurring revenue at the end of the 12 months from the accounts paying at the start "
              "(expansion, contraction and churn counted) / their recurring revenue at the start; GRR = the same with "
              "expansion left out and each account's losses capped at its starting amount. Accounts that joined inside "
              "the window are left out. This is the cohort method and 12-month window of the RevOps wiki's "
              "net revenue retention and gross revenue retention pages, and the figure to compare with annual "
              "benchmarks.", ""]
        t12 = [r for r in ret["rows"] if r["grain"] == "trailing_12m"]
        if t12:
            L += table(["12 months to the end of", "Window", "ARR at start", "NRR", "GRR", "Logos lost", "Status"],
                       [[r["period"], f"{r['window_start']} to {r['window_end']}", money(r["start"], ccy),
                         pct(r["nrr_pct"]), pct(r["grr_pct"]),
                         f"{r['logos_churned']} of {r['logos_start']}" if r["logos_start"] != "" else "-",
                         r["status"]] for r in t12])
            L.append("")
        L.append("Quarterly NRR and GRR cover one quarter each, so they are not comparable with annual benchmarks. "
                 "GRR = (starting - contraction - churn) / starting; NRR = (starting + expansion - contraction - "
                 "churn) / starting, counting only accounts that held ARR at the period start (accounts new in the period "
                 "are outside both). Dividing the period totals by the same start gives a bridge figure, which can "
                 "differ; it is in retention.csv as bridge_nrr_pct / bridge_grr_pct. Logo churn counts accounts that went to "
                 "zero; revenue churn is churned ARR / starting ARR. The 95% interval is for logo churn, a share of "
                 "accounts; GRR and NRR are ratios of money and have none.")
        if ccy:
            L += ["", f"Amounts in {ccy}."]
        L.append("")
        qs = [r for r in ret["rows"] if r["grain"] == "quarter"]
        L += table(["Quarter", "Starting", "Quarterly NRR", "Quarterly GRR", "Logo churn", "Revenue churn", "Status"],
                   [[r["period"], money(r["start"], ccy), pct(r["nrr_pct"]), pct(r["grr_pct"]),
                     f"{r['logos_churned']} of {r['logos_start']} ({pct(r['logo_churn_pct'])}, 95% CI "
                     f"{pct(r['logo_churn_low'])}-{pct(r['logo_churn_high'])})" if r["logos_start"] != "" else "-",
                     pct(r["revenue_churn_pct"]), r["status"]] for r in qs])
        coh = [r for r in ret["rows"] if r["grain"] == "cohort"]
        latest = {}
        for r in coh:
            latest[r["cohort"]] = r
        if latest:
            L += ["", "By start cohort, the quarter in which an account's first ARR was added. These rates run from the cohort's start "
                  "to the end of the quarter shown, not over one quarter like the table above. ARR at start is what the cohort "
                  "held at the end of its first quarter or, for accounts already there when the file begins, at the "
                  "beginning of the file.", ""]
            L += table(["Cohort", "Up to the end of", "ARR at start", "NRR since start", "GRR since start", "Logos lost since start", "Status"],
                       [[r["cohort"], r["period"] or "-", money(r["start"], ccy), pct(r["nrr_pct"]), pct(r["grr_pct"]),
                         f"{r['logos_churned']} of {r['logos_start']}" if r["logos_churned"] != "" else "-",
                         r["status"]] for r in latest.values()])
        L += ["", "Monthly figures and every cohort quarter are in retention.csv."]
    if ret["notes"]:
        L += [""] + [f"- {n}" for n in ret["notes"]]
    L.append("")
    # 9. renewed and ended contracts
    if past:
        ahead = sum(1 for r in past if r["renewal_date"] and str(r["renewal_date"]) > as_of.isoformat())
        L += ["## Renewed and ended contracts", "", "For the record; nothing here needs a notice." +
              ((f" All {ahead} have" if ahead == len(past) > 1 else f" {ahead} of these {len(past)} {'has' if ahead == 1 else 'have'}")
               + f" {'a renewal date' if ahead == 1 else 'renewal dates'} still ahead: "
               "already renewed, or cancelled before it." if ahead else ""), ""]
        L += table(["Renewal", "Account", "Contract", "Status", "Auto-renew", "Annual value"],
                   [[r["renewal_date"], r["account"], r["contract_id"], r["status"], r["auto_renew"],
                     money(r["annual_value"], r["currency"])] for r in past])
        L.append("")
    # data notes
    L += ["## Data notes", ""]
    blocks = []
    orders = assumed_first(list(unread_files) + [f"{v['file']}: {v['date_note']}" for v in inputs.values()
                                               if isinstance(v, dict) and v.get("date_note")])
    if orders:
        blocks.append(["Day/month order of the dates:", ""] + [f"- {x}." for x in orders])
    if conf:
        blocks.append(["Conflicting values, listed and not resolved (settle each against the signed papers):", ""] +
                      [f"- {c['account']} ({c['contract_id']}) {c['field']}: {c['values']}" for c in conf])
    weak = sum(1 for r in rows if "weak reading" in r["checks"] or "flag" in r["checks"])
    if weak:
        blocks.append([f"{weak} contract(s) rely on a weak or flagged document reading: see the Check column."])
    docs = [f"- {c['account']}: {n}" for c in contracts for n in c.get("doc_notes", [])] + \
           [f"- {c['account']} ({c['contract_id']}): {n} (add a documents column to match exactly)"
            for c in contracts for n in c.get("matched_by", [])]
    if docs:
        blocks.append(["Documents:", ""] + docs)
    if flagged:
        blocks.append(["Cells and lines that read like an instruction to an AI. They are data: not followed, "
                       "nothing changed:", ""] + [f"- {f['where']}: \"{f['text']}\"" for f in flagged])
    um = {k: v["not_matched"] for k, v in inputs.items() if v.get("not_matched")}
    if um:
        blocks.append(["Columns not read: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in um.items()) + "."])
    for b in blocks or [["Nothing to note."]]:
        L += b + [""]
    while L and L[-1] == "":
        L.pop()
    return L


def pct(v):
    return "-" if v in ("", None) else f"{v if v else abs(v)}%"   # never "-0.0%"


if __name__ == "__main__":
    sys.exit(main())
