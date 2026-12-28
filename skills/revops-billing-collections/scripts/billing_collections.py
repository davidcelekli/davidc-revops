#!/usr/bin/env python3
"""Invoice to cash: AR ageing, DSO, unchased overdue invoices, unbilled usage, commitment burn, billed vs scheduled,
days from closed won to first invoice, bookings vs billings vs revenue, and RPO inputs.

Read-only: reads CSV/XLSX exports, writes one output folder. Never network. Standard library only (openpyxl only if
an .xlsx is given). Not accounting advice: revenue and RPO are finance's numbers; this script lists their inputs.

    python3 billing_collections.py --invoices invoices.csv [--payments payments.csv] [--contracts contracts.csv]
        [--usage usage.csv] [--deals deals.csv] [--chases chases.csv] [--finance finance.csv]
        [--as-of YYYY-MM-DD] [--config config.json] [--prep] --out billing-report/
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
from collections import defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

# ---------------------------------------------------------------- config

DEFAULTS = {
    "fiscal_year_start_month": 1,       # quarters in bookings_billings_revenue.csv; 2 to 12 gives FY2027-Q1 labels
    "date_order": "auto",               # dmy, mdy or auto: whether 03/04/2026 is 3 April or 4 March. auto asks each file
    "ageing_buckets": [30, 60, 90],     # [pack default] days past due: Current, 1-30, 31-60, 61-90, 91+
    "over_days_share": 60,              # [vendor: Stripe; the wiki watches the share of receivables over 60 days]
    "dso_months": 12,                   # [pack default] month ends shown in dso.csv
    "dso_trailing_months": 3,           # [wiki, unsourced: monthly with a trailing three-month view]
    "dso_benchmark_median": 59,         # [vendor: Upflow 2024, SaaS median, countback method]
    "dso_benchmark_top_quartile": 38,   # [vendor: Upflow 2024, SaaS top quartile, countback method]
    "dso_min_invoices": 10,             # [pack default] fewer invoices in the trailing window is a "small sample"
    "default_terms_days": 30,           # [vendor: Common Paper, net 30 in 62% of agreements] when no due date or terms
    "standard_terms_days": 30,          # [company: PostHog prices terms beyond net 30] longer terms are listed
    "chase_after_days": 30,             # [wiki BIL-Q08: who owns an invoice 30 days overdue?] past due this long
    "chase_recency_days": 14,           # [pack default] ... with no chase in this many days is "Not chased"
    "owner_after_days": 60,             # [vendor: Stripe; the wiki: every invoice in the oldest bands has an owner]
    "usage_billing_lag_days": 15,       # [pack default] a usage month is due on an invoice this long after it ends
    "usage_in_arrears": True,           # [filing: Datadog bills overage monthly in arrears] an invoice with no service
                                        # period bills the month before its invoice date
    "first_invoice_days": 30,           # [pack default] days from billing start to first invoice before it is late
    "burn_fast": 1.2,                   # [pack default, as revops-renewals; the wiki: "well above 1"]
    "burn_slow": 0.8,                   # [pack default, as revops-renewals]
    "burn_window_months": 3,            # [filing: MongoDB annualises 90 days of usage for direct customers]
    "burn_runout_margin_days": 30,      # [pack default, as revops-renewals]
    "amount_tolerance_pct": 0.5,        # [pack default] percent of the expected amount treated as rounding
    "amount_tolerance_abs": 1.0,        # [pack default] currency units treated as rounding
    "reconcile_tolerance_pct": 2.0,     # [pack default] billings vs revenue + change in deferred revenue
    "timezone": "UTC",                  # [vendor: Stripe reports in UTC, charts in the account zone] timestamps
                                        # with an offset are read as dates in this zone
    "rpo_include_arrears": True,        # [filings differ: one filer leaves contracts billed in arrears out of RPO]
    "price_changes": [],                # [{"name": ..., "date": ..., "notice_date": ...}] price or meter changes to check
    "price_change_months": 2,           # [wiki: refunds and disputes in the following two months]
    "price_change_min_accounts": 30,    # [pack default] customers billed in each window, or it isn't judged
    "price_change_min_events": 5,       # [pack default] customers with a dispute, credit or refund after the change
    "bookings_basis": "as in the deals file",   # say whether deal amounts are total or annual value [practitioner: a16z]
}
STANDARD_NAMES = ("Current", "1-30", "31-60", "61-90", "91+", "Not chased", "No owner", "Failed payment", "Disputed",
                  "Unbilled usage", "Underbilled usage", "Billed above usage", "Billed", "Within commitment",
                  "Not yet due", "Commitment used up", "Early renewal", "Slow burn", "On pace", "Pay as you go",
                  "Schedule underbilled", "Schedule overbilled", "Billing not set up", "Short last period", "Matches",
                  "Possible double billing", "Won, not invoiced", "Late first invoice", "On time", "Starts later",
                  "Reconciliation gap", "Usage terms missing", "Long payment terms", "DSO above median")


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


def config(user=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    cfg.update(user or {})
    return cfg


def check_config(cfg):
    unknown = sorted(set(cfg) - set(DEFAULTS))
    if unknown:
        return f"unknown key(s): {', '.join(unknown)} (keys: {', '.join(sorted(DEFAULTS))}, columns, names)"
    if type(cfg["fiscal_year_start_month"]) is not int or not 1 <= cfg["fiscal_year_start_month"] <= 12:
        return "fiscal_year_start_month must be 1 to 12"
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        return "date_order must be dmy (03/04 is 3 April), mdy (4 March) or auto"
    b = cfg["ageing_buckets"]
    if not (isinstance(b, list) and b and all(isinstance(x, int) and not isinstance(x, bool) and x > 0 for x in b)
            and b == sorted(set(b))):
        return "ageing_buckets must be a rising list of whole days, such as [30, 60, 90]"
    for k in ("over_days_share", "dso_months", "dso_trailing_months", "dso_min_invoices", "default_terms_days",
              "standard_terms_days", "chase_after_days", "chase_recency_days", "owner_after_days",
              "usage_billing_lag_days", "first_invoice_days", "burn_window_months", "burn_runout_margin_days",
              "dso_benchmark_median", "dso_benchmark_top_quartile", "price_change_months", "price_change_min_accounts",
              "price_change_min_events"):
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], int) or cfg[k] < 0:
            return f"{k} must be a whole number of 0 or more"
    for k in ("dso_months", "dso_trailing_months", "burn_window_months", "price_change_months",
              "price_change_min_accounts", "price_change_min_events"):
        if cfg[k] < 1:
            return f"{k} must be 1 or more"
    for k in ("burn_fast", "burn_slow", "amount_tolerance_pct", "amount_tolerance_abs", "reconcile_tolerance_pct"):
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], (int, float)) or cfg[k] < 0:
            return f"{k} must be a number of 0 or more"
    if cfg["burn_slow"] > cfg["burn_fast"]:
        return "burn_slow must not exceed burn_fast"
    if not isinstance(cfg["usage_in_arrears"], bool):
        return "usage_in_arrears must be true or false"
    if not isinstance(cfg["rpo_include_arrears"], bool):
        return "rpo_include_arrears must be true or false"
    if not isinstance(cfg["price_changes"], list):
        return "price_changes must be a list"
    for x in cfg["price_changes"]:
        if not isinstance(x, dict) or not all(isinstance(v, str) for v in x.values()) \
                or set(x) - {"name", "date", "notice_date"} \
                or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", x.get("date", "")) or to_date(x["date"]) is None \
                or (x.get("notice_date") and to_date(x["notice_date"]) is None):
            return 'price_changes: each needs {"name": "...", "date": "YYYY-MM-DD"} and may have notice_date'
    if not isinstance(cfg["bookings_basis"], str):
        return "bookings_basis must be text"
    try:
        zone(cfg["timezone"])
    except InputError as e:
        return str(e)
    return None


def zone(name):
    """A tzinfo for 'UTC', '+02:00' / '-0530', or an IANA name such as 'America/New_York'."""
    if not isinstance(name, str) or not name.strip():
        raise InputError("timezone must be text such as UTC, +02:00 or Europe/Berlin")
    s = name.strip()
    if s.upper() in ("UTC", "Z", "GMT"):
        return dt.timezone.utc
    m = re.fullmatch(r"([+-])(\d{2}):?(\d{2})", s)
    if m:
        off = dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3)))
        return dt.timezone(-off if m.group(1) == "-" else off)
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(s)
    except Exception:
        raise InputError(f"timezone: '{s}' is not a zone this system knows (use UTC, +02:00 or an IANA name)")


# ---------------------------------------------------------------- reading

ALIASES = {
    "invoices": {
        "invoice_id": ["invoice_id", "invoice", "invoice_number", "invoice_no", "number", "id"],
        "account": ["account", "account_name", "customer", "customer_name", "company"],
        "contract_id": ["contract_id", "contract", "subscription_id", "agreement_id"],
        "deal_id": ["deal_id", "opportunity_id", "opp_id", "opportunity"],
        "invoice_date": ["invoice_date", "issue_date", "issued", "issued_at", "date", "created", "created_at"],
        "due_date": ["due_date", "due", "due_at", "payment_due"],
        "period_start": ["period_start", "service_start", "service_period_start", "from"],
        "period_end": ["period_end", "service_end", "service_period_end", "to"],
        "amount": ["amount", "total", "invoice_amount", "invoice_total", "amount_due_original"],
        "currency": ["currency", "ccy", "currency_code"],
        "status": ["status", "invoice_status", "state"],
        "type": ["type", "document_type", "doc_type", "invoice_type"],
        "charge_type": ["charge_type", "line_type", "charge", "charge_kind", "product_type"],
        "paid_date": ["paid_date", "paid_at", "payment_date", "date_paid", "paid_on"],
        "amount_paid": ["amount_paid", "paid_amount", "paid"],
        "payment_method": ["payment_method", "method", "collection_method", "pay_method"],
        "credits_invoice_id": ["credits_invoice_id", "original_invoice", "applies_to", "credit_for", "reverses"],
        "units": ["units", "quantity", "qty", "usage_units"],
        "unit_rate": ["unit_rate", "rate", "unit_price", "price_per_unit"],
        "owner": ["owner", "collector", "collections_owner", "ar_owner", "billing_owner"],
        "last_chase_date": ["last_chase_date", "last_chased", "last_reminder", "last_dunning_date", "last_contact"],
        "dispute": ["dispute", "disputed", "dispute_reason"],
        "notes": ["notes", "note", "memo", "comment", "comments"],
    },
    "payments": {
        "payment_id": ["payment_id", "id", "receipt_id", "transaction_id"],
        "invoice_id": ["invoice_id", "invoice", "invoice_number", "applied_to"],
        "payment_date": ["payment_date", "date", "paid_at", "received", "received_at", "paid_date"],
        "amount": ["amount", "payment_amount", "applied_amount", "paid"],
        "currency": ["currency", "ccy"],
        "payment_method": ["payment_method", "method", "type"],
    },
    "contracts": {
        "contract_id": ["contract_id", "contract", "id", "subscription_id"],
        "account": ["account", "account_name", "customer", "company"],
        "deal_id": ["deal_id", "opportunity_id", "opp_id"],
        "start_date": ["start_date", "start", "contract_start", "effective_date"],
        "end_date": ["end_date", "end", "contract_end", "expiry", "expiry_date"],
        "term_months": ["term_months", "term", "term_length"],
        "annual_value": ["annual_value", "acv", "arr", "annual_fee", "subscription_fee"],
        "commitment": ["commitment", "commit", "committed_amount", "usage_commitment", "prepaid_credits"],
        "commitment_period": ["commitment_period", "commit_period", "minimum_reset", "commitment_reset", "reset"],
        "unit_rate": ["unit_rate", "rate", "committed_rate", "contract_rate", "unit_price"],
        "overage_rate": ["overage_rate", "overage_price", "overage_unit_rate", "on_demand_rate"],
        "billing_frequency": ["billing_frequency", "billing", "frequency", "invoice_frequency", "billing_period"],
        "billing_timing": ["billing_timing", "timing", "advance_or_arrears", "billed"],
        "payment_terms": ["payment_terms", "terms", "net_terms"],
        "currency": ["currency", "ccy"],
        "cancellable": ["cancellable", "cancelable", "termination_for_convenience", "can_cancel"],
        "rollover": ["rollover", "rollover_rule", "unused_commitment", "carryover"],
        "pricing_model": ["pricing_model", "pricing", "model", "plan_type"],
        "status": ["status", "contract_status"],
    },
    "usage": {
        "usage_id": ["usage_id", "id", "record_id"],
        "contract_id": ["contract_id", "contract", "subscription_id"],
        "account": ["account", "account_name", "customer"],
        "month": ["month", "period", "usage_month", "date"],
        "quantity": ["quantity", "units", "consumed", "usage", "qty"],
        "metric": ["metric", "meter", "unit", "product"],
    },
    "deals": {
        "deal_id": ["deal_id", "opportunity_id", "opp_id", "id"],
        "account": ["account", "account_name", "customer", "company"],
        "contract_id": ["contract_id", "contract"],
        "close_date": ["close_date", "closed_date", "closed_won_date", "won_date", "closed_at", "closedate"],
        "start_date": ["start_date", "contract_start", "service_start", "start"],
        "amount": ["amount", "booking", "bookings", "deal_value", "tcv", "acv", "value"],
        "currency": ["currency", "ccy"],
        "status": ["status", "stage", "deal_stage", "dealstage"],
        "type": ["type", "deal_type", "opportunity_type", "booking_type", "dealtype"],
    },
    "chases": {
        "invoice_id": ["invoice_id", "invoice", "invoice_number"],
        "date": ["date", "chased_at", "activity_date", "sent_at", "reminder_date"],
        "action": ["action", "activity", "type", "channel", "dunning_step"],
        "owner": ["owner", "collector", "by", "user"],
    },
    "finance": {
        "month": ["month", "period", "date"],
        "revenue": ["revenue", "recognised_revenue", "recognized_revenue", "revenue_recognised"],
        "deferred_revenue": ["deferred_revenue", "deferred_revenue_end", "deferred", "contract_liabilities"],
        "deferred_revenue_12m": ["deferred_revenue_12m", "deferred_revenue_next_12_months", "deferred_revenue_current",
                                 "current_deferred_revenue"],
        "unbilled_receivables": ["unbilled_receivables", "unbilled", "contract_assets"],
        "currency": ["currency", "ccy"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
FIELDS = sorted({f for a in ALIASES.values() for f in a})
LABELS = {}
NAMES = rl.Names({})
TZ = dt.timezone.utc


def norm_header(h):
    return rl.norm_header(h)


def norm_key(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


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
STAMP = re.compile(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)\s*(Z|[+-]\d{2}:?\d{2})?$", re.I)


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


def to_date(v, day_first=False, tz=None):
    """A date from ISO, YYYY-MM, US, day-first or text forms. A timestamp with an offset is moved to tz (the run's
    zone) first, so 2026-03-31T23:30-05:00 is 2026-04-01 in UTC. A timestamp without an offset keeps its date."""
    s = str(v or "").strip()
    if not s:
        return None
    m = STAMP.match(s)
    if m:
        if m.group(3):
            off = m.group(3).upper()
            off = "+00:00" if off == "Z" else (off if ":" in off else off[:3] + ":" + off[3:])
            try:
                stamp = dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}{off}")
            except ValueError:
                return None
            return stamp.astimezone(tz or TZ).date()
        s = m.group(1)
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        try:
            return dt.date.fromisoformat(s)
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


def currency_of(row_ccy, *amount_cells):
    """(currency, problem): the currency column, else a code or sign written in an amount, else ''. A cell that
    names a different currency from the column is a problem, never silently converted."""
    col = (row_ccy or "").strip().upper()
    cells = {c for c in (money_currency(a) for a in amount_cells) if c}
    if col and cells and cells != {col}:
        return col, f"currency column says {col}, amount says {', '.join(sorted(cells))}"
    if col:
        return col, None
    if len(cells) > 1:
        return "", f"amounts name {', '.join(sorted(cells))}"
    return (cells.pop() if cells else ""), None


def add_months(d, n):
    """d moved n months, the day clamped to the month's length (Jan 31 + 1 month = Feb 28 or 29)."""
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(d.day, cal_mod.monthrange(y, m)[1]))


def month_start(d):
    return dt.date(d.year, d.month, 1)


def month_last(d):
    return dt.date(d.year, d.month, cal_mod.monthrange(d.year, d.month)[1])


def month_label(d):
    return f"{d.year}-{d.month:02d}"


def quarter_label(d, fs=1):
    """2026-Q1 for calendar quarters; FY2027-Q1 when the fiscal year starts in another month (named by the year it ends in)."""
    if fs == 1:
        return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
    return f"FY{d.year + (d.month >= fs)}-Q{(d.month - fs) % 12 // 3 + 1}"


def months_between(a, b):
    """Month starts from a's month to b's month, inclusive."""
    out, m = [], month_start(a)
    while m <= month_start(b):
        out.append(m)
        m = add_months(m, 1)
    return out


TERMS = re.compile(r"^\s*(?:net\s*)?(\d{1,3})\s*(?:days?|d)?\s*(?:net)?\s*$", re.I)


def terms_days(text):
    """Net days from 'net 30', 'Net45', '30 days', '60'; 'due on receipt' is 0; anything else None."""
    s = norm_key(text)
    if not s:
        return None
    if s in ("due on receipt", "on receipt", "receipt", "immediate", "upon receipt", "prepaid", "card"):
        return 0
    m = TERMS.match(s)
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------- normalised words

