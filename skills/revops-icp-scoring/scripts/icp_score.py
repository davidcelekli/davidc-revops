#!/usr/bin/env python3
"""Derive an ICP from customer outcomes and rank prospects by fit, with reasons.

Standard library only (openpyxl is used for .xlsx files if installed). No network. Reads files,
writes a report folder; never touches a CRM.

    python3 icp_score.py --customers customers.csv --prospects prospects.csv \
        [--lost lost_deals.csv] [--reason-map ../references/reason-map.csv] \
        [--config config.json] --out icp-report/

Writes to --out:
  report.md              data check, ICP one-pager, validation, enrichment plan, recommendation candidates
  scored_prospects.csv   one row per prospect: score, tier, reasons, look-alikes, routing, gaps
  icp_model.json         selected attributes, weights, thresholds, backtest numbers

Method (see ../references/method.md): customers are labelled by outcome (NRR, else ARR, else
retention), lost and churned records are weighted by the group their reason maps to, every
candidate attribute is scored by weight of evidence (WoE) and information value (IV), the strongest
3-5 attributes form a transparent points score from 0 to 100 (50 = no evidence either way), and a
5-fold backtest, with attributes chosen inside each fold and compared against shuffled outcomes,
checks that retention rises and fit failures fall with each tier.
Exit codes: 0 ok, 1 bad input (a JSON error on stdout).
"""

import argparse
import csv
import datetime
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its sibling, also under python -I
import date_order as dates_rule  # noqa: E402
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

ALIASES = {
    "account_id": ["account_id", "id", "opportunity_id", "prospect_id", "record_id"],
    "company": ["company", "company_name", "account_name", "account", "name"],
    "domain": ["domain", "website", "company_domain", "url"],
    "industry": ["industry", "vertical"],
    "sub_industry": ["sub_industry", "subindustry", "sub_vertical"],
    "naics": ["naics", "naics_code"],
    "employees": ["employees", "headcount", "employee_count", "company_size", "num_employees"],
    "country": ["country", "billing_country", "hq_country"],
    "state": ["state", "region", "province", "billing_state"],
    "funding_stage": ["funding_stage", "funding", "last_funding_round"],
    "company_type": ["company_type", "digital_maturity", "company_class"],
    "use_case": ["use_case", "usecase", "primary_use_case"],
    "tech_stack": ["tech_stack", "technologies", "technographics", "tech"],
    "gtm_share_pct": ["gtm_share_pct", "gtm_share", "sales_headcount_pct"],
    "arr": ["arr", "acv", "annual_contract_value"],
    "nrr_pct": ["nrr_pct", "nrr", "net_revenue_retention", "ndr"],
    "lifetime_revenue": ["lifetime_revenue", "total_revenue", "ltv", "lifetime_value", "total_billed"],
    "status": ["status", "customer_status"],
    "churn_reason": ["churn_reason", "cancellation_reason"],
    "lost_reason": ["lost_reason", "closed_lost_reason", "loss_reason", "reason_lost"],
    "competitor": ["competitor", "lost_to", "competitor_name"],
    "amount": ["amount", "opportunity_amount", "deal_size"],
    "engagement": ["engagement", "engagement_level", "engagement_score"],
    # third-party intent is its own field: it breaks ties, it never sends an account to a person alone
    "intent": ["intent", "intent_level", "intent_score", "third_party_intent"],
    "owner": ["owner", "owner_name"],
    "owner_role": ["owner_role"],
    "open_opportunity": ["open_opportunity", "open_opp", "open_opportunity_id", "has_open_opportunity"],
    "expansion_type": ["expansion_type", "expansion_lane"],
    "pqa": ["pqa", "product_qualified", "product_qualified_account", "pqa_score"],
    "won_date": ["won_date", "closed_won_date", "start_date", "customer_since", "close_date"],
    "created_date": ["created_date", "created_at", "account_created", "account_created_date", "date_created"],
    "sales_cycle_days": ["sales_cycle_days", "sales_cycle", "days_to_close"],
    "aliases": ["aliases", "domain_aliases", "other_domains", "alt_domains"],
    "relationship_stage": ["relationship_stage", "relationship"],
    "current_arr": ["current_arr"],
    "potential_arr": ["potential_arr", "arr_potential"],
    "currency": ["currency", "currency_code", "currencyisocode", "currency_iso_code"],
}
NUMERIC = {"employees": "count", "arr": "num", "nrr_pct": "num", "lifetime_revenue": "num", "gtm_share_pct": "num",
           "sales_cycle_days": "num", "amount": "num", "current_arr": "num", "potential_arr": "num"}

# Candidate attributes: name -> (source field, family). One attribute per family is used, except
# tech, where up to two tools may be used. Families stop near-duplicates being counted twice.
CANDIDATES = {
    "industry": ("industry", "industry"), "sub_industry": ("sub_industry", "industry"),
    "naics_3": ("naics", "industry"), "size_band": ("employees", "size"),
    "country": ("country", "geo"), "funding_stage": ("funding_stage", "funding"),
    "company_type": ("company_type", "company_type"), "use_case": ("use_case", "use_case"),
    "gtm_share_band": ("gtm_share_pct", "gtm"),
}
BASE_CANDIDATES = dict(CANDIDATES)
EXTRA_BANDS = {}   # extra attribute -> quartile cut points, when its values are numbers
FAMILY_LIMIT = {"tech": 2}
SIZE_BANDS = [(1, 49, "1-49"), (50, 199, "50-199"), (200, 999, "200-999"), (1000, 4999, "1,000-4,999"),
              (5000, 10**9, "5,000+")]
DEFAULTS = {
    "best_share": 0.4,                 # top share of active customers, by outcome, labelled "best"
    "weights": {"best": 1.0, "other_active": 0.3, "competitor_loss_positive": 0.3},
    "group_weights": {"not_fit": 1.0, "partial_fit": 0.5, "unknown": 0.2, "situational": 0.0},
    "tiers": {"tier1": 70, "tier2": 50},
    "iv_keep": 0.10, "iv_floor": 0.02, "min_attrs": 3, "max_attrs": 5, "min_coverage": 0.4,
    "min_wins": 30, "unknown_reason_flag": 0.30, "min_confidence": 0.5, "exclude": [],
    "drop_attributes": [],
    "backtest": {"min_tier_records": 20, "retention_margin": 0.10, "fit_failure_margin": 0.05,
                 "shuffles": 5, "capture_flag": 0.60},
    "tier_share_range": [0.15, 0.35], "cutoff_targets": {"tier1": 0.12, "tier12": 0.30},
    "worst_value_woe": -0.7, "cutoff_min_prospects": 20,
    "competitor_domains": [],
    "small_sample": 30, "win_chance_prior": 10, "lost_reason_min_share": 0.05,
    "currency": None,                  # ISO code of the amounts when the files don't state one (e.g. "EUR")
    "date_order": "auto",              # "dmy" or "mdy" when the files can't show whether 03/04 is day or month first
    "as_of": None,                     # today, for "accounts created last quarter" (None: the latest created date)
    "extra_attributes": [],            # your own columns to test as fit attributes, e.g. a domain measure
    "out_of_time": {"days": 90, "min_wins": 10, "margin": 0.15},   # stale-model check on the latest wins
    "retest_days": 90,                 # retest the model against new wins every quarter [operator]
    "company_stage": None,             # "early": a failed or untestable backtest gives a beachhead hypothesis
    "pqa_threshold": 50,               # a 0-100 PQA score at or above this is a product-qualified account
}
EXISTING = "Existing customer: expansion"
WORKABLE = ("Tier 1", "Tier 2", "Tier 3", "Enrich first")
# A cell a spreadsheet would run as a formula; plain numbers such as "-12%" or "+15%" are left alone.
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
NUMBER_TEXT = re.compile(r"[+-]?(\d[\d,]*(\.\d*)?|\.\d+)([eE][+-]?\d+)?%?")
ALPHA = 0.5
SITUATIONAL_WORDS = re.compile(r"competitor|went with")
# Free-mail providers: the first label of the domain, followed by a short country or generic ending
FREE_MAIL_NAMES = {"gmail", "googlemail", "yahoo", "ymail", "hotmail", "outlook", "live", "msn", "icloud", "aol",
                   "proton", "protonmail", "gmx", "yandex", "qq", "163"}
FREE_MAIL_EXACT = {"mail.ru", "pm.me"}


class InputError(Exception):
    pass


# ---------- input ----------

def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


# The user's own names (config "columns" and "names"); empty unless the config sets them.
LABELS = {}
TIER_NAMES = ("Tier 1", "Tier 2", "Tier 3", "Enrich first", "Check record", "Excluded", EXISTING)
NAMES = rl.Names({})


def set_labels(labels):
    global LABELS, NAMES
    LABELS = labels
    NAMES = rl.Names(labels.get("names"))   # "Tier 1-2" and "Tier 1 or 2" follow from Tier 1 and Tier 2


def normalise(r):
    """Map one raw row (any header spelling) to canonical field names."""
    r = {norm_header(k): ("" if v is None else str(v).strip()) for k, v in r.items()}
    rec = {}
    for h, canon in rl.column_map(LABELS).items():   # the user's own column names first
        if r.get(h, "") != "":
            rec[canon] = r[h]
    for canon, names in ALIASES.items():
        if canon in rec:
            continue
        for n in names:
            if n in r and r[n] != "":
                rec[canon] = r[n]
                break
    rec["_raw"] = r
    return rec


