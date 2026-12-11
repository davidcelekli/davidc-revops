#!/usr/bin/env python3
"""Renewal calendar, notice deadlines, auto-renew traps, uplift caps, account risk and retention from contract files.

Read-only: reads CSV/XLSX exports and revops-doc-extract fields.json folders, writes one output folder. Never
network. Standard library only (openpyxl only if an .xlsx is given).

    python3 renewals.py --contracts contracts.csv [--doc-extract DIR] [--arr-movements arr_movements.csv]
        [--signals health_signals.csv] [--contacts contacts.csv] [--as-of YYYY-MM-DD] [--config config.json]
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


# ---------------------------------------------------------------- revops-doc-extract fields.json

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
            raise InputError(f"{os.path.basename(os.path.dirname(fp))}/fields.json: not a revops-doc-extract fields file")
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
            out.append({"where": d["doc"], "text": f"revops-doc-extract set aside {d['ignored_lines']} "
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
    ap.add_argument("--doc-extract", help="a revops-doc-extract output folder (or folder of folders) with fields.json")
    ap.add_argument("--arr-movements")
    ap.add_argument("--signals", help="usage and health signals per account, optionally dated")
    ap.add_argument("--contacts", help="champion and sponsor contacts with last activity and whether they left")
    ap.add_argument("--usage", help="metered usage per account (or contract) and month, for commitment burn")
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
    for p in (a.contracts, a.arr_movements, a.signals, a.contacts, getattr(a, "usage", None)):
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
    sig, sig_info = [], {}
    if a.signals:
        sig, sig_info = load_signals(a.signals)
        inputs["signals"] = {k: v for k, v in sig_info.items() if k != "raw"}
        raw.append((sig_info["file"], sig_info["raw"]))
    hl = health(sig, champ, as_of, cfg) if (sig or champ) else {}
    risk = at_risk(rows, hl, champ, cfg)
    moves = None
    ret = {"rows": [], "notes": [], "months": []}
    if a.arr_movements:
        moves, info = load_movements(a.arr_movements)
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
    if a.signals:
        bt = backtest(sig, sig_info, moves, cfg, as_of)
    else:
        bt = {"status": "not tested on your data: no signals file, so there is no score to test"}
    usage = None
    if getattr(a, "usage", None):
        usage, info = load_usage(a.usage)
        inputs["usage"] = {k: v for k, v in info.items() if k != "raw"}
        raw.append((info["file"], info["raw"]))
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
    with open(os.path.join(a.out, "renewals_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, default=str)
    text = report(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, contracts, cfg, ub)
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


def report(as_of, inputs, rows, tr, up, risk, champ, hl, bt, ret, conf, flagged, contracts, cfg, ub=None):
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