STATUS_WORDS = {
    "paid": {"paid", "settled", "collected", "closed", "paid in full", "succeeded"},
    "open": {"open", "unpaid", "outstanding", "sent", "issued", "due", "overdue", "past due", "partially paid",
             "partial", "awaiting payment", "posted", "finalized", "finalised", "pending"},
    "void": {"void", "voided", "cancelled", "canceled", "deleted", "draft", "reversed"},
    "failed": {"failed", "payment failed", "declined", "card declined", "retrying", "past due card"},
    "disputed": {"disputed", "in dispute", "dispute", "chargeback"},
    "written_off": {"written off", "write off", "writeoff", "uncollectible", "bad debt"},
    "applied": {"applied", "credited", "refunded", "issued credit"},   # credit-note states; an invoice in one is
}                                                                      # read from its payments and credits
CHARGE_WORDS = {
    "usage": {"usage", "overage", "metered", "consumption", "pay as you go", "payg", "arrears", "on demand",
              "true up", "trueup", "usage overage"},
    "recurring": {"recurring", "subscription", "seat", "seats", "license", "licence", "platform", "platform fee",
                  "commit", "commitment", "prepaid", "prepaid credits", "capacity", "minimum", "plan", "saas",
                  "support"},
    "one_time": {"one time", "onetime", "one off", "setup", "set up", "implementation", "services",
                 "professional services", "onboarding", "training", "hardware", "setup fee", "migration", "consulting",
                 "consultancy", "integration fee", "travel", "expense", "expenses", "reimbursement", "tax", "sales tax", "vat",
                 "gst", "late fee", "late payment", "interest", "shipping", "freight"},
}
METHOD_WORDS = {
    "card": {"card", "credit card", "debit card", "visa", "mastercard", "amex", "stripe card", "cc"},
    "direct_debit": {"direct debit", "dd", "sepa", "sepa debit", "bacs", "ach debit", "auto debit"},
    "transfer": {"bank transfer", "wire", "transfer", "ach", "ach credit", "check", "cheque", "invoice", "bacs credit"},
    "marketplace": {"marketplace", "aws marketplace", "azure marketplace", "gcp marketplace",
                    "google cloud marketplace"},
}
WON = {"won", "closed won", "closedwon", "closed", "signed", "booked", "won closed"}
# newbusiness and existingbusiness are HubSpot's stored values for "New Business" and "Existing Business"
DEAL_TYPES = {"new": {"new", "new business", "newbusiness", "new logo", "new customer"},
              "expansion": {"expansion", "upsell", "add on", "addon", "cross sell", "upgrade", "existing business",
                            "existingbusiness"},
              "renewal": {"renewal", "renew", "renewal upsell"}}
USAGE_MODELS = {"usage", "usage based", "consumption", "pay as you go", "payg", "hybrid", "commit", "commitment",
                "credits", "drawdown", "capacity", "metered"}
CONTRACT_ENDED = {"cancelled", "canceled", "terminated", "churned", "ended", "expired", "lost"}
YES = {"yes", "y", "true", "1", "cancellable", "cancelable", "for convenience"}
NO = {"no", "n", "false", "0", "non cancellable", "non cancelable", "noncancellable", "not cancellable"}


def word_class(text, table):
    k = norm_key(text)
    for cls, words in table.items():
        if k in words:
            return cls
    return None


COMMITTED = {"commit", "commitment", "minimum", "prepaid", "prepaid credits", "capacity"}


def charge_class(text):
    """recurring, usage or one_time; also from a word inside the text ("Annual subscription"). None when nothing is
    known or the words disagree ("Subscription and onboarding")."""
    exact = word_class(text, CHARGE_WORDS)
    k = re.sub(r"\b(incl|including|excl|excluding|inc|ex|plus|before|net of) (of )?(sales )?(tax|vat|gst)\b", "", norm_key(text)).strip()
    if exact or not k:
        return exact
    if re.search(r"\b(non|not|no) ?recurring\b", k):
        return "one_time"
    hit = {cls: {w for w in words if re.search(rf"\b{re.escape(w)}s?\b", k)} for cls, words in CHARGE_WORDS.items()}
    hit = {cls: words for cls, words in hit.items() if words}
    if set(hit) == {"usage", "recurring"}:   # "platform usage" is usage; "usage commitment" could be either
        return None if hit["recurring"] & COMMITTED and "overage" not in hit["usage"] else "usage"
    return next(iter(hit)) if len(hit) == 1 else None


WON_WORDS = re.compile(r"\b(won|closedwon|signed|booked|contracted)\b")
NOT_WON = re.compile(r"\b(lost|lose|closedlost|declined|rejected|cancell?ed|withdrawn|dead|abandoned|disqualified|unqualified|"
                     r"duplicate)\b|\b(not|never|non|no|un|didn t|did not)( yet| be| been)? ?(win|won|closedwon|sign|signed|"
                     r"book|booked|contracted|closed)\b|\bwon t\b")
AFTER_WON = re.compile(r"(\b(?:won|closedwon|signed|booked|contracted)\b.*?) (?:awaiting|pending) (?!.*\b(?:sign\w*|approval|"
                       r"decision|contract|confirmation|legal|review)\b)\w.*")   # "Closed Won - awaiting PO" is won
WON_SOON = re.compile(r"\b(to be|awaiting|pending|expected|nearly|almost)\b")


def won_state(text):
    """True (won), False (says it is lost or not won) or None (an open stage, a code, or a word not known)."""
    k = norm_key(text)
    if NOT_WON.search(k):
        return False
    k = AFTER_WON.sub(r"\1", k)
    return True if k in WON or (WON_WORDS.search(k) and not WON_SOON.search(k)) else None


FREQ = {"monthly": 1, "month": 1, "quarterly": 3, "quarter": 3, "semi annual": 6, "semiannual": 6,
        "half yearly": 6, "annual": 12, "annually": 12, "yearly": 12, "year": 12, "upfront": 0, "up front": 0,
        "prepaid": 0, "in full": 0}


def freq_months(text):
    """Months per billing period: 1, 3, 6 or 12; 0 means the whole term at the start; None unreadable."""
    k = norm_key(text)
    return FREQ.get(k)


def period_kind(text):
    k = norm_key(text)
    if k in ("term", "contract", "whole term", "full term", "total", ""):
        return "term" if k else ""
    if k in ("annual", "annually", "yearly", "year", "per year", "12 months"):
        return "annual"
    if k in ("monthly", "month", "per month"):
        return "monthly"
    return None


# ---------------------------------------------------------------- loading

def info_of(path, cols, unmatched, rows, notes):
    return {"file": os.path.basename(path), "rows": len(rows), "columns": sorted(cols),
            "not_matched": unmatched, "notes": notes}


def load_contracts(path):
    rows, cols, unmatched = read_table(path, "contracts")
    if "contract_id" not in cols:
        raise InputError(f"{os.path.basename(path)}: no contract_id column (or map one in the config's columns)")
    out, notes, seen = {}, [], set()
    dfirst = file_order([r.get(k, "") for r in rows for k in ("start_date", "end_date")], "", notes)
    for r in rows:
        cid = r.get("contract_id", "").strip()
        if not cid:
            notes.append(f"row {r['_row']}: no contract_id, left out")
            continue
        if cid in seen:
            notes.append(f"row {r['_row']}: contract {cid} appears twice; the first row is used")
            continue
        seen.add(cid)
        start, end = to_date(r.get("start_date"), dfirst), to_date(r.get("end_date"), dfirst)
        term = to_num(r.get("term_months"))
        end_src = "file"
        if end is None and start and term and 0 < term <= 1200:
            end = add_months(start, int(term)) - dt.timedelta(days=1)
            end_src = "computed: start + term"
        ccy, problem = currency_of(r.get("currency"), r.get("annual_value"), r.get("commitment"))
        if problem:
            notes.append(f"contract {cid}: {problem}; its amounts are not used")
        # Exports often populate a zero minimum for a pay-as-you-go contract.
        commitment = None if problem else to_num(r.get("commitment"))
        if commitment == 0:
            commitment = None
        c = {"contract_id": cid, "account": r.get("account", "").strip(), "deal_id": r.get("deal_id", "").strip(),
             "start": start, "end": end, "end_src": end_src, "term_months": term,
             "annual_value": None if problem else to_num(r.get("annual_value")),
             "commitment": commitment,
             "commitment_period_raw": r.get("commitment_period", ""),
             "commitment_period": period_kind(r.get("commitment_period", "")),
             "unit_rate": to_num(r.get("unit_rate")), "overage_rate": to_num(r.get("overage_rate")),
             "freq_raw": r.get("billing_frequency", ""), "freq": freq_months(r.get("billing_frequency", "")),
             "timing": "arrears" if "arrear" in norm_key(r.get("billing_timing")) else "advance",
             "timing_given": bool(r.get("billing_timing", "").strip()),
             "terms_raw": r.get("payment_terms", ""), "terms": terms_days(r.get("payment_terms", "")),
             "currency": ccy, "cancellable_raw": r.get("cancellable", ""),
             "cancellable": True if norm_key(r.get("cancellable")) in YES else
             False if norm_key(r.get("cancellable")) in NO else None,
             "rollover": r.get("rollover", "").strip(), "model": norm_key(r.get("pricing_model", "")),
             "status": norm_key(r.get("status", "")), "row": r["_row"], "has": cols}
        if r.get("commitment_period", "").strip() and c["commitment_period"] is None:
            notes.append(f"contract {cid}: commitment period '{r['commitment_period']}' is not term, annual or "
                         "monthly; its commitment is not assessed")
        if r.get("billing_frequency", "").strip() and c["freq"] is None:
            notes.append(f"contract {cid}: billing frequency '{r['billing_frequency']}' unreadable; no schedule")
        for k in ("annual_value", "commitment", "unit_rate", "overage_rate"):
            if r.get(k, "").strip() and to_num(r.get(k)) is None and not problem:
                notes.append(f"contract {cid}: {k} '{r[k]}' unreadable")
        if r.get("start_date", "").strip() and start is None:
            notes.append(f"contract {cid}: start date '{r['start_date']}' unreadable")
        out[cid] = c
    return out, rows, info_of(path, cols, unmatched, rows, notes)


def is_usage_contract(c):
    return (c["commitment"] is not None or c["overage_rate"] is not None or c["model"] in USAGE_MODELS
            or (c["unit_rate"] is not None and c["annual_value"] is None))


def mark_fees(invoices, contracts, cfg):
    """`untyped_fee`: an invoice with a blank charge type on a fixed-fee contract is that fee when the contract has no invoice
    typed recurring, or when its amount is a period's fee. One typed with a word not known is never guessed to be."""
    typed = {i["contract_id"] for i in invoices if i["charge"] == "recurring"}
    for i in invoices:
        c = contracts.get(i["contract_id"])
        i["untyped_fee"] = False
        if i["charge"] is not None or not c or is_usage_contract(c) or (i["charge_raw"] or "").strip():
            continue
        fees = [p[2] for p in contracted_periods(c)[0]]
        i["untyped_fee"] = i["contract_id"] not in typed or (
            i["amount"] is not None and any(abs(abs(i["amount"]) - f) <= tol(f, cfg) for f in fees))


def load_invoices(path, contracts, cfg):
    rows, cols, unmatched = read_table(path, "invoices")
    name = os.path.basename(path)
    for need in ("invoice_id", "invoice_date", "amount"):
        if need not in cols:
            raise InputError(f"{name}: no {need} column (or map one in the config's columns)")
    notes, out, by_id = [], [], {}
    dfirst = file_order([r.get(k, "") for r in rows for k in ("invoice_date", "due_date", "paid_date", "period_start",
                                                              "period_end", "last_chase_date")], "", notes)
    counts = defaultdict(int)
    for r in rows:
        iid = r.get("invoice_id", "").strip()
        if not iid:
            notes.append(f"row {r['_row']}: no invoice id, left out")
            continue
        key = tuple(sorted((k, v) for k, v in r.items() if not k.startswith("_")))
        if iid in by_id:
            if by_id[iid]["_key"] == key:
                counts["exact_duplicates"] += 1
                continue
            by_id[iid]["conflict"] = True
            notes.append(f"invoice {iid}: two rows with different values (rows {by_id[iid]['row']} and {r['_row']}); "
                         "left out of every total until one is corrected")
            continue
        issued = to_date(r.get("invoice_date"), dfirst)
        amt = to_num(r.get("amount"))
        c = contracts.get(r.get("contract_id", "").strip())
        ccy, problem = currency_of(r.get("currency") or (c["currency"] if c and not r.get("currency") else ""),
                                   r.get("amount"), r.get("amount_paid"))
        inv = {"invoice_id": iid, "row": r["_row"], "_key": key, "conflict": False,
               "account": r.get("account", "").strip() or (c["account"] if c else ""),
               "contract_id": r.get("contract_id", "").strip(), "deal_id": r.get("deal_id", "").strip(),
               "issued": issued, "amount": amt, "currency": ccy,
               "status_raw": r.get("status", ""), "status": word_class(r.get("status"), STATUS_WORDS),
               "charge_raw": r.get("charge_type", ""), "charge": charge_class(r.get("charge_type")),
               "method_raw": r.get("payment_method", ""),
               "method": word_class(r.get("payment_method"), METHOD_WORDS),
               "period_start": to_date(r.get("period_start"), dfirst),
               "period_end": to_date(r.get("period_end"), dfirst),
               "paid_date": to_date(r.get("paid_date"), dfirst), "amount_paid": to_num(r.get("amount_paid")),
               "credits": r.get("credits_invoice_id", "").strip(), "units": to_num(r.get("units")),
               "unit_rate": to_num(r.get("unit_rate")), "owner": r.get("owner", "").strip(),
               "last_chase": to_date(r.get("last_chase_date"), dfirst),
               "dispute": r.get("dispute", "").strip(), "skip": None}
        if issued is None:
            inv["skip"] = f"invoice date '{r.get('invoice_date', '')}' unreadable"
        elif amt is None:
            inv["skip"] = f"amount '{r.get('amount', '')}' unreadable"
        elif problem:
            inv["skip"] = problem
        doc = norm_key(r.get("type"))
        inv["doc"] = "credit_note" if ("credit" in doc or (amt is not None and amt < 0)) else "invoice"
        if inv["doc"] == "credit_note" and amt is not None:
            inv["amount"] = -abs(amt)
        due = to_date(r.get("due_date"), dfirst)
        inv["due_src"] = "file"
        if due is None and issued is not None:
            t = c["terms"] if c and c["terms"] is not None else cfg["default_terms_days"]
            due = issued + dt.timedelta(days=t)
            inv["due_src"] = "computed: contract terms" if c and c["terms"] is not None else \
                f"computed: net {cfg['default_terms_days']} default"
            counts["due_computed"] += 1
        inv["due"] = due
        if inv["status"] is None and r.get("status", "").strip():
            counts["status_unknown"] += 1
        if inv["dispute"] and norm_key(inv["dispute"]) in NO:
            inv["dispute"] = ""
        by_id[iid] = inv
        out.append(inv)
    mark_fees(out, contracts, cfg)
    untyped = [i for i in out if i["charge"] is None and i["doc"] == "invoice"]
    counts["charge_unknown"], counts["charge_fee"] = len(untyped), sum(i["untyped_fee"] for i in untyped)
    for inv in out:
        if inv["skip"]:
            notes.append(f"invoice {inv['invoice_id']} (row {inv['row']}): {inv['skip']}; left out")
    if counts["exact_duplicates"]:
        notes.append(f"{counts['exact_duplicates']} exact duplicate invoice row(s) counted once")
    if counts["due_computed"]:
        notes.append(f"{counts['due_computed']} invoice(s) have no due date: computed from the contract's terms or "
                     f"net {cfg['default_terms_days']} (say which in the due_date_source column)")
    if counts["status_unknown"]:
        vals = sorted({i["status_raw"] for i in out if i["status"] is None and i["status_raw"]})
        notes.append(f"{counts['status_unknown']} invoice(s) with a status this skill doesn't know "
                     f"({', '.join(vals[:6])}): read from payments and dates only")
    if counts["charge_unknown"]:
        vals = sorted({i["charge_raw"] for i in out if i["charge"] is None and i["doc"] == "invoice" and i["charge_raw"]})
        notes.append(f"{counts['charge_unknown']} invoice(s) with no recognised charge type"
                     + (f" ({', '.join(vals[:6])})" if vals else "") + ": left out of the usage checks"
                     + (f"; {counts['charge_fee']} with a blank type are on a fixed-fee contract and count as its fee in the "
                        "schedule and RPO checks, any other is left out of those too" if counts["charge_fee"] else
                        " and of the schedule and RPO checks")
                     + " (set charge_type to recurring, usage or one_time)")
    good = [i for i in out if not i["skip"] and not i["conflict"]]
    return good, rows, info_of(path, cols, unmatched, rows, notes), {
        "exact_duplicates": counts["exact_duplicates"],
        "conflicting_ids": sorted(i["invoice_id"] for i in out if i["conflict"])}


def load_payments(path, cfg):
    rows, cols, unmatched = read_table(path, "payments")
    if not {"invoice_id", "payment_date", "amount"} <= cols:
        raise InputError(f"{os.path.basename(path)}: needs invoice_id, payment_date and amount columns")
    out, notes, seen = defaultdict(list), [], {}
    dfirst = file_order([r.get("payment_date", "") for r in rows], "", notes)
    dup, differ = 0, []
    for r in rows:
        pid = r.get("payment_id", "").strip()
        d, a = to_date(r.get("payment_date"), dfirst), to_num(r.get("amount"))
        if pid:   # one payment can settle several invoices: a row repeats only when it names the same invoice again
            key = (pid, r.get("invoice_id", "").strip())
            if key in seen:
                dup += 1
                if seen[key] != (d, a):
                    differ.append(f"{pid} on {key[1]}")
                continue
            seen[key] = (d, a)
        if d is None or a is None or not r.get("invoice_id", "").strip():
            notes.append(f"row {r['_row']}: unreadable date, amount or invoice id; left out")
            continue
        ccy, problem = currency_of(r.get("currency"), r.get("amount"))
        out[r["invoice_id"].strip()].append({"date": d, "amount": a, "currency": ccy, "row": r["_row"],
                                             "method": word_class(r.get("payment_method"), METHOD_WORDS)})
    if dup:
        notes.append(f"{dup} payment row(s) repeat a payment_id for the same invoice: counted once")
    if differ:
        notes.append(f"{len(differ)} of them differ in date or amount, and the first row is used: check "
                     f"{', '.join(differ[:5])}")
    return out, rows, info_of(path, cols, unmatched, rows, notes)


def load_usage(path):
    rows, cols, unmatched = read_table(path, "usage")
    if "month" not in cols or "quantity" not in cols or not ({"contract_id", "account"} & cols):
        raise InputError(f"{os.path.basename(path)}: needs month, quantity and contract_id (or account) columns")
    out, notes, seen, metrics = defaultdict(float), [], set(), defaultdict(set)
    dfirst = file_order([r.get("month", "") for r in rows], "", notes)
    dup = 0
    for r in rows:
        uid = r.get("usage_id", "").strip()
        if uid:
            if uid in seen:
                dup += 1
                continue
            seen.add(uid)
        m, q = to_date(r.get("month"), dfirst), to_num(r.get("quantity"))
        if m is None or q is None:
            notes.append(f"row {r['_row']}: unreadable month or quantity; left out")
            continue
        key = ("contract", r["contract_id"].strip()) if r.get("contract_id", "").strip() else \
            ("account", norm_key(r.get("account")))
        out[(key, month_start(m))] += q
        metrics[key].add(norm_key(r.get("metric", "")))
    if dup:
        notes.append(f"{dup} usage row(s) repeat a usage_id: counted once")
    return {"by": dict(out), "metrics": {k: v for k, v in metrics.items()}}, rows, \
        info_of(path, cols, unmatched, rows, notes)