def read_table(path):
    """Return (records, canonical columns present in the header)."""
    if not os.path.isfile(path):
        raise InputError(f"{path}: file not found")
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
        data = [{head[i]: v for i, v in enumerate(r) if i < len(head)} for r in rows[1:]
                if any(v not in (None, "") for v in r)]
    else:
        with open(path, "rb") as fh:   # Python 3.13's csv reads NUL bytes without an error
            if b"\x00" in fh.read(4096):
                raise InputError(f"{path}: has NUL bytes, so it is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
        for enc in ("utf-8-sig", "cp1252"):   # Excel on Windows saves CSV as Windows-1252
            try:
                with open(path, newline="", encoding=enc) as fh:
                    reader = csv.DictReader(fh)
                    head = [norm_header(h) for h in (reader.fieldnames or [])]
                    data = list(reader)
                break
            except UnicodeDecodeError:
                continue
            except csv.Error as e:
                raise InputError(f"{path}: not a readable CSV ({e}); a file with NUL bytes is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
        else:
            raise InputError(f"{path}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    cols = {c for c, names in ALIASES.items() if any(n in head for n in names)}
    cols |= {c for h, c in rl.column_map(LABELS).items() if h in head}
    return [normalise(r) for r in data], cols


def norm_domain(v):
    """'https://www.X.com/about' -> 'x.com'. Also takes an email address or a host with a port."""
    s = str(v or "").strip().lower()
    if "@" in s:
        s = s.rsplit("@", 1)[1]
    s = re.sub(r"^[a-z][a-z0-9+.\-]*://", "", s)
    s = re.split(r"[/?#]", s, maxsplit=1)[0].split(":")[0].strip(".")
    return s[4:] if s.startswith("www.") else s


def is_free_mail(domain):
    d = norm_domain(domain)
    first, _, rest = d.partition(".")
    return d in FREE_MAIL_EXACT or (first in FREE_MAIL_NAMES and bool(re.fullmatch(r"[a-z]{2,3}(\.[a-z]{2})?", rest)))


def is_competitor(domain, competitors):
    d = norm_domain(domain)
    return bool(d) and any(d == c or d.endswith("." + c) for c in (norm_domain(x) for x in competitors or []) if c)


def csv_safe(v):
    """A text cell starting = + - @ tab or CR gets a leading ' so a spreadsheet shows it instead of running it.
    Numbers, and text that is only a number ("-12%"), are left as they are."""
    if isinstance(v, str) and v.startswith(FORMULA_START) and v != "-" and not NUMBER_TEXT.fullmatch(v):
        return "'" + v
    return v


def write_rows(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: csv_safe(v) for k, v in r.items()} for r in rows)


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes in n, or None when n is 0."""
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def ci(k, n):
    w = wilson(k, n)
    return None if w is None else [round(w[0], 3), round(w[1], 3)]


def customer_index(customers, has_status=True):
    """Domain -> (customer, how it matched) for current customers, from the domain and aliases columns.
    Free-mail domains are left out: they would match every prospect on the same provider."""
    idx = {}
    for c in customers:
        if has_status and has_left(c.get("status")):
            continue
        doms = [(c.get("domain"), "domain")]
        doms += [(a, "alias " + norm_domain(a)) for a in re.split(r"[;,|\s]+", c.get("aliases") or "") if a]
        for d, how in doms:
            d = norm_domain(d)
            if d and "." in d and not is_free_mail(d):
                idx.setdefault(d, (c, how))
    return idx


def match_customer(domain, idx):
    """The customer a prospect's domain (or a parent domain of it) belongs to, or None."""
    d = norm_domain(domain)
    if not d or is_free_mail(d):
        return None
    parts = d.split(".")
    for i in range(len(parts) - 1):
        hit = idx.get(".".join(parts[i:]))
        if hit:
            return hit
    return None


# A$, C$, US$ ...: the prefixed dollar signs the renewals skill reads; other letters before $ stay and fail to read
PREFIXED_DOLLAR = re.compile(r"(?i)(?<![A-Za-z])(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$")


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


def num(v):
    if isinstance(v, str):
        v = PREFIXED_DOLLAR.sub("$", v)   # 'A$1,200' and 'CA$900' read like '$1,200' and '$900'
    return plain_number(v)


# ---------- currency (the pack convention, as pipeline-forecast's resolve_currency) ----------

# The run's currency, set once per run from --currency, the config, a currency column or the amounts' signs.
CURRENCY = {"code": None, "mixed": False}
SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£"}
# a sign in front of an amount that names one currency; a bare $ names no country, so it states no currency
SIGN_CURRENCY = {"€": "EUR", "£": "GBP", "¥": "JPY", "₩": "KRW", "US$": "USD", "AU$": "AUD", "A$": "AUD", "CA$": "CAD",
                 "C$": "CAD", "NZ$": "NZD", "HK$": "HKD", "SG$": "SGD", "S$": "SGD", "MX$": "MXN", "R$": "BRL"}
ISO_CODE = re.compile(r"[A-Z]{3}")
MONEY_FIELDS = ("arr", "amount", "lifetime_revenue", "current_arr", "potential_arr")


def cell_currency(v):
    """The currency an amount cell names by its sign or code ('€1,200', 'MX$900', '1200 EUR'), or None."""
    s = str(v or "").strip().strip("()").strip()
    if num(s) is None:
        return None
    mm = re.match(r"(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$|[€£¥₩]", s, re.I)
    if mm:
        return SIGN_CURRENCY.get(mm.group(0).upper())
    mm = re.match(r"([A-Za-z]{3})\s*[\d.]", s) or re.search(r"[\d.]\s*([A-Za-z]{3})$", s)
    return mm.group(1).upper() if mm else None


def norm_currency(v):
    v = str(v or "").strip().upper()
    return v if ISO_CODE.fullmatch(v) else None


# where the currency came from, in the reader's words (the summary keeps the short source)
CURRENCY_SOURCE_TEXT = {"--currency": "currency given for this run", "config": "currency in the run's settings"}


def resolve_currency(rows, flag=None, source="--currency"):
    """The run's currency: the stated one (--currency, else the config) first, else the one currency the
    currency column or the amounts' signs state. Two or more stated currencies are 'mixed': amounts are shown
    as written with no sign. Returns {code, source, found, mixed, conflict}."""
    col = {norm_currency(r.get("currency")) for r in rows} - {None}
    signs = {cell_currency(r.get(f)) for r in rows for f in MONEY_FIELDS} - {None}
    found = sorted(col | signs)
    if flag:
        code = norm_currency(flag)
        return {"code": code, "source": source, "found": found, "mixed": False,
                "conflict": [c for c in found if c != code]}
    if len(found) == 1:
        return {"code": found[0], "source": "currency column" if col else "amount signs", "found": found,
                "mixed": False, "conflict": []}
    return {"code": None, "source": "not stated" if not found else "several stated", "found": found,
            "mixed": len(found) > 1, "conflict": []}


def money(x, cur=None):
    """Whole units in the run's currency: $, € or £ as a sign, another ISO code before the figure, no sign
    when the data mixes currencies; $ when no currency is stated (the report says so)."""
    cur = CURRENCY if cur is None else cur
    code = cur.get("code")
    if code is None:
        return f"{x:,.0f}" if cur.get("mixed") else f"${x:,.0f}"
    return f"{SYMBOL[code]}{x:,.0f}" if code in SYMBOL else f"{code} {x:,.0f}"


def currency_line(chk):
    """The Data used line that says which currency the amounts are in and where that came from."""
    if chk["mixed"]:
        return (f"- **Amounts in {len(chk['found'])} currencies** ({', '.join(chk['found'])}) are shown as written, "
                "with no sign, and not converted: medians and expected values mix them. Convert to one currency, "
                "or run once per currency, before comparing deal sizes.")
    if chk["conflict"]:
        return (f"- Amounts read as {chk['code']} ({CURRENCY_SOURCE_TEXT.get(chk['source'], chk['source'])}), but the files also state "
                f"{', '.join(chk['conflict'])}: check that every amount is in {chk['code']}.")
    if chk["code"]:
        return f"- Amounts are in {chk['code']} (from the {CURRENCY_SOURCE_TEXT.get(chk['source'], chk['source'])})."
    return ("- No currency stated (no currency column, currency sign or currency given for the run): amounts are "
            "shown with $.")


def parse_count(v):
    """Headcount: a number, a band like "51-200" (midpoint) or "1,000+" (lower bound)."""
    if v is None:
        return None
    s = str(v).strip().lower().replace(",", "").replace(" ", "")
    if not s:
        return None

    def n(x, k):
        return float(x) * (1000 if k else 1)

    mm = re.fullmatch(r"(\d+(?:\.\d+)?)(k?)\+", s)
    if mm:
        return n(*mm.groups())
    mm = re.fullmatch(r"(\d+(?:\.\d+)?)(k?)(?:-|–|to)(\d+(?:\.\d+)?)(k?)", s)
    if mm:
        a, ka, b, kb = mm.groups()
        return (n(a, ka) + n(b, kb)) / 2
    mm = re.fullmatch(r"(\d+(?:\.\d+)?)(k?)", s)
    return n(*mm.groups()) if mm else None


def parse_failures(records, label):
    """Count values that are present but can't be read as numbers, per column."""
    out = Counter()
    for r in records:
        for col, kind in NUMERIC.items():
            v = r.get(col)
            if v in (None, ""):
                continue
            if (parse_count(v) if kind == "count" else num(v)) is None:
                out[f"{label}.{col}"] += 1
    return out


def load_reason_map(path):
    """[(pattern, group)] from a CSV with pattern and group columns (any case or spacing in the header)."""
    rules = []
    if path and os.path.exists(path):
        with open(path, "rb") as fh:   # Python 3.13's csv reads NUL bytes without an error
            if b"\x00" in fh.read(4096):
                raise InputError(f"{path}: has NUL bytes, so it is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
        for enc in ("utf-8-sig", "cp1252"):
            try:
                with open(path, newline="", encoding=enc) as fh:
                    reader = csv.DictReader(fh)
                    rows = [{norm_header(k): (v or "") for k, v in r.items() if k} for r in reader]
                    head = {norm_header(h) for h in reader.fieldnames or [] if h}
                break
            except UnicodeDecodeError:
                continue
            except csv.Error as e:
                raise InputError(f"{path}: not a readable CSV ({e}); a file with NUL bytes is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
        else:
            raise InputError(f"{path}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
        if not {"pattern", "group"} <= head:
            raise InputError(f"{path}: a reason map needs a pattern and a group column; found {sorted(head)}")
        groups = sorted(DEFAULTS["group_weights"])
        for r in rows:
            if not r.get("pattern", "").strip():
                continue
            group = re.sub(r"[\s-]+", "_", r.get("group", "").strip().lower())
            if group not in groups:
                raise InputError(f"{path}: reason {r['pattern'].strip()!r} has group {r.get('group', '')!r}; a group "
                                 f"is one of {', '.join(groups)}")
            rules.append((r["pattern"].strip().lower(), group))
    return rules


def reason_group(reason, rules):
    """Map a free-text lost/churn reason to not_fit / partial_fit / situational / unknown."""
    t = (reason or "").strip().lower()
    if not t or t in ("other", "unknown", "n/a", "none", "-"):
        return "unknown", False
    for pat, grp in rules:
        if pat == t:
            return grp, True
    for pat, grp in sorted(rules, key=lambda r: -len(r[0])):  # longest pattern wins
        if pat and pat in t:
            return grp, True
    return "unknown", False


def load_config(path):
    cfg = json.loads(json.dumps(DEFAULTS))
    set_labels({})
    if not path:
        return cfg
    try:
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"{path}: can't read config ({e})")
    if not isinstance(user, dict):
        raise InputError(f"{path}: the config must be a JSON object")
    user, labels = rl.split(user)
    problem = rl.check(labels, ALIASES, TIER_NAMES)
    if problem:
        raise InputError(f"config: {problem}")
    set_labels(labels)
    unknown = sorted(k for k in user if k not in DEFAULTS)
    if unknown:
        raise InputError(f"unknown config keys: {', '.join(unknown)} (allowed: {', '.join(sorted(DEFAULTS))})")
    for k, v in user.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


# ---------- features ----------

def size_band(v):
    n = parse_count(v)
    if n is None:
        return None
    for lo, hi, label in SIZE_BANDS:
        if lo <= n <= hi:
            return label
    return None


def setup_extra_attributes(cfg, rows):
    """Add the config's `extra_attributes` (a domain measure such as clients managed, or a pre-sale spend
    line) as candidate attributes, each in its own family. Numbers are cut at the quartiles of the
    training rows; text is used as it is."""
    CANDIDATES.clear()
    CANDIDATES.update(BASE_CANDIDATES)
    EXTRA_BANDS.clear()
    for name in cfg.get("extra_attributes") or []:
        key = norm_header(str(name))
        if not key:
            continue
        attr = "extra:" + key
        CANDIDATES[attr] = (key, attr)
        vals = [r["_raw"].get(key, "") for r in rows if r["_raw"].get(key, "") != ""]
        nums = sorted(n for n in (num(v) for v in vals) if n is not None)
        if nums and len(nums) >= 0.8 * len(vals):
            cuts = sorted({nums[int(q * (len(nums) - 1))] for q in (0.25, 0.5, 0.75)})
            EXTRA_BANDS[attr] = cuts


def full_num(x):
    """A number written out in full, never in e-notation: 1234567 and 12.5, not 1.23457e+06."""
    s = f"{float(x):.10f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def extra_band(attr, v):
    n = num(v)
    if n is None:
        return None
    cuts = EXTRA_BANDS[attr]
    if n < cuts[0]:
        return f"under {full_num(cuts[0])}"
    for lo, hi in zip(cuts, cuts[1:]):
        if n < hi:
            return f"{full_num(lo)} to under {full_num(hi)}"
    return f"{full_num(cuts[-1])} or more"


def features(rec):
    f = {}
    for name, (src, _fam) in CANDIDATES.items():
        v = rec.get(src)
        if name.startswith("extra:"):
            v = rec.get("_raw", {}).get(src)
            if v not in (None, "") and name in EXTRA_BANDS:
                v = extra_band(name, v)
        if v in (None, ""):
            continue
        if name == "size_band":
            v = size_band(v)
        elif name == "gtm_share_band":
            n = num(v)
            v = None if n is None else ("under 10%" if n < 10 else "10-20%" if n <= 20 else "over 20%")
        elif name == "naics_3":
            digits = re.sub(r"\D", "", str(v))
            v = digits[:3] if len(digits) >= 3 else None
        if v:
            f[name] = str(v).strip()
    tech = rec.get("tech_stack")
    if tech:
        tools = {t.strip() for t in re.split(r"[;,|]", tech) if t.strip()}
        f["_tech"] = tools
    return f


def weighted(recs):
    """Records that carry any evidence. Zero-weight rows (situational losses) say nothing about fit."""
    return [r for r in recs if r["pos"] > 0 or r["neg"] > 0]


def tech_candidates(records):
    c = Counter()
    for r in weighted(records):
        c.update(r["f"].get("_tech", ()))
    return sorted(t for t, n in c.items() if n >= 5)


def value_of(f, attr):
    if attr.startswith("tech:"):
        if "_tech" not in f:
            return None
        return "yes" if attr[5:] in f["_tech"] else "no"
    return f.get(attr)


def family(attr):
    return "tech" if attr.startswith("tech:") else CANDIDATES[attr][1]


# ---------- labelling ----------

LEFT = re.compile(r"\b(churned|churn|cancell?ed|lost|inactive|in active|not active|deactivated|former|ex customer|terminated|expired|"
                  r"lapsed|offboarded|(non|not|never|did not|didn t|won t) ?renew(ed|al|ing)?|no longer a? ?(customer|client|active))\b")
STILL_HERE = re.compile(r"\b(risk|may|might|could|pending|reactivated|won back|winback|not (churned|lost|cancell?ed|expired))\b")


def has_left(status):
    """Does a customer status say the account left? Churned, cancelled, lost, inactive, former, terminated, expired and
    any form of not renewed do; "at risk of churn" and "pending cancellation" are still customers."""
    s = " ".join(re.sub(r"[^a-z]+", " ", str(status or "").lower()).split())
    return bool(LEFT.search(s)) and not STILL_HERE.search(s)


def label_training(customers, lost, rules, cfg, has_status=True):
    """Return training records with positive and negative weights, plus labelling notes."""
    w, gw = cfg["weights"], cfg["group_weights"]
    warnings = []
    if has_status:
        active = [c for c in customers if not has_left(c.get("status"))]
    else:
        active = list(customers)
        warnings.append("Customer file has no status column, so every customer is treated as active. "
                        "Churn reasons are not used and retention can't be tested.")
    active_ids = {id(c) for c in active}
    churned = [c for c in customers if id(c) not in active_ids]
    n_act = max(1, len(active))
    has = {f: sum(1 for c in active if num(c.get(f)) is not None) for f in ("nrr_pct", "arr", "lifetime_revenue")}
    if has["nrr_pct"] >= 0.6 * n_act:
        outcome = "nrr_pct"
    elif has["arr"] >= 0.6 * n_act:
        outcome = "arr"
    elif has["lifetime_revenue"] >= 0.6 * n_act:
        outcome = "lifetime_revenue"   # project, services and one-off sales: lifetime revenue stands in for ARR
    elif has_status and churned:
        outcome = "retention"
    else:
        raise InputError("no outcome field: the customer file needs NRR %, ARR, lifetime revenue, or a status "
                         "column that marks churned customers, so best customers can be told from the rest")

    def key(c):
        o, a, s = num(c.get(outcome)), num(c.get("arr")), num(c.get("sales_cycle_days"))
        return (o is not None, o or 0.0, a or 0.0, -(s if s is not None else 1e9), c.get("company") or "",
                c.get("account_id") or "")

    if outcome == "retention":
        best_ids = active_ids
    else:
        ranked = sorted(active, key=key, reverse=True)
        best_ids = {id(c) for c in ranked[:max(1, round(len(ranked) * cfg["best_share"]))]}
    recs, unmapped, groups = [], Counter(), Counter()
    for c in active:
        is_best = id(c) in best_ids
        recs.append({"rec": c, "f": features(c), "pos": w["best"] if is_best else 0.0,
                     "neg": 0.0 if is_best else w["other_active"], "kind": "best" if is_best else "active",
                     "won": 1, "retained": 1})
    for c in churned:
        g, mapped = reason_group(c.get("churn_reason"), rules)
        groups[("churn", g)] += 1
        if c.get("churn_reason") and not mapped:
            unmapped[c["churn_reason"]] += 1
        recs.append({"rec": c, "f": features(c), "pos": 0.0, "neg": gw[g], "kind": "churned:" + g,
                     "reason": c.get("churn_reason", ""), "won": 1, "retained": 0})
    for l in lost:
        reason = l.get("lost_reason") or ""
        competitor = bool(l.get("competitor")) or bool(SITUATIONAL_WORDS.search(reason.lower()))
        g, mapped = reason_group(reason, rules)
        if competitor:
            g, mapped = "situational", True
        groups[("lost", g)] += 1
        if reason and not mapped:
            unmapped[reason] += 1
        recs.append({"rec": l, "f": features(l), "pos": w["competitor_loss_positive"] if competitor else 0.0,
                     "neg": gw[g], "kind": "lost:" + g, "reason": reason, "won": 0, "retained": None})
    notes = {"outcome_field": outcome, "arr_known": has["arr"], "active": len(active), "churned": len(churned), "lost": len(lost),
             "best": len(best_ids), "reason_groups": {f"{k[0]}:{k[1]}": v for k, v in sorted(groups.items())},
             "unmapped_reasons": dict(unmapped.most_common(20)), "warnings": warnings}
    return recs, notes


# ---------- weight of evidence ----------

def woe_table(recs, attr):
    pos, neg, P, N = Counter(), Counter(), 0.0, 0.0
    present = 0
    for r in weighted(recs):
        v = value_of(r["f"], attr)
        if v is None:
            continue
        present += 1
        pos[v] += r["pos"]
        neg[v] += r["neg"]
        P += r["pos"]
        N += r["neg"]
    vals = sorted(v for v in set(pos) | set(neg) if pos[v] + neg[v] > 0)
    if P == 0 or N == 0 or len(vals) < 2:
        return {}, 0.0, present
    k = len(vals)
    table, iv = {}, 0.0
    for v in vals:
        p = (pos[v] + ALPHA) / (P + ALPHA * k)
        n = (neg[v] + ALPHA) / (N + ALPHA * k)
        wv = math.log(p / n)
        table[v] = {"woe": round(wv, 4), "pos_share": round(p, 4), "neg_share": round(n, 4)}
        iv += (p - n) * wv
    return table, iv, present


def dropped(attr, cfg):
    drop = {str(d).strip().lower() for d in cfg.get("drop_attributes") or []}
    return attr.lower() in drop or attr_label(attr).lower() in drop or CANDIDATES.get(attr, ("",))[0] in drop


def select_attributes(recs, cfg):
    """Return (chosen, all scored, floor_lowered)."""
    cands = [a for a in list(CANDIDATES) + ["tech:" + t for t in tech_candidates(recs)] if not dropped(a, cfg)]
    n = max(1, len(weighted(recs)))
    scored = []
    for a in cands:
        table, iv, present = woe_table(recs, a)
        scored.append({"attr": a, "iv": round(iv, 4), "coverage": round(present / n, 3), "table": table})
    scored.sort(key=lambda s: (-s["iv"], s["attr"]))
    chosen, fam_count, lowered = [], Counter(), False
    for floor in (cfg["iv_keep"], cfg["iv_floor"]):
        for s in scored:
            if len(chosen) >= cfg["max_attrs"]:
                break
            if s in chosen or s["iv"] < floor or s["coverage"] < cfg["min_coverage"] or not s["table"]:
                continue
            fam = family(s["attr"])
            if fam_count[fam] >= FAMILY_LIMIT.get(fam, 1):
                continue
            chosen.append(s)
            fam_count[fam] += 1
            lowered = lowered or floor < cfg["iv_keep"]
        if len(chosen) >= cfg["min_attrs"]:
            break
    return chosen, scored, lowered


def score_features(f, model):
    """Points score: raw = sum of WoE; 0 maps to 50, the best possible raw to 100, the worst to 0."""
    raw, lo, hi, contribs, weight_present, weight_total = 0.0, 0.0, 0.0, [], 0.0, 0.0
    for s in model:
        woes = [t["woe"] for t in s["table"].values()]
        lo += min(0.0, min(woes))
        hi += max(0.0, max(woes))
        weight_total += s["iv"]
        v = value_of(f, s["attr"])
        if v is None:
            contribs.append((s["attr"], None, 0.0))
            continue
        weight_present += s["iv"]
        wv = s["table"].get(v, {"woe": 0.0})["woe"]
        raw += wv
        contribs.append((s["attr"], v, wv))
    if raw > 0 and hi > 0:
        score = 50.0 + 50.0 * raw / hi
    elif raw < 0 and lo < 0:
        score = 50.0 + 50.0 * raw / (-lo)
    else:
        score = 50.0
    conf = weight_present / weight_total if weight_total else 0.0
    return round(score, 1), contribs, round(conf, 2)


def tier_of(score, cfg, conf=None, cutoffs=None):
    if conf is not None and conf < cfg["min_confidence"]:
        return "Enrich first"
    t = cutoffs or cfg["tiers"]
    return "Tier 1" if score >= t["tier1"] else "Tier 2" if score >= t["tier2"] else "Tier 3"


def yn(v):
    return "not enough data" if v is None else ("yes" if v else "NO")


def attr_label(a):
    return {"size_band": "employees", "gtm_share_band": "GTM share of headcount", "naics_3": "NAICS (3-digit)",
            "sub_industry": "sub-industry", "funding_stage": "funding stage", "company_type": "company type",
            "use_case": "use case"}.get(a, ("uses " + a[5:]) if a.startswith("tech:") else
                                        a[6:].replace("_", " ") if a.startswith("extra:") else a)


def explain(contribs, n=3):
    out = []
    for a, v, wv in sorted((c for c in contribs if c[1] is not None and c[2] != 0), key=lambda c: -abs(c[2]))[:n]:
        ratio = math.exp(abs(wv))
        what = f"{attr_label(a)} = {v}" if not a.startswith("tech:") else f"{attr_label(a)}: {v}"
        side = "good-fit" if wv > 0 else "poor-fit"
        out.append(f"{what} ({ratio:.1f}x more common among {side} accounts)")
    return out


# ---------- backtest ----------

def cv_scores(recs, cfg, folds, seed):
    """Score each record with a model whose attributes were chosen and weighted without it."""
    rng = random.Random(seed)
    idx = list(range(len(recs)))
    rng.shuffle(idx)
    scores = {}
    for k in range(folds):
        test = set(idx[k::folds])
        train = [recs[i] for i in idx if i not in test]
        model, _, _ = select_attributes(train, cfg)
        for i in test:
            scores[i] = score_features(recs[i]["f"], model)[0]
    return scores


def median_or_none(values):
    v = sorted(values)
    if not v:
        return None
    mid = len(v) // 2
    x = v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2
    return round(x, 1) if x != int(x) else int(x)


def tier_rows(recs, scores, cfg):
    by_tier = defaultdict(lambda: {"n": 0, "won": 0, "cust": 0, "retained": 0, "best": 0, "sit": 0, "fitfail": 0,
                                   "cycle": [], "size": []})
    for i, s in scores.items():
        r, t = recs[i], tier_of(s, cfg)
        b = by_tier[t]
        src = r.get("rec")
        if src is not None and r["won"]:   # descriptive only, from real records (not the shuffled copies)
            cyc, size = num(src.get("sales_cycle_days")), num(src.get("arr"))
            size = size if size is not None else num(src.get("amount"))
            if cyc is not None:
                b["cycle"].append(cyc)
            if size is not None:
                b["size"].append(size)
        b["n"] += 1
        b["won"] += r["won"]
        if r["retained"] is not None:
            b["cust"] += 1
            b["retained"] += r["retained"]
        b["best"] += r["kind"] == "best"
        b["sit"] += r["kind"] == "lost:situational"
        b["fitfail"] += r["kind"].endswith(":not_fit")
    rows = []
    for t in ("Tier 1", "Tier 2", "Tier 3"):
        b = by_tier[t]
        fit_n = b["n"] - b["sit"]
        rows.append({"tier": t, "records": b["n"], "customers": b["cust"], "best": b["best"], "wins": b["won"],
                     "win_rate": round(b["won"] / b["n"], 3) if b["n"] else None,
                     "win_rate_fit_losses_only": round(b["won"] / fit_n, 3) if fit_n else None,
                     "retention": round(b["retained"] / b["cust"], 3) if b["cust"] else None,
                     "fit_failure_rate": round(b["fitfail"] / b["n"], 3) if b["n"] else None,
                     "median_cycle_days_won": median_or_none(b["cycle"]),
                     "median_won_deal_size": median_or_none(b["size"]),
                     "retained": b["retained"], "fit_failures": b["fitfail"],
                     "win_rate_ci": ci(b["won"], b["n"]), "retention_ci": ci(b["retained"], b["cust"]),
                     "fit_failure_ci": ci(b["fitfail"], b["n"])})
    return rows


def retention_overlap(tiers):
    """True when the 95% intervals of Tier 1 and Tier 3 retention overlap; None when either can't be computed."""
    a = wilson(tiers[0]["retained"], tiers[0]["customers"])
    b = wilson(tiers[-1]["retained"], tiers[-1]["customers"])
    if a is None or b is None:
        return None
    return a[0] <= b[1] and b[0] <= a[1]


NO_FIT_FAILURES = "no lost or churned account in the data is recorded as not a fit"


def not_passed_why(bt):
    if bt.get("verdict") == "inconclusive" and bt.get("retention_rises_with_tier"):
        return ("the backtest is inconclusive: retention passes its part, but whether fit failures fall "
                + ("can't be tested, because " + NO_FIT_FAILURES if bt.get("fit_failures_recorded") == 0 else
                   "can't be tested on this little data"))
    if bt.get("verdict") == "inconclusive":
        return ("the backtest is inconclusive: retention rises from Tier 3 to Tier 1 and beats shuffled outcomes, "
                "but by less than the required margin, and the sample is too small to tell whether it would meet it")
    if "retention_rises_with_tier" in bt and bt["retention_rises_with_tier"] is None:
        return "there is too little data to test whether retention rises with tier, so nothing yet shows that the tiers work"
    return ("the backtest did not show retention rising and fit failures falling from Tier 3 to Tier 1 by the "
            "required margin, or the model did no better than shuffled outcomes")


def backtest_verdict(bt, margin=None):
    """passed / inconclusive / NOT passed. Both parts are required: retention and fit failures. Inconclusive when
    retention passes and the fit-failure part can't be tested, or when retention is the one check that failed, it
    points the right way and beats shuffled outcomes, but falls short of the margin by less than the data can
    resolve: the Tier 1 and Tier 3 intervals overlap and still allow a gap of the full margin (Tier 1's upper
    bound minus Tier 3's lower bound). `passed` itself is never changed."""
    if bt["passed"]:
        return "passed"
    if bt["retention_rises_with_tier"] is True and bt["fit_failures_fall_with_tier"] is None:
        return "inconclusive"
    margin = DEFAULTS["backtest"]["retention_margin"] if margin is None else margin
    t1, t3 = bt["tiers"][0], bt["tiers"][-1]
    a, b = wilson(t1["retained"], t1["customers"]), wilson(t3["retained"], t3["customers"])
    if (bt["retention_rises_with_tier"] is False and (bt["retention_gap"] or 0) > 0 and bt["beats_shuffled"]
            and bt["fit_failures_fall_with_tier"] is not False and retention_overlap(bt["tiers"])
            and a[1] - b[0] >= margin):
        return "inconclusive"
    return "NOT passed"


def top_minus_bottom(rows, key, size, min_n=20):
    """Tier 1 minus Tier 3 on `key`; None ("not enough data") when either has fewer than min_n records."""
    t1, t3 = rows[0], rows[-1]
    if t1[key] is None or t3[key] is None or t1[size] < min_n or t3[size] < min_n:
        return None
    return round(t1[key] - t3[key], 3)


def points(gap):
    """A Tier 1 minus Tier 3 gap in whole points; zero or less is no rise."""
    return round(gap * 100)


def win_rate_line(label, gap, margin):
    """The win-rate check as the numbers show it: a rise under the margin is still a rise, with its size."""
    if gap is None:
        return f"- {label}, Tier 1 minus Tier 3: not enough data."
    pts, need = points(gap), f"{margin * 100:.0f}-point margin [pack default]"
    if pts <= 0:
        return f"- {label}, Tier 1 minus Tier 3: {pts:+d} points: it does not rise from Tier 3 to Tier 1."
    return (f"- {label}, Tier 1 minus Tier 3: {pts:+d} points, "
            + (f"a rise under the {need}." if gap < margin else f"at least the {need}."))


def raw_win_sentence(gap, margin):
    s = ("- Raw win rate is shown for completeness. Deals lost to a competitor or on timing are often good fits, "
         "so raw win rate is a weak test of fit.")
    if gap is None:
        return s
    pts = points(gap)
    if pts <= 0:
        return s + (" Here it does not rise from Tier 3 to Tier 1, which is expected when many good-fit deals are "
                    "lost to competitors.")
    return s + f" Here it rises {pts} points from Tier 3 to Tier 1" + (
        f", under the {margin * 100:.0f}-point margin." if gap < margin else ".")


def tier1_caveat(bt, floor_lowered, cfg):
    """Why Tier 1 is only a test, naming the actual cause: the backtest verdict, else a lowered IV floor."""
    if bt.get("verdict") == "inconclusive":
        return " (the backtest is inconclusive, so treat this as a test)"
    if not bt["passed"]:
        return " (the backtest did not validate the tiers, so treat this as a test)"
    if floor_lowered:
        return (f" (the backtest passed, but fewer than {cfg['min_attrs']} attributes reached IV {cfg['iv_keep']:g} "
                "[convention], so the score rests on weak attributes: treat this as a test)")
    return ""


GROUP_WORDS = {"not_fit": "not a fit", "partial_fit": "a partial fit", "unknown": "with no usable reason",
               "situational": "for a situational reason"}


def poor_fit_mix(notes, cfg):
    """Which accounts the values are compared against: lost and churned ones by reason, and the active customers
    who aren't among the best, each with the weight it carries."""
    n = Counter()
    for k, v in notes["reason_groups"].items():
        n[k.split(":")[-1]] += v
    parts = [f"{n[g]} {GROUP_WORDS.get(g, g)} (weight {w:g})" for g, w in cfg["group_weights"].items() if w > 0 and n[g]]
    rest, w = notes.get("active", 0) - notes.get("best", 0), cfg["weights"]["other_active"]
    if rest > 0 and w > 0:
        parts.append(f"{rest} active but not among the best (weight {w:g})")
    return "counted as poorer: " + ", ".join(parts) if parts else "counted as poorer: lost and churned accounts"


def canonical_order(recs):
    """The records in an order that depends on their content, not on the order of rows in the file.

    Fold assignment and the shuffled-outcome copies are seeded, but a seeded shuffle of a list still
    depends on where each record starts. Without this, sorting the same customers file differently put
    different customers in each fold and changed the backtest's retention gap and verdict."""
    def key(r):
        return (json.dumps(r.get("rec"), sort_keys=True, default=str), r["kind"], r["won"], r["retained"],
                r["pos"], r["neg"])
    return sorted(recs, key=key)


def backtest(recs, cfg, folds=5, seed=11):
    recs = canonical_order(recs)
    bc = cfg["backtest"]
    mn = bc["min_tier_records"]
    rows = tier_rows(recs, cv_scores(recs, cfg, folds, seed), cfg)
    has_churn = any(r["retained"] == 0 for r in recs)
    ret_gap = top_minus_bottom(rows, "retention", "customers", mn) if has_churn else None
    ff = top_minus_bottom(rows, "fit_failure_rate", "records", mn)
    ff_drop = None if ff is None else round(-ff, 3) + 0.0   # + 0.0: never -0
    has_lost = any(r["won"] == 0 for r in recs)
    n_fit_fail = sum(1 for r in recs if r["kind"].endswith(":not_fit"))
    shuffled = []
    labels = [(r["pos"], r["neg"], r["kind"], r["won"], r["retained"]) for r in recs]
    for s in range(bc["shuffles"]):
        lab = labels[:]
        random.Random(1000 + s).shuffle(lab)
        fake = [{"f": r["f"], "pos": a, "neg": b, "kind": k, "won": w, "retained": t}
                for r, (a, b, k, w, t) in zip(recs, lab)]
        shuffled.append(top_minus_bottom(tier_rows(fake, cv_scores(fake, cfg, folds, seed), cfg),
                                         "retention", "customers", mn))
    valid = [g for g in shuffled if g is not None]
    max_shuffled = max(valid) if valid else None
    beats = None if ret_gap is None else (ret_gap > (max_shuffled if max_shuffled is not None else 0.0))
    retention_ok = None if ret_gap is None else (ret_gap >= bc["retention_margin"] and beats)
    ff_ok = None if ff_drop is None or not n_fit_fail else ff_drop >= bc["fit_failure_margin"]
    fit_win = top_minus_bottom(rows, "win_rate_fit_losses_only", "records", mn) if has_lost else None
    raw_win = top_minus_bottom(rows, "win_rate", "records", mn) if has_lost else None
    total_best = sum(1 for r in recs if r["kind"] == "best")
    total_wins = sum(r["won"] for r in recs)
    won_src = [r["rec"] for r in recs if r["won"] and r.get("rec") is not None]
    assessed = {"sales_cycle_days": any(num(x.get("sales_cycle_days")) is not None for x in won_src),
                "won_deal_size": any(num(x.get("arr")) is not None or num(x.get("amount")) is not None for x in won_src)}
    out = {"tiers": rows, "folds": folds, "descriptives_assessed": assessed,
            "best_captured_tier12": round((rows[0]["best"] + rows[1]["best"]) / total_best, 3) if total_best else None,
            "wins_captured_tier12": round((rows[0]["wins"] + rows[1]["wins"]) / total_wins, 3) if total_wins else None,
            "retention_gap": ret_gap, "fit_failure_drop": ff_drop,
            "shuffled_retention_gaps": shuffled, "max_shuffled_retention_gap": max_shuffled,
            "beats_shuffled": beats,
            "retention_rises_with_tier": retention_ok,
            "fit_failures_fall_with_tier": ff_ok, "fit_failures_recorded": n_fit_fail,
            "fit_win_rate_rises_with_tier": None if fit_win is None else fit_win >= bc["retention_margin"],
            "raw_win_rate_rises_with_tier": None if raw_win is None else raw_win >= bc["retention_margin"],
            "fit_win_rate_gap": fit_win, "raw_win_rate_gap": raw_win,   # Tier 1 minus Tier 3; the flags test the margin
            # both parts are required; one that can't be tested is not a pass, whichever it is
            "passed": retention_ok is True and ff_ok is True}
    out["verdict"] = backtest_verdict(out, bc["retention_margin"])
    out["retention_intervals_overlap"] = retention_overlap(rows)
    return out


DAY_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y",
               "%d-%b-%y")
CLOCK = re.compile(r"[T ,]+\d{1,2}:\d{2}.*$")


def parse_day(v, order="mdy"):
    """A date without its time of day, in the file's day/month order ("dmy" or "mdy")."""
    s = CLOCK.sub("", str(v or "").strip())
    if dates_rule.NUMERIC.match(s):
        return dates_rule.reading(s, order)
    for fmt in DAY_FORMATS:
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def settle_days(rows, name="file", stated="auto", cols=("won_date", "created_date"), others=None):
    """Rewrite one file's dates as ISO, with one day/month order for the file (the rule is in date_order.py). Returns what
    was read: {"check", "columns": {column: {"filled", "unreadable", "examples"}}}. A date that can't be read stays as
    written and counts as unreadable; so does one with two readings when nothing settles the file's order."""
    check = dates_rule.settle(rows, dates_rule.check(rows, cols, name, stated, others=others))
    out = {}
    for c in cols:
        bad, filled = [], 0
        for r in rows:
            if str(r.get(c) or "").strip().lower() in NOT_FILLED:
                continue
            filled += 1
            d = None if check["basis"] == "undecided" and check["withhold"] and dates_rule.two_ways(r[c]) else parse_day(r[c], check["order"])
            if d:
                r[c] = d.isoformat()
            else:
                bad.append(str(r[c]))
        if filled:
            out[c] = {"filled": filled, "unreadable": len(bad), "examples": bad[:3],
                      "withhold": len(bad) > dates_rule.WITHHOLD_SHARE * filled}
    return {"check": check, "columns": out}


def date_lines(dates):
    """The report's lines on the dates, the ones nobody could settle first."""
    L = [f"- **Dates:** {x['check']['note']}" for x in
         ({"check": c} for c in dates_rule.first([x["check"] for x in dates.values()]))]
    for name, x in dates.items():
        for c, n in x["columns"].items():
            if n["unreadable"]:
                L.append(f"- {name}: {n['unreadable']} of {n['filled']} values in {c.replace('_', ' ')} can't be read as a date "
                         f"(such as {cell_md(n['examples'][0])}).")
    return L


# ---------- are the ICP's fields in the data? ----------

NOT_FILLED = {"", "-", "--", "?", "n/a", "na", "none", "null", "unknown", "not available", "not set", "tbd", "#n/a"}


def icp_fields(files, cfg, dates=None):
    """Blank share of the fields an ICP rests on: size, industry and the domain measure (wiki failure mode "ICP not
    usable in data"), per file and together, and for the accounts created last quarter. `files` is
    [(name, rows, columns)] of accounts; a file without the column is not assessed for it."""
    fields = [("size", "employees"), ("industry", "industry")]
    extra = [norm_header(str(n)) for n in cfg.get("extra_attributes") or [] if norm_header(str(n))]
    fields += [(f"domain measure: {k}", k) for k in extra]
    fields += [("website domain", "domain")]
    as_of = parse_day(cfg.get("as_of")) if cfg.get("as_of") else None
    if cfg.get("as_of") and as_of is None:
        raise InputError("config: as_of must be a date as YYYY-MM-DD")
    made = [d for _n, rows, _c in files for d in (parse_day(r.get("created_date")) for r in rows) if d]
    today = as_of or (max(made) if made else None)

    def cell(r, col):
        return r["_raw"].get(col, "") if col in extra else r.get(col, "")

    def has(col, rows, cols):
        return any(col in r["_raw"] for r in rows) if col in extra else col in cols

    def block(parts):
        out = {}
        for label, col in fields:
            rows = [r for rs, whole, cols in parts if has(col, whole, cols) for r in rs]
            if not rows:
                out[label] = {"not_assessed": "no such column" if not any(has(col, w, c) for _r, w, c in parts)
                              else "no accounts"}
                continue
            vals = [str(cell(r, col) or "").strip() for r in rows]
            blank = sum(v.lower() in NOT_FILLED for v in vals)
            out[label] = {"accounts": len(rows), "blank": blank, "blank_share": round(blank / len(rows), 4)}
            if col == "employees":
                out[label]["unreadable"] = sum(v.lower() not in NOT_FILLED and parse_count(v) is None for v in vals)
        if not extra:
            out["domain measure"] = {"not_assessed": "none named: add the measure your ICP depends on (such as clients "
                                                     "managed) as an extra attribute"}
        return out
    res = {"all": block([(rows, rows, cols) for _n, rows, cols in files]),
           **{n: block([(rows, rows, cols)]) for n, rows, cols in files}}
    lost = [(n, x["columns"]["created_date"]) for n, x in (dates or {}).items() if x["columns"].get("created_date", {}).get("withhold")]
    if lost:
        res["created_last_quarter"] = {"not_assessed": "; ".join(
            f"{x['unreadable']} of {x['filled']} created dates in the {n} file can't be read" for n, x in lost)}
    elif not made:
        res["created_last_quarter"] = {"not_assessed": "no account created date in the files"}
    else:
        start = datetime.date(today.year, (today.month - 1) // 3 * 3 + 1, 1)       # this quarter's first day
        last = start - datetime.timedelta(days=1)
        first = datetime.date(last.year, last.month - 2, 1)
        recent = [([r for r in rows if first <= (parse_day(r.get("created_date")) or datetime.date.max) <= last], rows, cols)
                  for _n, rows, cols in files]
        res["created_last_quarter"] = {"from": first.isoformat(), "to": last.isoformat(), **block(recent)}
    return res


def icp_field_rows(res):
    rows = []
    for scope, b in res.items():
        for field, x in b.items():
            if isinstance(x, dict):
                rows.append({"scope": scope, "field": field, "accounts": x.get("accounts", ""), "blank": x.get("blank", ""),
                             "blank_share": x.get("blank_share", ""), "unreadable": x.get("unreadable", ""),
                             "not_assessed": x.get("not_assessed", "")})
    return rows


def icp_field_lines(res):
    L = ["", "## Are the ICP's fields in the data?", "",
         "Share of accounts (customers and prospects) with the field blank. A model can only use what is filled in.", "",
         "| Field | All accounts | Customers | Prospects | Created last quarter |", "|---|---|---|---|---|"]
    last = res["created_last_quarter"]

    def txt(b, f):
        x = b.get(f) or {}
        return f"{x['blank_share']:.0%} ({x['blank']} of {x['accounts']})" if "accounts" in x else "not assessed"
    for f in res["all"]:
        L.append(f"| {f} | {txt(res['all'], f)} | {txt(res['customers'], f)} | {txt(res['prospects'], f)} | {txt(last, f)} |")
    odd = res["all"]["size"].get("unreadable")
    if odd:
        L.append(f"\n{odd} more size values are filled in but can't be read as a headcount.")
    if "not_assessed" in last:
        L.append(f"\nAccounts created last quarter: not assessed ({last['not_assessed']}). That is the check that shows "
                 "whether new accounts come in complete.")
    else:
        L.append(f"\nCreated last quarter means {last['from']} to {last['to']}.")
    if "domain measure" in res["all"]:
        L.append(f"\nDomain measure: {res['all']['domain measure']['not_assessed']}.")
    return L


def out_of_time(recs, cfg, dates=None):
    """Stale-model check: fit the model on everything except the latest wins (and any dated losses in the same
    window), score those recent records, and compare the share of recent wins landing in Tier 1-2 with the
    share of earlier wins (cross-validated). The window is `out_of_time.days` before the latest date."""
    oc = cfg["out_of_time"]
    dated = [(r, parse_day(r["rec"].get("won_date"))) for r in recs if r.get("rec") is not None]
    days = [d for _r, d in dated if d is not None]
    res = {"days": oc["days"], "min_wins": oc["min_wins"], "margin": oc["margin"], "latest_date": None,
           "recent_wins": 0, "recent_wins_tier12": None, "earlier_wins_tier12": None, "recent_by_tier": {},
           "verdict": "not assessed", "why": ""}
    if not days:
        res["why"] = "no won date (won_date, start_date or close_date) in the customer file"
        return res
    lost = [(n, x["columns"]["won_date"]) for n, x in (dates or {}).items() if x["columns"].get("won_date", {}).get("withhold")]
    if lost:
        res["why"] = "; ".join(f"{x['unreadable']} of {x['filled']} won dates in the {n} file can't be read" for n, x in lost)
        return res
    latest = max(days)
    cutoff = latest - datetime.timedelta(days=oc["days"])
    res["latest_date"] = latest.isoformat()
    recent_ids = {id(r) for r, d in dated if d is not None and d > cutoff}
    recent = [r for r in recs if id(r) in recent_ids]
    older = sorted((r for r in recs if id(r) not in recent_ids),
                   key=lambda r: json.dumps(r.get("rec"), sort_keys=True, default=str))
    recent_wins = [r for r in recent if r["won"]]
    res["recent_wins"] = len(recent_wins)
    if len(recent_wins) < oc["min_wins"]:
        res["why"] = (f"{len(recent_wins)} wins in the last {oc['days']} days; at least {oc['min_wins']} are needed")
        return res
    model, _, _ = select_attributes(older, cfg)
    if not model:
        res["why"] = "no attribute separates good from poor fits in the earlier records"
        return res
    by_tier = defaultdict(lambda: {"records": 0, "wins": 0})
    for r in recent:
        t = tier_of(score_features(r["f"], model)[0], cfg)
        by_tier[t]["records"] += 1
        by_tier[t]["wins"] += r["won"]
    res["recent_by_tier"] = {t: by_tier[t] for t in ("Tier 1", "Tier 2", "Tier 3") if by_tier[t]["records"]}
    res["recent_wins_tier12"] = round((by_tier["Tier 1"]["wins"] + by_tier["Tier 2"]["wins"]) / len(recent_wins), 3)
    scores = cv_scores(older, cfg, 5, 11)
    early = [tier_of(sc, cfg) for i, sc in scores.items() if older[i]["won"]]
    if not early:
        res["why"] = "no earlier wins to compare with"
        return res
    res["earlier_wins_tier12"] = round(sum(t in ("Tier 1", "Tier 2") for t in early) / len(early), 3)
    drift = res["recent_wins_tier12"] < res["earlier_wins_tier12"] - oc["margin"]
    res["verdict"] = "drifting" if drift else "holds"
    return res


# ---------- lost reasons, expected value, rank comparison ----------

def lost_reason_differential(lost, min_share):
    """Per competitor, industry and employee band: each lost reason's share inside the segment minus its pooled
    share in every other lost deal. A reason needs 2+ deals and min_share of the segment's losses. Within a
    competitor, a reason that only says "competitor" or "went with" is left out: it is true by definition."""
    names, keyed = {}, []
    for l in lost:
        r = (l.get("lost_reason") or "").strip() or "(no reason)"
        names.setdefault(r.lower(), r)
        keyed.append(r.lower())
    total, all_counts = len(lost), Counter(keyed)
    rows = []
    for dim in ("competitor", "industry", "size_band"):
        segs = defaultdict(Counter)
        for l, r in zip(lost, keyed):
            v = size_band(l.get("employees")) if dim == "size_band" else (l.get(dim) or "").strip()
            if v:
                segs[v][r] += 1
        for seg, counts in sorted(segs.items()):
            n_in = sum(counts.values())
            n_out = total - n_in
            if not n_out:
                continue
            for r, k in sorted(counts.items()):
                if k < 2 or k / n_in < min_share or (dim == "competitor" and SITUATIONAL_WORDS.search(r)):
                    continue   # "lost to a competitor" is true of every deal with a competitor named
                k_out = all_counts[r] - k
                rows.append({"dimension": dim, "segment": seg, "reason": names[r],
                             "in_segment": f"{k} of {n_in}", "share_pct": round(100 * k / n_in, 1),
                             "elsewhere": f"{k_out} of {n_out}", "elsewhere_pct": round(100 * k_out / n_out, 1),
                             "difference_points": round(100 * (k / n_in - k_out / n_out), 1), "segment_lost": n_in})
    rows.sort(key=lambda x: (-x["difference_points"], x["dimension"], x["segment"], x["reason"]))
    return rows


def stage_win_chances(won, lost, prior):
    """Win chance per relationship stage from the user's own closed deals: (wins + prior x p) / (closed + prior),
    p = the overall win rate across stages, so a stage with few deals leans on the overall rate."""
    wins, closed = Counter(), Counter()
    for recs, w in ((won, 1), (lost, 0)):
        for r in recs:
            st = str(r.get("relationship_stage") or "").strip().lower()
            if st:
                closed[st] += 1
                wins[st] += w
    n = sum(closed.values())
    if not n:
        return {}, None
    p = sum(wins.values()) / n
    return {st: {"wins": wins[st], "closed": c, "win_chance": (wins[st] + prior * p) / (c + prior),
                 "raw_ci": ci(wins[st], c)} for st, c in sorted(closed.items())}, p


def avg_ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def spearman(xs, ys):
    """Spearman rank correlation (Pearson on average ranks, so ties are handled); None under 3 pairs."""
    if len(xs) < 3:
        return None
    a, b = avg_ranks(xs), avg_ranks(ys)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    return None if not va or not vb else cov / math.sqrt(va * vb)


def expected_value(p, tier, match, stages, p_all, bt, recs, has_lost):
    """headroom = potential - current (floor 0); win chance from the prospect's relationship stage, else its
    tier's win rate in the backtest, else the overall win rate. Existing customers get headroom only."""
    out = {"headroom": "", "win_chance": "", "win_chance_n": "", "expected_arr": "", "expected_rank": ""}
    pot = num(p.get("potential_arr"))
    if pot is None:
        return out
    cur = num(p.get("current_arr"))
    if cur is None and match:
        cur = num(match[0].get("arr"))
    head = max(0.0, pot - (cur or 0.0))
    out["headroom"] = round(head)
    if tier not in WORKABLE or not has_lost:
        return out
    st = stages.get(str(p.get("relationship_stage") or "").strip().lower())
    row = next((t for t in bt["tiers"] if t["tier"] == tier and t["records"]), None)
    if st:
        wc, n = st["win_chance"], st["closed"]
    elif row:
        wc, n = row["win_rate"], row["records"]
    else:
        wc, n = sum(r["won"] for r in recs) / len(recs), len(recs)
    out.update(win_chance=round(wc, 3), win_chance_n=n, expected_arr=round(head * wc))
    return out


RANK_COLS = ("rank", "rep_rank", "priority", "position")
REASON_COLS = ("reason", "reasons", "rep_reason", "why", "notes", "note", "comment", "comments")


def compare_ranking(out_rows, rep_recs):
    """Match the rep's list to the fit order by ID, then domain, then company name."""
    by_id = {r["prospect_id"]: i for i, r in enumerate(out_rows) if r["prospect_id"]}
    by_dom, by_name = {}, {}
    for i, r in enumerate(out_rows):
        d = norm_domain(r["domain"])
        if d and not is_free_mail(d):
            by_dom.setdefault(d, i)
        if r["company"]:
            by_name.setdefault(r["company"].strip().lower(), i)
    pairs, seen, unmatched = [], set(), 0
    for k, rec in enumerate(rep_recs):
        raw = rec["_raw"]
        d = norm_domain(rec.get("domain"))
        i = by_id.get(rec.get("account_id") or "")
        if i is None and d and not is_free_mail(d):
            i = by_dom.get(d)
        if i is None and rec.get("company"):
            i = by_name.get(rec["company"].strip().lower())
        if i is None or i in seen:
            unmatched += i is None
            continue
        seen.add(i)
        rank = next((num(raw[c]) for c in RANK_COLS if num(raw.get(c)) is not None), None)
        reason = next((raw[c] for c in REASON_COLS if raw.get(c)), "")
        pairs.append({"i": i, "rep": rank if rank is not None else k + 1, "file": k, "reason": reason})
    rho = spearman([p["i"] for p in pairs], [p["rep"] for p in pairs])
    ours = {p["i"]: n + 1 for n, p in enumerate(sorted(pairs, key=lambda p: p["i"]))}
    theirs = {p["i"]: n + 1 for n, p in enumerate(sorted(pairs, key=lambda p: (p["rep"], p["file"])))}
    rows = []
    for p in pairs:
        r = out_rows[p["i"]]
        rows.append({"prospect_id": r["prospect_id"], "company": r["company"], "fit_rank": ours[p["i"]],
                     "rep_rank": theirs[p["i"]], "rank_gap": theirs[p["i"]] - ours[p["i"]], "tier": r["tier"],
                     "fit_score": r["fit_score"], "fit_reasons": r["reasons"], "rep_reason": p["reason"]})
    rows.sort(key=lambda x: (-abs(x["rank_gap"]), x["fit_rank"]))
    return {"matched": len(pairs), "unmatched_rep_rows": unmatched,
            "spearman": None if rho is None else round(rho, 3)}, rows


# ---------- prospects ----------

ENGAGEMENT_WORDS = {"high": "high", "hot": "high", "active": "high", "yes": "high",
                    "medium": "medium", "warm": "medium", "med": "medium",
                    "low": "low", "cold": "low", "no": "low", "none": "low"}


def engagement_scale(values):
    """100 when every numeric value is at most 1 (a 0-1 score), else 1. Same rule as revops-territories."""
    nums = [n for n in (num(v) for v in values if str(v or "").strip().lower() not in ENGAGEMENT_WORDS)
            if n is not None]
    return 100.0 if nums and max(nums) <= 1 else 1.0


def engagement_level(v, scale=1.0):
    """The pack's shared engagement scale (also used by revops-territories): on 0-100, high from 67, medium
    from 34, low below 34; words high/hot/active/yes, medium/warm, low/cold/no. A pack convention: no
    published source sets these cut points."""
    if v in (None, ""):
        return None
    s = str(v).strip().lower()
    if s in ENGAGEMENT_WORDS:
        return ENGAGEMENT_WORDS[s]
    n = num(v)
    if n is None:
        return None
    n *= scale
    return "high" if n >= 67 else "medium" if n >= 34 else "low"


NO_WORDS = ("", "no", "n", "false", "0", "none", "-", "n/a", "na")


def is_yes(v):
    return str(v or "").strip().lower() not in NO_WORDS


def route_rule(tier, eng, excluded, reason="", intent=None, owner="", owner_role="", open_opp=False,
               expansion="", pqa=False):
    """(suggested route, rule that fired). Rules run in the routing spec's order and the first match wins:
    R01 open opportunity, R02/R03 existing customer, R04 owned account, R06 low fit (no person), then
    R07/R08 fit. Third-party intent is not read here: it only breaks ties in the work order."""
    owner = (owner or "").strip()
    if excluded and tier != EXISTING:
        return ("none: competitor" if reason.startswith("Competitor") else "none: excluded by your rule"), "excluded"
    if tier == "Check record":
        return "check the record: free-mail domain, find the company's own domain", "matching: free-mail domain"
    if open_opp:
        return ("opportunity owner: " + owner) if owner else "opportunity owner", "R01 open opportunity"
    if tier == EXISTING:
        lane = (expansion or "").strip().lower()
        if "same" in lane or "current" in lane or "upsell" in lane or "renewal" in lane:
            return "CSM: expansion of the current agreement", "R02 existing customer, same team"
        if "new" in lane or "cross" in lane:
            return "account executive: new team or product", "R03 existing customer, new team or product"
        return "account owner: expansion", "R02/R03 existing customer"
    if owner:
        role = (owner_role or "").strip()
        return f"account owner: {owner}" + (f" ({role})" if role else ""), "R04 owned account"
    if tier == "Enrich first":
        return "enrich before routing", "enrich first"
    if tier == "Tier 3":
        return ("self-serve or nurture" if eng == "high" or pqa else "self-serve or deprioritise"), "R06 low fit"
    if pqa:
        return "sales assist: product-qualified account", "R07 product-qualified account"
    table = {("Tier 1", "high"): "AE now", ("Tier 1", "medium"): "SDR follow-up", ("Tier 1", "low"): "SDR outbound",
             ("Tier 1", None): "SDR outbound",
             ("Tier 2", "high"): "SDR follow-up", ("Tier 2", "medium"): "nurture", ("Tier 2", "low"): "nurture",
             ("Tier 2", None): "nurture"}
    return table[(tier, eng)], ("R07 fit, engaged" if eng == "high" else "R08 fit, unowned")


def route(tier, eng, excluded, reason="", **kw):
    return route_rule(tier, eng, excluded, reason, **kw)[0]


def quadrant(tier, eng):
    if eng is None or tier not in ("Tier 1", "Tier 2", "Tier 3"):
        return ""
    fit = "high fit" if tier in ("Tier 1", "Tier 2") else "low fit"
    return f"{fit}, {eng} engagement"


def canonical_field(field):
    f = norm_header(field)
    return next((c for c, names in ALIASES.items() if f == c or f in names), f)


def excluded_by(rec, rules):
    for r in rules:
        field = canonical_field(r["field"])
        v = rec.get(field)
        if "in" in r and v is not None:
            if field == "domain":
                hit = norm_domain(v) in {norm_domain(x) for x in r["in"]}
            else:
                hit = str(v).strip().lower() in {str(x).strip().lower() for x in r["in"]}
            if hit:
                return f"{field} is {v}"
        n = parse_count(v) if field == "employees" else num(v)
        if "lt" in r and n is not None and n < r["lt"]:
            return f"{r['field']} under {r['lt']}"
        if "gt" in r and n is not None and n > r["gt"]:
            return f"{r['field']} over {r['gt']}"
    return ""


def prospect_tier(p, score, conf, cfg, customer=None):
    """(tier, excluded_because). Order: already a customer, competitor domain, your exclude rules, free-mail
    domain, then fit."""
    if customer:
        return EXISTING, ""
    if is_competitor(p.get("domain"), cfg.get("competitor_domains")):
        return "Excluded", "Competitor: excluded"
    excl = excluded_by(p, cfg["exclude"])
    if excl:
        return "Excluded", excl
    if is_free_mail(p.get("domain")):
        return "Check record", ""
    return tier_of(score, cfg, conf), ""


def similarity(f1, f2, model):
    s = 0.0
    for m in model:
        a, b = value_of(f1, m["attr"]), value_of(f2, m["attr"])
        if a is not None and a == b:
            s += m["iv"]
    return s


class TwinIndex:
    """Records grouped by their values for the chosen attributes. similarity() and the near-match count depend on
    nothing else, so each prospect is compared once per distinct combination (a few dozen) instead of once per record
    (thousands): scoring a long prospect list against a large customer base stays linear in the prospects. Ordering
    and ties are kept exactly as a stable sort of the records would give them."""

    def __init__(self, recs, model):
        self.attrs = [m["attr"] for m in model]
        self.ivs = [m["iv"] for m in model]
        self.groups = {}   # key -> [(position in recs, record)], in recs order
        self.fit_losses = {}   # key -> {reason: (records lost or churned for fit with it, first position)}
        for i, r in enumerate(recs):
            key = tuple(value_of(r["f"], a) for a in self.attrs)
            self.groups.setdefault(key, []).append((i, r))
            reasons = self.fit_losses.setdefault(key, {})
            if r["kind"].endswith(":not_fit"):
                reason = r.get("reason") or "unknown"
                count, first = reasons.get(reason, (0, i))
                reasons[reason] = (count + 1, first)

    def key(self, f):
        return tuple(value_of(f, a) for a in self.attrs)

    def sims(self, fkey):
        """{group key: similarity}, summed in model order exactly as similarity() does."""
        out = {}
        for k in self.groups:
            s = 0.0
            for a, b, iv in zip(fkey, k, self.ivs):
                if a is not None and a == b:
                    s += iv
            out[k] = s
        return out

    def top(self, sims, n):
        """The first n records of sorted(recs, key=-similarity): highest similarity first, ties in recs order."""
        picked = []
        for level in sorted(set(sims.values()), reverse=True):
            tied = sorted((x for k, v in sims.items() if v == level for x in self.groups[k]), key=lambda x: x[0])
            picked += tied[:n - len(picked)]
            if len(picked) >= n:
                break
        return [r for _i, r in picked]

    def near(self, fkey, need):
        """(records matching the prospect on at least `need` of its known attributes, how many of them were lost
        or churned for fit, and the most common reason among those, as Counter.most_common would name it)."""
        n, bad, reasons = 0, 0, {}
        for k, members in self.groups.items():
            if sum(1 for a, b in zip(fkey, k) if a is not None and a == b) < need:
                continue
            n += len(members)
            for reason, (count, first) in self.fit_losses[k].items():
                bad += count
                total, earliest = reasons.get(reason, (0, first))
                reasons[reason] = (total + count, min(earliest, first))
        common = min(reasons, key=lambda x: (-reasons[x][0], reasons[x][1])) if reasons else None
        return n, bad, common


def pct(values, q):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


ENRICH_SOURCES = {
    "industry": "company website, business registries, firmographic data providers",
    "sub_industry": "company website, firmographic data providers",
    "naics_3": "business registries, firmographic data providers",
    "size_band": "company pages, professional-network headcount, firmographic data providers",
    "country": "company website (HQ address), registries",
    "funding_stage": "public funding announcements, startup databases",
    "company_type": "the company's own website and job posts, marked as inferred",
    "use_case": "your CRM discovery notes, or the company's website, marked as inferred",
    "gtm_share_band": "job posts and professional-network headcount by department",
    "tech": "website source code, job posts, technographic data providers",
}
EXTRA_DATAPOINTS = [
    ("headcount growth (6-12 months)", "professional-network headcount history, job posts"),
    ("open GTM or finance roles", "public job posts"),
    ("product usage, trial signups, web visits", "your own product analytics and CRM"),
    ("intent topics", "intent-data providers"),
]
EXPECTED_COLUMNS = {
    "customers": ["company", "domain", "industry", "employees", "country", "status", "churn_reason", "arr", "nrr_pct"],
    "prospects": ["company", "domain", "industry", "employees", "country"],
    "lost": ["company", "industry", "employees", "lost_reason", "competitor"],
}


def suggest_cutoffs(scores, cfg):
    """Cutoffs that land Tier 1 near 12% and Tier 1-2 near 30% of tiered prospects."""
    sc = sorted(scores, reverse=True)
    if not sc:
        return None
    t = cfg["cutoff_targets"]
    c1 = sc[max(0, int(len(sc) * t["tier1"]) - 1)]
    c2 = sc[max(0, int(len(sc) * t["tier12"]) - 1)]
    return {"tier1": round(c1, 1), "tier2": round(min(c2, c1), 1)}


def data_check(name, recs, cols):
    ids = Counter(r.get("account_id") for r in recs if r.get("account_id"))
    doms = Counter(norm_domain(r.get("domain")) for r in recs if norm_domain(r.get("domain")))
    return {"file": name, "rows": len(recs), "columns_found": sorted(cols),
            "missing_expected": [c for c in EXPECTED_COLUMNS[name] if c not in cols],
            "duplicate_ids": sum(n - 1 for n in ids.values() if n > 1),
            "duplicate_domains": sum(n - 1 for n in doms.values() if n > 1),
            "free_mail_domains": sum(1 for r in recs if is_free_mail(r.get("domain")))}


def run(a):
    cfg = load_config(a.config)
    customers, ccols = read_table(a.customers)
    prospects, pcols = read_table(a.prospects)
    lost, lcols = read_table(a.lost) if a.lost else ([], set())
    if not customers or not prospects:
        raise InputError("customers and prospects files must have rows")
    if dates_rule.problem(cfg["date_order"]):
        raise InputError("config: " + dates_rule.problem(cfg["date_order"]))
    files = {"customers": customers, "prospects": prospects, "lost deals": lost}
    others = dates_rule.agreed(files)
    dates = {n: settle_days(rows, n, cfg["date_order"], others=others) for n, rows in files.items()}
    rules = load_reason_map(a.reason_map)
    stated, src = (a.currency, "--currency") if getattr(a, "currency", None) else (cfg.get("currency"), "config")
    if stated and not norm_currency(stated):
        raise InputError(f"{src}: '{stated}' is not a three-letter ISO code such as USD or EUR")
    cur_check = resolve_currency(customers + lost + prospects, stated, src)
    CURRENCY.update(code=cur_check["code"], mixed=cur_check["mixed"])
    has_status = "status" in ccols
    setup_extra_attributes(cfg, customers + lost)
    recs, notes = label_training(customers, lost, rules, cfg, has_status=has_status)
    fails = parse_failures(customers, "customers") + parse_failures(prospects, "prospects") + parse_failures(lost, "lost")
    checks = [data_check("customers", customers, ccols), data_check("prospects", prospects, pcols)]
    if a.lost:
        checks.append(data_check("lost", lost, lcols))
    chosen, all_scored, floor_lowered = select_attributes(recs, cfg)
    if not chosen:
        raise InputError("no attribute separates good from poor fits; add lost/churn data or fields")
    bt = backtest(recs, cfg)
    oot = out_of_time(recs, cfg, dates)
    has_lost = bool(lost)

    best = [r for r in recs if r["kind"] == "best"]
    active = [r for r in recs if r["kind"] in ("best", "active")]

    os.makedirs(a.out, exist_ok=True)
    filled = icp_fields([("customers", customers, ccols), ("prospects", prospects, pcols)], cfg, dates)
    blanks = icp_field_rows(filled)
    write_rows(os.path.join(a.out, "icp_field_blanks.csv"), blanks, list(blanks[0]))
    cust_idx = customer_index(customers, has_status)
    has_ev = "potential_arr" in pcols
    stages, p_all = stage_win_chances(customers, lost, cfg["win_chance_prior"]) if has_ev and lost else ({}, None)
    out_rows, missing_counts, n_workable, expansion = [], Counter(), 0, []
    eng_scale = engagement_scale([p.get("engagement") for p in prospects])
    int_scale = engagement_scale([p.get("intent") for p in prospects])
    pqa_scale = engagement_scale([p.get("pqa") for p in prospects])
    has_intent = "intent" in pcols
    intent_rank = {}
    best_idx, active_idx, near_idx = TwinIndex(best, chosen), TwinIndex(active, chosen), TwinIndex(weighted(recs), chosen)
    for p in prospects:
        f = features(p)
        fkey = best_idx.key(f)
        score, contribs, conf = score_features(f, chosen)
        match = match_customer(p.get("domain"), cust_idx)
        tier, excl = prospect_tier(p, score, conf, cfg, customer=match)
        eng = engagement_level(p.get("engagement"), eng_scale)
        intent = engagement_level(p.get("intent"), int_scale)
        pqa_level = engagement_level(p.get("pqa"), pqa_scale) if num(p.get("pqa")) is None else None
        pqa_n = num(p.get("pqa"))
        pqa = (pqa_n * pqa_scale >= cfg["pqa_threshold"]) if pqa_n is not None else pqa_level == "high"
        sugg, rule = route_rule(tier, eng, bool(excl), excl, intent=intent, owner=p.get("owner", ""),
                                owner_role=p.get("owner_role", ""), open_opp=is_yes(p.get("open_opportunity")),
                                expansion=p.get("expansion_type", ""), pqa=pqa)
        twins, band = [], ""
        active_sims = active_idx.sims(fkey)
        top_sim = max(active_sims.values(), default=0.0)
        if top_sim > 0:
            best_sims = best_idx.sims(fkey)
            twins = [r["rec"].get("company", "?") for r in best_idx.top(best_sims, 3)
                     if similarity(f, r["f"], chosen) > 0]
            arrs = [num(r["rec"].get("arr")) for r in active_idx.top(active_sims, 5) if num(r["rec"].get("arr"))]
            lo, hi = pct(arrs, 0.25), pct(arrs, 0.75)
            band = f"{lo:,.0f}-{hi:,.0f}" if lo is not None else ""
        present = [m for m in chosen if value_of(f, m["attr"]) is not None]
        need = max(3, math.ceil(0.6 * len(present)))
        n_near, n_bad, common = near_idx.near(fkey, need)
        flag = ""
        if len(present) >= 3 and n_bad >= 3 and n_bad / n_near >= 0.4:
            flag = f"similar to {n_bad} accounts lost or churned for fit reasons (most common: {common})"
        gaps = []
        workable = tier in WORKABLE   # excluded, check-record and existing customers are not worth enriching
        n_workable += workable
        for s, c in zip(chosen, contribs):
            if c[1] is None:
                missing_counts[s["attr"]] += workable
                gaps.append(attr_label(s["attr"]))
        out_rows.append({
            "prospect_id": p.get("account_id", ""), "company": p.get("company", ""), "domain": p.get("domain", ""),
            "fit_score": score, "tier": tier, "data_confidence": conf,
            "reasons": " | ".join(explain(contribs)), "excluded_because": excl, "fit_flag": flag,
            "look_alike_customers": "; ".join(twins), "value_band": band,
            "engagement": eng or "", "fit_x_engagement": quadrant(tier, eng),
            "suggested_routing": sugg,
            "missing_data": "; ".join(gaps), "routing_rule": rule,
        })
        if has_intent:
            out_rows[-1]["intent"] = intent or ""
        intent_rank[id(out_rows[-1])] = {"high": 2, "medium": 1}.get(intent, 0)
        if has_ev:
            out_rows[-1].update(expected_value(p, tier, match, stages, p_all, bt, recs, bool(lost)))
        if match:
            c, how = match
            expansion.append({"prospect_id": p.get("account_id", ""), "company": p.get("company", ""),
                              "domain": p.get("domain", ""), "matched_customer": c.get("company", ""),
                              "customer_id": c.get("account_id", ""), "matched_on": how,
                              "customer_status": c.get("status") or "active", "customer_arr": c.get("arr", ""),
                              "fit_score": score, "status": EXISTING})
            if has_ev:
                expansion[-1]["headroom"] = out_rows[-1]["headroom"]
    order = {"Tier 1": 0, "Tier 2": 1, "Tier 3": 2, "Enrich first": 3, "Check record": 4, EXISTING: 5, "Excluded": 6}
    # third-party intent breaks ties between equal fit scores; it never moves a prospect across tiers
    out_rows.sort(key=lambda r: (order[r["tier"]], -r["fit_score"], -intent_rank[id(r)], r["prospect_id"]))
    ev_order = []
    if has_ev:
        ev_order = sorted((r for r in out_rows if r["expected_arr"] != ""),
                          key=lambda r: (-r["expected_arr"], -r["fit_score"], r["prospect_id"]))
        for k, r in enumerate(ev_order, 1):
            r["expected_rank"] = k
    write_rows(os.path.join(a.out, "scored_prospects.csv"),
               [dict(r, tier=NAMES.cell(r["tier"])) for r in out_rows] if NAMES else out_rows, list(out_rows[0]))
    if expansion:
        write_rows(os.path.join(a.out, "expansion_list.csv"), [dict(r, status=NAMES.cell(r["status"])) for r in expansion],
                   list(expansion[0]))
    lost_diff = lost_reason_differential(lost, cfg["lost_reason_min_share"]) if lost else None
    if lost_diff is not None:
        write_rows(os.path.join(a.out, "lost_reasons.csv"), lost_diff,
                   ["dimension", "segment", "reason", "in_segment", "share_pct", "elsewhere", "elsewhere_pct",
                    "difference_points", "segment_lost"])
    comparison = None
    if a.compare_list:
        rep_recs, _ = read_table(a.compare_list)
        comparison, comp_rows = compare_ranking(out_rows, rep_recs)
        write_rows(os.path.join(a.out, "rank_comparison.csv"),
                   [dict(r, tier=NAMES.cell(r["tier"])) for r in comp_rows] if NAMES else comp_rows,
                   ["prospect_id", "company", "fit_rank", "rep_rank", "rank_gap", "tier", "fit_score", "fit_reasons",
                    "rep_reason"])
        comparison["biggest_disagreements"] = comp_rows[:10]
    tiers = Counter(r["tier"] for r in out_rows)

    # enrichment plan
    n_p = len(prospects)
    enrich = []
    for s in chosen:
        miss = missing_counts[s["attr"]] / n_workable if n_workable else 0.0
        enrich.append({"attribute": attr_label(s["attr"]), "prospect_coverage": round(1 - miss, 2),
                       "priority": round(s["iv"] * miss, 3),
                       "where_to_get_it": ENRICH_SOURCES.get("tech" if s["attr"].startswith("tech:") else s["attr"],
                                                             "your own records (a column you added)")})
    enrich.sort(key=lambda e: -e["priority"])
    raw_heads = set(prospects[0]["_raw"]) if prospects else set()
    not_in_data = [(attr_label(n), ENRICH_SOURCES.get(n, "your own records (a column you added)"))
                   for n, (src, _f) in CANDIDATES.items()
                   if (src not in raw_heads if n.startswith("extra:") else src not in pcols)]
    if "tech_stack" not in pcols:
        not_in_data.append(("tech stack", ENRICH_SOURCES["tech"]))

    wins = notes["active"] + notes["churned"]
    lost_total = notes["lost"] + notes["churned"]
    unknown_share = ((notes["reason_groups"].get("lost:unknown", 0) + notes["reason_groups"].get("churn:unknown", 0))
                     / lost_total) if lost_total else 0.0
    tiered = [r for r in out_rows if r["tier"] in ("Tier 1", "Tier 2", "Tier 3")]
    t12 = (tiers["Tier 1"] + tiers["Tier 2"]) / len(tiered) if tiered else 0.0
    lo_share, hi_share = cfg["tier_share_range"]
    cut = (suggest_cutoffs([r["fit_score"] for r in tiered], cfg)
           if len(tiered) >= cfg["cutoff_min_prospects"] and not lo_share <= t12 <= hi_share else None)
    weak = floor_lowered or not bt["passed"]

    recs_out = []
    top = [f"{attr_label(s['attr'])} = {max(s['table'], key=lambda v: s['table'][v]['woe'])}" for s in chosen[:3]]
    n_t1 = sum(1 for r in tiered if r["fit_score"] >= cut["tier1"]) if cut else tiers["Tier 1"]
    if n_t1:
        recs_out.append({"when": "this week",
                         "what": f"Work the {n_t1} Tier 1 prospects first"
                         + (f" (at the suggested Tier 1 cutoff of {cut['tier1']:g}; {tiers['Tier 1']} at the current {cfg['tiers']['tier1']:g})" if cut else ""),
                         "why": "they score highest overall; the strongest signs of a good fit are " + ", ".join(top)
                         + f" (not every Tier 1 prospect has all {len(top)})" * (len(top) > 1)
                         + tier1_caveat(bt, floor_lowered, cfg),
                         "measure": "meetings and pipeline from Tier 1 vs other tiers over the next 60 days",
                         "owner": "sales leader", "effort": "S"})
    worst = []
    for s in chosen:
        v = min(s["table"], key=lambda v: s["table"][v]["woe"])
        if s["table"][v]["woe"] < cfg["worst_value_woe"]:
            worst.append(f"{attr_label(s['attr'])} = {v}")
    if worst:
        recs_out.append({"when": "this quarter", "what": "Qualify harder (or stop prospecting) where: " + "; ".join(worst[:3]),
                         "why": f"these values are far more common among your poorer accounts than your best customers ({poor_fit_mix(notes, cfg)}) "
                                f"(WoE below {cfg['worst_value_woe']} [pack default])",
                         "measure": "share of new pipeline in these groups; their churn rate", "owner": "RevOps",
                         "effort": "S", "decision": True})
    if lost_total and unknown_share > cfg["unknown_reason_flag"]:
        recs_out.append({"when": "this week", "what": "Make lost and churn reason a required picklist",
                         "why": f"{unknown_share:.0%} of lost or churned records have no usable reason (flag above "
                                f"{cfg['unknown_reason_flag']:.0%} [pack default]), so fit and bad luck can't be told apart",
                         "measure": "share of closed-lost and churn records with a mapped reason", "owner": "RevOps", "effort": "S"})
    if enrich and enrich[0]["priority"] > 0:
        recs_out.append({"when": "this quarter", "what": f"Enrich prospects with {enrich[0]['attribute']}",
                         "why": f"it carries a lot of the score but only {enrich[0]['prospect_coverage']:.0%} of prospects have it",
                         "measure": f"share of prospects scored with data confidence of {cfg['min_confidence']} or more",
                         "owner": "RevOps", "effort": "M"})
    if wins < cfg["min_wins"]:
        recs_out.append({"when": "this quarter", "what": "Treat the scores as indicative and re-run with more history",
                         "why": f"only {wins} won deals; below {cfg['min_wins']} [vendor: Clay] the weights are unstable",
                         "measure": "won deals available for the next run", "owner": "RevOps", "effort": "S"})
    if not bt["passed"]:
        if str(cfg.get("company_stage") or "").lower() == "early":
            # early-stage teams run one written beachhead ICP with A/B/C tiers before the data can validate it
            recs_out.append({"when": "this week",
                             "what": "Use the tiers as a written beachhead hypothesis (A/B/C), not a validated model",
                             "why": not_passed_why(bt) + "; at an early stage that is expected, so write the ICP down, "
                                    "work Tier 1 by hand and keep leads in one pool or round robin",
                             "measure": "win and retention rate of Tier 1 against the rest once 30 or more deals have "
                                        "closed", "owner": "founder or sales leader", "effort": "S", "decision": True})
        else:
            recs_out.append({"when": "this week", "what": "Do not route on these tiers yet",
                             "why": not_passed_why(bt),
                             "measure": "backtest after the loss and churn reasons say who was not a fit"
                             if bt.get("retention_rises_with_tier") and bt.get("fit_failures_recorded") == 0 else
                             "backtest after adding fields or history", "owner": "RevOps", "effort": "S"})
    if oot["verdict"] == "drifting":
        recs_out.append({"when": "this week", "what": "Recalibrate the model on recent wins before routing on it",
                         "why": f"only {oot['recent_wins_tier12']:.0%} of the {oot['recent_wins']} wins in the last "
                                f"{oot['days']} days land in Tier 1-2 under a model fitted on earlier records, against "
                                f"{oot['earlier_wins_tier12']:.0%} of earlier wins: the profile of who buys is moving",
                         "measure": "share of new wins landing in Tier 1-2 at the next quarterly retest",
                         "owner": "RevOps", "effort": "M"})
    if cut:
        recs_out.append({"when": "this week", "what": f"Set tier cutoffs to Tier 1 >= {cut['tier1']:g} and Tier 2 >= {cut['tier2']:g}",
                         "why": f"with the current cutoffs {t12:.0%} of scored prospects are Tier 1-2; a useful list is "
                                f"about {lo_share * 100:.0f}-{hi_share:.0%} [vendor: MadKudu]",
                         "measure": "Tier 1-2 share and Tier 1 meeting rate", "owner": "RevOps", "effort": "S",
                         "decision": True})
    if expansion:
        recs_out.append({"when": "this week", "what": f"Hand the {len(expansion)} prospects that are already customers "
                                                      "to their account owners as expansion, not new-logo outreach",
                         "why": "their domain or an alias matches a current customer (expansion_list.csv)",
                         "measure": "expansion pipeline opened on these accounts", "owner": "account management",
                         "effort": "S"})
    extra = {"dates": dates, "icp_fields": filled, "expansion": expansion, "has_ev": has_ev, "has_lost": bool(lost), "stages": stages, "p_all": p_all,
             "ev_order": ev_order, "lost_diff": lost_diff, "comparison": comparison, "out_of_time": oot,
             "routing": Counter(r["routing_rule"] for r in out_rows), "has_intent": has_intent}
    model = {"config": cfg, "labelling": notes, "data_check": checks, "parse_failures": dict(fails),
             "attributes": [{"attr": s["attr"], "label": attr_label(s["attr"]), "iv": s["iv"],
                             "coverage": s["coverage"], "values": s["table"]} for s in chosen],
             "all_candidates": [{"attr": s["attr"], "iv": s["iv"], "coverage": s["coverage"]} for s in all_scored],
             "iv_floor_lowered": floor_lowered, "model_is_weak": weak,
             "attributes_below_iv_keep": sum(1 for s in chosen if s["iv"] < cfg["iv_keep"]),
             "currency": cur_check["code"], "currency_check": cur_check,
             "icp_fields": filled,
             "dates": {n: {"check": dates_rule.public(x["check"]), "columns": x["columns"]} for n, x in dates.items() if x["columns"]},
             "backtest": bt, "prospect_tiers": dict(tiers), "suggested_cutoffs": cut, "enrichment": enrich,
             "recommendations": recs_out, "out_of_time": oot,
             "model_tested_on": oot["latest_date"],
             "retest_by": (None if oot["latest_date"] is None else
                           (datetime.date.fromisoformat(oot["latest_date"])
                            + datetime.timedelta(days=cfg["retest_days"])).isoformat())}
    if expansion:
        model["expansion"] = {"count": len(expansion), "file": "expansion_list.csv"}
    if has_ev:
        model["expected_value"] = {
            "prior_deals": cfg["win_chance_prior"], "overall_win_rate": None if p_all is None else round(p_all, 3),
            "stages": {k: dict(v, win_chance=round(v["win_chance"], 3)) for k, v in stages.items()},
            "top": [{"prospect_id": r["prospect_id"], "expected_rank": r["expected_rank"],
                     "expected_arr": r["expected_arr"], "tier": r["tier"]} for r in ev_order[:10]]}
    if lost_diff is not None:
        model["lost_reasons"] = {"min_share": cfg["lost_reason_min_share"], "file": "lost_reasons.csv",
                                 "top": [r for r in lost_diff if r["difference_points"] > 0][:10]}
    if comparison is not None:
        model["rank_comparison"] = comparison
    if NAMES:   # the dashboard shows the same names
        model["labels"] = {"names": dict(LABELS.get("names") or {})}
    with open(os.path.join(a.out, "icp_model.json"), "w", encoding="utf-8") as fh:
        json.dump(model, fh, indent=2)
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        keep = NAMES.protected({v for rec in customers + prospects + lost for v in rec["_raw"].values()})
        fh.write(NAMES.text(keep=keep, s=plain_dates(render_report(cfg, notes, checks, fails, chosen, floor_lowered, bt, has_lost, tiers, t12, cut,
                                          enrich, not_in_data, out_rows, n_p, wins, recs_out, weak, "domain" in pcols,
                                          extra, cur_check))))
    return {"out": os.path.abspath(a.out), "attributes": [c["attr"] for c in chosen],
            "tiers": dict(tiers), "backtest": {k: v for k, v in bt.items() if k != "tiers"}}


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


def render_report(cfg, notes, checks, fails, chosen, floor_lowered, bt, has_lost, tiers, t12, cut, enrich,
                  not_in_data, out_rows, n_p, wins, recs_out, weak, has_domain=True, extra=None, cur_check=None):
    bc = cfg["backtest"]
    lo_share, hi_share = cfg["tier_share_range"]

    def pc(v):
        return "-" if v is None else f"{v:.0%}"

    L = ["# ICP and prospect scoring report", ""]
    L += ["*Generated from your files.*", ""]
    L += ["## Data check", "", *date_lines((extra or {}).get("dates") or {}), "", "| File | Rows | Duplicate IDs | Duplicate domains | Expected columns missing |",
          "|---|---|---|---|---|"]
    for c in checks:
        L.append(f"| {c['file']} | {c['rows']} | {c['duplicate_ids']} | {c['duplicate_domains']} | "
                 f"{', '.join(c['missing_expected']) or 'none'} |")
    if fails:
        L.append("\nValues that could not be read (left blank): "
                 + ", ".join(f"{k} {v}" for k, v in sorted(fails.items())) + ".")
    for w in notes["warnings"]:
        L.append(f"\n**Warning:** {w}")
    if not has_lost:
        L.append("\nNo lost-deals file: confidence is lower, and win-rate checks are not assessed.")
    outcome_text = {"nrr_pct": "**NRR**", "arr": "**ARR**", "lifetime_revenue": "**lifetime revenue**",
                    "retention": "**retention** (active vs churned)"}[notes["outcome_field"]]
    L += ["", "## Data used", "",
          f"- Customers: {notes['active']} active, {notes['churned']} churned. Lost deals: {notes['lost']}."]
    if notes["outcome_field"] == "retention":
        L.append(f"- Best customers: all {notes['best']} active customers. No usable NRR or ARR, so retention was the "
                 "only outcome: the ICP separates customers who stayed from those who churned or were lost.")
    else:
        L.append(f"- Best customers: top {notes['best']} active customers ({cfg['best_share']:.0%} [pack default]) by "
                 f"{outcome_text}, ties broken by " + ("ARR, then " if notes["outcome_field"] != "arr" and notes["arr_known"] else "")
                 + "shorter sales cycle." + (
                     " No usable NRR, and too few customers have an ARR to rank on it, so lifetime revenue was used: the ICP will lean "
                     "toward customers who have bought most, often the oldest ones."
                     if notes["outcome_field"] == "lifetime_revenue" and notes["arr_known"] else {
                     "nrr_pct": "", "arr": " No usable NRR, so ARR was used: the ICP will lean toward big deals.",
                     "lifetime_revenue": " No usable NRR or ARR, so lifetime revenue was used: the ICP will lean toward "
                                         "customers who have bought most, often the oldest ones."}[notes["outcome_field"]]))
    if notes["reason_groups"]:
        L.append("- Lost and churn reasons by group: " + ", ".join(f"{k} {v}" for k, v in notes["reason_groups"].items()) + ".")
    if notes["unmapped_reasons"]:
        L.append("- Reasons not in the reason map, treated as unknown (weight "
                 f"{cfg['group_weights']['unknown']} [pack default]): "
                 + ", ".join(f'"{k}" ({v})' for k, v in notes["unmapped_reasons"].items())
                 + ". To fix: give each one a group in your reason map, then score again.")
    if cur_check is not None:
        L.append(currency_line(cur_check))
    if wins < cfg["min_wins"]:
        L.append(f"- **Indicative only:** {wins} won deals, under the {cfg['min_wins']} won deals [vendor: Clay] needed to trust the weights.")
    else:
        L.append(f"- {wins} won deals, at or above the {cfg['min_wins']} won deals [vendor: Clay] needed to trust the weights.")
    if weak:
        why = []
        if floor_lowered:
            why.append(f"fewer than {cfg['min_attrs']} attributes reached IV {cfg['iv_keep']} [convention], so the floor "
                       f"was lowered to {cfg['iv_floor']}")
        if not bt["passed"]:
            why.append("the backtest did not pass" + (" (it is inconclusive)" if bt.get("verdict") == "inconclusive" else ""))
        L += ["", f"**The model is weak:** {'; '.join(why)}. Use the tiers as a starting hypothesis, not for routing."]
    if floor_lowered:
        strong_n = sum(1 for s in chosen if s["iv"] >= cfg["iv_keep"])
        kept = (f"Kept: IV of at least {cfg['iv_floor']:g} (lowered from {cfg['iv_keep']:g} [convention], which "
                f"{strong_n} kept attribute{'' if strong_n == 1 else 's'} reached, under the {cfg['min_attrs']} needed; "
                f"rows under IV {cfg['iv_keep']:g} are weak separators)")
    else:
        kept = f"Kept: IV of at least {cfg['iv_keep']:g} [convention]"
    if extra and extra.get("icp_fields"):
        L += icp_field_lines(extra["icp_fields"])
    L += ["", "## The ICP: attributes that separate good from poor fits", "",
          f"{kept}, in at least {cfg['min_coverage']:.0%} of records "
          f"[pack default], {cfg['min_attrs']}-{cfg['max_attrs']} attributes [practitioner: Lenny's survey].", "",
          "| Attribute | Strength (IV) | Best values | Worst values |", "|---|---|---|---|"]
    for s in chosen:
        order = sorted(s["table"], key=lambda v: -s["table"][v]["woe"])
        good = ", ".join(f"{v} ({math.exp(s['table'][v]['woe']):.1f}x)" for v in order[:2] if s["table"][v]["woe"] > 0)
        bad = ", ".join(f"{v} ({math.exp(-s['table'][v]['woe']):.1f}x)" for v in order[::-1][:2] if s["table"][v]["woe"] < 0)
        L.append(f"| {attr_label(s['attr'])} | {s['iv']:.2f} | {good or '-'} | {bad or '-'} |")
    strong = [attr_label(c["attr"]) for c in chosen if c["iv"] > 0.5]
    if strong:
        L += ["", "Very strong separators (IV above 0.5 [convention]): " + ", ".join(strong) + ". Before trusting them, "
              "check the field was known before the sale and isn't filled in afterwards (for example a field set during "
              "onboarding). If one is filled in after the sale, leave it out of the model and score again."]
    L += ["", "Ratios read as \"N times more common among good-fit (or poor-fit) accounts\"."]
    if has_lost:
        gw = cfg["group_weights"]
        L.append(f"Lost and churned records are weighted by reason group [pack default]: not fit {gw['not_fit']}, partial "
                 f"fit {gw['partial_fit']}, unknown {gw['unknown']}, situational {gw['situational']}. Losses to a "
                 f"competitor or on timing carry no fit penalty, and a loss to a competitor adds "
                 f"+{cfg['weights']['competitor_loss_positive']} [pack default] as a mild good-fit signal.")
    else:
        L.append(f"Churned customers are weighted by churn-reason group [pack default]; other active customers count "
                 f"{cfg['weights']['other_active']} [pack default] against the best.")
    t = cfg["tiers"]
    L += ["", "## Prospects by tier", "",
          f"Cutoffs: Tier 1 at {t['tier1']} [pack default], Tier 2 at {t['tier2']} [pack default]. A score of 50 means no "
          f"evidence either way. Prospects with data confidence under {cfg['min_confidence']} [pack default] are "
          "\"Enrich first\" and are not tiered.", ""]
    for tt in ("Tier 1", "Tier 2", "Tier 3", "Enrich first"):
        L.append(f"- {tt}: {tiers[tt]}")
    n_comp = sum(1 for r in out_rows if r["excluded_because"] == "Competitor: excluded")
    if not has_domain:
        L.append("- Free-mail and competitor domains: not assessed: no domain column in the prospect file.")
        L.append(f"- Excluded: {tiers['Excluded']} (by your exclusion rules).")
    else:
        L.append(f"- Check record (free-mail domain: {tiers['Check record']}): the domain is on the free-mail list "
                 "[pack default], so the record can't be matched to a company. Not tiered, routed or enriched.")
        L.append(f"- Excluded: {tiers['Excluded']} (Competitor: excluded: {n_comp}"
                 + (", from your list of competitor domains" if cfg.get("competitor_domains")
                    else ", no competitor domains listed")
                 + "; the rest by your exclusion rules). Domains are compared without scheme, www., path or case.")
    if extra and extra["expansion"]:
        L.append(f"- {EXISTING}: {len(extra['expansion'])} prospects are already customers (their domain, a parent "
                 "domain or an alias in the customer file matches a current customer). They are not tiered or ranked as "
                 "new prospects; see `expansion_list.csv`.")
    L.append(f"- Tier 1-2 share of tiered prospects: {t12:.0%} (expected {lo_share * 100:.0f}-{hi_share:.0%} [vendor: MadKudu] "
             "for a useful list).")
    if cut:
        tg = cfg["cutoff_targets"]
        L.append(f"- Suggested cutoffs: Tier 1 >= {cut['tier1']:g}, Tier 2 >= {cut['tier2']:g} (aimed at Tier 1 near "
                 f"{tg['tier1']:.0%} and Tier 1-2 near {tg['tier12']:.0%} [pack default]).")
    L += routing_lines(extra or {})
    L += ["", f"## Backtest ({bt['folds']}-fold: attributes were chosen and weighted inside each fold, so each record "
          "is scored by a model that never saw it)", "",
          "| Tier | Records | Win rate (all) | Win rate (excl. situational losses) | Retention | Lost or churned as not a fit |",
          "|---|---|---|---|---|---|"]
    for r in bt["tiers"]:
        L.append(f"| {r['tier']} | {r['records']} | {pc(r['win_rate']) if has_lost else 'n/a'} | "
                 f"{pc(r['win_rate_fit_losses_only']) if has_lost else 'n/a'} | {pc(r['retention'])} | {pc(r['fit_failure_rate'])} |")
    partial = sum(v for k, v in notes["reason_groups"].items() if k.endswith(":partial_fit"))
    if partial:
        L += ["", f"The last column counts only accounts whose reason says they were not a fit. {partial} more left or were lost over a "
              "partial fit: they count against a value in the scoring, at a lower weight, but not in this column."]
    flag = bc["capture_flag"]
    real = [g for g in bt["shuffled_retention_gaps"] if g is not None]
    n_none = len(bt["shuffled_retention_gaps"]) - len(real)
    gaps = (", ".join(f"{g * 100:+.0f}" for g in real) + " points" if real else "no gap to measure") + (
        f" ({n_none} of {n_none + len(real)} shuffled copies left too few customers in a tier to compare)" if n_none else "")
    real_gap = "not enough data" if bt["retention_gap"] is None else f"{bt['retention_gap'] * 100:+.0f} points"
    L += ["", f"Tests [pack default]: Tier 1 and Tier 3 each need at least {bc['min_tier_records']} records; retention must be "
          f"at least {bc['retention_margin'] * 100:.0f} points higher in Tier 1 than in Tier 3, and beat the "
          f"same model fitted on {bc['shuffles']} shuffled copies of the outcomes; fit failures must fall by at least "
          f"{bc['fit_failure_margin'] * 100:.0f} points.", "",
          (f"- Retention, Tier 1 minus Tier 3: {real_gap}; on shuffled outcomes: {gaps}. Rises by the margin "
           f"and beats shuffled outcomes: {yn(bt['retention_rises_with_tier'])}." if any(r["retention"] is not None and r["retention"] < 1
                                                                           for r in bt["tiers"])
           else "- Retention: not assessed (no churned customers in the data), so the backtest can't pass."),
          fit_failure_line(bt, bc)]
    cap = bt["best_captured_tier12"]
    if cap is not None:
        L.append(f"- Best customers landing in Tier 1-2: {cap:.0%} (flag under {flag:.0%} [pack default], after MadKudu's "
                 f"recall scale [vendor]){' **flagged**' if cap < flag else ''}. All won deals: {pc(bt['wins_captured_tier12'])}.")
    if has_lost:
        L.append(win_rate_line("Win rate, leaving out losses that say nothing about fit (a competitor involved, timing or another situational reason)", bt.get("fit_win_rate_gap"),
                               bc["retention_margin"]))
        L.append(raw_win_sentence(bt.get("raw_win_rate_gap"), bc["retention_margin"]))
    else:
        L.append("- No lost deals supplied, so win-rate checks are not assessed.")
    da = bt.get("descriptives_assessed", {})

    def per_tier(key, fmt):
        return ", ".join(f"{r['tier']} {'-' if r[key] is None else fmt(r[key])}" for r in bt["tiers"])

    L.append("- Median sales cycle of won deals by tier: "
             + (per_tier("median_cycle_days_won", lambda v: f"{v:g} days") if da.get("sales_cycle_days")
                else "not assessed (no sales cycle days in the customer file)")
             + ". Descriptive only, not part of the pass test.")
    L.append("- Median won deal size by tier: "
             + (per_tier("median_won_deal_size", money) if da.get("won_deal_size")
                else "not assessed (no ARR or amount in the customer file)")
             + ". Descriptive only, not part of the pass test.")
    L += interval_lines(bt, cfg)
    L += ["- Check for look-ahead: firmographics should be as they were when each deal was signed. Today's values "
          "(e.g. headcount after years of growth) make the backtest look better than the model is."]
    L += oot_lines((extra or {}).get("out_of_time"), cfg)
    L += ["", "## Enrichment plan", "", "| Datapoint | Prospects that have it | Priority | Where to get it |", "|---|---|---|---|"]
    for e in enrich:
        L.append(f"| {e['attribute']} | {e['prospect_coverage']:.0%} | {e['priority']:.3f} | {e['where_to_get_it']} |")
    low_conf = sum(1 for r in out_rows if r["tier"] == "Enrich first")
    L.append(f"\n{low_conf} of {n_p} prospects have data confidence under {cfg['min_confidence']} [pack default] and are "
             "marked \"Enrich first\". Coverage and priority leave out excluded and \"Check record\" prospects.")
    if not_in_data:
        L += ["", "Not in your prospect file at all: " + "; ".join(f"{n} ({src})" for n, src in not_in_data) + "."]
    L += ["", "Datapoints that would sharpen the next run:"] + [f"- {n}: {src}" for n, src in EXTRA_DATAPOINTS]
    if extra:
        L += ev_lines(extra, out_rows, cfg) + lost_reason_lines(extra, cfg) + comparison_lines(extra)
    L += ["", "## Recommendation candidates", ""]
    for r in recs_out:
        dec = " **(decision for you)**" if r.get("decision") else ""
        L.append(f"- **{r['when']}:** {r['what']}{dec}. Why: {r['why']}. Measure: {r['measure']}. "
                 f"Owner: {r['owner']}. Effort: {r['effort']}.")
    return "\n".join(L) + "\n"


def oot_lines(oot, cfg):
    if not oot:
        return []
    L = ["", f"## Out-of-time check (is the model going stale?)", "",
         f"The model is refitted without the wins of the last {oot['days']} days [pack default: a quarter] and scores "
         "them as if they were new prospects. If recent wins land in Tier 1-2 much less often than earlier wins did, "
         "the buyers are changing and the model needs recalibrating [operator practice, via the RevOps wiki's "
         "stale-scoring-model page].", ""]
    if oot["verdict"] == "not assessed":
        L.append(f"- Not assessed: {oot['why']}."
                 + ("" if oot["latest_date"] else " Add each customer's won date to test the model against recent wins."))
        return L
    L.append(f"- Recent wins in Tier 1-2: {oot['recent_wins_tier12']:.0%} of {oot['recent_wins']} (wins after "
             f"{oot['latest_date']} minus {oot['days']} days). Earlier wins, cross-validated: "
             f"{oot['earlier_wins_tier12']:.0%}. Flag when recent is more than {oot['margin'] * 100:.0f} points lower "
             "[pack default].")
    if oot["verdict"] == "drifting":
        L.append("- **Drifting.** Recalibrate against recent wins before routing on these tiers.")
    else:
        L.append("- Holds: recent wins land in the top tiers about as often as earlier wins.")
    retest = (datetime.date.fromisoformat(oot["latest_date"]) + datetime.timedelta(days=cfg["retest_days"])).isoformat()
    L.append(f"- Model tested on data to {oot['latest_date']}; retest by {retest} [operator practice: quarterly].")
    return L


def routing_lines(extra):
    counts = extra.get("routing")
    if not counts:
        return []
    L = ["", "## Routing (first rule that matches wins)", "",
         "Rules run in this order, after the lead and account routing spec in the RevOps wiki: R01 open opportunity "
         "goes to its owner; R02/R03 existing customer (CSM for the same team, account executive for a new team or "
         "product); R04 an owned account goes to its owner; R06 low fit (Tier 3) goes to nurture or self-serve, never "
         "to a person, however engaged; R07/R08 fit and unowned goes to sales by engagement. Only unowned accounts "
         "get SDR outbound. Third-party intent only breaks ties between equal fit scores in the work order "
         + ("(an intent column was read)." if extra.get("has_intent") else "(no intent column in this file)."), "",
         "| Rule | Prospects |", "|---|---|"]
    for k, v in sorted(counts.items()):
        L.append(f"| {k} | {v} |")
    return L


def cell_md(v):
    return str(v).replace("|", "/").replace("\n", " ") if v not in (None, "") else "-"


def ci_text(c):
    return "-" if c is None else f"{c[0]:.0%}-{c[1]:.0%}"


def fit_failure_line(bt, bc):
    """The fit-failure part of the test. 0% everywhere because nobody was recorded as a poor fit is not a lack of
    records: say that there is nothing to test."""
    ok, drop = bt["fit_failures_fall_with_tier"], bt["fit_failure_drop"]
    head = "- Fit failures fall from Tier 3 to Tier 1 by the margin: "
    if ok is None and bt.get("fit_failures_recorded") == 0:
        return head + f"can't be tested: {NO_FIT_FAILURES}, so the rate is 0% in every tier and has nothing to fall from."
    if ok is None:
        return head + f"not enough data (Tier 1 or Tier 3 has fewer than {bc['min_tier_records']} records)."
    return head + yn(ok) + ("" if drop is None else f" ({drop * 100:+.0f} points)") + "."


def interval_lines(bt, cfg):
    """Wilson intervals per tier, then the verdict: passed, inconclusive or NOT passed."""
    small = cfg["small_sample"]
    L = ["", f"95% Wilson intervals (n, interval; under {small} records is a small sample [pack default]):", "",
         "| Tier | Win rate | Retention | Lost or churned as not a fit |", "|---|---|---|---|"]
    for r in bt["tiers"]:
        def cell(rate, n, c):
            if rate is None:
                return "-"
            return f"{rate:.0%} (n={n}, {ci_text(c)}){' small sample' if n < small else ''}"
        L.append(f"| {r['tier']} | {cell(r['win_rate'], r['records'], r['win_rate_ci'])} | "
                 f"{cell(r['retention'], r['customers'], r['retention_ci'])} | "
                 f"{cell(r['fit_failure_rate'], r['records'], r['fit_failure_ci'])} |")
    t1, t3 = bt["tiers"][0], bt["tiers"][-1]
    both = (f"Tier 1 {ci_text(t1['retention_ci'])} (n={t1['customers']}), Tier 3 {ci_text(t3['retention_ci'])} "
            f"(n={t3['customers']})")
    v = bt.get("verdict") or ("passed" if bt["passed"] else "NOT passed")
    L.append("")
    if v == "inconclusive" and bt.get("retention_rises_with_tier"):
        none = bt.get("fit_failures_recorded") == 0
        L.append(f"- **Backtest: inconclusive.** Retention passes its part: {bt['retention_gap'] * 100:.1f} points higher in "
                 "Tier 1 than in Tier 3, and above the shuffled outcomes. The fit-failure part can't be tested"
                 + (f": {NO_FIT_FAILURES}" if none else "") + ". Both parts are needed for a pass, so don't route on the "
                 "tiers yet" + ("; record which losses and churned customers were not a fit, then re-run." if none else
                                "; re-run with more history."))
    elif v == "inconclusive":
        L.append(f"- **Backtest: inconclusive.** Retention is {bt['retention_gap'] * 100:.1f} points higher in Tier 1 "
                 f"than in Tier 3, under the {cfg['backtest']['retention_margin'] * 100:.0f}-point margin, but the 95% "
                 f"retention intervals overlap ({both}): this sample can't tell whether the tiers meet the margin. "
                 + other_checks(bt, cfg)
                 + " It is not a pass: don't route on the tiers yet, and re-run with more churn history.")
    else:
        untested = ""
        if v == "NOT passed" and bt.get("retention_rises_with_tier") is None:
            untested = " Retention can't be tested: " + (
                "no customer in the data has churned." if sum(r["customers"] - r["retained"] for r in bt["tiers"]) == 0 else
                f"Tier 1 has {t1['customers']} customer{'' if t1['customers'] == 1 else 's'} and Tier 3 has {t3['customers']}, and each needs "
                f"{cfg['backtest']['min_tier_records']}.")
        L.append(f"- **Backtest: {v}.**{untested}")
    if bt.get("retention_rises_with_tier") and v != "NOT passed" and bt.get("retention_intervals_overlap"):
        L.append(f"- The Tier 1 and Tier 3 retention intervals overlap ({both}): the {'pass' if v == 'passed' else 'retention part'} "
                 "rests on the point estimates and the shuffled-outcome check, so watch the next quarter's churn by tier.")
    return L


def other_checks(bt, cfg):
    """The checks beside retention, each as it stands, for the inconclusive verdict."""
    ff = {True: "fit failures fall by the margin", False: "fit failures do not fall by the margin",
          None: "fit failures: none recorded, so that part can't be tested" if bt.get("fit_failures_recorded") == 0 else
          "fit failures: not enough data"}[bt.get("fit_failures_fall_with_tier")]
    parts = ["It beats the shuffled outcomes" if bt.get("beats_shuffled") else "It does not beat the shuffled outcomes",
             ff]
    cap, flag = bt.get("best_captured_tier12"), cfg["backtest"]["capture_flag"]
    if cap is not None:
        parts.append(f"best customers in Tier 1-2: {cap:.0%}"
                     + (f", flagged (under {flag:.0%} [pack default])" if cap < flag else ""))
    return "; ".join(parts) + "."


def ev_lines(extra, out_rows, cfg):
    if not extra["has_ev"]:
        return []
    L = ["", "## Work first by expected value", "",
         "expected ARR = headroom (potential minus current ARR, never below 0) x win chance. Win chance comes from your "
         f"own closed deals at the prospect's relationship stage, pulled toward the overall rate by {cfg['win_chance_prior']} "
         "deals' worth [pack default] so a stage with few deals doesn't swing it; without a known stage, the tier's "
         "backtest win rate. Fit order and expected-value order are separate lists: fit says who looks like your best "
         "customers, expected value says where the most revenue is likely."]
    if not extra["has_lost"]:
        return L + ["", "Win chance: not assessed (no lost-deals file), so only headroom is filled in."]
    if extra["stages"]:
        L += ["", f"Overall win rate across stages: {extra['p_all']:.0%}.", "",
              "| Relationship stage | Won of closed | Raw rate (95% interval) | Win chance used |", "|---|---|---|---|"]
        for st, v in extra["stages"].items():
            small = " small sample" if v["closed"] < cfg["small_sample"] else ""
            L.append(f"| {cell_md(st)} | {v['wins']} of {v['closed']} | {v['wins'] / v['closed']:.0%} "
                     f"({ci_text(v['raw_ci'])}){small} | {v['win_chance']:.0%} |")
    else:
        L += ["", "No relationship stage in the customer or lost-deals files, so every win chance is the tier's win rate."]
    L += ["", "| Rank | Prospect | Tier | Expected ARR | Headroom | Win chance (n) |", "|---|---|---|---|---|---|"]
    for r in extra["ev_order"][:10]:
        L.append(f"| {r['expected_rank']} | {cell_md(r['company'] or r['prospect_id'])} | {r['tier']} | "
                 f"{money(r['expected_arr'])} | {money(r['headroom'])} | {r['win_chance']:.0%} ({r['win_chance_n']}) |")
    fit = [r for r in out_rows if r["tier"] in WORKABLE][:10]
    L += ["", "Top 10 ranked by fit, for comparison:", "", "| Fit rank | Prospect | Tier | Fit score | Expected rank |",
          "|---|---|---|---|---|"]
    for k, r in enumerate(fit, 1):
        L.append(f"| {k} | {cell_md(r['company'] or r['prospect_id'])} | {r['tier']} | {r['fit_score']} | "
                 f"{cell_md(r['expected_rank'])} |")
    return L


def lost_reason_lines(extra, cfg):
    rows = extra["lost_diff"]
    if rows is None:
        return []
    L = ["", "## Lost reasons that set a segment apart", "",
         "For each competitor, industry and employee band: a reason's share of the segment's lost deals minus its "
         f"share of all other lost deals. A reason needs 2+ deals and {cfg['lost_reason_min_share']:.0%} of the "
         f"segment's losses [pack default]. A segment with under {cfg['small_sample']} lost deals is a small "
         "sample [pack default]: read its difference as a lead to check, not a finding. Full table: `lost_reasons.csv`.", ""]
    top = [r for r in rows if r["difference_points"] > 0][:10]
    if not top:
        return L + ["No reason stands out in any segment."]
    L += ["| Segment | Reason | In the segment | Elsewhere | Difference |", "|---|---|---|---|---|"]
    for r in top:
        small = ", small sample" if r["segment_lost"] < cfg["small_sample"] else ""
        L.append(f"| {r['dimension']} = {cell_md(r['segment'])} | {cell_md(r['reason'])} | {r['in_segment']} "
                 f"({r['share_pct']:g}%{small}) | {r['elsewhere']} ({r['elsewhere_pct']:g}%) | {r['difference_points']:+g} points |")
    return L


def comparison_lines(extra):
    c = extra["comparison"]
    if c is None:
        return []
    rho = ("not assessed (fewer than 3 accounts on both lists)" if c["spearman"] is None else f"{c['spearman'] or 0.0:+.2f}")
    L = ["", "## Your ranking vs the fit ranking", "",
         f"Accounts on both lists: {c['matched']}; rows in your list with no match: {c['unmatched_rep_rows']} (matched on "
         f"ID, then domain, then company name). Spearman rank correlation: {rho} (+1 same order, 0 unrelated, -1 reversed).",
         "Ranks below are positions among the accounts on both lists. Full table: `rank_comparison.csv`."]
    if c["biggest_disagreements"]:
        L += ["", "| Prospect | Fit rank | Your rank | Gap | Fit reasons | Your reason |", "|---|---|---|---|---|---|"]
        for r in c["biggest_disagreements"]:
            L.append(f"| {cell_md(r['company'] or r['prospect_id'])} | {r['fit_rank']} | {r['rep_rank']} | "
                     f"{r['rank_gap']:+d} | {cell_md(r['fit_reasons'])} | {cell_md(r['rep_reason'])} |")
    return L


STAYS = re.compile(r"activ|\blive\b|customer|current|paying|renew|\bopen\b|onboard", re.I)


def prep(a):
    """Profile the files and propose columns and tier names in the user's words. Changes nothing."""
    load_config(a.config)
    files = {k: v for k, v in (("customers", a.customers), ("prospects", a.prospects), ("lost", a.lost)) if v}
    for k, v in files.items():
        if not os.path.isfile(v):
            raise InputError(f"{v}: file not found")
    prof, cols = rl.profile(files, ALIASES, LABELS)
    proposal, confirm, lines = {}, [], []
    if cols or LABELS.get("columns"):
        proposal["columns"] = {**cols, **(LABELS.get("columns") or {})}
        confirm += [f"column '{h}' read as {f}" for h, f in cols.items()]
    # A tier the team already uses (a column of 2-5 values with tier/priority/named in its header) can lend
    # its names. Which value is the best tier is the user's call, so the order is only proposed.
    names = dict((LABELS.get("names") or {}))
    for key, f in prof.items():
        for col, vals in f["values"].items():
            words = col.split("_")
            if 2 <= len(vals) <= 5 and any(w in words for w in ("tier", "priority", "named", "focus", "target")) \
                    and not names:
                order = sorted(vals, key=lambda v: (re.sub(r"\D", "", v) or "9", vals[v], v))
                for std, v in zip(("Tier 1", "Tier 2", "Tier 3"), order):
                    names[std] = v
                lines.append(f"Your {key} file already has `{col}`: " + ", ".join(f"{v} ({n})" for v, n in vals.items())
                             + ". Proposed: " + ", ".join(f"{s} = {v}" for s, v in names.items()) + ".")
                confirm.append(f"tier names taken from {key}.{col}; confirm which value is the best tier")
    if names:
        proposal["names"] = names
    else:
        lines.append("No tier column found, so the tiers keep their standard names: Tier 1, Tier 2, Tier 3. "
                     "Any names can be set in the config under names.")
    lines.append("There are always three fit tiers; only their names change. Enrich first, Check record and "
                 "Excluded can be renamed too.")
    for v, n in ((prof.get("customers") or {}).get("values", {}).get("status") or {}).items():
        if not has_left(v) and (not STAYS.search(v) or re.search(r"\b(in|not |non.?|ex.?|former )\W?(activ|customer|paying|renew)", v, re.I)
                                      or re.search(r"inactiv", v, re.I)):
            confirm.append(f"customer status '{v}' ({n} customers) is read as an active customer: "
                           "which is it? Change the cell to churned if they left")
    return rl.write_prep(a.out, "revops-icp-scoring", prof, proposal, confirm, [("Tier names", lines)])


def _main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--customers", required=True)
    ap.add_argument("--prospects", required=True)
    ap.add_argument("--lost")
    ap.add_argument("--reason-map", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                                       "references", "reason-map.csv"))
    ap.add_argument("--config")
    ap.add_argument("--prep", action="store_true",
                    help="profile the files and propose a config in the user's own names, then stop")
    ap.add_argument("--compare-list", help="a rep's own ranked list (CSV/XLSX) to compare with the fit order")
    ap.add_argument("--currency", help="ISO code of the amounts (e.g. EUR) when the files state no currency")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        result = prep(a) if a.prep else run(a)
    except (InputError, rl.PrepError) as e:
        print(json.dumps({"error": str(e)}))
        return 1
    print(json.dumps(result, indent=1))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
