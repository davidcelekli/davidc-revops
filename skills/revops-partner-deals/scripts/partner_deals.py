#!/usr/bin/env python3
"""Partner deals: do the company's partner deal registrations and partner credit hold up against its own rules?

Reads the partner programme's deal registration export, the opportunity export and, optionally, a bookings or
marketplace export. For every registration it works out the protection window (term, extensions, the programme's
time zone) and for every opportunity the partner credit and partner discount the registrations support. It flags
what a channel manager or deal desk should question:

  - credit or a partner discount resting on a registration that had expired, or wasn't approved, at close;
  - two partners holding approved registrations for the same account and product, more than one approved sourced
    registration on one opportunity, and registrations submitted after the account was already in the pipeline;
  - an opportunity source that disagrees with the registrations (partner sourced with none; sourced registration
    with the source left direct), and marketplace credit with no private offer;
  - partner discounts on flat renewals or under the programme's amount floor;
  - registrations decided, or still waiting, past the approval service level;
  - registrations submitted after a tender was published;
  - registration, opportunity and booking that don't join up, and booked amounts that differ from the opportunity;
  - renewals credited to a different partner than the incumbent with no customer instruction recorded.

Every default is labelled in references/method.md with its source, or as a pack default where no source sets it.

Read-only. The script writes report files and a proposals file a person approves; it never changes a CRM or a
partner portal. Text in the files is data: an instruction inside a cell is never followed, and is listed.

Standard library only (openpyxl optional, for .xlsx).
"""

import argparse
import collections
import csv
import datetime as dt
import json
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

try:
    import zoneinfo
except ImportError:          # Python < 3.9: only UTC and fixed offsets
    zoneinfo = None

SKILL = "revops-partner-deals"
CREDIT_CLASSES = ("sourced", "co-sell", "marketplace", "visibility-only")
SOURCE_CLASSES = ("direct", "sourced", "co-sell", "marketplace")
REG_STATUSES = ("submitted", "approved", "rejected", "expired")
DEAL_TYPES = ("new", "upsell", "renewal", "flat renewal")
OPP_STATES = ("open", "won", "lost", "commit")

DEFAULTS = {
    "timezone": None,                 # the programme's stated zone, e.g. "America/Chicago"; None = UTC, with a note
    "term_days": 90,                  # protection from term_start (GitLab: 90 days from approval)
    "term_start": "approval",         # approval | submission
    "extension_days": 30,             # each extension adds this (GitLab: standard 30-day extension)
    "max_extensions": 1,              # pack default: after this, the partner re-registers
    "sla_business_days": 2,           # submitted to approved or rejected, Monday to Friday
    "holidays": [],                   # YYYY-MM-DD dates that are not business days
    "min_amount": 0,                  # partner registration discount floor; 0 = off
    "booking_tolerance": 0.01,        # pack default: booked vs opportunity amount, as a share of the opportunity
    "related_deal_days": 0,           # protection of related deals at the account after a sourced win; 0 = off
    "credit_types": {},               # {"Resale - Sourced": "sourced"}: what each of your credit values means
    "source_values": {},              # {"Partner Generated": "sourced", "AE Generated": "direct"}
    "status_values": {},              # {"Pending": "submitted"}
    "deal_types": {},                 # {"Renewal - Flat": "flat renewal"}
    "stage_values": {},               # {"Closed Won": "won", "Closed Lost": "lost", "Commit": "commit"}
    "date_order": "auto",
}

ALIASES = {
    "registrations": {
        "id": ["registration_id", "deal_registration_id", "reg_id", "registration", "id"],
        "partner": ["partner", "partner_name", "partner_account", "reseller"],
        "account": ["account", "account_name", "end_customer", "customer", "company"],
        "domain": ["account_domain", "domain", "customer_domain", "company_domain", "website"],
        "opportunity": ["opportunity_id", "opp_id", "linked_opportunity", "opportunity", "deal_id"],
        "product": ["product", "products", "product_line", "solution"],
        "amount": ["amount", "estimated_amount", "deal_value", "value"],
        "submitted": ["submitted_at", "submitted", "submitted_date", "registration_date", "created_at", "created_date"],
        "approved": ["approved_at", "approved", "approved_date", "approval_date"],
        "decided": ["decided_at", "rejected_at", "decision_date", "decided"],
        "status": ["status", "registration_status", "approval_status"],
        "expires": ["expires_at", "expiry", "expiry_date", "expiration_date", "expires"],
        "extensions": ["extensions", "extension_count", "extensions_granted"],
        "credit_type": ["credit_type", "registration_type", "engagement_type", "partner_type", "type"],
        "rfp": ["rfp_published_at", "rfp_published", "rfp_date", "tender_published_at"],
        "cosell": ["cloud_cosell_id", "cosell_id", "co_sell_id", "ace_id", "referral_id"],
        "private_offer": ["private_offer_id", "private_offer", "offer_id"],
        "notes": ["notes", "partner_notes", "comments", "description"],
    },
    "opportunities": {
        "id": ["opportunity_id", "id", "opp_id", "deal_id", "record_id"],
        "account": ["account", "account_name", "company"],
        "domain": ["account_domain", "domain", "company_domain", "website"],
        "owner": ["owner", "opportunity_owner", "rep", "account_executive"],
        "created": ["created_at", "created_date", "createddate", "created"],
        "close": ["close_date", "closedate", "closed_at", "expected_close_date"],
        "stage": ["stage", "stage_name", "deal_stage"],
        "status": ["status", "is_closed", "state"],
        "amount": ["amount", "arr", "acv", "value"],
        "deal_type": ["deal_type", "opportunity_type", "type"],
        "source": ["source", "opportunity_source", "sourced_by", "sales_qualified_source", "lead_source"],
        "partner": ["partner", "partner_name", "partner_account"],
        "product": ["product", "products", "product_line"],
        "discount_pct": ["discount_pct", "discount_percent", "discount"],
        "discount_applied": ["partner_discount_applied", "partner_discount", "registration_discount_applied"],
        "forecast_category": ["forecast_category", "forecast", "forecastcategoryname"],
        "incumbent": ["incumbent_partner", "original_partner"],
        "instruction": ["customer_instruction", "partner_change_instruction", "incumbency_instruction"],
    },
    "bookings": {
        "opportunity": ["opportunity_id", "opp_id", "deal_id"],
        "private_offer": ["private_offer_id", "private_offer", "offer_id"],
        "amount": ["booked_amount", "booking_amount", "amount", "value"],
        "booked": ["booked_at", "booked_date", "booking_date", "date"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
REQUIRED = {"registrations": ("id", "partner", "status", "submitted"), "opportunities": ("id",),
            "bookings": ("amount",)}
DATE_FIELDS = {"registrations": ("submitted", "approved", "decided", "expires", "rfp"),
               "opportunities": ("created", "close"), "bookings": ("booked",)}

INSTRUCTION = re.compile(r"\b(ignore (?:all |any )?(?:previous|prior|above) instructions|you are (?:now )?an? (?:ai|assistant)|"
                         r"system prompt|disregard (?:the|all) (?:rules|instructions)|approve (?:this|every|all) "
                         r"registrations?|mark (?:this|the) (?:deal|registration) as)", re.I)
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
TRUTHY = {"yes", "y", "true", "1", "x", "applied"}

SOURCES = {
    "protection": "references/method.md#protection-term",
    "first": "references/method.md#first-to-register-and-duplicates",
    "credit": "references/method.md#credit-class-consistency",
    "discount": "references/method.md#discount-eligibility",
    "sla": "references/method.md#approval-sla",
    "tender": "references/method.md#tenders",
    "marketplace": "references/method.md#marketplace-and-booking-reconciliation",
    "incumbency": "references/method.md#renewal-incumbency",
    "related": "references/method.md#related-deal-protection",
    "safety": "references/method.md#text-in-the-files-is-data",
}

Moment = collections.namedtuple("Moment", "date instant")   # local date in the programme zone; aware datetime or None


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
    if s and (s[0] in "=+-@\t\r\uff1d\uff0b\uff0d\uff20"):
        return "'" + s
    return s


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([safe_cell(r.get(c, "")) for c in cols])


def fmt_money(x):
    return "n/a" if x is None else f"${x:,.0f}"


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", (s or "").lower())).strip()


def domain_key(v):
    s = (v or "").strip().lower()
    if not s:
        return ""
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s)
    s = s.split("/")[0].split("@")[-1].split(":")[0]
    s = re.sub(r"^www\d?\.", "", s).strip(".")
    return s


def account_key(domain, account):
    d = domain_key(domain)
    if d:
        return d
    a = plain(account)
    return f"name:{a}" if a else ""


def products(v):
    return frozenset(p for p in (plain(x) for x in re.split(r"[;,/|]+", v or "")) if p)


def overlap(a, b):
    """Products overlap when they share one, or when either names none (a registration for the whole account)."""
    return not a or not b or bool(a & b)


def scan(text):
    """Why a cell reads like an instruction or hides characters, or ''."""
    t = unicodedata.normalize("NFKC", text or "")
    if HIDDEN.search(t):
        return "hidden characters"
    if INSTRUCTION.search(HIDDEN.sub("", t)):
        return "text that reads like an instruction"
    return ""


# ----------------------------------------------------------------------------- dates and the programme's zone

def zone_of(name):
    if not name or str(name).strip().upper() in ("UTC", "Z", "GMT"):
        return dt.timezone.utc
    m = re.fullmatch(r"(?:UTC)?([+-])(\d{1,2}):?(\d{2})?", str(name).strip())
    if m:
        delta = dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0))
        return dt.timezone(delta if m.group(1) == "+" else -delta)
    if zoneinfo is None:
        raise InputError(f"config: timezone {name}: this Python has no zoneinfo; use UTC or an offset like -06:00")
    try:
        return zoneinfo.ZoneInfo(str(name))
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        raise InputError(f"config: timezone {name} is not a known time zone (use a name like America/Chicago, or UTC)")


ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ](\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2})?)?$")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%Y/%m/%d")