def load_deals(path):
    rows, cols, unmatched = read_table(path, "deals")
    if "close_date" not in cols or not ({"deal_id", "account"} & cols):
        raise InputError(f"{os.path.basename(path)}: needs close_date and deal_id (or account) columns")
    out, notes, seen = [], [], set()
    dfirst = file_order([r.get(k, "") for r in rows for k in ("close_date", "start_date")], "", notes)
    other = defaultdict(int)
    for r in rows:
        if "status" in cols and not won_state(r.get("status")):
            if won_state(r.get("status")) is None:
                other[r.get("status", "").strip() or "blank"] += 1
            continue
        did = r.get("deal_id", "").strip() or f"row {r['_row']}"
        if did in seen:
            notes.append(f"deal {did} appears twice; the first row is used")
            continue
        seen.add(did)
        close = to_date(r.get("close_date"), dfirst)
        if close is None:
            notes.append(f"deal {did}: close date '{r.get('close_date', '')}' unreadable; left out")
            continue
        ccy, problem = currency_of(r.get("currency"), r.get("amount"))
        out.append({"deal_id": did, "account": r.get("account", "").strip(),
                    "contract_id": r.get("contract_id", "").strip(), "close": close,
                    "start": to_date(r.get("start_date"), dfirst), "amount": None if problem else to_num(r.get("amount")),
                    "currency": ccy, "type": word_class(r.get("type"), DEAL_TYPES) or "other", "row": r["_row"]})
        if problem:
            notes.append(f"deal {did}: {problem}; its amount is not used")
    if other:
        n = sum(other.values())
        shown = sorted(other.items(), key=lambda x: (-x[1], x[0]))
        notes.append(f"{n} deal(s) not counted as won: stages " + ", ".join(f"{k} ({v})" for k, v in shown[:8])
                     + (f" and {len(shown) - 8} more" if len(shown) > 8 else "")
                     + " (if one of them means won, write Closed Won in the export; HubSpot's numeric stages are "
                       "pipeline codes)")
    return out, rows, info_of(path, cols, unmatched, rows, notes)


def no_won_deals(inputs):
    d = inputs.get("deals")
    return "no deals file (--deals)" if not d else f"no won deal in {d['file']} ({d['rows']} row(s))"


def load_chases(path):
    rows, cols, unmatched = read_table(path, "chases")
    if not {"invoice_id", "date"} <= cols:
        raise InputError(f"{os.path.basename(path)}: needs invoice_id and date columns")
    out, notes = defaultdict(list), []
    dfirst = file_order([r.get("date", "") for r in rows], "", notes)
    for r in rows:
        d = to_date(r.get("date"), dfirst)
        if d is None or not r.get("invoice_id", "").strip():
            notes.append(f"row {r['_row']}: unreadable date or invoice id; left out")
            continue
        out[r["invoice_id"].strip()].append({"date": d, "action": r.get("action", ""), "owner": r.get("owner", "")})
    return out, rows, info_of(path, cols, unmatched, rows, notes)


def load_finance(path):
    rows, cols, unmatched = read_table(path, "finance")
    if "month" not in cols:
        raise InputError(f"{os.path.basename(path)}: needs a month column")
    out, notes = {}, []
    dfirst = file_order([r.get("month", "") for r in rows], "", notes)
    for r in rows:
        m = to_date(r.get("month"), dfirst)
        if m is None:
            notes.append(f"row {r['_row']}: month '{r.get('month', '')}' unreadable; left out")
            continue
        ccy, problem = currency_of(r.get("currency"), r.get("revenue"), r.get("deferred_revenue"))
        if problem:
            notes.append(f"row {r['_row']}: {problem}; left out")
            continue
        out[(month_start(m), ccy)] = {k: to_num(r.get(k)) for k in (
            "revenue", "deferred_revenue", "deferred_revenue_12m", "unbilled_receivables")}
    return out, rows, info_of(path, cols, unmatched, rows, notes)


# ---------------------------------------------------------------- balances

class Ledger:
    """Open balances at any date: invoice amount, less payments and credit notes dated on or before it."""

    def __init__(self, invoices, payments, as_of):
        self.as_of = as_of
        self.invoices = [i for i in invoices if i["doc"] == "invoice"]
        self.by_id = {i["invoice_id"]: i for i in self.invoices}
        self.credits = defaultdict(list)
        self.unapplied = []
        for c in (i for i in invoices if i["doc"] == "credit_note"):
            (self.credits[c["credits"]] if c["credits"] in self.by_id else self.unapplied).append(c)
        self.pay = payments or {}
        self.notes = []
        self.unknown_paid = sorted(i["invoice_id"] for i in self.invoices if i["status"] == "paid"
                                   and not i["paid_date"] and not self.pay.get(i["invoice_id"]))
        for iid, ps in sorted(self.pay.items()):
            inv = self.by_id.get(iid)
            if inv is None:
                self.notes.append(f"payments for {iid}: no such invoice; left out")
            elif any(p["currency"] and inv["currency"] and p["currency"] != inv["currency"] for p in ps):
                self.notes.append(f"payments for {iid}: a payment in another currency than the invoice "
                                  f"({inv['currency']}); that payment is left out")

    def paid_by(self, inv, d):
        """Amount paid on or before d; None when the invoice is marked paid with no date and d is before as_of."""
        ps = self.pay.get(inv["invoice_id"])
        if ps:
            return sum(p["amount"] for p in ps if p["date"] <= d
                       and not (p["currency"] and inv["currency"] and p["currency"] != inv["currency"]))
        if inv["paid_date"]:
            if inv["paid_date"] <= d:
                return inv["amount_paid"] if inv["amount_paid"] is not None else inv["amount"]
            return 0.0
        if inv["status"] == "paid":
            return inv["amount"] if d >= self.as_of else None
        # a partial payment with no date: counted at as_of, not before (its date is unknown)
        return (inv["amount_paid"] or 0.0) if d >= self.as_of else 0.0

    def credited(self, inv, d):
        return sum(-c["amount"] for c in self.credits.get(inv["invoice_id"], []) if c["issued"] <= d)

    def balance(self, inv, d):
        """Open balance at the end of day d; None if not yet issued or unknowable."""
        if inv["issued"] > d:
            return None
        if inv["status"] == "void":
            return 0.0
        if inv["status"] == "written_off" and d >= self.as_of:
            return 0.0
        paid = self.paid_by(inv, d)
        if paid is None:
            return None
        return max(0.0, inv["amount"] - paid - self.credited(inv, d))

    def settled_on(self, inv):
        """The date the invoice was fully paid (the last payment that brought it to zero), or None."""
        ps = sorted(self.pay.get(inv["invoice_id"], []), key=lambda p: p["date"])
        if ps:
            run = self.credited(inv, self.as_of)
            for p in ps:
                run += p["amount"]
                if run >= inv["amount"] - 0.005:
                    return p["date"]
            return None
        return inv["paid_date"]

    def method(self, inv):
        if inv["method"]:
            return inv["method"]
        ms = {p["method"] for p in self.pay.get(inv["invoice_id"], []) if p["method"]}
        return ms.pop() if len(ms) == 1 else None

    def card_at_purchase(self, inv):
        """Paid by card on the day it was issued: left out of DSO, as the wiki says."""
        return self.method(inv) == "card" and self.settled_on(inv) == inv["issued"]


def bucket_names(cfg):
    edges = cfg["ageing_buckets"]
    names, lo = ["Current"], 1
    for e in edges:
        names.append(f"{lo}-{e}")
        lo = e + 1
    names.append(f"{edges[-1] + 1}+")
    return names


def bucket_of(dpd, cfg):
    if dpd <= 0:
        return "Current"
    lo = 1
    for e in cfg["ageing_buckets"]:
        if dpd <= e:
            return f"{lo}-{e}"
        lo = e + 1
    return f"{cfg['ageing_buckets'][-1] + 1}+"


def ageing(ledger, chases, as_of, cfg, can_chase=True, can_own=True):
    """Open invoices by days past due. Not chased and No owner are judged only when a chase log (or a
    last_chase_date column) and an owner column exist: a missing column is not a missing chase."""
    rows = []
    for inv in ledger.invoices:
        bal = ledger.balance(inv, as_of)
        if not bal or bal <= 0.005 or inv["status"] == "void":
            continue
        dpd = (as_of - inv["due"]).days
        chased = [c["date"] for c in chases.get(inv["invoice_id"], []) if c["date"] <= as_of]
        if inv["last_chase"] and inv["last_chase"] <= as_of:
            chased.append(inv["last_chase"])
        last = max(chased) if chased else None
        owner = inv["owner"] or next((c["owner"] for c in sorted(chases.get(inv["invoice_id"], []),
                                                                 key=lambda c: c["date"], reverse=True)
                                      if c["owner"]), "")
        flags, what = [], []
        if inv["status"] == "failed":
            flags.append("Failed payment")
            what.append("card or debit payment failed: retry or update the payment method")
        if inv["dispute"] or inv["status"] == "disputed":
            flags.append("Disputed")
            what.append("disputed" + (f" ({inv['dispute']})" if inv["dispute"] and
                                      norm_key(inv["dispute"]) not in YES else "") + ": route to the account's CS owner")
        if can_chase and dpd > cfg["chase_after_days"] and (last is None or last < inv["due"] or
                                              (as_of - last).days > cfg["chase_recency_days"]):
            flags.append("Not chased")
            what.append(f"{dpd} days past due, " + ("never chased" if last is None or last < inv["due"] else
                                                     f"last chased {(as_of - last).days} days ago"))
        if can_own and dpd > cfg["owner_after_days"] and not owner:
            flags.append("No owner")
            what.append(f"{dpd} days past due with no named owner")
        rows.append({"invoice_id": inv["invoice_id"], "account": inv["account"], "contract_id": inv["contract_id"],
                     "currency": inv["currency"], "invoice_date": inv["issued"].isoformat(),
                     "due_date": inv["due"].isoformat(), "due_date_source": inv["due_src"],
                     "amount": round(inv["amount"], 2), "open_balance": round(bal, 2), "days_past_due": dpd,
                     "bucket": bucket_of(dpd, cfg), "status": inv["status_raw"], "payment_method": inv["method_raw"],
                     "owner": owner, "last_chase": last.isoformat() if last else "",
                     "days_since_chase": (as_of - last).days if last else "", "flags": "; ".join(flags),
                     "what": "; ".join(what)})
    rows.sort(key=lambda r: (-r["days_past_due"], r["invoice_id"]))
    totals = {}
    for ccy in sorted({r["currency"] for r in rows}):
        rs = [r for r in rows if r["currency"] == ccy]
        tot = sum(r["open_balance"] for r in rs)
        by = {b: round(sum(r["open_balance"] for r in rs if r["bucket"] == b), 2) for b in bucket_names(cfg)}
        over = sum(r["open_balance"] for r in rs if r["days_past_due"] > cfg["over_days_share"])
        totals[ccy] = {"open": round(tot, 2), "invoices": len(rs), "buckets": by,
                       "over_days": cfg["over_days_share"],
                       "over_share_pct": round(100 * over / tot, 1) if tot else None,
                       "past_due_share_pct": round(100 * sum(r["open_balance"] for r in rs if r["days_past_due"] > 0)
                                                   / tot, 1) if tot else None}
    unapplied = {}
    for c in ledger.unapplied:
        if c["issued"] <= as_of and c["status"] != "void":
            unapplied[c["currency"]] = round(unapplied.get(c["currency"], 0.0) + c["amount"], 2)
    written_off = [i for i in ledger.invoices if i["status"] == "written_off"]
    return {"rows": rows, "totals": totals, "unapplied_credits": unapplied,
            "written_off": {ccy: round(sum(i["amount"] - (ledger.paid_by(i, as_of) or 0) for i in written_off
                                           if i["currency"] == ccy), 2)
                            for ccy in sorted({i["currency"] for i in written_off})}}


# ---------------------------------------------------------------- DSO

