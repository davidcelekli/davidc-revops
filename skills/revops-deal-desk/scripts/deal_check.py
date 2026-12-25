#!/usr/bin/env python3
"""Check closed deals against pricing and approval rules, analyse discounting, and reconcile
booked vs billed. Read-only: reads files, writes a report folder.

Standard library only (openpyxl for .xlsx if installed). No network.

    python3 deal_check.py --deals deals.csv --price-book price_book.csv \
        [--invoices invoices.csv] [--amendments amendments.csv] [--policy policy.json] \
        [--as-of 2026-11-30] [--date-order dmy|mdy|auto] --out deal-desk-report/

Writes to --out:
  report.md                       data check, rule checks, discount analysis, approval matrix,
                                  reconciliation, recommendation candidates
  deal_checks.csv                 one row per won deal with every rule it broke
  reconciliation_exceptions.csv   booked-vs-billed gaps, ranked by dollars (only with --invoices)
  realization.csv                 net / list weighted by value, by quarter, segment and rep
  deal_desk_summary.json          the numbers behind the report

Deals: one row per deal line (deal_id repeats for multi-product deals). Statuses are read as
won, lost or open. Not legal, tax or accounting advice: every exception is "possible" and needs
finance to confirm. Exit codes: 0 ok, 1 bad input (a JSON error on stdout).
"""

import argparse
import calendar
import csv
import datetime as dt
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its sibling, also under python -I
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402
import deal_process as dp  # noqa: E402
import date_order as dates_rule  # noqa: E402

ALIASES = {
    "deals": {
        "deal_id": ["deal_id", "opportunity_id", "quote_id", "id"],
        "account": ["account", "account_name", "customer", "company"],
        "rep": ["rep", "owner", "opportunity_owner", "sales_rep"],
        "segment": ["segment", "market_segment"],
        "status": ["status", "stage", "outcome"],
        "close_date": ["close_date", "closed_date", "signed_date"],
        "product": ["product", "product_name", "sku"],
        "quantity": ["quantity", "qty", "seats", "units"],
        "list_price": ["list_price", "unit_list_price", "list"],
        "net_price": ["net_price", "unit_net_price", "sales_price", "net"],
        "discount_pct": ["discount_pct", "discount", "discount_percent"],
        "term_months": ["term_months", "term", "contract_term_months", "contract_term"],
        "payment_terms": ["payment_terms", "billing_frequency", "payment"],
        "contract_start": ["contract_start", "start_date", "service_start"],
        "billing_start": ["billing_start", "billing_start_date"],
        "uplift_pct": ["uplift_pct", "escalator_pct", "uplift", "price_increase_pct"],
        "nonstandard_terms": ["nonstandard_terms", "non_standard_terms", "special_terms"],
        "approver_role": ["approver_role", "approver", "approved_by"],
        "discount_reason": ["discount_reason", "reason_code", "discount_reason_code"],
        "requested_at": ["requested_at", "approval_requested_at"],
        "approved_at": ["approved_at", "approval_completed_at"],
        "discount_expiry": ["discount_expiry", "discount_end_date", "promo_end_date"],
        "charge_type": ["charge_type", "billing_type", "charge_model", "recurrence", "revenue_type"],
        "unit": ["unit", "billing_unit"],
        "currency": ["currency", "currency_code", "currency_iso_code", "currencyisocode", "deal_currency", "deal_currency_code",
                     "amount_currency", "invoice_currency"],
    },
    "book": {
        "currency": ["currency", "currency_code", "currency_iso_code", "currencyisocode", "deal_currency", "deal_currency_code",
                     "amount_currency", "invoice_currency"],
        "product": ["product", "product_name", "sku"],
        "unit": ["unit", "billing_unit"],
        "list_price": ["list_price", "unit_list_price", "list", "price"],
        "charge_type": ["charge_type", "billing_type", "charge_model", "recurrence", "revenue_type"],
    },
    "invoices": {
        "currency": ["currency", "currency_code", "currency_iso_code", "currencyisocode", "deal_currency", "deal_currency_code",
                     "amount_currency", "invoice_currency"],
        "invoice_id": ["invoice_id", "invoice_number", "id"],
        "deal_id": ["deal_id", "opportunity_id", "quote_id", "contract_id", "subscription_id"],
        "invoice_date": ["invoice_date", "date", "issued_at"],
        "period_start": ["period_start", "service_period_start", "service_start"],
        "period_end": ["period_end", "service_period_end", "service_end"],
        "amount": ["amount", "invoice_amount", "total", "amount_due"],
        "charge_type": ["charge_type", "billing_type", "charge_model", "recurrence", "revenue_type"],
        "status": ["status", "invoice_status", "payment_status"],
        "invoice_type": ["type", "invoice_type", "document_type", "doc_type", "transaction_type"],
    },
    "amendments": {
        "currency": ["currency", "currency_code", "currency_iso_code", "currencyisocode", "deal_currency", "deal_currency_code",
                     "amount_currency", "invoice_currency"],
        "deal_id": ["deal_id", "opportunity_id", "quote_id", "contract_id"],
        "effective_date": ["effective_date", "amendment_date", "start_date"],
        "annual_change": ["annual_change", "arr_change", "change_amount", "amount"],
        "source_deal_id": ["source_deal_id", "expansion_deal_id", "source_opportunity_id",
                           "expansion_opportunity_id", "upsell_deal_id"],
    },
}
ALIASES.update(dp.ALIASES)   # the optional deal-process inputs (deal_process.py)
EXT_DEFAULTS = dp.EXT_DEFAULTS
DATE_COLUMNS = {"deals": ["close_date", "contract_start", "billing_start"],
                "invoices": ["period_start", "period_end", "invoice_date"],
                "amendments": ["effective_date"]}
EXPECTED = {"deals": ["deal_id", "status", "close_date", "rep", "product", "quantity", "list_price", "net_price",
                      "discount_pct", "term_months", "payment_terms", "contract_start", "approver_role",
                      "discount_reason"]}

DEFAULT_POLICY = {
    "tiers": [{"max_discount": 10, "approver": "none"}, {"max_discount": 20, "approver": "Manager"},
              {"max_discount": 30, "approver": "VP Sales"}, {"max_discount": 100, "approver": "CFO"}],
    "approver_rank": {"": 0, "none": 0, "manager": 1, "sales manager": 1, "director": 1, "vp sales": 2,
                      "vp": 2, "vice president": 2, "head of sales": 2, "cro": 2, "chief revenue officer": 2,
                      "chief sales officer": 2, "cfo": 3, "chief financial officer": 3, "ceo": 3,
                      "chief executive officer": 3},
    "review_terms": ["opt_out", "mfn", "uncapped_liability", "free_months", "ramp", "termination_for_convenience",
                     "roadmap", "custom_product", "custom_delivery"],
    "standard_payment_terms": ["annual_upfront", "net_30"],
    "tiers_by_segment": {}, "standard_uplift_pct": None, "infer_usage_from_dates": True,
    "term_min": 12, "term_max": 36, "multi_year_discount_flag": 20,
    "price_tolerance_pct": 0.5, "net_math_tolerance_pct": 1.0, "reason_required_from": 10,
    "line_share_floor_pct": 10,
    "fiscal_year_start_month": 1, "late_quarter_days": 14, "rep_outlier_ratio": 1.5, "rep_min_deals": 5,
    "round_number_flag": 0.4, "r2_flag": 0.3, "missing_reason_flag": 0.2, "late_quarter_gap_points": 3,
    "min_won_deals": 30,
    "billing_gap_days": 30, "late_start_timing_days": 90, "recon_tolerance_pct": 2.0, "timing_window_days": 45,
    "anniversary_snap_days": 7,
    "bunching_window_points": 2, "bunching_min_under": 5, "bunching_ratio": 3,
    "repeat_exception_share": 0.2, "repeat_exception_min_deals": 10,
    "one_time_units": ["one_time", "once", "project", "setup", "sprint", "engagement", "workshop", "implementation",
                       "fixed_fee", "flat_fee", "non_recurring"],
    "small_sample_n": 30, "double_billing_overlap": 0.5, "credit_match_days": 60,
    "date_order": "auto", "fx_rates": {},
}
LABEL = "[pack default]"


class InputError(Exception):
    pass


# ---------- input ----------

# The team's own column names and stage values, from the policy's "columns" and "stage_values".
# Kept out of the policy itself, so a run without them writes exactly what it always wrote.
LABELS = {}
STATUS_VALUES = {}


def all_fields():
    return {f for kind in ALIASES.values() for f in kind}


def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def read_table(path, kind):
    """Return (records with canonical keys, canonical columns present in the header)."""
    if not path or not os.path.isfile(path):
        raise InputError(f"{path}: file not found")
    aliases = ALIASES[kind]
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            raise InputError(f"{path}: reading .xlsx needs openpyxl (pip install openpyxl), or save as CSV")
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return [], set()
        head = [norm_header(str(h)) if h is not None else "" for h in rows[0]]
        data = [{head[i]: ("" if v is None else str(v)) for i, v in enumerate(r) if i < len(head)}
                for r in rows[1:] if any(v not in (None, "") for v in r)]
    else:
        with open(path, "rb") as fh:   # Python 3.13's csv reads NUL bytes without an error
            if b"\x00" in fh.read(4096):
                raise InputError(f"{path}: has NUL bytes, so it is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
        for enc in ("utf-8-sig", "cp1252"):   # Excel on Windows saves CSV as Windows-1252
            try:
                with open(path, newline="", encoding=enc) as fh:
                    reader = csv.DictReader(fh)
                    head = [norm_header(h) for h in (reader.fieldnames or [])]
                    data = [{norm_header(k): (v or "").strip() for k, v in r.items() if k is not None} for r in reader]
                break
            except UnicodeDecodeError:
                continue
            except csv.Error as e:
                raise InputError(f"{path}: not a readable CSV ({e}); a file with NUL bytes is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
        else:
            raise InputError(f"{path}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    cols = {c for c, names in aliases.items() if any(n in head for n in names)}
    mine = {h: f for h, f in rl.column_map(LABELS).items() if h in head and f in aliases}
    cols |= set(mine.values())
    out = []
    for r in data:
        rec = {f: r[h] for h, f in mine.items() if r.get(h, "") != ""}   # the team's own column names first
        for canon, names in aliases.items():
            if canon in rec:
                continue
            for n in names:
                if n in r and r[n] != "":
                    rec[canon] = r[n]
                    break
        out.append(rec)
    return out, cols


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


def num(v, default=None):
    x = plain_number(v)
    return default if x is None else x



# ---------- amounts with currencies ----------

# Symbols as exports write them, longest first. A bare $ is read as USD and a bare ¥ as JPY [pack default].
CURRENCY_SYMBOLS = [("CA$", "CAD"), ("US$", "USD"), ("AU$", "AUD"), ("NZ$", "NZD"), ("HK$", "HKD"), ("MX$", "MXN"),
                    ("CN¥", "CNY"), ("JP¥", "JPY"), ("C$", "CAD"), ("A$", "AUD"), ("S$", "SGD"), ("R$", "BRL"),
                    ("€", "EUR"), ("£", "GBP"), ("¥", "JPY"), ("₩", "KRW"), ("₹", "INR"), ("$", "USD")]
MONEY_COLUMNS = {"deals": ["list_price", "net_price"], "book": ["list_price"], "invoices": ["amount"],
                 "amendments": ["annual_change"]}
MONEY_BODY = re.compile(r"^(\d[\d.,' \u00a0\u202f]*|[.,]\d+)$")
CODE_FRONT = re.compile(r"^([A-Za-z]{3})(?![A-Za-z])\s*")
CODE_BACK = re.compile(r"\s*(?<![A-Za-z])([A-Za-z]{3})$")


def split_money(v):
    """(sign, digits with separators, currency or None) for an amount cell, or None when it isn't one."""
    s = str(v).strip().replace("\u2212", "-")
    sign, cur = 1, None
    for _ in range(3):   # sign and currency can sit either side, in either order: -$5, $-5, (€5), 5 EUR
        s = s.strip()
        if s.startswith("(") and s.endswith(")"):
            s, sign = s[1:-1], -sign
            continue
        if s[:1] in "-+" or s[-1:] in "-+":
            sign = -sign if "-" in (s[:1], s[-1:]) else sign
            s = s[1:] if s[:1] in "-+" else s[:-1]
            continue
        hit = next(((sym, c) for sym, c in CURRENCY_SYMBOLS if s.upper().startswith(sym) or s.upper().endswith(sym)),
                   None)
        mm = CODE_FRONT.match(s) or CODE_BACK.search(s)
        if hit or mm:
            got = hit[1] if hit else mm.group(1).upper()
            if cur and cur != got:
                return None
            cur = got
            if hit:
                s = s[len(hit[0]):] if s.upper().startswith(hit[0]) else s[:-len(hit[0])]
            else:
                s = s[mm.end():] if mm.re is CODE_FRONT else s[:mm.start()]
            continue
        break
    s = s.strip()
    return (sign, s, cur) if MONEY_BODY.match(s) else None


def separator_evidence(body):
    """'dot' (1,234.56), 'comma' (1.234,56) or None when the value reads either way or has no separator."""
    b = re.sub(r"[' \u00a0\u202f]", "", body)
    if "," in b and "." in b:
        return "dot" if b.rfind(".") > b.rfind(",") else "comma"
    for sep, other in ((",", "dot"), (".", "comma")):
        if sep in b:
            if b.count(sep) > 1:
                return other                      # 1,200,000 or 1.200.000: thousands
            lead = b[:b.index(sep)]
            if len(b) - b.index(sep) - 1 != 3 or lead in ("", "0") or len(lead) > 3:
                return "comma" if sep == "," else "dot"   # 8400,5, 9500.00, 0.125, 12345.678: a decimal mark
    return None


def money_value(body, conv):
    """The number in a split amount under the column's convention; None when it can't be told (1.200, no evidence)."""
    b = re.sub(r"[' \u00a0\u202f]", "", body)
    own = separator_evidence(body)
    if own is None and conv == "mixed" and re.search(r"[.,]", b):
        return None                               # 1,200 in a column that uses both conventions
    conv = own or conv
    if conv in (None, "mixed"):
        if "." in b:
            return None                           # 1.200 with nothing to say which: flagged, never guessed
        conv = "dot"                              # 1,200 reads as thousands, as it always has
    b = b.replace(",", "") if conv == "dot" else b.replace(".", "").replace(",", ".")
    try:
        return float(b)
    except ValueError:
        return None


def row_currency(row):
    """The code in a row's currency column (EUR, "eur", "€"), "" when blank, None when it isn't a currency."""
    s = str(row.get("currency") or "").strip().upper()
    if not s or s in ("N/A", "NA", "-", "NONE"):
        return ""
    by_symbol = dict(CURRENCY_SYMBOLS).get(s)
    return by_symbol or (s if re.fullmatch(r"[A-Z]{3}", s) and s not in NOT_CURRENCY else None)


def cell_currency(row, written, text, stated=None):
    """The currency of one amount: the one written in the cell, else the row's currency column. A bare $ or ¥ is only a
    default (USD, JPY), so the column decides which dollar it is."""
    col = row_currency(row) if stated is None else stated
    bare = written in ("USD", "JPY") and not re.search(r"USD|US\$|JPY|JP¥", str(text).upper())
    dollars = {"USD": ("AUD", "CAD", "HKD", "MXN", "NZD", "SGD"), "JPY": ("CNY",)}.get(written, ())
    return col if col and (not written or (bare and col in dollars)) else written


def convert_money(rows, label, cols, notes, fx=None):
    """Parse amount columns in place: the value replaces the text, its currency goes to row["_cur"][col]. The
    thousands/decimal convention is decided per column from values that read one way only, else from the file's
    other amount columns. Unreadable and ambiguous values become None, are listed in row["_bad"] and counted.
    With fx (rates into the report currency) every amount is converted and its source currency kept."""
    def evidence(col):
        return {e for e in (separator_evidence(x[1]) for x in (split_money(r.get(col)) for r in rows
                                                               if r.get(col) not in (None, "")) if x) if e}
    file_ev = set().union(*[evidence(c) for c in cols]) if cols else set()
    odd = Counter(str(r["currency"]).strip() for r in rows if row_currency(r) is None)
    if odd:
        notes.setdefault("currency_not_read", {})[label] = dict(sorted(odd.items()))
    for col in cols:
        ev = evidence(col) or (file_ev if len(file_ev) == 1 else set())
        conv = next(iter(ev)) if len(ev) == 1 else "mixed" if ev else None
        if len(ev) > 1:
            notes.setdefault("mixed_separators", []).append(f"{label}.{col}")
        for r in rows:
            r.setdefault("_cur", {})
            v = r.get(col)
            if v in (None, "") or isinstance(v, (int, float)):
                continue
            got = split_money(v)
            val = money_value(got[1], conv) if got else None
            key = f"{label}.{col}"
            if val is None:
                bucket = "ambiguous_amounts" if got else "parse_failures"
                notes.setdefault(bucket, {})[key] = notes.get(bucket, {}).get(key, 0) + 1
                r.setdefault("_bad", []).append(col)
                r[col] = None
                continue
            r[col] = got[0] * val
            written = cell_currency(r, got[2], v)
            if row_currency(r) and written != row_currency(r):
                notes.setdefault("currency_conflicts", {})[label] = notes.get("currency_conflicts", {}).get(label, 0) + 1
            r["_cur"][col] = written
            if fx:
                src = written or fx["base"]
                r[col] *= fx["rates"][src]
                r.setdefault("_src", {})[col] = src
                r["_cur"][col] = fx["base"]
    return rows


DECIMAL_COLUMNS = {"deals": ["discount_pct", "uplift_pct", "quantity"]}


def full_num(x):
    """A number written out in full, never in e-notation: 1234567 and 12.5, not 1.23457e+06."""
    s = f"{float(x):.10f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def convert_decimals(rows, label, notes):
    """Discount, uplift and quantity follow the file's separators: in a file written 1.234,56, "12,5" is 12.5,
    not 125. The convention comes from these columns and the file's amounts together; only a file that shows
    comma decimals and nothing else is rewritten."""
    cols = DECIMAL_COLUMNS.get(label, [])
    ev = set()
    for r in rows:
        for c in cols + MONEY_COLUMNS.get(label, []):
            v = r.get(c)
            if v in (None, "") or isinstance(v, (int, float)):
                continue
            got = split_money(str(v).replace("%", ""))
            e = separator_evidence(got[1]) if got else None
            if e:
                ev.add(e)
    if ev != {"comma"}:
        return
    notes["comma_decimals"] = label
    for r in rows:
        for c in cols:
            v = r.get(c)
            if v in (None, "") or not isinstance(v, str):
                continue
            pct = "%" in v
            got = split_money(v.replace("%", ""))
            val = money_value(got[1], "comma") if got else None
            if val is not None:
                r[c] = full_num(got[0] * val) + ("%" if pct else "")


def fx_setup(policy, tables):
    """{'base', 'rates'} from the policy's fx_rates, after checking every currency in the files has a rate."""
    rates = policy.get("fx_rates") or {}
    if not rates:
        return None
    if not isinstance(rates, dict) or any(not isinstance(v, (int, float)) or v <= 0 for v in rates.values()):
        raise InputError("fx_rates maps each currency code to the value of one unit in your report currency, "
                         'e.g. {"USD": 1, "EUR": 1.08}')
    rates = {str(k).upper(): float(v) for k, v in rates.items()}
    base = next((k for k, v in rates.items() if v == 1), None)
    if not base:
        raise InputError("fx_rates needs your report currency at 1, e.g. {\"USD\": 1, \"EUR\": 1.08}")
    seen = set()
    for rows, cols in tables:
        for r in rows:
            for c in cols:
                got = split_money(r.get(c)) if r.get(c) not in (None, "") else None
                if got and cell_currency(r, got[2], r.get(c)):
                    seen.add(cell_currency(r, got[2], r.get(c)))
    missing = sorted(seen - set(rates))
    if missing:
        raise InputError(f"fx_rates has no rate for {', '.join(missing)}; add one, or remove fx_rates to keep each "
                         "currency apart")
    return {"base": base, "rates": rates}


def money_of(row, col):
    """(value, currency, unreadable) for an amount field that convert_money parsed (or plain text in tests)."""
    return num(row.get(col)), (row.get("_cur") or {}).get(col), col in (row.get("_bad") or ())


def same_currency(*curs):
    """True unless two stated currencies differ; an amount with no currency written fits any."""
    return len({c for c in curs if c}) <= 1


MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_name) if m})
NUMERIC_DATE = re.compile(r"^(\d{1,2})([/.\-])(\d{1,2})\2(\d{2,4})(?:[T ,].*)?$")


