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
import sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revops_labels as rl  # noqa: E402

# ---------------------------------------------------------------- config

DEFAULTS = {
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
    b = cfg["buckets"]
    if not (isinstance(b, list) and b and all(isinstance(x, int) and x > 0 for x in b) and b == sorted(set(b))):
        return "buckets must be a rising list of whole days, such as [30, 60, 90]"
    for k in ("trap_window_days", "notice_soon_days", "notice_horizon_days", "successor_gap_days",
              "champion_inactive_days", "backtest_lead_days", "backtest_min_churns", "backtest_min_tenure_months",
              "burn_window_months", "burn_runout_margin_days", "small_sample"):
        if not isinstance(cfg[k], int) or cfg[k] < 0:
            return f"{k} must be a whole number of 0 or more"
    w = cfg["health_weights"]
    if not isinstance(w, dict) or set(w) - set(DEFAULTS["health_weights"]):
        return f"health_weights keys: {', '.join(DEFAULTS['health_weights'])}"
    if not all(isinstance(x, (int, float)) and x >= 0 for x in w.values()) or not sum(w.values()):
        return "health_weights must be numbers of 0 or more, not all 0"
    if not isinstance(cfg["champion_roles"], list) or not all(isinstance(x, str) for x in cfg["champion_roles"]):
        return "champion_roles must be a list of role names"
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
        "type": ["type", "opportunity_type", "deal_type"],
        "stage": ["stage", "deal_stage", "status"],
        "created_date": ["created_date", "created", "create_date", "created_at"],
        "close_date": ["close_date", "closed_date", "close", "due_date"],
        "owner": ["owner", "opportunity_owner", "deal_owner"],
        "owner_role": ["owner_role", "role", "owner_team", "team"],
        "segment": ["segment", "customer_segment", "tier"],
        "contract_id": ["contract_id", "contract", "renews_contract"],
    },
    "contacts": {
        "account": ["account", "account_name", "customer", "account_id"],
        "contact": ["contact", "name", "contact_name", "full_name"],
        "role": ["role", "contact_role", "relationship"],
        "last_activity": ["last_activity", "last_activity_date", "last_contacted", "last_touch"],
        "left": ["left", "left_company", "departed", "has_left", "contact_status", "status"],
    },
}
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


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%d-%b-%Y", "%Y/%m/%d")


def day_first_for(values):
    day_ev = month_ev = False
    for v in values:
        m = NUMERIC_DATE.match(str(v).strip())
        if m:
            day_ev |= int(m.group(1)) > 12
            month_ev |= int(m.group(2)) > 12
    return day_ev and not month_ev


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
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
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
         "ended", "expired"}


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
    day_first = day_first_for([r.get(f, "") for r in rows for f in DATE_FIELDS])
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
        out.append(c)
    return out, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched,
                 "raw": rows}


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
    rows = []
    for c in contracts:
        f = c["fields"]
        ren, how = c["_renewal"], c["_renewal_how"]
        row = {"contract_id": c["contract_id"], "account": c["account"], "owner": c["owner"], "_c": c,
               "renewal_date": show(ren) if not usable(ren) else ren["value"].isoformat(),
               "renewal_date_source": how, "days_to_renewal": "", "bucket": "", "status": "open"}
        st = norm_key(c["status_text"])
        days = (ren["value"] - as_of).days if usable(ren) else None
        succ, near = successor_of(c, contracts, ren["value"], cfg) if usable(ren) else (None, [])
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
                                     "allowed_uplift": 0.0, "planned": 0.0, "planned_contracts": 0})
            s["contracts"] += 1
            s["annual_value"] += cur["value"]
            if row["allowed_uplift_amount"] != "":
                s["allowed_uplift"] += row["allowed_uplift_amount"]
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
    for r in rows:
        m, v = to_date(r.get("month", "")), to_num(r.get("consumed", ""))
        if m is None or v is None or v < 0:
            bad += 1
            continue
        key = ("contract", r["contract_id"]) if r.get("contract_id") else ("account", norm_key(r.get("account", "")))
        out[(key, dt.date(m.year, m.month, 1))] += v
    return out, {"file": name, "rows": len(rows), "unreadable_rows": bad, "columns": sorted(cols),
                 "not_matched": unmatched, "raw": rows}


USAGE_COLS = ["contract_id", "account", "owner", "renewal_date", "currency", "pricing", "commitment", "consumed",
              "consumed_pct", "term_elapsed_pct", "burn_ratio", "daily_rate", "projected_run_out", "flag", "what"]


