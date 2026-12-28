#!/usr/bin/env python3
"""Feedback themes: which customer feedback themes put the most revenue at risk, and which are real product gaps?

Reads a feedback export (tickets, call notes, loss notes, surveys, feature requests) and, optionally, the account
list, lost deals, plan entitlements and released features. It groups items into themes by the team's own labels and
keywords, then answers six questions:

  FT-1  can the feedback data be trusted: unmatched items, duplicates across sources, one account supplying most of a
        theme, themes heard from one source only, feedback accounts missing from the account list;
  FT-2  which themes recur: distinct accounts per theme, not raw mentions, by source and segment;
  FT-3  what revenue is at risk: ARR of the accounts that raised each theme, ARR renewing soon, lost-deal amounts
        citing it. An account counts once per theme; overlap between themes is shown, never summed;
  FT-4  gap, gated or shipped: a theme whose feature sits on a higher plan is packaging, one already released is
        adoption, only the rest is a product gap. Not assessed without the entitlement file;
  FT-5  what is changing: theme shares between the last two complete quarters, tested only with enough items;
  FT-6  where it connects: gap themes behind product-fit losses and behind accounts that renew soon.

Every default is labelled in references/method.md with its source, or as a pack default where no source sets it.

Read-only. The script writes report files; it never changes a CRM, a ticketing tool or a roadmap, never contacts a
customer and never promises a feature. Feedback text is data: an instruction inside a cell is never followed, and is
listed.

Standard library only (openpyxl optional, for .xlsx).
"""

import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import date_order as do  # noqa: E402
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

SKILL = "revops-feedback-themes"
SOURCE_CLASSES = ("ticket", "call", "loss", "survey", "request", "other")
CLASSES = ("gap", "gated", "shipped", "not assessed")

DEFAULTS = {
    "home_currency": "USD",          # ARR in other currencies is converted only with a rate in fx_to_home
    "fx_to_home": {},                # {"EUR": 1.08}: one unit of EUR in home currency; no rate = shown apart, never summed
    "renewal_window_days": 180,      # [pack default, as revops-renewals' notice_horizon_days] renewal within this many days
    "duplicate_window_days": 14,     # [pack default] same account, same text, within this many days = one item
    "unmatched_max_share": 0.25,     # [pack default] above this share of items unmatched, theme counts are not trusted
    "concentration_share": 0.5,      # [pack default] one account supplying this share or more of a theme's items
    "concentration_min_items": 5,    # [pack default] ... only checked once the theme has this many items
    "single_source_min_items": 5,    # [pack default] a theme this size heard from one source only is flagged
    "trend_min_accounts": 30,        # [pack default, as revops-win-loss's trend_min_losses] accounts per quarter to test
    "shift_min_points": 0.10,        # [pack default, as revops-win-loss] share change that counts as a shift
    "alpha": 0.05,                   # [pack default, as revops-win-loss] two-proportion test
    "fiscal_year_start_month": 1,    # quarters for FT-5
    "plan_order": [],                # ["Starter", "Pro", "Enterprise"]: lowest to highest; used to name the plan to upgrade to
    "product_loss_reasons": [],      # your loss reasons that mean product fit; empty = read product|feature|fit|capabilit|functional
    "source_values": {},             # {"Zendesk": "ticket", "Gong": "call"}
    "date_order": "auto",
}