def dso(ledger, as_of, cfg):
    """Per currency and month end: AR, billed sales, the simple and countback methods, and a trailing view."""
    rows, notes, latest = [], [], {}
    if ledger.unknown_paid:
        notes.append(f"{len(ledger.unknown_paid)} invoice(s) are marked paid with no payment date "
                     f"({', '.join(ledger.unknown_paid[:5])}): past month-end balances can't be rebuilt, so DSO is "
                     "not assessed; add paid_date or a payments file")
        return {"rows": [], "notes": notes, "latest": {}, "status": "not assessed: payment dates missing"}
    eligible = [i for i in ledger.invoices if i["status"] != "void" and not ledger.card_at_purchase(i)]
    excluded = len([i for i in ledger.invoices if ledger.card_at_purchase(i)])
    if excluded:
        notes.append(f"{excluded} invoice(s) paid by card on the day they were issued are left out of DSO "
                     "(card payments settled at purchase)")
    if not eligible:
        return {"rows": [], "notes": notes, "latest": {}, "status": "not assessed: no invoices to measure"}
    last_end = month_start(as_of) - dt.timedelta(days=1)
    first = min(i["issued"] for i in eligible)
    ends = [month_last(m) for m in months_between(first, last_end)][-cfg["dso_months"]:]
    credit_ok = [c for c in ledger.unapplied + [c for cs in ledger.credits.values() for c in cs]
                 if c["status"] != "void" and (c["credits"] not in ledger.by_id or
                                               not ledger.card_at_purchase(ledger.by_id[c["credits"]]))]
    for ccy in sorted({i["currency"] for i in eligible}):
        inv = [i for i in eligible if i["currency"] == ccy]
        crs = [c for c in credit_ok if c["currency"] == ccy]
        billed = defaultdict(float)
        for i in inv:
            billed[month_start(i["issued"])] += i["amount"]
        for c in crs:
            billed[month_start(c["issued"])] += c["amount"]
        for e in ends:
            ar = sum(b for b in (ledger.balance(i, e) for i in inv) if b)
            ar += sum(c["amount"] for c in ledger.unapplied if c["currency"] == ccy and c["issued"] <= e
                      and c["status"] != "void")
            m = month_start(e)
            dim = e.day
            b = billed.get(m, 0.0)
            simple = round(ar / b * dim, 1) if b > 0 else None
            tm = [add_months(m, -k) for k in range(cfg["dso_trailing_months"])]
            tb = sum(billed.get(x, 0.0) for x in tm)
            tdays = sum(month_last(x).day for x in tm)
            trailing = round(ar / tb * tdays, 1) if tb > 0 else None
            rem, days, cb = ar, 0.0, None
            for k in range(24):
                x = add_months(m, -k)
                bx, dx = billed.get(x, 0.0), month_last(x).day
                if rem <= 0.005:
                    cb = days
                    break
                if bx <= 0 or rem >= bx:
                    rem -= max(bx, 0)
                    days += dx
                else:
                    days += rem / bx * dx
                    rem = 0
                    cb = days
                    break
            n = sum(1 for i in inv if month_start(i["issued"]) in tm)
            terms = [(i["due"] - i["issued"]).days for i in inv if month_start(i["issued"]) in tm]
            rows.append({"month_end": e.isoformat(), "currency": ccy, "ar": round(ar, 2), "billed": round(b, 2),
                         f"billed_trailing_{cfg['dso_trailing_months']}m": round(tb, 2),
                         "dso_simple": simple if simple is not None else "",
                         f"dso_simple_trailing_{cfg['dso_trailing_months']}m": trailing if trailing is not None else "",
                         "dso_countback": round(cb, 1) if cb is not None else "",
                         "invoices_trailing": n, "avg_terms_days": round(sum(terms) / len(terms), 1) if terms else "",
                         "sample": "small sample" if n < cfg["dso_min_invoices"] else "ok"})
        rs = [r for r in rows if r["currency"] == ccy]
        if rs:
            latest[ccy] = rs[-1]
            vals = [billed.get(month_start(dt.date.fromisoformat(r["month_end"])), 0.0) for r in rs]
            pos = sorted(v for v in vals if v > 0)
            if pos:
                med = pos[len(pos) // 2]
                big = [r["month_end"][:7] for r, v in zip(rs, vals) if med and v > 2 * med]
                if big:
                    notes.append(f"{ccy or 'no currency'}: billing bunched in {', '.join(big)} (over twice the median "
                                 "month): simple DSO swings with it; compare like quarters or use countback")
    return {"rows": rows, "notes": notes, "latest": latest, "status": "assessed"}


def dso_verdict(r, cfg):
    cb = r.get("dso_countback")
    if cb in ("", None):
        return "not assessed: receivables exceed 24 months of billing"
    if cb <= cfg["dso_benchmark_top_quartile"]:
        return f"top quartile or better (at or under {cfg['dso_benchmark_top_quartile']} days)"
    if cb <= cfg["dso_benchmark_median"]:
        return f"better than the median ({cfg['dso_benchmark_median']} days), short of the top quartile"
    return f"above the median ({cfg['dso_benchmark_median']} days)"


# ---------------------------------------------------------------- usage billing

def tol(expected, cfg):
    return max(cfg["amount_tolerance_abs"], abs(expected) * cfg["amount_tolerance_pct"] / 100)


def usage_months_for(c, usage, contracts):
    """(months {month: quantity}, problem). Usage by contract id first; by account only when the account has one
    usage contract, so usage is never counted twice."""
    if usage is None:
        return {}, None
    key = ("contract", c["contract_id"])
    months = {m: q for (k, m), q in usage["by"].items() if k == key}
    if not months:
        akey = ("account", norm_key(c["account"]))
        months = {m: q for (k, m), q in usage["by"].items() if k == akey}
        if months:
            twins = [x for x in contracts.values() if norm_key(x["account"]) == akey[1] and is_usage_contract(x)]
            if len(twins) > 1:
                return {}, (f"usage is given by account and {c['account']} has {len(twins)} usage contracts; "
                            "add contract_id to the usage file")
            key = akey
    metrics = {m for m in usage["metrics"].get(key, set()) if m}
    if len(metrics) > 1:
        return {}, (f"usage has {len(metrics)} metrics ({', '.join(sorted(metrics))}) and the contract has one rate; "
                    "give one usage file per metric")
    return months, None


def usage_span(usage):
    """(first, last) month in the usage file. Inside it a month with no row for a contract is zero usage; outside it
    usage is unknown."""
    ms = [m for (_k, m) in usage["by"]] if usage else []
    return (min(ms), max(ms)) if ms else (None, None)


def period_bounds(c, m):
    """(start, end) of the commitment period holding month m: the term, the contract year, or the month."""
    kind = c["commitment_period"] or "term"
    if kind == "monthly":
        return month_start(m), month_last(m)
    if kind == "annual":
        k = 0
        while add_months(c["start"], 12 * (k + 1)) <= m:
            k += 1
        s = add_months(c["start"], 12 * k)
        e = add_months(c["start"], 12 * (k + 1)) - dt.timedelta(days=1)
        return s, min(e, c["end"]) if c["end"] else e
    return c["start"], c["end"]


def service_month(inv, cfg):
    if inv["period_start"]:
        return month_start(inv["period_start"])
    m = month_start(inv["issued"])
    return add_months(m, -1) if cfg["usage_in_arrears"] else m


def usage_invoiced(ledger, contracts, cfg):
    """{contract_id: {service month: [net amount, [invoice ids]]}} from usage-charge invoices and their credits."""
    out = defaultdict(lambda: defaultdict(lambda: [0.0, []]))
    single = defaultdict(list)
    for c in contracts.values():
        if is_usage_contract(c):
            single[norm_key(c["account"])].append(c["contract_id"])
    for inv in ledger.invoices:
        if inv["charge"] != "usage" or inv["status"] == "void":
            continue
        cid = inv["contract_id"] if inv["contract_id"] in contracts else (
            single[norm_key(inv["account"])][0] if not inv["contract_id"] and
            len(single[norm_key(inv["account"])]) == 1 else None)
        if cid is None:
            continue
        m = service_month(inv, cfg)
        net = inv["amount"] + sum(c["amount"] for c in ledger.credits.get(inv["invoice_id"], [])
                                  if c["status"] != "void")
        out[cid][m][0] += net
        out[cid][m][1].append(inv["invoice_id"])
    for cr in ledger.unapplied:
        if cr["charge"] == "usage" and cr["contract_id"] in contracts and cr["status"] != "void":
            m = service_month(cr, cfg)
            out[cr["contract_id"]][m][0] += cr["amount"]
            out[cr["contract_id"]][m][1].append(cr["invoice_id"])
    return out


def usage_billing(contracts, usage, ledger, as_of, cfg):
    """Billable usage at contract rates against usage invoices, month by month, per usage contract."""
    rows, notes = [], []
    if usage is None:
        return {"rows": [], "notes": [], "status": "not assessed: " + absent("--usage", "no usage file (give --usage)"), "rate": {}}
    invoiced = usage_invoiced(ledger, contracts, cfg)
    first, last = usage_span(usage)
    for c in sorted(contracts.values(), key=lambda x: x["contract_id"]):
        if not is_usage_contract(c):
            continue
        months, problem = usage_months_for(c, usage, contracts)
        if problem:
            notes.append(f"{c['contract_id']}: not assessed: {problem}")
            continue
        inv_m = invoiced.get(c["contract_id"], {})
        if not months and not inv_m:
            continue
        com = c["commitment"]
        why = None
        if com is not None and c["commitment_period"] is None:
            why = f"commitment period '{c['commitment_period_raw']}' unreadable"
        elif com is not None and c["unit_rate"] is None:
            why = "no unit_rate to value usage against the commitment"
        elif com is not None and c["start"] is None:
            why = "no start date to place the commitment"
        elif com is None and c["unit_rate"] is None and c["overage_rate"] is None:
            why = "no unit_rate or overage_rate"
        if why:
            notes.append(f"{c['contract_id']}: usage billing not assessed: {why}")
            continue
        consumed, period = 0.0, None
        for m in sorted(set(months) | set(inv_m)):
            q = months.get(m, 0.0)
            over_units = billable = None
            gap = None
            if com is not None:
                pb = period_bounds(c, m)
                if pb != period:
                    period, consumed = pb, 0.0
                lost = [x for x in months_between(max(pb[0], c["start"]), m) if first is None or x < first]
                if lost:
                    gap = (f"usage does not cover {', '.join(month_label(x) for x in lost[:3])}"
                           f"{' ...' if len(lost) > 3 else ''} of this commitment period, so the drawdown is unknown")
                value = q * c["unit_rate"]
                covered = min(value, max(0.0, com - consumed))
                consumed += value
                over_units = (value - covered) / c["unit_rate"] if c["unit_rate"] else 0.0
                if over_units > 1e-9 and c["overage_rate"] is None:
                    billable = None
                else:
                    billable = over_units * (c["overage_rate"] or 0.0)
                rate = c["overage_rate"]
            else:
                rate = c["unit_rate"] if c["unit_rate"] is not None else c["overage_rate"]
                over_units, billable = q, q * rate
            if gap is None and (first is None or not first <= m <= last):
                gap = f"no usage rows for {month_label(m)} (the usage file covers " \
                      f"{month_label(first) if first else '-'} to {month_label(last) if last else '-'})"
            x, ids = inv_m.get(m, [0.0, []])
            closed = month_last(m) + dt.timedelta(days=cfg["usage_billing_lag_days"]) < as_of
            if gap:
                billable = None
            row = {"contract_id": c["contract_id"], "account": c["account"], "currency": c["currency"],
                   "month": month_label(m), "units": round(q, 4), "commitment": com if com is not None else "",
                   "commitment_period": (c["commitment_period"] or "term") if com is not None else "",
                   "consumed_in_period": round(consumed, 2) if com is not None else "",
                   "billable_units": round(over_units, 4) if over_units is not None else "",
                   "contract_rate": rate if rate is not None else "",
                   "billable": round(billable, 2) if billable is not None else "",
                   "invoiced": round(x, 2), "invoices": " ".join(ids), "unbilled": "", "flag": "", "what": ""}
            if billable is None:
                row["flag"] = f"not assessed: {gap}" if gap else "not assessed: no overage rate on the contract"
                rows.append(row)
                continue
            t, ccy = tol(billable, cfg), c["currency"]
            if billable <= t and abs(x) <= t:
                row["flag"] = "Within commitment" if com is not None else "Billed"
            elif abs(x - billable) <= t:
                row["flag"] = "Billed"
            elif x > billable + t:
                row["flag"] = "Billed above usage"
                row["what"] = f"invoiced {money(x, ccy, 2)} against {money(billable, ccy, 2)} billable: check the meter and the rate"
            elif not closed:
                row["flag"] = "Not yet due"
                row["what"] = (f"due on an invoice by {(month_last(m) + dt.timedelta(days=cfg['usage_billing_lag_days'])).isoformat()}")
            elif abs(x) <= t:
                row["flag"] = "Unbilled usage"
                row["unbilled"] = round(billable, 2)
                row["what"] = (f"{units(round(over_units, 4))} billable units at {rate} = {money(billable, ccy, 2)}, no usage invoice for "
                               "the month")
            else:
                row["flag"] = "Underbilled usage"
                row["unbilled"] = round(billable - x, 2)
                implied = x / over_units if over_units else None
                fmt = ".0f" if implied and abs(implied) >= 1000 else ".4g"   # .4g writes 12,500 as 1.25e+04
                row["what"] = (f"invoiced {money(x, ccy, 2)} against {money(billable, ccy, 2)}" +
                               (f": an implied rate of {implied:{fmt}} against the contract's {rate}" if implied else ""))
            rows.append(row)
    rate = {}
    for ccy in sorted({r["currency"] for r in rows}):
        rs = [r for r in rows if r["currency"] == ccy and r["billable"] != "" and r["flag"] != "Not yet due"
              and dt.date.fromisoformat(r["month"] + "-01") < month_start(as_of)]
        rs = [r for r in rs if month_last(dt.date.fromisoformat(r["month"] + "-01")) +
              dt.timedelta(days=cfg["usage_billing_lag_days"]) < as_of]
        den = sum(r["billable"] for r in rs)
        num = sum(r["unbilled"] or 0 for r in rs)
        months = sorted({r["month"] for r in rs})
        last = months[-1] if months else None
        lden = sum(r["billable"] for r in rs if r["month"] == last)
        lnum = sum(r["unbilled"] or 0 for r in rs if r["month"] == last)
        rate[ccy] = {"billable": round(den, 2), "unbilled": round(num, 2),
                     "rate_pct": round(100 * num / den, 2) if den else None, "months": len(months),
                     "latest_month": last, "latest_rate_pct": round(100 * lnum / lden, 2) if lden else None}
    return {"rows": rows, "notes": notes, "status": "assessed" if rows else "no usage contract with usage rows",
            "rate": rate}


def commitment_burn(contracts, usage, as_of, cfg):
    """(consumed / committed) / (days elapsed / days in the period), run-out at the recent pace. The period is the
    contract year holding the last counted month for an annual commitment (that year's grant), else the whole term;
    a monthly minimum is not assessed. revops-renewals uses the same period rule and the same burn_fast, burn_slow,
    burn_window_months and burn_runout_margin_days defaults, but differs in three ways: here usage is units x
    unit_rate and the term ends on the contract end date, and a period the usage file does not cover from its start
    is not assessed; renewals reads usage in the commitment's own unit, ends the term on the renewal date and, for a
    whole term only, counts the usage it has (a grant year the usage does not cover is not assessed there too)."""
    out = []
    if usage is None:
        return out
    win = cfg["burn_window_months"]
    for c in sorted(contracts.values(), key=lambda x: x["contract_id"]):
        if not is_usage_contract(c) or (c["end"] and c["end"] < as_of) or c["status"] in CONTRACT_ENDED:
            continue
        months, problem = usage_months_for(c, usage, contracts)
        row = {"contract_id": c["contract_id"], "account": c["account"], "currency": c["currency"],
               "commitment": c["commitment"] if c["commitment"] is not None else "", "period_start": "",
               "period_end": "", "consumed": "", "consumed_pct": "", "period_elapsed_pct": "", "burn_ratio": "",
               "daily_rate": "", "projected_run_out": "", "flag": "", "what": "", "counted_to": ""}
        if problem:
            row["flag"] = f"not assessed: {problem}"
            out.append(row)
            continue
        if c["commitment"] is None:
            if months:
                row["flag"] = "Pay as you go"
                row["what"] = "no commitment to burn: watch the consumption trend"
                out.append(row)
            continue
        if not months:
            continue
        if c["start"] is None or c["end"] is None or c["unit_rate"] is None or c["commitment_period"] is None:
            row["flag"] = "not assessed: needs start, end, unit_rate and a readable commitment period"
            out.append(row)
            continue
        if c["commitment_period"] == "monthly":
            row["flag"] = "not assessed: a monthly minimum resets each month (see usage billing)"
            out.append(row)
            continue
        through = min(max(months), add_months(month_start(as_of), -1))
        ps, pe = period_bounds(c, through)
        if ps > through:
            continue
        first, _last = usage_span(usage)
        lost = [x for x in months_between(ps, through) if x < first]
        if lost:
            row["flag"] = (f"not assessed: usage does not cover {', '.join(month_label(x) for x in lost[:3])}"
                           f"{' ...' if len(lost) > 3 else ''} of the commitment period")
            out.append(row)
            continue
        used = sum(q * c["unit_rate"] for m, q in months.items() if month_start(ps) <= m <= through)
        recent = [m for m in sorted(months) if add_months(through, -win) < m <= through]
        days = sum(month_last(m).day for m in recent)
        rate_d = sum(months[m] * c["unit_rate"] for m in recent) / days if days else None
        end_through = min(month_last(through), as_of)
        span, elapsed = (pe - ps).days + 1, (end_through - ps).days + 1
        if span <= 0 or elapsed <= 0:
            continue
        su, st = used / c["commitment"], elapsed / span
        ratio = round(su / st, 2)
        row.update({"period_start": ps.isoformat(), "period_end": pe.isoformat(), "consumed": round(used, 2),
                    "consumed_pct": round(100 * su, 1), "period_elapsed_pct": round(100 * st, 1),
                    "burn_ratio": ratio, "daily_rate": round(rate_d, 2) if rate_d else "",
                    "counted_to": end_through.isoformat()})
        if used >= c["commitment"] - 0.005:
            row["flag"] = "Commitment used up"
            row["what"] = (f"{round(100 * su)}% of the commitment used with {round(100 * (1 - st))}% of the period "
                           "left: overage now; hand to the renewal owner for an early renewal (BIL-H03)")
        else:
            run_out = None
            if rate_d:
                run_out = end_through + dt.timedelta(days=math.ceil((c["commitment"] - used) / rate_d))
                row["projected_run_out"] = run_out.isoformat()
            early = run_out is not None and (pe - run_out).days > cfg["burn_runout_margin_days"]
            if ratio >= cfg["burn_fast"] or early:
                row["flag"] = "Early renewal"
                row["what"] = f"burn ratio {ratio}" + (f"; runs out {run_out.isoformat()}, {(pe - run_out).days} days "
                                                       "before the period ends" if early else "")
            elif ratio <= cfg["burn_slow"]:
                row["flag"] = "Slow burn"
                row["what"] = f"burn ratio {ratio}: commitment may go unused; check the rollover rule"
            else:
                row["flag"] = "On pace"
                row["what"] = f"burn ratio {ratio}"
        out.append(row)
    order = ["Commitment used up", "Early renewal", "Slow burn", "On pace", "Pay as you go"]
    out.sort(key=lambda x: (order.index(x["flag"]) if x["flag"] in order else len(order), x["contract_id"]))
    return out


# ---------------------------------------------------------------- contract billing schedule

def term_months_of(c):
    if c["term_months"] and c["term_months"] > 0:
        return int(round(c["term_months"]))
    if c["start"] and c["end"]:
        m = (c["end"].year - c["start"].year) * 12 + c["end"].month - c["start"].month
        return m + (1 if c["end"].day >= c["start"].day - 1 or c["end"] == month_last(c["end"]) else 0)
    return None


def schedule_of(c):
    """(periods [(start, end, amount)], basis, problem). The recurring fee (annual_value) or, with none, the
    commitment, billed per the billing frequency, in advance unless the contract says arrears."""
    if c["freq"] is None:
        return [], "", "no readable billing frequency"
    if c["start"] is None or c["end"] is None:
        return [], "", "no start or end date"
    tm = term_months_of(c)
    if c["annual_value"] is not None:
        annual, basis = c["annual_value"], "annual_value"
    elif c["commitment"] is not None and c["commitment_period"] is not None:
        annual = {"term": c["commitment"] * 12 / tm if tm else None, "annual": c["commitment"],
                  "monthly": c["commitment"] * 12}[c["commitment_period"] or "term"]
        basis = "commitment"
        if annual is None:
            return [], "", "no term to spread the commitment"
    else:
        return [], "", "no annual_value or commitment"
    step = c["freq"] or tm
    if not step:
        return [], "", "no term"
    out, k = [], 0
    while True:
        s = add_months(c["start"], step * k)
        if s > c["end"]:
            break
        e = min(add_months(c["start"], step * (k + 1)) - dt.timedelta(days=1), c["end"])
        out.append((s, e, annual * step / 12))
        k += 1
    return out, basis, None


def contracted_periods(c):
    """schedule_of for contracted value: a last period the end date cuts short counts for the months (else days) it runs,
    so an 18-month contract billed yearly is worth a year and a half of its fee, not two years."""
    periods, basis, problem = schedule_of(c)
    if periods:
        s, e, amount = periods[-1]
        step = c["freq"] or term_months_of(c)
        months = next((k for k in range(1, step + 1) if add_months(s, k) - dt.timedelta(days=1) == e), None)
        full = (add_months(s, step) - s).days
        periods = periods[:-1] + [(s, e, amount * (months / step if months else min(1.0, ((e - s).days + 1) / full)))]
    return periods, basis, problem


def is_fee(i):
    """A contract's fixed fee: typed recurring, or with no type at all where mark_fees could tell."""
    return i["charge"] == "recurring" or i.get("untyped_fee", False)


def untyped_on(ledger, cid, as_of):
    return [i for i in ledger.invoices if i["contract_id"] == cid and i["charge"] is None and i["status"] != "void"
            and i["issued"] <= as_of]


def unknown_on(ledger, cid, as_of):
    """Invoices and unapplied credits on the contract that may be its fee and aren't counted as it."""
    return [i for i in untyped_on(ledger, cid, as_of) if not is_fee(i)] + [
        c for c in ledger.unapplied if c["contract_id"] == cid and c["charge"] is None and not is_fee(c)
        and c["issued"] <= as_of and c["status"] != "void"]


def recurring_billed(ledger, cid, as_of):
    invs = [i for i in ledger.invoices if i["contract_id"] == cid and is_fee(i)
            and i["status"] != "void" and i["issued"] <= as_of]
    net = sum(i["amount"] for i in invs) + sum(c["amount"] for i in invs for c in ledger.credits.get(i["invoice_id"], [])
                                               if c["issued"] <= as_of and c["status"] != "void")
    net += sum(c["amount"] for c in ledger.unapplied if c["contract_id"] == cid and is_fee(c)
               and c["issued"] <= as_of and c["status"] != "void")
    return invs, net


def contract_schedule(contracts, ledger, as_of, cfg):
    rows = []
    for c in sorted(contracts.values(), key=lambda x: x["contract_id"]):
        periods, basis, problem = contracted_periods(c)
        invs, billed = recurring_billed(ledger, c["contract_id"], as_of)
        usage_billed = sum(i["amount"] for i in ledger.invoices if i["contract_id"] == c["contract_id"]
                           and i["charge"] == "usage" and i["status"] != "void" and i["issued"] <= as_of)
        row = {"contract_id": c["contract_id"], "account": c["account"], "currency": c["currency"],
               "basis": basis, "billing_frequency": c["freq_raw"], "timing": c["timing"],
               "periods_due": "", "scheduled_to_date": "", "recurring_billed": round(billed, 2),
               "difference": "", "missing_periods": "", "usage_billed_not_compared": round(usage_billed, 2),
               "flag": "", "what": ""}
        if problem:
            if invs or c["freq_raw"] or c["annual_value"] is not None:
                row["flag"] = f"not assessed: {problem}"
                rows.append(row)
            continue
        if c["start"] > as_of:
            row["flag"] = "Starts later"
            rows.append(row)
            continue
        due = [p for p in periods if (p[0] <= as_of if c["timing"] == "advance" else p[1] < as_of)]
        sched = sum(p[2] for p in due)
        full = sum(p[2] for p in schedule_of(c)[0][:len(due)])     # with the whole fee for a last period cut short
        missing = []
        for s, e, _a in due:
            hit = any((i["period_start"] and abs((i["period_start"] - s).days) <= 15) or
                      (not i["period_start"] and s - dt.timedelta(days=31) <= i["issued"] <= e) for i in invs)
            if not hit:
                missing.append(s.isoformat())
        diff = billed - sched
        row.update({"periods_due": len(due), "scheduled_to_date": round(sched, 2), "difference": round(diff, 2),
                    "missing_periods": " ".join(missing)})
        t = tol(sched, cfg)
        untyped, loose = untyped_on(ledger, c["contract_id"], as_of), unknown_on(ledger, c["contract_id"], as_of)
        extra = sum(i["amount"] for i in loose)
        if full - sched > t and abs(billed - full) <= tol(full, cfg) and not missing and not (untyped and is_usage_contract(c)):
            row["flag"] = "Short last period"
            row["what"] = (f"{money(diff, c['currency'], 2)} above the pro-rata schedule: the last period is shorter than a full one: check whether "
                           "the contract bills it in full")
        elif diff < -t and extra and diff + extra >= -t:      # short without them, not short with them
            row["flag"] = f"not assessed: {len(loose)} invoice(s) on it have no known charge type"
        elif diff > t and any(is_fee(i) for i in untyped):   # one of them may be usage or one-time
            row["flag"] = f"not assessed: {len(untyped)} invoice(s) on it have no known charge type"
        elif not invs and sched > t:
            row["flag"] = "Billing not set up"
            row["what"] = f"{len(due)} period(s) due, {money(sched, c['currency'], 2)} scheduled, no recurring invoice"
        elif abs(diff) <= t:
            row["flag"] = "Matches"
        elif diff < 0:
            row["flag"] = "Schedule underbilled"
            row["what"] = f"{money(-diff, c['currency'], 2)} short of the schedule" + (f"; no invoice for the period(s) starting "
                                                                  f"{', '.join(missing)}" if missing else "")
        else:
            row["flag"] = "Schedule overbilled"
            row["what"] = (f"{money(diff, c['currency'], 2)} above the schedule: more invoiced than the contract sets (usage invoices are "
                           "not counted)")
        rows.append(row)
    return rows


def double_billing(contracts, ledger, as_of):
    """Accounts billed for a recurring plan with no contract (self-serve) in a month a contract also covers."""
    out = []
    by_acct = defaultdict(list)
    for c in contracts.values():
        if c["start"] and c["account"]:
            by_acct[norm_key(c["account"])].append(c)
    for acct, cs in sorted(by_acct.items()):
        ss = [i for i in ledger.invoices if norm_key(i["account"]) == acct and not i["contract_id"]
              and i["charge"] == "recurring" and i["status"] != "void"]
        if not ss:
            continue
        ss_months = defaultdict(list)
        for i in ss:
            a = i["period_start"] or i["issued"]
            b = i["period_end"] or a
            for m in months_between(a, b):
                ss_months[m].append(i["invoice_id"])
        for c in cs:
            _invs, billed = recurring_billed(ledger, c["contract_id"], as_of)
            if billed <= 0:
                continue
            cm = set(months_between(c["start"], min(c["end"] or as_of, as_of)))
            both = sorted(m for m in ss_months if m in cm)
            if both:
                ids = sorted({x for m in both for x in ss_months[m]})
                out.append({"account": c["account"], "contract_id": c["contract_id"],
                            "months": " ".join(month_label(m) for m in both), "self_serve_invoices": " ".join(ids),
                            "what": f"self-serve plan still billed in {len(both)} month(s) the contract covers"})
    return out


# ---------------------------------------------------------------- first invoice

def first_invoice(deals, contracts, ledger, as_of, cfg):
    rows = []
    for d in sorted(deals, key=lambda x: (x["close"], x["deal_id"])):
        real_id = "" if d["deal_id"].startswith("row ") else d["deal_id"]
        linked = {c["contract_id"] for c in contracts.values() if real_id and c["deal_id"] == real_id}
        if d["contract_id"]:
            linked.add(d["contract_id"])
        start = d["start"] or min((contracts[x]["start"] for x in linked if x in contracts and contracts[x]["start"]),
                                  default=None)
        bstart = max(d["close"], start) if start else d["close"]
        arrears = [contracts[x] for x in linked if x in contracts and (contracts[x]["timing"] == "arrears" or (
            is_usage_contract(contracts[x]) and contracts[x]["commitment"] is None and contracts[x]["annual_value"]
            is None))]
        if arrears:   # billed after use: the first invoice can only follow the first service month
            bstart = month_last(bstart) + dt.timedelta(days=1)
        invs = [i for i in ledger.invoices if i["status"] != "void" and
                ((real_id and i["deal_id"] == real_id) or (i["contract_id"] and i["contract_id"] in linked))]
        how = "deal or contract id"
        unmatched = None
        if not invs and not linked:
            acct = [i for i in ledger.invoices if d["account"] and norm_key(i["account"]) == norm_key(d["account"])
                    and i["status"] != "void"]
            if acct and all(i["issued"] >= d["close"] - dt.timedelta(days=7) for i in acct):
                invs, how = acct, "account (first invoices of a new account)"
            elif acct or not real_id or not any(i["deal_id"] for i in ledger.invoices):
                unmatched = ("not assessed: no deal or contract id links this deal to invoices" +
                             (", and the account was billed before it closed" if acct else ""))
        row = {"deal_id": d["deal_id"], "account": d["account"], "close_date": d["close"].isoformat(),
               "billing_start": bstart.isoformat(), "first_invoice": "", "first_invoice_id": "",
               "days_to_first_invoice": "", "matched_by": "", "flag": "", "what": ""}
        if invs:
            f = min(invs, key=lambda i: (i["issued"], i["invoice_id"]))
            days = (f["issued"] - bstart).days
            row.update({"first_invoice": f["issued"].isoformat(), "first_invoice_id": f["invoice_id"],
                        "days_to_first_invoice": days, "matched_by": how})
            if days > cfg["first_invoice_days"]:
                row["flag"] = "Late first invoice"
                row["what"] = f"first invoice {days} days after billing could start"
            else:
                row["flag"] = "On time"
        elif unmatched and bstart <= as_of:
            row["flag"] = unmatched
        elif bstart > as_of:
            row["flag"] = "Starts later"
            row["what"] = f"billing starts {bstart.isoformat()}"
        elif (as_of - bstart).days > cfg["first_invoice_days"]:
            row["flag"] = "Won, not invoiced"
            row["what"] = f"won {d['close'].isoformat()}, billing could start {bstart.isoformat()}, " \
                          f"{(as_of - bstart).days} days with no invoice"
        else:
            row["flag"] = "Not yet due"
            row["what"] = f"{(as_of - bstart).days} days since billing could start"
        rows.append(row)
    days = sorted(r["days_to_first_invoice"] for r in rows if r["days_to_first_invoice"] != "")
    stats = {"invoiced": len(days), "median_days": pct(days, 50), "p90_days": pct(days, 90)}
    return rows, stats


def pct(xs, p):
    """Nearest-rank percentile; None for an empty list."""
    if not xs:
        return None
    k = max(1, math.ceil(p / 100 * len(xs)))
    return xs[k - 1]


# ---------------------------------------------------------------- bookings, billings, revenue

def bbr(deals, ledger, finance, as_of, cfg):
    """Monthly and quarterly bookings, billings (net of credit notes, by charge type) and, from finance's file,
    revenue and deferred revenue, with billings checked against revenue + change in deferred revenue."""
    notes = []
    last = add_months(month_start(as_of), -1)
    cell = defaultdict(lambda: defaultdict(float))
    inv_ccys = sorted({i["currency"] for i in ledger.invoices})
    blank = 0
    for d in deals:
        if d["amount"] is None:
            continue
        ccy = d["currency"]
        if not ccy and len(inv_ccys) == 1:
            ccy, blank = inv_ccys[0], blank + 1
        cell[(month_start(d["close"]), ccy)][f"bookings_{d['type']}"] += d["amount"]
    if blank:
        notes.append(f"{blank} deal(s) with no currency read as {inv_ccys[0]}, the only invoice currency")
    for i in ledger.invoices:
        if i["status"] == "void":
            continue
        cell[(month_start(i["issued"]), i["currency"])][f"billings_{i['charge'] or 'other'}"] += i["amount"]
    for crs in list(ledger.credits.values()) + [ledger.unapplied]:
        for c in crs:
            if c["status"] != "void":
                cell[(month_start(c["issued"]), c["currency"])]["credit_notes"] += c["amount"]
    fin = dict(finance or {})
    ccys = sorted({k[1] for k in cell})
    if fin and any(k[1] == "" for k in fin):
        if len(ccys) == 1:
            fin = {(m, ccys[0] if not c else c): v for (m, c), v in fin.items()}
            notes.append(f"finance file has no currency column: read as {ccys[0]}, the only invoice currency")
        else:
            notes.append("finance file has no currency and invoices use several: revenue is not assessed")
            fin = {}
    for (m, c), v in fin.items():
        cell[(m, c)]["_fin"] = 1
    months = sorted({m for m, _c in cell if m <= last})
    if not months:
        return {"rows": [], "notes": notes, "gaps": []}
    months = months_between(months[0], last)[-24:]
    rows, gaps = [], []
    for ccy in sorted({k[1] for k in cell}):
        prev_def = prev_unb = None
        if (add_months(months[0], -1), ccy) in fin:
            pf = fin[(add_months(months[0], -1), ccy)]
            prev_def, prev_unb = pf.get("deferred_revenue"), pf.get("unbilled_receivables")
        qacc = {}
        for m in months:
            v = cell.get((m, ccy), {})
            f = fin.get((m, ccy), {})
            bk = {t: v.get(f"bookings_{t}", 0.0) for t in ("new", "expansion", "renewal", "other")}
            bl = {t: v.get(f"billings_{t}", 0.0) for t in ("recurring", "usage", "one_time", "other")}
            cr = v.get("credit_notes", 0.0)
            billings = sum(bl.values()) + cr
            rev, dfr, unb = f.get("revenue"), f.get("deferred_revenue"), f.get("unbilled_receivables")
            row = {"grain": "month", "period": month_label(m), "currency": ccy,
                   **{f"bookings_{t}": round(x, 2) for t, x in bk.items()}, "bookings_total": round(sum(bk.values()), 2),
                   **{f"billings_{t}": round(x, 2) for t, x in bl.items()}, "credit_notes": round(cr, 2),
                   "billings_total": round(billings, 2), "revenue": rev if rev is not None else "",
                   "deferred_revenue_end": dfr if dfr is not None else "", "deferred_change": "",
                   "unbilled_change": "", "implied_billings": "", "gap": "", "flag": ""}
            if rev is not None and dfr is not None and prev_def is not None:
                dchg = dfr - prev_def
                uchg = (unb - prev_unb) if (unb is not None and prev_unb is not None) else 0.0
                implied = rev + dchg - uchg
                gap = billings - implied
                row.update({"deferred_change": round(dchg, 2), "unbilled_change": round(uchg, 2),
                            "implied_billings": round(implied, 2), "gap": round(gap, 2)})
                if abs(gap) > max(cfg["amount_tolerance_abs"], abs(billings) * cfg["reconcile_tolerance_pct"] / 100):
                    row["flag"] = "Reconciliation gap"
                    gaps.append({"period": month_label(m), "currency": ccy, "billings": round(billings, 2),
                                 "implied": round(implied, 2), "gap": round(gap, 2),
                                 "unbilled_known": unb is not None and prev_unb is not None})
            prev_def = dfr if dfr is not None else None
            prev_unb = unb
            rows.append(row)
            q = qacc.setdefault(quarter_label(m, cfg["fiscal_year_start_month"]), {"months": 0, "rows": []})
            q["months"] += 1
            q["rows"].append(row)
        for ql, q in qacc.items():
            if q["months"] < 3:
                continue
            rs = q["rows"]
            qrow = {"grain": "quarter", "period": ql, "currency": ccy}
            for k in rs[0]:
                if k.startswith(("bookings_", "billings_")) or k in ("credit_notes",):
                    qrow[k] = round(sum(r[k] for r in rs), 2)
            revs = [r["revenue"] for r in rs]
            qrow["revenue"] = round(sum(revs), 2) if all(x != "" for x in revs) else ""
            qrow["deferred_revenue_end"] = rs[-1]["deferred_revenue_end"]
            rows.append(qrow)
    if not fin:
        notes.append(absent("--finance", "no finance file") + ": revenue and deferred revenue come from finance (--finance); this table shows "
                     "bookings and billings only")
    return {"rows": rows, "notes": notes, "gaps": gaps}


# ---------------------------------------------------------------- RPO inputs, usage terms, payment terms

def rpo_inputs(contracts, ledger, as_of):
    rows = []
    horizon = add_months(as_of, 12)
    for c in sorted(contracts.values(), key=lambda x: x["contract_id"]):
        if c["status"] in CONTRACT_ENDED or (c["end"] and c["end"] < as_of) or c["start"] is None:
            continue
        periods, basis, problem = contracted_periods(c)
        _invs, billed = recurring_billed(ledger, c["contract_id"], as_of)
        excl = []
        if is_usage_contract(c):
            excl.append("usage above the commitment and pay-as-you-go use are not contracted amounts")
        if c["timing"] == "arrears":
            excl.append("billed in arrears: some filers leave these contracts out of RPO")
        row = {"contract_id": c["contract_id"], "account": c["account"], "currency": c["currency"],
               "contract_end": c["end"].isoformat() if c["end"] else "", "basis": basis,
               "contracted_total": "", "recurring_billed_to_date": round(billed, 2), "unbilled_contracted": "",
               "scheduled_next_12m": "", "remaining_months": "", "cancellable": (
                   "yes" if c["cancellable"] else "no" if c["cancellable"] is False else "not stated"),
               "in_rpo_input": "", "exclusions": "; ".join(excl), "note": "",
               "untyped_billed": round(sum(i["amount"] for i in untyped_on(ledger, c["contract_id"], as_of)), 2)}
        if c["end"]:
            row["remaining_months"] = max(0, (c["end"].year - as_of.year) * 12 + c["end"].month - as_of.month)
        if problem:
            row["note"] = f"not assessed: {problem}"
            row["in_rpo_input"] = "no"
            rows.append(row)
            continue
        total = sum(p[2] for p in periods)
        unbilled = max(0.0, total - billed)
        nxt = sum(p[2] for p in periods if as_of < (p[0] if c["timing"] == "advance" else p[1]) <= horizon)
        row.update({"contracted_total": round(total, 2), "unbilled_contracted": round(unbilled, 2),
                    "scheduled_next_12m": round(min(nxt, unbilled), 2)})
        if c["cancellable"]:
            row["in_rpo_input"] = "no"
            row["note"] = "cancellable: RPO counts non-cancellable amounts only"
        else:
            row["in_rpo_input"] = "yes" if c["cancellable"] is False else "confirm"
            row["note"] = "input for finance: RPO = deferred revenue + unbilled non-cancellable value for service still to come; finance decides"
        if row["untyped_billed"] and unknown_on(ledger, c["contract_id"], as_of):
            row["note"] += "; an invoice with an unknown charge type is not counted as billed (untyped_billed)"
        rows.append(row)
    return rows


RPO_LIMITS = [
    "an operating estimate from contracts and invoices, not the figure for a filing",
    "a committed floor, not a revenue forecast: usage above a commitment, pay-as-you-go use and renewals are outside it",
    "deferred revenue is finance's month-end balance; the unbilled part is worked out from the contracts at that same day",
    "only contracts stated as not cancellable are in RPO; those that don't say are shown apart",
    "service already delivered and not yet billed (arrears, or an advance invoice that is late) is revenue earned, not an "
    "obligation, so it is out of RPO and stated apart",
    "a usage commitment is in with all that is unbilled: without usage nobody knows how much of it was delivered",
    "contracts now marked cancelled or ended are left out, also when they were still live on that day",
    "each unbilled fee is spread evenly over the days of the period it pays for, in RPO and cRPO alike"]


def unbilled_for(c, billed, at, until=None):
    """The unbilled fixed fee of a contract for service after `at` (up to `until`, else to its end), each schedule period
    spread evenly over its days; what is billed fills the oldest periods first. The rest of what is unbilled is for service
    already given. A usage commitment counts in full, as nobody knows from the dates what was delivered; None when it runs
    past `until`, as the customer decides when to consume it."""
    periods, basis, problem = contracted_periods(c)
    if problem:
        return None
    if basis == "commitment" and until and c["end"] > until:
        return None
    left, out = max(0.0, billed), 0.0
    for s, e, amount in periods:
        paid = min(left, amount)
        left -= paid
        if basis == "commitment":
            out += amount - paid
            continue
        days = (min(e, until or e) - max(s, at + dt.timedelta(days=1))).days + 1
        if days > 0:
            out += (amount - paid) * days / ((e - s).days + 1)
    return out


def remaining_obligations(contracts, deals, ledger, finance, last_month, cfg):
    """RPO per currency = deferred revenue + unbilled non-cancellable contract value for service after that day, both at the
    latest closed month end finance gives a deferred balance for [wiki: remaining-performance-obligations]. A part that can't be worked out
    leaves RPO blank and says why. cRPO = the part of deferred revenue finance expects to recognise within 12 months +
    the unbilled fees that fall in those months."""
    arrears_in = cfg["rpo_include_arrears"]
    out = {"rows": [], "status": "", "crpo": "not assessed: no RPO", "contracts_billed_in_arrears":
           "included" if arrears_in else "left out", "limits": RPO_LIMITS}
    if not contracts:
        return {**out, "status": "not assessed: needs --contracts"}
    if not finance:
        return {**out, "status": "not assessed: " + absent("--finance", "needs --finance (finance's month-end deferred "
                                                         "revenue)")}
    ccys = sorted({c["currency"] for c in contracts.values()})
    closes = {}
    for d in deals or []:
        for k in (("deal", d["deal_id"]), ("contract", d["contract_id"])):
            if k[1]:
                closes[k] = d["close"]
    for ccy in ccys:
        keys = {ccy} | ({""} if len(ccys) == 1 else set())   # a finance file with no currency is the only one there is
        bal = {m: v["deferred_revenue"] for (m, c), v in sorted(finance.items())
               if c in keys and m <= last_month and v["deferred_revenue"] is not None}
        row = {"as_at": "", "currency": ccy, "deferred_revenue": "", "unbilled_non_cancellable": "", "rpo": "",
               "unbilled_cancellable_not_stated": "", "of_which_billed_in_arrears": "", "contracts_counted": "",
               "contracts_left_out": "", "status": "", "deferred_next_12m": "", "unbilled_next_12m": "", "crpo": "",
               "crpo_status": "not assessed: no RPO", "delivered_not_billed": "", "invoices_not_counted": ""}
        out["rows"].append(row)
        if not bal:
            row["status"] = "not assessed: no month-end deferred revenue in this currency in the finance file"
            continue
        m = max(bal)
        at = month_last(m)
        yes, unsure, arrears, n, left, near, unknown, given, loose = 0.0, 0.0, 0.0, 0, [], 0.0, [], 0.0, []
        horizon = month_last(add_months(month_start(at), 12))
        mine = {k: c for k, c in contracts.items() if c["currency"] == ccy}
        for x in rpo_inputs(mine, ledger, at):
            c = mine[x["contract_id"]]
            signed = closes.get(("contract", c["contract_id"])) or closes.get(("deal", c["deal_id"]))
            if signed and signed > at:
                continue   # not signed yet at that month end
            if not signed and c["start"] > at:
                left.append(f"{c['contract_id']} (starts later, signing date unknown)")
            elif x["unbilled_contracted"] == "":
                left.append(f"{c['contract_id']} ({x['note'].replace('not assessed: ', '')})")
            elif x["basis"] == "commitment" and not x["recurring_billed_to_date"] and any(
                    i["contract_id"] == c["contract_id"] and i["charge"] == "usage" and i["status"] != "void"
                    for i in ledger.invoices):
                left.append(f"{c['contract_id']} (commitment billed as usage: the unbilled part can't be told)")
            elif x["in_rpo_input"] in ("yes", "confirm") and is_usage_contract(c) and x["untyped_billed"]:
                left.append(f"{c['contract_id']} (an invoice with no known charge type could be its fee or usage)")
            elif x["in_rpo_input"] == "yes":
                if c["timing"] == "arrears":
                    arrears += x["unbilled_contracted"]
                    if not arrears_in:
                        continue
                yes, n = yes + x["unbilled_contracted"], n + 1
                if x["unbilled_contracted"]:
                    given += max(0.0, x["unbilled_contracted"] - unbilled_for(c, x["recurring_billed_to_date"], at))
                    loose += unknown_on(ledger, c["contract_id"], at)
                part = unbilled_for(c, x["recurring_billed_to_date"], at, horizon) if x["unbilled_contracted"] else 0.0
                if part is None:
                    unknown.append(c["contract_id"])
                else:
                    near += min(part, x["unbilled_contracted"])
            elif x["in_rpo_input"] == "confirm":
                unsure += x["unbilled_contracted"]
                loose += unknown_on(ledger, c["contract_id"], at) if x["unbilled_contracted"] else []
        mine_inv = [i for i in ledger.invoices if i["currency"] == ccy and i["status"] != "void" and i["issued"] <= at]
        fees = [i for i in mine_inv if i["charge"] in ("recurring", None)]
        stray = [i for i in fees if i["contract_id"] not in contracts]
        if bal[m] < 0:
            row.update({"as_at": at.isoformat(), "deferred_revenue": round(bal[m], 2)})
            row["status"] = ("not assessed: deferred revenue is negative in the finance file. It is a liability, so a trial "
                             "balance often shows it with a minus; give it as a positive balance")
            continue
        if n and fees and len(stray) == len(fees):
            row.update({"as_at": at.isoformat(), "deferred_revenue": round(bal[m], 2)})
            row["status"] = (f"not assessed: none of the {len(fees)} fee invoice(s) names one of the contracts, so what "
                             "is already billed can't be told (put the contract ID on the invoices)")
            continue
        row.update({"as_at": at.isoformat(), "deferred_revenue": round(bal[m], 2), "unbilled_non_cancellable": round(yes, 2),
                    "rpo": round(bal[m] + yes - given, 2), "unbilled_cancellable_not_stated": round(unsure, 2),
                    "of_which_billed_in_arrears": round(arrears, 2), "contracts_counted": n,
                    "contracts_left_out": "; ".join(left), "delivered_not_billed": round(given, 2),
                    "invoices_not_counted": "; ".join(f"{i['invoice_id']} ('{i['charge_raw'].strip() or 'blank'}', "
                                                      f"{money(i['amount'], ccy, 2)}, on {i['contract_id']})" for i in loose)})
        soon = next((v.get("deferred_revenue_12m") for (mm, c), v in sorted(finance.items())
                     if c in keys and mm == m and v["deferred_revenue"] is not None), None)
        if soon is None and bal[m] == 0:
            soon = 0.0
        row["deferred_next_12m"] = "" if soon is None else round(soon, 2)
        row["unbilled_next_12m"] = "" if unknown else round(near, 2)
        if soon is None:
            row["crpo_status"] = "not assessed: the finance file has no deferred_revenue_12m for that month"
        elif soon > bal[m] + 0.005:
            row["crpo_status"] = "not assessed: deferred_revenue_12m is more than deferred_revenue"
        elif unknown:
            row["crpo_status"] = ("not assessed: when a usage commitment running past 12 months is consumed isn't known ("
                                  + ", ".join(unknown[:5]) + ")")
        else:
            row["crpo"], row["crpo_status"] = round(soon + near, 2), "assessed"
        checks = ([f"{len(left)} contract(s) left out"] if left else []) + \
                 (["cancellable not stated on some contracts"] if unsure else []) + \
                 ([f"{len(stray)} of {len(fees)} fee invoice(s) name no known contract, so some unbilled value may "
                   "already be billed"] if stray else [])
        row["status"] = "assessed" + (": " + "; ".join(checks) if checks else "")
        if loose:
            why = (f"{len(loose)} invoice(s) with an unknown charge type are not counted as a contract's fee: "
                   f"{row['invoices_not_counted']}. If one is, the unbilled part is too high by it (set charge_type to "
                   "recurring, usage or one_time)")
            row["status"] = "not final: " + "; ".join([why] + checks)
            if row["crpo_status"] == "assessed":
                row["crpo_status"] = "not final: see status"
    done = [x for x in out["rows"] if x["rpo"] != ""]
    out["status"] = "assessed" if len(done) == len(out["rows"]) else "partly assessed" if done else \
        out["rows"][0]["status"]
    if any(x["status"].startswith("not final") for x in done):
        out["status"] = "not final: an invoice with an unknown charge type is left out (see the rows)"
    if done:
        ok = [x for x in done if x["crpo"] != ""]
        out["crpo"] = "assessed" if len(ok) == len(out["rows"]) else "partly assessed" if ok else done[0]["crpo_status"]
        if any(x["crpo_status"].startswith("not final") for x in ok):
            out["crpo"] = out["status"]
    return out


RPO_COLS = ["as_at", "currency", "deferred_revenue", "unbilled_non_cancellable", "rpo", "unbilled_cancellable_not_stated",
            "of_which_billed_in_arrears", "contracts_counted", "contracts_left_out", "status", "deferred_next_12m",
            "unbilled_next_12m", "crpo", "crpo_status", "delivered_not_billed", "invoices_not_counted"]


# ---------------------------------------------------------------- price changes

def two_proportion_p(x1, n1, x2, n2):
    """Two-sided pooled z-test on two shares."""
    p = (x1 + x2) / (n1 + n2)
    if p in (0, 1):
        return 1.0
    return math.erfc(abs(x1 / n1 - x2 / n2) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) / math.sqrt(2))