def usage_burn(rows, usage, as_of, cfg):
    """Commitment burn per open contract: (consumed / committed) / (days elapsed / days in term), with the run-out date
    projected from the last burn_window_months of usage. Fast burn or a run-out before the renewal opens an early
    renewal; slow burn puts the renewal's size at risk; pay-as-you-go has no commitment to burn."""
    if usage is None:
        return {"status": "not assessed: no usage file (give --usage to check commitment burn)", "rows": []}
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
               "what": ""}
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
            st = start["value"]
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
                    row["what"] = (f"{round(100 * share_used)}% of the commitment used with "
                                   f"{round(100 * (1 - share_time))}% of the term left: overage now; open the early "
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
                                       "renewal" if run_out is not None and (ren - run_out).days > margin else "") +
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
    day_first = day_first_for([r.get("last_activity", "") for r in rows])
    for r in rows:
        r["_last"] = to_date(r.get("last_activity", ""), day_first)
        r["_left"] = norm_key(r.get("left", "")) in LEFT_WORDS
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows}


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
    day_first = day_first_for([r.get("date", "") for r in rows])
    for r in rows:
        r["_date"] = to_date(r.get("date", ""), day_first)
        for k in SIGNAL_NUMS:
            r["_" + k] = to_num(r.get(k, ""))
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched,
                  "dated": "date" in cols, "raw": rows}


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


def health(signal_rows, champ, as_of, cfg):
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
        name = r.get("account") if r else by_acct[k]["account"]
        out[name] = {"score": score, "coverage": cov, "band": band, "as_of": r["_date"].isoformat()
                     if r and r["_date"] else "", "signals": {s: (round(sc[s], 1) if sc.get(s) is not None else None)
                                                             for s in SIGNALS}}
    return out


def at_risk(rows, hl, champ, cfg):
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
            reasons.append(f"health {h['score']} (red)")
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
        acct = names.get(k) or st.get("account") or (first["account"] if first else k)
        band = h["band"] if h else "not assessed: no signals"
        # a single signal scoring under the red line (the champion's own score aside) counts as a kind of signal
        weak = [f"{s} {fmt_value(v)}" for s, v in ((h or {}).get("signals") or {}).items()
                if s != "champion" and v is not None and v < cfg["health_red"]] if band != "Red" else []
        if weak:
            reasons.append("weak signal: " + ", ".join(weak))
        signals = bool(h and h["band"] == "Red") + bool(st["left"] and cfg["champion_left_is_risk"]) + \
            bool(st["inactive"]) + bool(weak)   # kinds of signal, not contacts: two quiet champions are one
        act = band in ("Red", "Yellow") or bool(st["left"] and cfg["champion_left_is_risk"]) or signals >= 2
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
    out.sort(key=lambda x: (x["tier"] != "action", x["days_to_renewal"] == "",
                            x["days_to_renewal"] if x["days_to_renewal"] != "" else 0, x["account"]))
    return out


AT_RISK_COLS = ["account", "health_score", "band", "coverage", "reasons", "renewal_date", "days_to_renewal", "bucket",
                "owner", "annual_value", "currency", "signals", "signals_date", "tier", "notice_window"]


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