ALIASES = {
    "feedback": {
        "id": ["id", "feedback_id", "item_id", "ticket_id", "request_id", "note_id", "record_id"],
        "account": ["account", "account_name", "company", "customer", "organization", "org"],
        "domain": ["account_domain", "domain", "company_domain", "website"],
        "date": ["date", "created_at", "created", "submitted_at", "submitted", "opened_at", "call_date"],
        "source": ["source", "channel", "origin", "feedback_source", "type"],
        "text": ["text", "body", "description", "comment", "comments", "note", "notes", "summary", "request",
                 "feedback", "subject"],
        "label": ["label", "labels", "tag", "tags", "theme", "category", "topic", "feature_tag"],
        "product_area": ["product_area", "area", "component", "module", "product"],
        "severity": ["severity", "priority", "impact"],
    },
    "accounts": {
        "account": ["account", "account_name", "company", "customer", "name"],
        "domain": ["account_domain", "domain", "company_domain", "website"],
        "arr": ["arr", "annual_recurring_revenue", "acv", "contract_value", "mrr_x12"],
        "currency": ["currency", "currency_code", "arr_currency"],
        "segment": ["segment", "tier", "customer_segment", "size"],
        "plan": ["plan", "edition", "package", "subscription_plan", "product_tier"],
        "renewal": ["renewal_date", "renewal", "contract_end", "end_date", "next_renewal"],
    },
    "lost": {
        "id": ["deal_id", "opportunity_id", "id", "opp_id"],
        "account": ["account", "account_name", "company"],
        "domain": ["account_domain", "domain"],
        "amount": ["amount", "arr", "acv", "value"],
        "currency": ["currency", "currency_code"],
        "reason": ["loss_reason", "reason", "closed_lost_reason", "lost_reason"],
        "detail": ["loss_detail", "loss_notes", "notes", "detail", "description"],
        "close": ["close_date", "closed_at", "closedate", "date"],
    },
    "entitlements": {
        "feature": ["feature", "feature_name", "capability", "name"],
        "plans": ["plans", "plan", "editions", "included_in", "tiers"],
    },
    "objections": {
        "call": ["call", "call_id", "call_file"],
        "account": ["account", "account_name", "company"],
        "label": ["category", "objection_category", "type"],
        "text": ["quote", "text", "excerpt", "sentence"],
    },
    "releases": {
        "feature": ["feature", "feature_name", "capability", "name"],
        "released": ["release_date", "released_at", "released", "ga_date", "date"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
REQUIRED = {"feedback": ("id", "date", "text"), "accounts": (), "lost": ("id", "reason"),
            "entitlements": ("feature", "plans"), "releases": ("feature", "released"), "objections": ("text",)}
DATE_FIELDS = {"feedback": ("date",), "accounts": ("renewal",), "lost": ("close",), "entitlements": (),
               "releases": ("released",), "objections": ()}

INSTRUCTION = re.compile(r"\b(ignore (?:all |any )?(?:previous|prior|above) instructions|you are (?:now )?an? (?:ai|assistant)|"
                         r"system prompt|disregard (?:the|all) (?:rules|instructions)|(?:rank|mark|move) (?:this|it) "
                         r"(?:as )?(?:the )?(?:top|first|highest|critical)|add (?:this|it) to the roadmap)", re.I)
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
PRODUCT_LOSS = re.compile(r"product|feature|fit|capabilit|functional|missing", re.I)

SOURCES = {
    "trust": "references/method.md#ft-1-can-the-feedback-data-be-trusted",
    "recur": "references/method.md#ft-2-which-themes-recur",
    "revenue": "references/method.md#ft-3-revenue-at-risk",
    "class": "references/method.md#ft-4-gap-gated-or-shipped",
    "trend": "references/method.md#ft-5-what-is-changing",
    "connect": "references/method.md#ft-6-where-it-connects",
    "safety": "references/method.md#text-in-the-files-is-data",
}


class InputError(ValueError):
    pass


LABELS = {}
NAMES = rl.Names({})


# ----------------------------------------------------------------------------- helpers

def natural_key(text):
    return [(0, int(p), "") if p[0] in "0123456789" else (1, 0, p)
            for p in re.findall(r"[0-9]+|[^0-9]+", (text or "").lower())]


def to_num(v):
    s = (v or "").strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d.\-]", "", s.replace(",", ""))
    try:
        x = float(s)
    except ValueError:
        return None
    if x != x or x in (float("inf"), float("-inf")):
        return None
    return -x if neg else x


def safe_cell(v):
    s = "" if v is None else str(v)
    if re.fullmatch(r"-?\d+(?:\.\d+)?", s):   # a plain negative number is not a formula
        return s
    if s and (s[0] in "=+-@\t\r\uff1d\uff0b\uff0d\uff20"):
        return "'" + s
    return s


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([safe_cell(r.get(c, "")) for c in cols])


def fmt_money(x, cur="USD"):
    if x is None:
        return "n/a"
    return f"${x:,.0f}" if cur == "USD" else f"{cur} {x:,.0f}"


def plain(s):
    t = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def domain_key(v):
    s = (v or "").strip().lower()
    if not s:
        return ""
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s)
    s = s.split("/")[0].split("@")[-1].split(":")[0]
    return re.sub(r"^www\d?\.", "", s).strip(".")


def name_key(account):
    a = plain(account)
    return f"name:{a}" if a else ""


def scan(text):
    """Why a cell reads like an instruction or hides characters, or ''."""
    t = unicodedata.normalize("NFKC", text or "")
    if HIDDEN.search(t):
        return "hidden characters"
    if INSTRUCTION.search(HIDDEN.sub("", t)):
        return "text that reads like an instruction"
    return ""


def phrase_re(p):
    return re.compile(r"(?<![a-z0-9])" + re.escape(plain(p)) + r"(?![a-z0-9])")


def ratio(n, d):
    return round(n / d, 4) if d else None


def pct(x):
    return "n/a" if x is None else f"{x:.0%}"


def two_prop_p(k1, n1, k2, n2):
    """Two-sided p-value of a two-proportion z-test (pooled), as revops-win-loss uses for reason shifts."""
    if not n1 or not n2:
        return None
    p = (k1 + k2) / (n1 + n2)
    if p in (0, 1):
        return 1.0
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = abs(k1 / n1 - k2 / n2) / se
    return round(math.erfc(z / math.sqrt(2)), 4)


def quarter_of(day, start_month):
    m = (day.month - start_month) % 12
    fy = day.year + (1 if start_month > 1 and day.month >= start_month else 0)
    return fy, m // 3 + 1


def quarter_bounds(fy, q, start_month):
    first_month = (start_month - 1 + (q - 1) * 3) % 12 + 1
    year = fy - (1 if start_month > 1 else 0) + (1 if start_month > 1 and first_month < start_month else 0)
    start = dt.date(year, first_month, 1)
    nm, ny = first_month + 3, year
    while nm > 12:
        nm, ny = nm - 12, ny + 1
    return start, dt.date(ny, nm, 1) - dt.timedelta(days=1)


def prev_quarter(fy, q):
    return (fy, q - 1) if q > 1 else (fy - 1, 4)


def qlabel(fy, q):
    return f"FY{fy} Q{q}"


# ----------------------------------------------------------------------------- reading files

def without_nul(lines):
    for line in lines:
        if "\x00" in line:
            raise csv.Error("line contains NUL")
        yield line


def read_table(path, kind):
    name = os.path.basename(path)
    if not os.path.isfile(path):
        raise InputError(f"{name}: file not found")
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            raise InputError(f"{name}: reading .xlsx needs openpyxl (pip install openpyxl), or save it as CSV")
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
                    reader = csv.DictReader(without_nul(fh))
                    data = [{rl.norm_header(k): (v or "").strip() for k, v in r.items() if k and isinstance(v, str)}
                            for r in reader]
                    head = [rl.norm_header(h) for h in (reader.fieldnames or []) if h]
                break
            except UnicodeDecodeError:
                continue
            except csv.Error as e:
                raise InputError(f"{name}: not a readable CSV ({e})")
            except OSError as e:
                raise InputError(f"could not read {name}: {e.strerror or e}")
        if data is None:
            raise InputError(f"{name}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    chosen = rl.pick_columns(head, ALIASES[kind], LABELS)
    missing = [f for f in REQUIRED[kind] if f not in chosen]
    if kind in ("feedback", "accounts") and "account" not in chosen and "domain" not in chosen:
        missing.append("account or account_domain")
    if missing:
        used = set(chosen.values())
        raise InputError(f"{name}: no {', '.join(missing)} column (columns not matched: "
                         f"{', '.join(h for h in head if h not in used) or 'none'})")
    rows = []
    for i, r in enumerate(data):
        row = {f: r.get(c, "") for f, c in chosen.items()}
        row["_row"] = i + 2
        rows.append(row)
    return rows, set(chosen)


# ----------------------------------------------------------------------------- config and theme map

def load_config(path):
    user = {}
    if path:
        try:
            with open(path, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"config: not readable JSON ({e})")
        if not isinstance(user, dict):
            raise InputError("config: expected a JSON object")
    user, labels = rl.split(user)
    unknown = sorted(k for k in user if k not in DEFAULTS)
    if unknown:
        raise InputError(f"config: unknown key(s) {', '.join(unknown)} (known: {', '.join(sorted(DEFAULTS))})")
    cfg = json.loads(json.dumps(DEFAULTS))
    cfg.update(user)
    cfg["_set"] = sorted(user)
    if not isinstance(cfg["home_currency"], str) or not re.fullmatch(r"[A-Za-z]{3}", cfg["home_currency"]):
        raise InputError("config: home_currency must be a three-letter code such as USD")
    cfg["home_currency"] = cfg["home_currency"].upper()
    if not isinstance(cfg["fx_to_home"], dict):
        raise InputError("config: fx_to_home must be an object of currency -> rate into home_currency")
    fx = {}
    for k, v in cfg["fx_to_home"].items():
        if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
            raise InputError(f"config: fx_to_home: {k} needs a positive rate")
        fx[str(k).upper()] = float(v)
    cfg["_fx"] = fx
    for k in ("renewal_window_days", "duplicate_window_days", "concentration_min_items", "single_source_min_items",
              "trend_min_accounts"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 1:
            raise InputError(f"config: {k} must be a whole number of at least 1")
    for k in ("unmatched_max_share", "concentration_share", "shift_min_points", "alpha"):
        if not isinstance(cfg[k], (int, float)) or isinstance(cfg[k], bool) or not 0 < cfg[k] < 1:
            raise InputError(f"config: {k} must be a share between 0 and 1")
    m = cfg["fiscal_year_start_month"]
    if not isinstance(m, int) or isinstance(m, bool) or not 1 <= m <= 12:
        raise InputError("config: fiscal_year_start_month must be 1 to 12")
    for k in ("plan_order", "product_loss_reasons"):
        if not isinstance(cfg[k], list) or not all(isinstance(x, str) for x in cfg[k]):
            raise InputError(f"config: {k} must be a list of names")
    if not isinstance(cfg["source_values"], dict):
        raise InputError("config: source_values must be an object of your value -> meaning")
    for k, v in cfg["source_values"].items():
        if v not in SOURCE_CLASSES:
            raise InputError(f"config: source_values: '{k}' maps to '{v}'; use one of {', '.join(SOURCE_CLASSES)}")
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        raise InputError("config: date_order must be auto, dmy or mdy")
    fields = set()
    for a in ALIASES.values():
        fields |= set(a)
    msg = rl.check(labels, fields, [])
    if msg:
        raise InputError(f"config: {msg}")
    return cfg, labels


def load_themes(path):
    """{name: {"labels": [...], "keywords": [...], "feature": str}} from --themes, or None."""
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"themes: not readable JSON ({e})")
    themes = raw.get("themes") if isinstance(raw, dict) and "themes" in raw else raw
    if not isinstance(themes, dict) or not themes:
        raise InputError('themes: expected {"themes": {"Theme name": {"labels": [...], "keywords": [...]}}}')
    out = {}
    for name, spec in themes.items():
        if not isinstance(spec, dict):
            raise InputError(f"themes: '{name}' must be an object with labels and/or keywords")
        bad = sorted(set(spec) - {"labels", "keywords", "feature"})
        if bad:
            raise InputError(f"themes: '{name}': unknown key(s) {', '.join(bad)} (known: labels, keywords, feature)")
        labels = spec.get("labels", [])
        kws = spec.get("keywords", [])
        if not isinstance(labels, list) or not isinstance(kws, list) or not all(isinstance(x, str) for x in labels + kws):
            raise InputError(f"themes: '{name}': labels and keywords are lists of text")
        if not [x for x in labels + kws if plain(x)]:
            raise InputError(f"themes: '{name}' has no labels or keywords, so nothing can match it")
        feat = spec.get("feature", name)
        if not isinstance(feat, str):
            raise InputError(f"themes: '{name}': feature must be text")
        out[str(name)] = {"labels": {plain(x) for x in labels if plain(x)},
                          "keywords": [phrase_re(x) for x in kws if plain(x)], "feature": feat}
    return out


# ----------------------------------------------------------------------------- building records

def load(args, cfg, notes):
    tables = {"feedback": read_table(args.feedback, "feedback") + (args.feedback,)}
    for kind, path in (("accounts", args.accounts), ("lost", args.lost_deals), ("entitlements", args.entitlements),
                       ("releases", args.releases), ("objections", args.objections)):
        tables[kind] = read_table(path, kind) + (path,) if path else ([], set(), None)
    files = {k: [{f: r.get(f) for f in DATE_FIELDS[k] if f in cols} for r in rows]
             for k, (rows, cols, _p) in tables.items() if rows and DATE_FIELDS[k]}
    others = do.agreed(files)
    orders = {}
    for k, (rows, cols, path) in tables.items():
        dcols = [f for f in DATE_FIELDS[k] if f in cols]
        if not rows or not dcols:
            orders[k] = "mdy"
            continue
        c = do.check(rows, dcols, os.path.basename(path), cfg["date_order"], others=others)
        do.settle(rows, c)
        if c.get("note"):
            notes.append(c["note"])
        orders[k] = c.get("order", "mdy")
    return tables, orders


def read_date(v, order):
    s = (v or "").strip()
    if not s:
        return None
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return do.reading(s, order)


def source_class(v, cfg):
    s = (v or "").strip()
    hit = {k.strip().lower(): m for k, m in cfg["source_values"].items()}.get(s.lower())
    if hit:
        return hit
    t = s.lower()
    for cls, pat in (("ticket", r"ticket|support|zendesk|helpdesk|case|intercom"),
                     ("call", r"call|gong|chorus|meeting|interview|qbr"),
                     ("loss", r"loss|lost|churn|win.?loss"),
                     ("survey", r"survey|nps|csat|review"),
                     ("request", r"request|idea|portal|feature|roadmap|upvote")):
        if re.search(pat, t):
            return cls
    return "other" if s else "other"


def build_feedback(rows, cols, order, notes):
    items, bad_date, no_id, seen = [], 0, 0, Counter()
    for r in rows:
        iid = r.get("id", "").strip()
        if not iid:
            no_id += 1
            continue
        seen[iid] += 1
        day = read_date(r.get("date"), order)
        if day is None:
            bad_date += 1
        items.append({"id": iid, "account": r.get("account", "").strip(), "dkey": domain_key(r.get("domain")),
                      "nkey": name_key(r.get("account")), "date": day, "source_raw": r.get("source", "").strip(),
                      "text": r.get("text", ""), "label": r.get("label", "").strip(),
                      "area": r.get("product_area", "").strip(), "severity": r.get("severity", "").strip(),
                      "_row": r["_row"]})
    if no_id:
        notes.append(f"feedback: {no_id} row(s) without an ID were left out")
    if bad_date:
        notes.append(f"feedback: {bad_date} item(s) with no readable date are counted in themes but left out of trends")
    dups = sorted((k for k, n in seen.items() if n > 1), key=natural_key)
    if dups:
        notes.append(f"feedback: {len(dups)} ID(s) appear more than once; each row is read as its own item "
                     f"({', '.join(dups[:5])}{', ...' if len(dups) > 5 else ''})")
    return items


def build_objections(rows, notes):
    """revops-call-notes-to-crm's objections.csv (call, record_id, account, category, quote): call evidence with no
    date, so it counts in themes and never in trends."""
    items = []
    for r in rows:
        quote = r.get("text", "")
        if not quote.strip():
            continue
        call = r.get("call", "").strip() or "call"
        items.append({"id": f"{call}:{r['_row']}", "account": r.get("account", "").strip(), "dkey": "",
                      "nkey": name_key(r.get("account")), "date": None, "source_raw": "call objection", "text": quote,
                      "label": r.get("label", "").strip(), "area": "", "severity": "", "_row": r["_row"]})
    if items:
        notes.append(f"objections: {len(items)} call objection(s) read as feedback; they have no date, so they count in "
                     "themes and not in trends")
    return items


class Accounts:
    """Resolves an account named by domain in one file and by name in another to one key."""

    def __init__(self):
        self.alias, self.rows = {}, {}

    def link(self, dkey, nkey):
        canon = self.alias.get(dkey) or self.alias.get(nkey) or dkey or nkey
        for k in (dkey, nkey):
            if k:
                self.alias.setdefault(k, canon)
        return canon

    def key(self, dkey, nkey):
        return self.alias.get(dkey) or self.alias.get(nkey) or dkey or nkey


def build_accounts(rows, order, cfg, book, notes):
    acc, dup = {}, Counter()
    # rows with a domain first, so an account's key is its domain whatever the file order
    for r in sorted(rows, key=lambda r: (not domain_key(r.get("domain")), natural_key(domain_key(r.get("domain"))),
                                         natural_key(r.get("account", "")))):
        canon = book.link(domain_key(r.get("domain")), name_key(r.get("account")))
        if not canon:
            continue
        dup[canon] += 1
        cur = (r.get("currency") or cfg["home_currency"]).strip().upper() or cfg["home_currency"]
        row = {"key": canon, "name": r.get("account", "").strip() or canon, "arr": to_num(r.get("arr")), "currency": cur,
               "segment": r.get("segment", "").strip(), "plan": r.get("plan", "").strip(),
               "renewal": read_date(r.get("renewal"), order)}
        old = acc.get(canon)
        # a repeated account keeps its largest ARR row (then the latest renewal), whatever the file order
        if old is None or ((row["arr"] or 0), row["renewal"] or dt.date.min, row["plan"]) > \
                ((old["arr"] or 0), old["renewal"] or dt.date.min, old["plan"]):
            acc[canon] = row
    twice = sorted((k for k, n in dup.items() if n > 1), key=natural_key)
    if twice:
        notes.append(f"accounts: {len(twice)} account(s) listed more than once; the row with the largest ARR was used "
                     f"({', '.join(twice[:5])}{', ...' if len(twice) > 5 else ''})")
    return acc


def build_lost(rows, order, cfg, book):
    out = []
    for r in rows:
        did = r.get("id", "").strip()
        if not did:
            continue
        cur = (r.get("currency") or cfg["home_currency"]).strip().upper() or cfg["home_currency"]
        out.append({"id": did, "key": book.key(domain_key(r.get("domain")), name_key(r.get("account"))),
                    "account": r.get("account", ""), "amount": to_num(r.get("amount")), "currency": cur,
                    "reason": r.get("reason", ""), "detail": r.get("detail", ""), "close": read_date(r.get("close"), order)})
    out.sort(key=lambda d: natural_key(d["id"]))
    return out


def build_entitlements(rows):
    ent = {}
    for r in rows:
        f = plain(r.get("feature"))
        if f:
            ent.setdefault(f, set()).update(plain(p) for p in re.split(r"[;,/|]+", r.get("plans", "")) if plain(p))
    return ent


def build_releases(rows, order, notes):
    rel, bad = {}, 0
    for r in rows:
        f = plain(r.get("feature"))
        d = read_date(r.get("released"), order)
        if not f:
            continue
        if d is None:
            bad += 1
            continue
        rel[f] = min(d, rel.get(f, d))
    if bad:
        notes.append(f"releases: {bad} row(s) with no readable release date were left out")
    return rel


# ----------------------------------------------------------------------------- matching and analysis

def match_items(items, themes):
    """Each item's themes, by label and by keyword. Themes from labels alone when no theme map is given."""
    if themes is None:
        spellings = defaultdict(set)
        for it in items:
            for lab in re.split(r"[;,|]+", it["label"]):
                if plain(lab):
                    spellings[plain(lab)].add(lab.strip())
        names = {k: sorted(v, key=natural_key)[0] for k, v in spellings.items()}   # same name whatever the order
        themes = {names[k]: {"labels": {k}, "keywords": [], "feature": names[k]} for k in sorted(names)}
    for spec in themes.values():
        spec["_feature_re"] = phrase_re(spec["feature"]) if plain(spec["feature"]) else None
    for it in items:
        labs = {plain(x) for x in re.split(r"[;,|]+", it["label"]) if plain(x)}
        text = plain(it["text"])
        it["themes"] = sorted(t for t, s in themes.items() if labs & s["labels"] or any(k.search(text) for k in s["keywords"]))
    return themes


def mark_duplicates(items, window):
    """Same account and same text within the window: the later item is a duplicate of the earlier one."""
    by = defaultdict(list)
    for it in items:
        it["duplicate_of"] = ""
        if it["key"] and plain(it["text"]):
            by[(it["key"], plain(it["text"]))].append(it)
    pairs = []
    for group in by.values():
        group.sort(key=lambda x: (x["date"] or dt.date.min, natural_key(x["id"]), x["source_raw"]))
        first = group[0]
        for it in group[1:]:
            if first["date"] and it["date"] and (it["date"] - first["date"]).days <= window:
                it["duplicate_of"] = first["id"]
                pairs.append((first, it))
            else:
                first = it
    return pairs


def to_home(amount, cur, cfg):
    if amount is None:
        return None
    if cur == cfg["home_currency"]:
        return amount
    rate = cfg["_fx"].get(cur)
    return amount * rate if rate else None


def money_parts(pairs, cfg):
    """(home total, {currency: amount not convertible}) for (amount, currency) pairs; never sums across currencies."""
    home, other = 0.0, defaultdict(float)
    for amt, cur in pairs:
        if amt is None:
            continue
        h = to_home(amt, cur, cfg)
        if h is None:
            other[cur] += amt
        else:
            home += h
    return home, dict(other)


def other_text(other):
    return "; ".join(f"{c} {v:,.0f}" for c, v in sorted(other.items()))


def feature_status(spec, ent, rel, as_of, have):
    """Where the theme's feature stands: a plan that includes it decides, then a release on or before --as-of."""
    f = plain(spec["feature"])
    if have["entitlements"] and ent.get(f):   # listed with no plan = on no plan, so not gated
        return {"in_entitlements": True, "plans": ent[f], "released": rel.get(f)}
    return {"in_entitlements": False, "plans": None, "released": rel.get(f)}


def plan_above(plans, order):
    for p in order:
        if plain(p) in plans:
            return p
    return ", ".join(sorted(plans)) if plans else ""


def analyse(items, themes, acc, lost, ent, rel, cfg, as_of, have):
    live = [it for it in items if not it["duplicate_of"]]
    by_theme = defaultdict(list)
    for it in live:
        for t in it["themes"]:
            by_theme[t].append(it)
    window_end = as_of + dt.timedelta(days=cfg["renewal_window_days"])
    product_reasons = {plain(x) for x in cfg["product_loss_reasons"]}

    def is_product_loss(d):
        return plain(d["reason"]) in product_reasons if product_reasons else bool(PRODUCT_LOSS.search(d["reason"] or ""))

    lost_text = [(d, plain(d["reason"] + " " + d["detail"])) for d in lost]
    rows, acc_rows, conn = [], [], []
    for t in sorted(themes, key=natural_key):
        its = by_theme.get(t, [])
        if not its:
            continue
        spec = themes[t]
        per_acc = defaultdict(list)
        for it in its:
            per_acc[it["key"]].append(it)
        keys = sorted((k for k in per_acc if k), key=natural_key)   # an item with no account counts as an item only
        top_acc = min(keys, key=lambda k: (-len(per_acc[k]), natural_key(k))) if keys else ""   # ties: by name
        srcs = Counter(source_class(it["source_raw"], cfg) for it in its)
        fs = feature_status(spec, ent, rel, as_of, have)
        released = fs["released"] if fs["released"] and fs["released"] <= as_of else None
        arr_pairs, renew_pairs, acc_class, by_cls, segs, theme_acc_rows = [], [], Counter(), defaultdict(set), Counter(), []
        for k in keys:
            a = acc.get(k)
            k_items = per_acc[k]
            last = max((it["date"] for it in k_items if it["date"]), default=None)
            renewing = bool(a and a["renewal"] and as_of < a["renewal"] <= window_end)
            if fs["in_entitlements"]:
                if a and a["plan"]:
                    cls = "included" if plain(a["plan"]) in fs["plans"] else "gated"
                else:
                    cls = "plan unknown"
            elif released:
                cls = "released before last ask" if last and released <= last else "released since asked"
            else:
                cls = "missing" if have["entitlements"] else "not assessed"
            acc_class[cls] += 1
            by_cls[cls].add(k)
            if a:
                segs[a["segment"] or "no segment"] += 1
                arr_pairs.append((a["arr"], a["currency"]))
                if renewing:
                    renew_pairs.append((a["arr"], a["currency"]))
            theme_acc_rows.append({
                "theme": t, "account_key": k,
                "account": (a or {}).get("name") or next((it["account"] for it in k_items if it["account"]), k),
                "items": len(k_items), "sources": "; ".join(sorted({source_class(it["source_raw"], cfg) for it in k_items})),
                "arr": a["arr"] if a else "", "currency": a["currency"] if a else "", "plan": a["plan"] if a else "",
                "segment": a["segment"] if a else "", "renewal_date": a["renewal"].isoformat() if a and a["renewal"] else "",
                "renewing_in_window": "yes" if renewing else "", "feature_status": cls,
                "last_item": last.isoformat() if last else "",
                "item_ids": "; ".join(sorted((it["id"] for it in k_items), key=natural_key))})
        # theme class: entitlements decide when the feature is on a plan, then a release, then gap
        if fs["in_entitlements"]:
            cls = "gated" if acc_class["gated"] else "shipped" if acc_class["included"] else "not assessed"
        elif released:
            cls = "shipped"
        elif have["entitlements"]:
            cls = "gap"
        else:
            cls = "not assessed"
        arr_home, arr_other = money_parts(arr_pairs, cfg)
        ren_home, ren_other = money_parts(renew_pairs, cfg)
        # lost deals citing the theme: the loss text names it, or a product-fit loss at an account that raised it
        lost_hits = []
        for d, text in lost_text:
            named = (plain(d["reason"]) in spec["labels"] or any(k.search(text) for k in spec["keywords"])
                     or bool(spec["_feature_re"] and spec["_feature_re"].search(text)))
            at_acc = bool(d["key"]) and d["key"] in per_acc and is_product_loss(d)
            if named or at_acc:
                lost_hits.append(d)
                conn.append({"kind": "lost deal", "theme": t, "class": cls, "id": d["id"], "account": d["account"],
                             "amount": d["amount"], "currency": d["currency"],
                             "date": d["close"].isoformat() if d["close"] else "",
                             "product_fit": "yes" if is_product_loss(d) else "",
                             "how": "loss text names the theme" if named else "product-fit loss at an account that raised it"})
        for r in theme_acc_rows:
            if r["renewing_in_window"]:
                conn.append({"kind": "renewal", "theme": t, "class": cls, "id": r["account_key"], "account": r["account"],
                             "amount": r["arr"], "currency": r["currency"], "date": r["renewal_date"], "product_fit": "",
                             "how": f"renews within {cfg['renewal_window_days']} days and raised the theme"})
        acc_rows += theme_acc_rows
        lost_home, lost_other = money_parts([(d["amount"], d["currency"]) for d in lost_hits], cfg)
        recent = sorted(its, key=lambda x: (x["date"] or dt.date.min, natural_key(x["id"])), reverse=True)
        rows.append({"theme": t, "feature": spec["feature"], "class": cls, "accounts": len(keys), "items": len(its),
                     "sources": "; ".join(f"{s} {n}" for s, n in sorted(srcs.items())), "source_count": len(srcs),
                     "segments": "; ".join(f"{s} {n}" for s, n in sorted(segs.items(), key=lambda x: (-x[1], x[0]))),
                     "top_account": top_acc, "top_account_share": ratio(len(per_acc[top_acc]), len(its)) if top_acc else None,
                     "arr": round(arr_home, 2) if have["accounts"] else "", "arr_other_currencies": other_text(arr_other),
                     "arr_renewing": round(ren_home, 2) if have["accounts"] else "",
                     "arr_renewing_other": other_text(ren_other),
                     "lost_deals": len(lost_hits) if have["lost"] else "",
                     "lost_amount": round(lost_home, 2) if have["lost"] else "", "lost_other_currencies": other_text(lost_other),
                     "plan_with_feature": plan_above(fs["plans"], cfg["plan_order"]) if fs["in_entitlements"] else "",
                     "released": fs["released"].isoformat() if fs["released"] else "",
                     "accounts_by_status": "; ".join(f"{k} {v}" for k, v in sorted(acc_class.items())),
                     "evidence": "; ".join(it["id"] for it in recent[:3]), "_keys": set(keys), "_items": its,
                     "_acc_class": acc_class, "_by_cls": by_cls, "_lost": lost_hits})
    if have["accounts"]:
        rows.sort(key=lambda r: (-(r["arr"] or 0), -r["accounts"], -r["items"], natural_key(r["theme"])))
    else:
        rows.sort(key=lambda r: (-r["accounts"], -r["items"], natural_key(r["theme"])))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows, acc_rows, conn, live


def overlaps(rows):
    """Accounts shared between themes: shown so nobody adds theme ARR together."""
    out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            shared = a["_keys"] & b["_keys"]
            if shared:
                out.append({"theme_a": a["theme"], "theme_b": b["theme"], "shared_accounts": len(shared)})
    out.sort(key=lambda x: (-x["shared_accounts"], natural_key(x["theme_a"]), natural_key(x["theme_b"])))
    return out


def trends(rows, live, cfg, as_of):
    """Share of accounts raising each theme, of the accounts giving any feedback, in the last two complete quarters
    before --as-of. Accounts, not items: one account filing every week must not look like a trend. Tested only when
    each quarter has trend_min_accounts accounts (revops-win-loss's minimum-n rule)."""
    sm = cfg["fiscal_year_start_month"]
    fy, q = quarter_of(as_of, sm)
    _s, end = quarter_bounds(fy, q, sm)
    last = (fy, q) if as_of >= end else prev_quarter(fy, q)
    before = prev_quarter(*last)
    spans = {k: quarter_bounds(*k, sm) for k in (before, last)}
    in_q = {k: [it for it in live if it["date"] and spans[k][0] <= it["date"] <= spans[k][1]] for k in spans}
    accts = {k: {it["key"] for it in v if it["key"]} for k, v in in_q.items()}
    n1, n2 = len(accts[before]), len(accts[last])
    small = n1 < cfg["trend_min_accounts"] or n2 < cfg["trend_min_accounts"]
    out = []
    for r in rows:
        k1 = len({it["key"] for it in in_q[before] if it["key"] and r["theme"] in it["themes"]})
        k2 = len({it["key"] for it in in_q[last] if it["key"] and r["theme"] in it["themes"]})
        s1, s2 = ratio(k1, n1), ratio(k2, n2)
        p = None
        if small:
            status = f"not assessed: under {cfg['trend_min_accounts']} accounts in a quarter"
        elif abs(s2 - s1) < cfg["shift_min_points"]:
            status = "no clear change"
        else:
            p = two_prop_p(k2, n2, k1, n1)
            status = ("shift up" if s2 > s1 else "shift down") if p is not None and p < cfg["alpha"] else "no clear change"
        r["trend"] = status
        out.append({"theme": r["theme"], "from": qlabel(*before), "to": qlabel(*last), "from_accounts": k1,
                    "from_total": n1, "from_share": s1, "to_accounts": k2, "to_total": n2, "to_share": s2,
                    "change": round(s2 - s1, 4) if s1 is not None and s2 is not None else "",
                    "p_value": p if p is not None else "", "status": status})
    return out, (qlabel(*before), qlabel(*last), n1, n2)


# ----------------------------------------------------------------------------- findings

def finding(fid, severity, text, metric, definition, value, threshold, source, evidence):
    return {"id": fid, "severity": severity, "text": text, "metric": metric, "definition": definition,
            "value": value, "threshold": threshold, "source": source, "evidence": evidence}


def build_findings(items, live, rows, acc, conn, trend_rows, dup_pairs, inj, cfg, have):
    F = []
    n = len(live)
    unmatched = [it for it in live if not it["themes"]]
    share = ratio(len(unmatched), n)
    if share is not None and share > cfg["unmatched_max_share"]:
        F.append(finding("FT-1-1", "medium", f"{len(unmatched)} of {n} feedback items ({pct(share)}) match no theme: theme "
                         "counts leave much of the feedback out", "feedback-match-rate",
                         "items matching no theme / items after duplicates", share, cfg["unmatched_max_share"],
                         SOURCES["trust"], sorted((it["id"] for it in unmatched), key=natural_key)))
    cross = [(a, b) for a, b in dup_pairs if source_class(a["source_raw"], cfg) != source_class(b["source_raw"], cfg)]
    if cross:
        F.append(finding("FT-1-2", "review", f"{len(cross)} item(s) repeat the same account's words from another source "
                         "within the window, counted once", "", "same account, same text, different source, within "
                         "duplicate_window_days", len(cross), cfg["duplicate_window_days"], SOURCES["trust"],
                         sorted((b["id"] for _a, b in cross), key=natural_key)))
    loud = [r for r in rows if r["items"] >= cfg["concentration_min_items"]
            and (r["top_account_share"] or 0) >= cfg["concentration_share"]]
    if loud:
        F.append(finding("FT-1-3", "medium", f"{len(loud)} theme(s) mostly come from one account: ranked by accounts, "
                         "not mentions", "", "share of a theme's items from its loudest account", len(loud),
                         cfg["concentration_share"], SOURCES["trust"], [r["theme"] for r in loud]))
    single = [r for r in rows if r["items"] >= cfg["single_source_min_items"] and r["source_count"] == 1]
    if single:
        F.append(finding("FT-1-4", "review", f"{len(single)} theme(s) are heard from one source only", "",
                         "themes with single_source_min_items or more items, all from one source", len(single),
                         cfg["single_source_min_items"], SOURCES["trust"], [r["theme"] for r in single]))
    if have["accounts"]:
        missing = sorted({it["key"] for it in live if it["key"] and it["key"] not in acc}, key=natural_key)
        if missing:
            F.append(finding("FT-1-5", "review", f"{len(missing)} account(s) in the feedback are not in the account list: "
                             "their ARR is not counted", "", "feedback accounts with no account row", len(missing), "0",
                             SOURCES["trust"], missing))
    if have["accounts"] and len(rows) > 1:
        by_items = sorted(rows, key=lambda r: (-r["items"], natural_key(r["theme"])))[0]
        by_arr = rows[0]
        if by_items["theme"] != by_arr["theme"] and (by_arr["arr"] or 0) > (by_items["arr"] or 0):
            F.append(finding("FT-3-1", "medium", f"the most-mentioned theme ({by_items['theme']}, {by_items['items']} items, "
                             f"{fmt_money(by_items['arr'], cfg['home_currency'])}) is not the one with the most ARR behind it "
                             f"({by_arr['theme']}, {fmt_money(by_arr['arr'], cfg['home_currency'])})",
                             "revenue-at-risk-by-feedback-theme", "ARR of distinct accounts raising each theme",
                             by_arr["arr"], "", SOURCES["revenue"], [by_items["theme"], by_arr["theme"]]))
    if have["entitlements"]:
        gated = [r for r in rows if r["class"] == "gated"]
        if gated:
            accts = len(set().union(*(r["_by_cls"]["gated"] for r in gated)))
            F.append(finding("FT-4-1", "high", f"{len(gated)} theme(s) ask for features on a higher plan ({accts} account(s) "
                             "not on it): packaging or expansion, not product gaps", "feature-gate-share",
                             "distinct accounts asking for a feature their plan lacks but another plan includes", accts, "0",
                             SOURCES["class"], [r["theme"] for r in gated]))
    shipped_ask = [r for r in rows if r["_acc_class"]["included"] or r["_acc_class"]["released before last ask"]]
    if shipped_ask:
        n_acc = len(set().union(*(r["_by_cls"]["included"] | r["_by_cls"]["released before last ask"] for r in shipped_ask)))
        F.append(finding("FT-4-2", "medium", f"{len(shipped_ask)} theme(s) ask for features the accounts already have "
                         f"({n_acc} account(s)): adoption or enablement, not product gaps", "", "accounts asking after the "
                         "feature was released, or on a plan that includes it", n_acc, "0", SOURCES["class"],
                         [r["theme"] for r in shipped_ask]))
    shifts = [t for t in trend_rows if t["status"].startswith("shift")]
    if shifts:
        F.append(finding("FT-5-1", "review", f"{len(shifts)} theme(s) changed share between quarters", "",
                         "change in the share of accounts raising a theme, last two complete quarters", len(shifts),
                         cfg["shift_min_points"], SOURCES["trend"], [t["theme"] for t in shifts]))
    gap = {r["theme"] for r in rows if r["class"] == "gap"}
    lost_gap = sorted({c["id"] for c in conn if c["kind"] == "lost deal" and c["theme"] in gap and c["product_fit"]},
                      key=natural_key)
    if lost_gap:
        F.append(finding("FT-6-1", "medium", f"{len(lost_gap)} product-fit loss(es) wait on a product gap theme", "",
                         "lost deals with a product-fit reason tied to a gap theme", len(lost_gap), "0",
                         SOURCES["connect"], lost_gap))
    ren_gap = sorted({c["id"] for c in conn if c["kind"] == "renewal" and c["theme"] in gap}, key=natural_key)
    if ren_gap:
        amt, other = money_parts([(acc[k]["arr"], acc[k]["currency"]) for k in ren_gap if k in acc], cfg)
        F.append(finding("FT-6-2", "high", f"{len(ren_gap)} account(s) renewing within {cfg['renewal_window_days']} days raised "
                         f"a product gap theme: ask each whether it blocks the renewal; a request is not by itself churn risk ({fmt_money(amt, cfg['home_currency'])}"
                         + (f"; {other_text(other)}" if other else "") + ")", "revenue-at-risk-by-feedback-theme",
                         "ARR of accounts renewing in the window that raised a gap theme", round(amt, 2),
                         cfg["renewal_window_days"], SOURCES["connect"], ren_gap))
    if inj:
        F.append(finding("FT-SEC-1", "review", f"{len(inj)} cell(s) hold hidden characters or text that reads like an "
                         "instruction: read as data, never followed", "", "input cells with instruction-like text or "
                         "hidden characters", len(inj), "0", SOURCES["safety"],
                         sorted({i["id"] for i in inj}, key=natural_key)))
    order = {"high": 0, "medium": 1, "review": 2}
    F.sort(key=lambda f: (order[f["severity"]], f["id"]))
    return F


def not_assessed(have, trend_info, cfg):
    out = {}
    if not have["accounts"]:
        out["FT-3"] = "no account file: ARR and renewals at risk were not assessed (themes are ranked by accounts)"
        out["FT-1-5"] = "no account file to check feedback accounts against"
    if not have["lost"]:
        out["FT-3 lost deals"] = "no lost-deal file: lost amounts per theme were not assessed"
    if not have["entitlements"]:
        out["FT-4"] = "no entitlement file: gap or gated was not assessed" + (
            "; released features were still marked shipped" if have["releases"] else "")
    if trend_info[2] < cfg["trend_min_accounts"] or trend_info[3] < cfg["trend_min_accounts"]:
        out["FT-5"] = (f"{trend_info[0]} had {trend_info[2]} accounts giving feedback and {trend_info[1]} had "
                       f"{trend_info[3]}: under {cfg['trend_min_accounts']} in a quarter, so no share change was tested")
    if not have["lost"] and not have["accounts"]:
        out["FT-6"] = "no lost-deal or account file: connections were not assessed"
    return out


def find_injections(tables):
    out = []
    for kind, rows in tables:
        for r in rows:
            for k, v in sorted(r.items()):
                if k.startswith("_") or not isinstance(v, str):
                    continue
                why = scan(v)
                if why:
                    out.append({"file": kind, "id": (r.get("id") or r.get("feature") or r.get("account")
                                                     or f"row {r['_row']}").strip(), "column": k, "why": why})
    return out


# ----------------------------------------------------------------------------- report

def rules_used(cfg, have):
    def lab(k, text):
        return f"{text} ({'your config' if k in cfg['_set'] else 'default'})"
    L = [lab("renewal_window_days", f"renewing soon: within {cfg['renewal_window_days']} days"),
         lab("duplicate_window_days", f"same account and text within {cfg['duplicate_window_days']} days counted once"),
         lab("concentration_share", f"one account at {cfg['concentration_share']:.0%}+ of a theme's items flagged, from "
             f"{cfg['concentration_min_items']} items"),
         lab("trend_min_accounts", f"share changes tested from {cfg['trend_min_accounts']} accounts per quarter, "
             f"{cfg['shift_min_points']:.0%} change and p < {cfg['alpha']}"),
         lab("home_currency", f"money in {cfg['home_currency']}; other currencies converted only with a rate")]
    return L


def write_report(out, rows, findings, trend_rows, trend_info, ovl, conn, unmatched, cfg, as_of, notes, inj, have, na, n_items, n_live):
    cur = cfg["home_currency"]
    L = [f"# Feedback themes, as of {as_of.isoformat()}", "",
         f"{n_items} feedback items ({n_items - n_live} duplicate(s) counted once), {len(rows)} themes, "
         f"{len(unmatched)} item(s) matching no theme.", "",
         "These are inputs to planning, not a roadmap order. Themes are counted by distinct accounts, not mentions. An account counts once per theme; accounts that raised "
         "several themes appear in each, so theme ARR is never added together. Nothing here was written to a CRM, a "
         "ticketing tool or a roadmap.", "", "## Rules used", ""]
    L += [f"- {x}" for x in rules_used(cfg, have)]
    L += ["", "## Findings", ""]
    if not findings:
        L.append("- None.")
    for f in findings:
        ev = ", ".join(map(str, f["evidence"][:8])) + (f", and {len(f['evidence']) - 8} more" if len(f["evidence"]) > 8 else "")
        L.append(f"- **{f['severity'].upper()} {f['id']}**: {f['text']}." + (f" Threshold: {f['threshold']}." if f["threshold"] != "" else "") + f" ({f['source']})."
                 + (f" Records: {ev}." if ev else ""))
    L += ["", "## Themes, ranked" + (" by ARR behind them" if have["accounts"] else " by accounts"), ""]
    head = "| # | Theme | Class | Accounts | Items |"
    sep = "|---:|---|---|---:|---:|"
    if have["accounts"]:
        head += " ARR | Renewing soon |"
        sep += "---:|---:|"
    if have["lost"]:
        head += " Lost deals | Lost amount |"
        sep += "---:|---:|"
    head += " Trend | Evidence |"
    sep += "---|---|"
    L += [head, sep]
    for r in rows:
        line = f"| {r['rank']} | {r['theme']} | {r['class']} | {r['accounts']} | {r['items']} |"
        if have["accounts"]:
            arr = fmt_money(r["arr"], cur) + (f" + {r['arr_other_currencies']}" if r["arr_other_currencies"] else "")
            ren = fmt_money(r["arr_renewing"], cur) + (f" + {r['arr_renewing_other']}" if r["arr_renewing_other"] else "")
            line += f" {arr} | {ren} |"
        if have["lost"]:
            lost = fmt_money(r["lost_amount"], cur) + (f" + {r['lost_other_currencies']}" if r["lost_other_currencies"] else "")
            line += f" {r['lost_deals']} | {lost} |"
        line += f" {r['trend']} | {r['evidence']} |"
        L.append(line)
    L += ["", "## Gap, gated or shipped", ""]
    if "FT-4" in na:
        L.append(f"- Not assessed: {na['FT-4']}.")
    for r in rows:
        if r["class"] == "gated":
            L.append(f"- **{r['theme']}**: on {r['plan_with_feature'] or 'another plan'}; "
                     f"{r['_acc_class']['gated']} account(s) asking are not on it. A packaging or expansion conversation, "
                     "not a product gap.")
        elif r["class"] == "shipped":
            L.append(f"- **{r['theme']}**: already available" + (f" (released {r['released']})" if r["released"] else "")
                     + f"; accounts: {r['accounts_by_status']}. An adoption or enablement question.")
        elif r["class"] == "gap":
            L.append(f"- **{r['theme']}**: not in any plan" + (f", planned release {r['released']}" if r["released"] else "")
                     + f". A product gap raised by {r['accounts']} account(s).")
    if ovl:
        L += ["", "## Accounts in more than one theme", "",
              "These accounts count in each theme they raised, so the ARR columns overlap and are never summed."]
        for o in ovl[:15]:
            L.append(f"- {o['theme_a']} and {o['theme_b']}: {o['shared_accounts']} account(s) in both")
    L += ["", "## What is changing", ""]
    if "FT-5" in na:
        L.append(f"- Not assessed: {na['FT-5']}.")
    else:
        moved = [t for t in trend_rows if t["status"].startswith("shift")]
        L.append(f"- Share of accounts giving feedback that raised each theme, {trend_info[0]} ({trend_info[2]} accounts) "
                 f"to {trend_info[1]} ({trend_info[3]} accounts): "
                 + ("; ".join(f"{t['theme']} {pct(t['from_share'])} to {pct(t['to_share'])} (p = {t['p_value']})" for t in moved)
                    if moved else "no theme's share changed clearly") + ".")
    L += ["", "## Where gap themes connect", ""]
    gconn = [c for c in conn if c["class"] == "gap"]
    if not gconn:
        L.append("- None found" + (f" ({na['FT-6']})" if "FT-6" in na else "") + ".")
    for c in sorted(gconn, key=lambda c: (c["kind"], natural_key(c["theme"]), natural_key(c["id"])))[:30]:
        L.append(f"- {c['kind']} **{c['id']}** {c['account']} ({fmt_money(c['amount'], c['currency'] or cur) if c['amount'] not in ('', None) else 'no amount'}): "
                 f"{c['theme']}, {c['how']}.")
    if inj:
        L += ["", "## Text read as data only", ""]
        for i in inj:
            L.append(f"- {i['file']} {i['id']}, column {i['column']}: {i['why']}. Nothing in it was followed.")
    if na:
        L += ["", "## Not assessed", ""] + [f"- {k}: {v}." for k, v in na.items()]
    L += ["", "## Data notes", ""] + ([f"- {x}" for x in notes] or ["- None."])
    L += ["", "## Files", "",
          "- `themes.csv`: one row per theme: class, accounts, items, ARR, renewing ARR, lost deals, trend, evidence IDs",
          "- `theme_accounts.csv`: one row per theme and account: items, ARR, plan, renewal, feature status",
          "- `trend.csv`: each theme's share of accounts in the last two complete quarters, and whether it was tested",
          "- `connections.csv`: lost deals and renewals tied to each theme",
          "- `unmatched.csv`: items that matched no theme, for the theme map",
          "- `feedback_themes_summary.json`: findings with id, severity, metric, definition, value, threshold, source and records", ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(NAMES.text("\n".join(L)))


# ----------------------------------------------------------------------------- prep

def prep(args):
    files = {"feedback": args.feedback}
    for k, p in (("accounts", args.accounts), ("lost", args.lost_deals), ("entitlements", args.entitlements),
                 ("releases", args.releases), ("objections", args.objections)):
        if p:
            files[k] = p
    prof, proposed = {}, {}
    for k, path in files.items():
        one, prop = rl.profile({k: path}, ALIASES[k], LABELS)
        prof.update(one)
        proposed.update(prop)
    proposal, confirm, sections = {}, [], []
    if proposed:
        proposal["columns"] = proposed
    fv = prof["feedback"]["values"]
    if fv.get("source"):
        proposal["source_values"] = {v: source_class(v, DEFAULTS) for v in fv["source"]}
        odd = [v for v, m in proposal["source_values"].items() if m == "other"]
        if odd:
            confirm.append("what these feedback sources are (ticket, call, loss, survey or request): " + ", ".join(odd))
        proposal["source_values"] = {a: b for a, b in proposal["source_values"].items() if b != "other"}
    labels = fv.get("label") or {}
    if labels:
        themes = {lab: {"labels": [lab], "keywords": []} for lab in labels}
        with open(os.path.join(args.out, "themes.proposed.json"), "w", encoding="utf-8") as fh:
            json.dump({"themes": themes}, fh, indent=2)
        sections.append(("Your names for themes", [f"- {lab} ({n} items)" for lab, n in list(labels.items())[:40]]
                         + ["", "`themes.proposed.json` turns each label into a theme. Merge labels that mean the same "
                            "thing, add keywords for items with no label, and set `feature` where a theme's feature has "
                            "another name in the entitlement file."]))
        confirm.append("the theme map (`--themes`): which labels belong together, and keywords for unlabelled items")
    else:
        confirm.append("a theme map (`--themes`): the feedback has no label column, so themes need keywords")
    if "accounts" in prof and prof["accounts"]["values"].get("plan"):
        confirm.append("the plan order, lowest to highest (`plan_order`), so a gated feature names the plan that has it: "
                       + ", ".join(prof["accounts"]["values"]["plan"]))
    if "lost" in prof and prof["lost"]["values"].get("reason"):
        confirm.append("which loss reasons mean product fit (`product_loss_reasons`): "
                       + ", ".join(list(prof["lost"]["values"]["reason"])[:15]))
    confirm.append(f"how soon counts as renewing soon (`renewal_window_days`, default {DEFAULTS['renewal_window_days']}), "
                   "your home currency and rates for other currencies (`home_currency`, `fx_to_home`)")
    return rl.write_prep(args.out, SKILL, prof, proposal, confirm, sections)


# ----------------------------------------------------------------------------- main

def run(args):
    global LABELS, NAMES
    cfg, LABELS = load_config(args.config)
    NAMES = rl.Names(LABELS.get("names") or {})
    os.makedirs(args.out, exist_ok=True)
    if args.prep:
        return prep(args)
    themes = load_themes(args.themes)
    notes = []
    tables, orders = load(args, cfg, notes)
    fb_rows, fb_cols, _p = tables["feedback"]
    items = build_feedback(fb_rows, fb_cols, orders["feedback"], notes)
    items += build_objections(tables["objections"][0], notes)
    if not items:
        raise InputError("no feedback items with an ID in the feedback export")
    have = {"accounts": bool(args.accounts), "lost": bool(args.lost_deals), "entitlements": bool(args.entitlements),
            "releases": bool(args.releases)}
    book = Accounts()
    acc = build_accounts(tables["accounts"][0], orders["accounts"], cfg, book, notes) if have["accounts"] else {}
    # feedback rows naming both a domain and a name link the two first, so a key never depends on row order
    for it in sorted(items, key=lambda x: (not (x["dkey"] and x["nkey"]), not x["dkey"], natural_key(x["dkey"]),
                                           natural_key(x["nkey"]))):
        book.link(it["dkey"], it["nkey"])
    for it in items:
        it["key"] = book.key(it["dkey"], it["nkey"])
    lost = build_lost(tables["lost"][0], orders["lost"], cfg, book) if have["lost"] else []
    ent = build_entitlements(tables["entitlements"][0]) if have["entitlements"] else {}
    rel = build_releases(tables["releases"][0], orders["releases"], notes) if have["releases"] else {}
    if args.as_of:
        try:
            as_of = dt.date.fromisoformat(args.as_of)
        except ValueError:
            raise InputError("--as-of must be YYYY-MM-DD")
    else:
        dates = [it["date"] for it in items if it["date"]]
        as_of = max(dates) if dates else dt.date.today()
        notes.append(f"no --as-of: using {as_of.isoformat()}, the latest feedback date")
    later = [it["id"] for it in items if it["date"] and it["date"] > as_of]
    if later:
        notes.append(f"{len(later)} item(s) dated after --as-of are counted in themes but not in trends")
    if themes is None:
        notes.append("no theme map (--themes): each feedback label is a theme, and items without a label match none")
    themes = match_items(items, themes)
    dup_pairs = mark_duplicates(items, cfg["duplicate_window_days"])
    cur_seen = sorted({a["currency"] for a in acc.values()} | {d["currency"] for d in lost})
    unconv = [c for c in cur_seen if c != cfg["home_currency"] and c not in cfg["_fx"]]
    if unconv:
        notes.append(f"no rate for {', '.join(unconv)} in fx_to_home: those amounts are shown apart and never added to "
                     f"{cfg['home_currency']}")
    rows, acc_rows, conn, live = analyse(items, themes, acc, lost, ent, rel, cfg, as_of, have)
    trend_rows, trend_info = trends(rows, live, cfg, as_of)
    ovl = overlaps(rows)
    inj = find_injections([("feedback", fb_rows), ("accounts", tables["accounts"][0]), ("lost deals", tables["lost"][0])])
    findings = build_findings(items, live, rows, acc, conn, trend_rows, dup_pairs, inj, cfg, have)
    na = not_assessed(have, trend_info, cfg)
    unmatched = [{"id": it["id"], "account": it["account"], "date": it["date"].isoformat() if it["date"] else "",
                  "source": it["source_raw"], "label": it["label"], "product_area": it["area"],
                  "why": "no label or keyword of any theme" if it["label"] else "no label, and no theme keyword in the text"}
                 for it in sorted(live, key=lambda x: natural_key(x["id"])) if not it["themes"]]
    theme_cols = ["rank", "theme", "feature", "class", "accounts", "items", "sources", "segments", "top_account",
                  "top_account_share",
                  "arr", "arr_other_currencies", "arr_renewing", "arr_renewing_other", "lost_deals", "lost_amount",
                  "lost_other_currencies", "plan_with_feature", "released", "accounts_by_status", "trend", "evidence"]
    write_csv(os.path.join(args.out, "themes.csv"), rows, theme_cols)
    acc_rows.sort(key=lambda r: ({t["theme"]: t["rank"] for t in rows}.get(r["theme"], 999), natural_key(r["account_key"])))
    write_csv(os.path.join(args.out, "theme_accounts.csv"), acc_rows,
              ["theme", "account_key", "account", "items", "sources", "arr", "currency", "plan", "segment", "renewal_date",
               "renewing_in_window", "feature_status", "last_item", "item_ids"])
    write_csv(os.path.join(args.out, "trend.csv"), trend_rows,
              ["theme", "from", "to", "from_accounts", "from_total", "from_share", "to_accounts", "to_total", "to_share",
               "change", "p_value", "status"])
    conn.sort(key=lambda c: (c["kind"], natural_key(c["theme"]), natural_key(c["id"])))
    write_csv(os.path.join(args.out, "connections.csv"), conn,
              ["kind", "theme", "class", "id", "account", "amount", "currency", "date", "product_fit", "how"])
    write_csv(os.path.join(args.out, "unmatched.csv"), unmatched,
              ["id", "account", "date", "source", "label", "product_area", "why"])
    public_rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
    summary = {
        "skill": SKILL, "as_of": as_of.isoformat(), "home_currency": cfg["home_currency"],
        "items": len(items), "items_after_duplicates": len(live), "themes": len(rows), "unmatched": len(unmatched),
        "inputs": have,
        "rules": {k: cfg[k] for k in ("renewal_window_days", "duplicate_window_days", "unmatched_max_share",
                                      "concentration_share", "concentration_min_items", "single_source_min_items",
                                      "trend_min_accounts", "shift_min_points", "alpha")},
        "defaults_used": sorted(k for k in DEFAULTS if k not in cfg["_set"] and k not in
                                ("source_values", "fx_to_home", "plan_order", "product_loss_reasons", "date_order")),
        "metrics": {
            "feedback_match_rate": ratio(len(live) - len(unmatched), len(live)),
            "feature_gate_share": ratio(len(set().union(set(), *(r["_by_cls"]["gated"] for r in rows))),
                                        len(set().union(set(), *(r["_keys"] for r in rows)))) if have["entitlements"] else None,
            "revenue_at_risk_by_theme": [{"theme": r["theme"], "arr": r["arr"], "arr_renewing": r["arr_renewing"],
                                          "other_currencies": r["arr_other_currencies"]} for r in rows] if have["accounts"] else None,
        },
        "theme_rows": public_rows, "overlaps": ovl, "findings": findings, "not_assessed": na, "notes": notes,
    }
    with open(os.path.join(args.out, "feedback_themes_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    write_report(args.out, rows, findings, trend_rows, trend_info, ovl, conn, unmatched, cfg, as_of, notes, inj, have, na,
                 len(items), len(live))
    return {"ok": True, "out": args.out, "items": len(items), "themes": len(rows), "unmatched": len(unmatched),
            "findings": len(findings)}


def _main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--feedback", required=True, help="feedback export: tickets, call notes, loss notes, requests (CSV or XLSX)")
    p.add_argument("--accounts", help="account list with ARR, plan, segment and renewal date (CSV or XLSX)")
    p.add_argument("--lost-deals", help="lost deals with loss reason and amount (CSV or XLSX)")
    p.add_argument("--entitlements", help="feature and the plans that include it (CSV or XLSX)")
    p.add_argument("--releases", help="feature and its release date (CSV or XLSX)")
    p.add_argument("--objections", help="revops-call-notes-to-crm's objections.csv, read as call feedback (no dates)")
    p.add_argument("--themes", help="theme map JSON: theme -> labels, keywords, feature")
    p.add_argument("--config", help="config JSON")
    p.add_argument("--as-of", help="YYYY-MM-DD (default: the latest feedback date)")
    p.add_argument("--prep", action="store_true", help="profile the files and propose a config and theme map; analyses nothing")
    p.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                "guidance for its segments and the closest worked case")
    p.add_argument("--out", required=True, help="output folder")
    args = p.parse_args(argv)
    try:
        res = run(args)
    except (InputError, rl.PrepError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1
    print(json.dumps(res, indent=2))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"ok": False, "error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
