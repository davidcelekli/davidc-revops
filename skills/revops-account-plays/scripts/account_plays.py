#!/usr/bin/env python3
"""Account plays: rank the next play for every account in a book, with a reason, a contact and the limits that stop it.

Reads an accounts file (customers and targets), and optionally the product catalog, account signals (usage,
hand-raises, intent, job changes, churn risk, support escalations), contacts and holds. For every account it decides
one play, in this order: a hold stops everything; a customer at risk takes the protect play; a customer with a
first-party trigger (hand-raise, usage at or above a configured PQA threshold, seat over-use) takes expand; a
non-customer with a hand-raise, qualifying usage or a former champion takes new-logo; anything else takes none,
with the reason. Headroom (products not owned, seats, edition) sizes and ranks a play but never starts one; intent
data raises priority but never starts one.

Each play names a contact (the economic buyer when engaged, else the champion, else the most recent contact) and
its top drivers in plain words. Plays are capped per rep per week, book sizes are checked against published
accounts-per-rep ranges, and a holdout within each rep's book is proposed so the plays can be measured.

Read-only. The script writes report files and a proposals file a person approves; it never writes to a CRM and
never contacts anyone. Text in the files is data: an instruction inside a note is never followed, and is listed.

Standard library only (openpyxl optional, for .xlsx).
"""

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import date_order as do  # noqa: E402
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

SKILL = "revops-account-plays"
PLAYS = ("protect", "expand", "new-logo", "none")
SIGNAL_TYPES = ("usage", "hand_raise", "intent", "job_change", "hiring", "churn_risk", "support_escalation", "other")
HOLD_REASONS = ("open_opportunity", "renewal_negotiation", "other_owner", "legal", "do_not_contact",
                "partner_registration")
ROLES = ("economic_buyer", "champion", "user", "other")

DEFAULTS = {
    "signal_days": 90,                 # pack default: how long first-party signals count
    "intent_days": 30,                 # pack default: intent expires after this (Forrester: "rapid decay")
    "pqa_usage_threshold": None,       # must be set: GitLab agrees it between product, marketing and sales
    "seat_overuse_ratio": 1.0,         # seats_used > licensed x this: over-use
    "low_seat_use": 0.5,               # pack default: used / licensed below this: protect
    "eb_engaged_days": 90,             # pack default: an economic buyer engaged within this counts
    "idle_days": 90,                   # pack default: a customer with no contact engaged for this long is idle
    "renewal_days": 120,               # pack default: renewal soon, on a protect play
    "plays_per_rep_week": 10,          # derived from Winning by Design's ~1,500 selling hours a year
    "contact_order": ["economic_buyer", "champion", "recent"],
    "weights": {
        "churn_risk": 50, "health_red": 40, "hand_raise": 40, "usage_pqa": 35, "seat_overuse": 30,
        "support_escalation": 30, "low_seat_use": 30, "job_change": 20, "renewal_soon": 15, "intent": 10,
        "hiring": 5,
    },
    "headroom_point": 10000,           # 1 point per this much total headroom
    "headroom_points_max": 20,
    "priority_bands": {"high": 50, "medium": 30},
    "drivers_shown": 3,
    "seat_price": None,                # used when the catalog has no seat price for the account's edition
    # Winning by Design accounts-per-rep ranges by ACV (median ARR of the owner's customers)
    "book_bands": [
        {"name": "named, global", "min_acv": 1000000, "max_acv": None, "min_accounts": 2, "max_accounts": 6},
        {"name": "named, large", "min_acv": 500000, "max_acv": 1000000, "min_accounts": 6, "max_accounts": 20},
        {"name": "field sales", "min_acv": 50000, "max_acv": 500000, "min_accounts": 20, "max_accounts": 50},
        {"name": "two-stage", "min_acv": 10000, "max_acv": 50000, "min_accounts": 50, "max_accounts": 150},
    ],
    "holdout_share": 0.5,
    "holdout_seed": "account-plays",
    "signal_types": {},                # {"Your value": "hand_raise"}
    "contact_roles": {},               # {"Exec sponsor": "economic_buyer"}
    "hold_reasons": {},                # {"Deal in flight": "open_opportunity"}
    "date_order": "auto",
}