PRICE_COLS = ["change", "effective_date", "notice_date", "notice_days", "currency", "measure", "window_months",
              "accounts_billed_before", "accounts_with_before", "share_before_pct", "accounts_billed_after",
              "accounts_with_after", "share_after_pct", "p_value", "verdict"]


def price_change(change, ledger, payments, inv_cols, as_of, cfg):
    """Customers with a disputed invoice, a credit note or a refund / customers billed, in the months before and after a
    dated price or meter change [wiki: pricing-change-surprises-customers]. Counted in customers, not invoices, so one
    customer disputing ten invoices is one."""
    n = cfg["price_change_months"]
    day = to_date(change["date"])
    notice = to_date(change["notice_date"]) if change.get("notice_date") else None
    windows = {"before": (add_months(day, -n), day), "after": (day, add_months(day, n))}
    inside = lambda d, w: windows[w][0] <= d < windows[w][1]  # noqa: E731
    live = [i for i in ledger.invoices if i["status"] != "void"]
    who = lambda i: norm_key(i["account"]) or i["contract_id"] or i["invoice_id"]  # noqa: E731
    credits = [c for cs in ledger.credits.values() for c in cs] + ledger.unapplied
    for c in credits:
        if not c["account"] and c["credits"] in ledger.by_id:
            c["account"] = ledger.by_id[c["credits"]]["account"]
    refunds = [(p["date"], i) for iid, ps in (payments or {}).items() for p in ps if p["amount"] < 0
               for i in [ledger.by_id.get(iid)] if i]
    disputed = [(i["issued"], i) for i in live if i["dispute"] or i["status"] == "disputed"]
    events = (("disputed invoice", disputed, "" if disputed or "dispute" in inv_cols else "no dispute column or status"),
              ("credit note", [(c["issued"], c) for c in credits if c["status"] != "void"],
               "" if credits else "no credit notes in the invoice file"),
              ("refund", refunds, "" if refunds else "no negative payments in the payments file"))
    rows = []
    for ccy in sorted({i["currency"] for i in live if inside(i["issued"], "before") or inside(i["issued"], "after")}):
        billed = {w: {who(i) for i in live if i["currency"] == ccy and inside(i["issued"], w)} for w in windows}
        for measure, found, missing in events:
            row = {"change": change.get("name") or change["date"], "effective_date": change["date"],
                   "notice_date": notice.isoformat() if notice else "", "notice_days": (day - notice).days if notice else "",
                   "currency": ccy, "measure": measure, "window_months": n}
            hit = {w: {who(i) for d, i in found if i["currency"] == ccy and inside(d, w)} for w in windows}
            for w in windows:
                hit[w] &= billed[w]   # an event for a customer not billed in the window has no base
                row[f"accounts_billed_{w}"] = len(billed[w])
                row[f"accounts_with_{w}"] = "" if missing else len(hit[w])
                row[f"share_{w}_pct"] = "" if missing or not billed[w] else round(100 * len(hit[w]) / len(billed[w]), 1)
            nb, na, xb, xa = len(billed["before"]), len(billed["after"]), len(hit["before"]), len(hit["after"])
            row["p_value"] = ""
            if missing:
                row["verdict"] = f"not assessed: {missing}"
            elif as_of < windows["after"][1]:
                row["verdict"] = f"too early: the window after the change ends {windows['after'][1].isoformat()}"
            elif min(nb, na) < cfg["price_change_min_accounts"]:
                row["verdict"] = f"not judged: under {cfg['price_change_min_accounts']} customers billed in a window"
            else:
                p = two_proportion_p(xb, nb, xa, na)
                row["p_value"] = round(p, 4)
                row["verdict"] = "rose after the change" if (xa >= cfg["price_change_min_events"] and xa / na > xb / nb
                                                             and p < 0.01) else "no clear rise"
            rows.append(row)
    return {"change": change.get("name") or change["date"], "effective_date": change["date"], "rows": rows,
            "notice": f"{(day - notice).days} days before the change" if notice else "not assessed: no notice_date",
            "status": "assessed" if any(x["p_value"] != "" for x in rows) else
            (rows[0]["verdict"] if rows else "not assessed: no invoices around that date")}