def detect_date_order(values):
    """Day-first ("dmy") or month-first ("mdy") for a column of numeric dates: what most of the dates that are real
    one way only show. Impossible dates (31/02) don't vote."""
    votes = Counter(date_vote(v) for v in values)
    if votes["dmy"] != votes["mdy"]:
        return "dmy" if votes["dmy"] > votes["mdy"] else "mdy"
    return "dmy" if any(sep_class(v) == "." for v in values) else "mdy"


def date_vote(v):
    """"dmy" or "mdy" when a numeric date is a real date that way only, else None."""
    mm = NUMERIC_DATE.match(str(v).strip())
    if not mm:
        return None
    d, md = parse_date(v, "dmy"), parse_date(v, "mdy")
    return None if bool(d) == bool(md) else "dmy" if d else "mdy"


def sep_class(s):
    mm = NUMERIC_DATE.match(str(s).strip())
    return None if not mm else ("/" if mm.group(2) == "/" else ".")


def detect_orders(values):
    """Day/month order per separator: slash dates and dot or dash dates are judged separately."""
    out = {}
    for cls in ("/", "."):
        vals = [v for v in values if sep_class(v) == cls]
        if vals:
            out[cls] = detect_date_order(vals)
    return out


def parse_date(v, order="mdy"):
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v).strip()
    try:
        mm = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[T ].*)?$", s)
        if mm:
            return dt.date(int(mm.group(1)), int(mm.group(2)), int(mm.group(3)))
        mm = NUMERIC_DATE.match(s)
        if mm:
            a, b, y = int(mm.group(1)), int(mm.group(3)), int(mm.group(4))
            y = y + 2000 if y < 100 else y
            if isinstance(order, dict):
                cls = "/" if mm.group(2) == "/" else "."
                order = order.get(cls, "mdy" if cls == "/" else "dmy")
            return dates_rule.reading(f"{a}/{b}/{y}", "dmy" if order == "dmy" else "mdy")
        mm = re.match(r"^([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})", s)
        if mm and mm.group(1).lower() in MONTHS:
            return dt.date(int(mm.group(3)), MONTHS[mm.group(1).lower()], int(mm.group(2)))
        mm = re.match(r"^(\d{1,2})[ \-]([A-Za-z]{3,9})\.?,?[ \-](\d{4})", s)
        if mm and mm.group(2).lower() in MONTHS:
            return dt.date(int(mm.group(3)), MONTHS[mm.group(2).lower()], int(mm.group(1)))
    except ValueError:
        return None
    return None


date = parse_date


DATE_EVIDENCE = {"deals": ["requested_at", "approved_at", "discount_expiry"]}   # read for the order only


RUN = {"others": None, "checks": {}, "failures": {}}      # this run: what the files agree on, what was read, per file
FILE_NAMES = {"deal_extra": "deals", "quote_extra": "quotes", "booking_checks": "booking checks", "quote_lines": "quote lines",
              "approvals": "approval requests", "events": "deal events", "orders": "signed orders"}


def start_run(a):
    """Forget the last run; learn which day/month order the input files agree on, for a file that can't tell."""
    files = {}
    for key in ("deals", "invoices", "amendments", "deal_events", "quotes", "booking_checks", "approval_requests"):
        path = getattr(a, key, None)
        if path and os.path.isfile(path):
            try:
                files[key.replace("_", " ")] = rl.read_raw(path, limit=10 ** 7)[1]
            except rl.PrepError:
                continue                    # the check that needs the file reports it
    RUN.update(others=dates_rule.agreed(files), checks={}, failures={})


def date_notes(notes):
    """The run's date checks, guesses first, written to the summary's notes: each file once."""
    seen = {}
    for c in [x["check"] for x in RUN["checks"].values()]:
        seen[c["file"]] = c
    told = dates_rule.first(seen.values())
    if told:
        notes["date_check"] = [{**dates_rule.public(c), "note": c["note"]} for c in told]
    for label, x in RUN["checks"].items():
        if x["text"] and label not in ("deal_extra", "quote_extra"):
            notes.setdefault("date_order", {}).setdefault(FILE_NAMES.get(label, label), x["text"])
    for key, n in RUN["failures"].items():
        notes.setdefault("parse_failures", {}).setdefault(key, n)


def withheld(label):
    """Why a file's dates are not used, or None."""
    return next((x["check"]["note"] for k, x in RUN["checks"].items()
                 if FILE_NAMES.get(k, k) == FILE_NAMES.get(label, label) and x["check"]["withhold"]), None)


def file_date_order(rows, label, cols, forced="auto"):
    """Day-first or month-first for one file, from the numeric dates in all its date columns, else from the run's other
    files, else slash dates month first and dot or dash dates day first (date_order.py). Returns (order, evidence,
    check) and writes the few dates that follow another order as ISO. When nothing settles it and more than 5% of the
    rows have a date with two readings, the deals file stops the run; another file's dates are not used (withheld())."""
    check = dates_rule.check(rows, cols, FILE_NAMES.get(label, label), forced, others=RUN["others"], dotted="dmy",
                             needed=[c for c in cols if c not in DATE_EVIDENCE.get(label, [])])
    if check["withhold"] and check["basis"] == "undecided" and label == "deals":
        raise InputError(check["note"])
    if check["withhold"] and label != "deals":
        check["note"] += f" Until then the dates of the {check['file']} file are not used, and what needs them is not assessed."
    order = check["order"]
    why = next((f"{c} {r[c]}" for c in cols for r in rows if date_vote(r.get(c) or "") == order), None) \
        if check["basis"] == "majority" else None
    way = "day first" if order == "dmy" else "month first"
    text = {"stated": way + " (set by date_order)", "majority": way, "other files": f"{way} (as in {', '.join(check['from_files'])})",
            "columns": "each column its own way: " + ", ".join(f"{c} {dates_rule.NAMES[o]}" for c, o in check["column_orders"].items()),
            "undecided": "can't be decided: " + ("not used" if check["withhold"] else "dates with two readings assumed month "
                                                 "first with /, day first with . or -"),
            "assumed": "assumed: slash dates month first, dot or dash dates day first (no date shows the order)",
            "none": ""}[check["basis"]]
    old = RUN["checks"].get(label)
    if not old or sum(old["check"][k] for k in ("day_votes", "month_votes")) <= check["day_votes"] + check["month_votes"]:
        RUN["checks"][label] = {"check": check, "text": text}
    if not check["withhold"] or label == "deals":
        dates_rule.drop(rows, dates_rule.settle(rows, check))
    return order, why, check


def convert_file_dates(rows, label, cols, notes, forced="auto"):
    """Decide the day/month order once for the file (or take date_order), then parse its date columns. Returns the
    order, for a column kept as text because it carries a time."""
    classes = [(c, k) for c in cols for k in ("/", ".") if any(sep_class(r.get(c) or "") == k for r in rows)]
    order, why, check = file_date_order(rows, label, cols + DATE_EVIDENCE.get(label, []), forced)
    for c, k in classes:
        way = check["column_orders"].get(c, "dmy" if k == "." and check["basis"] in ("undecided", "assumed") else order)
        notes.setdefault("date_orders", {})[f"{label}.{c} ({'with /' if k == '/' else 'with . or -'})"] = \
            "undecided" if check["withhold"] else "day first" if way == "dmy" else "month first"
    if classes:
        notes.setdefault("date_order", {})[label] = RUN["checks"][label]["text"]
        if why:
            notes.setdefault("date_order_evidence", {})[label] = why
    elif any(r.get(c) not in (None, "") for c in cols for r in rows):
        notes.setdefault("date_order", {})[label] = "no day/month dates (ISO or month names), nothing to decide"
    if check["withhold"] and label != "deals":
        for r in rows:
            r.update({c: None for c in cols if NUMERIC_DATE.match(str(r.get(c) or "").strip())})
    convert_dates(rows, label, cols, notes, order)
    if label == "deals":      # approved_at stays text (it can carry a time) but follows the file's order
        for r in rows:
            v = str(r.get("approved_at") or "").strip()
            if NUMERIC_DATE.match(v):
                d = parse_date(v, order)
                r["approved_at"] = d.isoformat() if d else v
    return order


def convert_dates(rows, label, cols, notes, file_order=None):
    """Parse date columns in place; the day/month order is the file's when known, else per column and separator.
    Count failures."""
    for col in cols:
        vals = [r[col] for r in rows if r.get(col) not in (None, "")]
        if not vals:
            continue
        order = {cls: file_order for cls in "/."} if file_order else detect_orders(vals)
        for cls, o in ({} if file_order else order).items():
            name = {"/": "with /", ".": "with . or -"}[cls]
            notes.setdefault("date_orders", {})[f"{label}.{col} ({name})"] = "day first" if o == "dmy" else "month first"
        for r in rows:
            if r.get(col) in (None, ""):
                continue
            d = parse_date(r[col], order)
            if d is None:
                key, fails = f"{label}.{col}", notes.setdefault("parse_failures", {})
                fails[key] = fails.get(key, 0) + 1
                if label != "deal_extra":           # the deals file's dates are counted as deals.<column>
                    RUN["failures"][f"{FILE_NAMES.get(label, label)}.{col}"] = fails[key]
            r[col] = d


def parse_term(v):
    """Term in months from "36", "36 months", "3 years", "1 yr"."""
    s = str(v or "").strip().lower()
    mm = re.match(r"^(\d+(?:\.\d+)?)\s*(y|yr|yrs|year|years|m|mo|mos|month|months)?\.?$", s)
    if not mm:
        return None
    n = float(mm.group(1))
    return n * 12 if (mm.group(2) or "").startswith("y") else n


NOT_WON = re.compile(r"\b(?:not|never|un|didn.?t (?:get|be))[\s_-]*won\b|closednotwon|\bunwon\b")


def normalise_status(s):
    mine = STATUS_VALUES.get(str(s or "").strip().lower())
    if mine:
        return mine
    words = set(re.findall(r"[a-z]+", str(s or "").lower()))
    if NOT_WON.search(str(s or "").lower()):
        return "lost"
    if "won" in words or "closedwon" in words:
        return "won"
    if "lost" in words or "closedlost" in words:
        return "lost"
    return "open"


def term_key(t):
    return re.sub(r"[^a-z0-9]+", "_", str(t).strip().lower()).strip("_")


def parse_terms(text):
    """'MFN; Free months: 2' -> [('mfn', None), ('free_months', '2')]."""
    out = []
    for t in re.split(r"[;,|]", text or ""):
        t = t.strip()
        if not t:
            continue
        key, sep, val = t.partition(":")
        if not sep:
            mm = re.match(r"^(.*?)[\s_=\-]*(\d+)$", t)
            if mm and mm.group(1):
                key, val = mm.group(1), mm.group(2)
        out.append((term_key(key), val.strip() if val else None))
    return out


PERIOD_WORDS = {"year", "years", "yr", "yearly", "annual", "annually", "month", "months", "mo", "monthly",
                "quarter", "quarterly", "week", "weekly", "day", "daily", "recurring", "subscription"}
ONE_TIME_CHARGE = re.compile(r"(^|_)(one_?time|once|setup|set_up|one_off|implementation|onboarding|installation)($|_)")
RECURRING_WORDS = PERIOD_WORDS | {"usage", "metered", "retainer", "renewal", "renewing"}
UNIT_FILLER = {"per", "a", "an", "each", "the", "fee", "fees", "charge", "only"}


def recurring_words(key):
    return set(key.replace("non_recurring", "").split("_")) & RECURRING_WORDS


USAGE_WORDS = {"usage", "metered", "overage", "overages", "consumption", "consumed", "arrears", "payg", "drawdown"}
COMMIT_WORDS = {"commit", "committed", "commitment", "prepaid", "prepay", "prepayment", "minimum", "credits", "capacity"}


def charge_kind(charge):
    """"one_time", "recurring", "usage", or None when the charge-type text says neither (e.g. Advance,
    Services). A recurring or period word wins over a one-time one ("Subscription incl. setup"). Usage,
    metered, overage or pay-as-you-go use billed as consumed is "usage"; a commitment ("committed usage",
    "prepaid credits") is billed in advance and stays "recurring"."""
    c = term_key(charge or "")
    if not c:
        return None
    words = set(c.split("_"))
    if words & COMMIT_WORDS:
        return "recurring"
    if words & USAGE_WORDS or "pay_as_you_go" in c or "on_demand" in c:
        return "usage"
    if recurring_words(c):
        return "recurring"
    if "non_recurring" in c or ONE_TIME_CHARGE.search(c):
        return "one_time"
    return None


def unit_kind(unit, policy):
    """"one_time" only when the unit is made of one-time words (project, setup fee, one-time) and
    nothing else; "doubt" when it mentions one alongside other words ("per site (setup included)"),
    read as recurring and listed; otherwise "recurring"."""
    u = term_key(unit or "")
    if not u or recurring_words(u):
        return "recurring"
    rest, hit = "_" + u + "_", False
    for w in sorted((term_key(w) for w in policy.get("one_time_units", [])), key=len, reverse=True):
        if w and "_" + w + "_" in rest:
            hit = True
            rest = rest.replace("_" + w + "_", "_")
    if not hit:
        return "recurring"
    return "one_time" if not set(t for t in rest.split("_") if t) - UNIT_FILLER else "doubt"


def is_one_time(charge, unit, policy, product=None):
    """A line billed once: its charge type says so, or, when the charge type says neither, its
    unit (deal line, else price book) is a one-time unit. When the unit names no period ("flat", "each",
    none), a product named only in one-time words ("Implementation", "Setup fee") is one-time. When in
    doubt it stays recurring."""
    kind = charge_kind(charge)
    if kind:
        return kind == "one_time"
    if unit_kind(unit, policy) == "one_time":
        return True
    # a unit that names no period ("flat", "each", "fee" or none) leaves it to the product's name
    return bool(product) and not recurring_words(term_key(unit or "")) and unit_kind(product, policy) == "one_time"


FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
PLAIN_NUMBER = re.compile(r"^[+-]?(\d[\d,]*(\.\d*)?|\.\d+)%?$")


def csv_safe(v):
    """A text cell a spreadsheet would run as a formula gets a leading quote. Numbers, and text that
    is just a number ("-12.5"), are left as they are."""
    if isinstance(v, str) and v.startswith(FORMULA_START) and not PLAIN_NUMBER.match(v):
        return "'" + v
    return v