def load_movements(path):
    rows, cols, unmatched = read_table(path, "movements")
    name = os.path.basename(path)
    for need in ("account", "month"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (looked for: {', '.join(ALIASES['movements'][need])})")
    out, bad, negative, signs = Moves(), 0, [], {"contraction": set(), "churn": set()}
    for r in rows:
        m = to_date(r.get("month", ""))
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
                 "not_matched": unmatched, "has_starting": "starting" in cols, "raw": rows}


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
            named = sorted(every & SHARED_SIGNS[ccy])
            return ccy, None, [f"the movements are written in {ccy} and which currency {ccy} means is not stated" +
                               (f" (the contracts use {' and '.join(named)})" if named else "") +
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


def quarter_label(d):
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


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
    return round((st + exp - con - chu) / st * 100, 1), round((st - con - chu) / st * 100, 1)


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


def period_row(grain, label, cohort, keys, table, ms, small, since=""):
    st = sum(table[k][ms[0]][0] or 0.0 for k in keys)
    unknown = [k for k in keys if any(table[k][m][0] is None for m in ms)]
    sums = {x: sum(table[k][m][1][x] for k in keys for m in ms) for x in ("new", "expansion", "contraction", "churn")}
    end = sum(table[k][ms[-1]][2] or 0.0 for k in keys)
    row = {"grain": grain, "period": label, "cohort": cohort, "quarters_since": since, "start": round(st, 2),
           **{x: round(v, 2) for x, v in sums.items()}, "end": round(end, 2)}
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
    small = cfg["small_sample"]
    keys = sorted(table)
    rows = [period_row("month", month_label(m), "", keys, table, [m], small) for m in months]
    quarters = defaultdict(list)
    for m in months:
        quarters[quarter_label(m)].append(m)
    for q, ms in quarters.items():
        if len(ms) == 3:
            rows.append(period_row("quarter", q, "", keys, table, ms, small))
        else:
            notes.append(f"{q} is only partly in the file ({len(ms)} of 3 months), so it has no quarter row, and no cohort row ends in it")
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
        cohorts[quarter_label(m_new) if m_new else "start not found"].append(k)
    qlist = list(quarters)
    whole = [q for q in qlist if len(quarters[q]) == 3]
    for c in sorted(cohorts, key=lambda c: (c == "start not found", not c.startswith("before"), c)):
        ks = cohorts[c]
        if c == "start not found":
            rows.append({"grain": "cohort", "period": "", "cohort": c, "quarters_since": "", "start": "", "new": "",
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


RETENTION_COLS = ["grain", "period", "cohort", "quarters_since", "start", "new", "expansion", "contraction", "churn",
                  "end", "nrr_pct", "grr_pct", "logos_start", "logos_churned", "logo_churn_pct", "logo_churn_low",
                  "logo_churn_high", "revenue_churn_pct", "status", "bridge_nrr_pct", "bridge_grr_pct",
                  "cohort_expansion", "cohort_contraction", "cohort_churn", "currency"]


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
        return {"status": no + "no arr_movements file, so there is no churn history to test against"}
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

WIKI = "https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/"
PROFILE_DIMS = {"pricing": ("seat", "usage", "hybrid", "services-heavy", "marketplace"),
                "motion": ("plg", "sales-led", "hybrid"),
                "segment": ("smb", "mid-market", "enterprise"),
                "product": ("application", "api", "data", "infrastructure")}
PROFILE_KEYS = set(PROFILE_DIMS) | {"key_integrations", "success_milestones", "signals", "weights",
                                    "contraction_share", "expansion_owner"}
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
    bad = sorted(set(p) - PROFILE_KEYS)
    if bad:
        raise InputError(f"profile: unknown key(s) {', '.join(bad)} (keys: {', '.join(sorted(PROFILE_KEYS))})")
    for k, allowed in PROFILE_DIMS.items():
        if k in p and norm_key(str(p[k])).replace(" ", "-") not in allowed:
            raise InputError(f"profile: {k} must be one of {', '.join(allowed)}")
        if k in p:
            p[k] = norm_key(str(p[k])).replace(" ", "-")
    for k in ("key_integrations", "success_milestones"):
        if k in p and not (isinstance(p[k], list) and all(isinstance(x, str) for x in p[k])):
            raise InputError(f"profile: {k} must be a list of names")
    if "weights" in p and p["weights"] not in ("start", "recommended"):
        raise InputError("profile: weights must be \"start\" or \"recommended\"")
    v = p.get("contraction_share", MATRIX_DEFAULTS["contraction_share"])
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 < v <= 1:
        raise InputError("profile: contraction_share must be a share above 0, up to 1")
    sigs = p.get("signals", {})
    if not isinstance(sigs, dict):
        raise InputError("profile: signals must be an object of {signal: {weight, direction, scale, label}}")
    for name, spec in sigs.items():
        if not isinstance(spec, dict) or set(spec) - {"weight", "direction", "scale", "label"}:
            raise InputError(f"profile: signals.{name} takes weight, direction, scale, label")
        w = spec.get("weight", 0)
        if isinstance(w, bool) or not isinstance(w, (int, float)) or w < 0:
            raise InputError(f"profile: signals.{name}.weight must be a number of 0 or more")
        if spec.get("direction", "higher") not in ("higher", "lower"):
            raise InputError(f"profile: signals.{name}.direction must be higher or lower (which is healthier)")
        if spec.get("scale", "percentile") not in SCALES:
            raise InputError(f"profile: signals.{name}.scale must be one of {', '.join(SCALES)}")
    eo = p.get("expansion_owner")
    if eo is not None and not (isinstance(eo, str) or (isinstance(eo, dict) and all(
            isinstance(x, str) for x in eo.values()))):
        raise InputError("profile: expansion_owner is a role, or {segment: role}")
    return p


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
    day_first = day_first_for([r.get("date", "") for r in rows])
    for r in rows:
        r["_date"] = to_date(r.get("date", ""), day_first)
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched,
                  "dated": "date" in cols, "raw": rows}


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
    (consumed so far / committed) / (days elapsed / days in term), month by month. The current burn and the back-test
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
        term = (ren - st).days
        com = f["commitment"]["value"]
        if term <= 0 or not com:
            continue
        used = 0.0
        for m in sorted(months):
            if m < dt.date(st.year, st.month, 1) or m >= ren:
                continue
            used += months[m]
            end = add_months(m, 1) - dt.timedelta(days=1)
            elapsed = (end - st).days + 1
            if elapsed > 0:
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


def matrix_snapshots(sig_rows, long_rows, burn, dims, profile, cfg, tiers=None):
    """{account key: {date or None: {signal: 0-100}}} from the wide signals, the long file (scaled per signal) and the
    burn series; plus {signal: spec} for each long signal and the display names."""
    snaps = defaultdict(lambda: defaultdict(dict))
    names = {}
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
        for (d, _t), kv in by.items():
            vals = [v for _, v in kv]
            for k, v in kv:
                pr = 50.0 if len(vals) == 1 else 100.0 * (sum(x < v for x in vals) + 0.5 * (
                    sum(x == v for x in vals) - 1)) / (len(vals) - 1)
                snaps[k][d]["support_by_tier"] = round(100 - pr, 1)
    for k, series in burn.items():
        for d, ratio in series:
            snaps[k][d]["commitment_burn"] = round(min(1.0, max(0.0, ratio)) * 100, 1)
    user = (profile or {}).get("signals", {})
    integ = {norm_key(x) for x in dims["key_integrations"]["value"]}
    miles = {norm_key(x) for x in dims["success_milestones"]["value"]}
    raw = defaultdict(lambda: defaultdict(dict))       # signal -> account -> date -> value text
    specs = {}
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
            snaps[k][d][sid] = round(100.0 * sum(done.get(m, False) for m in members) / len(members), 1)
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
            for d, kv in by_date.items():
                vals = [n for _, n in kv]
                for k, n in kv:
                    if len(vals) == 1:
                        pr = 50.0
                    else:
                        pr = 100.0 * (sum(x < n for x in vals) + 0.5 * (sum(x == n for x in vals) - 1)) / \
                            (len(vals) - 1)
                    snaps[k][d][sid] = round(100 - pr if flip else pr, 1)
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
                        snaps[k][d][sid] = round(sc, 1)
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


def matrix_health(snaps, names, champ, weights, as_of, cfg):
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
        name = names.get(k) or by_acct[k]["account"]
        out[name] = {"score": score, "coverage": cov, "band": band, "as_of": when.isoformat() if when else "",
                     "signals": {s: (round(sc[s], 1) if sc.get(s) is not None else None) for s in order}}
    return out


def calib_outcomes(moves, share):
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
    low = sorted(pairs, key=lambda x: x[0])[:max(1, math.ceil(len(pairs) / 3))]
    return round((sum(p for _, p in low) / len(low)) / base, 2) if base else None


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


def calibrate(snaps, weights, moves, cfg, profile, excluded=()):
    """Each signal's and the whole score's AUC and lift against churn or contraction, read a fixed lead before each
    outcome, with the small-sample guards of the back-test; recommended weights from the excess AUC of the signals
    that predict, withheld when the history is too small."""
    lead = cfg["backtest_lead_days"]
    share = (profile or {}).get("contraction_share", MATRIX_DEFAULTS["contraction_share"])
    base = {"lead_days": lead, "outcome": f"churn, or a month's contraction of {round(100 * share)}% or more of "
            "the account's ARR", "contraction_share": share, "rows": [], "score": None,
            "recommended_weights": None, "small_sample": True}
    if not moves:
        return {**base, "status": "not tested on your data: no arr_movements file",
                "recommendation_note": "no history: keep the start weights"}
    months, names, first_arr, outcomes, unavoidable = calib_outcomes(moves, share)
    if not any(o[2] for o in outcomes):
        return {**base, "status": "not tested on your data: no churn or contraction in arr_movements",
                "recommendation_note": "no outcomes to test against: keep the start weights"}
    wmap = {w["signal"]: w["weight"] for w in weights}
    per_signal, points, too_new = defaultdict(list), [], 0
    events = Counter(o[3] for o in outcomes if o[2])
    for k, when, pos, _kind in outcomes:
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
           "excluded_new": too_new, "rows": rows, "score": score, "small_sample": small, "_points": points,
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


def build_matrix(rows, sig, sig_info, long_rows, long_info, usage, champ, profile, moves, as_of, cfg, legacy_hl):
    """The health matrix document, the health scores the at-risk list uses, and whether the matrix is fitted."""
    fitted = bool(profile) or bool(long_rows)
    long_names = sorted({r.get("signal", "") for r in long_rows if r.get("signal")})
    dims = detect_profile(profile, rows, sig_info, long_names, usage)
    burn = burn_history(rows, usage)
    snaps, specs, names = matrix_snapshots(sig, long_rows, burn, dims, profile, cfg, value_tiers(rows))
    if any("support_by_tier" in v for by_date in snaps.values() for v in by_date.values()):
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
    cal = calibrate(snaps, weights, moves, cfg, profile, excluded)
    flags = []
    used = "start"
    points = cal.pop("_points", [])
    if (profile or {}).get("weights") == "recommended":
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
        hl = matrix_health(snaps, names, champ, weights, as_of, cfg)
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
        name = c["names"][0] if c["names"] else c["id"]
        add = ("give --usage with a commitment on each contract, or " if c["id"] == "commitment_burn" else "") + \
            f"add it as a long-format signal ({name})"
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
              f"{cal['excluded_new']} outcomes on accounts too new. AUC is the chance an account that churned or "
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
    return L + [""]


# ---------------------------------------------------------------- renewal opportunities and expansion ownership

OPP_DEFAULTS = {"renewal_opp_lead_days": 120,    # [operator via the wiki: renewal work starts 120 days out; pack
                                                 # default as the lead-time threshold, no benchmark exists]
                "renewal_opp_horizon_days": 180,  # [wiki: every renewal due in the next two quarters has an open
                                                  # renewal opportunity]
                "created_at_close_days": 1,       # [operator via the wiki: renewal created within a day of close]
                "close_lookback_months": 12}      # [wiki how-to-check: deals won in the last four quarters]
RENEWAL_TYPES = ("renewal",)
NEW_TYPES = ("new", "new business", "new logo", "net new")
EXPANSION_TYPES = ("expansion", "upsell", "up sell", "cross sell", "crosssell", "add on", "addon", "upgrade")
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


def opp_kind(t):
    k = norm_key(t)
    if any(k.startswith(x) for x in RENEWAL_TYPES):
        return "renewal"
    if any(k == x or k.startswith(x) for x in NEW_TYPES):
        return "new"
    if any(x in k for x in EXPANSION_TYPES):
        return "expansion"
    return ""


def load_opportunities(path):
    rows, cols, unmatched = read_table(path, "opportunities")
    name = os.path.basename(path)
    for need in ("account", "type"):
        if rows and need not in cols:
            raise InputError(f"{name}: no {need} column (looked for: {', '.join(ALIASES['opportunities'][need])})")
    df = day_first_for([r.get("created_date", "") for r in rows] + [r.get("close_date", "") for r in rows])
    for r in rows:
        r["_created"] = to_date(r.get("created_date", ""), df)
        r["_close"] = to_date(r.get("close_date", ""), df)
        r["_kind"] = opp_kind(r.get("type", ""))
        r["_won"] = "won" in norm_key(r.get("stage", "")) or norm_key(r.get("stage", "")) in ("closed", "booked")
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows}


def opportunity_checks(rows, opps, as_of, profile):
    """Renewal opportunity lead time and creation at close (renewal-not-created-at-close, renewals-worked-late), and
    expansion ownership (unclear-expansion-ownership)."""
    c = OPP_DEFAULTS
    ren_opps = [o for o in opps if o["_kind"] == "renewal"]
    renew_rows = []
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
               "flag": "", "what": ""}
        if not match:
            row["flag"] = "No renewal opportunity"
            row["what"] = (f"renews in {r['days_to_renewal']} days with no renewal opportunity: create it, linked to "
                           "the contract, with the due date and renewable amount")
        else:
            o = min(match, key=lambda o: o["_created"] or dt.date.max)
            row.update({"opportunity_id": o.get("opportunity_id", ""),
                        "created_date": o["_created"].isoformat() if o["_created"] else ""})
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
                  or (not o.get("contract_id") and norm_key(x["account"]) == norm_key(o["account"]))]
        ok = [x for x in linked if x["_created"] and (x["_created"] - o["_close"]).days <= c["created_at_close_days"]]
        if not ok:
            first = min((x["_created"] for x in linked if x["_created"]), default=None)
            at_close.append({"opportunity_id": o.get("opportunity_id", ""), "account": o["account"],
                             "close_date": o["_close"].isoformat(),
                             "renewal_created": first.isoformat() if first else "",
                             "what": ("renewal opportunity created " + (f"{(first - o['_close']).days} days after "
                                      "close" if first else "nowhere") + ": create it automatically at close")})
    exp = [o for o in opps if o["_kind"] == "expansion" and not o["_won"] and
           "lost" not in norm_key(o.get("stage", ""))]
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
    return {"renewals": renew_rows, "at_close": at_close, "expansion": out_exp, "expansion_count": len(exp),
            "rule": rule}