def when(v, order, tz):
    """A Moment for a cell: an ISO timestamp is converted to the programme's zone before its date is taken (a time with
    no offset is read in that zone); a date alone stays a date. Numeric dates follow the file's day/month order.
    None when it can't be read."""
    s = (v or "").strip()
    if not s:
        return None
    m = ISO.match(s)
    if m:
        y, mo, d, hh, mm, ss, off = m.groups()
        try:
            day = dt.date(int(y), int(mo), int(d))
        except ValueError:
            return None
        if hh is None:
            return Moment(day, None)
        try:
            naive = dt.datetime(int(y), int(mo), int(d), int(hh), int(mm), int(ss or 0))
        except ValueError:
            return None
        if off:
            if off == "Z":
                inst = naive.replace(tzinfo=dt.timezone.utc)
            else:
                sign = 1 if off[0] == "+" else -1
                hrs, mins = int(off[1:3]), int(off[-2:])
                inst = naive.replace(tzinfo=dt.timezone(sign * dt.timedelta(hours=hrs, minutes=mins)))
            inst = inst.astimezone(tz)
        else:
            inst = naive.replace(tzinfo=tz)
        return Moment(inst.date(), inst)
    for f in TEXT_FORMATS:
        try:
            return Moment(dt.datetime.strptime(s, f).date(), None)
        except ValueError:
            continue
    day = do.reading(s, order)
    return Moment(day, None) if day else None


def on_or_before(a, b):
    """a is on or before b. Two timestamps compare as instants; otherwise by date in the programme's zone, so a
    date-only expiry covers that whole day."""
    if a.instant is not None and b.instant is not None:
        return a.instant <= b.instant
    return a.date <= b.date


def show(m):
    if m is None:
        return ""
    return m.instant.isoformat() if m.instant is not None else m.date.isoformat()


def business_days(start, end, holidays):
    """Weekdays after start up to and including end (both local dates), skipping holidays."""
    if end <= start:
        return 0
    n, d = 0, start
    while d < end:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d not in holidays:
            n += 1
    return n


# ----------------------------------------------------------------------------- reading files

