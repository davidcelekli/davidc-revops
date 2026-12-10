#!/usr/bin/env python3
"""Check closed deals against pricing and approval rules, analyse discounting, and reconcile
booked vs billed. Read-only: reads files, writes a report folder.

Standard library only (openpyxl for .xlsx if installed). No network.

    python3 deal_check.py --deals deals.csv --price-book price_book.csv \
        [--invoices invoices.csv] [--amendments amendments.csv] [--policy policy.json] \
        [--as-of 2026-11-30] --out deal-desk-report/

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
    },
    "book": {
        "product": ["product", "product_name", "sku"],
        "unit": ["unit", "billing_unit"],
        "list_price": ["list_price", "unit_list_price", "list", "price"],
        "charge_type": ["charge_type", "billing_type", "charge_model", "recurrence", "revenue_type"],
    },
    "invoices": {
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
        "deal_id": ["deal_id", "opportunity_id", "quote_id", "contract_id"],
        "effective_date": ["effective_date", "amendment_date", "start_date"],
        "annual_change": ["annual_change", "arr_change", "change_amount", "amount"],
    },
}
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
    "review_terms": ["opt_out", "mfn", "uncapped_liability", "free_months", "ramp", "termination_for_convenience"],
    "standard_payment_terms": ["annual_upfront", "net_30"],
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
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            head = [norm_header(h) for h in (reader.fieldnames or [])]
            data = [{norm_header(k): (v or "").strip() for k, v in r.items() if k is not None} for r in reader]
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


def num(v, default=None):
    try:
        return float(str(v).replace(",", "").replace("$", "").replace("%", "").strip())
    except (TypeError, ValueError):
        return default


MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_name) if m})
NUMERIC_DATE = re.compile(r"^(\d{1,2})([/.\-])(\d{1,2})\2(\d{2,4})(?:[T ,].*)?$")


def detect_date_order(values):
    """Day-first ("dmy") or month-first ("mdy") for a column of numeric dates, from values above 12."""
    first_big = second_big = dots = 0
    for v in values:
        mm = NUMERIC_DATE.match(str(v).strip())
        if not mm:
            continue
        a, sep, b = int(mm.group(1)), mm.group(2), int(mm.group(3))
        first_big += a > 12
        second_big += b > 12
        dots += sep in ".-"
    if first_big and not second_big:
        return "dmy"
    if second_big and not first_big:
        return "mdy"
    return "dmy" if dots else "mdy"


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
            day, month = (a, b) if order == "dmy" else (b, a)
            return dt.date(y, month, day)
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


def convert_dates(rows, label, cols, notes):
    """Parse date columns in place, detecting day/month order per column; count failures."""
    for col in cols:
        vals = [r[col] for r in rows if r.get(col) not in (None, "")]
        if not vals:
            continue
        order = detect_orders(vals)
        for cls, o in order.items():
            name = {"/": "with /", ".": "with . or -"}[cls]
            notes.setdefault("date_orders", {})[f"{label}.{col} ({name})"] = "day first" if o == "dmy" else "month first"
        for r in rows:
            if r.get(col) in (None, ""):
                continue
            d = parse_date(r[col], order)
            if d is None:
                key = f"{label}.{col}"
                notes.setdefault("parse_failures", {})[key] = notes["parse_failures"].get(key, 0) + 1
            r[col] = d


def parse_term(v):
    """Term in months from "36", "36 months", "3 years", "1 yr"."""
    s = str(v or "").strip().lower()
    mm = re.match(r"^(\d+(?:\.\d+)?)\s*(y|yr|yrs|year|years|m|mo|mos|month|months)?\.?$", s)
    if not mm:
        return None
    n = float(mm.group(1))
    return n * 12 if (mm.group(2) or "").startswith("y") else n


def normalise_status(s):
    mine = STATUS_VALUES.get(str(s or "").strip().lower())
    if mine:
        return mine
    words = set(re.findall(r"[a-z]+", str(s or "").lower()))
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
ONE_TIME_CHARGE = re.compile(r"(^|_)(one_?time|once|setup|set_up|one_off)($|_)")
RECURRING_WORDS = PERIOD_WORDS | {"usage", "metered", "retainer", "renewal", "renewing"}
UNIT_FILLER = {"per", "a", "an", "each", "the", "fee", "fees", "charge", "only"}


def recurring_words(key):
    return set(key.replace("non_recurring", "").split("_")) & RECURRING_WORDS


def charge_kind(charge):
    """"one_time", "recurring", or None when the charge-type text says neither (e.g. Advance,
    Services). A recurring or period word wins over a one-time one ("Subscription incl. setup")."""
    c = term_key(charge or "")
    if not c:
        return None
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


def is_one_time(charge, unit, policy):
    """A line billed once: its charge type says so, or, when the charge type says neither, its
    price-book unit is a one-time unit. When in doubt it stays recurring."""
    kind = charge_kind(charge)
    if kind:
        return kind == "one_time"
    return unit_kind(unit, policy) == "one_time"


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


def money(x):
    return f"${x:,.0f}"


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
        unknown = sorted(k for k in user if k not in DEFAULT_POLICY)
        if unknown:
            raise InputError(f"unknown policy keys: {', '.join(unknown)} (allowed: {', '.join(sorted(DEFAULT_POLICY))})")
        for k, v in user.items():
            if k == "approver_rank":
                # your ranks replace the default titles, so two rank scales never mix
                policy[k] = {"": 0, "none": 0, **{kk.lower(): vv for kk, vv in v.items()}}
            elif isinstance(v, dict) and isinstance(policy.get(k), dict):
                policy[k].update(v)
            else:
                policy[k] = v
    for t in policy["tiers"]:
        if approver_rank(t["approver"], policy) is None:
            raise InputError(f"policy tier approver '{t['approver']}' has no entry in approver_rank; add it")
    return policy


# ---------- deals ----------

def build_deals(lines, book, policy, notes=None, has_status=True):
    notes = notes if notes is not None else {}
    deals = {}
    book_price = {b["product"].strip().lower(): num(b.get("list_price")) for b in book if b.get("product")}
    book_kind = {b["product"].strip().lower(): (b.get("charge_type"), b.get("unit")) for b in book if b.get("product")}
    once = notes.setdefault("one_time_products", [])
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
        lt = nt = ot = 0.0
        d["line_info"] = []
        for ln in d["lines"]:
            q = num(ln.get("quantity"), 1.0)
            lp = num(ln.get("list_price"))
            npx = num(ln.get("net_price"))
            dv = ln.get("discount_pct")
            dp = num(dv)
            if dp is not None and fraction and "%" not in str(dv):
                dp *= 100
            prod = (ln.get("product") or "").strip().lower()
            bp = book_price.get(prod)
            if prod and bp is None:
                issue(d, "medium", "product_missing", f"product '{ln.get('product')}' not in the price book")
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
                if not charge_kind(charge) and unit_kind(unit, policy) == "doubt" \
                        and f"{ln.get('product')} ({unit})" not in doubt:
                    doubt.append(f"{ln.get('product')} ({unit})")
                if is_one_time(charge, unit, policy):
                    ot += npx * q
                    if (ln.get("product") or "") not in once:
                        once.append(ln.get("product") or "")
                d["line_info"].append({"product": ln.get("product") or "unknown", "list": ref * q, "net": npx * q,
                                       "discount": round(100 * (1 - npx / ref), 2) if ref else 0.0})
        d["list_total"] = lt
        d["net_annual"] = nt
        d["one_time"] = ot                  # billed once; reconciliation keeps it out of the contract years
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
    return deals


def effective_discount(d):
    """1 - net contract value / (list annual x term years), free months earning nothing. None
    without free months (it equals the headline discount then). Uplifts are left out of both sides."""
    if not d["free_months"] or not d["list_total"] or not d.get("term_known", True):
        return None
    paid = max(0.0, d["term"] - d["free_months"]) / d["term"]
    return round(100 * (1 - d["net_annual"] / d["list_total"] * paid), 2)


def issue(d, severity, code, msg):
    d["issues"].append({"severity": severity, "code": code, "msg": msg})


def tier_index(discount, policy):
    tiers = policy["tiers"]
    for i, t in enumerate(tiers):
        if discount < t["max_discount"]:
            return i
    return len(tiers) - 1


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
    review = {term_key(t) for t in policy["review_terms"]}
    has_review_terms = any(t in review for t in d["terms"])
    tiers = policy["tiers"]
    base_idx = tier_index(d["discount"], policy)
    idx = base_idx
    floor = policy["line_share_floor_pct"] / 100
    for li in d.get("line_info", []):
        li_idx = tier_index(li["discount"], policy)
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
    eff_sets = eff is not None and tier_index(eff, policy) > idx
    if eff_sets:
        idx = tier_index(eff, policy)
        issue(d, "medium", "effective_discount",
              f"effective discount {eff:g}% (headline {d['discount']:g}%, "
              + ("1 free month (assumed)" if d["free_months_assumed"] else f"{d['free_months']:g} free months")
              + f" over {d['term']:g} months) needs {tiers[idx]['approver']}: the effective rate sets the approval level")
    # when the effective rate already priced in the free months, they don't escalate a second time
    escalating = [t for t in d["terms"] if t in review and not (eff_sets and t == "free_months")]
    if escalating:
        idx = min(idx + 1, len(tiers) - 1)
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
        elif got < need:
            issue(d, "high", "under_approved",
                  f"{d['approval_basis']:g}% {'effective ' if eff_sets else ''}discount"
                  f"{' with non-standard terms' if escalating else ''} "
                  f"needed {d['required_approver']}, approved by {recorded or 'nobody'}")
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
    """Per approval boundary B: won deals with a discount in [B - window, B) vs [B, B + window).
    Flagged when enough sit just under the line and they outnumber those just over it."""
    w = policy["bunching_window_points"]
    n = max(1, len(won))
    out = []
    for t in policy["tiers"]:
        b = t["max_discount"]
        if b >= 100:
            continue
        under = sum(1 for d in won if b - w <= d["discount"] < b)
        over = sum(1 for d in won if b <= d["discount"] < b + w)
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


def realization(won, policy):
    """Price realization: net / price-book list, weighted by deal value, overall and by fiscal quarter,
    segment and rep. Annual values, so a deal's term doesn't weigh it."""
    groups = defaultdict(lambda: [0, 0.0, 0.0])
    fy = policy["fiscal_year_start_month"]
    for d in won:
        cd = date(d.get("close_date"))
        for dim, g in (("all", "all won deals"), ("quarter", quarter_label(cd, fy) if cd else "unknown"),
                       ("segment", d.get("segment") or "unknown"), ("rep", d.get("rep") or "unknown")):
            x = groups[(dim, g)]
            x[0] += 1
            x[1] += d["list_total"]
            x[2] += d["net_annual"]
    order = {"all": 0, "quarter": 1, "segment": 2, "rep": 3}
    return [{"dimension": dim, "group": g, "deals": n, "list_value": round(lv, 2), "net_value": round(nv, 2),
             "realization_pct": round(100 * nv / lv, 1) if lv else None}
            for (dim, g), (n, lv, nv) in sorted(groups.items(), key=lambda kv: (order[kv[0][0]], kv[0][1]))]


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


def analyse_discounts(won, lost, policy):
    a = {}
    discs = [d["discount"] for d in won]
    list_sum = sum(d["list_total"] for d in won)
    weighted = 100 * (1 - sum(d["net_annual"] for d in won) / list_sum) if list_sum else 0.0
    a["deals"] = len(won)
    a["weighted_discount"] = round(weighted, 1)
    a["median_discount"] = round(statistics.median(discs), 1) if discs else 0
    a["share_discounted"] = round(sum(1 for x in discs if x > 0.05) / max(1, len(discs)), 3)
    a["bands"] = dict(Counter(band(x) for x in discs))
    team = statistics.mean(discs) if discs else 0
    by_rep = defaultdict(list)
    for d in won:
        by_rep[d.get("rep") or "unknown"].append(d["discount"])
    a["by_rep"] = sorted(({"rep": r, "deals": len(v), "avg_discount": round(statistics.mean(v), 1),
                           "vs_team": round(statistics.mean(v) / team, 2) if team else None}
                          for r, v in by_rep.items()), key=lambda x: (-x["avg_discount"], x["rep"]))
    a["rep_outliers"] = [x for x in a["by_rep"] if x["deals"] >= policy["rep_min_deals"] and x["vs_team"]
                         and x["vs_team"] >= policy["rep_outlier_ratio"]]
    by_seg = defaultdict(list)
    for d in won:
        by_seg[d.get("segment") or "unknown"].append(d["discount"])
    a["by_segment"] = {s: round(statistics.mean(v), 1) for s, v in by_seg.items()}
    prod = defaultdict(lambda: {"list": 0.0, "net": 0.0, "deals": set()})
    for d in won:
        for li in d.get("line_info", []):
            p = prod[li["product"]]
            p["list"] += li["list"]
            p["net"] += li["net"]
            p["deals"].add(d["deal_id"])
    a["by_product"] = {k: {"deals": len(v["deals"]), "weighted_discount": round(100 * (1 - v["net"] / v["list"]), 1)
                           if v["list"] else 0.0} for k, v in sorted(prod.items())}
    late, rest, weeks, undated = [], [], defaultdict(list), 0
    fy = policy["fiscal_year_start_month"]
    for d in won:
        cd = date(d.get("close_date"))
        if not cd:
            undated += 1
            continue
        days = (quarter_end(cd, fy) - cd).days
        (late if days < policy["late_quarter_days"] else rest).append(d["discount"])
        weeks[week_of_quarter(cd, fy)].append(d["discount"])
    a["quarter_end"] = {"late_deals": len(late), "late_avg": mean1(late), "other_avg": mean1(rest), "undated": undated}
    a["by_week_of_quarter"] = {str(w): {"deals": len(weeks[w]), "avg_discount": mean1(weeks[w])}
                               for w in range(1, 14) if weeks[w]}
    disc_only = [x for x in discs if x > 0.05]
    rounds = sum(1 for x in disc_only if abs(x - round(x / 5) * 5) < 0.05)
    a["round_number_share"] = round(rounds / len(disc_only), 3) if disc_only else 0
    r2, status = ols_r2(won)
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
        dd = weighted / 100
        a["break_even"] = {"win_rate": round(w, 3), "avg_discount": round(weighted, 1),
                           "win_rate_multiplier_needed": round(1 / (1 - dd), 3) if dd < 1 else None,
                           **rate_ci(len(won), len(won) + len(lost), policy)}
    by_appr = defaultdict(list)
    for d in won:
        if d["discount"] > 0.05:
            by_appr[(d.get("approver_role") or "none")].append(d["discount"])
    a["practice_by_approver"] = {k: {"deals": len(v), "min": round(min(v), 1), "max": round(max(v), 1),
                                     "median": round(statistics.median(v), 1)} for k, v in by_appr.items()}
    hours = []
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
    if hours:
        hs = sorted(hours)
        a["approval_hours"] = {"n": len(hs), "median": round(statistics.median(hs), 1),
                               "p90": round(hs[min(len(hs) - 1, int(0.9 * len(hs)))], 1)}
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


def contract_years(d, anchor, uplift, amends):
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
                note = f"; includes an amendment of {money(chg)} a year from {eff}"
        years.append({"k": k, "ys": ys, "ye": ye, "months": months, "exp": max(0.0, exp), "note": note,
                      "base": base, "full_days": full_days})
    return years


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
    within `credit_days` of it, cancels it."""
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
            if expected <= 0 or a[2] + b[2] <= expected * (1 + tol):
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