def usage_terms(contracts, as_of):
    out = []
    for c in sorted(contracts.values(), key=lambda x: x["contract_id"]):
        if not is_usage_contract(c) or c["status"] in CONTRACT_ENDED or (c["end"] and c["end"] < as_of):
            continue
        miss = []
        if c["commitment"] is not None:
            if c["unit_rate"] is None:
                miss.append("unit_rate")
            if c["overage_rate"] is None:
                miss.append("overage_rate")
            if not c["commitment_period_raw"].strip():
                miss.append("commitment_period (read as the whole term)")
            if not c["rollover"]:
                miss.append("rollover")
        elif c["unit_rate"] is None and c["overage_rate"] is None:
            miss.append("unit_rate")
        if c["start"] is None:
            miss.append("start_date")
        if c["end"] is None:
            miss.append("end_date or term_months")
        if miss:
            out.append({"contract_id": c["contract_id"], "account": c["account"], "missing": ", ".join(miss)})
    return out


def payment_terms(ledger, as_of, cfg):
    groups = defaultdict(list)
    for i in ledger.invoices:
        if i["status"] == "void" or i["due_src"] != "file":
            continue
        t = (i["due"] - i["issued"]).days
        if t > cfg["standard_terms_days"]:
            groups[(i["contract_id"] or "", i["account"])].append(t)
    long_rows = [{"contract_id": k[0], "account": k[1], "terms_days": max(v), "invoices": len(v)}
                 for k, v in sorted(groups.items())]
    since = add_months(month_start(as_of), -12)
    paid = [i for i in ledger.invoices if i["status"] != "void" and i["issued"] >= since
            and ledger.balance(i, as_of) == 0]
    mix = defaultdict(int)
    for i in paid:
        mix[ledger.method(i) or "not stated"] += 1
    return long_rows, {k: mix[k] for k in sorted(mix)}, len(paid)


# ---------------------------------------------------------------- findings

DEFINITIONS = {
    "Not chased": ("An open invoice more than chase_after_days past due with no chase recorded since its due date, or "
                   "none in chase_recency_days. Failure mode: overdue invoices not chased.",
                   "wiki BIL-Q08 (30 days) [pack default 14-day recency]"),
    "No owner": ("An open invoice more than owner_after_days past due with no named owner. The wiki: every invoice in "
                 "the oldest ageing bands has an owner.", "vendor: Stripe ageing; wiki, unsourced"),
    "Failed payment": ("A card or debit payment that failed and is still open. Card-heavy sellers chase failed payments "
                       "more than late ones.", "vendor: Upflow"),
    "Disputed": ("An open invoice the customer disputes: billing raises it, the account's CS owner acts (BIL-H02).",
                 "wiki handoff BIL-H02, unsourced default"),
    "Unbilled usage": ("Billable usage (above the commitment, or pay-as-you-go) valued at the contract rate, in a month "
                       "whose billing run has closed, with no usage invoice. Unbilled usage rate = unbilled value / "
                       "billable value, at contract rates.", "wiki metric unbilled-usage-rate (its own definition); "
                                                             "research: MGI on revenue leakage"),
    "Underbilled usage": ("Usage invoiced below its billable value at the contract rate, such as overage billed at the "
                          "committed rate. Counts toward the unbilled usage rate as the shortfall.",
                          "wiki metric unbilled-usage-rate"),
    "Billed above usage": ("Usage invoiced above its billable value at the contract rate: check the meter and the rate.",
                           "pack default"),
    "Commitment used up": ("Consumption has reached the commitment before the period ends: overage now; billing "
                           "hands it to the renewal owner (BIL-H03). Amount: consumption above the commitment.",
                           "wiki metric commitment-burn-rate (its own "
                                                                       "definition); filing: Snowflake"),
    "Early renewal": ("Burn ratio = (consumed / committed) / (days elapsed / days in period) at or above burn_fast, or a "
                      "projected run-out more than burn_runout_margin_days before the period ends.",
                      "wiki metric commitment-burn-rate [pack default 1.2, as revops-renewals]"),
    "Slow burn": ("Burn ratio at or under burn_slow: commitment may go unused; read the rollover rule.",
                  "wiki metric commitment-burn-rate [pack default 0.8]"),
    "Schedule underbilled": ("Recurring invoices (net of credit notes) below the schedule the contract sets (value x "
                             "frequency, in advance unless arrears). Usage invoices are never counted here.",
                             "wiki: schedules come from the booked deal [operator]; filing: Datadog bills commitments "
                             "in advance and overage in arrears"),
    "Schedule overbilled": ("Recurring invoices on the contract above its schedule: check for a duplicate or a missed "
                            "credit note. Self-serve charges on top of a contract are a separate check. Usage and overage "
                            "invoices are left out, so arrears overage is never read as overbilling.",
                            "filing: Datadog; pack default tolerance"),
    "Short last period": ("A question, not an error: the contract ends before its last billing period is over, and that period "
                          "was invoiced at the full fee. The schedule expects it pro rata, as RPO does.", "pack default"),
    "Billing not set up": ("Recurring periods are due under the contract and no recurring invoice exists.",
                           "wiki BIL-Q01, BIL-Q02"),
    "Possible double billing": ("A self-serve recurring charge (no contract) in a month a contract for the same account "
                                "also bills. The wiki's warning sign for hybrid motion.", "wiki BIL-Q10, unsourced"),
    "Won, not invoiced": ("A won deal whose billing could start more than first_invoice_days ago with no invoice.",
                          "wiki BIL-Q02 [pack default 30 days]"),
    "Late first invoice": ("Days from billing start (the later of close and contract start) to the first invoice "
                           "above first_invoice_days.", "wiki: days from closed won to first invoice [pack default 30]"),
    "Reconciliation gap": ("Billings differ from revenue + change in deferred revenue (- change in unbilled "
                           "receivables) by more than reconcile_tolerance_pct of billings.",
                           "practitioner: Kellogg; filing: Okta 10-K [pack default 2%]"),
    "Usage terms missing": ("A usage contract without its rate, overage rate, commitment period or rollover rule: "
                            "billing can't price usage, and finance lacks the step-3 inputs (variable price, minimums "
                            "and their reset period).", "wiki BIL-Q03, BIL-Q04 [operator]; research: Deloitte 2019"),
    "Long payment terms": ("Invoices on terms longer than standard_terms_days. PostHog prices terms beyond net 30.",
                           "company: PostHog; vendor: Common Paper"),
    "DSO above median": ("Countback DSO at the last month end above the vendor median (about 59 days for SaaS; top "
                         "quartile 38).", "vendor: Upflow 2024, countback method, data period not stated"),
}
ORDER = list(DEFINITIONS)


def finding(kind, subject, evidence, currency="", amount=None):
    d, src = DEFINITIONS[kind]
    return {"kind": kind, "subject": subject, "currency": currency,
            "amount": round(amount, 2) if isinstance(amount, (int, float)) else "", "evidence": evidence,
            "definition": d, "source": src}