RENEWAL_OPP_COLS = ["contract_id", "account", "renewal_date", "days_to_renewal", "opportunity_id", "created_date",
                    "lead_days", "flag", "what"]
EXPANSION_COLS = ["opportunity_id", "account", "segment", "owner", "owner_role", "flag", "what"]


def opportunity_summary(oc):
    return {"renewal_lead_days": OPP_DEFAULTS["renewal_opp_lead_days"],
            "renewal_horizon_days": OPP_DEFAULTS["renewal_opp_horizon_days"],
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--contracts", help="contracts CSV/XLSX")
    ap.add_argument("--doc-extract", help="a revops-contract-extract output folder (or folder of folders) with fields.json")
    ap.add_argument("--arr-movements")
    ap.add_argument("--signals", help="usage and health signals per account, optionally dated")
    ap.add_argument("--contacts", help="champion and sponsor contacts with last activity and whether they left")
    ap.add_argument("--usage", help="metered usage per account (or contract) and month, for commitment burn")
    ap.add_argument("--signals-long", help="any signal in long format: account, date, signal, value")
    ap.add_argument("--profile", help="the business profile JSON: pricing, motion, segment, product, specifics")
    ap.add_argument("--opportunities", help="opportunities: renewal lead time and expansion ownership checks")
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
    for p in (a.contracts, a.arr_movements, a.signals, a.contacts, getattr(a, "usage", None),
              getattr(a, "signals_long", None), getattr(a, "profile", None), getattr(a, "opportunities", None)):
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
    champ = None
    if a.contacts:
        contacts, info = load_contacts(a.contacts)
        inputs["contacts"] = {k: v for k, v in info.items() if k != "raw"}
        raw.append((info["file"], info["raw"]))
        champ = champion_flags(contacts, as_of, cfg)
    profile = load_profile(a.profile) if getattr(a, "profile", None) else None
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
    hl = health(sig, champ, as_of, cfg) if (sig or champ) else {}
    moves = load_movements(a.arr_movements) if a.arr_movements else (None, None)
    matrix = None
    if sig or champ or long_rows:
        matrix, hl, fitted = build_matrix(rows, sig, sig_info, long_rows, long_info, usage, champ, profile,
                                          moves[0], as_of, cfg, hl)
        if not fitted:
            matrix["_legacy"] = True
    risk = at_risk(rows, hl, champ, cfg)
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
        absent = sorted({r["account"] for r in rows if is_open(r) and norm_key(r["account"]) not in inside})
        if absent and inside:
            ret["notes"].append(f"{len(absent)} account(s) with an open contract never appear in arr_movements "
                                f"({', '.join(absent[:5])}{', ...' if len(absent) > 5 else ''}); if they hold ARR, "
                                "the retention figures leave them out")
    if a.signals:   # the pack's back-test reads the wide signals only; the matrix calibration reads every signal
        bt = backtest(sig, sig_info, moves, cfg, as_of)
    else:
        bt = {"status": "not tested on your data: no signals file, so there is no score to test"}
    if usage_info is not None:
        inputs["usage"] = {k: v for k, v in usage_info.items() if k != "raw"}
        raw.append((usage_info["file"], usage_info["raw"]))
    oc = None
    if getattr(a, "opportunities", None):
        opps, info = load_opportunities(a.opportunities)
        inputs["opportunities"] = {k: v for k, v in info.items() if k != "raw"}
        raw.append((info["file"], info["raw"]))
        oc = opportunity_checks(rows, opps, as_of, profile)
    ub = usage_burn(rows, usage, as_of, cfg)
    if usage is None and any(usable(r["_c"]["fields"].get("commitment")) for r in rows if is_open(r)):
        ub["status"] = "not assessed: contracts carry a commitment but no usage file was given (--usage)"
    conf = conflicts(contracts)
    flagged = instruction_like(raw, docs)
    os.makedirs(a.out, exist_ok=True)
    write_csv(os.path.join(a.out, "renewal_calendar.csv"), rows, CALENDAR_COLS)
    write_csv(os.path.join(a.out, "at_risk.csv"), risk, AT_RISK_COLS)
    write_csv(os.path.join(a.out, "uplift.csv"), up["rows"], UPLIFT_COLS)
    write_csv(os.path.join(a.out, "retention.csv"), ret["rows"], RETENTION_COLS)
    if ub["rows"]:
        write_csv(os.path.join(a.out, "usage_burn.csv"), ub["rows"], USAGE_COLS)
    summary = build_summary(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, cfg)
    summary["usage"] = {"status": ub["status"],
                        **{k: ids([x for x in ub["rows"] if x["flag"] == f]) for k, f in (
                            ("used_up", "Commitment used up"), ("early_renewal", "Early renewal"),
                            ("slow_burn", "Slow burn"), ("on_pace", "On pace"), ("pay_as_you_go", "Pay as you go"))},
                        "burn_fast": cfg["burn_fast"], "burn_slow": cfg["burn_slow"],
                        "window_months": cfg["burn_window_months"]}
    if matrix is not None:
        legacy = matrix.pop("_legacy", False)
        with open(os.path.join(a.out, "health_matrix.json"), "w", encoding="utf-8") as fh:
            json.dump(matrix, fh, indent=1, default=str)
        with open(os.path.join(a.out, "health_matrix.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(matrix_md(matrix)) + "\n")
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
    if oc is not None:
        write_csv(os.path.join(a.out, "renewal_opportunities.csv"), oc["renewals"], RENEWAL_OPP_COLS)
        write_csv(os.path.join(a.out, "expansion_ownership.csv"), oc["expansion"], EXPANSION_COLS)
        summary["opportunities"] = opportunity_summary(oc)
    with open(os.path.join(a.out, "renewals_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, default=str)
    text = report(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, contracts, cfg, ub,
                  matrix if "health_matrix" in summary else None)
    extra = []
    if "health_matrix" in summary:
        extra += matrix_report(matrix)
    if oc is not None:
        extra += opportunity_md(oc)
    if extra:
        at = next((i for i, x in enumerate(text) if x.startswith("## Data notes")), len(text))
        text = text[:at] + extra + text[at:]
    keep = {x for r in rows for x in (r["account"], r["contract_id"], r["owner"]) if x}
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(line if line.startswith("#") else NAMES.text(line, keep) for line in text) + "\n")
    print(json.dumps({"ok": True, "out": a.out, "as_of": as_of.isoformat(), "contracts": len(rows),
                      "traps": len(tr["traps"]), "over_cap": summary["uplift"]["over_cap"],
                      "missed_notice_windows": len(summary["missed_notice_windows"]),
                      "at_risk": len(risk), "at_risk_action": len(summary["at_risk_action"]),
                      "conflicts": len(conf), "instruction_like": len(flagged)}))
    return 0


def ids(xs, key="contract_id"):
    return [x[key] for x in xs]


def weight_sum(cfg):
    t = sum(cfg["health_weights"].values())
    return int(t) if float(t).is_integer() else round(t, 2)


def build_summary(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, cfg):
    by_flag = defaultdict(list)
    for u in up["rows"]:
        by_flag[u["flag"]].append(u["contract_id"])
    buckets = Counter(r["bucket"] for r in rows if r["bucket"])
    q = [r for r in ret["rows"] if r["grain"] == "quarter" and r["status"].startswith("ok")]
    m = [r for r in ret["rows"] if r["grain"] == "month" and r["status"].startswith("ok")]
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
                   "weights": cfg["health_weights"], "weights_sum": weight_sum(cfg), "backtest": bt},
        "retention": {"currency": ret.get("currency"), "latest_month": m[-1] if m else None,
                      "latest_quarter": q[-1] if q else None, "notes": ret["notes"]},
        "conflicts": conf, "instruction_like": flagged,
    }


def share(v, total):
    return f"{round(100 * v / total, 1):g}%"


def plural(n, word, many=None):
    return f"{n} {word if n == 1 else (many or word + 's')}"


def report(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, contracts, cfg, ub=None,
           matrix=None):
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
    L += [f"Summary: {plural(sum(is_open(r) for r in rows), 'open contract')}" +
          (f", plus {unconfirmed} past {'its' if unconfirmed == 1 else 'their'} renewal date with no renewal recorded "
           "(confirm status)" if unconfirmed else "") + "; "
          f"{plural(len(missed), 'missed notice window')}" + (f" ({auto} auto-renewing)" if missed else "") +
          f"; {plural(len(due), 'notice')} due in the next {soon} days; "
          f"{plural(len(action), 'account')} needing action and {len(watch)} on the watch list; "
          f"{plural(over, 'renewal quote')} over its uplift cap.", ""]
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
            (bt.get("status") or "") + " (renewals_summary.json, health.backtest)."]
    if action:
        L.append(f"Needing action ({len(action)}): of the listed accounts, those that are red or yellow, lost a champion "
                 "or sponsor, or show two kinds of signal (a quiet champion plus a single signal scoring under "
                 f"{fmt_value(cfg['health_red'])}); soonest renewal first. Notice window, read as the vendor: while it "
                 "is open the customer can still give notice, so the save work is most urgent there; once it has "
                 "passed, an auto-renewing contract renews unless its own terms say otherwise.")
        L.append("")
        L += table(["Account", "Score", "Band", "Reasons", "Renewal", "Bucket", "Notice window", "Annual value"],
                   [[r["account"], r["health_score"] if r["health_score"] != "" else "-", r["band"], r["reasons"],
                     r["renewal_date"] or "-", r["bucket"] or "-", r["notice_window"],
                     money(r["annual_value"], r["currency"])]
                    for r in action])
    elif watch:
        L.append("No account needs action now.")
    elif not hl and not champ:
        L.append("Not assessed: no signals or contacts file.")
    else:
        L.append("No account is red or has a champion flag.")
    if watch:
        L += ["", f"Watch list: {plural(len(watch), 'more account')}, green or unscored, whose only signal is a "
                  f"champion or sponsor quiet for more than {cfg['champion_inactive_days']} days. They are under Watch "
                  "list below and in at_risk.csv (tier watch)."]
    open_keys = {norm_key(r["account"]) for r in rows if is_open(r) or r["status"].startswith("past renewal")}
    left_out = sorted(a for a in hl if norm_key(a) not in open_keys)
    if left_out:
        L += ["", f"{len(left_out)} scored account(s) have no open contract, so they are left out of this list: "
              f"{', '.join(left_out[:8])}{', ...' if len(left_out) > 8 else ''}."]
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
             (f" Renewed and ended contracts ({len(past)}) are under Past renewals below." if past else ""))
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
        L += table(["Bucket", "Currency", "Contracts", "Annual value", "Cap allows", "Planned (contracts)"],
                   [[s["bucket"], s["currency"] or "-", s["contracts"], money(s["annual_value"]),
                     money(s["allowed_uplift"]), f"{money(s['planned'])} ({s['planned_contracts']})"]
                    for s in up["at_stake"]])
        if missing:
            L += ["", f"{plural(missing, 'contract')} in the renewal calendar {'is' if missing == 1 else 'are'} not in "
                      "this table (no renewal date or no readable annual value)."]
    else:
        L.append("No open contract has both a renewal date and an annual value.")
    L.append("")
    # 6b. usage commitments
    if ub and (ub["rows"] or ub["status"].startswith("not assessed: contracts")):
        L += ["## Usage commitments", "",
              "Burn ratio = (consumed / committed) / (days elapsed / days in term); above 1 the commitment runs out "
              f"before the term ends. Early renewal: ratio {fmt_value(cfg['burn_fast'])} or more, or a run-out date "
              f"(at the last {cfg['burn_window_months']} months' pace) before the renewal; Slow burn: "
              f"{fmt_value(cfg['burn_slow'])} or less [pack default thresholds; formula from the commitment-burn-rate "
              "working definition]. Pay-as-you-go accounts have no commitment to burn.", ""]
        if ub["rows"]:
            L += table(["Flag", "Account", "Contract", "Renewal", "Commitment", "Used", "Term elapsed", "Burn ratio",
                        "Runs out", "What"],
                       [[u["flag"], u["account"], u["contract_id"], u["renewal_date"] or "-",
                         money(u["commitment"], u["currency"]) if isinstance(u["commitment"], (int, float)) else "-",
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
              "Green or unscored accounts whose only signal is a quiet champion or sponsor. Worth a check-in before the "
              "renewal; not urgent on this evidence.", ""]
        L += table(["Account", "Score", "Band", "Reasons", "Renewal", "Bucket", "Annual value"],
                   [[r["account"], r["health_score"] if r["health_score"] != "" else "-", r["band"], r["reasons"],
                     r["renewal_date"] or "-", r["bucket"] or "-", money(r["annual_value"], r["currency"])]
                    for r in watch])
        L.append("")
    # 8. retention
    L += ["## Retention", ""]
    ccy = ret.get("currency") or ""
    if not ret["rows"]:
        L.append("Not assessed: no arr_movements file." if not ret["notes"] else "Not assessed.")
    else:
        L.append("GRR = (starting - contraction - churn) / starting; NRR = (starting + expansion - contraction - "
                 "churn) / starting, counting only accounts that held ARR at the period start (accounts new in the period "
                 "are outside both). Dividing the period totals by the same start gives a bridge figure, which can "
                 "differ; it is in retention.csv as bridge_nrr_pct / bridge_grr_pct. Logo churn counts accounts that went to "
                 "zero; revenue churn is churned ARR / starting ARR. The 95% interval is for logo churn, a share of "
                 "accounts; GRR and NRR are ratios of money and have none.")
        if ccy:
            L += ["", f"Amounts in {ccy}."]
        L.append("")
        qs = [r for r in ret["rows"] if r["grain"] == "quarter"]
        L += table(["Quarter", "Starting", "NRR", "GRR", "Logo churn", "Revenue churn", "Status"],
                   [[r["period"], money(r["start"], ccy), pct(r["nrr_pct"]), pct(r["grr_pct"]),
                     f"{r['logos_churned']} of {r['logos_start']} ({pct(r['logo_churn_pct'])}, 95% CI "
                     f"{pct(r['logo_churn_low'])}-{pct(r['logo_churn_high'])})" if r["logos_start"] != "" else "-",
                     pct(r["revenue_churn_pct"]), r["status"]] for r in qs])
        coh = [r for r in ret["rows"] if r["grain"] == "cohort"]
        latest = {}
        for r in coh:
            latest[r["cohort"]] = r
        if latest:
            L += ["", "By start cohort (latest quarter each):", ""]
            L += table(["Cohort", "Quarter", "Starting", "NRR", "GRR", "Logos left", "Status"],
                       [[r["cohort"], r["period"] or "-", money(r["start"], ccy), pct(r["nrr_pct"]), pct(r["grr_pct"]),
                         f"{r['logos_churned']} of {r['logos_start']}" if r["logos_churned"] != "" else "-",
                         r["status"]] for r in latest.values()])
        L += ["", "Monthly figures and every cohort quarter are in retention.csv."]
    if ret["notes"]:
        L += [""] + [f"- {n}" for n in ret["notes"]]
    L.append("")
    # 9. past renewals
    if past:
        L += ["## Past renewals", "", "Renewed or ended contracts, for the record; nothing here needs a notice.", ""]
        L += table(["Renewal", "Account", "Contract", "Status", "Auto-renew", "Annual value"],
                   [[r["renewal_date"], r["account"], r["contract_id"], r["status"], r["auto_renew"],
                     money(r["annual_value"], r["currency"])] for r in past])
        L.append("")
    # data notes
    L += ["## Data notes", ""]
    blocks = []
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
    return "-" if v in ("", None) else f"{v}%"


if __name__ == "__main__":
    sys.exit(main())