def reconcile(won, invoices, policy, as_of, amendments=None, stats=None):
    """Booked vs billed per contract year. Invoices are spread over contract years by the days
    their service period overlaps each year; the year in progress is compared pro rata."""
    stats = stats if stats is not None else {}
    stats.update({"deals_without_start": 0, "invoices_without_date": 0})
    not_billed, unknown_status, n_credits = Counter(), Counter(), 0
    by_deal = defaultdict(list)
    for v in invoices:
        if v.get("deal_id"):
            by_deal[v["deal_id"]].append(v)
    amends = defaultdict(list)
    for x in amendments or []:
        eff, chg = date(x.get("effective_date")), num(x.get("annual_change"))
        if x.get("deal_id") and eff and chg is not None:
            amends[x["deal_id"]].append((eff, chg))
    ex = []
    tol = policy["recon_tolerance_pct"] / 100
    gap_days, tw = policy["billing_gap_days"], policy["timing_window_days"]

    def add(d, kind, label, amount, detail):
        ex.append({"deal_id": d["deal_id"], "account": d.get("account", ""), "check": kind, "label": label,
                   "amount_at_stake": round(amount, 2), "detail": detail})

    for d in won:
        start = date(d.get("contract_start")) or date(d.get("close_date"))
        if not start:
            stats["deals_without_start"] += 1
            continue
        if start > as_of:
            continue
        annual = d.get("recurring_annual", d["net_annual"])
        fee = d.get("one_time", 0.0)
        uplift = num(d.get("uplift_pct"), 0.0) / 100
        term = d["term"]
        snap = policy["anniversary_snap_days"]

        invs, credits, fee_billed, labelled = [], [], 0.0, False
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
            if charge_kind(v.get("charge_type")):
                labelled = True
                if charge_kind(v["charge_type"]) == "one_time":   # a one-time row is compared with the fee
                    fee_billed += amt
                    continue
            x = [ps, pe + dt.timedelta(days=1) if pe and pe >= ps else None, amt, v.get("invoice_id") or ""]
            (credits if credit else invs).append(x)
        age0 = (as_of - start).days
        if labelled and fee_billed > fee * (1 + tol) + 0.005:
            add(d, "one-time fee overbilled", "possible overbilling (customer risk)", fee_billed - fee,
                f"one-time charges billed {money(fee_billed)}, booked {money(fee)}")
        elif labelled and fee and fee_billed < fee * (1 - tol) and age0 > gap_days:
            add(d, "one-time fee underbilled", "possible timing difference" if age0 <= tw else "possible leakage",
                fee - fee_billed, f"one-time charges billed {money(fee_billed)}, booked {money(fee)}")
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
                f"{inv_name(keep)} and {inv_name(dup)} both bill the period from {dup[0]} for {money(dup[2])}; "
                "the second is left out of the year checks")
            invs.remove(dup)
        for dup, credit in cancelled:   # a duplicate and the credit note that reverses it both drop out
            invs.remove(dup)
            credits.remove(credit)
        L = billing_period(invs, d)
        starts = [x[0] for x in invs]

        if not invs:
            years = contract_years(d, start, uplift, amends.get(d["deal_id"], []))
            if credits:
                stats["credits_without_invoice"] = stats.get("credits_without_invoice", 0) + len(credits)
            age = (as_of - start).days
            if age > gap_days:
                label = "possible timing difference" if age <= tw else "possible leakage"
                due = fee_off + sum(y["exp"] if (L >= 12 or y["ye"] <= as_of) else y["exp"] * min(1.0, ((as_of - y["ys"]).days + 1) / (y["ye"] - y["ys"]).days)
                          for y in years if y["ys"] <= as_of)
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
        years = contract_years(d, anchor, uplift, amends.get(d["deal_id"], []))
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
            for y in years:
                lo = dt.date.min if y["k"] == 0 else y["ys"]
                hi = dt.date.max if y["k"] == len(years) - 1 else y["ye"]
                alloc[y["k"]] += amt * overlap(ps, pe, lo, hi) / days
                if iid is not None and overlap(ps, pe, y["ys"], y["ye"]):
                    spans[y["k"]].append((max(ps, y["ys"]), min(pe, y["ye"])))
        covered_spans = [merge_spans(sp) for sp in spans]   # days invoiced, counted once however many invoices
        cover = [sum((b - a).days for a, b in sp) for sp in covered_spans]
        alloc[0] -= fee_off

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
            absorbed = late_amt if (strict and k == 0) else 0.0   # already reported as a late billing start
            if strict:
                due = exp
                basis = f"expected {money(exp)}"
            else:
                # year in progress: check the rate on the days invoiced so far, amendments where they fall
                due = y["base"] * cover[k] / ydays + sum(chg * overlap(eff, dt.date.max, a0, a1) / y["full_days"]
                                                         for eff, chg in deal_amends for a0, a1 in covered_spans[k])
                basis = f"expected {money(due)} for the {cover[k]} days invoiced so far"
            # free months may be spread over year 1 or taken as months with no invoice
            due_hi = due if (strict or k or not free_days) else \
                (exp + annual * d["free_months"] / 12) * cover[k] / ydays
            if got < due * (1 - tol) and due - absorbed - got > tol * exp:
                prev = alloc[k - 1] if k >= 1 else None
                prev_rate = annual * (1 + uplift) ** (k - 1)
                same = k >= 1 and abs(got - prev_rate * due / exp) <= tol * max(got, 1.0) if exp else False
                if uplift and prev and same and abs(prev - prev_rate) <= tol * prev_rate:
                    add(d, "uplift not applied", "possible leakage", due - got,
                        f"year {k + 1} billed {money(got)} at the year {k} rate; contract has a {uplift:.0%} uplift")
                else:
                    add(d, f"year {k + 1} underbilled", "possible leakage", due - absorbed - got,
                        f"{basis}, billed {money(got)}{y['note']}"
                        + (f"; {money(absorbed)} of the gap is counted under late billing start" if absorbed else "")
                        + (f"; a {money(fee_off)} one-time fee was taken off year 1's billing" if k == 0 and fee_off else ""))
            elif got > due_hi * (1 + tol) and got - due_hi > tol * exp:
                add(d, f"year {k + 1} overbilled", "possible overbilling (customer risk)", got - due_hi,
                    f"{basis}, billed {money(got)}{y['note']}"
                    + (f" after taking off a {money(fee_off)} one-time fee" if k == 0 and fee_off else ""))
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
    ex.sort(key=lambda e: (-e["amount_at_stake"], e["deal_id"]))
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
    convert_dates(lines, "deals", DATE_COLUMNS["deals"], notes)
    convert_dates(invoices, "invoices", DATE_COLUMNS["invoices"], notes)
    convert_dates(amendments, "amendments", DATE_COLUMNS["amendments"], notes)
    if a.as_of:
        as_of = parse_date(a.as_of, detect_orders([a.as_of]))
        if not as_of:
            raise InputError(f"--as-of '{a.as_of}' is not a date; use YYYY-MM-DD")
    else:
        all_dates = [ln.get("close_date") for ln in lines] + [v.get(k) for v in invoices
                                                               for k in ("period_start", "invoice_date")]
        all_dates = [x for x in all_dates if isinstance(x, dt.date)]
        as_of = max(all_dates) if all_dates else None

    has_status = "status" in dcols
    deals = build_deals(lines, book, policy, notes, has_status=has_status)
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
        recon_reason = "no dates found to set the as-of date; pass --as-of"
    else:
        if a.amendments and "deal_id" not in acols:
            notes["amendments_not_used"] = "the amendments file has no deal ID column"
            amendments = []
        exceptions = reconcile(won, invoices, policy, as_of, amendments, rstats)
    won_ids = {d["deal_id"] for d in won}
    unmatched = sum(1 for v in invoices if v.get("deal_id") and v["deal_id"] not in won_ids) if not recon_reason else 0

    os.makedirs(a.out, exist_ok=True)
    sev_rank = {"high": 0, "medium": 1, "low": 2}
    rows = []
    for d in sorted(won, key=lambda d: (min([sev_rank[i["severity"]] for i in d["issues"]] or [3]), -d["net_annual"], d["deal_id"])):
        rows.append({"deal_id": d["deal_id"], "account": d.get("account", ""), "rep": d.get("rep", ""),
                     "close_date": d.get("close_date") or "", "list_annual": round(d["list_total"], 2),
                     "net_annual": round(d["net_annual"], 2), "discount_pct": d["discount"],
                     "term_months": d["term"], "required_approver": d["required_approver"],
                     "recorded_approver": d.get("approver_role") or ("" if has_approver else "not assessed"),
                     "discount_reason": d.get("discount_reason") or "",
                     "worst_severity": min((i["severity"] for i in d["issues"]), key=lambda s: sev_rank[s], default=""),
                     "issues": " | ".join(i["msg"] for i in d["issues"])})
    # review-only CSVs: a cell like =HYPERLINK(...) from the CRM must not run when opened in a spreadsheet
    write_rows(os.path.join(a.out, "deal_checks.csv"), list(rows[0]), rows)
    write_rows(os.path.join(a.out, "realization.csv"), list(real[0]), real)
    if not recon_reason:
        write_rows(os.path.join(a.out, "reconciliation_exceptions.csv"),
                   ["deal_id", "account", "check", "label", "amount_at_stake", "detail"], exceptions)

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
              "no_discount_expiry": len(having("no_expiry")) if has_expiry else None}
    leak = sum(e["amount_at_stake"] for e in exceptions if e["label"] == "possible leakage")
    timing = sum(e["amount_at_stake"] for e in exceptions if e["label"].startswith("possible timing difference"))
    over = sum(e["amount_at_stake"] for e in exceptions if e["label"].startswith("possible overbilling"))
    small = len(won) < policy["min_won_deals"]
    discounted = [d for d in won if d["discount"] > 0.05]
    rates = {"share_discounted": rate_ci(len(discounted), len(won), policy),
             "round_number_share": rate_ci(sum(1 for d in discounted if abs(d["discount"] - round(d["discount"] / 5) * 5) < 0.05),
                                           len(discounted), policy),
             "no_reason_code": rate_ci(counts["no_reason_code"], len(won), policy)}
    if has_approver:
        rates["under_approved"] = rate_ci(len(under), len(won), policy)
    recs = recommendations(policy, won, counts, under, exceptions, leak, analysis, small, repeats)
    summary = {"as_of": as_of.isoformat() if as_of else None, "policy_source": policy_source, "policy": policy,
               "won_deals": len(won), "lost_deals": len(lost), "open_deals": len(opened),
               "status_column": has_status, "approver_column": has_approver, "indicative_only": small,
               "data_notes": notes, "rule_counts": counts, "multi_year_12_month_median": my_base,
               "discounts": analysis, "repeat_exceptions": repeats, "segment_column": "segment" in dcols,
               "reconciliation": None if recon_reason else
               {"exceptions": len(exceptions), "possible_leakage": round(leak, 2), "possible_timing": round(timing, 2),
                "possible_overbilling": round(over, 2), "invoices_not_matched_to_a_won_deal": unmatched, **rstats},
               "reconciliation_not_assessed": recon_reason, "recommendations": recs, "rate_intervals": rates,
               "realization": {"overall_pct": real[0]["realization_pct"],
                               "by_quarter": {r["group"]: r["realization_pct"] for r in real if r["dimension"] == "quarter"}}}
    with open(os.path.join(a.out, "deal_desk_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(render_report(policy, policy_source, as_of, lines, deals, won, lost, opened, dcols, notes, counts,
                               my_base, analysis, recon_reason, exceptions, leak, timing, over, unmatched, rstats,
                               small, recs, a, repeats, real))
    return {"out": os.path.abspath(a.out), "won": len(won), "lost": len(lost), "open": len(opened),
            "rule_counts": counts, "reconciliation": summary["reconciliation"]}