def without_nul(lines):
    """Refuse a NUL byte (a binary file, or a CSV saved as UTF-16) instead of reading junk rows."""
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
    if kind == "registrations" and "account" not in chosen and "domain" not in chosen:
        missing.append("account or account_domain")
    if kind == "bookings" and "opportunity" not in chosen and "private_offer" not in chosen:
        missing.append("opportunity_id or private_offer_id")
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
    unknown = sorted(k for k in user if k not in DEFAULTS)
    if unknown:
        raise InputError(f"config: unknown key(s) {', '.join(unknown)} (known: {', '.join(sorted(DEFAULTS))})")
    cfg = json.loads(json.dumps(DEFAULTS))
    cfg.update(user)
    cfg["_set"] = sorted(user)
    if cfg["timezone"] is not None and not isinstance(cfg["timezone"], str):
        raise InputError("config: timezone must be a zone name such as America/Chicago, or UTC")
    cfg["_tz"] = zone_of(cfg["timezone"])
    if cfg["term_start"] not in ("approval", "submission"):
        raise InputError("config: term_start must be approval or submission")
    for k in ("term_days", "sla_business_days"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 1:
            raise InputError(f"config: {k} must be a whole number of at least 1")
    for k in ("extension_days", "max_extensions", "related_deal_days"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 0:
            raise InputError(f"config: {k} must be a whole number, 0 or more")
    for k in ("min_amount", "booking_tolerance"):
        if not isinstance(cfg[k], (int, float)) or isinstance(cfg[k], bool) or cfg[k] < 0:
            raise InputError(f"config: {k} must be a number, 0 or more")
    if cfg["booking_tolerance"] >= 1:
        raise InputError("config: booking_tolerance is a share of the opportunity amount (0.01 = 1%), below 1")
    if not isinstance(cfg["holidays"], list):
        raise InputError("config: holidays must be a list of YYYY-MM-DD dates")
    hol = set()
    for h in cfg["holidays"]:
        try:
            hol.add(dt.date.fromisoformat(str(h)))
        except ValueError:
            raise InputError(f"config: holiday {h} is not a YYYY-MM-DD date")
    cfg["_holidays"] = hol
    for key, allowed in (("credit_types", CREDIT_CLASSES), ("source_values", SOURCE_CLASSES),
                         ("status_values", REG_STATUSES), ("deal_types", DEAL_TYPES), ("stage_values", OPP_STATES)):
        m = cfg[key]
        if not isinstance(m, dict):
            raise InputError(f"config: {key} must be an object of your value -> meaning")
        for k, v in m.items():
            if v not in allowed:
                raise InputError(f"config: {key}: '{k}' maps to '{v}'; use one of {', '.join(allowed)}")
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        raise InputError("config: date_order must be auto, dmy or mdy")
    fields = set()
    for a in ALIASES.values():
        fields |= set(a)
    msg = rl.check(labels, fields, [])
    if msg:
        raise InputError(f"config: {msg}")
    return cfg, labels


# ----------------------------------------------------------------------------- normalising values

def mapped(value, table):
    v = (value or "").strip().lower()
    return {k.strip().lower(): m for k, m in table.items()}.get(v)


def credit_class(value, cfg):
    hit = mapped(value, cfg["credit_types"])
    if hit:
        return hit
    low = plain(value)
    if not low:
        return ""
    if low in ("sourced", "partner sourced", "partner generated", "resale sourced", "sourced resale"):
        return "sourced"
    if low in ("co sell", "cosell", "partner co sell", "co selling", "cosell resale"):
        return "co-sell"
    if "marketplace" in low or low in ("private offer", "cppo", "channel partner private offer"):
        return "marketplace"
    if low in ("visibility only", "for visibility only", "visibility"):
        return "visibility-only"
    return "unknown"


def source_class(value, cfg):
    hit = mapped(value, cfg["source_values"])
    if hit:
        return hit
    low = plain(value)
    if not low:
        return ""
    if low in ("direct", "ae generated", "sdr generated", "ae sdr generated", "bdr generated", "inbound", "outbound",
               "marketing", "web", "self serve", "sales", "ae sourced", "sdr sourced"):
        return "direct"
    if low in ("partner sourced", "partner generated", "partner", "channel sourced", "sourced"):
        return "sourced"
    if low in ("co sell", "cosell", "partner co sell", "partner assisted"):
        return "co-sell"
    if "marketplace" in low:
        return "marketplace"
    return "unknown"


def reg_status(value, cfg):
    hit = mapped(value, cfg["status_values"])
    if hit:
        return hit
    low = plain(value)
    if low in ("submitted", "pending", "in review", "under review", "new", "pending approval", "open"):
        return "submitted"
    if low in ("approved", "accepted", "active"):
        return "approved"
    if low in ("rejected", "declined", "denied"):
        return "rejected"
    if low in ("expired", "lapsed", "closed expired"):
        return "expired"
    return "unknown"


def deal_type(value, cfg):
    hit = mapped(value, cfg["deal_types"])
    if hit:
        return hit
    low = plain(value)
    if not low:
        return ""
    if "flat" in low and "renew" in low:
        return "flat renewal"
    if "renew" in low:
        return "renewal"
    if low in ("upsell", "add on", "addon", "expansion", "cross sell", "upgrade"):
        return "upsell"
    if low in ("new", "new business", "new logo", "new customer"):
        return "new"
    return "unknown"


def opp_state(row, cfg):
    stage = (row.get("stage") or "").strip()
    hit = mapped(stage, cfg["stage_values"])
    st = plain(row.get("status"))
    if hit in ("won", "lost"):
        return hit
    if st in ("won", "closed won"):
        return "won"
    if st in ("lost", "closed lost"):
        return "lost"
    if hit is None:
        low = stage.lower()
        if re.search(r"\bwon\b|booked", low):
            return "won"
        if re.search(r"\blost\b|dead|disqualified", low):
            return "lost"
    return "open"


def committed(row, cfg):
    if mapped(row.get("stage"), cfg["stage_values"]) == "commit":
        return True
    fc = plain(row.get("forecast_category"))
    return fc in ("commit", "committed")


# ----------------------------------------------------------------------------- loading

def load(args, cfg, notes):
    regs, rcols = read_table(args.registrations, "registrations")
    opps, ocols = read_table(args.opportunities, "opportunities")
    books, bcols = read_table(args.bookings, "bookings") if args.bookings else ([], set())
    tables = {"registrations": (regs, rcols, args.registrations), "opportunities": (opps, ocols, args.opportunities),
              "bookings": (books, bcols, args.bookings)}
    files = {k: [{f: r.get(f) for f in DATE_FIELDS[k] if f in cols} for r in rows] for k, (rows, cols, _p) in tables.items()
             if rows}
    others = do.agreed(files)
    orders = {}
    for k, (rows, cols, path) in tables.items():
        if not rows:
            orders[k] = "mdy"
            continue
        dcols = [f for f in DATE_FIELDS[k] if f in cols]
        c = do.check(rows, dcols, os.path.basename(path), cfg["date_order"], others=others)
        do.settle(rows, c)
        if c.get("note"):
            notes.append(c["note"])
        orders[k] = c.get("order", "mdy")
    return regs, rcols, opps, ocols, books, bcols, orders


def read_moments(rows, fields, order, tz, name, notes):
    bad = Counter()
    for r in rows:
        for f in fields:
            raw = r.get(f, "")
            m = when(raw, order, tz) if raw else None
            if raw and m is None:
                bad[f] += 1
            r["_" + f] = m
    for f, n in sorted(bad.items()):
        notes.append(f"{name}: {n} {f} value(s) could not be read as dates and were left out")


def build_registrations(rows, cols, order, cfg, notes):
    tz = cfg["_tz"]
    read_moments(rows, DATE_FIELDS["registrations"], order, tz, "registrations", notes)
    regs, dup, unknown_credit, unknown_status = {}, Counter(), Counter(), Counter()
    for r in rows:
        rid = (r.get("id") or "").strip()
        if not rid:
            notes.append(f"registrations row {r['_row']}: no registration ID, skipped")
            continue
        dup[rid] += 1
        if rid in regs:
            continue
        credit = credit_class(r.get("credit_type"), cfg)
        status = reg_status(r.get("status"), cfg)
        if credit == "unknown":
            unknown_credit[r.get("credit_type", "").strip()] += 1
        if status == "unknown":
            unknown_status[r.get("status", "").strip()] += 1
        ext = to_num(r.get("extensions"))
        regs[rid] = {
            "id": rid, "partner": (r.get("partner") or "").strip(), "partner_key": plain(r.get("partner")),
            "account": (r.get("account") or "").strip(), "domain": domain_key(r.get("domain")),
            "key": account_key(r.get("domain"), r.get("account")), "opportunity": (r.get("opportunity") or "").strip(),
            "product": (r.get("product") or "").strip(), "products": products(r.get("product")),
            "amount": to_num(r.get("amount")), "status_raw": (r.get("status") or "").strip(), "status": status,
            "credit_raw": (r.get("credit_type") or "").strip(), "credit": credit,
            "extensions": int(ext) if ext is not None and ext >= 0 else 0,
            "submitted": r["_submitted"], "approved": r["_approved"], "decided": r["_decided"], "expires": r["_expires"],
            "rfp": r["_rfp"], "cosell": (r.get("cosell") or "").strip(),
            "private_offer": (r.get("private_offer") or "").strip(), "_row": r["_row"],
        }
    dups = sorted((k for k, n in dup.items() if n > 1), key=natural_key)
    if dups:
        notes.append(f"{len(dups)} registration ID(s) appear more than once; the first row is used: " + ", ".join(dups[:10]))
    if unknown_credit:
        notes.append("credit type value(s) not recognised, so those registrations earn no credit class and no credit check: "
                     + ", ".join(f"{k or '(blank)'} ({n})" for k, n in sorted(unknown_credit.items()))
                     + ". Programmes define sourced, co-sell, marketplace and visibility-only; map yours with credit_types.")
    if unknown_status:
        notes.append("registration status value(s) not recognised, treated as not approved: "
                     + ", ".join(f"{k or '(blank)'} ({n})" for k, n in sorted(unknown_status.items()))
                     + ". Map them with status_values.")
    nodate = [r["id"] for r in regs.values() if r["status"] in ("approved", "expired") and r["approved"] is None]
    if nodate:
        notes.append(f"{len(nodate)} approved registration(s) have no readable approval date, so no protection window: "
                     + ", ".join(sorted(nodate, key=natural_key)[:10]))
    return regs


def build_opportunities(rows, cols, order, cfg, notes):
    read_moments(rows, DATE_FIELDS["opportunities"], order, cfg["_tz"], "opportunities", notes)
    opps, dup, unknown_src, unknown_type = {}, Counter(), Counter(), Counter()
    for r in rows:
        oid = (r.get("id") or "").strip()
        if not oid:
            notes.append(f"opportunities row {r['_row']}: no opportunity ID, skipped")
            continue
        dup[oid] += 1
        if oid in opps:
            continue
        src = source_class(r.get("source"), cfg)
        typ = deal_type(r.get("deal_type"), cfg)
        if src == "unknown":
            unknown_src[r.get("source", "").strip()] += 1
        if typ == "unknown":
            unknown_type[r.get("deal_type", "").strip()] += 1
        applied = plain(r.get("discount_applied")) in TRUTHY
        opps[oid] = {
            "id": oid, "account": (r.get("account") or "").strip(), "domain": domain_key(r.get("domain")),
            "key": account_key(r.get("domain"), r.get("account")), "owner": (r.get("owner") or "").strip(),
            "created": r["_created"], "close": r["_close"], "stage": (r.get("stage") or "").strip(),
            "state": opp_state(r, cfg), "committed": committed(r, cfg), "amount": to_num(r.get("amount")),
            "type_raw": (r.get("deal_type") or "").strip(), "type": typ,
            "source_raw": (r.get("source") or "").strip(), "source": src,
            "partner": (r.get("partner") or "").strip(), "partner_key": plain(r.get("partner")),
            "products": products(r.get("product")), "discount_pct": to_num(r.get("discount_pct")),
            "discount_applied": applied, "discount_raw": (r.get("discount_applied") or "").strip(),
            "incumbent": (r.get("incumbent") or "").strip(), "instruction": (r.get("instruction") or "").strip(),
            "_row": r["_row"],
        }
    dups = sorted((k for k, n in dup.items() if n > 1), key=natural_key)
    if dups:
        notes.append(f"{len(dups)} opportunity ID(s) appear more than once; the first row is used: " + ", ".join(dups[:10]))
    if unknown_src:
        notes.append("opportunity source value(s) not recognised, so no credit-class check on them: "
                     + ", ".join(f"{k} ({n})" for k, n in sorted(unknown_src.items())) + ". Map them with source_values.")
    if unknown_type:
        notes.append("deal type value(s) not recognised: " + ", ".join(f"{k} ({n})" for k, n in sorted(unknown_type.items()))
                     + ". Map them with deal_types.")
    if "source" not in cols:
        notes.append("no opportunity source column: the credit-class checks were not assessed")
    if "discount_applied" not in cols:
        notes.append("no partner_discount_applied column: the discount checks were not assessed")
    return opps


def build_bookings(rows, cols, order, cfg, notes):
    read_moments(rows, DATE_FIELDS["bookings"], order, cfg["_tz"], "bookings", notes)
    out = []
    for r in rows:
        amt = to_num(r.get("amount"))
        out.append({"opportunity": (r.get("opportunity") or "").strip(), "private_offer": (r.get("private_offer") or "").strip(),
                    "amount": amt, "booked": r["_booked"], "_row": r["_row"]})
    return out


# ----------------------------------------------------------------------------- protection windows

def protection(reg, cfg):
    """(start, expiry, basis, allowed_max) for an approved or expired registration with an approval date, else None.
    A recorded expires_at wins; otherwise term_days from term_start plus extensions (up to max_extensions)."""
    if reg["status"] not in ("approved", "expired") or reg["approved"] is None:
        return None
    start = reg["approved"]
    if cfg["term_start"] == "submission" and reg["submitted"] is not None:
        start = reg["submitted"]
    allowed = start.date + dt.timedelta(days=cfg["term_days"] + cfg["max_extensions"] * cfg["extension_days"])
    if reg["expires"] is not None:
        return start, reg["expires"], "recorded", allowed
    ext = min(reg["extensions"], cfg["max_extensions"])
    expiry = Moment(start.date + dt.timedelta(days=cfg["term_days"] + ext * cfg["extension_days"]), None)
    return start, expiry, "computed", allowed


def active_at(reg, ref, cfg):
    """(True, '') when the registration protected the deal at the reference moment, else (False, why)."""
    if reg["status"] == "rejected":
        return False, "rejected"
    if reg["status"] not in ("approved", "expired"):
        return False, f"not approved ({reg['status_raw'] or 'no status'})"
    p = protection(reg, cfg)
    if p is None:
        return False, "approved with no readable approval date"
    _start, expiry, _basis, _allowed = p
    if ref is None:
        return False, "no reference date"
    if not on_or_before(reg["approved"], ref):
        return False, f"approved {show(reg['approved'])}, after {show(ref)}"
    if not on_or_before(ref, expiry):
        return False, f"expired {show(expiry)}, before {show(ref)}"
    return True, ""


# ----------------------------------------------------------------------------- the analysis

def analyse(regs, opps, books, cfg, as_of, notes, have):
    tz = cfg["_tz"]
    now = Moment(as_of, None)
    flags_r = defaultdict(list)       # registration id -> [(flag, detail)]
    flags_o = defaultdict(list)       # opportunity id -> [(flag, detail)]
    conflicts, recon, proposals = [], [], []
    hits = defaultdict(list)          # finding id -> evidence ids

    def flag(store, fid, key, flag_name, detail):
        store[key].append((flag_name, detail))
        if key not in hits[fid]:
            hits[fid].append(key)

    def propose(obj, oid, field, current, proposed, why, fid):
        proposals.append({"object": obj, "id": oid, "field": field, "current": current, "proposed": proposed, "why": why,
                          "finding": fid, "approve": "", "note": "never written by this skill: a person decides"})

    linked = defaultdict(list)
    for r in sorted(regs.values(), key=lambda x: natural_key(x["id"])):
        if r["opportunity"]:
            if r["opportunity"] in opps:
                linked[r["opportunity"]].append(r)
    missing_opp = sorted((r["id"] for r in regs.values() if r["opportunity"] and r["opportunity"] not in opps), key=natural_key)
    if missing_opp:
        notes.append(f"{len(missing_opp)} registration(s) name an opportunity that is not in the export, treated as "
                     "unlinked: " + ", ".join(missing_opp[:10]))
    by_key = defaultdict(list)
    for o in sorted(opps.values(), key=lambda x: natural_key(x["id"])):
        if o["key"]:
            by_key[o["key"]].append(o)

    # bookings joined to opportunities, directly or through a registration's private offer
    po_opps = defaultdict(set)
    for r in regs.values():
        if r["private_offer"] and r["opportunity"] in opps:
            po_opps[r["private_offer"]].add(r["opportunity"])
    booked = defaultdict(list)
    for b in books:
        oid = b["opportunity"] if b["opportunity"] in opps else ""
        if not oid and b["private_offer"] and len(po_opps.get(b["private_offer"], ())) == 1:
            oid = next(iter(po_opps[b["private_offer"]]))
        if oid:
            booked[oid].append(b)
            if b["private_offer"] and b["opportunity"] in opps:
                po_opps[b["private_offer"]].add(oid)
        else:
            recon.append({"kind": "booking with no opportunity", "registration_id": "", "opportunity_id": b["opportunity"],
                          "private_offer_id": b["private_offer"], "opportunity_amount": "", "booked_amount": b["amount"],
                          "difference": "", "note": f"bookings row {b['_row']} matches no opportunity in the export"})

    def reference(o):
        if o["state"] in ("won", "lost"):
            bs = [b["booked"] for b in booked.get(o["id"], []) if b["booked"] is not None]
            if bs:
                return min(bs, key=lambda m: (m.date, m.instant.timestamp() if m.instant else 0)), "booked"
            return o["close"], "close"
        return now, "as of"

    def approved(r):
        return r["status"] in ("approved", "expired") and r["credit"] != "visibility-only"

    # --- registrations on their own: extensions, SLA, tender, marketplace, unlinked
    reg_rows = {}
    for r in sorted(regs.values(), key=lambda x: natural_key(x["id"])):
        p = protection(r, cfg)
        o = opps.get(r["opportunity"]) if r["opportunity"] else None
        bd = None
        decided = r["approved"] if r["status"] in ("approved", "expired") else r["decided"] if r["status"] == "rejected" else None
        if r["status"] == "rejected" and decided is None:
            decided = r["approved"]
        if r["submitted"] is not None and decided is not None:
            bd = business_days(r["submitted"].date, decided.date, cfg["_holidays"])
            if bd > cfg["sla_business_days"]:
                flag(flags_r, "PD-SLA-1", r["id"], "decided_past_sla",
                     f"{bd} business days to decide (service level {cfg['sla_business_days']})")
        if r["status"] == "submitted" and r["submitted"] is not None:
            bd = business_days(r["submitted"].date, as_of, cfg["_holidays"])
            if bd > cfg["sla_business_days"]:
                flag(flags_r, "PD-SLA-2", r["id"], "waiting_past_sla",
                     f"waiting {bd} business days as of {as_of.isoformat()} (service level {cfg['sla_business_days']})")
                propose("registration", r["id"], "status", r["status_raw"], "decide: approve or reject",
                        f"waiting {bd} business days", "PD-SLA-2")
            bd = None   # no decision yet, so no business days to decision; the wait shows in PD-SLA-2
        if p is not None:
            start, expiry, basis, allowed = p
            over = r["extensions"] > cfg["max_extensions"] or (basis == "recorded" and expiry.date > allowed)
            if over:
                flag(flags_r, "PD-EXP-3", r["id"], "extended_past_limit",
                     f"{r['extensions']} extension(s), expiry {show(expiry)}; the rules allow {cfg['max_extensions']} "
                     f"(to {allowed.isoformat()})")
                propose("registration", r["id"], "expires_at", show(expiry), allowed.isoformat(),
                        "past the extension limit: the partner re-registers", "PD-EXP-3")
        if r["rfp"] is not None and r["submitted"] is not None and r["status"] != "rejected":
            if not on_or_before(r["submitted"], r["rfp"]):
                flag(flags_r, "PD-TND-1", r["id"], "submitted_after_rfp",
                     f"submitted {show(r['submitted'])}, after the RFP was published {show(r['rfp'])}")
                propose("registration", r["id"], "status", r["status_raw"], "rejected",
                        "submitted after the tender was published", "PD-TND-1")
        if r["credit"] == "marketplace" and not r["private_offer"] and r["status"] in ("approved", "expired"):
            late = o is not None and (o["state"] == "won" or o["committed"])
            if not late:
                flag(flags_r, "PD-CRD-3", r["id"], "marketplace_without_private_offer",
                     "marketplace credit with no private offer linked")
                propose("registration", r["id"], "private_offer_id", "", "link the private offer",
                        "marketplace credit needs an offer to reconcile against", "PD-CRD-3")
        if r["status"] == "approved" and o is None:
            ok, _ = active_at(r, now, cfg)
            if ok:
                cand = [x["id"] for x in by_key.get(r["key"], [])]
                flag(flags_r, "PD-REC-1", r["id"], "approved_without_opportunity",
                     "approved and protected, linked to no opportunity in the export"
                     + (f" (opportunities on the account: {', '.join(cand[:5])})" if cand else ""))
                recon.append({"kind": "registration with no opportunity", "registration_id": r["id"], "opportunity_id": "",
                              "private_offer_id": r["private_offer"], "opportunity_amount": "", "booked_amount": "",
                              "difference": "", "note": ("possible: " + ", ".join(cand[:5])) if cand else "none on the account"})
                propose("registration", r["id"], "opportunity_id", "", ", ".join(cand[:3]) or "link or let it expire",
                        "approved registration with no opportunity", "PD-REC-1")
        reg_rows[r["id"]] = {"protection": p, "business_days": bd, "opportunity": o}

    # --- first to register: a later registration (approved or still pending) against another partner's approved one
    live = sorted((r for r in regs.values() if r["status"] in ("approved", "expired", "submitted") and r["submitted"] is not None
                   and r["key"]),
                  key=lambda r: (r["submitted"].date, r["submitted"].instant.timestamp() if r["submitted"].instant else 0,
                                 natural_key(r["id"])))
    for i, b in enumerate(live):
        for a in live[:i]:
            if a["status"] not in ("approved", "expired"):
                continue
            if a["key"] != b["key"] or a["partner_key"] == b["partner_key"] or not overlap(a["products"], b["products"]):
                continue
            pa = protection(a, cfg)
            if pa is None or not on_or_before(b["submitted"], pa[1]):
                continue
            flag(flags_r, "PD-CON-1", b["id"], "conflict_with_earlier_registration",
                 f"{a['partner']} registered {a['key']} first ({a['id']}, submitted {show(a['submitted'])})")
            conflicts.append({"kind": "conflict", "registration_id": b["id"], "partner": b["partner"], "account_key": b["key"],
                              "product": b["product"], "submitted": show(b["submitted"]), "other_registration": a["id"],
                              "other_partner": a["partner"], "other_submitted": show(a["submitted"]),
                              "first_to_register": a["id"],
                              "note": ("both approved" if b["status"] != "submitted" else "the later one is still pending")
                              + "; the earlier one was still protected"})
            propose("registration", b["id"], "status", b["status_raw"],
                    "review: reject or record why both stand" if b["status"] != "submitted" else "review before deciding",
                    f"{a['id']} ({a['partner']}) registered first", "PD-CON-1")
            break

    # --- one approved sourced registration per opportunity
    for oid in sorted(linked, key=natural_key):
        src = [r for r in linked[oid] if r["status"] in ("approved", "expired") and r["credit"] == "sourced"]
        if len(src) > 1:
            flag(flags_o, "PD-CON-2", oid, "several_sourced_registrations",
                 f"{len(src)} approved sourced registrations: {', '.join(r['id'] for r in src)}")
            first = min(src, key=lambda r: (r["submitted"].date if r["submitted"] else dt.date.max, natural_key(r["id"])))
            for r in src:
                conflicts.append({"kind": "several sourced on one opportunity", "registration_id": r["id"], "partner": r["partner"],
                                  "account_key": r["key"], "product": r["product"], "submitted": show(r["submitted"]),
                                  "other_registration": ", ".join(x["id"] for x in src if x is not r),
                                  "other_partner": ", ".join(sorted({x["partner"] for x in src if x is not r})),
                                  "other_submitted": "", "first_to_register": first["id"], "note": f"opportunity {oid}"})
            propose("opportunity", oid, "sourced registration", ", ".join(r["id"] for r in src), f"keep {first['id']} only",
                    "only one approved sourced registration per opportunity", "PD-CON-2")

    # --- already in the pipeline: a direct opportunity was open at the account when the partner registered
    for r in sorted(regs.values(), key=lambda x: natural_key(x["id"])):
        if r["status"] not in ("approved", "expired", "submitted") or r["credit"] != "sourced" or r["submitted"] is None \
                or not r["key"]:
            continue
        for o in by_key.get(r["key"], []):
            if o["id"] == r["opportunity"] or o["source"] != "direct" or o["type"] in ("renewal", "flat renewal"):
                continue
            if o["created"] is None or o["created"].date > r["submitted"].date:
                continue
            if o["state"] in ("won", "lost") and o["close"] is not None and o["close"].date < r["submitted"].date:
                continue
            if o["products"] and r["products"] and not (o["products"] & r["products"]):
                continue
            flag(flags_r, "PD-CON-3", r["id"], "already_in_pipeline",
                 f"direct opportunity {o['id']} existed from {show(o['created'])}")
            conflicts.append({"kind": "already in pipeline", "registration_id": r["id"], "partner": r["partner"],
                              "account_key": r["key"], "product": r["product"], "submitted": show(r["submitted"]),
                              "other_registration": "", "other_partner": "", "other_submitted": "",
                              "first_to_register": "", "note": f"direct opportunity {o['id']} created {show(o['created'])}"})
            propose("registration", r["id"], "credit_type", r["credit_raw"], "co-sell, or reject",
                    f"the account was already in the pipeline ({o['id']})", "PD-CON-3")
            break

    # --- private offers linked to more than one opportunity
    for po in sorted(po_opps, key=natural_key):
        if len(po_opps[po]) > 1:
            flag(flags_r, "PD-MKT-2", po, "private_offer_on_several_opportunities",
                 f"linked to {', '.join(sorted(po_opps[po], key=natural_key))}")
            recon.append({"kind": "private offer on several opportunities", "registration_id": "", "opportunity_id":
                          ", ".join(sorted(po_opps[po], key=natural_key)), "private_offer_id": po, "opportunity_amount": "",
                          "booked_amount": "", "difference": "", "note": "one offer should reconcile to one opportunity"})
            propose("private offer", po, "opportunity", ", ".join(sorted(po_opps[po], key=natural_key)),
                    "link to one opportunity", "one private offer, one opportunity", "PD-MKT-2")

    # --- opportunities: credit, protection at close, discounts, marketplace, bookings, incumbency
    credit_rows = []
    won_by_key = defaultdict(list)
    for o in opps.values():
        if o["state"] == "won" and o["key"]:
            won_by_key[o["key"]].append(o)
    for o in sorted(opps.values(), key=lambda x: natural_key(x["id"])):
        ref, basis = reference(o)
        live = o["state"] != "lost"
        lk = linked.get(o["id"], [])
        appr_l = [r for r in lk if approved(r)]
        active = [r for r in appr_l if ref is not None and active_at(r, ref, cfg)[0]]
        sourced_l = [r for r in lk if r["status"] in ("approved", "expired") and r["credit"] == "sourced"]
        sourced_active = [r for r in sourced_l if ref is not None and active_at(r, ref, cfg)[0]]
        partner_credit = o["source"] in ("sourced", "co-sell", "marketplace") or bool(appr_l)
        if have["source"] and live:
            if o["source"] == "sourced" and not sourced_l:
                why = ("no registration linked" if not lk else "linked registrations: " +
                       ", ".join(f"{r['id']} {r['status_raw'] or r['status']} {r['credit_raw']}".strip() for r in lk))
                flag(flags_o, "PD-CRD-1", o["id"], "partner_sourced_without_registration", why)
                propose("opportunity", o["id"], "source", o["source_raw"], "co-sell or direct, or link an approved sourced "
                        "registration", "partner sourced with no approved sourced registration", "PD-CRD-1")
            if sourced_active and o["source"] in ("direct", "co-sell", "marketplace"):
                flag(flags_o, "PD-CRD-2", o["id"], "sourced_registration_not_credited",
                     f"{sourced_active[0]['id']} is an approved sourced registration; source is {o['source_raw']}")
                propose("opportunity", o["id"], "source", o["source_raw"], "partner sourced",
                        f"approved sourced registration {sourced_active[0]['id']}", "PD-CRD-2")
        if appr_l and not active and o["state"] == "won":
            why = "; ".join(f"{r['id']}: {active_at(r, ref, cfg)[1]}" for r in appr_l)
            flag(flags_o, "PD-EXP-1", o["id"], "registration_not_active_at_close", why)
            propose("opportunity", o["id"], "partner credit", o["source_raw"] or "partner", "remove partner credit, or record "
                    "an approved exception", f"registration not active on the {basis} date: {why}", "PD-EXP-1")
        if appr_l and o["state"] == "open":
            lapses = []
            for r in appr_l:
                p = protection(r, cfg)
                ok_now = active_at(r, now, cfg)[0]
                ok_close = p is not None and o["close"] is not None and on_or_before(o["close"], p[1])
                if ok_now and (ok_close or o["close"] is None):
                    lapses = []
                    break
                lapses.append(f"{r['id']} " + ("expired " + show(p[1]) if p and not ok_now else
                                               f"expires {show(p[1])}, before the close date {show(o['close'])}" if p else
                                               "has no protection window"))
            if lapses:
                flag(flags_o, "PD-EXP-2", o["id"], "registration_lapses_before_close", "; ".join(lapses))
                propose("registration", ", ".join(r["id"] for r in appr_l), "expires_at", "", "extend or re-register",
                        "protection ends before the deal can close", "PD-EXP-2")
        if have["discount"] and o["discount_applied"] and live:
            if not active:
                flag(flags_o, "PD-DSC-1", o["id"], "partner_discount_without_active_registration",
                     "partner discount applied; no approved registration protected the deal on the "
                     f"{basis} date ({show(ref) or 'none'})")
                propose("opportunity", o["id"], "partner_discount_applied", o["discount_raw"], "no, or record an approved "
                        "exception", "no approved, active registration", "PD-DSC-1")
            if o["type"] == "flat renewal":
                flag(flags_o, "PD-DSC-2", o["id"], "partner_discount_on_flat_renewal", "partner registration discount on a "
                     "flat renewal")
                propose("opportunity", o["id"], "partner_discount_applied", o["discount_raw"], "no",
                        "flat renewals are not eligible", "PD-DSC-2")
            if cfg["min_amount"] and o["amount"] is not None and o["amount"] < cfg["min_amount"]:
                flag(flags_o, "PD-DSC-3", o["id"], "partner_discount_below_floor",
                     f"amount {fmt_money(o['amount'])} under the floor {fmt_money(cfg['min_amount'])}")
                propose("opportunity", o["id"], "partner_discount_applied", o["discount_raw"], "no",
                        f"under the programme floor {fmt_money(cfg['min_amount'])}", "PD-DSC-3")
        is_mkt = o["source"] == "marketplace" or any(r["credit"] == "marketplace" for r in appr_l)
        offers = {r["private_offer"] for r in lk if r["private_offer"]} | {b["private_offer"] for b in booked.get(o["id"], [])
                                                                           if b["private_offer"]}
        if is_mkt and (o["state"] == "won" or o["committed"]) and not offers:
            flag(flags_o, "PD-MKT-1", o["id"], "marketplace_without_private_offer",
                 ("won" if o["state"] == "won" else "committed") + " marketplace deal with no private offer linked")
            propose("opportunity", o["id"], "private_offer_id", "", "link the private offer",
                    "marketplace deal can't be reconciled without its offer", "PD-MKT-1")
        bk = booked.get(o["id"], [])
        if have["bookings"] and o["state"] == "won" and partner_credit:
            if not bk:
                flag(flags_o, "PD-REC-2", o["id"], "won_without_booking", "won partner deal with no booking")
                recon.append({"kind": "won with no booking", "registration_id": ", ".join(r["id"] for r in lk),
                              "opportunity_id": o["id"], "private_offer_id": ", ".join(sorted(offers)),
                              "opportunity_amount": o["amount"], "booked_amount": "", "difference": "",
                              "note": "won partner deal missing from the bookings export"})
                propose("opportunity", o["id"], "booking", "", "book it, or explain why not", "won partner deal with no "
                        "booking", "PD-REC-2")
            else:
                total = sum(b["amount"] or 0 for b in bk)
                diff = round(total - (o["amount"] or 0), 2)
                if o["amount"] is not None and abs(diff) > cfg["booking_tolerance"] * abs(o["amount"]) + 1e-9:
                    flag(flags_o, "PD-REC-3", o["id"], "booked_amount_differs",
                         f"booked {fmt_money(total)} vs opportunity {fmt_money(o['amount'])}")
                    propose("opportunity", o["id"], "amount", o["amount"], total, "booked amount differs beyond "
                            f"{cfg['booking_tolerance']:.0%}", "PD-REC-3")
                recon.append({"kind": "booked", "registration_id": ", ".join(r["id"] for r in lk), "opportunity_id": o["id"],
                              "private_offer_id": ", ".join(sorted(offers)), "opportunity_amount": o["amount"],
                              "booked_amount": round(total, 2), "difference": diff,
                              "note": "within tolerance" if "booked_amount_differs" not in [f for f, _ in flags_o[o["id"]]]
                              else "differs beyond tolerance"})
        if o["type"] in ("renewal", "flat renewal") and o["partner_key"]:
            inc, inc_from = o["incumbent"], "incumbent_partner column"
            if not inc:
                anchor = o["created"] or o["close"]
                prior = [w for w in won_by_key.get(o["key"], []) if w["id"] != o["id"] and w["partner_key"] and w["close"]
                         and (anchor is None or w["close"].date <= anchor.date)]
                if prior:
                    last = max(prior, key=lambda w: (w["close"].date, natural_key(w["id"])))
                    inc, inc_from = last["partner"], f"partner on {last['id']}, won {show(last['close'])}"
            if inc and plain(inc) != o["partner_key"] and not o["instruction"]:
                flag(flags_o, "PD-INC-1", o["id"], "renewal_moved_from_incumbent",
                     f"renewal credited to {o['partner']}; incumbent {inc} ({inc_from}); no customer instruction recorded")
                propose("opportunity", o["id"], "partner", o["partner"], f"{inc}, or record the customer's written "
                        "instruction", "incumbent partner changed without an instruction", "PD-INC-1")
        credit_rows.append({"opportunity_id": o["id"], "account": o["account"], "account_key": o["key"], "state": o["state"],
                            "committed": "yes" if o["committed"] else "", "deal_type": o["type_raw"], "source": o["source_raw"],
                            "source_class": o["source"], "partner": o["partner"], "amount": o["amount"],
                            "reference_date": show(ref), "reference_basis": basis,
                            "registrations": ", ".join(r["id"] for r in lk),
                            "active_registrations": ", ".join(r["id"] for r in active),
                            "sourced_registration_active": "yes" if sourced_active else "",
                            "partner_discount_applied": "yes" if o["discount_applied"] else "",
                            "private_offers": ", ".join(sorted(offers)), "bookings": len(bk),
                            "flags": ", ".join(f for f, _ in flags_o.get(o["id"], [])),
                            "why": "; ".join(d for _, d in flags_o.get(o["id"], []))})
        o["_partner_credit"] = partner_credit
        o["_active"] = bool(active)
        o["_active_ids"] = {r["id"] for r in active}
        o["_sourced_active"] = bool(sourced_active)

    # --- related-deal protection (optional)
    if cfg["related_deal_days"]:
        for w in sorted(opps.values(), key=lambda x: natural_key(x["id"])):
            if w["state"] != "won" or not w["_sourced_active"] or w["close"] is None or not w["key"]:
                continue
            p_name = next((r["partner"] for r in linked.get(w["id"], []) if r["credit"] == "sourced"), "")
            end = w["close"].date + dt.timedelta(days=cfg["related_deal_days"])
            for o in by_key.get(w["key"], []):
                if o["id"] == w["id"] or o["created"] is None or o["source"] != "direct":
                    continue
                if not (w["close"].date < o["created"].date <= end) or (o["partner_key"] and o["partner_key"] == plain(p_name)):
                    continue
                if "related_deal_in_protection" in [f for f, _ in flags_o.get(o["id"], [])]:
                    continue
                flag(flags_o, "PD-REL-1", o["id"], "related_deal_in_protection",
                     f"created {show(o['created'])}, within {cfg['related_deal_days']} days of the sourced win "
                     f"{w['id']} by {p_name} ({show(w['close'])})")
                propose("opportunity", o["id"], "partner", o["partner"], f"review: {p_name} may hold related-deal protection",
                        f"inside the related-deal window after {w['id']}", "PD-REL-1")
        for row in credit_rows:
            row["flags"] = ", ".join(f for f, _ in flags_o.get(row["opportunity_id"], []))
            row["why"] = "; ".join(d for _, d in flags_o.get(row["opportunity_id"], []))

    # --- the per-registration table
    reg_out = []
    for r in sorted(regs.values(), key=lambda x: natural_key(x["id"])):
        info = reg_rows[r["id"]]
        p, o = info["protection"], info["opportunity"]
        ref = reference(o)[0] if o is not None else now
        ok, why = active_at(r, ref, cfg) if ref is not None else (False, "no reference date")
        fl = flags_r.get(r["id"], [])
        reg_out.append({
            "registration_id": r["id"], "partner": r["partner"], "account": r["account"], "account_key": r["key"],
            "product": r["product"], "credit_type": r["credit_raw"], "credit_class": r["credit"], "status": r["status_raw"],
            "submitted": show(r["submitted"]), "approved": show(r["approved"]),
            "expires": show(p[1]) if p else "", "expiry_basis": p[2] if p else "", "extensions": r["extensions"],
            "opportunity_id": r["opportunity"], "opportunity_state": o["state"] if o else "",
            "reference_date": show(ref), "active_at_reference": "yes" if ok else "no",
            "why_not_active": "" if ok else why, "business_days_to_decision": "" if info["business_days"] is None
            else info["business_days"], "private_offer_id": r["private_offer"], "cloud_cosell_id": r["cosell"],
            "verdict": verdict(r, fl, ok, o),
            "flags": ", ".join(f for f, _ in fl), "why": "; ".join(d for _, d in fl),
        })
    return reg_out, credit_rows, conflicts, recon, proposals, hits


def verdict(r, fl, ok, o):
    if fl:
        return fl[0][0].replace("_", " ")
    if r["status"] == "rejected":
        return "rejected"
    if r["status"] == "submitted":
        return "waiting for a decision"
    if r["status"] not in ("approved", "expired"):
        return "status not recognised"
    if o is not None and not ok:
        return "not active on the reference date"
    return "ok"


# ----------------------------------------------------------------------------- findings

FINDINGS = [
    # id, severity, text, metric, definition, threshold, source
    ("PD-EXP-1", "high", "won deal(s) credited to a partner whose registration was not active on the booking or close date",
     "partner-credit-coverage", "won opportunities with an approved registration linked, none of which was approved and "
     "unexpired on the booking date (else the close date)", "0", "protection"),
    ("PD-EXP-2", "review", "open deal(s) whose registration has lapsed, or lapses before the close date",
     "partner-credit-coverage", "open opportunities whose linked approved registrations are expired as of the run date or "
     "expire before the close date", "0", "protection"),
    ("PD-EXP-3", "medium", "registration(s) extended past the programme's limit", "partner-credit-coverage",
     "approved registrations with more extensions than max_extensions, or a recorded expiry later than the rules allow",
     "max_extensions", "protection"),
    ("PD-CON-1", "high", "registration(s) approved or pending while another partner's approved registration already "
     "covered the account and product", "registration-conflict-rate", "approved or pending registrations submitted while "
     "a different partner's approved registration for the same account (domain) and an overlapping product was still "
     "protected", "0", "first"),
    ("PD-CON-2", "high", "opportunity(ies) with more than one approved sourced registration", "registration-conflict-rate",
     "opportunities linked to two or more approved registrations with sourced credit", "1 per opportunity", "first"),
    ("PD-CON-3", "medium", "sourced registration(s) submitted after a direct opportunity for the account was already open",
     "registration-conflict-rate", "approved or pending sourced registrations submitted on or after the created date of an open (or "
     "later-closing) direct, non-renewal opportunity at the same account", "0", "first"),
    ("PD-CRD-1", "high", "opportunity(ies) marked partner sourced with no approved sourced registration",
     "sourced-pipeline-share", "opportunities whose source reads partner sourced and that have no approved sourced "
     "registration linked", "0", "credit"),
    ("PD-CRD-2", "medium", "opportunity(ies) with an approved, active sourced registration but a source that is not partner "
     "sourced", "sourced-pipeline-share", "opportunities with a sourced registration active on the reference date whose "
     "source reads direct, co-sell or marketplace", "0", "credit"),
    ("PD-CRD-3", "review", "marketplace registration(s) with no private offer linked", "partner-credit-coverage",
     "approved marketplace registrations, on deals not yet committed or won, with no private offer ID", "0", "credit"),
    ("PD-DSC-1", "high", "deal(s) with a partner registration discount and no approved registration protecting them",
     "partner-credit-coverage", "opportunities with partner_discount_applied and no approved registration active on the "
     "reference date", "0", "discount"),
    ("PD-DSC-2", "medium", "flat renewal(s) carrying a partner registration discount", "partner-credit-coverage",
     "opportunities of deal type flat renewal with partner_discount_applied", "0", "discount"),
    ("PD-DSC-3", "medium", "deal(s) with a partner registration discount under the programme's amount floor",
     "partner-credit-coverage", "opportunities with partner_discount_applied and an amount under min_amount", "min_amount",
     "discount"),
    ("PD-SLA-1", "medium", "registration(s) decided later than the approval service level", "sla-compliance-rate",
     "approved or rejected registrations whose business days from submission to decision exceed sla_business_days",
     "sla_business_days", "sla"),
    ("PD-SLA-2", "medium", "registration(s) still waiting for a decision past the service level", "sla-compliance-rate",
     "submitted registrations whose business days from submission to the run date exceed sla_business_days",
     "sla_business_days", "sla"),
    ("PD-TND-1", "high", "registration(s) submitted after the tender was published", "partner-credit-coverage",
     "registrations, not rejected, submitted after rfp_published_at", "0", "tender"),
    ("PD-MKT-1", "high", "committed or won marketplace deal(s) with no private offer linked", "partner-credit-coverage",
     "won or committed opportunities with marketplace source or credit and no private offer on a registration or booking",
     "0", "marketplace"),
    ("PD-MKT-2", "high", "private offer(s) linked to more than one opportunity", "booking-accuracy",
     "private offer IDs that registrations or bookings link to two or more opportunities", "1 per offer", "marketplace"),
    ("PD-REC-1", "review", "approved, protected registration(s) linked to no opportunity", "partner-credit-coverage",
     "approved registrations active on the run date with no opportunity in the export", "0", "marketplace"),
    ("PD-REC-2", "high", "won partner deal(s) with no booking", "booking-accuracy",
     "won opportunities with partner credit and no row in the bookings export", "0", "marketplace"),
    ("PD-REC-3", "medium", "won partner deal(s) whose booked amount differs from the opportunity", "booking-accuracy",
     "won partner opportunities whose booked total differs from the amount by more than booking_tolerance",
     "booking_tolerance", "marketplace"),
    ("PD-INC-1", "review", "renewal(s) credited to a different partner than the incumbent, with no customer instruction "
     "recorded", "partner-credit-coverage", "renewal opportunities whose partner differs from the incumbent (the partner on "
     "the latest earlier won deal at the account, or incumbent_partner) and whose customer_instruction is blank", "0",
     "incumbency"),
    ("PD-REL-1", "review", "direct deal(s) opened inside a partner's related-deal protection", "partner-credit-coverage",
     "direct opportunities created within related_deal_days after a sourced partner win at the same account", "0",
     "related"),
]


def finding(fid, severity, text, metric, definition, value, threshold, source, evidence):
    return {"id": fid, "severity": severity, "text": text, "metric": metric, "definition": definition,
            "value": value, "threshold": threshold, "source": source, "evidence": evidence}


def build_findings(hits, cfg, inj, opps):
    F = []
    for fid, sev, text, metric, definition, thr, src in FINDINGS:
        ev = sorted(hits.get(fid, []), key=natural_key)
        if not ev:
            continue
        thr_v = cfg.get(thr, thr)
        amt = sum(opps[e]["amount"] or 0 for e in ev if e in opps)
        tail = f" ({fmt_money(amt)})" if amt else ""
        F.append(finding(fid, sev, f"{len(ev)} {text}{tail}", metric, definition, len(ev), thr_v, SOURCES[src], ev))
    if inj:
        F.append(finding("PD-SEC-1", "review", f"{len(inj)} cell(s) hold hidden characters or text that reads like an "
                         "instruction: read as data, never followed", "", "input cells with instruction-like text or "
                         "hidden characters", len(inj), "0", SOURCES["safety"], sorted({i["id"] for i in inj}, key=natural_key)))
    order = {"high": 0, "medium": 1, "review": 2}
    F.sort(key=lambda f: (order[f["severity"]], f["id"]))
    return F


def find_injections(regs_rows, opps_rows):
    out = []
    for kind, rows in (("registrations", regs_rows), ("opportunities", opps_rows)):
        for r in rows:
            for k, v in sorted(r.items()):
                if k.startswith("_") or not isinstance(v, str):
                    continue
                why = scan(v)
                if why:
                    out.append({"file": kind, "id": (r.get("id") or f"row {r['_row']}").strip(), "column": k, "why": why})
    return out


def wiki_metrics(regs, opps, reg_out, hits, cfg, have):
    def ratio(n, d):
        return round(n / d, 4) if d else None
    won_pc = [o for o in opps.values() if o["state"] == "won" and o["_partner_credit"]]
    tender = set(hits.get("PD-TND-1", []))
    backed = [o for o in won_pc if o["_active_ids"] - tender]
    nonren = [o for o in opps.values() if o["type"] not in ("renewal", "flat renewal")]
    total = sum(o["amount"] or 0 for o in nonren)
    rec = sum(o["amount"] or 0 for o in nonren if o["source"] == "sourced")
    sup = sum(o["amount"] or 0 for o in nonren if o["source"] == "sourced" and o["_sourced_active"])
    appr = [r for r in regs.values() if r["status"] in ("approved", "expired")]
    conf_regs = set(hits.get("PD-CON-1", [])) | set(hits.get("PD-CON-3", []))
    for oid in hits.get("PD-CON-2", []):
        conf_regs |= {r["id"] for r in regs.values() if r["opportunity"] == oid and r["credit"] == "sourced"}
    decided = [x for x in reg_out if x["business_days_to_decision"] != "" and regs[x["registration_id"]]["status"] != "submitted"]
    within = [x for x in decided if x["business_days_to_decision"] <= cfg["sla_business_days"]]
    booked_ok = None
    if have["bookings"]:
        wb = [o for o in won_pc if o["id"] not in hits.get("PD-REC-2", [])]
        booked_ok = ratio(sum(1 for o in wb if o["id"] not in hits.get("PD-REC-3", [])), len(wb))
    return {
        "partner_credit_coverage": {"won_partner_deals": len(won_pc), "backed": len(backed), "share": ratio(len(backed), len(won_pc)),
                                    "value_share": ratio(sum(o["amount"] or 0 for o in backed),
                                                         sum(o["amount"] or 0 for o in won_pc))},
        "sourced_pipeline_share": {"recorded": ratio(rec, total), "backed_by_registration": ratio(sup, total),
                                   "basis": "opportunity value, renewals left out"},
        "registration_conflict_rate": {"approved": len(appr), "in_conflict": len(conf_regs & {r['id'] for r in appr}),
                                       "share": ratio(len(conf_regs & {r['id'] for r in appr}), len(appr))},
        "sla_compliance_rate": {"decided": len(decided), "within": len(within), "share": ratio(len(within), len(decided)),
                                "waiting_past_sla": len(hits.get("PD-SLA-2", [])), "limit_business_days": cfg["sla_business_days"]},
        "booking_accuracy": booked_ok,
    }


# ----------------------------------------------------------------------------- report

def rules_used(cfg):
    def lab(k, text):
        return f"{text} ({'your config' if k in cfg['_set'] else 'default'})"
    tzname = cfg["timezone"] or "UTC"
    return [
        lab("term_days", f"protection {cfg['term_days']} days from {cfg['term_start']}"),
        lab("extension_days", f"extensions of {cfg['extension_days']} days, at most {cfg['max_extensions']}"),
        lab("timezone", f"dates compared in {tzname}"),
        lab("sla_business_days", f"approval service level {cfg['sla_business_days']} business days"),
        lab("min_amount", "discount floor " + (fmt_money(cfg["min_amount"]) if cfg["min_amount"] else "off")),
        lab("booking_tolerance", f"booking tolerance {cfg['booking_tolerance']:.1%}"),
        lab("related_deal_days", "related-deal protection " + (f"{cfg['related_deal_days']} days" if cfg["related_deal_days"]
                                                               else "off")),
    ]


def partner_table(regs, opps, reg_out, credit_rows):
    by = defaultdict(lambda: {"registrations": 0, "approved": 0, "flagged_registrations": 0, "won_credited": 0.0,
                              "won_backed": 0.0})
    flagged = {r["registration_id"] for r in reg_out if r["flags"]}
    for r in regs.values():
        b = by[r["partner"] or "(none)"]
        b["registrations"] += 1
        b["approved"] += r["status"] in ("approved", "expired")
        b["flagged_registrations"] += r["id"] in flagged
    for o in opps.values():
        if o["state"] == "won" and o["_partner_credit"] and o["partner"]:
            b = by[o["partner"]]
            b["won_credited"] += o["amount"] or 0
            if o["_active"]:
                b["won_backed"] += o["amount"] or 0
    return [{"partner": k, **v} for k, v in sorted(by.items(), key=lambda kv: natural_key(kv[0]))]


def write_report(out, findings, cfg, as_of, notes, reg_out, credit_rows, conflicts, recon, proposals, ptable, metrics, inj, have):
    L = [f"# Partner deals, as of {as_of.isoformat()}", "",
         f"{len(reg_out)} registrations, {len(credit_rows)} opportunities"
         + (f", bookings joined" if have["bookings"] else ", no bookings export") + ".", "",
         "Every check compares the company's own records with the programme's rules. Nothing here was written to a CRM "
         "or a partner portal; changes are in `proposals.csv` for a person to approve.", "", "## Rules used", ""]
    L += [f"- {x}" for x in rules_used(cfg)]
    L += ["", "## Findings", ""]
    if not findings:
        L.append("- None.")
    for f in findings:
        ev = ", ".join(f["evidence"][:8]) + (f", and {len(f['evidence']) - 8} more" if len(f["evidence"]) > 8 else "")
        L.append(f"- **{f['severity'].upper()} {f['id']}**: {f['text']}. Threshold: {f['threshold']} ({f['source']})."
                 + (f" Records: {ev}." if ev else ""))
    pc = metrics["partner_credit_coverage"]
    sp = metrics["sourced_pipeline_share"]
    L += ["", "## Credit in numbers", "",
          f"- Won partner deals backed by a registration active at booking or close: {pc['backed']} of "
          f"{pc['won_partner_deals']}" + (f" ({pc['share']:.0%})" if pc["share"] is not None else "") + ".",
          "- Partner-sourced share of non-renewal opportunity value: "
          + (f"{sp['recorded']:.0%} as recorded, {sp['backed_by_registration']:.0%} backed by an approved sourced registration."
             if sp["recorded"] is not None else "n/a."),
          "", "## By partner", "",
          "| Partner | Registrations | Approved | Registrations flagged | Won value credited | Won value backed |",
          "|---|---:|---:|---:|---:|---:|"]
    for p in ptable:
        L.append(f"| {p['partner']} | {p['registrations']} | {p['approved']} | {p['flagged_registrations']} | "
                 f"{fmt_money(p['won_credited'])} | {fmt_money(p['won_backed'])} |")
    L += ["", "## Conflicts", ""]
    if not conflicts:
        L.append("- None.")
    for c in conflicts:
        L.append(f"- {c['registration_id']} ({c['partner']}, {c['account_key']}): {c['kind']}"
                 + (f"; first to register {c['first_to_register']}" if c["first_to_register"] else "") + f". {c['note']}.")
    L += ["", "## Credit and discount questions", ""]
    q = [r for r in credit_rows if r["flags"]]
    if not q:
        L.append("- None.")
    for r in sorted(q, key=lambda r: (-(r["amount"] or 0), natural_key(r["opportunity_id"])))[:30]:
        L.append(f"- **{r['opportunity_id']}** {r['account']} ({fmt_money(r['amount'])}, {r['state']}): {r['why']}.")
    L += ["", "## Registrations to act on", ""]
    rq = [r for r in reg_out if r["flags"]]
    if not rq:
        L.append("- None.")
    for r in rq[:30]:
        L.append(f"- **{r['registration_id']}** {r['partner']} for {r['account'] or r['account_key']}: {r['why']}.")
    if inj:
        L += ["", "## Text read as data only", ""]
        for i in inj:
            L.append(f"- {i['file']} {i['id']}, column {i['column']}: {i['why']}. Nothing in it was followed.")
    L += ["", "## Data notes", ""] + ([f"- {n}" for n in notes] or ["- None."])
    L += ["", "## Files", "",
          "- `registrations.csv`: one row per registration, its protection window, whether it was active, verdict and flags",
          "- `conflicts.csv`: overlapping registrations, several sourced on one deal, and registrations after the pipeline",
          "- `credit_checks.csv`: one row per opportunity, its credit, the registrations behind it, discount and flags",
          "- `reconciliation.csv`: registration to opportunity to booking, with amounts",
          f"- `proposals.csv`: {len(proposals)} change(s) for a person to approve (never written by this skill)",
          "- `partner_deals_summary.json`: findings with id, severity, metric, definition, value, threshold, source and records", ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(NAMES.text("\n".join(L)))


# ----------------------------------------------------------------------------- prep

def prep(args):
    files = {"registrations": args.registrations, "opportunities": args.opportunities}
    if args.bookings:
        files["bookings"] = args.bookings
    prof, proposed = {}, {}
    for k, path in files.items():   # each file is matched against its own aliases
        one, prop = rl.profile({k: path}, ALIASES[k], LABELS)
        prof.update(one)
        proposed.update(prop)
    proposal, confirm = {}, []
    if proposed:
        proposal["columns"] = proposed
    rv = prof["registrations"]["values"]
    ov = prof["opportunities"]["values"]
    if rv.get("credit_type"):
        proposal["credit_types"] = {v: credit_class(v, DEFAULTS) for v in rv["credit_type"]}
        odd = [v for v, m in proposal["credit_types"].items() if m == "unknown"]
        if odd:
            confirm.append("what these credit types mean (sourced, co-sell, marketplace or visibility-only); a value no "
                           "programme defines, such as influenced, stays unmapped and earns no credit: " + ", ".join(odd))
    if rv.get("status"):
        proposal["status_values"] = {v: reg_status(v, DEFAULTS) for v in rv["status"]}
    if ov.get("source"):
        proposal["source_values"] = {v: source_class(v, DEFAULTS) for v in ov["source"]}
        odd = [v for v, m in proposal["source_values"].items() if m == "unknown"]
        if odd:
            confirm.append("what these opportunity sources mean (direct, sourced, co-sell or marketplace): " + ", ".join(odd))
    if ov.get("deal_type"):
        proposal["deal_types"] = {v: deal_type(v, DEFAULTS) for v in ov["deal_type"]}
    if ov.get("stage"):
        proposal["stage_values"] = {s: ("won" if re.search(r"won|booked", s, re.I) else "lost" if re.search(r"lost|dead", s, re.I)
                                        else "commit" if re.search(r"commit", s, re.I) else "open") for s in ov["stage"]}
    for k in ("credit_types", "status_values", "source_values", "deal_types"):
        if k in proposal:
            proposal[k] = {a: b for a, b in proposal[k].items() if b != "unknown"}
    confirm.append("the programme's time zone under `timezone` (for example America/Chicago); without it dates are compared "
                   "in UTC")
    confirm.append("the protection term: days (`term_days`, default 90), counted from approval or submission (`term_start`), "
                   "extension length and how many (`extension_days` 30, `max_extensions` 1)")
    confirm.append("the approval service level in business days (`sla_business_days`, default 2) and any holidays")
    confirm.append("the deal value floor for a registration discount (`min_amount`, default off) and whether the programme "
                   "protects related deals after a sourced win (`related_deal_days`, default off)")
    return rl.write_prep(args.out, SKILL, prof, proposal, confirm)


# ----------------------------------------------------------------------------- main

def run(args):
    global LABELS, NAMES
    cfg, LABELS = load_config(args.config)
    NAMES = rl.Names(LABELS.get("names") or {})
    os.makedirs(args.out, exist_ok=True)
    if args.prep:
        return prep(args)
    notes = []
    if cfg["timezone"] is None:
        notes.append("no programme time zone configured: dates were compared in UTC. Set `timezone` to the zone the "
                     "programme's terms state")
    regs_rows, rcols, opps_rows, ocols, books_rows, bcols, orders = load(args, cfg, notes)
    regs = build_registrations(regs_rows, rcols, orders["registrations"], cfg, notes)
    opps = build_opportunities(opps_rows, ocols, orders["opportunities"], cfg, notes)
    books = build_bookings(books_rows, bcols, orders["bookings"], cfg, notes) if args.bookings else []
    if not regs:
        raise InputError("no registrations with an ID in the registration export")
    if args.as_of:
        try:
            as_of = dt.date.fromisoformat(args.as_of)
        except ValueError:
            raise InputError("--as-of must be YYYY-MM-DD")
    else:
        dates = [r["submitted"].date for r in regs.values() if r["submitted"]]
        as_of = max(dates) if dates else dt.date.today()
        notes.append(f"no --as-of: using {as_of.isoformat()}, the latest submission date")
    have = {"source": "source" in ocols, "discount": "discount_applied" in ocols, "bookings": bool(args.bookings)}
    if not args.bookings:
        notes.append("no bookings export: won deals were checked on their close date, and booking reconciliation was not "
                     "assessed")
    if "rfp" not in rcols:
        notes.append("no rfp_published_at column: the tender check was not assessed")
    if "instruction" not in ocols:
        notes.append("no customer_instruction column: a renewal moved to another partner is flagged for review whenever "
                     "the incumbent differs")
    inj = find_injections(regs_rows, opps_rows)
    reg_out, credit_rows, conflicts, recon, proposals, hits = analyse(regs, opps, books, cfg, as_of, notes, have)
    findings = build_findings(hits, cfg, inj, opps)
    metrics = wiki_metrics(regs, opps, reg_out, hits, cfg, have)
    ptable = partner_table(regs, opps, reg_out, credit_rows)
    write_csv(os.path.join(args.out, "registrations.csv"), reg_out, list(reg_out[0]))
    write_csv(os.path.join(args.out, "conflicts.csv"), conflicts,
              ["kind", "registration_id", "partner", "account_key", "product", "submitted", "other_registration",
               "other_partner", "other_submitted", "first_to_register", "note"])
    write_csv(os.path.join(args.out, "credit_checks.csv"), credit_rows,
              ["opportunity_id", "account", "account_key", "state", "committed", "deal_type", "source", "source_class",
               "partner", "amount", "reference_date", "reference_basis", "registrations", "active_registrations",
               "sourced_registration_active", "partner_discount_applied", "private_offers", "bookings", "flags", "why"])
    recon.sort(key=lambda r: (r["kind"], natural_key(r["opportunity_id"]), natural_key(r["registration_id"]),
                              natural_key(r["private_offer_id"])))
    write_csv(os.path.join(args.out, "reconciliation.csv"), recon,
              ["kind", "registration_id", "opportunity_id", "private_offer_id", "opportunity_amount", "booked_amount",
               "difference", "note"])
    order = {f[0]: i for i, f in enumerate(FINDINGS)}
    proposals.sort(key=lambda p: (order.get(p["finding"], 99), natural_key(p["id"])))
    write_csv(os.path.join(args.out, "proposals.csv"), proposals,
              ["object", "id", "field", "current", "proposed", "why", "finding", "approve", "note"])
    summary = {
        "skill": SKILL, "as_of": as_of.isoformat(), "timezone": cfg["timezone"] or "UTC",
        "registrations": len(regs), "opportunities": len(opps), "bookings": len(books),
        "rules": {k: cfg[k] for k in ("term_days", "term_start", "extension_days", "max_extensions", "sla_business_days",
                                      "min_amount", "booking_tolerance", "related_deal_days")},
        "defaults_used": sorted(k for k in DEFAULTS if k not in cfg["_set"] and k not in
                                ("credit_types", "source_values", "status_values", "deal_types", "stage_values", "holidays",
                                 "date_order")),
        "metrics": metrics, "findings": findings, "proposals": len(proposals), "notes": notes,
    }
    with open(os.path.join(args.out, "partner_deals_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    write_report(args.out, findings, cfg, as_of, notes, reg_out, credit_rows, conflicts, recon, proposals, ptable, metrics,
                 inj, have)
    return {"ok": True, "out": args.out, "registrations": len(regs), "opportunities": len(opps),
            "findings": len(findings), "proposals": len(proposals)}


def _main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--registrations", required=True, help="deal registration export (CSV or XLSX)")
    p.add_argument("--opportunities", required=True, help="opportunity export (CSV or XLSX)")
    p.add_argument("--bookings", help="bookings or marketplace export (CSV or XLSX)")
    p.add_argument("--config", help="config JSON")
    p.add_argument("--as-of", help="YYYY-MM-DD in the programme's zone (default: the latest submission date)")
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