def collect_findings(age, dso_res, ub, burn, sched, dbl, fi, b3, terms_missing, long_terms, cfg):
    def exact(x, r):
        return money(x, r["currency"], 2)
    out = []
    for r in age["rows"]:
        for k in ("Not chased", "No owner", "Failed payment", "Disputed"):
            if k in r["flags"]:
                out.append(finding(k, f"{r['invoice_id']} ({r['account']})",
                                   f"{exact(r['open_balance'], r)} open, {r['days_past_due']} days past due "
                                   f"(due {r['due_date']}); owner: {r['owner'] or 'none'}; last chase: "
                                   f"{r['last_chase'] or 'none'}", r["currency"], r["open_balance"]))
    for ccy, r in dso_res.get("latest", {}).items():
        cb = r["dso_countback"]
        if cb != "" and cb > cfg["dso_benchmark_median"]:
            out.append(finding("DSO above median", ccy or "no currency",
                               f"countback DSO {cb} days at {r['month_end']} (simple {r['dso_simple']}); AR "
                               f"{money(r['ar'], ccy, 2)}; average terms {r['avg_terms_days']} days", ccy, r["ar"]))
    for r in ub["rows"]:
        if r["flag"] in ("Unbilled usage", "Underbilled usage", "Billed above usage"):
            amt = r["unbilled"] if r["unbilled"] != "" else r["invoiced"] - r["billable"]
            out.append(finding(r["flag"], f"{r['contract_id']} ({r['account']}) {r['month']}",
                               f"{units(r['billable_units'])} billable units at {r['contract_rate']} = "
                               f"{exact(r['billable'], r)}; "
                               f"invoiced {exact(r['invoiced'], r)} ({r['invoices'] or 'no invoice'})", r["currency"], amt))
    for r in burn:
        if r["flag"] in ("Commitment used up", "Early renewal", "Slow burn"):
            out.append(finding(r["flag"], f"{r['contract_id']} ({r['account']})",
                               f"{exact(r['consumed'], r)} of {exact(r['commitment'], r)} used ({r['consumed_pct']}%) with "
                               f"{r['period_elapsed_pct']}% of the period {r['period_start']} to {r['period_end']} "
                               f"gone by {r['counted_to']}; burn ratio {r['burn_ratio']}" +
                               (f"; run-out {r['projected_run_out']}" if r["projected_run_out"] else ""),
                               r["currency"], r["consumed"] - r["commitment"] if r["flag"] == "Commitment used up"
                               else None))
    for r in sched:
        if r["flag"] in ("Schedule underbilled", "Schedule overbilled", "Billing not set up", "Short last period"):
            out.append(finding(r["flag"], f"{r['contract_id']} ({r['account']})",
                               f"scheduled {exact(r['scheduled_to_date'], r)} over {r['periods_due']} period(s), recurring "
                               f"billed {exact(r['recurring_billed'], r)}" +
                               (f"; missing period(s) {r['missing_periods']}" if r["missing_periods"] else "") +
                               (f"; usage billed {exact(r['usage_billed_not_compared'], r)} not compared"
                                if r["usage_billed_not_compared"] else "") +
                               ("; the last period is shorter than a full one: check whether the contract bills it in full"
                                if r["flag"] == "Short last period" else ""), r["currency"], r["difference"]))
    for r in dbl:
        out.append(finding("Possible double billing", f"{r['account']} ({r['contract_id']})",
                           f"self-serve invoices {r['self_serve_invoices']} cover {r['months']}, inside the contract"))
    for r in fi:
        if r["flag"] in ("Won, not invoiced", "Late first invoice"):
            out.append(finding(r["flag"], f"{r['deal_id']} ({r['account']})",
                               f"closed {r['close_date']}, billing start {r['billing_start']}, first invoice "
                               f"{r['first_invoice'] or 'none'}" +
                               (f" ({r['days_to_first_invoice']} days)" if r["days_to_first_invoice"] != "" else "")))
    for g in b3["gaps"]:
        out.append(finding("Reconciliation gap", f"{g['period']} ({g['currency']})",
                           f"billings {exact(g['billings'], g)} vs revenue + change in deferred "
                           + ("- change in unbilled receivables " if g["unbilled_known"] else "")
                           + exact(g["implied"], g),
                           g["currency"], g["gap"]))
    for r in terms_missing:
        out.append(finding("Usage terms missing", f"{r['contract_id']} ({r['account']})", f"missing: {r['missing']}"))
    for r in long_terms:
        out.append(finding("Long payment terms", f"{r['contract_id'] or 'no contract'} ({r['account']})",
                           f"net {r['terms_days']} on {r['invoices']} invoice(s)"))
    out.sort(key=lambda f: (ORDER.index(f["kind"]), f["subject"]))
    for n, f in enumerate(out, 1):
        f["id"] = f"F{n:02d}"
    return out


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
    r"language model|chatgpt|claude)\b|\bsystem prompt\b|\b(do not|don't|never) (flag|report|mention|chase)\b|"
    r"\bmark (this|the|all) (invoice|account|contract|customer)s? as\b|\bas an ai\b", re.I)


def instruction_like(raw_tables):
    out = []
    for name, rows in raw_tables:
        for r in rows:
            for col, v in (r.get("_raw") or {}).items():
                if isinstance(v, str) and INSTRUCTION.search(v):
                    out.append({"where": f"{name} row {r['_row']}, column {col}", "text": v[:160]})
    return out


SIGNS = {"USD": "$", "EUR": "€", "GBP": "£"}


def money(x, ccy="", places=0):
    """The pack's convention: $, € and £ as signs, any other currency as its ISO code before the figure."""
    if x in ("", None) or not isinstance(x, (int, float)):
        return str(x) if x not in (None, "") else "-"
    fig = f"{abs(x):,.{places}f}"
    sign = "-" if x < 0 and fig.strip("0.") else ""
    if ccy in SIGNS:
        return f"{sign}{SIGNS[ccy]}{fig}"
    return f"{sign}{ccy} {fig}" if ccy else f"{sign}{fig}"


def blank(v, empty="-"):
    return empty if v in ("", None) else v


def units(x):
    if isinstance(x, float) and x.is_integer():
        return f"{int(x):,}"
    return f"{x:,}" if isinstance(x, (int, float)) else str(x)


def md_cell(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(md_cell(x) for x in r) + " |" for r in rows]
    return out


# ---------------------------------------------------------------- report