def recommendations(policy, won, counts, under, exceptions, leak, analysis, small, repeats=None):
    recs = []
    if under:
        recs.append({"when": "this week", "what": "Enforce discount approval in the quoting tool so a quote can't be sent without the required approver",
                     "why": f"{len(under)} of {len(won)} won deals ({len(under) / len(won):.0%}) were approved below the level their discount needed",
                     "measure": "share of deals approved at the right level", "owner": "RevOps", "effort": "M"})
    if counts["approver_unrecognised"]:
        recs.append({"when": "this week", "what": "Map every approver value to a level in approver_rank (or make the approver field a picklist of roles)",
                     "why": f"{counts['approver_unrecognised']} deals have an approver the script can't rank, so their approval wasn't checked",
                     "measure": "deals with an unrecognised approver", "owner": "RevOps", "effort": "S"})
    if exceptions and leak:
        recs.append({"when": "this week", "what": "Finance to review the reconciliation exceptions, largest first",
                     "why": f"{money(leak)} of possible leakage across {sum(1 for e in exceptions if e['label'] == 'possible leakage')} exceptions",
                     "measure": "dollars confirmed and invoiced; exceptions closed", "owner": "finance", "effort": "M",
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
        recs.append({"when": "this quarter", "what": "Make billing start a required field at close and complete the deal record within 24 hours of signature",
                     "why": f"some contracts started billing more than {policy['billing_gap_days']} days {LABEL} after their start date",
                     "measure": "days from contract start to first invoice", "owner": "RevOps and finance", "effort": "S"})
    if small:
        for r in recs:
            r["why"] += f" (indicative only: under {policy['min_won_deals']} won deals)"
    return recs


def pct_or_dash(v):
    return "-" if v is None else f"{v}%"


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
          f"- Deals file: {len(lines)} rows, {len(deals)} deals"
          + (f", closed {min(dates)} to {max(dates)}" if dates else ", no readable close dates") + ".",
          f"- Expected columns missing: {', '.join(missing) or 'none'}."
          + ("" if "status" in dcols else " No status column, so every deal is treated as won."),
          f"- Duplicate deal and product lines: {dup}."]
    if notes.get("discount_as_fraction"):
        L.append("- Every discount value is 1 or less, so the discount column was read as fractions (0.15 = 15%).")
    if notes.get("one_time_products"):
        L.append("- Products read as one-time (unit or charge type; billed once, so reconciliation keeps them out of "
                 "the contract years): one-time: " + ", ".join(notes["one_time_products"]) + ".")
    if notes.get("assumed_recurring"):
        L.append("- Products assumed recurring (the unit mentions a one-time word among others; set charge_type "
                 "to be sure): " + ", ".join(notes["assumed_recurring"]) + ".")
    if notes.get("lines_without_price"):
        L.append(f"- {notes['lines_without_price']} lines had no net price or discount and were treated as sold at list price.")
    if notes.get("parse_failures"):
        L.append("- Values that could not be read (left blank): "
                 + ", ".join(f"{k} {v}" for k, v in sorted(notes["parse_failures"].items())) + ".")
    if notes.get("date_orders"):
        L.append("- Date order detected per column: " + ", ".join(f"{k} {v}" for k, v in sorted(notes["date_orders"].items())) + ".")
    if notes.get("amendments_not_used"):
        L.append(f"- Amendments not used: {notes['amendments_not_used']}.")
    tl = ", ".join(f"{t['approver']} under {t['max_discount']}%" for t in policy["tiers"][:-1])
    L += ["", "## Rule checks", "",
          f"Approval tiers: {tl}, {policy['tiers'][-1]['approver']} above "
          f"(synthesis of HubSpot [company], Resonate [vendor] and T2D3 [practitioner]; 30% line: McKinsey [practitioner])."]
    if counts["under_approved"] is None:
        L.append("- Approval level: not assessed: no approver column.")
    else:
        L.append(f"- Approved below the level the discount needed: **{counts['under_approved']}** "
                 f"({counts['under_approved'] / len(won):.0%} of won deals; 95% interval "
                 f"{ci_text(counts['under_approved'], len(won), policy)}).")
        if counts["approver_unrecognised"]:
            L.append(f"- Approver not recognised (add it to approver_rank, then re-run): **{counts['approver_unrecognised']}**.")
    L += [f"- Discount of {policy['reason_required_from']}% {LABEL} or more with no reason code (Ibbaka [practitioner]: a "
          f"reason on every discount): **{counts['no_reason_code']}**",
          f"- List price more than {policy['price_tolerance_pct']}% {LABEL} off the price book, or net more than "
          f"{policy['net_math_tolerance_pct']}% {LABEL} off list x (1 - discount): **{counts['price_errors']}**",
          f"- Non-standard terms needing review: **{counts['non_standard_terms']}**",
          f"- A line discounted into a higher approval tier than the deal (lines of {policy['line_share_floor_pct']}% "
          f"{LABEL} or more of deal value set the level): **{counts['line_discounts']}**",
          f"- Payment terms other than {' or '.join(policy['standard_payment_terms'])} {LABEL}: **{counts['payment_terms']}**; "
          f"terms outside {policy['term_min']}-{policy['term_max']} months {LABEL}: **{counts['term_range']}**"]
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
          f"- Weighted average discount: **{analysis['weighted_discount']}%**; median {analysis['median_discount']}%; "
          f"{analysis['share_discounted']:.0%} of deals discounted.",
          "- By band: " + ", ".join(f"{b} {analysis['bands'].get(b, 0)}" for b in ("0%", "0-10%", "10-20%", "20-30%", "30%+")) + ".",
          "- By segment: " + ", ".join(f"{s} {v}%" for s, v in sorted(analysis["by_segment"].items())) + ".",
          "- By product (weighted): " + ", ".join(f"{p} {v['weighted_discount']}% ({v['deals']} deals)"
                                                 for p, v in analysis["by_product"].items()) + "."]
    if qe["late_avg"] is None or qe["other_avg"] is None:
        L.append(f"- Last {policy['late_quarter_days']} days {LABEL} of the quarter vs the rest: not assessed "
                 f"({qe['late_deals']} late deals, {qe['undated']} without a readable close date).")
    else:
        L.append(f"- Last {policy['late_quarter_days']} days {LABEL} of the quarter: {qe['late_deals']} deals averaging "
                 f"{qe['late_avg']}% vs {qe['other_avg']}% for the rest of the quarter. InsideSales Labs found lower win "
                 "rates at quarter end (2017, general B2B [vendor]); it gives no day window.")
    if analysis["by_week_of_quarter"]:
        L.append("- Week of quarter (fiscal year starts in month "
                 f"{policy['fiscal_year_start_month']}): "
                 + ", ".join(f"wk {w} {v['avg_discount']}% ({v['deals']})" for w, v in analysis["by_week_of_quarter"].items()) + ".")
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
    elif status == "not testable":
        L.append("- What explains discount variation: not testable (deal size, term or discount doesn't vary).")
    else:
        L.append("- Too few deals to test what explains discount variation.")
    L += ["", "| Rep | Deals | Avg discount | vs team |", "|---|---|---|---|"]
    for r in analysis["by_rep"]:
        flag = " **outlier**" if r in analysis["rep_outliers"] else ""
        L.append(f"| {r['rep']} | {r['deals']} | {r['avg_discount']}% | {r['vs_team'] if r['vs_team'] is not None else '-'}x{flag} |")
    L.append(f"\nOutlier: {policy['rep_outlier_ratio']}x the team average with {policy['rep_min_deals']}+ deals {LABEL}.")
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
        h = analysis["approval_hours"]
        L.append(f"\nApproval time: median {h['median']} hours, 90th percentile {h['p90']} hours ({h['n']} deals).")
    if real:
        def part(dim):
            return [r for r in real if r["dimension"] == dim and r["realization_pct"] is not None]
        reps = sorted(part("rep"), key=lambda r: (r["realization_pct"], r["group"]))[:3]
        L += ["", "## Price realization", "",
              f"Net as a share of price-book list, weighted by deal value (won deals, annual values): "
              f"**{real[0]['realization_pct']}%** overall. Full table: `realization.csv`.",
              "- By quarter: " + ", ".join(f"{r['group']} {r['realization_pct']}% ({r['deals']})" for r in part("quarter")) + ".",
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
        L += [f"- Possible leakage: **{money(leak)}**; possible timing differences: {money(timing)}; possible overbilling "
              f"(customer risk): {money(over)}.",
              f"- {len(exceptions)} exceptions in `reconciliation_exceptions.csv`, largest first.",
              f"- Method: invoices are spread over contract years by the days their service period overlaps each year; "
              f"the year in progress is compared pro rata, with one billing period of slack. Tolerance "
              f"{policy['recon_tolerance_pct']}% {LABEL}; billing start gap over {policy['billing_gap_days']} days {LABEL}, "
              f"read as a timing difference up to {policy['late_start_timing_days']} days {LABEL}; missing invoices read "
              f"as timing up to {policy['timing_window_days']} days {LABEL}."]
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
        if rstats.get("credits_without_invoice"):
            L.append(f"- {rstats['credits_without_invoice']} credit notes belong to deals with no invoice and were not used.")
        L.append("")
        for e in exceptions[:10]:
            L.append(f"- {e['deal_id']} ({e['account']}): {e['check']}, {e['label']}, {money(e['amount_at_stake'])}. {e['detail']}.")
    L += ["", "## Recommendation candidates", "", "The agent turns these into the final recommendations (see SKILL.md).", ""]
    for r in recs:
        dec = " **(decision for you)**" if r.get("decision") else ""
        L.append(f"- **{r['when']}:** {r['what']}{dec}. Why: {r['why']}. Measure: {r['measure']}. Owner: {r['owner']}. Effort: {r['effort']}.")
    return "\n".join(L) + "\n"


CLOSED_WORDS = re.compile(r"\b(closed|signed|booked|cancel+ed|dead|churned|disqualified|rejected|executed|done)\b")
RANK_WORDS = [(3, r"\b(cfo|ceo|chief|president|board)\b"), (2, r"\b(vp|vice|head|cro|svp|evp|avp|rvp|gvp)\b"),
              (1, r"\b(manager|director|lead|mgr|dir|rsd)\b")]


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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--deals", required=True)
    ap.add_argument("--price-book", required=True)
    ap.add_argument("--invoices")
    ap.add_argument("--amendments", help="CSV/XLSX with deal_id, effective_date, annual_change")
    ap.add_argument("--policy")
    ap.add_argument("--as-of")
    ap.add_argument("--prep", action="store_true",
                    help="profile the files and propose policy entries in the team's own words, then stop")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        result = prep(a) if a.prep else run(a)
    except (InputError, rl.PrepError) as e:
        print(json.dumps({"error": str(e)}))
        return 1
    print(json.dumps(result, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