def write_rows(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows({k: csv_safe(v) for k, v in r.items()} for r in rows)


def money_any(x, cur=None):
    """An amount in cur, or a {currency: amount} when totals span currencies ("EUR 1,200 and $3,000")."""
    if isinstance(x, dict):
        return " and ".join(money(v, c) if c not in ("", "unstated") else f"{v:,.0f} (no currency written)"
                            for c, v in sorted(x.items()) if v) or "0"
    return money(x, cur)


def money(x, cur=None):
    """Whole units with the currency the files state: $ for USD, else the code; a plain number when none is stated."""
    if cur == "USD":
        return f"${x:,.0f}"
    return f"{x:,.0f}" if cur in (None, "", "unstated") else f"{cur} {x:,.0f}"


def load_policy(path):
    global LABELS, STATUS_VALUES
    policy = json.loads(json.dumps(DEFAULT_POLICY))
    LABELS, STATUS_VALUES = {}, {}
    if path:
        try:
            with open(path, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"{path}: can't read policy ({e})")
        if not isinstance(user, dict):
            raise InputError(f"{path}: the policy must be a JSON object")
        user, LABELS = rl.split(user)
        problem = rl.check({k: v for k, v in LABELS.items() if k == "columns"}, all_fields(), ())
        if problem:
            raise InputError(f"policy: {problem}")
        if "names" in LABELS:
            raise InputError("policy: names is not used here; approver titles go in tiers and approver_rank")
        # stage_values is the pack-wide key; status_values is accepted too
        sv = {**user.pop("status_values", {}), **user.pop("stage_values", {})}
        if not isinstance(sv, dict) or any(str(v).lower() not in ("won", "lost", "open") for v in sv.values()):
            raise InputError("policy: stage_values maps each of your stage values to won, lost or open")
        STATUS_VALUES = {str(k).strip().lower(): str(v).lower() for k, v in sv.items()}
        unknown = sorted(k for k in user if k not in DEFAULT_POLICY and k not in EXT_DEFAULTS)
        if unknown:
            raise InputError(f"unknown policy keys: {', '.join(unknown)} "
                             f"(allowed: {', '.join(sorted(set(DEFAULT_POLICY) | set(EXT_DEFAULTS)))})")
        for k, v in user.items():
            if k == "approver_rank":
                # your ranks replace the default titles, so two rank scales never mix
                policy[k] = {"": 0, "none": 0, **{kk.lower(): vv for kk, vv in v.items()}}
            elif isinstance(v, dict) and isinstance(policy.get(k), dict):
                policy[k].update(v)
            else:
                policy[k] = v
    dp.check_policy(policy, InputError)
    if not isinstance(policy.get("infer_usage_from_dates"), bool):
        raise InputError("policy: infer_usage_from_dates is true or false")
    if not isinstance(policy.get("tiers_by_segment"), dict):
        raise InputError("policy: tiers_by_segment maps each segment name to its own list of tiers")
    for t in policy["tiers"] + [t for ts in policy["tiers_by_segment"].values() for t in ts]:
        if approver_rank(t["approver"], policy) is None:
            raise InputError(f"policy tier approver '{t['approver']}' has no entry in approver_rank; add it")
    return policy


# ---------- deals ----------

def build_deals(lines, book, policy, notes=None, has_status=True, currencies=()):
    """currencies: every currency the run's files state. With two or more, a deal that states none is "unstated": the
    price book's currency isn't evidence for it."""
    notes = notes if notes is not None else {}
    many = len(set(currencies)) > 1
    deals = {}
    book_price = {b["product"].strip().lower(): num(b.get("list_price")) for b in book if b.get("product")}
    book_cur = {b["product"].strip().lower(): money_of(b, "list_price")[1] for b in book if b.get("product")}
    book_kind = {b["product"].strip().lower(): (b.get("charge_type"), b.get("unit")) for b in book if b.get("product")}
    once = notes.setdefault("one_time_products", [])
    priced = Counter()   # priced lines per product, to say how many of each product's lines are one-time
    doubt = notes.setdefault("assumed_recurring", [])
    raw = [str(ln.get("discount_pct")).strip() for ln in lines if ln.get("discount_pct") not in (None, "")]
    bare = [num(v) for v in raw if "%" not in v and num(v) is not None]
    fraction = bool(bare) and all(0 <= x <= 1 for x in bare) and any(x > 0 for x in bare)
    notes["discount_as_fraction"] = fraction
    fails = notes.setdefault("parse_failures", {})
    notes.setdefault("lines_without_price", 0)
    for ln in lines:
        did = ln.get("deal_id")
        if not did:
            continue
        d = deals.setdefault(did, {"deal_id": did, "lines": [], "issues": []})
        d["lines"].append(ln)
        for k in ("account", "rep", "segment", "status", "close_date", "term_months", "payment_terms",
                  "contract_start", "billing_start", "uplift_pct", "nonstandard_terms", "approver_role",
                  "discount_reason", "requested_at", "approved_at", "discount_expiry"):
            if ln.get(k) and not d.get(k):
                d[k] = ln[k]
    for d in deals.values():
        lt = nt = ot = lot = 0.0
        d["line_info"] = []
        d["currency"], d["source_currency"] = None, None
        d["_many_currencies"] = many
        for ln in d["lines"]:
            q = num(ln.get("quantity"), 1.0)
            lp, lcur, lbad = money_of(ln, "list_price")
            npx, ncur, nbad = money_of(ln, "net_price")
            dv = ln.get("discount_pct")
            dp = num(dv)
            for field in ("quantity", "list_price", "net_price", "discount_pct"):
                text = str(ln.get(field) or "").strip()   # amounts convert_money parsed are numbers or None here
                if text and num(text) is None:      # a value was there but could not be read: say so
                    fails[f"deals.{field}"] = fails.get(f"deals.{field}", 0) + 1
            if dp is not None and fraction and "%" not in str(dv):
                dp *= 100
            prod = (ln.get("product") or "").strip().lower()
            bp, bcur = book_price.get(prod), book_cur.get(prod)
            name = ln.get("product") or "unknown"
            cur = lcur or ncur
            # amounts in two currencies are never compared or added
            if not same_currency(lcur, ncur, d["currency"]):
                issue(d, "medium", "currency_mismatch", f"{name}: not assessed: currency mismatch (list {lcur or '-'}, "
                      f"net {ncur or '-'}, deal {d['currency'] or '-'}); line left out of the totals")
                continue
            if bp is not None and not same_currency(cur, bcur, d["currency"]):
                issue(d, "low", "currency_mismatch", f"{name}: price book check not assessed: currency mismatch "
                      f"(deal {cur or d['currency']}, price book {bcur})")
                bp = None
            elif prod and bp is None:
                # a line the price book doesn't hold is a custom (non-catalogue) line, or a gap in the book
                d.setdefault("custom_lines", []).append(ln.get("product"))
                issue(d, "medium", "custom_line", f"product '{ln.get('product')}' not in the price book: a custom "
                      "(non-catalogue) line needs a recorded approval and a product or engineering feasibility "
                      "check; if it is a price book gap, add the product")
            elif bp is not None:
                cur = cur or (None if many else bcur)
            for bad, field in ((lbad, "list price"), (nbad, "net price")):
                if bad:
                    issue(d, "medium", "amount_unreadable", f"{name}: {field} could not be read (see the Data check)")
            if nbad and dp is None:
                continue                  # an unreadable net price is not a sale at list
            if lp is None and bp is not None:
                lp = bp
            if bp and lp is not None and abs(lp - bp) / bp * 100 > policy["price_tolerance_pct"]:
                issue(d, "high", "price_book", f"{ln.get('product')}: list price {lp:,.2f} on the deal, price book says {bp:,.2f}")
            if npx is None and lp is not None and dp is not None:
                npx = lp * (1 - dp / 100)
            if lp and npx is not None and dp is not None:
                expect = lp * (1 - dp / 100)
                if abs(npx - expect) / lp * 100 > policy["net_math_tolerance_pct"]:
                    issue(d, "high", "net_math", f"{ln.get('product')}: net price {npx:,.2f} doesn't match list x (1 - {dp:g}%) = {expect:,.2f}")
            # price against the book, so a stale list price can't hide a discount
            ref = bp if bp is not None else lp
            if ref is not None and npx is None:
                npx = ref
                notes["lines_without_price"] += 1
            if ref is not None and npx is not None:
                lt += ref * q
                nt += npx * q
                charge, unit = book_kind.get(prod, (None, None))
                charge = ln.get("charge_type") if charge_kind(ln.get("charge_type")) else charge
                unit = ln.get("unit") or unit     # a unit on the deal line wins over the price book's
                if not charge_kind(charge) and unit_kind(unit, policy) == "doubt" \
                        and f"{ln.get('product')} ({unit})" not in doubt:
                    doubt.append(f"{ln.get('product')} ({unit})")
                priced[ln.get("product") or ""] += 1
                if is_one_time(charge, unit, policy, ln.get("product")):
                    ot += npx * q
                    lot += ref * q
                    if (ln.get("product") or "") not in once:
                        once.append(ln.get("product") or "")
                    one = notes.setdefault("one_time_lines", {}).setdefault(ln.get("product") or "", {"one_time": 0})
                    one["one_time"] += 1
                d["line_info"].append({"product": ln.get("product") or "unknown", "list": ref * q, "net": npx * q,
                                       "discount": round(100 * (1 - npx / ref), 2) if ref else 0.0, "currency": cur})
                d["currency"] = d["currency"] or cur
                src = (ln.get("_src") or {})
                d["source_currency"] = d["source_currency"] or src.get("list_price") or src.get("net_price") or cur
        # one-time fees (implementation, setup) are not annual recurring value (wiki bookings-billings-revenue,
        # net-revenue-retention): net_annual and list_annual are recurring only; the fee is kept in one_time.
        # Discount and price realization still see the whole deal (list_total, net_total).
        d["list_total"] = lt
        d["net_total"] = nt
        d["one_time"] = ot                  # billed once; reconciliation keeps it out of the contract years
        d["list_one_time"] = lot
        d["net_annual"] = nt - ot
        d["list_annual"] = lt - lot
        d["recurring_annual"] = nt - ot
        d["discount"] = round(100 * (1 - nt / lt), 2) if lt else 0.0
        term = parse_term(d.get("term_months")) if d.get("term_months") else None
        if d.get("term_months") and term is None:
            fails["deals.term_months"] = fails.get("deals.term_months", 0) + 1
        d["term"] = term if term else 12.0
        d["term_known"] = bool(term)
        d["outcome"] = normalise_status(d.get("status")) if has_status else "won"
        d["won"] = d["outcome"] == "won"
        parsed = parse_terms(d.get("nonstandard_terms"))
        d["terms"] = [k for k, _ in parsed]
        d["free_months"], d["free_months_assumed"] = 0, False
        for k, v in parsed:
            if k == "free_months":
                n = num(v)
                d["free_months"], d["free_months_assumed"] = (n, False) if n is not None else (1, True)
        d["effective_discount"] = effective_discount(d)
        d["effective_not_assessed"] = bool(d["free_months"]) and not d["term_known"]
    for prod, v in notes.get("one_time_lines", {}).items():
        v["lines"] = priced[prod]
    return deals


def effective_discount(d):
    """1 - net contract value / (list annual x term years), free months earning nothing. None
    without free months (it equals the headline discount then). Uplifts are left out of both sides."""
    if not d["free_months"] or not d["list_total"] or not d.get("term_known", True):
        return None
    paid = max(0.0, d["term"] - d["free_months"]) / d["term"]
    return round(100 * (1 - (d["net_annual"] * paid + d.get("one_time", 0.0)) / d["list_total"]), 2)


def issue(d, severity, code, msg):
    d["issues"].append({"severity": severity, "code": code, "msg": msg})


def tier_index(discount, policy, tiers=None):
    """The tier a discount falls in. A discount exactly at a tier's limit stays in that tier: "up to 20%"
    includes 20% (the same rule as revops-cpq's discount limits)."""
    tiers = tiers or policy["tiers"]
    for i, t in enumerate(tiers):
        if discount <= t["max_discount"] + 1e-9:
            return i
    return len(tiers) - 1


def tiers_for(d, policy):
    """The deal's segment's own tiers when the policy has them (`tiers_by_segment`, matched ignoring
    case), else the global tiers."""
    seg = (d.get("segment") or "").strip().lower()
    for k, v in (policy.get("tiers_by_segment") or {}).items():
        if seg and k.strip().lower() == seg:
            return v
    return policy["tiers"]


def approver_rank(role, policy):
    """Rank of an approver's title, or None when the text isn't recognised."""
    r = re.sub(r"[^a-z0-9]+", " ", (role or "").lower()).strip()
    if r in ("", "none", "n a", "na"):
        return 0
    ranks = {re.sub(r"[^a-z0-9]+", " ", k.lower()).strip(): v for k, v in policy["approver_rank"].items()}
    if r in ranks:
        return ranks[r]
    for k in sorted(ranks, key=len, reverse=True):
        if k and re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", r):
            return ranks[k]
    return None


def check_rules(d, policy, has_approver=True, has_expiry=False):
    # a waived or cut uplift is a review term like the policy's own: it escalates one level
    review = {term_key(t) for t in policy["review_terms"]} | {"uplift_below_standard"}
    std_uplift = policy.get("standard_uplift_pct")
    up = num(d.get("uplift_pct")) if d.get("uplift_pct") not in (None, "") else None
    if std_uplift is not None and up is not None and up < std_uplift - 1e-9 and "uplift_below_standard" not in d["terms"]:
        # removing or cutting the standard uplift is a concession like a discount: a non-standard term
        d["terms"].append("uplift_below_standard")
        issue(d, "medium", "uplift_below_standard", f"renewal uplift {up:g}% is below the standard {std_uplift:g}%: "
              "waiving or cutting an uplift is a concession and needs approval like a discount")
    has_review_terms = any(t in review for t in d["terms"])
    tiers = tiers_for(d, policy)
    base_idx = tier_index(d["discount"], policy, tiers)
    idx = base_idx
    floor = policy["line_share_floor_pct"] / 100
    for li in d.get("line_info", []):
        li_idx = tier_index(li["discount"], policy, tiers)
        if li_idx <= base_idx or not d["list_total"]:
            continue
        share = li["list"] / d["list_total"]
        if share >= floor:
            idx = max(idx, li_idx)
            note = "sets the approval level for the deal"
        else:
            note = f"under the {policy['line_share_floor_pct']}% line-value floor {LABEL}, so it doesn't set the deal's level; check it isn't hidden"
        issue(d, "medium" if share < floor else "low", "line_discount",
              f"{li['product']} line ({share:.0%} of deal value) is discounted {li['discount']:g}%, which on its own "
              f"needs {tiers[li_idx]['approver']}: {note}")
    eff = d.get("effective_discount")
    eff_sets = eff is not None and tier_index(eff, policy, tiers) > idx
    if eff_sets:
        idx = tier_index(eff, policy, tiers)
        issue(d, "medium", "effective_discount",
              f"effective discount {eff:g}% (headline {d['discount']:g}%, "
              + ("1 free month (assumed)" if d["free_months_assumed"] else f"{d['free_months']:g} free months")
              + f" over {d['term']:g} months) needs {tiers[idx]['approver']}: the effective rate sets the approval level")
    # when the effective rate already priced in the free months, they don't escalate a second time
    escalating = [t for t in d["terms"] if t in review and not (eff_sets and t == "free_months")]
    if escalating:
        idx = min(idx + 1, len(tiers) - 1)
    # any non-standard term or custom line needs a recorded approval, whatever the discount: at least the
    # first tier with an approver (shared with revops-cpq)
    custom = d.get("custom_lines") or []
    if (d["terms"] or custom) and approver_rank(tiers[idx]["approver"], policy) == 0:
        idx = next((i for i, t in enumerate(tiers) if approver_rank(t["approver"], policy) > 0), idx)
    d["required_approver"] = tiers[idx]["approver"]
    d["approval_basis"] = max([d["discount"]] + [li["discount"] for li in d.get("line_info", [])
                                                 if d["list_total"] and li["list"] / d["list_total"] >= floor]
                              + ([eff] if eff_sets else []))
    need = approver_rank(d["required_approver"], policy)
    if has_approver:
        recorded = d.get("approver_role") or ""
        got = approver_rank(recorded, policy)
        if got is None:
            issue(d, "medium", "approver_unrecognised",
                  f"approver not recognised: add it to approver_rank (recorded '{recorded}', needed {d['required_approver']})")
        elif got == 0 and need > 0 and (d["terms"] or custom) and not escalating and \
                d["approval_basis"] <= tiers[0]["max_discount"] + 1e-9:
            what = ", ".join(d["terms"] + [f"custom line {c}" for c in custom])
            issue(d, "high", "nonstandard_unapproved",
                  f"non-standard terms or custom lines ({what}) with no approval recorded; needed {d['required_approver']}")
        elif got < need:
            issue(d, "high", "under_approved",
                  f"{d['approval_basis']:g}% {'effective ' if eff_sets else ''}discount"
                  f"{' with non-standard terms' if escalating else ''} "
                  f"needed {d['required_approver']}, approved by {recorded or 'nobody'}")
    closed, approved = date(d.get("close_date")), date(d.get("approved_at"))
    if closed and approved and approved > closed:
        issue(d, "high", "approved_after_close", f"approved {approved}, after the deal closed on {closed}: the "
              "approval came too late to govern the terms signed")
    if d["discount"] >= policy["reason_required_from"] and not d.get("discount_reason"):
        issue(d, "medium", "no_reason", f"{d['discount']:g}% discount with no reason code")
    if has_review_terms or d["terms"]:
        shown = [("free months (no number given, assumed 1)" if t == "free_months" and d["free_months_assumed"] else t)
                 for t in d["terms"]]
        if has_review_terms:
            issue(d, "medium", "terms", "non-standard terms need finance/legal review: " + ", ".join(shown))
    pay = term_key(d.get("payment_terms") or "")
    if pay and pay not in {term_key(p) for p in policy["standard_payment_terms"]}:
        issue(d, "medium", "payment_terms", f"non-standard payment terms: {pay}")
    if d["term"] < policy["term_min"] or d["term"] > policy["term_max"]:
        issue(d, "low", "term_range", f"term of {d['term']:g} months is outside {policy['term_min']}-{policy['term_max']}")
    if has_expiry and d["discount"] > 0.05 and not d.get("discount_expiry"):
        issue(d, "low", "no_expiry", f"{d['discount']:g}% discount with no discount expiry date, so a renewal "
                                     "inherits it")


def flag_multi_year(won, policy):
    """Flag multi-year deals whose discount exceeds the 12-month deals' median by more than the
    policy's extra-discount allowance. Returns the 12-month median, or None if there are none."""
    twelve = [d["discount"] for d in won if d["term"] == 12]
    if not twelve:
        return None
    base = round(statistics.median(twelve), 1)
    for d in won:
        gap = round(d["discount"] - base, 1)
        if d["term"] > 12 and gap > policy["multi_year_discount_flag"]:
            issue(d, "medium", "multi_year",
                  f"multi-year discount of {d['discount']:g}% is {gap:g} points more than the 12-month median of "
                  f"{base:g}% (flag above {policy['multi_year_discount_flag']} points)")
    return base


# ---------- discount analysis ----------

def find_bunching(won, policy):
    """Per approval boundary B: won deals with a discount in [B - window, B] vs (B, B + window]. A
    discount at the line stays in the lower tier, so it counts as under it. Flagged when enough sit just
    under the line and they outnumber those just over it."""
    w = policy["bunching_window_points"]
    n = max(1, len(won))
    out = []
    for t in policy["tiers"]:
        b = t["max_discount"]
        if b >= 100:
            continue
        under = sum(1 for d in won if b - w <= d["discount"] <= b)
        over = sum(1 for d in won if b < d["discount"] <= b + w)
        out.append({"boundary": b, "under": under, "over": over, "under_share": round(under / n, 3),
                    "over_share": round(over / n, 3),
                    "flagged": under >= policy["bunching_min_under"] and under >= policy["bunching_ratio"] * over})
    return out


def repeat_exceptions(won, policy, has_segment=True):
    """Non-standard terms (and payment terms) granted on a large share of won deals, overall or
    within one segment. One finding per term and scope."""
    std_pay = {term_key(p) for p in policy["standard_payment_terms"]}

    def granted(d):
        out = set(d["terms"])
        pay = term_key(d.get("payment_terms") or "")
        if pay and pay not in std_pay:
            out.add(f"payment terms: {pay}")
        return out

    share, min_n = policy["repeat_exception_share"], policy["repeat_exception_min_deals"]
    groups = [("all won deals", won)]
    if has_segment:
        by_seg = defaultdict(list)
        for d in won:
            if (d.get("segment") or "").strip():
                by_seg[d["segment"].strip()].append(d)
        groups += sorted(by_seg.items())
    found, overall = [], set()
    for scope, deals in groups:
        if len(deals) < min_n:
            continue
        counts = Counter(t for d in deals for t in granted(d))
        for term, c in sorted(counts.items()):
            # a segment is reported only for terms that aren't already common across all won deals
            if c / len(deals) >= share and term not in overall:
                if scope == "all won deals":
                    overall.add(term)
                found.append({"term": term, "scope": scope, "deals": c, "of": len(deals),
                              "share": round(c / len(deals), 3), **rate_ci(c, len(deals), policy)})
    found.sort(key=lambda f: (-f["share"], f["term"], f["scope"]))
    return found

def quarter_end(day, fy_start):
    m0 = (day.month - fy_start) % 12          # months since fiscal year start
    q_end_offset = (m0 // 3) * 3 + 2           # last month of this fiscal quarter, as offset
    month = (fy_start - 1 + q_end_offset) % 12 + 1
    year = day.year + (1 if month < day.month else 0)
    nxt = dt.date(year + (month == 12), month % 12 + 1, 1)
    return nxt - dt.timedelta(days=1)


def add_months(d, n):
    y, mo = divmod(d.month - 1 + int(n), 12)
    y += d.year
    return dt.date(y, mo + 1, min(d.day, calendar.monthrange(y, mo + 1)[1]))


def month_span(a, b):
    """Months from a to b (b exclusive): whole calendar months, then the rest as a share of the next
    month. Invoices billed by the month bill the same amount for February as for March."""
    if b <= a:
        return 0.0
    n = (b.year - a.year) * 12 + b.month - a.month
    while n > 0 and add_months(a, n) > b:
        n -= 1
    rest_from = add_months(a, n)
    nxt = add_months(a, n + 1)
    return n + (b - rest_from).days / max(1, (nxt - rest_from).days)


def week_of_quarter(day, fy_start):
    qe = quarter_end(day, fy_start)
    qs = add_months(dt.date(qe.year, qe.month, 1), -2)
    return min(13, (day - qs).days // 7 + 1)


def quarter_label(day, fy_start):
    """"2026-Q1" with a calendar fiscal year; otherwise "FY2027-Q1", named by the year the fiscal year ends."""
    q = (day.month - fy_start) % 12 // 3 + 1
    if fy_start == 1:
        return f"{day.year}-Q{q}"
    begins = day.year if day.month >= fy_start else day.year - 1
    return f"FY{begins + 1}-Q{q}"


def currency_of(items, cur=lambda x: x.get("currency")):
    """{item id: currency group}. Items with no currency written join the only stated one; with two or more
    stated currencies they form their own "unstated" group, since they can't be added to either."""
    stated = sorted({cur(x) for x in items if cur(x)})
    return lambda x: cur(x) or ("unstated" if len(stated) > 1 or x.get("_many_currencies") else stated[0] if stated else "")


def realization(won, policy):
    """Price realization: net / price-book list, weighted by deal value, overall and by fiscal quarter,
    segment and rep. Annual values, so a deal's term doesn't weigh it. Never adds two currencies: each group is
    split by currency when the deals carry more than one."""
    groups = defaultdict(lambda: [0, 0.0, 0.0])
    fy = policy["fiscal_year_start_month"]
    cur = currency_of(won)
    for d in won:
        cd = date(d.get("close_date"))
        for dim, g in (("all", "all won deals"), ("quarter", quarter_label(cd, fy) if cd else "unknown"),
                       ("segment", d.get("segment") or "unknown"), ("rep", d.get("rep") or "unknown")):
            x = groups[(dim, g, cur(d))]
            x[0] += 1
            x[1] += d["list_total"]
            x[2] += d.get("net_total", d["net_annual"])
    order = {"all": 0, "quarter": 1, "segment": 2, "rep": 3}
    return [{"dimension": dim, "group": g, "deals": n, "list_value": round(lv, 2), "net_value": round(nv, 2),
             "realization_pct": round(100 * nv / lv, 1) if lv else None, "currency": c}
            for (dim, g, c), (n, lv, nv) in sorted(groups.items(), key=lambda kv: (order[kv[0][0]], kv[0][1], kv[0][2]))]


def ols_r2(rows):
    """R^2 of discount ~ 1 + ln(list size) + term years. Returns (r2, status)."""
    n = len(rows)
    if n < 10:
        return None, "too few deals"
    cols = [[math.log(max(r["list_total"], 1.0)) for r in rows], [r["term"] / 12.0 for r in rows]]
    cols = [c for c in cols if max(c) - min(c) > 1e-9]   # a constant column adds nothing
    y = [r["discount"] for r in rows]
    if not cols or max(y) - min(y) < 1e-9:
        return None, "not testable"
    X = [[1.0] + [c[i] for c in cols] for i in range(n)]
    k = 1 + len(cols)
    XtX = [[sum(X[i][a] * X[i][b] for i in range(n)) for b in range(k)] for a in range(k)]
    Xty = [sum(X[i][a] * y[i] for i in range(n)) for a in range(k)]
    A = [row[:] + [Xty[i]] for i, row in enumerate(XtX)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(A[r][c]))
        if abs(A[p][c]) < 1e-12:
            return None, "not testable"
        A[c], A[p] = A[p], A[c]
        for r in range(k):
            if r != c:
                f = A[r][c] / A[c][c]
                A[r] = [A[r][j] - f * A[c][j] for j in range(k + 1)]
    beta = [A[i][k] / A[i][i] for i in range(k)]
    mean = sum(y) / n
    ss_tot = sum((v - mean) ** 2 for v in y)
    ss_res = sum((y[i] - sum(beta[j] * X[i][j] for j in range(k))) ** 2 for i in range(n))
    return max(0.0, 1 - ss_res / ss_tot), "ok"


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes out of n, or (None, None) when n is 0."""
    if not n:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def rate_ci(k, n, policy):
    """n, the 95% Wilson interval and a small-sample flag, for a rate counted from k of n."""
    lo, hi = wilson(k, n)
    return {"n": n, "ci_low": None if lo is None else round(lo, 3), "ci_high": None if hi is None else round(hi, 3),
            "small_sample": n < policy["small_sample_n"]}


def ci_text(k, n, policy):
    lo, hi = wilson(k, n)
    if lo is None:
        return "-"
    return f"{lo * 100:.0f}-{hi * 100:.0f}%" + (" (small sample)" if n < policy["small_sample_n"] else "")


def band(dpct):
    return "0%" if dpct <= 0.05 else "0-10%" if dpct < 10 else "10-20%" if dpct < 20 else "20-30%" if dpct < 30 else "30%+"


def mean1(v):
    return round(statistics.mean(v), 1) if v else None


# A deal at 100% off (a trial, a promotional credit) is reported apart, not averaged in (wiki: average discount by band).
FULL_DISCOUNT = 99.5
SIMPLE_MEAN_BASIS = ("simple mean of per-deal discounts, each deal counted once whatever its size (avg_discount, "
                     "by_segment, late_avg, other_avg, vs_team and the rep outlier rule); the wiki's average discount "
                     "is the value-weighted figure beside it (weighted_discount, by_segment_weighted)")
WEIGHTED_BASIS = ("sum(list x discount) / sum(list) on each deal's first-year list value, one-time fees included, the "
                  "same base as the overall weighted discount; the wiki asks for the total contract value, which "
                  "differs only for ramp deals")


def weighted_cut(ds, cur):
    """The wiki's average discount for a group of won deals: sum(list x discount) / sum(list), i.e. 1 - sum(net) /
    sum(list), with the median deal discount beside it. 100% discounts are left out; a group in more than one currency
    gets no weighted figure (amounts in two currencies are never added)."""
    base = [d for d in ds if d["discount"] < FULL_DISCOUNT and d.get("list_total")]
    out = {"deals": len(base), "weighted_discount": None, "median_discount": None}
    if base:
        out["median_discount"] = round(statistics.median(d["discount"] for d in base), 1)
        if len({cur(d) for d in base}) == 1:
            ls = sum(d["list_total"] for d in base)
            ns = sum(d.get("net_total", d["net_annual"]) for d in base)
            out["weighted_discount"] = round(100 * (1 - ns / ls), 1)
    return out


def analyse_discounts(won, lost, policy):
    a = {}
    discs = [d["discount"] for d in won]
    cur = currency_of(won)
    by_cur = defaultdict(list)
    for d in won:
        by_cur[cur(d)].append(d)

    def wdisc(ds):
        ls = sum(d["list_total"] for d in ds)
        return 100 * (1 - sum(d.get("net_total", d["net_annual"]) for d in ds) / ls) if ls else 0.0
    # a value-weighted figure never adds two currencies: one per currency instead, and the single figure is None
    weighted = wdisc(won) if len(by_cur) <= 1 else None
    a["deals"] = len(won)
    a["weighted_discount"] = None if weighted is None else round(weighted, 1)
    if weighted is None:
        a["weighted_discount_by_currency"] = {c: round(wdisc(ds), 1) for c, ds in sorted(by_cur.items())}
    a["median_discount"] = round(statistics.median(discs), 1) if discs else 0
    a["share_discounted"] = round(sum(1 for x in discs if x > 0.05) / max(1, len(discs)), 3)
    a["bands"] = dict(Counter(band(x) for x in discs))
    team = statistics.mean(discs) if discs else 0
    a["simple_mean_basis"] = SIMPLE_MEAN_BASIS
    a["weighted_basis"] = WEIGHTED_BASIS
    by_rep = defaultdict(list)
    for d in won:
        by_rep[d.get("rep") or "unknown"].append(d)

    def rep_row(r, ds):
        v = [d["discount"] for d in ds]
        w = weighted_cut(ds, cur)
        return {"rep": r, "deals": len(v), "avg_discount": round(statistics.mean(v), 1),
                "vs_team": round(statistics.mean(v) / team, 2) if team else None,
                "weighted_discount": w["weighted_discount"], "median_discount": w["median_discount"]}
    a["by_rep"] = sorted((rep_row(r, ds) for r, ds in by_rep.items()), key=lambda x: (-x["avg_discount"], x["rep"]))
    # the rows keep their original four keys (consumers read them); the rule is on the simple mean
    a["rep_outliers"] = [{k: x[k] for k in ("rep", "deals", "avg_discount", "vs_team")} for x in a["by_rep"]
                         if x["deals"] >= policy["rep_min_deals"] and x["vs_team"]
                         and x["vs_team"] >= policy["rep_outlier_ratio"]]
    by_seg = defaultdict(list)
    for d in won:
        by_seg[d.get("segment") or "unknown"].append(d)
    a["by_segment"] = {s: round(statistics.mean(d["discount"] for d in v), 1) for s, v in by_seg.items()}
    a["by_segment_weighted"] = {s: weighted_cut(v, cur) for s, v in sorted(by_seg.items())}
    prod = defaultdict(lambda: {"list": 0.0, "net": 0.0, "deals": set(), "currencies": set()})
    for d in won:
        for li in d.get("line_info", []):
            p = prod[li["product"]]
            p["list"] += li["list"]
            p["net"] += li["net"]
            p["deals"].add(d["deal_id"])
            p["currencies"].add(cur(d))
    a["by_product"] = {k: {"deals": len(v["deals"]), "weighted_discount": None if len(v["currencies"]) > 1 else
                           round(100 * (1 - v["net"] / v["list"]), 1) if v["list"] else 0.0}
                       for k, v in sorted(prod.items())}
    late, rest, weeks, undated = [], [], defaultdict(list), 0
    fy = policy["fiscal_year_start_month"]
    for d in won:
        cd = date(d.get("close_date"))
        if not cd:
            undated += 1
            continue
        days = (quarter_end(cd, fy) - cd).days
        (late if days < policy["late_quarter_days"] else rest).append(d)
        weeks[week_of_quarter(cd, fy)].append(d)

    def disc(ds):
        return [d["discount"] for d in ds]
    a["quarter_end"] = {"late_deals": len(late), "late_avg": mean1(disc(late)), "other_avg": mean1(disc(rest)),
                        "undated": undated, "late_weighted": weighted_cut(late, cur)["weighted_discount"],
                        "other_weighted": weighted_cut(rest, cur)["weighted_discount"]}
    a["by_week_of_quarter"] = {str(w): {"deals": len(weeks[w]), "avg_discount": mean1(disc(weeks[w])),
                                        **{k: v for k, v in weighted_cut(weeks[w], cur).items() if k != "deals"}}
                               for w in range(1, 14) if weeks[w]}
    disc_only = [x for x in discs if x > 0.05]
    rounds = sum(1 for x in disc_only if abs(x - round(x / 5) * 5) < 0.05)
    a["round_number_share"] = round(rounds / len(disc_only), 3) if disc_only else 0
    r2, status = ols_r2(won) if len(by_cur) <= 1 else (None, "not assessed: currency mismatch")
    a["explained_by_size_and_term"] = None if r2 is None else round(r2, 3)
    a["explained_status"] = status
    if lost:
        wr = {}
        allb = Counter(band(d["discount"]) for d in won + lost)
        wonb = Counter(band(d["discount"]) for d in won)
        for b in ("0%", "0-10%", "10-20%", "20-30%", "30%+"):
            if allb[b]:
                wr[b] = {"deals": allb[b], "win_rate": round(wonb[b] / allb[b], 3), "wins": wonb[b],
                         **rate_ci(wonb[b], allb[b], policy)}
        a["win_rate_by_band"] = wr
        w = len(won) / (len(won) + len(lost))
        dd = None if weighted is None else weighted / 100
        a["break_even"] = {"win_rate": round(w, 3), "avg_discount": None if dd is None else round(weighted, 1),
                           "win_rate_multiplier_needed": round(1 / (1 - dd), 3) if dd is not None and dd < 1 else None,
                           **rate_ci(len(won), len(won) + len(lost), policy)}
    by_appr = defaultdict(list)
    for d in won:
        if d["discount"] > 0.05:
            by_appr[(d.get("approver_role") or "none")].append(d["discount"])
    a["practice_by_approver"] = {k: {"deals": len(v), "min": round(min(v), 1), "max": round(max(v), 1),
                                     "median": round(statistics.median(v), 1)} for k, v in by_appr.items()}
    hours, bhours, bh = [], [], tuple(dp.setting(policy, "business_hours"))
    for d in won:
        t = []
        for k in ("requested_at", "approved_at"):
            v = str(d.get(k) or "").strip().replace("Z", "+00:00")
            try:
                x = dt.datetime.fromisoformat(v) if v else None
            except ValueError:
                x = None
            t.append(x.replace(tzinfo=None) if x else None)
        if t[0] and t[1] and t[1] >= t[0]:
            hours.append((t[1] - t[0]).total_seconds() / 3600)
            bhours.append(dp.business_hours(t[0], t[1], bh))
    if hours:
        hs = sorted(hours)
        # kept as it was, in calendar hours, and labelled; the business-hours figure beside it is the one to quote
        a["approval_hours"] = {"n": len(hs), "median": round(statistics.median(hs), 1),
                               "p90": round(hs[min(len(hs) - 1, int(0.9 * len(hs)))], 1),
                               "clock": "calendar hours from the deals file's requested_at to approved_at"}
        a["approval_business_hours"] = {**dp.stats(bhours, 0.9), "business_hours": list(bh),
                                        "clock": "business hours (Monday to Friday, public holidays not known) from "
                                                 "the deals file's requested_at to approved_at; no stop for time "
                                                 "waiting on the rep (the deals file can't show it)"}
    return a


# ---------- reconciliation ----------

def period_months(payment_terms):
    p = (payment_terms or "").lower()
    for words, n in ((("month",), 1), (("quarter",), 3), (("semi", "half", "biannual"), 6),
                     (("annual", "year", "upfront"), 12)):
        if any(w in p for w in words):
            return n
    return None


def overlap(a0, a1, b0, b1):
    return max(0, (min(a1, b1) - max(a0, b0)).days)


def contract_years(d, anchor, uplift, amends, fmt=money):
    """Contract years from `anchor`: expected amount with uplift, free months off year 1, a final
    partial year prorated, and amendments from their effective date."""
    annual, term = d.get("recurring_annual", d["net_annual"]), d["term"]
    end = add_months(anchor, term)
    years = []
    for k in range(max(1, math.ceil(term / 12))):
        ys, months = add_months(anchor, 12 * k), min(12, term - 12 * k)
        ye = min(add_months(anchor, 12 * (k + 1)), end)
        full_days = (add_months(anchor, 12 * (k + 1)) - ys).days
        exp = annual * (1 + uplift) ** k * months / 12
        if k == 0 and d["free_months"]:
            exp -= annual * d["free_months"] / 12
        note, base = "", exp
        for eff, chg in amends:
            part = chg * overlap(eff, dt.date.max, ys, ye) / full_days
            if part:
                exp += part
                note = f"; includes an amendment of {fmt(chg)} a year from {eff}"
        years.append({"k": k, "ys": ys, "ye": ye, "months": months, "exp": max(0.0, exp), "note": note,
                      "base": base, "full_days": full_days})
    return years


def prepaid_split(ps, pe, amt, years, invs, fee, tol, as_of, snap):
    """One invoice for several whole contract years priced differently (a ramp, an uplift, an amendment): {year: amount}.
    A split by days would call the cheap year overbilled and the dear one underbilled although the total is right. So
    each year gets its own price, and any difference in the total falls on the latest year begun. None (split by days)
    unless the invoice covers whole years on its own (or with amendments prepaid to the same end) and a split by days would
    show one year over and another under."""
    hit = [y for y in years if ps < y["ye"] and pe > y["ys"]]
    if len(hit) < 2 or abs((ps - hit[0]["ys"]).days) > snap or abs((pe - hit[-1]["ye"]).days) > snap:
        return None
    due = {y["k"]: y["exp"] + (fee if y["k"] == 0 else 0.0) for y in hit}
    others = [x for x in invs if x[0] < pe and (x[1] or x[0] + dt.timedelta(days=1)) > ps and (x[0], x[1], x[2]) != (ps, pe, amt)]
    if others:
        # what an amendment added, prepaid on its own invoice to the same end: right when everything billed is everything due.
        # This invoice then carries each year's price less the days the others put there
        total = sum(due.values())
        if any(not x[1] or x[0] <= ps or abs((x[1] - pe).days) > snap for x in others) \
                or abs(amt + sum(x[2] for x in others) - total) > tol * total:
            return None
        for x in others:
            for y in hit:
                due[y["k"]] -= x[2] * overlap(x[0], x[1], y["ys"], y["ye"]) / max(1, (x[1] - x[0]).days)
        return due
    by_day = {y["k"]: amt * (y["ye"] - y["ys"]).days / (hit[-1]["ye"] - hit[0]["ys"]).days for y in hit}
    off = [by_day[k] - due[k] for k in due]
    if not (any(o > 0 for o in off) and any(o < 0 for o in off)):
        return None
    begun = [y["k"] for y in hit if y["ys"] <= as_of] or [hit[0]["k"]]
    gap = amt - sum(due.values())
    if abs(gap) > tol * sum(due.values()):
        due[begun[-1]] += gap
    return due


NOT_BILLED = {"void", "voided", "failed", "draft", "uncollectible", "cancelled", "canceled", "deleted", "written_off"}
BILLED = {"paid", "open", "sent", "issued", "posted", "due", "overdue", "past_due", "unpaid", "partially_paid",
          "pending", "finalized", "finalised", "outstanding", "settled", "closed"}
CREDIT_TYPES = {"credit", "credit_note", "credit_notes", "creditnote", "credit_memo", "creditmemo", "cn",
                "refund", "refunds", "refund_note"}


def is_credit(invoice_type):
    return term_key(invoice_type or "") in CREDIT_TYPES


def billing_period(invs, d):
    """Billing period in months: from the invoice periods, else payment terms, else the spacing between
    invoices, else 12."""
    explicit = [round((x[1] - x[0]).days / 30.44) for x in invs if x[1]]
    starts = [x[0] for x in invs]
    spacing = [round((b - a).days / 30.44) for a, b in zip(starts, starts[1:]) if (b - a).days > 0]
    L = (int(statistics.median(explicit)) if explicit else None) or period_months(d.get("payment_terms")) \
        or (int(statistics.median(spacing)) if len(spacing) >= 2 and statistics.median(spacing) >= 1 else None) or 12
    return max(1, min(12, L))


def merge_spans(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def inv_name(x):
    return f"invoice {x[3]}" if x[3] else f"an invoice from {x[0]}"


def double_billed(invs, L, yearly, tol, credits=(), share=0.5, credit_days=60):
    """Duplicates among the invoices. A pair overlaps by at least `share` of the shorter period, has the
    same amount within the tolerance, and together bills more than the rate in force for that period
    (uplifts and amendments included), so an upsell billed on its own invoice or two lines billed
    separately are not pairs. Returns (pairs as (kept, duplicate), cancelled as (duplicate, credit)):
    a credit note for the duplicate's amount, inside its period or, with no period of its own, dated
    within `credit_days` of it, cancels it. What the other invoices bill for the same span counts
    against the rate, so a top-up invoice billed twice on top of a prepaid year pairs."""
    # without a period end an invoice runs one billing period, cut at the next later start (as in the year checks)
    span = []
    for i, x in enumerate(invs):
        nxt = [y[0] for y in invs[i + 1:] if y[0] > x[0]]
        span.append((x[0], x[1] or min([add_months(x[0], L)] + nxt[:1])))
    pairs, cancelled, used, used_credits = [], [], set(), set()
    for i, a in enumerate(invs):
        for j in range(i + 1, len(invs)):
            b = invs[j]
            if i in used or j in used or a[2] <= 0 or b[2] <= 0:
                continue
            (a0, a1), (b0, b1) = span[i], span[j]
            shorter = min((a1 - a0).days, (b1 - b0).days)
            if shorter <= 0 or overlap(a0, a1, b0, b1) < shorter * share:
                continue
            if abs(a[2] - b[2]) > tol * max(a[2], b[2]):
                continue
            lo, hi = min(a0, b0), max(a1, b1)
            expected = sum(yearly(lo + dt.timedelta(days=n)) for n in range((hi - lo).days)) / 365
            # what the other invoices already bill for the span (a base invoice under a top-up pair)
            others = sum(x[2] * overlap(s0, s1, lo, hi) / max(1, (s1 - s0).days)
                         for n, (x, (s0, s1)) in enumerate(zip(invs, span))
                         if n not in (i, j) and n not in used and x[2] > 0)
            if expected <= 0 or a[2] + b[2] <= expected - others + tol * expected:
                continue
            used.add(j)
            cancel = next((c for c in credits if id(c) not in used_credits and abs(abs(c[2]) - b[2]) <= tol * b[2]
                           and (b0 <= c[0] < b1 or (c[1] is None and b0 <= c[0] <= b1 + dt.timedelta(days=credit_days)))),
                          None)
            if cancel is not None:
                used_credits.add(id(cancel))
                cancelled.append((b, cancel))
            else:
                pairs.append((a, b))
    return pairs, cancelled


def usage_in_arrears(rows, tol):
    """Invoices with no charge type that decides, read as usage billed in arrears: dated after the end of
    the period they bill, for a period another invoice already bills (at least half of it) for a
    different amount. Commitments are billed in advance and overage in arrears (Datadog, Snowflake 10-Ks),
    so such an invoice is consumption on top of the commitment, not a second bill for it. A late invoice
    for a period nobody else billed (a catch-up) stays recurring. Returns the ids of the rows."""
    spans = []
    for v in rows:
        if term_key(v.get("status") or "") in NOT_BILLED or is_credit(v.get("invoice_type")):
            continue
        ps, pe, idate = date(v.get("period_start")), date(v.get("period_end")), date(v.get("invoice_date"))
        if ps and pe and pe >= ps:
            spans.append((v, ps, pe + dt.timedelta(days=1), idate, num(v.get("amount"), 0.0)))
    out = set()
    for v, ps, pe, idate, amt in spans:
        if charge_kind(v.get("charge_type")) or not idate or idate < pe:
            continue
        for w, ps2, pe2, idate2, amt2 in spans:
            if w is v or (idate2 and idate2 >= pe2):
                continue
            if overlap(ps, pe, ps2, pe2) >= 0.5 * (pe - ps).days and abs(amt - amt2) > tol * max(abs(amt2), 1.0):
                out.add(id(v))
                break
    return out


def reconcile(won, invoices, policy, as_of, amendments=None, stats=None, run_currencies=()):
    """Booked vs billed per contract year. Invoices are spread over contract years by the days
    their service period overlaps each year; the year in progress is compared pro rata."""
    stats = stats if stats is not None else {}
    stats.update({"deals_without_start": 0, "invoices_without_date": 0, "not_assessed": {}})
    not_billed, unknown_status, n_credits = Counter(), Counter(), 0
    by_deal = defaultdict(list)
    for v in invoices:
        if v.get("deal_id"):
            by_deal[v["deal_id"]].append(v)
    amends, amend_meta, sourced = defaultdict(list), defaultdict(list), defaultdict(list)
    won_ids = {d["deal_id"]: d for d in won}
    for x in amendments or []:
        eff, chg = date(x.get("effective_date")), num(x.get("annual_change"))
        if x.get("deal_id"):
            amend_meta[x["deal_id"]].append(money_of(x, "annual_change")[1:])
        if x.get("deal_id") and eff and chg is not None:
            amends[x["deal_id"]].append((eff, chg))
            src = x.get("source_deal_id") or ""
            if src and src != x["deal_id"]:
                sourced[x["deal_id"]].append((eff, chg, src))
    # a won deal named as an amendment's source, with no invoices of its own, is billed on the parent
    on_parent = {src for parent, xs in sourced.items() if parent in won_ids for _, _, src in xs
                 if not any(term_key(v.get("status") or "") not in NOT_BILLED for v in by_deal.get(src, []))}
    ex = []
    tol = policy["recon_tolerance_pct"] / 100
    gap_days, tw = policy["billing_gap_days"], policy["timing_window_days"]

    dcur = None
    run_cur = sorted(run_currencies)

    def mo(x):
        return money(x, dcur)

    def add(d, kind, label, amount, detail):
        ex.append({"deal_id": d["deal_id"], "account": d.get("account", ""), "check": kind, "label": label,
                   "amount_at_stake": round(amount, 2), "detail": detail, "currency": dcur or ""})

    for d in won:
        if d["deal_id"] in on_parent:
            stats["billed_on_parent"] = stats.get("billed_on_parent", 0) + 1
            continue
        start = date(d.get("contract_start")) or date(d.get("close_date"))
        if not start:
            stats["deals_without_start"] += 1
            continue
        if start > as_of:
            continue
        # billed amounts are compared with the deal only in the deal's currency, and only when all of them read
        billed = [v for v in by_deal.get(d["deal_id"], []) if term_key(v.get("status") or "") not in NOT_BILLED]
        meta = [money_of(v, "amount")[1:] for v in billed] + amend_meta.get(d["deal_id"], [])
        why = "unreadable amount" if any(bad for _, bad in meta) else \
            None if same_currency(d.get("currency"), *[c for c, _ in meta]) else "currency mismatch"
        if why:
            stats["not_assessed"].setdefault(why, []).append(d["deal_id"])
            continue
        # no currency written anywhere for this deal: it joins the run's only currency, else it is "unstated"
        dcur = d.get("currency") or next((c for c, _ in meta if c), None) or \
            (run_cur[0] if len(run_cur) == 1 else "unstated" if run_cur else None)
        annual = d.get("recurring_annual", d["net_annual"])
        fee = d.get("one_time", 0.0)
        uplift = num(d.get("uplift_pct"), 0.0) / 100
        term = d["term"]
        snap = policy["anniversary_snap_days"]

        invs, credits, fee_billed, labelled = [], [], 0.0, False
        usage_billed, usage_rows = 0.0, 0
        arrears = usage_in_arrears(by_deal.get(d["deal_id"], []), tol) if policy.get("infer_usage_from_dates", True) else set()
        inferred_amt, inferred_n = 0.0, 0
        for v in by_deal.get(d["deal_id"], []):
            st = term_key(v.get("status") or "")
            if st in NOT_BILLED:          # void, draft, failed, uncollectible: never billed
                not_billed[st] += 1
                continue
            if st and st not in BILLED:
                unknown_status[st] += 1   # read as billed, and counted in the report
            ps = date(v.get("period_start")) or date(v.get("invoice_date"))
            if not ps:
                stats["invoices_without_date"] += 1
                continue
            pe = date(v.get("period_end"))
            amt = num(v.get("amount"), 0.0)
            credit = is_credit(v.get("invoice_type"))
            if credit:
                amt = -abs(amt)           # credit notes and refunds net against billed, whatever sign the export uses
                n_credits += 1
            # usage and overage billed as consumed, in arrears, are not the commitment: kept out of booked vs
            # billed (they need the usage export and the contract overage rate), and never set `labelled`
            if charge_kind(v.get("charge_type")) == "usage" or id(v) in arrears:
                usage_billed += amt
                usage_rows += 1
                ub = stats.setdefault("usage_billing", {"deals": 0, "invoices": 0, "inferred_from_dates": 0})
                ub["invoices"] += 1
                ub["inferred_from_dates"] += id(v) in arrears
                if id(v) in arrears:
                    inferred_amt += amt
                    inferred_n += 1
                continue
            if charge_kind(v.get("charge_type")):
                labelled = True
                if charge_kind(v["charge_type"]) == "one_time":   # a one-time row is compared with the fee
                    fee_billed += amt
                    continue
            x = [ps, pe + dt.timedelta(days=1) if pe and pe >= ps else None, amt, v.get("invoice_id") or ""]
            (credits if credit else invs).append(x)
        age0 = (as_of - start).days
        if usage_rows:
            stats["usage_billing"]["deals"] += 1
            add(d, "usage billed in arrears", "not assessed: usage billed in arrears (needs usage export)",
                usage_billed, f"{usage_rows} invoice{'s' if usage_rows > 1 else ''} bill usage or overage as consumed, "
                f"{mo(usage_billed)} in all; left out of booked vs billed, which covers the commitment. Check them "
                "against the usage export and the contract's overage rate; steady overage is an expansion signal"
                + (f". {inferred_n} of them {'were' if inferred_n > 1 else 'was'} inferred from dates only (no charge_type: "
                   "billed after the period, on a period already billed): if not usage, that is possible overbilling of "
                   f"{mo(inferred_amt)}; add charge_type to the export, or set infer_usage_from_dates to false"
                   if inferred_n else ""))
        if labelled and fee_billed > fee * (1 + tol) + 0.005:
            add(d, "one-time fee overbilled", "possible overbilling (customer risk)", fee_billed - fee,
                f"one-time charges billed {mo(fee_billed)}, booked {mo(fee)}")
        elif labelled and fee and fee_billed < fee * (1 - tol) and age0 > gap_days:
            add(d, "one-time fee underbilled", "possible timing difference" if age0 <= tw else "possible leakage",
                fee - fee_billed, f"one-time charges billed {mo(fee_billed)}, booked {mo(fee)}")
        fee_off = 0.0 if labelled else fee   # unlabelled invoices: the fee is taken off year 1's billing
        invs.sort(key=lambda x: x[0])
        deal_amends = amends.get(d["deal_id"], [])

        def yearly(day):
            """Annual rate in force on `day`: uplifted by contract year, plus amendments already effective."""
            k = max(0, (day - start).days // 365)
            return annual * (1 + uplift) ** k + sum(chg for eff, chg in deal_amends if eff <= day)

        # one amount the size of a year's billing, with no period end and no other invoice starting within
        # the year, is an annual prepayment, whatever the payment terms say
        for x in invs:
            yr_end = add_months(x[0], 12) - dt.timedelta(days=snap)
            if x[1] is None and annual > 0 and abs(x[2] - yearly(x[0])) <= tol * yearly(x[0]) \
                    and not any(x[0] < y[0] < yr_end for y in invs):
                x[1] = add_months(x[0], 12)
        L = billing_period(invs, d)
        pairs, cancelled = double_billed(invs, L, yearly, tol, credits, policy["double_billing_overlap"],
                                         policy["credit_match_days"])
        for keep, dup in pairs:
            add(d, "possible double billing", "possible overbilling (customer risk)", dup[2],
                f"{inv_name(keep)} and {inv_name(dup)} both bill the period from {dup[0]} for {mo(dup[2])}; "
                "the second is left out of the year checks")
            invs.remove(dup)
        for dup, credit in cancelled:   # a duplicate and the credit note that reverses it both drop out
            invs.remove(dup)
            credits.remove(credit)
        L = billing_period(invs, d)
        starts = [x[0] for x in invs]

        if not invs:
            years = contract_years(d, start, uplift, amends.get(d["deal_id"], []), mo)
            if credits:
                stats["credits_without_invoice"] = stats.get("credits_without_invoice", 0) + len(credits)
            age = (as_of - start).days
            if age > gap_days:
                label = "possible timing difference" if age <= tw else "possible leakage"
                due = fee_off + sum(y["exp"] if (L >= 12 or y["ye"] <= as_of) else y["exp"] * min(1.0, ((as_of - y["ys"]).days + 1) / (y["ye"] - y["ys"]).days)
                          for y in years if y["ys"] <= as_of)
                if due > 0.005:   # nothing recurring due: one-time charges were checked against the fee above
                    add(d, "no invoice", label, due, f"contract started {start}, {age} days ago, no invoice found")
            continue

        # Late start: if every invoice sits on a schedule that starts at the first invoice, the
        # whole contract was shifted, so contract years are measured from the first invoice.
        first = starts[0]
        gap = (first - start).days
        free_days = 0
        if d["free_months"] and L < 12:   # monthly or quarterly billing takes free months as skipped invoices
            free_start = add_months(start, d["free_months"])
            free_days = (free_start - start).days
            if first >= free_start - dt.timedelta(days=snap):
                gap = max(0, (first - free_start).days)   # free months taken as un-invoiced months
        anchor, shifted = start, False
        if gap > gap_days:
            grid = [add_months(first, L * n) for n in range(int(term // L) + 2)]
            if all(any(abs((ps - g).days) <= snap for g in grid) for ps in starts):
                anchor, shifted = first, True
        years = contract_years(d, anchor, uplift, amends.get(d["deal_id"], []), mo)
        if not d["term_known"]:
            # no term on file (evergreen or left blank): the contract runs as long as it is invoiced, so later
            # invoices are later contract years, not a first year billed twice
            last = max(x[1] or add_months(x[0], L) for x in invs)
            ran = math.ceil(round(month_span(anchor, last), 2) - 0.05)
            if ran > term:
                term = ran
                years = contract_years({**d, "term": ran}, anchor, uplift, amends.get(d["deal_id"], []), mo)
        end = add_months(anchor, term)
        for x in invs:
            for ys in [y["ys"] for y in years] + [end]:
                shift = (ys - x[0]).days
                if 0 < abs(shift) <= snap:
                    x[0] = ys
                    x[1] = x[1] + dt.timedelta(days=shift) if x[1] else None
                    break
        invs.sort(key=lambda x: x[0])
        for i, x in enumerate(invs):
            if x[1] is None:
                x[1] = add_months(x[0], L)
                if i + 1 < len(invs) and invs[i + 1][0] > x[0]:
                    x[1] = min(x[1], invs[i + 1][0])

        alloc = [0.0] * len(years)
        spans = [[] for _ in years]
        # a credit with no period end nets on its own date; credits never count as days invoiced
        for ps, pe, amt, iid in invs + [[c[0], c[1] or c[0] + dt.timedelta(days=1), c[2], None] for c in credits]:
            days = max(1, (pe - ps).days)
            whole = prepaid_split(ps, pe, amt, years, invs, fee_off, tol, as_of, snap) if iid is not None else None
            for y in years:
                lo = dt.date.min if y["k"] == 0 else y["ys"]
                hi = dt.date.max if y["k"] == len(years) - 1 else y["ye"]
                alloc[y["k"]] += whole.get(y["k"], 0.0) if whole else amt * overlap(ps, pe, lo, hi) / days
                if iid is not None and overlap(ps, pe, y["ys"], y["ye"]):
                    spans[y["k"]].append((max(ps, y["ys"]), min(pe, y["ye"])))
        covered_spans = [merge_spans(sp) for sp in spans]   # days invoiced, counted once however many invoices
        cover = [sum((b - a).days for a, b in sp) for sp in covered_spans]
        alloc[0] -= fee_off

        def holes(k, ys, ye):
            """Gaps before as-of with a later invoice in the same year: a period skipped, not the next
            invoice still to come. A gap counts from half a billing period (at least the anniversary
            snap, at most the billing gap). Year 1's leading gap is a late start, and year 1's free
            months may be taken as skipped months anywhere in it."""
            sp = covered_spans[k]
            min_gap = max(snap, min(gap_days, L * 30.44 / 2))
            out, prev_end = [], (sp[0][1] if k == 0 and sp else ys)
            for a, b in sp[1:] if k == 0 else sp:
                if (a - prev_end).days > min_gap and a <= as_of:
                    out.append((prev_end, a))
                prev_end = max(prev_end, b)
            if k == 0 and free_days and sum((b - a).days for a, b in out) <= free_days + snap:
                return []
            return out

        # an amendment sold on its own deal: its billing is checked against that deal, in the contract year
        # it takes effect (later years bill it as part of the parent's rate)
        absorbed_am = [0.0] * len(years)
        lines = invs + [[c[0], c[1] or c[0] + dt.timedelta(days=1), c[2], None] for c in credits]

        def billed_in(win):   # prorated by months, the way invoices are billed
            return sum(amt * month_span(max(ps, a), min(pe, b)) / (month_span(ps, pe) or 1)
                       for ps, pe, amt, _ in lines for a, b in win)

        def months_in(win, since=dt.date.min):
            return sum(month_span(max(a, since), b) for a, b in win)

        for eff, chg, src in sourced.get(d["deal_id"], []):
            age_a = (as_of - eff).days
            y = next((y for y in years if y["ys"] <= eff < y["ye"]), None)
            if age_a <= gap_days or y is None or chg <= 0:
                continue
            k = y["k"]
            before = [(a, min(b, eff)) for a, b in covered_spans[k] if a < eff]
            after = [(max(a, eff), b) for a, b in covered_spans[k] if b > eff]
            m_before, m_after = months_in(before), months_in(after)
            if not m_after:
                continue   # nothing invoiced since it took effect: the parent's own checks cover that
            d_after = sum((b - a).days for a, b in after)
            rest = list(deal_amends)
            rest.remove((eff, chg))
            exp_a = chg * m_after / 12
            if m_before >= 0.9:   # the rate billed just before it took effect, against the rate after
                others = sum(c2 * months_in(after, e2) / 12 for e2, c2 in rest if e2 >= eff)
                implied = billed_in(after) - billed_in(before) * m_after / m_before - others
            else:                 # took effect at the start of the year: against the contracted base rate
                others = sum(c2 * months_in(after, e2) / 12 for e2, c2 in rest)
                implied = billed_in(after) - y["base"] * m_after / max(y["months"], 1e-9) - others
            short = exp_a - implied
            if short > tol * exp_a and short > 0.005:
                absorbed_am[k] += short
                sd = won_ids.get(src, {})
                ex.append({"deal_id": src, "account": sd.get("account") or d.get("account", ""),
                           "check": "amendment not invoiced" if implied <= tol * exp_a else "amendment underbilled",
                           "label": "possible timing difference" if age_a <= tw else "possible leakage",
                           "amount_at_stake": round(short, 2), "currency": dcur or "",
                           "detail": f"billed on {d['deal_id']} through an amendment of {mo(chg)} a year from {eff}; "
                                     f"expected {mo(exp_a)} for the {d_after} days invoiced since, billed "
                                     f"{mo(max(0.0, implied))}"})

        late_amt = 0.0
        first = invs[0][0]
        if gap > gap_days and annual > 0:
            late_amt = 0.0 if shifted else annual * gap / 365
            label = ("possible timing difference — check the service start date"
                     if gap <= policy["late_start_timing_days"] else "possible leakage")
            add(d, "late billing start", label, annual * gap / 365,
                f"billing starts {starts[0]}, {gap} days after contract start {start}; check the service start date"
                + ("; the invoices follow the later date, so contract years are measured from it" if shifted else ""))

        for y in years:
            k, ys, ye, exp = y["k"], y["ys"], y["ye"], y["exp"]
            if ys > as_of or exp <= 0 and alloc[k] <= 0:
                continue
            ydays = (ye - ys).days
            got = alloc[k]
            done = ye <= as_of
            covered = cover[k] >= ydays - policy["anniversary_snap_days"]
            started_here = any(ys <= x[0] < ye for x in invs) or (k == 0 and first < ys)
            age = (as_of - ys).days
            strict = done or covered
            owed = exp if (strict or L >= 12) else exp * min(1.0, (age + 1) / ydays)
            if not started_here and not covered and age > gap_days and got < owed * (1 - tol):
                label = "possible timing difference" if age <= tw else "possible leakage"
                add(d, f"year {k + 1} not invoiced", label, max(0.0, owed - got),
                    f"year {k + 1} began {ys}; no invoice starts in it{y['note']}")
                continue
            late_k = late_amt if (strict and k == 0) else 0.0   # already reported as a late billing start
            absorbed = late_k + absorbed_am[k]                   # or against an amendment's own deal
            if strict:
                due = exp
                basis = f"expected {mo(exp)}"
            else:
                # year in progress: check the rate on the days invoiced so far, amendments where they fall
                due = y["base"] * cover[k] / ydays + sum(chg * overlap(eff, dt.date.max, a0, a1) / y["full_days"]
                                                         for eff, chg in deal_amends for a0, a1 in covered_spans[k])
                basis = f"expected {mo(due)} for the {cover[k]} days invoiced so far"
            # free months may be spread over year 1 or taken as months with no invoice
            due_hi = due if (strict or k or not free_days) else \
                (exp + annual * d["free_months"] / 12) * cover[k] / ydays
            if got < due * (1 - tol) and due - absorbed - got > tol * exp:
                # amendment billing is netted out of both years, so only the base rate is compared
                prev = alloc[k - 1] - (years[k - 1]["exp"] - years[k - 1]["base"]) if k >= 1 else None
                prev_rate = annual * (1 + uplift) ** (k - 1)
                base_due = y["base"] * (1.0 if strict else cover[k] / ydays)
                got_base = got - (due - base_due)
                same = k >= 1 and y["base"] > 0 and \
                    abs(got_base - prev_rate * base_due / y["base"]) <= tol * max(got_base, 1.0)
                if uplift and prev and same and abs(prev - prev_rate) <= tol * prev_rate:
                    add(d, "uplift not applied", "possible leakage", due - got,
                        f"year {k + 1} billed {mo(got)} at the year {k} rate; contract has a {uplift:.0%} uplift"
                        f"{y['note']}")
                else:
                    add(d, f"year {k + 1} underbilled", "possible leakage", due - absorbed - got,
                        f"{basis}, billed {mo(got)}{y['note']}"
                        + (f"; {mo(late_k)} of the gap is counted under late billing start" if late_k else "")
                        + (f"; {mo(absorbed_am[k])} of the gap is reported against the amendment's own deal"
                           if absorbed_am[k] else "")
                        + (f"; a {mo(fee_off)} one-time fee was taken off year 1's billing" if k == 0 and fee_off else ""))
            elif got > due_hi * (1 + tol) and got - due_hi > tol * exp:
                add(d, f"year {k + 1} overbilled", "possible overbilling (customer risk)", got - due_hi,
                    f"{basis}, billed {mo(got)}{y['note']}"
                    + (f" after taking off a {mo(fee_off)} one-time fee" if k == 0 and fee_off else ""))
            elif not strict and age > gap_days and holes(k, ys, ye):
                hs = holes(k, ys, ye)
                hdays = sum((b - a).days for a, b in hs)
                age_h = (as_of - hs[0][0]).days
                add(d, f"year {k + 1} underbilled", "possible timing difference" if age_h <= tw else "possible leakage",
                    exp * hdays / ydays,
                    "no invoice covers " + ", ".join(f"{a} to {b - dt.timedelta(days=1)}" for a, b in hs)
                    + f", though later periods of year {k + 1} are invoiced{y['note']}")
            elif not strict and age > gap_days:
                lag = min(age + 1, ydays) - cover[k] - L * 30.44 - (free_days if k == 0 else 0)
                if lag > 0:
                    short = exp * (min(age + 1, ydays) - cover[k]) / ydays
                    add(d, f"year {k + 1} underbilled", "possible leakage", short,
                        f"invoices cover {cover[k]} of the {min(age + 1, ydays)} days of year {k + 1} so far "
                        f"(more than one billing period behind as of {as_of}){y['note']}")
    if not_billed:
        stats["invoices_not_billed"] = dict(not_billed)
    if unknown_status:
        stats["unknown_invoice_status"] = dict(unknown_status)
    if n_credits:
        stats["credit_notes"] = n_credits
    ex.sort(key=lambda e: (e["currency"], -e["amount_at_stake"], e["deal_id"]))   # ranked within each currency
    return ex


# ---------- main ----------

def run(a):
    policy = load_policy(a.policy)
    policy_source = os.path.basename(a.policy) if a.policy else "default (no policy supplied)"
    notes = {"parse_failures": {}, "date_orders": {}}
    lines, dcols = read_table(a.deals, "deals")
    book, _bcols = read_table(a.price_book, "book")
    if not lines or not book:
        raise InputError("deals and price book must have rows")
    if "deal_id" not in dcols:
        raise InputError("the deals file needs a deal ID column (deal_id, opportunity_id or quote_id)")
    invoices, icols = read_table(a.invoices, "invoices") if a.invoices else ([], set())
    amendments, acols = read_table(a.amendments, "amendments") if a.amendments else ([], set())
    tables = (("deals", lines), ("book", book), ("invoices", invoices), ("amendments", amendments))
    fx = fx_setup(policy, [(rows, MONEY_COLUMNS[label]) for label, rows in tables])
    for label, rows in tables:
        convert_decimals(rows, label, notes)
        convert_money(rows, label, MONEY_COLUMNS[label], notes, fx)
    if fx:
        notes["fx_rates"] = {"report_currency": fx["base"], "rates": fx["rates"]}
    run_currencies = {c for _, rows in tables for r in rows for c in (r.get("_cur") or {}).values() if c}
    forced = getattr(a, "date_order", None) or policy["date_order"]
    if forced not in ("dmy", "mdy", "auto"):
        raise InputError(f"date_order must be dmy, mdy or auto, not '{forced}'")
    start_run(a)
    for label, rows in (("deals", lines), ("invoices", invoices), ("amendments", amendments)):
        convert_file_dates(rows, label, DATE_COLUMNS[label], notes, forced)
    undated = RUN["checks"]["deals"]["check"]["columns_withheld"] if "deals" in RUN["checks"] else []
    dcols = dcols - set(undated)           # the order set in the config doesn't fit these columns
    if a.as_of:
        as_of = parse_date(a.as_of, forced if forced != "auto" else detect_orders([a.as_of]))
        if not as_of:
            raise InputError(f"--as-of '{a.as_of}' is not a date; use YYYY-MM-DD")
    else:
        all_dates = [ln.get("close_date") for ln in lines] + [v.get(k) for v in invoices
                                                               for k in ("period_start", "invoice_date")]
        all_dates = [x for x in all_dates if isinstance(x, dt.date)]
        as_of = max(all_dates) if all_dates else None

    has_status = "status" in dcols
    if not run_currencies:
        notes["no_currency_stated"] = True
    deals = build_deals(lines, book, policy, notes, has_status=has_status, currencies=run_currencies)
    won = [d for d in deals.values() if d["outcome"] == "won"]
    lost = [d for d in deals.values() if d["outcome"] == "lost"]
    opened = [d for d in deals.values() if d["outcome"] == "open"]
    if not won:
        seen = Counter(d.get("status") or "(blank)" for d in deals.values())
        raise InputError("no won deals found; statuses seen: " + ", ".join(f"{k} ({v})" for k, v in seen.most_common(10)))
    has_approver = "approver_role" in dcols
    has_terms = "nonstandard_terms" in dcols
    has_expiry = "discount_expiry" in dcols
    for d in won:
        check_rules(d, policy, has_approver, has_expiry)
    my_base = flag_multi_year(won, policy)
    analysis = analyse_discounts(won, lost, policy)
    analysis["bunching"] = find_bunching(won, policy)
    real = realization(won, policy)
    repeats = repeat_exceptions(won, policy, "segment" in dcols) if has_terms or "payment_terms" in dcols else None

    recon_reason, exceptions, rstats = None, [], {}
    if not a.invoices:
        recon_reason = "no invoice export supplied"
    elif "deal_id" not in icols:
        recon_reason = ("the invoice file has no deal ID column (looked for deal_id, opportunity_id, quote_id, "
                        "contract_id, subscription_id)")
    elif as_of is None:
        recon_reason = "no dates found to set the as-of date; give one for the run"
    elif withheld("invoices") or withheld("amendments"):
        recon_reason = (withheld("invoices") or withheld("amendments")).rstrip(".")
    elif set(undated) & {"close_date", "contract_start", "billing_start"}:
        recon_reason = withheld("deals").rstrip(".")
    else:
        if a.amendments and "deal_id" not in acols:
            notes["amendments_not_used"] = "the amendments file has no deal ID column"
            amendments = []
        exceptions = reconcile(won, invoices, policy, as_of, amendments, rstats, run_currencies)
    won_ids = {d["deal_id"] for d in won}
    unmatched = sum(1 for v in invoices if v.get("deal_id") and v["deal_id"] not in won_ids) if not recon_reason else 0

    os.makedirs(a.out, exist_ok=True)
    sev_rank = {"high": 0, "medium": 1, "low": 2}
    rows = []
    for d in sorted(won, key=lambda d: (min([sev_rank[i["severity"]] for i in d["issues"]] or [3]), -d["net_annual"], d["deal_id"])):
        rows.append({"deal_id": d["deal_id"], "account": d.get("account", ""), "rep": d.get("rep", ""),
                     "close_date": d.get("close_date") or "", "list_annual": round(d.get("list_annual", d["list_total"]), 2),
                     "net_annual": round(d["net_annual"], 2), "discount_pct": d["discount"],
                     "term_months": d["term"], "required_approver": d["required_approver"],
                     "recorded_approver": d.get("approver_role") or ("" if has_approver else "not assessed"),
                     "discount_reason": d.get("discount_reason") or "",
                     "worst_severity": min((i["severity"] for i in d["issues"]), key=lambda s: sev_rank[s], default=""),
                     "issues": " | ".join(i["msg"] for i in d["issues"]),
                     "currency": d.get("currency") or "", "source_currency": d.get("source_currency") or "",
                     "one_time_fees": round(d.get("one_time", 0.0), 2)})
    # review-only CSVs: a cell like =HYPERLINK(...) from the CRM must not run when opened in a spreadsheet
    write_rows(os.path.join(a.out, "deal_checks.csv"), list(rows[0]), rows)
    write_rows(os.path.join(a.out, "realization.csv"), list(real[0]), real)
    if not recon_reason:
        write_rows(os.path.join(a.out, "reconciliation_exceptions.csv"),
                   ["deal_id", "account", "check", "label", "amount_at_stake", "detail", "currency"], exceptions)

    def having(code):
        return [d for d in won if any(i["code"] == code for i in d["issues"])]

    under = having("under_approved")
    counts = {"under_approved": len(under) if has_approver else None,
              "approver_unrecognised": len(having("approver_unrecognised")) if has_approver else None,
              "no_reason_code": len(having("no_reason")),
              "price_errors": len([d for d in won if any(i["code"] in ("price_book", "net_math") for i in d["issues"])]),
              "non_standard_terms": len(having("terms")), "line_discounts": len(having("line_discount")),
              "multi_year": len(having("multi_year")) if my_base is not None else None,
              "payment_terms": len(having("payment_terms")), "term_range": len(having("term_range")),
              "effective_discount_tier": len(having("effective_discount")) if has_terms else None,
              "effective_discount_no_term": sum(1 for d in won if d["effective_not_assessed"]) if has_terms else None,
              "no_discount_expiry": len(having("no_expiry")) if has_expiry else None,
              "nonstandard_unapproved": len(having("nonstandard_unapproved")) if has_approver else None,
              "custom_lines": len(having("custom_line")),
              "approved_after_close": None if set(undated) & {"approved_at", "close_date"} else len(having("approved_after_close")),
              "uplift_below_standard": len(having("uplift_below_standard"))
              if policy.get("standard_uplift_pct") is not None else None}
    # totals never add two currencies: with more than one, each total is a {currency: amount} instead
    totals = {}
    for c in sorted({e.get("currency") or "" for e in exceptions}):
        mine = [e for e in exceptions if (e.get("currency") or "") == c]
        totals[c] = [sum(e["amount_at_stake"] for e in mine if e["label"] == "possible leakage"),
                     sum(e["amount_at_stake"] for e in mine if e["label"].startswith("possible timing difference")),
                     sum(e["amount_at_stake"] for e in mine if e["label"].startswith("possible overbilling"))]
    # more than one currency anywhere in the run: every total comes per currency, the single totals are None
    if len(totals) > 1 or len(run_currencies) > 1:
        leak, timing, over = ({c or "unstated": round(t[i], 2) for c, t in totals.items() if t[i]} for i in range(3))
        rcur = None
    else:
        leak, timing, over = (sum(t[i] for t in totals.values()) for i in range(3))
        stated = {c for c in totals if c} | {d.get("currency") for d in won if d.get("currency")}
        rcur = stated.pop() if len(stated) == 1 else None
    if rcur:
        rstats["currency"] = rcur
    if run_currencies and not recon_reason:
        rstats["currencies_in_run"] = sorted(run_currencies)
    small = len(won) < policy["min_won_deals"]
    discounted = [d for d in won if d["discount"] > 0.05]
    rates = {"share_discounted": rate_ci(len(discounted), len(won), policy),
             "round_number_share": rate_ci(sum(1 for d in discounted if abs(d["discount"] - round(d["discount"] / 5) * 5) < 0.05),
                                           len(discounted), policy),
             "no_reason_code": rate_ci(counts["no_reason_code"], len(won), policy)}
    if has_approver:
        rates["under_approved"] = rate_ci(len(under), len(won), policy)
    recs = recommendations(policy, won, counts, under, exceptions, leak, analysis, small, repeats, rcur)
    alls = [r for r in real if r["dimension"] == "all"]
    fee_by_cur = defaultdict(float)
    for d in won:
        if d.get("one_time"):
            fee_by_cur[d.get("currency") or ("unstated" if len(run_currencies) > 1 else "")] += d["one_time"]
    one_time_fees = {"deals": sum(1 for d in won if d.get("one_time")),
                     "total": round(sum(fee_by_cur.values()), 2) if len(fee_by_cur) <= 1 else None,
                     "note": "one-time fees (implementation, setup) are left out of net_annual, the annual recurring value"}
    if len(fee_by_cur) > 1:
        one_time_fees["by_currency"] = {k: round(v, 2) for k, v in sorted(fee_by_cur.items())}
    summary = {"as_of": as_of.isoformat() if as_of else None, "policy_source": policy_source, "policy": policy,
               "won_deals": len(won), "lost_deals": len(lost), "open_deals": len(opened),
               "status_column": has_status, "approver_column": has_approver, "indicative_only": small,
               "one_time_fees": one_time_fees,
               "data_notes": notes, "rule_counts": counts, "multi_year_12_month_median": my_base,
               "discounts": analysis, "repeat_exceptions": repeats, "segment_column": "segment" in dcols,
               "reconciliation": None if recon_reason else
               {"exceptions": len(exceptions), **{k: None if isinstance(v, dict) else round(v, 2) for k, v in
                                                  (("possible_leakage", leak), ("possible_timing", timing),
                                                   ("possible_overbilling", over))},
                "invoices_not_matched_to_a_won_deal": unmatched, **rstats,
                **({"by_currency": {"possible_leakage": leak, "possible_timing": timing, "possible_overbilling": over}}
                   if isinstance(leak, dict) else {})},
               "reconciliation_not_assessed": recon_reason, "recommendations": recs, "rate_intervals": rates,
               "realization": {"overall_pct": real[0]["realization_pct"] if len(alls) == 1 else None,
                               "by_quarter": {r["group"]: r["realization_pct"] for r in real if r["dimension"] == "quarter"
                                              and len(alls) == 1},
                               **({"by_currency": {r["currency"]: r["realization_pct"] for r in alls}}
                                  if len(alls) > 1 else {})}}
    # optional deal-process inputs: new keys, files and report sections only when given (deal_process.py)
    extra_keys, extra_lines = dp.run_extras(sys.modules[__name__], a, policy, deals, won, forced, a.out, as_of, dcols)
    summary.update(extra_keys)
    date_notes(notes)
    with open(os.path.join(a.out, "deal_desk_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(plain_dates(render_report(policy, policy_source, as_of, lines, deals, won, lost, opened, dcols, notes,
                                           counts, my_base, analysis, recon_reason, exceptions, leak, timing, over,
                                           unmatched, rstats, small, recs, a, repeats, real))
                 + ("\n".join(extra_lines) + "\n" if extra_lines else ""))
    return {"out": os.path.abspath(a.out), "won": len(won), "lost": len(lost), "open": len(opened),
            "rule_counts": counts, "reconciliation": summary["reconciliation"]}


def recommendations(policy, won, counts, under, exceptions, leak, analysis, small, repeats=None, cur=None):
    recs = []
    if under:
        recs.append({"when": "this week", "what": "Enforce discount approval in the quoting tool so a quote can't be sent without the required approver",
                     "why": f"{len(under)} of {len(won)} won deals ({len(under) / len(won):.0%}) were approved below the level their discount needed",
                     "measure": "share of deals approved at the right level", "owner": "RevOps", "effort": "M"})
    if counts["approver_unrecognised"]:
        recs.append({"when": "this week", "what": "Give every approver value a level in your approval ranks (or make the approver field a picklist of roles)",
                     "why": f"{counts['approver_unrecognised']} deals have an approver whose level isn't known, so their approval wasn't checked",
                     "measure": "deals with an unrecognised approver", "owner": "RevOps", "effort": "S"})
    late = counts.get("nonstandard_unapproved") or 0
    after = counts.get("approved_after_close") or 0
    if late or after or counts.get("custom_lines"):
        why = [f"{late} deals carry non-standard terms or custom lines with no approval" if late else "",
               f"{after} deals were approved after they closed" if after else "",
               f"{counts['custom_lines']} deals have lines not in the price book" if counts.get("custom_lines") else ""]
        recs.append({"when": "this quarter", "what": "Route every non-standard term and custom line through the deal desk "
                     "before the quote is sent, as structured fields with a recorded approval; custom lines also get a "
                     "product or engineering feasibility sign-off",
                     "why": "; ".join(w for w in why if w),
                     "measure": "share of non-standard deals with every approval recorded before close",
                     "owner": "deal desk and finance", "effort": "M"})
    if exceptions and leak:
        recs.append({"when": "this week", "what": "Finance to review the reconciliation exceptions, largest first",
                     "why": f"{money_any(leak, cur)} of possible leakage across {sum(1 for e in exceptions if e['label'] == 'possible leakage')} exceptions",
                     "measure": "amount confirmed and invoiced; exceptions closed", "owner": "finance", "effort": "M",
                     "decision": True})
    no_reason = counts["no_reason_code"]
    if no_reason and no_reason / max(1, len(won)) > policy["missing_reason_flag"]:
        recs.append({"when": "this quarter", "what": f"Require a discount reason code from {policy['reason_required_from']}% (multi-year, volume, competitive, reference, strategic)",
                     "why": f"{no_reason} discounted deals ({no_reason / len(won):.0%} of won deals, flag above "
                            f"{policy['missing_reason_flag']:.0%} {LABEL}) have no reason, so discounts can't be tied to anything received in return",
                     "measure": "share of discounted deals with a reason code", "owner": "RevOps", "effort": "S"})
    for r in analysis["rep_outliers"][:3]:
        recs.append({"when": "this quarter", "what": f"Review {r['rep']}'s discounting with their manager; consider one approval level higher for a quarter",
                     "why": f"average discount {r['avg_discount']}% across {r['deals']} deals, {r['vs_team']}x the team average "
                            f"(flag at {policy['rep_outlier_ratio']}x with {policy['rep_min_deals']}+ deals {LABEL})",
                     "measure": f"{r['rep']}'s average discount and win rate next quarter", "owner": "sales leader",
                     "effort": "S", "decision": True})
    qe = analysis["quarter_end"]
    if qe["late_avg"] is not None and qe["other_avg"] is not None and qe["late_avg"] > qe["other_avg"] + policy["late_quarter_gap_points"]:
        recs.append({"when": "this quarter", "what": "Add an end-of-quarter guardrail: no new discount bands in the last two weeks without the next approver up",
                     "why": f"deals closed in the last {policy['late_quarter_days']} days of a quarter averaged {qe['late_avg']}% off vs "
                            f"{qe['other_avg']}% otherwise (flag at {policy['late_quarter_gap_points']}+ points {LABEL})",
                     "measure": "gap between late-quarter and other discounts", "owner": "sales leader", "effort": "S",
                     "decision": True})
    r2 = analysis["explained_by_size_and_term"]
    rn = analysis["round_number_share"]
    if (r2 is not None and r2 < policy["r2_flag"]) or rn > policy["round_number_flag"]:
        parts = []
        if r2 is not None and r2 < policy["r2_flag"]:
            parts.append(f"deal size and term explain only {r2:.0%} of discount variation (flag under {policy['r2_flag']:.0%} {LABEL})")
        if rn > policy["round_number_flag"]:
            parts.append(f"{rn:.0%} of discounts are round numbers (flag above {policy['round_number_flag']:.0%} {LABEL})")
        recs.append({"when": "this quarter", "what": "Publish discount bands tied to deal size and term, with a give-get list (longer term, prepayment, case study, volume commitment)",
                     "why": "; ".join(parts), "measure": "share of discount variation explained by size and term",
                     "owner": "RevOps and finance", "effort": "M", "decision": True})
    if counts["price_errors"]:
        recs.append({"when": "this week", "what": "Lock list prices to the price book in the quoting tool",
                     "why": f"{counts['price_errors']} deals have a list or net price that doesn't match the price book or the discount",
                     "measure": "price mismatches per month", "owner": "RevOps", "effort": "S"})
    for b in [b for b in analysis.get("bunching", []) if b["flagged"]]:
        lo = b["boundary"] - policy["bunching_window_points"]
        recs.append({"when": "this quarter",
                     "what": f"Review the {b['under']} deals discounted just under the {b['boundary']}% approval line and "
                             "consider approval by deal-level margin, not the discount line alone",
                     "why": f"discounts cluster just under the {b['boundary']}% approval line: {b['under']} won deals at "
                            f"{lo:g}-{b['boundary']}% vs {b['over']} at {b['boundary']}-{b['boundary'] + policy['bunching_window_points']:g}% "
                            f"(window {policy['bunching_window_points']} points {LABEL}; flag at {policy['bunching_min_under']}+ "
                            f"under and {policy['bunching_ratio']}x as many under as over {LABEL})",
                     "measure": f"won deals just under vs just over the {b['boundary']}% line", "owner": "RevOps and finance",
                     "effort": "S", "decision": True})
    by_term = defaultdict(list)
    for f in repeats or []:
        by_term[f["term"]].append(f)
    for term, fs in sorted(by_term.items(), key=lambda kv: (-kv[1][0]["share"], kv[0]))[:3]:
        where = "; ".join(f"{f['deals']} of {f['of']} ({f['share']:.0%}) of {f['scope']}" if f["scope"] == "all won deals"
                          else f"{f['deals']} of {f['of']} ({f['share']:.0%}) won deals in the {f['scope']} segment"
                          for f in fs)
        recs.append({"when": "this quarter",
                     "what": f"{term}: make it a standard option with set rules, or stop granting it",
                     "why": f"granted on {where} (flag at {policy['repeat_exception_share']:.0%} of won deals, overall or in "
                            f"a segment with {policy['repeat_exception_min_deals']}+ won deals {LABEL})",
                     "measure": f"share of won deals carrying {term} as an exception", "owner": "RevOps and finance",
                     "effort": "S", "decision": True})
    if any(e["check"] == "late billing start" for e in exceptions):
        recs.append({"when": "this quarter", "what": "Make billing start a required field at close and pass the booked terms to billing before the first invoice",
                     "why": f"some contracts started billing more than {policy['billing_gap_days']} days {LABEL} after their start date",
                     "measure": "days from contract start to first invoice", "owner": "RevOps and finance", "effort": "S"})
    if small:
        for r in recs:
            r["why"] += f" (indicative only: under {policy['min_won_deals']} won deals)"
    return recs


def pct_or_dash(v):
    return "-" if v is None else f"{v}%"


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


def render_report(policy, policy_source, as_of, lines, deals, won, lost, opened, dcols, notes, counts, my_base,
                  analysis, recon_reason, exceptions, leak, timing, over, unmatched, rstats, small, recs, a, repeats=None,
                  real=None):
    qe = analysis["quarter_end"]
    dates = [d for d in (date(x.get("close_date")) for x in deals.values()) if d]
    dup = sum(n - 1 for n in Counter((ln.get("deal_id"), (ln.get("product") or "").lower()) for ln in lines).values() if n > 1)
    missing = [c for c in EXPECTED["deals"] if c not in dcols]
    L = ["# Deal desk report", "",
         f"Data as of {as_of or 'unknown'}. {len(won)} won deals, {len(lost)} lost, {len(opened)} open (left out of win rates). "
         f"Policy: {policy_source}.",
         "", "Not legal, tax or accounting advice. Every exception below is *possible* and needs finance to confirm.", ""]
    if small:
        L += [f"**Indicative only:** {len(won)} won deals, under the {policy['min_won_deals']} {LABEL} needed to read the "
              "discount patterns with confidence.", ""]
    L += ["## Data check", "",
          *[f"- **Dates:** {c['note']}" for c in notes.get("date_check") or []],
          f"- Deals file: {len(lines)} rows, {len(deals)} deals"
          + (f", close dates {min(dates)} to {max(dates)}" + (" (planned dates for open deals)" if opened else "") if dates else ", no readable close dates") + ".",
          f"- Expected columns missing: {', '.join(missing) or 'none'}."
          + ("" if "status" in dcols else " No status column, so every deal is treated as won."),
          f"- Duplicate deal and product lines: {dup}."]
    if notes.get("discount_as_fraction"):
        L.append("- Every discount value is 1 or less, so the discount column was read as fractions (0.15 = 15%).")
    if notes.get("one_time_products"):
        one_counts = notes.get("one_time_lines", {})

        def share(p):
            c = one_counts.get(p, {"one_time": 0, "lines": 0})
            if c["one_time"] >= c["lines"]:
                return f"{p} (all {c['one_time']} line{'' if c['one_time'] == 1 else 's'})"
            return f"{p} ({c['one_time']} of {c['lines']} lines)"
        part = any(one_counts.get(p, {}).get("one_time", 0) < one_counts.get(p, {}).get("lines", 0)
                   for p in notes["one_time_products"])
        L.append("- Lines read as one-time (unit, charge type or product name; billed once, so reconciliation keeps them out of the "
                 "contract years and the annual recurring value): "
                 + ", ".join(share(p) for p in notes["one_time_products"]) + "."
                 + (" Their other lines are recurring and stay in the contract years." if part else ""))
    if notes.get("assumed_recurring"):
        L.append("- Products assumed recurring (the unit mentions a one-time word among others; set charge_type "
                 "to be sure): " + ", ".join(notes["assumed_recurring"]) + ".")
    if notes.get("lines_without_price"):
        L.append(f"- {notes['lines_without_price']} lines had no net price or discount and were treated as sold at list price.")
    if notes.get("parse_failures"):
        L.append("- Values that could not be read (left blank): "
                 + ", ".join(f"{k} {v}" for k, v in sorted(notes["parse_failures"].items())) + ".")
    if notes.get("date_order"):
        ev = notes.get("date_order_evidence", {})
        L.append("- Date order, decided once per file from all its date columns: "
                 + "; ".join(f"{k} {v.replace('(set by date_order)', '(set for this run)')}"
                             + (f" (from {ev[k]})" if k in ev else "") for k, v in notes["date_order"].items())
                 + "." + (" If a file's dates read wrong, its day/month order can be set for the next run."
                          if any(not v.startswith("no day/month") for v in notes["date_order"].values()) else ""))
    if notes.get("ambiguous_amounts"):
        L.append("- Amounts left out because the separator could be thousands or decimals (like 1.200, with no other "
                 "value in the column to tell): " + ", ".join(f"{k} {v}" for k, v in sorted(notes["ambiguous_amounts"].items()))
                 + ". Export them with the decimals written (1.200,00 or 1200.00).")
    if notes.get("mixed_separators"):
        L.append("- Columns using both 1,234.56 and 1.234,56: " + ", ".join(notes["mixed_separators"])
                 + "; each value was read by its own separators and the ones that read either way were left out.")
    dc = Counter(d.get("source_currency") or "none written" for d in won)
    if len(dc) > 1 or (dc and "none written" not in dc):
        L.append("- Currencies of won deals: " + ", ".join(f"{c} {n}" for c, n in sorted(dc.items()))
                 + (". With more than one, value-weighted figures and totals are given per currency, and checks that "
                    "compare deal, price book and invoice amounts in different currencies are \"not assessed: currency "
                    "mismatch\"." if len(dc) > 1 and not notes.get("fx_rates") else "."))
    if notes.get("no_currency_stated"):
        L.append("- The export states no currency, so amounts are plain numbers.")
    for f, odd in (notes.get("currency_not_read") or {}).items():
        L.append(f"- **Currencies not read** in the {f} file: " + ", ".join(f"{k} ({n} rows)" for k, n in list(odd.items())[:10])
                 + ". Those amounts count as having no currency stated; write a three-letter code such as EUR.")
    for f, n in (notes.get("currency_conflicts") or {}).items():
        L.append(f"- {n} amount{'s' * (n != 1)} in the {f} file name another currency than the row's currency column; the one "
                 "written with the amount was used. Check them.")
    if notes.get("fx_rates"):
        fx = notes["fx_rates"]
        L.append(f"- Amounts converted to {fx['report_currency']} with your exchange rates (value of one unit in "
                 f"{fx['report_currency']}): " + ", ".join(f"{c} {r:g}" for c, r in fx["rates"].items()
                                                           if c != fx["report_currency"]) + ".")
    if notes.get("amendments_not_used"):
        L.append(f"- Amendments not used: {notes['amendments_not_used']}.")
    tl = ", ".join(f"{t['approver']} up to {t['max_discount']}%" for t in policy["tiers"][:-1])
    L += ["", "## Rule checks", "",
          f"Approval tiers: {tl}, {policy['tiers'][-1]['approver']} above; a discount exactly at a limit stays in "
          f"the lower tier (\"reps up to 20%\", Larkin [research]). Bands {LABEL}, "
          f"shaped like HubSpot [company] and Resonate [vendor] examples; 30% line: McKinsey [practitioner]."
          + (f" Segments with their own tiers: {', '.join(sorted(policy['tiers_by_segment']))}."
             if policy.get("tiers_by_segment") else "")]
    if counts["under_approved"] is None:
        L.append("- Approval level: not assessed: no approver column.")
    else:
        L.append(f"- Approved below the level the discount needed: **{counts['under_approved']}** "
                 f"({counts['under_approved'] / len(won):.0%} of won deals; 95% interval "
                 f"{ci_text(counts['under_approved'], len(won), policy)}).")
        if counts["approver_unrecognised"]:
            L.append(f"- Approver not recognised (give each one a level in your approval ranks): "
                     f"**{counts['approver_unrecognised']}**.")
        if counts["nonstandard_unapproved"]:
            L.append(f"- Non-standard terms or custom lines with no approval recorded (every one needs one, whatever "
                     f"the discount): **{counts['nonstandard_unapproved']}**.")
    L += [f"- Discount of {policy['reason_required_from']}% {LABEL} or more with no reason code (Ibbaka [practitioner]: a "
          f"reason on every discount): **{counts['no_reason_code']}**",
          f"- List price more than {policy['price_tolerance_pct']}% {LABEL} off the price book, or net more than "
          f"{policy['net_math_tolerance_pct']}% {LABEL} off list x (1 - discount): **{counts['price_errors']}**",
          f"- Special terms needing review (free months, opt-outs and the like; payment terms and lengths are counted below): **{counts['non_standard_terms']}**",
          f"- Products not in the price book, read as custom (non-catalogue) lines that need a recorded approval and "
          f"a feasibility check: **{counts['custom_lines']}**",
          f"- Approved after the deal closed (`approved_at` later than the close date): "
          + ("not assessed (see the note on dates)" if counts["approved_after_close"] is None else f"**{counts['approved_after_close']}**"),
          f"- A line discounted into a higher approval tier than the deal (lines of {policy['line_share_floor_pct']}% "
          f"{LABEL} or more of deal value set the level): **{counts['line_discounts']}**",
          f"- Payment terms other than {' or '.join(policy['standard_payment_terms'])} {LABEL}: **{counts['payment_terms']}**; "
          f"terms outside {policy['term_min']}-{policy['term_max']} months {LABEL}: **{counts['term_range']}**"]
    if counts["uplift_below_standard"] is not None:
        L.append(f"- Renewal uplift below the standard {policy['standard_uplift_pct']:g}% (a waived or cut uplift is a "
                 f"concession, approved like a discount): **{counts['uplift_below_standard']}**")
    if my_base is None:
        L.append("- Multi-year discount: not assessed: no 12-month deals to compare with.")
    else:
        L.append(f"- Multi-year deals discounted more than {policy['multi_year_discount_flag']} points beyond the 12-month "
                 f"median of {my_base:g}% (SaaStr [practitioner]: an extra 10-20% is typical for multi-year): "
                 f"**{counts['multi_year']}**")
    if counts["effective_discount_tier"] is None:
        L.append("- Effective discount: not assessed: no non-standard terms column, so free months are unknown.")
    else:
        L.append(f"- Effective discount (free months count as no revenue) reaching a higher approval tier than the "
                 f"headline discount, so the effective rate sets the level {LABEL}: **{counts['effective_discount_tier']}**"
                 + (f"; not assessed for {counts['effective_discount_no_term']} deals with free months but no readable term"
                    if counts["effective_discount_no_term"] else ""))
    if counts["no_discount_expiry"] is None:
        L.append("- Discount expiry: not assessed: no discount expiry column (discount_expiry, discount_end_date or "
                 "promo_end_date).")
    else:
        L.append(f"- Discounted deals with no discount expiry date (a renewal inherits the discount): "
                 f"**{counts['no_discount_expiry']}**")
    L += ["", "Full list: `deal_checks.csv` (worst first).", "", "## Discounting", "",
          ("- Weighted average discount: " + (f"**{analysis['weighted_discount']}%**" if analysis["weighted_discount"]
                                              is not None else "by currency (never added across currencies): "
                                              + ", ".join(f"{c or 'unstated'} **{v}%**" for c, v in
                                                          analysis["weighted_discount_by_currency"].items()))
           + f"; median {analysis['median_discount']}%; {analysis['share_discounted']:.0%} of deals discounted."),
          "- By band: " + ", ".join(f"{b} {analysis['bands'].get(b, 0)}" for b in ("0%", "0-10%", "10-20%", "20-30%", "30%+")) + ".",
          "- By segment (value-weighted): " + ", ".join(
              (f"{s} {v['weighted_discount']}%" if v["weighted_discount"] is not None
               else f"{s} not assessed: currency mismatch") + f" (median {v['median_discount']}%, n={v['deals']})"
              for s, v in analysis["by_segment_weighted"].items())
          + "; simple mean per deal (each deal counted once, not by value): "
          + ", ".join(f"{s} {v}%" for s, v in sorted(analysis["by_segment"].items())) + ".",
          "- By product (weighted): " + ", ".join(f"{p} {v['weighted_discount']}% ({v['deals']} deals)"
                                                 if v["weighted_discount"] is not None else
                                                 f"{p} not assessed: currency mismatch ({v['deals']} deals)"
                                                 for p, v in analysis["by_product"].items()) + "."]
    if qe["late_avg"] is None or qe["other_avg"] is None:
        L.append(f"- Last {policy['late_quarter_days']} days {LABEL} of the quarter vs the rest: not assessed "
                 f"({qe['late_deals']} late deals, {qe['undated']} without a readable close date).")
    else:
        wq = ("" if qe.get("late_weighted") is None or qe.get("other_weighted") is None else
              f" (simple mean per deal; value-weighted {qe['late_weighted']}% vs {qe['other_weighted']}%)")
        L.append(f"- Last {policy['late_quarter_days']} days {LABEL} of the quarter: {qe['late_deals']} deals averaging "
                 f"{qe['late_avg']}% vs {qe['other_avg']}% for the rest of the quarter{wq}. InsideSales Labs found lower win "
                 "rates at quarter end (2017, general B2B [vendor]); it gives no day window.")
    if analysis["by_week_of_quarter"]:
        L.append("- Week of quarter (fiscal year starts in month "
                 f"{policy['fiscal_year_start_month']}; value-weighted discount, deals in brackets; simple means per deal "
                 "are in the JSON): "
                 + ", ".join(f"wk {w} " + (f"{v['weighted_discount']}%" if v.get("weighted_discount") is not None
                                          else "not assessed (currency mismatch)") + f" ({v['deals']})"
                             for w, v in analysis["by_week_of_quarter"].items()) + ".")
    w = policy["bunching_window_points"]
    bl = []
    for b in analysis.get("bunching", []):
        bl.append(f"{b['boundary']}% line: {b['under']} just under, {b['over']} just over"
                  + (f" (**discounts cluster just under the {b['boundary']}% approval line**)" if b["flagged"] else ""))
    if bl:
        L.append(f"- Discounts near an approval line (within {w} points {LABEL}; flagged at {policy['bunching_min_under']}+ "
                 f"deals under and {policy['bunching_ratio']}x as many under as over {LABEL}): " + "; ".join(bl) + ".")
    if repeats is None:
        L.append("- Exceptions granted again and again: not assessed: no non-standard terms or payment terms column.")
    else:
        seg = "" if "segment" in dcols else " (no segment column, so overall only)"
        found = "; ".join(f"{f['term']} on {f['deals']} of {f['of']} ({f['share']:.0%}, 95% interval "
                          f"{ci_text(f['deals'], f['of'], policy)}) "
                          + ("won deals" if f["scope"] == "all won deals" else f"{f['scope']} deals") for f in repeats)
        L.append(f"- Exceptions granted again and again (on {policy['repeat_exception_share']:.0%} {LABEL} or more of won "
                 f"deals, overall or in a segment with {policy['repeat_exception_min_deals']}+ won deals {LABEL}){seg}: "
                 + (found or "none") + ".")
    L.append(f"- Round-number discounts (multiples of 5%): {analysis['round_number_share']:.0%} of discounted deals "
             f"(flag above {policy['round_number_flag']:.0%} {LABEL}; Winning by Design [practitioner]).")
    r2, status = analysis["explained_by_size_and_term"], analysis["explained_status"]
    if status == "ok":
        L.append(f"- Deal size and term explain **{r2:.0%}** of the variation in discount (flag under "
                 f"{policy['r2_flag']:.0%} {LABEL}; Ibbaka's dispersion test [practitioner]).")
    elif status.startswith("not assessed"):
        L.append("- What explains discount variation: not assessed: currency mismatch (deal sizes in different "
                 "currencies can't be compared; set fx_rates to convert them).")
    elif status == "not testable":
        L.append("- What explains discount variation: not testable (deal size, term or discount doesn't vary).")
    else:
        L.append("- Too few deals to test what explains discount variation.")
    L += ["", "| Rep | Deals | Weighted discount | Median | Simple mean | vs team (simple mean) |",
          "|---|---|---|---|---|---|"]
    for r in analysis["by_rep"]:
        flag = " **outlier**" if r["rep"] in {x["rep"] for x in analysis["rep_outliers"]} else ""
        wd = "-" if r.get("weighted_discount") is None else f"{r['weighted_discount']}%"
        md = "-" if r.get("median_discount") is None else f"{r['median_discount']}%"
        L.append(f"| {r['rep']} | {r['deals']} | {wd} | {md} | {r['avg_discount']}% | "
                 f"{r['vs_team'] if r['vs_team'] is not None else '-'}x{flag} |")
    L.append(f"\nWeighted discount: {WEIGHTED_BASIS}, over the rep's won deals, 100% discounts left out (the "
             "wiki's average discount). Simple mean: each deal counted once, whatever its size. "
             f"Outlier: a simple mean {policy['rep_outlier_ratio']}x the team's simple mean with {policy['rep_min_deals']}+ "
             f"deals {LABEL}; compare the weighted column before calling it behaviour.")
    if "win_rate_by_band" in analysis:
        L += ["", "| Discount band | Deals | Win rate | 95% interval |", "|---|---|---|---|"]
        for b, v in analysis["win_rate_by_band"].items():
            L.append(f"| {b} | {v['deals']} | {v['win_rate']:.0%} | {ci_text(v['wins'], v['n'], policy)} |")
        be = analysis["break_even"]
        mult = be["win_rate_multiplier_needed"]
        if mult:
            L += ["", f"Overall win rate {be['win_rate']:.0%} (95% interval {ci_text(len(won), be['n'], policy)}; "
                      f"Wilson score interval, small sample under {policy['small_sample_n']} {LABEL}; "
                      f"open deals left out). At a {be['avg_discount']}% average discount "
                      f"each win brings in {be['avg_discount']}% less, so discounting only pays if it lifts win rate by at least "
                      f"{mult - 1:.0%} in relative terms (for example from 20% to {0.2 * mult:.0%}), before counting lower "
                      "renewals (Winning by Design's break-even arithmetic [practitioner]). Win rate by band above is not proof "
                      "either way: bigger or more competitive deals get bigger discounts."]
    else:
        L += ["", "Win rate by discount band: not assessed: no lost deals in the export."]
    if "approval_hours" in analysis:
        h, b = analysis["approval_hours"], analysis["approval_business_hours"]
        L.append(f"\nDiscount approval time (the deals file's requested_at to approved_at, {h['n']} deals): median "
                 f"{b['median']} business hours, 90th percentile {b['p90']} ({b['business_hours'][0]}:00-"
                 f"{b['business_hours'][1]}:00, Monday to Friday); in calendar hours median {h['median']}, 90th "
                 f"percentile {h['p90']} ({h['median']} calendar hours includes nights and weekends). The deal desk "
                 "turnaround metric, with time waiting on the rep taken out, needs `--approval-requests`.")
    if real:
        curs = [r["currency"] for r in real if r["dimension"] == "all"]
        if len(curs) > 1:
            L += ["", "## Price realization", "",
                  "Net as a share of price-book list, weighted by deal value (won deals, annual values), one figure per "
                  "currency: amounts in different currencies are never added. Full table: `realization.csv`."]
        for c in curs:
            def part(dim):
                return [r for r in real if r["dimension"] == dim and r["realization_pct"] is not None
                        and r["currency"] == c]
            reps = sorted(part("rep"), key=lambda r: (r["realization_pct"], r["group"]))[:3]
            overall = part("all")[0]["realization_pct"] if part("all") else None
            if len(curs) > 1:
                L += ["", f"**{c or 'unstated'}**: {overall}% overall."]
            else:
                L += ["", "## Price realization", "",
                      f"Net as a share of price-book list, weighted by deal value (won deals, annual values): "
                      f"**{overall}%** overall. Full table: `realization.csv`."]
            L += ["- By quarter: " + ", ".join(f"{r['group']} {r['realization_pct']}% ({r['deals']})" for r in part("quarter")) + ".",
                  "- By segment: " + ", ".join(f"{r['group']} {r['realization_pct']}% ({r['deals']})" for r in part("segment")) + ".",
                  "- Lowest reps: " + ", ".join(f"{r['group']} {r['realization_pct']}% ({r['deals']} deals)" for r in reps) + "."]
    L += ["", "## What happens in practice: discounts by approver", "", "| Approver | Deals | Range | Median |", "|---|---|---|---|"]
    for k, v in sorted(analysis["practice_by_approver"].items(), key=lambda kv: (kv[1]["median"], kv[0])):
        L.append(f"| {k} | {v['deals']} | {v['min']}-{v['max']}% | {v['median']}% |")
    L += ["", "## Proposed approval matrix (defaults to adjust)", "", "| Discount | Approver |", "|---|---|"]
    lo = 0
    for t in policy["tiers"]:
        hi = t["max_discount"]
        L.append(f"| {lo}-{hi}% | {t['approver']} |" if hi < 100 else f"| {lo}%+ | {t['approver']} |")
        lo = hi
    L += ["", "Non-standard terms (" + ", ".join(policy["review_terms"]) + ") go one level up [pack default] and to finance "
          "or legal, whatever the discount. Payment terms other than " + " or ".join(policy["standard_payment_terms"])
          + f", terms outside {policy['term_min']}-{policy['term_max']} months and multi-year discounts more than "
          f"{policy['multi_year_discount_flag']} points above 12-month deals are flagged for review."]
    L += ["", "## Booked vs billed", ""]
    if recon_reason:
        L.append(f"Not assessed: {recon_reason}.")
    else:
        rc = rstats.get("currency")
        L += [f"- Possible leakage: **{money_any(leak, rc)}**; possible timing differences: {money_any(timing, rc)}; "
              f"possible overbilling (customer risk): {money_any(over, rc)}."
              + (" Each currency is totalled on its own; amounts in different currencies are never added."
                 if isinstance(leak, dict) else ""),
              f"- {len(exceptions)} exceptions in `reconciliation_exceptions.csv`, largest first.",
              f"- Method: invoices are spread over contract years by the days their service period overlaps each year; "
              f"the year in progress is compared pro rata, with one billing period of slack. Tolerance "
              f"{policy['recon_tolerance_pct']}% {LABEL}; billing start gap over {policy['billing_gap_days']} days {LABEL}, "
              f"read as a timing difference up to {policy['late_start_timing_days']} days {LABEL}; missing invoices read "
              f"as timing up to {policy['timing_window_days']} days {LABEL}."]
        for why, ids in sorted((rstats.get("not_assessed") or {}).items()):
            L.append(f"- {len(ids)} won deals not assessed: {why} (the invoices or amendments "
                     + ("are in another currency than the deal" if why == "currency mismatch" else
                        "include an amount that could not be read") + "): " + ", ".join(ids[:10])
                     + (" ..." if len(ids) > 10 else "") + ".")
        if rstats.get("deals_without_start"):
            L.append(f"- {rstats['deals_without_start']} won deals have no readable contract start or close date: not assessed.")
        if rstats.get("invoices_without_date"):
            L.append(f"- {rstats['invoices_without_date']} invoices have no readable period start or invoice date and were skipped.")
        if unmatched:
            L.append(f"- {unmatched} invoices point to a deal that isn't a won deal in the deals file.")
        if rstats.get("invoices_not_billed"):
            nb = rstats["invoices_not_billed"]
            L.append(f"- {sum(nb.values())} invoices left out as not billed ("
                     + ", ".join(f"{k} {v}" for k, v in sorted(nb.items())) + ").")
        if rstats.get("unknown_invoice_status"):
            L.append("- Invoice statuses not recognised, read as billed: "
                     + ", ".join(f"{k} {v}" for k, v in sorted(rstats["unknown_invoice_status"].items())) + ".")
        if rstats.get("credit_notes"):
            L.append(f"- {rstats['credit_notes']} credit notes or refunds netted against billed.")
        if rstats.get("usage_billing"):
            ub = rstats["usage_billing"]
            L.append(f"- {ub['invoices']} invoices on {ub['deals']} deals bill usage or overage as consumed"
                     + (f" ({ub['inferred_from_dates']} read from their dates: billed after the period they cover, "
                        "on top of a period already billed)" if ub["inferred_from_dates"] else "")
                     + ". They are left out of booked vs billed, which covers the commitment, and listed as "
                     "\"not assessed: usage billed in arrears\". Usage above a commitment is normal, not "
                     "overbilling; checking it needs the usage export and the contract overage rate. A "
                     "`charge_type` column on the invoices (usage, overage, metered) settles which rows are usage.")
        if rstats.get("billed_on_parent"):
            L.append(f"- {rstats['billed_on_parent']} won deals are billed on another deal through an amendment that "
                     "names them (source_deal_id): not checked for invoices of their own; a missing top-up is "
                     "reported against them.")
        if rstats.get("credits_without_invoice"):
            L.append(f"- {rstats['credits_without_invoice']} credit notes belong to deals with no invoice and were not used.")
        L.append("")
        for e in exceptions[:10]:
            L.append(f"- {e['deal_id']} ({e['account']}): {e['check']}, {e['label']}, {money(e['amount_at_stake'], e.get('currency'))}. {e['detail']}.")
    L += ["", "## Recommendation candidates", ""]
    for r in recs:
        dec = " **(decision for you)**" if r.get("decision") else ""
        L.append(f"- **{r['when']}:** {r['what']}{dec}. Why: {r['why']}. Measure: {r['measure']}. Owner: {r['owner']}. Effort: {r['effort']}.")
    return "\n".join(L) + "\n"


CLOSED_WORDS = re.compile(r"\b(closed|signed|booked|cancel+ed|dead|churned|disqualified|rejected|executed|done)\b")
RANK_WORDS = [(3, r"\b(cfo|ceo|chief|president|board)\b"), (2, r"\b(vp|vice|head|cro|svp|evp|avp|rvp|gvp)\b"),
              (1, r"\b(manager|director|lead|mgr|dir|rsd)\b")]


# Usual words for a deal still being worked. Any other word that reads as open is put to the person in --prep.
OPEN_WORDS = re.compile(r"(?<![a-z])(?:open|active|progress|pipeline|\bnew\b|lead|prospect|qualif|discover|demo|meeting|contact|need|scop|"
                        r"evaluat|trial|pilot|\bpoc\b|proof|propos|quot|present|negotiat|commit|contract|legal|procure|review|"
                        r"verbal|decision|solution|validat|best case|upside|develop|appointment|stage ?\d)", re.I)


def prep(a):
    """Profile the files and propose columns, stage values and approver titles in the team's words."""
    policy = load_policy(a.policy)
    files = {k: v for k, v in (("deals", a.deals), ("book", a.price_book), ("invoices", a.invoices),
                               ("amendments", a.amendments)) if v}
    for k, v in files.items():
        if not os.path.isfile(v):
            raise InputError(f"{v}: file not found")
    prof, cols = {}, {}
    for k, v in files.items():
        pk, ck = rl.profile({k: v}, ALIASES[k], LABELS)
        prof.update(pk)
        cols.update({h: f for h, f in ck.items() if h not in cols})
    proposal, confirm, sections = {}, [], []
    if cols or LABELS.get("columns"):
        proposal["columns"] = {**cols, **(LABELS.get("columns") or {})}
        confirm += [f"column '{h}' read as {f}" for h, f in cols.items()]
    vals = prof["deals"]["values"]
    st = vals.get("status") or {}
    if st:
        lines, mine = [], {}
        for v, n in st.items():
            how = normalise_status(v)
            lines.append(f"- {v} ({n} lines): read as {how}")
            if how == "open" and CLOSED_WORDS.search(v.lower()):
                mine[v] = "lost" if re.search(r"cancel|dead|churn|disqual|reject|lost", v.lower()) else "won"
                confirm.append(f"stage '{v}' reads as open; proposed {mine[v]}")
            elif how == "open" and v.lower() not in STATUS_VALUES and not OPEN_WORDS.search(v):
                confirm.append(f"stage '{v}' ({n} lines) is not a word this check knows and is read as open, so those deals are not "
                               "checked against the policy: is it open, won or lost? (stage_values)")
        if mine or STATUS_VALUES:
            proposal["stage_values"] = {**{k: v for k, v in STATUS_VALUES.items()}, **mine}
        sections.append(("Stages", ["Only won deals are checked against the policy; lost and open deals are counted.",
                                    "", *lines]))
    apr = vals.get("approver_role") or {}
    if apr:
        lines, ranks = [], {}
        for v, n in apr.items():
            r = approver_rank(v, policy)
            if r is None:
                low = v.lower()
                r = next((rk for rk, pat in RANK_WORDS if re.search(pat, low)), None)
                if r is not None:
                    ranks[v] = r
                confirm.append(f"approver '{v}' is not in approver_rank" + (f"; proposed rank {r}" if r is not None else "; give it a rank"))
                lines.append(f"- {v} ({n} lines): not recognised" + (f", proposed rank {r}" if r is not None else ""))
            else:
                lines.append(f"- {v} ({n} lines): rank {r}")
        if ranks:
            proposal["approver_rank"] = {**{k: v for k, v in policy["approver_rank"].items() if k}, **ranks}
            # name each tier's approver with the team's most used title at that rank
            by_rank = defaultdict(Counter)
            for v, n in apr.items():
                rk = ranks.get(v, approver_rank(v, policy))
                if rk:
                    by_rank[rk][v] += n
            tiers = [dict(t, approver=by_rank[approver_rank(t["approver"], policy)].most_common(1)[0][0])
                     if by_rank.get(approver_rank(t["approver"], policy)) else dict(t) for t in policy["tiers"]]
            if tiers != policy["tiers"]:
                proposal["tiers"] = tiers
                lines.append("Proposed tiers: " + "; ".join(f"up to {t['max_discount']}%: {t['approver']}" for t in tiers))
                confirm.append("the discount limits per approver (kept at the policy's: "
                               + ", ".join(f"{t['max_discount']}%" for t in tiers) + ")")
        sections.append(("Approvers", ["Rank 0 needs no approval; higher ranks can approve bigger discounts.", "", *lines]))
    segs = vals.get("segment") or {}
    if segs:
        sections.append(("Segments", ["Discounts are compared within each segment, under your own names: "
                                      + ", ".join(f"{v} ({n})" for v, n in segs.items()) + "."]))
    return rl.write_prep(a.out, "revops-deal-desk", prof, proposal, confirm, sections)


def _main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--deals", required=True)
    ap.add_argument("--price-book", required=True)
    ap.add_argument("--invoices")
    ap.add_argument("--amendments", help="CSV/XLSX with deal_id, effective_date, annual_change")
    ap.add_argument("--policy")
    ap.add_argument("--as-of")
    ap.add_argument("--date-order", choices=("dmy", "mdy", "auto"),
                    help="day-first or month-first dates in every file; overrides the policy's date_order")
    ap.add_argument("--prep", action="store_true",
                    help="profile the files and propose policy entries in the team's own words, then stop")
    ap.add_argument("--deal-events", help="CSV/XLSX with deal_id, event, date (optional stage, segment): procurement, "
                    "security review and redlines")
    ap.add_argument("--quotes", help="CSV/XLSX quote history: quote_id, deal_id, stage, created, discount_pct, "
                    "quote_total, currency, primary")
    ap.add_argument("--quote-lines", help="CSV/XLSX with quote_id, product, quantity, net_price (optional approved_free)")
    ap.add_argument("--booking-checks", help="CSV/XLSX log of order management's checks of won deals: deal_id, "
                    "submitted_at, result, reason, corrected_fields")
    ap.add_argument("--orders", help="signed order totals: deal_id, order_total, currency (revops-contract-extract "
                    "order_row.ts writes this file)")
    ap.add_argument("--approval-requests", help="CSV/XLSX with request_id, deal_id, level, requested_at, decided_at")
    ap.add_argument("--discount-bands", action="store_true",
                    help="also write average discount by deal size, segment, approval level and week of quarter")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        result = prep(a) if a.prep else run(a)
    except (InputError, rl.PrepError) as e:
        print(json.dumps({"error": str(e)}))
        return 1
    print(json.dumps(result, indent=1, default=str))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