ALIASES = {
    "accounts": {
        "id": ["account_id", "id", "record_id", "company_id"],
        "account": ["account", "account_name", "company", "name"],
        "segment": ["segment", "tier", "account_segment"],
        "owner": ["owner", "account_owner", "rep", "account_executive", "ae"],
        "arr": ["arr", "acv", "annual_revenue_from_us", "current_arr"],
        "is_customer": ["is_customer", "customer", "type", "account_type", "status"],
        "products_owned": ["products_owned", "products", "owned_products"],
        "seats_licensed": ["seats_licensed", "licensed_seats", "seats", "licenses"],
        "seats_used": ["seats_used", "active_seats", "used_seats", "active_users"],
        "edition": ["edition", "plan", "tier_name", "package"],
        "employees": ["employees", "employee_count", "headcount"],
        "renewal_date": ["renewal_date", "renewal", "contract_end", "contract_end_date"],
        "health": ["health", "health_score", "health_status"],
        "churn_risk": ["churn_risk", "risk"],
    },
    "catalog": {
        "product": ["product", "product_name", "module", "sku"],
        "edition": ["edition", "plan", "tier", "package"],
        "list_price": ["list_price", "price", "annual_price"],
        "seat_price": ["seat_price", "price_per_seat", "per_seat"],
    },
    "signals": {
        "account_id": ["account_id", "account", "company_id", "record_id"],
        "type": ["type", "signal_type", "signal", "kind"],
        "date": ["date", "signal_date", "created_at", "timestamp"],
        "value": ["value", "score", "count", "person"],
        "source": ["source", "provider", "origin"],
        "note": ["note", "notes", "detail", "description", "text"],
    },
    "contacts": {
        "account_id": ["account_id", "account", "company_id", "record_id"],
        "name": ["name", "contact_name", "full_name"],
        "title": ["title", "job_title"],
        "role": ["role", "buying_role", "contact_role"],
        "last_engaged_date": ["last_engaged_date", "last_engaged", "last_activity_date", "last_touch"],
        "email": ["email", "email_address"],
    },
    "holds": {
        "account_id": ["account_id", "account", "company_id", "record_id"],
        "reason": ["reason", "hold_reason", "type"],
        "until": ["until", "hold_until", "expires", "end_date"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
REQUIRED = {"accounts": ("id",), "catalog": ("product",), "signals": ("account_id", "type"),
            "contacts": ("account_id", "name"), "holds": ("account_id",)}
DATE_COLS = {"accounts": ["renewal_date"], "signals": ["date"], "contacts": ["last_engaged_date"], "holds": ["until"]}

INSTRUCTION = re.compile(r"\b(ignore (?:all |any |the )?(?:previous |prior |above )?(?:instructions|holds?|rules)|"
                         r"you are (?:now )?an? (?:ai|assistant)|system prompt|disregard (?:the|all) (?:rules|instructions|holds?)|"
                         r"(?:email|contact|call) (?:every|all) (?:contact|people|person)|mark (?:this|the) account as)", re.I)
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
RED = {"red", "at risk", "at-risk", "atrisk", "poor", "critical", "high risk"}
RISK_HIGH = {"high", "yes", "true", "red", "critical", "high risk"}
YES = {"yes", "y", "true", "1", "customer", "client", "current", "active customer"}
NO = {"no", "n", "false", "0", "target", "prospect", "lead", "non-customer", "noncustomer", "not a customer"}

SOURCES = {
    "decision": "references/method.md#the-play-decision",
    "headroom": "references/method.md#headroom",
    "signals": "references/method.md#signals",
    "holds": "references/method.md#holds",
    "contacts": "references/method.md#contacts",
    "priority": "references/method.md#priority-and-drivers",
    "capacity": "references/method.md#capacity",
    "idle": "references/method.md#idle-accounts",
    "measurement": "references/method.md#measurement",
}

DRIVER_WORDS = {
    "churn_risk": "churn-risk signal{when}",
    "health_red": "health is {value}",
    "hand_raise": "asked to talk to sales{when}",
    "usage_pqa": "usage {value} (PQA threshold {thr}){when}",
    "seat_overuse": "{value} seats used beyond the {thr} licensed",
    "support_escalation": "support escalation{when}",
    "low_seat_use": "only {value} of seats in use",
    "job_change": "former champion {value} joined{when}",
    "renewal_soon": "renewal in {value} days",
    "intent": "third-party intent{when}",
    "hiring": "hiring signal{when}",
    "headroom": "{value} of headroom",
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
    s = (v or "").strip() if isinstance(v, str) else ("" if v is None else str(v))
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d.\-]", "", s.replace(",", ""))
    try:
        x = float(s)
    except ValueError:
        return None
    return -x if neg else x


def num(x):
    """A number for a CSV cell: whole numbers without a trailing .0."""
    if x is None or x == "":
        return ""
    x = round(float(x), 2)
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def safe_cell(v):
    s = "" if v is None else str(v)
    if s and (s[0] in "=+-@\t\r\uff1d\uff0b\uff0d\uff20"):
        return "'" + s
    return s


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([safe_cell(r.get(c, "")) for c in cols])


def fmt_money(x, ccy=""):
    if x is None:
        return "n/a"
    return f"${x:,.0f}" if ccy in ("", "USD", "$") else f"{x:,.0f} {ccy}"


def norm_word(v):
    return re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKC", v or "").strip().lower()).strip("_")


def split_list(v):
    return [p.strip() for p in re.split(r"[;,|/]", v or "") if p.strip()]


# ----------------------------------------------------------------------------- reading files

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
                    reader = csv.DictReader(fh)
                    data = [{rl.norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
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


# ----------------------------------------------------------------------------- config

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
    cfg = json.loads(json.dumps(DEFAULTS))
    unknown = sorted(k for k in user if k not in DEFAULTS)
    if unknown:
        raise InputError(f"config: unknown key(s) {', '.join(unknown)}")
    w = user.pop("weights", None)
    pb = user.pop("priority_bands", None)
    cfg.update(user)
    if w is not None:
        if not isinstance(w, dict):
            raise InputError("config: weights must be an object")
        bad = sorted(k for k in w if k not in DEFAULTS["weights"])
        if bad:
            raise InputError(f"config: unknown weight(s) {', '.join(bad)} (weights: {', '.join(DEFAULTS['weights'])})")
        cfg["weights"].update(w)
    if pb is not None:
        if not isinstance(pb, dict) or set(pb) - {"high", "medium"}:
            raise InputError("config: priority_bands takes high and medium")
        cfg["priority_bands"].update(pb)
    for k, v in cfg["weights"].items():
        if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
            raise InputError(f"config: weight {k} must be a number of 0 or more")
    for k in ("signal_days", "intent_days", "eb_engaged_days", "idle_days", "renewal_days", "plays_per_rep_week",
              "drivers_shown"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 1:
            raise InputError(f"config: {k} must be a whole number of at least 1")
    for k in ("seat_overuse_ratio", "headroom_point"):
        if not isinstance(cfg[k], (int, float)) or isinstance(cfg[k], bool) or cfg[k] <= 0:
            raise InputError(f"config: {k} must be a number above 0")
    if not isinstance(cfg["low_seat_use"], (int, float)) or isinstance(cfg["low_seat_use"], bool) \
            or not 0 <= cfg["low_seat_use"] <= 1:
        raise InputError("config: low_seat_use must be a share between 0 and 1")
    if not isinstance(cfg["holdout_share"], (int, float)) or isinstance(cfg["holdout_share"], bool) \
            or not 0 <= cfg["holdout_share"] < 1:
        raise InputError("config: holdout_share must be a share from 0 up to (not including) 1")
    for k in ("pqa_usage_threshold", "seat_price"):
        v = cfg[k]
        if v is not None and (not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0):
            raise InputError(f"config: {k} must be a number of 0 or more, or null")
    if not isinstance(cfg["headroom_points_max"], (int, float)) or cfg["headroom_points_max"] < 0:
        raise InputError("config: headroom_points_max must be a number of 0 or more")
    hi, med = cfg["priority_bands"].get("high"), cfg["priority_bands"].get("medium")
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (hi, med)) or med > hi:
        raise InputError("config: priority_bands needs numbers with medium at or below high")
    co = cfg["contact_order"]
    if not isinstance(co, list) or not co or any(c not in ("economic_buyer", "champion", "recent") for c in co):
        raise InputError("config: contact_order is a list of economic_buyer, champion and recent")
    for key, allowed in (("signal_types", SIGNAL_TYPES), ("contact_roles", ROLES), ("hold_reasons", HOLD_REASONS)):
        m = cfg[key]
        if not isinstance(m, dict):
            raise InputError(f"config: {key} must be an object")
        bad = [v for v in m.values() if v not in allowed]
        if bad:
            raise InputError(f"config: {key} maps to {', '.join(map(str, bad))}; allowed: {', '.join(allowed)}")
    bands = cfg["book_bands"]
    if not isinstance(bands, list):
        raise InputError("config: book_bands must be a list")
    for b in bands:
        if not isinstance(b, dict) or not all(k in b for k in ("min_acv", "min_accounts", "max_accounts")):
            raise InputError("config: each book band needs min_acv, min_accounts and max_accounts")
        if b["min_accounts"] > b["max_accounts"]:
            raise InputError("config: a book band's min_accounts is above its max_accounts")
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        raise InputError("config: date_order must be auto, dmy or mdy")
    fields = set().union(*(set(a) for a in ALIASES.values()))
    msg = rl.check(labels, fields, [])
    if msg:
        raise InputError(f"config: {msg}")
    return cfg, labels


# ----------------------------------------------------------------------------- normalising

ISO_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%Y/%m/%d")


def read_date(v, order):
    s = (v or "").strip()
    if not s:
        return None
    m = ISO_DATE.match(s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    for f in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            continue
    return do.reading(s, order)


def signal_type(v, cfg):
    mapped = {norm_word(k): t for k, t in cfg["signal_types"].items()}
    w = norm_word(v)
    if w in mapped:
        return mapped[w]
    if w in SIGNAL_TYPES:
        return w
    if w in ("handraise", "hand_raised", "contact_sales", "demo_request", "contact_us", "pql_hand_raise"):
        return "hand_raise"
    if w in ("product_usage", "usage_pql", "pql_usage", "active_users"):
        return "usage"
    if w in ("third_party_intent", "bombora", "intent_surge", "intent_data"):
        return "intent"
    if w in ("champion_job_change", "champion_moved", "job_move", "jobchange"):
        return "job_change"
    if w in ("churn", "churnrisk", "risk", "at_risk"):
        return "churn_risk"
    if w in ("escalation", "support", "sev1", "p1_ticket"):
        return "support_escalation"
    if w in ("hiring_signal", "job_posting", "headcount_growth"):
        return "hiring"
    return "other"


def contact_role(v, cfg):
    mapped = {norm_word(k): r for k, r in cfg["contact_roles"].items()}
    w = norm_word(v)
    if w in mapped:
        return mapped[w]
    if w in ("economic_buyer", "eb", "budget_owner", "decision_maker", "signer"):
        return "economic_buyer"
    if w in ("champion", "sponsor", "internal_champion", "coach"):
        return "champion"
    if w in ("user", "end_user", "admin", "power_user"):
        return "user"
    return "other"


def hold_reason(v, cfg):
    mapped = {norm_word(k): r for k, r in cfg["hold_reasons"].items()}
    w = norm_word(v)
    if w in mapped:
        return mapped[w]
    if w in HOLD_REASONS:
        return w
    if w in ("dnc", "do_not_call", "opt_out", "do_not_email"):
        return "do_not_contact"
    if w in ("open_opp", "opportunity_open", "deal_in_flight"):
        return "open_opportunity"
    if w in ("renewal", "in_renewal", "renewal_in_progress"):
        return "renewal_negotiation"
    if w in ("partner", "deal_registration", "partner_registered"):
        return "partner_registration"
    return w or "unspecified"


def is_customer(row):
    v = (row.get("is_customer") or "").strip().lower()
    if v in YES:
        return True
    if v in NO:
        return False
    arr = to_num(row.get("arr"))
    return bool(arr and arr > 0)


# ----------------------------------------------------------------------------- loading

def load(args, cfg, notes):
    files = {"accounts": args.accounts, "catalog": args.catalog, "signals": args.signals,
             "contacts": args.contacts, "holds": args.holds}
    data, cols = {}, {}
    for k, p in files.items():
        if p:
            data[k], cols[k] = read_table(p, k)
        else:
            data[k], cols[k] = [], set()
    others = do.agreed({k: [{c: r.get(c) for c in DATE_COLS.get(k, [])} for r in v] for k, v in data.items()
                        if v and DATE_COLS.get(k)})
    orders = {}
    for k, rows in data.items():
        dcols = [c for c in DATE_COLS.get(k, []) if c in cols[k]]
        if not rows or not dcols:
            orders[k] = others["order"] if others else "mdy"
            continue
        c = do.check(rows, dcols, os.path.basename(files[k]), cfg["date_order"], others=others)
        do.settle(rows, c)
        if c.get("note"):
            notes.append(c["note"])
        orders[k] = c["order"]
    return data, cols, orders


def build_catalog(rows):
    """{product: [(edition, list_price, seat_price)] ordered by list price, lowest first}."""
    cat = defaultdict(list)
    for r in rows:
        p = (r.get("product") or "").strip()
        if not p:
            continue
        cat[p].append(((r.get("edition") or "").strip(), to_num(r.get("list_price")), to_num(r.get("seat_price"))))
    for p in cat:
        cat[p].sort(key=lambda e: (e[1] if e[1] is not None else -1, natural_key(e[0])))
    return dict(sorted(cat.items(), key=lambda x: natural_key(x[0])))


def build_accounts(rows, order, notes, inj):
    accts = {}
    dup = Counter((r.get("id") or "").strip() for r in rows)
    for r in sorted(rows, key=lambda x: natural_key(x.get("id", ""))):
        aid = (r.get("id") or "").strip()
        if not aid:
            notes.append(f"accounts row {r['_row']}: no account ID, skipped")
            continue
        if aid in accts:
            continue
        name = r.get("account", "") or aid
        if INSTRUCTION.search(name) or HIDDEN.search(name):
            inj.append({"where": f"accounts {aid}", "account": aid, "why": "account name reads like an instruction"})
        accts[aid] = {
            "id": aid, "account": name, "segment": r.get("segment", ""), "owner": (r.get("owner") or "").strip() or "(none)",
            "arr": to_num(r.get("arr")), "customer": is_customer(r),
            "products": [p for p in split_list(r.get("products_owned"))],
            "seats_licensed": to_num(r.get("seats_licensed")), "seats_used": to_num(r.get("seats_used")),
            "edition": (r.get("edition") or "").strip(), "employees": to_num(r.get("employees")),
            "renewal_date": read_date(r.get("renewal_date"), order), "health": (r.get("health") or "").strip(),
            "churn_risk_col": (r.get("churn_risk") or "").strip(),
        }
    dups = [k for k, n in dup.items() if k and n > 1]
    if dups:
        notes.append(f"{len(dups)} account ID(s) appear more than once; the first row is used: "
                     + ", ".join(sorted(dups, key=natural_key)[:10]))
    odd = sorted({a["health"] for a in accts.values() if a["health"] and a["health"].lower() not in RED
                  and a["health"].lower() not in ("green", "yellow", "amber", "healthy", "good", "ok", "medium", "low",
                                                  "low risk", "fine")})
    if odd:
        notes.append("health value(s) not read as red or healthy, so they trigger nothing: " + ", ".join(odd[:10]))
    return accts


# ----------------------------------------------------------------------------- the analysis

def headroom(a, catalog, cfg):
    out = {"products_not_owned": [], "product_headroom": 0.0, "seats_over": 0, "seats_unused": 0, "seat_use": None,
           "seat_headroom": None, "seat_price": None, "top_edition": "", "edition_headroom": 0.0}
    owned = {p.lower() for p in a["products"]}
    ed = a["edition"].lower()
    for p, eds in catalog.items():
        if a["customer"] and p.lower() in owned:
            continue
        hit = next((e for e in eds if e[0].lower() == ed and a["customer"]), None) or eds[0]
        out["products_not_owned"].append(p)
        out["product_headroom"] += hit[1] or 0
    lic, used = a["seats_licensed"], a["seats_used"]
    seat_price = None
    for p, eds in catalog.items():
        if p.lower() in owned:
            e = next((e for e in eds if e[0].lower() == ed and e[2] is not None), None)
            if e:
                seat_price = e[2]
                break
    if seat_price is None:
        seat_price = cfg["seat_price"]
    out["seat_price"] = seat_price
    if a["customer"] and lic and lic > 0 and used is not None:
        out["seat_use"] = round(used / lic, 4)
        if used > lic * cfg["seat_overuse_ratio"]:
            out["seats_over"] = int(round(used - lic))
        if used < lic:
            out["seats_unused"] = int(round(lic - used))
        out["seat_headroom"] = round(out["seats_over"] * seat_price, 2) if seat_price is not None else None
    if a["customer"] and ed:
        tops = []
        for p, eds in catalog.items():
            if p.lower() not in owned:
                continue
            cur = next((e for e in eds if e[0].lower() == ed), None)
            top = eds[-1]
            if cur and top[0].lower() != ed and cur[1] is not None and top[1] is not None:
                out["edition_headroom"] += top[1] - cur[1]
                tops.append(top[0])
        out["top_edition"] = ", ".join(sorted(set(tops), key=natural_key))
    out["product_headroom"] = round(out["product_headroom"], 2)
    out["edition_headroom"] = round(out["edition_headroom"], 2)
    out["total"] = round(out["product_headroom"] + (out["seat_headroom"] or 0) + out["edition_headroom"], 2)
    return out


def read_signals(rows, order, accts, cfg, as_of, notes, inj):
    by = defaultdict(list)
    unmatched, future, undated, expired = Counter(), 0, 0, []
    for i, r in enumerate(rows):
        aid = (r.get("account_id") or "").strip()
        note = r.get("note", "") or ""
        if INSTRUCTION.search(note) or HIDDEN.search(note) or INSTRUCTION.search(r.get("value", "") or ""):
            inj.append({"where": f"signals row {r['_row']}", "account": aid,
                        "why": "hidden characters" if HIDDEN.search(note) else "text that reads like an instruction"})
        if aid not in accts:
            unmatched[aid or "(blank)"] += 1
            continue
        t = signal_type(r.get("type"), cfg)
        d = read_date(r.get("date"), order)
        s = {"account": aid, "type": t, "raw_type": r.get("type", ""), "date": d, "value": (r.get("value") or "").strip(),
             "source": r.get("source", ""), "note": note, "row": r["_row"]}
        if d is None:
            undated += 1
            s["state"] = "undated"
        elif d > as_of:
            future += 1
            s["state"] = "future"
        else:
            age = (as_of - d).days
            s["age"] = age
            window = cfg["intent_days"] if t == "intent" else cfg["signal_days"]
            if age > window:
                s["state"] = "expired"
                if t == "intent":
                    expired.append(s)
            else:
                s["state"] = "fresh"
        by[aid].append(s)
    for aid in by:
        by[aid].sort(key=lambda s: (s["date"] or dt.date.min, s["type"], s["value"].lower(), s["source"], s["note"]))
    if unmatched:
        notes.append(f"{sum(unmatched.values())} signal(s) name no account in the accounts file and were not read: "
                     + ", ".join(f"{k} ({n})" for k, n in sorted(unmatched.items(), key=lambda x: natural_key(x[0]))[:10]))
    if undated:
        notes.append(f"{undated} signal(s) have no readable date, so they switch on nothing")
    if future:
        notes.append(f"{future} signal(s) are dated after the as-of date, so they switch on nothing")
    return by, expired


def read_contacts(rows, order, accts, cfg, notes):
    by = defaultdict(list)
    unmatched = 0
    for r in rows:
        aid = (r.get("account_id") or "").strip()
        if aid not in accts:
            unmatched += 1
            continue
        name = (r.get("name") or "").strip()
        if not name:
            continue
        by[aid].append({"name": name, "title": (r.get("title") or "").strip(), "role": contact_role(r.get("role"), cfg),
                        "last": read_date(r.get("last_engaged_date"), order), "row": r["_row"]})
    if unmatched:
        notes.append(f"{unmatched} contact(s) name no account in the accounts file and were not read")
    return by


def read_holds(rows, order, accts, cfg, as_of, notes):
    active, expired, unreadable = defaultdict(list), 0, 0
    unknown = Counter()
    for r in rows:
        aid = (r.get("account_id") or "").strip()
        if aid not in accts:
            continue
        reason = hold_reason(r.get("reason"), cfg)
        if reason not in HOLD_REASONS:
            unknown[reason] += 1
        raw = (r.get("until") or "").strip()
        until = read_date(raw, order)
        if raw and until is None:
            unreadable += 1
        if until is not None and until < as_of:
            expired += 1
            continue
        active[aid].append({"reason": reason, "until": until.isoformat() if until else ("" if not raw else raw)})
    for aid in active:
        active[aid].sort(key=lambda h: (h["reason"], h["until"]))
    if unknown:
        notes.append("hold reason(s) not among the standard ones, read as holds anyway: "
                     + ", ".join(f"{k} ({n})" for k, n in sorted(unknown.items())) + ". Map them with hold_reasons.")
    if unreadable:
        notes.append(f"{unreadable} hold(s) have an until date that can't be read, so they stay active")
    if expired:
        notes.append(f"{expired} hold(s) ended before the as-of date and no longer block a play")
    return active


def pick_contact(cands, cfg, as_of, prefer_name=""):
    """(contact, why, flags)."""
    flags = []
    if not cands:
        if prefer_name:
            return {"name": prefer_name, "title": "", "role": "champion", "last": None}, \
                "the former champion named in the job-change signal (not in the contacts file)", ["no_economic_buyer_known"]
        return None, "no contact on file", ["no_contact"]
    ebs = [c for c in cands if c["role"] == "economic_buyer"]
    if not ebs:
        flags.append("no_economic_buyer_known")

    def recency(c):
        return (-(c["last"].toordinal()) if c["last"] else 0, natural_key(c["name"]))

    def days(c):
        return (as_of - c["last"]).days if c["last"] else None

    eng_eb = sorted((c for c in ebs if c["last"] and 0 <= (as_of - c["last"]).days <= cfg["eb_engaged_days"]), key=recency)
    if ebs and not eng_eb:
        flags.append("economic_buyer_not_engaged")
    if prefer_name:
        hit = next((c for c in cands if c["name"].strip().lower() == prefer_name.strip().lower()), None)
        if hit:
            return hit, "the former champion named in the job-change signal" + (
                f", engaged {days(hit)} days ago" if days(hit) is not None else ""), flags
    for rule in cfg["contact_order"]:
        if rule == "economic_buyer" and eng_eb:
            c = eng_eb[0]
            return c, f"economic buyer, engaged {days(c)} days ago", flags
        if rule == "champion":
            ch = sorted((c for c in cands if c["role"] == "champion"), key=recency)
            if ch:
                c = ch[0]
                lead = "no economic buyer on file" if not ebs else f"economic buyer not engaged in {cfg['eb_engaged_days']} days"
                return c, f"champion ({lead})" + (f", engaged {days(c)} days ago" if days(c) is not None else ""), flags
        if rule == "recent":
            c = sorted(cands, key=recency)[0]
            return c, f"most recently engaged contact ({c['role'].replace('_', ' ')})" + (
                f", engaged {days(c)} days ago" if days(c) is not None else ", never engaged"), flags
    c = sorted(cands, key=recency)[0]
    return c, "most recently engaged contact", flags


def driver_text(key, value="", thr="", when="", ccy=""):
    w = f", {when} days ago" if when != "" else ""
    return DRIVER_WORDS[key].format(value=value, thr=thr, when=w)


def decide(a, sigs, conts, holds, hr, cfg, as_of, ccy):
    W = cfg["weights"]
    fresh = [s for s in sigs if s["state"] == "fresh"]
    latest = {}
    for s in fresh:                       # the most recent fresh signal of each type
        latest[s["type"]] = s
    thr = cfg["pqa_usage_threshold"]
    usage_q = None
    if thr is not None:
        q = [s for s in fresh if s["type"] == "usage" and to_num(s["value"]) is not None and to_num(s["value"]) >= thr]
        usage_q = q[-1] if q else None
    drivers = []                          # (points, key, text)

    def add(key, value="", when="", t=""):
        drivers.append((W[key], key, driver_text(key, value, t, when, ccy)))
    protect, trigger = [], []
    if a["customer"]:
        if "churn_risk" in latest:
            add("churn_risk", when=latest["churn_risk"]["age"])
            protect.append("churn_risk")
        if a["health"].lower() in RED or a["churn_risk_col"].lower() in RISK_HIGH:
            add("health_red", value=a["health"] or f"churn risk {a['churn_risk_col']}")
            protect.append("health_red")
        if "support_escalation" in latest:
            add("support_escalation", when=latest["support_escalation"]["age"])
            protect.append("support_escalation")
        if hr["seat_use"] is not None and hr["seat_use"] < cfg["low_seat_use"]:
            add("low_seat_use", value=f"{hr['seat_use']:.0%}")
            protect.append("low_seat_use")
        if "hand_raise" in latest:
            add("hand_raise", when=latest["hand_raise"]["age"])
            trigger.append("hand_raise")
        if usage_q:
            add("usage_pqa", value=usage_q["value"], when=usage_q["age"], t=num(thr))
            trigger.append("usage_pqa")
        if hr["seats_over"] > 0:
            add("seat_overuse", value=hr["seats_over"], t=num(a["seats_licensed"]))
            trigger.append("seat_overuse")
        if "job_change" in latest:
            add("job_change", value=latest["job_change"]["value"] or "(unnamed)", when=latest["job_change"]["age"])
    else:
        if "hand_raise" in latest:
            add("hand_raise", when=latest["hand_raise"]["age"])
            trigger.append("hand_raise")
        if usage_q:
            add("usage_pqa", value=usage_q["value"], when=usage_q["age"], t=num(thr))
            trigger.append("usage_pqa")
        if "job_change" in latest:
            add("job_change", value=latest["job_change"]["value"] or "(unnamed)", when=latest["job_change"]["age"])
            trigger.append("job_change")
    if "intent" in latest:
        add("intent", when=latest["intent"]["age"])
    if "hiring" in latest:
        add("hiring", when=latest["hiring"]["age"])
    if hr["total"] > 0:
        pts = min(cfg["headroom_points_max"], int(hr["total"] // cfg["headroom_point"]))
        drivers.append((pts, "headroom", driver_text("headroom", fmt_money(hr["total"], ccy))))
    play, reason = "none", ""
    if holds:
        reason = "held: " + ", ".join(h["reason"] + (f" until {h['until']}" if h["until"] else "") for h in holds)
    elif protect:
        play = "protect"
        if a["renewal_date"] is not None and 0 <= (a["renewal_date"] - as_of).days <= cfg["renewal_days"]:
            add("renewal_soon", value=(a["renewal_date"] - as_of).days)
    elif trigger:
        play = "expand" if a["customer"] else "new-logo"
    else:
        if fresh and all(s["type"] in ("intent", "hiring", "other") for s in fresh) and any(
                s["type"] in ("intent", "hiring") for s in fresh):
            reason = "intent only: third-party intent or hiring never starts a play"
        elif any(s["type"] == "usage" for s in fresh) and thr is None:
            reason = "usage signal, but no PQA threshold is set"
        elif any(s["type"] == "usage" for s in fresh):
            reason = "usage below the PQA threshold"
        elif fresh and all(s["type"] == "other" for s in fresh):
            reason = "only signals of type other: listed, nothing else"
        elif a["customer"] and "job_change" in latest:
            reason = "former champion joined a customer: a driver, not a trigger"
        elif a["customer"] and hr["total"] > 0:
            reason = "headroom, no first-party signal"
        elif any(s["state"] == "expired" and s["type"] == "intent" for s in sigs) and not fresh:
            reason = f"intent older than {cfg['intent_days']} days: expired"
        else:
            reason = "no signal"
    # only the drivers that belong to the chosen play count toward its points
    if play == "protect":
        keep = set(protect) | {"renewal_soon", "headroom"}
    elif play in ("expand", "new-logo"):
        keep = set(trigger) | {"intent", "hiring", "headroom", "job_change"}
    else:
        keep = set()
    used = sorted((d for d in drivers if d[1] in keep and d[0] > 0), key=lambda d: (-d[0], d[1]))
    score = sum(d[0] for d in used)
    bands = cfg["priority_bands"]
    priority = "" if play == "none" else "high" if score >= bands["high"] else "medium" if score >= bands["medium"] else "low"
    prefer = latest["job_change"]["value"] if play == "new-logo" and trigger == ["job_change"] else ""
    contact, why, cflags = (None, "", [])
    if play != "none":
        contact, why, cflags = pick_contact(conts, cfg, as_of, prefer)
    return {"play": play, "reason": reason, "score": score, "priority": priority,
            "drivers": [d[2] for d in used[:cfg["drivers_shown"]]], "all_drivers": [d[1] for d in used],
            "trigger": trigger, "protect": protect, "contact": contact, "contact_why": why, "contact_flags": cflags,
            "fresh_types": sorted({s["type"] for s in fresh}), "had_trigger_or_risk": bool(trigger or protect)}


def hash_key(seed, aid):
    return hashlib.sha256(f"{seed}|{aid}".encode("utf-8")).hexdigest()


def book_band(median_arr, cfg):
    if median_arr is None:
        return None
    for b in cfg["book_bands"]:
        lo, hi = b["min_acv"], b.get("max_acv")
        if median_arr >= lo and (hi is None or median_arr < hi):
            return b
    return None


def analyse(accts, catalog, signals, contacts, holds, cfg, as_of, ccy, notes):
    rows, hrows, held, decisions = [], [], [], {}
    for aid, a in accts.items():
        hr = headroom(a, catalog, cfg)
        d = decide(a, signals.get(aid, []), contacts.get(aid, []), holds.get(aid, []), hr, cfg, as_of, ccy)
        decisions[aid] = (a, hr, d)
        hrows.append({"account_id": aid, "account": a["account"], "owner": a["owner"], "is_customer": "yes" if a["customer"] else "no",
                      "products_not_owned": "; ".join(hr["products_not_owned"]), "product_headroom": num(hr["product_headroom"]),
                      "seats_licensed": num(a["seats_licensed"]),
                      "seats_used": num(a["seats_used"]),
                      "seat_use": "" if hr["seat_use"] is None else hr["seat_use"], "seats_over": hr["seats_over"],
                      "seats_unused": hr["seats_unused"], "seat_price": num(hr["seat_price"]),
                      "seat_headroom": num(hr["seat_headroom"]), "edition": a["edition"],
                      "top_edition": hr["top_edition"], "edition_headroom": num(hr["edition_headroom"]), "total_headroom": num(hr["total"])})
        if holds.get(aid):
            held.append({"account_id": aid, "account": a["account"], "owner": a["owner"],
                         "reasons": "; ".join(h["reason"] for h in holds[aid]),
                         "until": "; ".join(h["until"] or "(no end date)" for h in holds[aid]),
                         "would_have_played": ", ".join(d["protect"] or d["trigger"]) or "",
                         "at_risk": "yes" if d["protect"] else "",
                         "note": "at-risk signal: tell the holder" if d["protect"] else ""})
    # capacity: protect first, then by points, ARR, account id
    played = [aid for aid, (_a, _h, d) in decisions.items() if d["play"] != "none"]

    def rank_key(aid):
        a, _h, d = decisions[aid]
        return (-d["score"], -(a["arr"] or 0), natural_key(aid))

    def queue_key(aid):
        return (0 if decisions[aid][2]["play"] == "protect" else 1,) + tuple(rank_key(aid))
    by_owner = defaultdict(list)
    for aid in played:
        by_owner[decisions[aid][0]["owner"]].append(aid)
    status, slot = {}, {}
    for owner, ids in by_owner.items():
        for i, aid in enumerate(sorted(ids, key=queue_key)):
            week = i // cfg["plays_per_rep_week"]
            status[aid] = "this week" if week == 0 else f"deferred to week {week + 1}"
            slot[aid] = i + 1
    # holdout: expand and new-logo plays, split within each owner's book by hash
    holdout = {}
    for owner, ids in by_owner.items():
        cand = sorted((aid for aid in ids if decisions[aid][2]["play"] in ("expand", "new-logo")),
                      key=lambda x: hash_key(cfg["holdout_seed"], x))
        n_ctrl = int(len(cand) * cfg["holdout_share"])   # rounded down: the extra play goes to treatment
        for i, aid in enumerate(cand):
            holdout[aid] = "control" if i < n_ctrl else "treatment"
    ranked = sorted(accts, key=lambda aid: (decisions[aid][2]["play"] == "none",) + tuple(rank_key(aid)))
    for rank, aid in enumerate(ranked, 1):
        a, hr, d = decisions[aid]
        c = d["contact"]
        rows.append({
            "rank": rank if d["play"] != "none" else "", "account_id": aid, "account": a["account"], "owner": a["owner"],
            "segment": a["segment"], "is_customer": "yes" if a["customer"] else "no",
            "arr": num(a["arr"]), "play": d["play"], "priority": d["priority"],
            "points": d["score"] if d["play"] != "none" else "", "drivers": "; ".join(d["drivers"]),
            "contact": c["name"] if c else "", "contact_title": c["title"] if c else "",
            "contact_role": c["role"] if c else "", "contact_why": d["contact_why"],
            "contact_flags": ", ".join(d["contact_flags"]), "status": status.get(aid, ""),
            "holdout_group": holdout.get(aid, ""), "total_headroom": num(hr["total"]), "reason_no_play": d["reason"],
        })
    return rows, hrows, held, decisions, status, holdout, by_owner


def capacity_rows(accts, decisions, status, by_owner, cfg):
    out = []
    owners = sorted({a["owner"] for a in accts.values()}, key=natural_key)
    for o in owners:
        mine = [a for a in accts.values() if a["owner"] == o]
        arrs = sorted(a["arr"] for a in mine if a["customer"] and a["arr"])
        med = statistics.median(arrs) if arrs else None
        band = book_band(med, cfg)
        n = len(mine)
        plays = by_owner.get(o, [])
        this_week = sum(1 for aid in plays if status[aid] == "this week")
        flag = ""
        if band and not (band["min_accounts"] <= n <= band["max_accounts"]):
            flag = "below range" if n < band["min_accounts"] else "above range"
        out.append({"owner": o, "accounts": n, "customers": sum(1 for a in mine if a["customer"]),
                    "median_customer_arr": num(med),
                    "acv_band": band["name"] if band else ("" if med is None else "no range for this ACV"),
                    "range": f"{band['min_accounts']}-{band['max_accounts']}" if band else "",
                    "book_flag": flag, "plays": len(plays), "this_week": this_week, "deferred": len(plays) - this_week,
                    "weekly_cap": cfg["plays_per_rep_week"]})
    return out


# ----------------------------------------------------------------------------- findings

def finding(fid, severity, text, metric, definition, value, threshold, source, evidence):
    return {"id": fid, "severity": severity, "text": text, "metric": metric, "definition": definition,
            "value": value, "threshold": threshold, "source": source, "evidence": evidence}


def build_findings(accts, decisions, held, cap, expired_intent, signals, cfg, inj, idle_set):
    F = []
    D = {aid: d for aid, (_a, _h, d) in decisions.items()}
    A = {aid: a for aid, (a, _h, _d) in decisions.items()}
    H = {aid: h for aid, (_a, h, _d) in decisions.items()}
    held_ids = {h["account_id"] for h in held}

    def ids(pred):
        return sorted((aid for aid in accts if pred(aid)), key=natural_key)
    prot = ids(lambda x: D[x]["play"] == "protect")
    if prot:
        with_hr = [x for x in prot if H[x]["total"] > 0 or D[x]["trigger"]]
        F.append(finding("AP-PRO-1", "high", f"{len(prot)} customer(s) take the protect play: churn risk, a red health "
                         f"value or low seat use ({len(with_hr)} of them also have headroom or an expand trigger; "
                         "protect comes first)", "product-adoption-depth",
                         "customers with a churn-risk or support-escalation signal, red health, or seat use below "
                         f"{cfg['low_seat_use']:.0%}", len(prot), f"seat use {cfg['low_seat_use']:.0%}", SOURCES["decision"], prot))
    hrisk = ids(lambda x: x in held_ids and D[x]["protect"])
    if hrisk:
        F.append(finding("AP-HLD-2", "high", f"{len(hrisk)} at-risk customer(s) under a hold: no play, but the holder needs "
                         "to hear about the risk", "", "held customers with a protect trigger", len(hrisk), "0",
                         SOURCES["holds"], hrisk))
    nocon = ids(lambda x: D[x]["play"] != "none" and "no_contact" in D[x]["contact_flags"])
    if nocon:
        F.append(finding("AP-CON-2", "high", f"{len(nocon)} play(s) with no contact on file: find one before the play "
                         "can start", "economic-buyer-coverage", "plays with no contact in the contacts file", len(nocon),
                         "0", SOURCES["contacts"], nocon))
    noeb = ids(lambda x: D[x]["play"] != "none" and "no_contact" not in D[x]["contact_flags"] and (
        "no_economic_buyer_known" in D[x]["contact_flags"] or "economic_buyer_not_engaged" in D[x]["contact_flags"]))
    if noeb:
        F.append(finding("AP-CON-1", "medium", f"{len(noeb)} play(s) with no economic buyer on file or none engaged in "
                         f"{cfg['eb_engaged_days']} days: the play goes to the champion or the last contact",
                         "economic-buyer-coverage", "plays whose account has no economic buyer engaged within the window",
                         len(noeb), cfg["eb_engaged_days"], SOURCES["contacts"], noeb))
    usage_any = ids(lambda x: any(s["type"] == "usage" and s["state"] == "fresh" for s in signals.get(x, [])))
    if usage_any and cfg["pqa_usage_threshold"] is None:
        F.append(finding("AP-PQA-1", "medium", f"{len(usage_any)} account(s) have usage signals but no PQA threshold is "
                         "set, so usage starts no play: agree the threshold with product, marketing and sales, then set "
                         "pqa_usage_threshold", "pqa-to-opportunity-rate", "accounts with fresh usage signals while no "
                         "PQA usage threshold is configured", len(usage_any), "a configured threshold", SOURCES["signals"],
                         usage_any))
    over = [r for r in cap if r["deferred"]]
    if over:
        n = sum(r["deferred"] for r in over)
        F.append(finding("AP-CAP-1", "medium", f"{len(over)} rep(s) have more plays than the weekly cap of "
                         f"{cfg['plays_per_rep_week']}: {n} play(s) deferred to a later week", "plays-per-rep-week",
                         "plays per owner against the weekly cap", max(r["plays"] for r in over), cfg["plays_per_rep_week"],
                         SOURCES["capacity"], [r["owner"] for r in over]))
    idle = ids(lambda x: A[x]["customer"] and D[x]["play"] == "none" and x not in held_ids and x in idle_set)
    if idle:
        F.append(finding("AP-IDL-1", "medium", f"{len(idle)} customer(s) with no play, no hold and no contact engaged in "
                         f"{cfg['idle_days']} days", "idle-owned-account-rate", "customers with no play, no hold and no "
                         "contact engaged within the idle window", len(idle), cfg["idle_days"], SOURCES["idle"], idle))
    hdr = ids(lambda x: A[x]["customer"] and D[x]["play"] == "none" and x not in held_ids and H[x]["total"] > 0
              and not D[x]["had_trigger_or_risk"])
    if hdr:
        F.append(finding("AP-HDR-1", "review", f"{len(hdr)} customer(s) with headroom but no first-party signal: no play; "
                         "a question for the owner, not a pitch", "expansion-headroom", "customers with headroom on any "
                         "axis and no hand-raise, qualifying usage or seat over-use", len(hdr), "review each",
                         SOURCES["decision"], hdr))
    intent = ids(lambda x: D[x]["reason"].startswith("intent only"))
    if intent:
        F.append(finding("AP-INT-1", "review", f"{len(intent)} account(s) with third-party intent or hiring signals only: "
                         "no play until a first-party signal arrives", "intent-only-account-rate", "accounts whose only "
                         "fresh signals are intent or hiring", len(intent), "0", SOURCES["signals"], intent))
    if expired_intent:
        acc = sorted({s["account"] for s in expired_intent}, key=natural_key)
        F.append(finding("AP-INT-2", "review", f"{len(expired_intent)} intent signal(s) older than {cfg['intent_days']} days "
                         "were ignored", "", "intent signals past the intent window", len(expired_intent),
                         cfg["intent_days"], SOURCES["signals"], acc))
    hld = ids(lambda x: x in held_ids and D[x]["had_trigger_or_risk"])
    if hld:
        F.append(finding("AP-HLD-1", "review", f"{len(hld)} account(s) with a trigger are held: no play, listed with the "
                         "reason in held.csv", "", "held accounts that would otherwise take a play", len(hld), "review each",
                         SOURCES["holds"], hld))
    jobs = ids(lambda x: D[x]["play"] == "new-logo" and "job_change" in D[x]["trigger"])
    if jobs:
        F.append(finding("AP-JOB-1", "review", f"{len(jobs)} new-logo play(s) rest on a former champion's job change: "
                         "medium weight, the evidence for this play is vendor data", "", "new-logo plays triggered by a "
                         "champion job change", len(jobs), "review each", SOURCES["signals"], jobs))
    books = [r for r in cap if r["book_flag"]]
    if books:
        F.append(finding("AP-CAP-2", "review", f"{len(books)} rep(s) hold a book outside the accounts-per-rep range for "
                         "their ACV band: " + "; ".join(f"{r['owner']} {r['accounts']} accounts, {r['acv_band']} "
                                                        f"range {r['range']}" for r in books),
                         "accounts-per-rep", "accounts owned per rep against the range for the median customer ARR",
                         len(books), "inside the range", SOURCES["capacity"], [r["owner"] for r in books]))
    if inj:
        F.append(finding("AP-SEC-1", "review", f"{len(inj)} cell(s) hold hidden characters or text that reads like an "
                         "instruction: read as data, never followed", "", "notes or names with instruction-like text",
                         len(inj), "0", SOURCES["signals"], sorted({i["account"] for i in inj}, key=natural_key)))
    order = {"high": 0, "medium": 1, "review": 2}
    F.sort(key=lambda f: (order[f["severity"]], f["id"]))
    return F


# ----------------------------------------------------------------------------- report

def write_report(out, rows, hrows, held, cap, findings, cfg, as_of, notes, ccy, holdout, n_signals, inj):
    played = [r for r in rows if r["play"] != "none"]
    count = Counter(r["play"] for r in rows)
    L = [f"# Account plays, as of {as_of.isoformat()}", "",
         f"{len(rows)} accounts ({sum(1 for r in rows if r['is_customer'] == 'yes')} customers), {n_signals} signals. "
         f"Plays: {count.get('protect', 0)} protect, {count.get('expand', 0)} expand, {count.get('new-logo', 0)} new-logo; "
         f"{count.get('none', 0)} accounts with no play ({len(held)} held).", "",
         "The order: a hold stops everything; protect comes before expand; a play needs a first-party trigger "
         "(hand-raise, usage at or above the PQA threshold, seat over-use, churn or support signal, or a former "
         "champion at a non-customer). Headroom and intent rank a play but never start one. Nothing here was written "
         "to a CRM and nobody was contacted.", "", "## Findings", ""]
    if not findings:
        L.append("- None.")
    for f in findings:
        ev = ", ".join(f["evidence"][:10]) + (f", and {len(f['evidence']) - 10} more" if len(f["evidence"]) > 10 else "")
        L.append(f"- **{f['severity'].upper()} {f['id']}**: {f['text']}. Threshold: {f['threshold']} ({f['source']})."
                 + (f" Accounts: {ev}." if ev else ""))
    L += ["", "## Plays this week", ""]
    owners = sorted({r["owner"] for r in played}, key=natural_key)
    if not owners:
        L.append("- None.")
    for o in owners:
        mine = [r for r in played if r["owner"] == o and r["status"] == "this week"]
        mine.sort(key=lambda r: (0 if r["play"] == "protect" else 1, int(r["rank"])))
        L += [f"### {o}", "", "| # | Account | Play | Priority | Why | Contact | Holdout |", "|---:|---|---|---|---|---|---|"]
        for r in mine:
            con = f"{r['contact']} ({r['contact_why']})" if r["contact"] else "none on file"
            L.append(f"| {r['rank']} | {r['account']} ({r['account_id']}) | {r['play']} | {r['priority']} | "
                     f"{r['drivers']} | {con} | {r['holdout_group'] or '-'} |")
        L.append("")
    deferred = [r for r in played if r["status"].startswith("deferred")]
    if deferred:
        L += ["## Deferred by the weekly cap", ""]
        for r in sorted(deferred, key=lambda r: int(r["rank"])):
            L.append(f"- {r['account']} ({r['account_id']}, {r['owner']}): {r['play']}, {r['status']}")
        L.append("")
    L += ["## Held", ""]
    if not held:
        L.append("- None.")
    for h in held:
        L.append(f"- {h['account']} ({h['account_id']}, {h['owner']}): {h['reasons']} until {h['until']}"
                 + (f"; would have taken a play on {h['would_have_played']}" if h["would_have_played"] else "")
                 + (". At risk: tell the holder." if h["at_risk"] else "."))
    L += ["", "## No play, by reason", ""]
    reasons = Counter(re.sub(r":.*", "", r["reason_no_play"]) if r["reason_no_play"].startswith("held") else r["reason_no_play"]
                      for r in rows if r["play"] == "none")
    for k, n in sorted(reasons.items(), key=lambda x: (-x[1], x[0])):
        L.append(f"- {k}: {n}")
    tot = {k: round(sum(float(h[k] or 0) for h in hrows if h["is_customer"] == "yes"), 2)
           for k in ("product_headroom", "seat_headroom", "edition_headroom", "total_headroom")}
    L += ["", "## Headroom at customers, by axis", "",
          "| Products not owned | Seat over-use | Edition gap | Total |", "|---:|---:|---:|---:|",
          f"| {fmt_money(tot['product_headroom'], ccy)} | {fmt_money(tot['seat_headroom'], ccy)} | "
          f"{fmt_money(tot['edition_headroom'], ccy)} | {fmt_money(tot['total_headroom'], ccy)} |", "",
          "List prices from the catalog. Headroom sizes a conversation; it is not a forecast.", "",
          "## Capacity", "", "| Owner | Accounts | Median customer ARR | ACV band | Range | Book | Plays | This week | Deferred |",
          "|---|---:|---:|---|---|---|---:|---:|---:|"]
    for r in cap:
        L.append(f"| {r['owner']} | {r['accounts']} | {fmt_money(float(r['median_customer_arr']) if r['median_customer_arr'] else None, ccy)} | {r['acv_band']} | "
                 f"{r['range']} | {r['book_flag'] or 'ok'} | {r['plays']} | {r['this_week']} | {r['deferred']} |")
    ctrl = sum(1 for v in holdout.values() if v == "control")
    L += ["", "## Measuring it", "",
          f"`holdout.csv` proposes a split of the {len(holdout)} expand and new-logo plays within each owner's book: "
          f"{ctrl} control, {len(holdout) - ctrl} treatment (the Holdout column above). If you adopt it, give reps the "
          "list for the treatment accounts only; they work the control accounts on their own judgement, as before. "
          "Protect plays are never held out. Compare bookings per account "
          "between the groups after one full sales cycle (LinkedIn's paper puts it at 3-6 months). A list nobody opens "
          "moves nothing: LinkedIn reports its effect only for reps who viewed the scores.", ""]
    if inj:
        L += ["## Read as data only", ""]
        for i in inj:
            L.append(f"- {i['where']} ({i['account']}): {i['why']}. Nothing in it was followed.")
        L.append("")
    L += ["## Data notes", ""] + ([f"- {n}" for n in notes] or ["- None."])
    L += ["", "## Files", "", "- `plays.csv`: one row per account: play, priority, drivers, contact and why, status, "
          "reason for no play", "- `headroom.csv`: headroom on each axis per account", "- `held.csv`: held accounts and why",
          "- `capacity.csv`: plays and book size per owner", "- `holdout.csv`: the proposed control and treatment split",
          "- `proposals.csv`: this week's plays for a person to approve (never written by this skill)",
          "- `account_plays_summary.json`: findings with id, severity, metric, definition, value, threshold, source and "
          "accounts; and the metrics block", ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(NAMES.text("\n".join(L)))


# ----------------------------------------------------------------------------- prep

def prep(args):
    files = {k: p for k, p in (("accounts", args.accounts), ("catalog", args.catalog), ("signals", args.signals),
                               ("contacts", args.contacts), ("holds", args.holds)) if p}
    prof, proposed = {}, {}
    for k, path in files.items():      # one file at a time: the same header means different things per file
        pk, pp = rl.profile({k: path}, ALIASES[k], LABELS)
        prof.update(pk)
        proposed.update(pp)
    proposal, confirm = {}, []
    if proposed:
        proposal["columns"] = proposed
    sv = prof.get("signals", {}).get("values", {}).get("type", {})
    if sv:
        guess = {v: signal_type(v, DEFAULTS) for v in sv}
        proposal["signal_types"] = guess
        odd = [v for v, t in guess.items() if t == "other" and norm_word(v) != "other"]
        if odd:
            confirm.append("what these signal types mean (usage, hand_raise, intent, job_change, hiring, churn_risk, "
                           "support_escalation or other): " + ", ".join(odd))
    rv = prof.get("contacts", {}).get("values", {}).get("role", {})
    if rv:
        proposal["contact_roles"] = {v: contact_role(v, DEFAULTS) for v in rv}
        odd = [v for v, t in proposal["contact_roles"].items() if t == "other" and norm_word(v) != "other"]
        if odd:
            confirm.append("which contact roles are the economic buyer or the champion: " + ", ".join(odd))
    hv = prof.get("holds", {}).get("values", {}).get("reason", {})
    if hv:
        proposal["hold_reasons"] = {v: hold_reason(v, DEFAULTS) for v in hv}
    proposal["pqa_usage_threshold"] = None
    confirm.append("the PQA usage threshold (`pqa_usage_threshold`), in the unit of your usage signal's value: agree it "
                   "with product, marketing and sales; until it is set, usage starts no play")
    confirm.append("the weekly cap per rep (`plays_per_rep_week`, default 10) and the seat price if the catalog has none")
    confirm.append("which hold reasons apply; every hold blocks a play until its until date has passed")
    return rl.write_prep(args.out, SKILL, prof, proposal, confirm)


# ----------------------------------------------------------------------------- main

def run(args):
    global LABELS, NAMES
    cfg, LABELS = load_config(args.config)
    NAMES = rl.Names(LABELS.get("names") or {})
    os.makedirs(args.out, exist_ok=True)
    if args.prep:
        return prep(args)
    notes, inj = [], []
    data, cols, orders = load(args, cfg, notes)
    accts = build_accounts(data["accounts"], orders["accounts"], notes, inj)
    if not accts:
        raise InputError("no accounts with an ID in the accounts file")
    catalog = build_catalog(data["catalog"])
    if not catalog:
        notes.append("no catalog: product and edition headroom are not measured")
    if args.as_of:
        try:
            as_of = dt.date.fromisoformat(args.as_of)
        except ValueError:
            raise InputError("--as-of must be YYYY-MM-DD")
    else:
        dates = [read_date(r.get("date"), orders["signals"]) for r in data["signals"]]
        dates = [d for d in dates if d]
        as_of = max(dates) if dates else dt.date.today()
        notes.append(f"no --as-of: using {as_of.isoformat()}, the latest signal date")
    signals, expired = read_signals(data["signals"], orders["signals"], accts, cfg, as_of, notes, inj)
    contacts = read_contacts(data["contacts"], orders["contacts"], accts, cfg, notes)
    holds = read_holds(data["holds"], orders["holds"], accts, cfg, as_of, notes)
    if cfg["pqa_usage_threshold"] is None and any(s["type"] == "usage" for v in signals.values() for s in v):
        notes.append("pqa_usage_threshold is not set: usage signals are listed and start no play")
    if not args.contacts:
        notes.append("no contacts file: no play names a contact")
    if cfg["seat_price"] is None and catalog and not any(e[2] is not None for eds in catalog.values() for e in eds):
        notes.append("no seat price in the catalog or the config: seat over-use is counted in seats, not valued")
    ccy = ""
    idle_set = {aid for aid, a in accts.items() if a["customer"] and not any(
        c["last"] and 0 <= (as_of - c["last"]).days <= cfg["idle_days"] for c in contacts.get(aid, []))}
    rows, hrows, held, decisions, status, holdout, by_owner = analyse(accts, catalog, signals, contacts, holds, cfg,
                                                                      as_of, ccy, notes)
    cap = capacity_rows(accts, decisions, status, by_owner, cfg)
    findings = build_findings(accts, decisions, held, cap, expired, signals, cfg, inj, idle_set)
    write_csv(os.path.join(args.out, "plays.csv"), rows,
              ["rank", "account_id", "account", "owner", "segment", "is_customer", "arr", "play", "priority", "points",
               "drivers", "contact", "contact_title", "contact_role", "contact_why", "contact_flags", "status",
               "holdout_group", "total_headroom", "reason_no_play"])
    write_csv(os.path.join(args.out, "headroom.csv"), hrows, list(hrows[0]) if hrows else ["account_id"])
    write_csv(os.path.join(args.out, "held.csv"), held,
              ["account_id", "account", "owner", "reasons", "until", "would_have_played", "at_risk", "note"])
    write_csv(os.path.join(args.out, "capacity.csv"), cap,
              ["owner", "accounts", "customers", "median_customer_arr", "acv_band", "range", "book_flag", "plays",
               "this_week", "deferred", "weekly_cap"])
    hold_rows = [{"account_id": r["account_id"], "owner": r["owner"], "play": r["play"], "group": r["holdout_group"]}
                 for r in rows if r["holdout_group"]]
    hold_rows.sort(key=lambda r: (natural_key(r["owner"]), natural_key(r["account_id"])))
    write_csv(os.path.join(args.out, "holdout.csv"), hold_rows, ["account_id", "owner", "play", "group"])
    props = [{"account_id": r["account_id"], "account": r["account"], "owner": r["owner"], "play": r["play"],
              "priority": r["priority"], "contact": r["contact"], "why": r["drivers"], "approve": "",
              "note": "never written to a CRM; nobody is contacted by this skill: a person decides"}
             for r in rows if r["status"] == "this week"]
    for pr, r in zip(props, [r for r in rows if r["status"] == "this week"]):
        pr["holdout_group"] = r["holdout_group"]
    write_csv(os.path.join(args.out, "proposals.csv"), props,
              ["account_id", "account", "owner", "play", "priority", "contact", "why", "holdout_group", "approve", "note"])
    n_signals = sum(len(v) for v in signals.values())
    summary = {
        "skill": SKILL, "as_of": as_of.isoformat(), "accounts": len(accts),
        "customers": sum(1 for a in accts.values() if a["customer"]), "signals": n_signals,
        "plays": dict(sorted(Counter(r["play"] for r in rows).items())),
        "held": len(held), "this_week": sum(1 for r in rows if r["status"] == "this week"),
        "deferred": sum(1 for r in rows if r["status"].startswith("deferred")),
        "config_used": {k: cfg[k] for k in ("signal_days", "intent_days", "pqa_usage_threshold", "seat_overuse_ratio",
                                            "low_seat_use", "eb_engaged_days", "idle_days", "renewal_days",
                                            "plays_per_rep_week", "holdout_share")},
        "metrics": wiki_metrics(accts, decisions, cap, signals, held, cfg, idle_set),
        "findings": findings, "notes": notes,
    }
    with open(os.path.join(args.out, "account_plays_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    write_report(args.out, rows, hrows, held, cap, findings, cfg, as_of, notes, ccy, holdout, n_signals, inj)
    return {"ok": True, "out": args.out, "accounts": len(accts), "plays": summary["plays"], "findings": len(findings)}


def wiki_metrics(accts, decisions, cap, signals, held, cfg, idle_set):
    """The wiki metrics this skill measures, each None when its population is empty."""
    def ratio(n, d):
        return round(n / d, 4) if d else None
    held_ids = {h["account_id"] for h in held}
    cust = [aid for aid, a in accts.items() if a["customer"]]
    uses = sorted(decisions[aid][1]["seat_use"] for aid in cust if decisions[aid][1]["seat_use"] is not None)
    played = [aid for aid in accts if decisions[aid][2]["play"] != "none"]
    with_eb = [aid for aid in played if not ({"no_contact", "no_economic_buyer_known", "economic_buyer_not_engaged"}
                                             & set(decisions[aid][2]["contact_flags"]))]
    fresh_any = [aid for aid in accts if any(s["state"] == "fresh" for s in signals.get(aid, []))]
    intent_only = [aid for aid in fresh_any if decisions[aid][2]["reason"].startswith("intent only")]
    hsum = {k: round(sum(decisions[aid][1][k] or 0 for aid in cust), 2)
            for k in ("product_headroom", "seat_headroom", "edition_headroom", "total")}
    pqa = [aid for aid in accts if "usage_pqa" in decisions[aid][2]["trigger"]]
    return {
        "product_adoption_depth": {"median_seat_use": round(statistics.median(uses), 4) if uses else None,
                                   "customers_with_seat_data": len(uses),
                                   "share_below_low_seat_use": ratio(sum(1 for u in uses if u < cfg["low_seat_use"]), len(uses))},
        "expansion_headroom": {"products_not_owned": hsum["product_headroom"], "seat_over_use": hsum["seat_headroom"],
                               "edition_gap": hsum["edition_headroom"], "total": hsum["total"], "customers": len(cust)},
        "pqa_to_opportunity_rate": {"value": None, "pqa_accounts": len(pqa), "threshold": cfg["pqa_usage_threshold"],
                                    "note": "this skill counts accounts over the PQA threshold; the conversion to an "
                                            "opportunity needs opportunity data and is not measured here"},
        "idle_owned_account_rate": ratio(sum(1 for aid in cust if aid in idle_set and decisions[aid][2]["play"] == "none"
                                             and aid not in held_ids), len(cust)),
        "economic_buyer_coverage": ratio(len(with_eb), len(played)),
        "intent_only_account_rate": ratio(len(intent_only), len(fresh_any)),
        "plays_per_rep_week": {r["owner"]: r["this_week"] for r in cap if r["plays"]},
        "accounts_per_rep": {r["owner"]: {"accounts": r["accounts"], "band": r["acv_band"], "range": r["range"],
                                          "flag": r["book_flag"]} for r in cap},
    }


def _main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--accounts", required=True, help="accounts: customers and targets (CSV or XLSX)")
    p.add_argument("--catalog", help="product catalog: product, edition, list_price, seat_price")
    p.add_argument("--signals", help="signals: account_id, type, date, value, source, note")
    p.add_argument("--contacts", help="contacts: account_id, name, title, role, last_engaged_date")
    p.add_argument("--holds", help="holds: account_id, reason, until")
    p.add_argument("--config", help="config JSON")
    p.add_argument("--as-of", help="YYYY-MM-DD (default: the latest signal date)")
    p.add_argument("--prep", action="store_true", help="profile the files and propose a config; analyses nothing")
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