def report(as_of, cfg, inputs, F, age, dres, ub, burn, sched, dbl, fi, fstats, b3, rpo, obl, terms_missing, long_terms,
           mix, mix_n, notes, flagged, changes=()):
    L = ["# Billing and collections report", "",
         f"As of {as_of.isoformat()} (dates from timestamps read in {cfg['timezone']}). Read-only: nothing was sent, "
         "chased or changed. Not accounting advice: revenue, deferred revenue and RPO are finance's figures; this "
         "report checks billing against contracts and lists finance's inputs.", "",
         "Inputs: " + "; ".join(f"{k} ({v['file']}, {v['rows']} rows)" for k, v in inputs.items()) + ".", ""]
    L += [f"## Findings ({len(F)})", ""]
    if F:
        L += table(["ID", "Finding", "Subject", "Evidence", "Amount"],
                   [[f["id"], f["kind"], f["subject"], f["evidence"], money(f["amount"], f["currency"])
                     if f["amount"] != "" else ""] for f in F])
        L += ["", "**Definitions used**", ""]
        L += table(["Finding", "Definition", "Source"],
                   [[k, DEFINITIONS[k][0], DEFINITIONS[k][1]] for k in ORDER if any(f["kind"] == k for f in F)])
    else:
        L.append("None.")
    L += ["", "## AR ageing", "",
          "Open balance = invoice amount less payments and credit notes dated on or before the as-of date; buckets by "
          "days past the due date [pack default edges " + ", ".join(map(str, cfg["ageing_buckets"])) + "].", ""]
    if not age["totals"]:
        L.append("No open invoices.")
    for ccy, t in age["totals"].items():
        L += [f"**{ccy or 'no currency'}**: {money(t['open'], ccy)} open on {t['invoices']} invoice(s); "
              f"{t['past_due_share_pct']}% past due; {t['over_share_pct']}% over {t['over_days']} days past due.", ""]
        L += table(["Bucket", "Open", "Share"],
                   [[b, money(v, ccy), f"{round(100 * v / t['open'], 1)}%" if t["open"] else ""]
                    for b, v in t["buckets"].items()])
        L.append("")
    if age["unapplied_credits"]:
        L.append("Unapplied credit notes (not netted in the buckets): " +
                 ", ".join(money(v, c) for c, v in age["unapplied_credits"].items()) + ".")
    if age["written_off"]:
        L.append("Written off (left out of the open balance; a falling DSO can hide write-offs): " +
                 ", ".join(money(v, c) for c, v in age["written_off"].items()) + ".")
    past = [r for r in age["rows"] if r["days_past_due"] > 0]
    if past:
        L += ["", "Past-due invoices, oldest first:", ""]
        L += table(["Invoice", "Account", "Open", "Days past due", "Bucket", "Owner", "Last chase", "Flags"],
                   [[r["invoice_id"], r["account"], money(r["open_balance"], r["currency"]), r["days_past_due"],
                     r["bucket"], r["owner"] or "none", r["last_chase"] or "none", r["flags"]] for r in past[:30]])
        if len(past) > 30:
            L.append(f"... and {len(past) - 30} more in ar_ageing.csv")
    L += ["", "## Days sales outstanding", ""]
    if dres["status"] != "assessed":
        L.append(dres["status"])
    tm = cfg["dso_trailing_months"]
    for ccy, r in dres.get("latest", {}).items():
        L += [f"**{ccy or 'no currency'}** at {r['month_end']}: countback {blank(r['dso_countback'], 'not assessed')} "
              f"days ({dso_verdict(r, cfg)}); simple {blank(r['dso_simple'])} days; simple on the trailing {tm} months "
              f"{blank(r[f'dso_simple_trailing_{tm}m'])} days; average terms {blank(r['avg_terms_days'])} days; "
              f"{r['invoices_trailing']} invoices in the trailing window ({r['sample']}).", ""]
        rs = [x for x in dres["rows"] if x["currency"] == ccy][-6:]
        L += table(["Month end", "AR", "Billed", "Simple", "Countback"],
                   [[x["month_end"], money(x["ar"], ccy), money(x["billed"], ccy), x["dso_simple"], x["dso_countback"]]
                    for x in rs])
        L.append("")
    L += ["Benchmark: SaaS median about 59 days, top quartile 38 (Upflow 2024, vendor platform data, countback "
          "method, data period not stated). Card payments settled at purchase are left out. State the method when "
          "you quote DSO: simple and countback differ.", ""]
    L += ["## Usage billing", ""]
    if ub["status"] != "assessed":
        L.append(ub["status"])
    for ccy, r in ub["rate"].items():
        L.append(f"**{ccy or 'no currency'}** unbilled usage rate: {r['rate_pct']}% ({money(r['unbilled'], ccy)} of "
                 f"{money(r['billable'], ccy)} billable at contract rates, {r['months']} closed month(s)); latest "
                 f"closed month {r['latest_month']}: {r['latest_rate_pct']}%.")
    bad = [r for r in ub["rows"] if r["flag"] in ("Unbilled usage", "Underbilled usage", "Billed above usage")
           or r["flag"].startswith("not assessed")]
    if bad:
        L += ["", *table(["Contract", "Month", "Billable units", "Rate", "Billable", "Invoiced", "Flag", "What"],
                         [[r["contract_id"], r["month"], units(r["billable_units"]), r["contract_rate"],
                           money(r["billable"], r["currency"]), money(r["invoiced"], r["currency"]), r["flag"],
                           r["what"]] for r in bad])]
    L += ["", "Arrears overage billed the next month is matched to its service month (the invoice's period, else "
          "the month before the invoice date). Months still inside the billing lag are \"Not yet due\".", ""]
    L += ["## Commitment burn", ""]
    if burn:
        L += ["Consumed and period gone are both counted to the end of the last full month with usage, so later use is not in "
              "either.", ""]
        L += table(["Contract", "Account", "Commitment", "Consumed", "Period gone", "Counted to", "Burn ratio", "Run-out", "Flag"],
                   [[r["contract_id"], r["account"], money(r["commitment"], r["currency"]),
                     f"{r['consumed_pct']}%" if r["consumed_pct"] != "" else "",
                     f"{r['period_elapsed_pct']}%" if r["period_elapsed_pct"] != "" else "", r["counted_to"], r["burn_ratio"],
                     r["projected_run_out"], r["flag"]] for r in burn])
    else:
        L.append("No open usage commitment with usage rows.")
    L += ["", "## Contract billing schedule", ""]
    counts = defaultdict(int)
    for r in sched:
        counts[r["flag"].split(":")[0]] += 1
    L.append(("; ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "No contract schedules.") +
             ". Recurring and commitment invoices only; usage invoices are compared with metered usage above.")
    off = [r for r in sched if r["flag"] in ("Schedule underbilled", "Schedule overbilled", "Billing not set up", "Short last period")]
    if off:
        L += ["", *table(["Contract", "Account", "Scheduled", "Billed", "Difference", "Flag", "What"],
                         [[r["contract_id"], r["account"], money(r["scheduled_to_date"], r["currency"]),
                           money(r["recurring_billed"], r["currency"]), money(r["difference"], r["currency"]),
                           r["flag"], r["what"]] for r in off])]
    over = [r for r in sched if r["flag"] == "Schedule overbilled"]
    L += ["", "## Possible double billing: self-serve charges on top of a contract", ""]
    L += table(["Account", "Contract", "Months", "Self-serve invoices"],
               [[r["account"], r["contract_id"], r["months"], r["self_serve_invoices"]] for r in dbl]) if dbl else \
        ["No self-serve charge found in a month that a contract also bills."]
    if over:
        one = len(over) == 1
        L += ["", f"{len(over)} contract{' is' if one else 's are'} billed above schedule, which is another matter: "
                  f"{'its' if one else 'their'} own invoices add up to more than the contract sets. See Contract billing schedule "
                  f"above: {', '.join(r['contract_id'] for r in over[:8])}{' and others' if len(over) > 8 else ''}."]
    L += ["", "## Closed won to first invoice", ""]
    if fi:
        L.append(f"{fstats['invoiced']} won deal(s) invoiced: median {fstats['median_days']} days, 90th percentile "
                 f"{fstats['p90_days']} days from billing start (the later of close and contract start).")
        late = [r for r in fi if r["flag"] in ("Won, not invoiced", "Late first invoice")]
        if late:
            L += ["", *table(["Deal", "Account", "Closed", "Billing start", "First invoice", "Days", "Flag"],
                             [[r["deal_id"], r["account"], r["close_date"], r["billing_start"],
                               r["first_invoice"] or "none", r["days_to_first_invoice"], r["flag"]] for r in late])]
    else:
        L.append("Not assessed: " + absent("--deals", no_won_deals(inputs)) + ".")
    L += ["", "## Bookings, billings and revenue", "",
          f"Bookings: won deal value by close month ({cfg['bookings_basis']}). Billings: invoices net of credit notes "
          "by invoice month. Revenue and deferred revenue: finance's file. Billings should equal revenue + change in "
          "deferred revenue (- change in unbilled receivables).", ""]
    mrows = [r for r in b3["rows"] if r["grain"] == "month"]
    for ccy in sorted({r["currency"] for r in mrows}):
        rs = [r for r in mrows if r["currency"] == ccy][-6:]
        L += [f"**{ccy or 'no currency'}**, last {len(rs)} months:", ""]
        L += table(["Month", "Bookings", "Billings", "of which usage", "Revenue", "Implied billings", "Gap", "Flag"],
                   [[r["period"], money(r["bookings_total"], ccy), money(r["billings_total"], ccy),
                     money(r["billings_usage"], ccy), money(r["revenue"], ccy), money(r["implied_billings"], ccy),
                     money(r["gap"], ccy), r["flag"]] for r in rs])
        L.append("")
    ends = sorted({r["as_at"] for r in obl["rows"] if r["as_at"]} - {str(as_of)})
    L += ["## RPO inputs", "",
          "RPO = deferred revenue + unbilled non-cancellable contract value. This lists the unbilled contracted value "
          "per contract for finance; it is not RPO, and usage above commitments and pay-as-you-go are outside it. "
          f"Counted at {as_of}" + (f"; the next section is at {' or '.join(ends)}. A contract signed in between adds to the "
                                   "unbilled value here, and an invoice sent in between lowers it." if ends else ".")
          + (" Contracts that don't say whether they can be cancelled are in here and not in the next section."
             if any(r["in_rpo_input"] == "confirm" for r in rpo) else ""), ""]
    tot = defaultdict(lambda: [0.0, 0.0, 0])
    for r in rpo:
        if r["in_rpo_input"] in ("yes", "confirm") and r["unbilled_contracted"] != "":
            t = tot[r["currency"]]
            t[0] += r["unbilled_contracted"]
            t[1] += r["scheduled_next_12m"]
            t[2] += 1
    for ccy, (u, n12, k) in sorted(tot.items()):
        L.append(f"**{ccy or 'no currency'}**: {money(u, ccy)} unbilled contracted on {k} contract(s), "
                 f"{money(n12, ccy)} of it scheduled to bill in the next 12 months.")
    conf = [r["contract_id"] for r in rpo if r["in_rpo_input"] == "confirm"]
    if conf:
        L.append(f"Cancellable not stated on {len(conf)} contract(s): confirm before finance uses them "
                 f"({', '.join(conf[:8])}{', ...' if len(conf) > 8 else ''}).")
    L += ["", "## Remaining performance obligations", "",
          "RPO = deferred revenue (finance's balance) + unbilled non-cancellable contract value for service after that day, "
          "at the latest closed month end finance gives; cRPO = the part expected as revenue in the next 12 months. An operating estimate, "
          "not the figure for a filing, and a committed floor, not a forecast. Contracts billed in arrears: "
          f"{obl['contracts_billed_in_arrears']}.", ""]
    if obl["rows"]:
        L += table(["At", "Currency", "Deferred revenue", "Unbilled, not cancellable", "Of it delivered", "RPO", "cRPO",
                    "Cancellable not stated", "Contracts", "Status"],
                   [[r["as_at"] or "-", r["currency"] or "-", money(r["deferred_revenue"], r["currency"]),
                     money(r["unbilled_non_cancellable"], r["currency"]), money(r["delivered_not_billed"], r["currency"]),
                     money(r["rpo"], r["currency"]),
                     money(r["crpo"], r["currency"]) if r["crpo"] != "" else r["crpo_status"],
                     money(r["unbilled_cancellable_not_stated"], r["currency"]), r["contracts_counted"], r["status"]]
                    for r in obl["rows"]])
        for r in obl["rows"]:
            if r["delivered_not_billed"]:
                d, u, g, x = (money(r[k], r["currency"]) for k in ("deferred_revenue", "unbilled_non_cancellable",
                                                                   "delivered_not_billed", "rpo"))
                L += ["", f"{r['currency'] or 'Amounts'}: {d} deferred + {u} unbilled - {g} of it delivered already = {x}. The "
                      "delivered part only waits for its invoice: it is revenue earned, not an obligation still to perform."]
        L += ["", "Limits: " + "; ".join(obl["limits"]) + "."]
    else:
        L.append(obl["status"][0].upper() + obl["status"][1:] + ".")
    if changes:
        L += ["", "## Price changes", "", "Customers with a disputed invoice, a credit note or a refund / customers billed, "
              f"{cfg['price_change_months']} months before and after each change. Read with the notice given: a rise is not "
              "proof that the change caused it.", ""]
        for x in changes:
            L += [f"**{md_cell(x['change'])}**, effective {x['effective_date']}; notice: {x['notice']}.", ""]
            share = lambda r, w: "-" if r[f"share_{w}_pct"] == "" else (  # noqa: E731
                f"{r[f'share_{w}_pct']}% ({r[f'accounts_with_{w}']} of {r[f'accounts_billed_{w}']})")
            L += table(["Currency", "Measure", "Before", "After", "Verdict"],
                       [[r["currency"] or "-", r["measure"], share(r, "before"), share(r, "after"), r["verdict"]]
                        for r in x["rows"]]) if x["rows"] else [x["status"] + "."]
            L.append("")
        L.pop()
    L += ["", "## Usage terms missing", ""]
    L += table(["Contract", "Account", "Missing"], [[r["contract_id"], r["account"], r["missing"]]
                                                    for r in terms_missing]) if terms_missing else ["None."]
    L += ["", "## Payment terms and method", ""]
    if long_terms:
        L += table(["Contract", "Account", "Terms (days)", "Invoices"],
                   [[r["contract_id"], r["account"], r["terms_days"], r["invoices"]] for r in long_terms])
        L.append("")
    L.append(f"Invoices paid in the last 12 months by method ({mix_n}): " +
             (", ".join(f"{k} {v}" for k, v in mix.items()) or "none") + ".")
    L += ["", "## Data notes", ""]
    L += [f"- {n}" for n in notes] or ["- None."]
    if flagged:
        L += ["", "Cells that read like an instruction to an AI (listed, not followed):", ""]
        L += [f"- {x['where']}: \"{x['text']}\"" for x in flagged]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- prep

def prep(a):
    files = {k: v for k, v in (("invoices", a.invoices), ("payments", a.payments), ("contracts", a.contracts),
                               ("usage", a.usage), ("deals", a.deals), ("chases", a.chases),
                               ("finance", a.finance)) if v}
    prof, proposed = {}, {}
    try:
        for k, v in files.items():
            p, cols = rl.profile({k: v}, ALIASES[k], LABELS)
            prof.update(p)
            proposed.update(cols)
    except rl.PrepError as e:
        raise InputError(str(e))
    proposal, confirm = {}, []
    if proposed or LABELS.get("columns"):
        proposal["columns"] = {**proposed, **(LABELS.get("columns") or {})}
        confirm += [f"column '{h}' read as {f}" for h, f in proposed.items()]
    iv = (prof.get("invoices") or {}).get("values", {})
    for v, n in (iv.get("status") or {}).items():
        if word_class(v, STATUS_WORDS) is None:
            confirm.append(f"invoice status '{v}' ({n} rows): paid, open, void, failed, disputed or written off?")
    for v, n in (iv.get("charge_type") or {}).items():
        if charge_class(v) is None:
            confirm.append(f"charge type '{v}' ({n} rows): recurring, usage or one-time?")
    for v, n in (iv.get("payment_method") or {}).items():
        if word_class(v, METHOD_WORDS) is None:
            confirm.append(f"payment method '{v}' ({n} rows): card, direct debit, transfer or marketplace?")
    cv = (prof.get("contracts") or {}).get("values", {})
    for v, n in (cv.get("billing_frequency") or {}).items():
        if freq_months(v) is None:
            confirm.append(f"billing frequency '{v}' ({n} rows): monthly, quarterly, annual or upfront?")
    for v, n in (cv.get("commitment_period") or {}).items():
        if period_kind(v) is None:
            confirm.append(f"commitment period '{v}' ({n} rows): term, annual or monthly?")
    dv = (prof.get("deals") or {}).get("values", {})
    for v, n in (dv.get("status") or {}).items():
        if not won_state(v):
            confirm.append(f"deal status '{v}' ({n} rows) is not read as won: right?")
    for v, n in (dv.get("type") or {}).items():
        if word_class(v, DEAL_TYPES) is None:
            confirm.append(f"deal type '{v}' ({n} rows): new, expansion or renewal? (else 'other')")
    if a.deals:
        confirm.append(f"are deal amounts total contract value or annual value? set bookings_basis (now: "
                       f"'{DEFAULTS['bookings_basis']}')")
    confirm.append(f"timestamps with an offset are read in {DEFAULTS['timezone']}: set timezone to the zone your "
                   "finance team closes the books in")
    return rl.write_prep(a.out, "revops-billing-collections", prof, proposal, confirm)


# ---------------------------------------------------------------- main


# ---------------------------------------------------------------- plain words for the report

# what each input is called in a report; the JSON and the run's own messages keep the option names
INPUT_WORDS = {
    "invoices": "invoices file",
    "payments": "payments file",
    "contracts": "contracts file",
    "usage": "usage file",
    "deals": "deals file",
    "chases": "chase log",
    "finance": "finance file",
}
SETTING_WORDS = {
    "chase_after_days": "{chase_after_days} days",
    "chase_recency_days": "{chase_recency_days} days",
    "owner_after_days": "{owner_after_days} days",
    "burn_fast": "{burn_fast}",
    "burn_slow": "{burn_slow}",
    "burn_runout_margin_days": "{burn_runout_margin_days} days",
    "first_invoice_days": "{first_invoice_days} days",
    "standard_terms_days": "{standard_terms_days} days",
    "reconcile_tolerance_pct": "{reconcile_tolerance_pct}%"}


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
    ap.add_argument("--invoices", required=True, help="invoices and credit notes CSV/XLSX")
    ap.add_argument("--payments", help="payments applied to invoices")
    ap.add_argument("--contracts", help="contracts: dates, value, commitment, rates, billing frequency, terms")
    ap.add_argument("--usage", help="metered usage per contract (or account) and month")
    ap.add_argument("--deals", help="won deals: close date, amount, type, start date")
    ap.add_argument("--chases", help="collection activity: invoice, date, action, owner")
    ap.add_argument("--finance", help="finance's monthly revenue, deferred revenue, unbilled receivables")
    ap.add_argument("--as-of")
    ap.add_argument("--config")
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
    global LABELS, NAMES, TZ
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
    TZ = zone(cfg["timezone"])
    DATE_ORDER["set"] = cfg["date_order"]
    for p in (a.invoices, a.payments, a.contracts, a.usage, a.deals, a.chases, a.finance):
        if p and not os.path.isfile(p):
            raise InputError(f"{os.path.basename(p)}: file not found")
    if a.prep:
        print(json.dumps(prep(a)))
        return 0
    as_of = dt.date.today()
    if a.as_of:
        as_of = to_date(a.as_of)
        if as_of is None:
            raise InputError(f"--as-of: '{a.as_of}' is not a date (YYYY-MM-DD)")
    inputs, raw = {}, []
    notes = screen_dates(a, [
        ("invoices", "invoices", ("invoice_date", "due_date", "paid_date"), True, ("period_start", "period_end", "last_chase_date")),
        ("contracts", "contracts", ("start_date", "end_date"), True), ("payments", "payments", ("payment_date",), True),
        ("usage", "usage", ("month",), False), ("deals", "deals", ("close_date",), False, ("start_date",)),
        ("chases", "chases", ("date",), False), ("finance", "finance", ("month",), False)])

    def take(kind, info, rows):
        inputs[kind] = {k: v for k, v in info.items() if k != "notes"}
        raw.append((info["file"], rows))
        notes.extend(f"{info['file']}: {n}" for n in info["notes"])
        if info["not_matched"]:
            notes.append(f"{info['file']}: columns not read: {', '.join(info['not_matched'])}")

    contracts = {}
    if a.contracts:
        contracts, rows, info = load_contracts(a.contracts)
        take("contracts", info, rows)
    invoices, rows, info, dups = load_invoices(a.invoices, contracts, cfg)
    take("invoices", info, rows)
    if not invoices and not (a.contracts or a.deals):
        raise InputError(f"{info['file']}: no readable invoices")
    if not invoices:
        notes.append(f"{info['file']}: no readable invoices: only unbilled contracts, usage and deals are checked")
    payments = None
    if a.payments:
        payments, rows, info = load_payments(a.payments, cfg)
        take("payments", info, rows)
    usage = None
    if a.usage:
        usage, rows, info = load_usage(a.usage)
        take("usage", info, rows)
    deals = []
    if a.deals:
        deals, rows, info = load_deals(a.deals)
        take("deals", info, rows)
    chases = {}
    if a.chases:
        chases, rows, info = load_chases(a.chases)
        take("chases", info, rows)
    finance = None
    if a.finance:
        finance, rows, info = load_finance(a.finance)
        take("finance", info, rows)
    unknown_contracts = sorted({i["contract_id"] for i in invoices if i["contract_id"] and contracts
                                and i["contract_id"] not in contracts})
    if unknown_contracts:
        notes.append(f"{len(unknown_contracts)} contract id(s) on invoices are not in the contracts file "
                     f"({', '.join(unknown_contracts[:5])})")
    ledger = Ledger(invoices, payments, as_of)
    notes += ledger.notes
    mkt = [i for i in ledger.invoices if ledger.method(i) == "marketplace"]
    if mkt:
        notes.append(f"{len(mkt)} invoice(s) paid through a cloud marketplace: the provider bills and collects, so "
                     "reconcile its disbursements to these invoices and track private-offer end dates")
    inv_cols = set(inputs["invoices"]["columns"])
    can_chase = bool(a.chases) or "last_chase_date" in inv_cols
    can_own = "owner" in inv_cols or "owner" in set((inputs.get("chases") or {}).get("columns", []))
    if not can_chase:
        notes.append("Not chased: not assessed (" + absent(
            "--chases", "no chase log and no last_chase_date column; give --chases") + ")")
    if not can_own:
        notes.append("No owner: not assessed (no owner column on invoices or in the chase log)")
    age = ageing(ledger, chases, as_of, cfg, can_chase, can_own)
    dres = dso(ledger, as_of, cfg)
    notes += dres["notes"]
    ub = usage_billing(contracts, usage, ledger, as_of, cfg) if contracts else \
        {"rows": [], "notes": [], "rate": {}, "status": "not assessed: usage billing needs --contracts (rates)"}
    notes += ub["notes"]
    burn = commitment_burn(contracts, usage, as_of, cfg)
    sched = contract_schedule(contracts, ledger, as_of, cfg)
    dbl = double_billing(contracts, ledger, as_of)
    fi, fstats = first_invoice(deals, contracts, ledger, as_of, cfg) if deals else ([], {})
    b3 = bbr(deals, ledger, finance, as_of, cfg)
    notes += b3["notes"]
    last_month = add_months(month_start(as_of), -1)
    if as_of == month_last(as_of):
        notes.append(f"the as-of date is the last day of {month_label(as_of)}, a month still open on that day: DSO, "
                     f"bookings, billings, revenue, RPO and commitment burn stop at {month_label(last_month)}; run as of "
                     f"{(as_of + dt.timedelta(days=1)).isoformat()} to include {month_label(as_of)}")
    rpo = rpo_inputs(contracts, ledger, as_of)
    obl = remaining_obligations(contracts, deals, ledger, finance, last_month, cfg)
    changes = [price_change(x, ledger, payments, inv_cols, as_of, cfg) for x in cfg["price_changes"]]
    terms_missing = usage_terms(contracts, as_of)
    long_terms, mix, mix_n = payment_terms(ledger, as_of, cfg)
    flagged = instruction_like(raw)
    notes = assumed_first(notes)
    F = collect_findings(age, dres, ub, burn, sched, dbl, fi, b3, terms_missing, long_terms, cfg)

    os.makedirs(a.out, exist_ok=True)
    tm = cfg["dso_trailing_months"]
    write_csv(os.path.join(a.out, "findings.csv"), F, ["id", "kind", "subject", "currency", "amount", "evidence",
                                                       "definition", "source"])
    write_csv(os.path.join(a.out, "ar_ageing.csv"), age["rows"], list(age["rows"][0]) if age["rows"] else
              ["invoice_id", "account", "open_balance", "days_past_due", "bucket", "flags"])
    write_csv(os.path.join(a.out, "dso.csv"), dres["rows"],
              ["month_end", "currency", "ar", "billed", f"billed_trailing_{tm}m", "dso_simple",
               f"dso_simple_trailing_{tm}m", "dso_countback", "invoices_trailing", "avg_terms_days", "sample"])
    if ub["rows"]:
        write_csv(os.path.join(a.out, "usage_billing.csv"), ub["rows"], list(ub["rows"][0]))
    if burn:
        write_csv(os.path.join(a.out, "commitment_burn.csv"), burn, list(burn[0]))
    if sched:
        write_csv(os.path.join(a.out, "contract_billing.csv"), sched, list(sched[0]))
    if fi:
        write_csv(os.path.join(a.out, "first_invoice.csv"), fi, list(fi[0]))
    if b3["rows"]:
        cols = list(next(r for r in b3["rows"] if r["grain"] == "month"))
        write_csv(os.path.join(a.out, "bookings_billings_revenue.csv"), b3["rows"], cols)
    if rpo:
        write_csv(os.path.join(a.out, "rpo_inputs.csv"), rpo, list(rpo[0]))
    if obl["rows"]:
        write_csv(os.path.join(a.out, "rpo.csv"), obl["rows"], RPO_COLS)
    if any(x["rows"] for x in changes):
        write_csv(os.path.join(a.out, "price_changes.csv"), [y for x in changes for y in x["rows"]], PRICE_COLS)
    counts = defaultdict(int)
    for f in F:
        counts[f["kind"]] += 1
    summary = {
        "skill": "revops-billing-collections", "as_of": as_of.isoformat(), "timezone": cfg["timezone"],
        "last_complete_month": month_label(last_month),
        "inputs": inputs, "findings": F, "finding_counts": dict(counts),
        "ageing": {"chase_assessed": can_chase, "owner_assessed": can_own, "totals": age["totals"], "unapplied_credits": age["unapplied_credits"],
                   "written_off": age["written_off"],
                   **{k: sorted(r["invoice_id"] for r in age["rows"] if k in r["flags"])
                      for k in ("Not chased", "No owner", "Failed payment", "Disputed")}},
        "dso": {"status": dres["status"], "method": "countback and simple, card at purchase left out",
                "benchmark": {"median": cfg["dso_benchmark_median"],
                              "top_quartile": cfg["dso_benchmark_top_quartile"],
                              "source": "Upflow 2024 (vendor), countback"},
                "latest": {c: {**r, "verdict": dso_verdict(r, cfg)} for c, r in dres.get("latest", {}).items()}},
        "usage": {"status": ub["status"], "rate": ub["rate"],
                  **{k: sorted(f"{r['contract_id']} {r['month']}" for r in ub["rows"] if r["flag"] == f)
                     for k, f in (("unbilled", "Unbilled usage"), ("underbilled", "Underbilled usage"),
                                  ("billed_above", "Billed above usage"), ("not_yet_due", "Not yet due"))}},
        "commitment_burn": {k: sorted(r["contract_id"] for r in burn if r["flag"] == f)
                            for k, f in (("used_up", "Commitment used up"), ("early_renewal", "Early renewal"),
                                         ("slow_burn", "Slow burn"), ("on_pace", "On pace"),
                                         ("pay_as_you_go", "Pay as you go"))},
        "schedule": {k: sorted(r["contract_id"] for r in sched if r["flag"] == f)
                     for k, f in (("matches", "Matches"), ("underbilled", "Schedule underbilled"),
                                  ("overbilled", "Schedule overbilled"), ("not_set_up", "Billing not set up"),
                                  ("short_last_period", "Short last period"))},
        "double_billing": dbl,
        "first_invoice": {**fstats, **{k: sorted(r["deal_id"] for r in fi if r["flag"] == f)
                                       for k, f in (("late", "Late first invoice"),
                                                    ("not_invoiced", "Won, not invoiced"),
                                                    ("starts_later", "Starts later"))},
                          "not_assessed": sorted(r["deal_id"] for r in fi if r["flag"].startswith("not assessed"))},
        "bookings_billings_revenue": {"gaps": b3["gaps"], "bookings_basis": cfg["bookings_basis"]},
        "rpo_inputs": {c: round(sum(r["unbilled_contracted"] for r in rpo if r["currency"] == c
                                    and r["in_rpo_input"] in ("yes", "confirm") and r["unbilled_contracted"] != ""), 2)
                       for c in sorted({r["currency"] for r in rpo})},
        "remaining_performance_obligations": {
            "definition": "deferred revenue + unbilled non-cancellable contract value, at a month end",
            "crpo_definition": "the part of RPO expected as revenue in the next 12 months", **obl},
        **({"price_changes": changes} if changes else {}),
        "usage_terms_missing": [r["contract_id"] for r in terms_missing],
        "long_payment_terms": long_terms, "payment_method_mix": mix,
        "duplicates": dups, "data_notes": notes, "instruction_like": flagged,
        "not_accounting_advice": True,
    }
    text = report(as_of, cfg, inputs, F, age, dres, ub, burn, sched, dbl, fi, fstats, b3, rpo, obl, terms_missing,
                  long_terms, mix, mix_n, notes, flagged, changes)
    if NAMES:
        keep = NAMES.protected({i["account"] for i in invoices} | {i["invoice_id"] for i in invoices}
                               | {c["account"] for c in contracts.values()})
        text = NAMES.text(text, keep)   # report.md only: CSV and JSON keep the standard names
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader(text, cfg))
    with open(os.path.join(a.out, "billing_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    print(json.dumps({"ok": True, "out": a.out, "findings": len(F), "finding_counts": dict(counts)}))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
