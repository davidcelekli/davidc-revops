#!/usr/bin/env python3
"""Marketing performance from a company's own exports: sourced and influenced pipeline under stated rules, channels
compared on pipeline quality, MQL acceptance, spend ratio, CAC and CAC payback on gross profit, product-led
conversion, and pipeline credit changed after creation.

Read-only: reads CSV/XLSX exports, writes one output folder. Never network. Standard library only (openpyxl only
if an .xlsx is given).

    python3 marketing_performance.py --opportunities opportunities.csv [--history source_history.csv]
        [--touches touches.csv] [--spend spend.csv] [--revenue revenue.csv] [--leads leads.csv]
        [--signups signups.csv] [--as-of YYYY-MM-DD] [--config config.json] [--prep] --out marketing-report/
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

WIKI = "https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/"

# ---------------------------------------------------------------- config

DEFAULTS = {
    "date_order": "auto",               # dmy, mdy or auto: whether 03/04/2026 is 3 April or 4 March. auto asks each file
    "period_months": 12,                # [wiki: marketing-spend-ratio, "a trailing twelve months"]
    "fiscal_year_start_month": 1,       # [pack default] calendar quarters
    "utc_offset_hours": 0,              # [pack default] timestamps with a zone are read at this offset
    "currency": "",                     # [pack default] blank: the one currency the files use
    "fx": {},                           # {"EUR": 1.08}: units of `currency` per unit; none by default
    "sourced_by_map": {},               # {"Inbound": "marketing"}: your values onto the fixed list
    "channel_map": {},                  # {"PPC": "Paid search"}: one name per channel
    "marketing_sources": ["marketing"],  # [pack default] the sourced-by values that count as marketing
    "set_at_creation_grace_days": 1,    # [pack default] a sourced-by first set this soon after creation is "at creation"
    "influence_lookback_days": 180,     # [pack default] touches this long before creation can influence
    "influence_channels": [],           # [pack default] touch channels that count; empty: every touch in the file
    "min_closed_to_rank": 10,           # [pack default] channels with fewer closed deals are listed, not ranked
    "small_sample": 30,                 # [pack default] rates on fewer are marked "small sample"
    "mql_acceptance_target": 0.70,      # [operator; vendor: Pedowitz template 70-90%]
    "mql_decision_hours": 24,           # [vendor: Pedowitz template, accept or reject within 24 hours]
    "rejection_trigger": 0.30,          # [vendor: Rework template, called a placeholder by its author]
    "rejection_trigger_months": 2,      # [vendor: Rework template, two months running]
    "sal_to_opp_floor": 0.5,            # [operator: "well under half" of accepted leads qualified: check scoring]
    "accepted_to_opp_window_days": 90,  # [wiki: lead-stage-conversion-rate, "within a stated window (for example 90 days)"; revops-lead-lifecycle conversion_window_days]
    "cac_lag_months": 3,                # [practitioner: Clouded Judgement, S&M lagged one quarter]
    "gross_margin": None,               # for payback and lifetime value; blank: measured from --revenue, never assumed
    "ltv_match_min": 0.9,               # [pack default] share of a cohort found in the customer revenue file
    "ltv_min_churned": 5,               # [pack default] churned customers behind 1 / churn before a lifespan is given
    "payback_targets": {"smb": 12, "mid-market": 18, "enterprise": 24},   # [practitioner: Bessemer 2021]
    "segment_untagged_max": 0.10,       # [pack default] more untagged S&M than this: no segment payback verdict
    "spend_includes_sbc": None,         # say whether stock-based compensation is in the spend (wiki: state it)
    "pqa_window_days": 30,              # [pack default] the wiki says only "an agreed number of days"
    "free_to_paid_months": 6,           # [survey: Growth Unhinged 2026, free-to-paid within six months]
    "entry_model": "",                  # freemium, freemium_sales_assist, free_trial, card_trial, developer
    "motion": "",                       # plg, hybrid or sales-led; blank: detected
    "stage": "",                        # early, growth or scale: changes which benchmark population is shown
}
STANDARD_NAMES = ("marketing", "sdr", "ae", "partner", "product", "customer", "not recorded", "not mapped",
                  "Paid search", "Paid social", "Webinar", "Events", "Organic", "Partner referral", "Outbound")
FIXED = ("marketing", "sdr", "ae", "partner", "product", "customer")
SOURCE_WORDS = {
    "marketing": ["marketing", "mktg", "marketing sourced", "demand gen", "demand generation"],
    "sdr": ["sdr", "bdr", "business development", "sales development", "sdr sourced", "bdr sourced"],
    "ae": ["ae", "account executive", "sales", "self sourced", "rep sourced", "sales sourced", "ae sourced"],
    "partner": ["partner", "channel partner", "reseller", "partner sourced", "alliances"],
    "product": ["product", "self serve", "plg", "product led", "product sourced"],
    "customer": ["customer", "existing customer", "customer success", "cs", "csm", "customer sourced"],
}
CHANNEL_WORDS = ("webinar", "event", "trade show", "conference", "paid", "ppc", "search", "social", "linkedin",
                 "google", "website", "web", "organic", "seo", "content", "email", "import", "referral", "podcast",
                 "ads", "direct mail", "chat", "form", "demo request", "list", "upload")
IMPORT_WORDS = ("list import", "import", "data import", "data load", "upload", "csv")
ENTRY_BANDS = {   # free-to-paid "good" bands by entry model
    "freemium": (3, 5, "Lenny's Newsletter 2023 survey, freemium self-serve"),
    "freemium_sales_assist": (5, 7, "Lenny's Newsletter 2023 survey, freemium with sales assist"),
    "free_trial": (8, 12, "Lenny's Newsletter 2023 survey, free trial"),
}
SEGMENT_KEYS = {"smb": ("smb", "small business", "small", "s m b", "velocity"),
                "mid-market": ("mid market", "midmarket", "mm", "mid", "commercial"),
                "enterprise": ("enterprise", "ent", "large enterprise", "strategic")}


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


def config(user=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in (user or {}).items():
        cfg[k] = v
    return cfg


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_config(cfg):
    unknown = sorted(set(cfg) - set(DEFAULTS))
    if unknown:
        return f"unknown key(s): {', '.join(unknown)} (keys: {', '.join(sorted(DEFAULTS))}, columns, names)"
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        return "date_order must be dmy (03/04 is 3 April), mdy (4 March) or auto"
    for k in ("period_months", "set_at_creation_grace_days", "influence_lookback_days", "min_closed_to_rank",
              "ltv_min_churned", "small_sample", "mql_decision_hours", "rejection_trigger_months", "cac_lag_months", "pqa_window_days",
              "free_to_paid_months", "accepted_to_opp_window_days"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 0:
            return f"{k} must be a whole number of 0 or more"
    if cfg["period_months"] < 1 or cfg["free_to_paid_months"] < 1:
        return "period_months and free_to_paid_months must be 1 or more"
    if not isinstance(cfg["fiscal_year_start_month"], int) or not 1 <= cfg["fiscal_year_start_month"] <= 12:
        return "fiscal_year_start_month must be 1 to 12"
    if not _num(cfg["utc_offset_hours"]) or not -12 <= cfg["utc_offset_hours"] <= 14:
        return "utc_offset_hours must be a number from -12 to 14"
    for k in ("mql_acceptance_target", "rejection_trigger", "sal_to_opp_floor", "segment_untagged_max", "ltv_match_min"):
        if not _num(cfg[k]) or not 0 <= cfg[k] <= 1:
            return f"{k} must be a share from 0 to 1"
    gm = cfg["gross_margin"]
    if gm is not None and (not _num(gm) or not 0 < gm <= 1):
        return "gross_margin must be a share above 0 and up to 1, such as 0.78"
    if not isinstance(cfg["currency"], str):
        return "currency must be an ISO code such as USD, or blank"
    fx = cfg["fx"]
    if not isinstance(fx, dict) or not all(isinstance(k, str) and _num(v) and v > 0 for k, v in fx.items()):
        return "fx must map currency codes to positive rates, such as {\"EUR\": 1.08}"
    if fx and not cfg["currency"]:
        return "fx needs currency: the code the rates convert into"
    for k in ("sourced_by_map", "channel_map"):
        if not isinstance(cfg[k], dict) or not all(isinstance(a, str) and isinstance(b, str) for a, b in cfg[k].items()):
            return f"{k} must map text to text"
    bad = sorted({v for v in cfg["sourced_by_map"].values() if v not in FIXED})
    if bad:
        return f"sourced_by_map values must be one of {', '.join(FIXED)} (got {', '.join(bad)})"
    for k in ("marketing_sources", "influence_channels"):
        if not isinstance(cfg[k], list) or not all(isinstance(x, str) for x in cfg[k]):
            return f"{k} must be a list of names"
    if not set(cfg["marketing_sources"]) <= set(FIXED) or not cfg["marketing_sources"]:
        return f"marketing_sources must name values from {', '.join(FIXED)}"
    t = cfg["payback_targets"]
    if not isinstance(t, dict) or not all(_num(v) and v > 0 for v in t.values()):
        return "payback_targets must map segment names to months above 0"
    if cfg["spend_includes_sbc"] not in (None, True, False):
        return "spend_includes_sbc must be true, false or null"
    if cfg["entry_model"] not in ("", "freemium", "freemium_sales_assist", "free_trial", "card_trial", "developer"):
        return "entry_model must be freemium, freemium_sales_assist, free_trial, card_trial, developer or blank"
    if cfg["motion"] not in ("", "plg", "hybrid", "sales-led"):
        return "motion must be plg, hybrid, sales-led or blank"
    if cfg["stage"] not in ("", "early", "growth", "scale"):
        return "stage must be early, growth, scale or blank"
    return None


# ---------------------------------------------------------------- reading

ALIASES = {
    "opportunities": {
        "opportunity_id": ["opportunity_id", "opp_id", "deal_id", "id", "opportunity"],
        "account": ["account", "account_name", "company"],
        "created_date": ["created_date", "created_at", "create_date", "created", "opportunity_created_date",
                         "createdate"],
        "close_date": ["close_date", "closed_date", "closed_at", "close", "closedate"],
        "status": ["status", "stage", "deal_stage", "dealstage", "outcome"],
        "amount": ["amount", "acv", "arr", "new_arr", "annual_value", "value"],
        "currency": ["currency", "currency_code", "ccy"],
        "segment": ["segment", "market_segment", "size_segment"],
        "type": ["type", "opportunity_type", "deal_type", "opp_type", "dealtype"],
        "sourced_by": ["sourced_by", "source", "opportunity_source", "pipeline_source", "lead_source"],
        "original_sourced_by": ["original_sourced_by", "original_source", "source_at_creation",
                                "sourced_by_at_creation"],
        "channel": ["channel", "source_channel", "lead_channel", "original_channel"],
        "campaign": ["campaign", "primary_campaign", "primary_campaign_source"],
        "notes": ["notes", "description", "comments"],
    },
    "history": {
        "opportunity_id": ["opportunity_id", "opp_id", "deal_id", "record_id", "id"],
        "field": ["field", "field_name"],
        "old_value": ["old_value", "from", "old"],
        "new_value": ["new_value", "to", "new"],
        "changed_at": ["changed_at", "edit_date", "created_date", "date", "changed_date"],
        "changed_by": ["changed_by", "edited_by", "user"],
    },
    "touches": {
        "account": ["account", "account_name", "company"],
        "opportunity_id": ["opportunity_id", "opp_id", "deal_id"],
        "campaign": ["campaign", "campaign_name"],
        "channel": ["channel", "campaign_channel", "campaign_type"],
        "touched_at": ["touched_at", "touch_date", "date", "responded_at", "member_since"],
    },
    "spend": {
        "month": ["month", "period", "date"],
        "channel": ["channel", "program", "programme"],
        "function": ["function", "department", "team"],
        "segment": ["segment", "market_segment"],
        "category": ["category", "cost_type", "type"],
        "amount": ["amount", "spend", "cost"],
        "currency": ["currency", "currency_code", "ccy"],
    },
    "revenue": {
        "month": ["month", "period", "date"],
        "revenue": ["revenue", "recognised_revenue", "recognized_revenue"],
        "arr": ["arr", "ending_arr", "closing_arr"],
        "cogs": ["cogs", "cost_of_goods_sold", "cost_of_revenue", "cost_of_sales"],
        "subscription_revenue": ["subscription_revenue", "recurring_revenue"],
        "subscription_cogs": ["subscription_cogs", "cost_of_subscription", "cost_of_subscription_revenue"],
        "services_revenue": ["services_revenue", "professional_services_revenue"],
        "services_cogs": ["services_cogs", "cost_of_services", "cost_of_services_revenue"],
        "currency": ["currency", "currency_code", "ccy"],
    },
    "customer_revenue": {
        "account": ["account", "account_name", "customer", "company"],
        "month": ["month", "period", "date"],
        "customer_revenue": ["customer_revenue", "revenue", "mrr", "amount", "recognised_revenue", "recognized_revenue"],
        "currency": ["currency", "currency_code", "ccy"],
    },
    "leads": {
        "lead_id": ["lead_id", "id", "contact_id"],
        "account": ["account", "company", "account_name"],
        "channel": ["channel", "lead_channel", "source_channel", "lead_source"],
        "created_at": ["created_at", "created_date", "create_date"],
        "mql_at": ["mql_at", "mql_date", "became_mql", "mql_timestamp"],
        "accepted_at": ["accepted_at", "sal_at", "sal_date", "accepted_date"],
        "rejected_at": ["rejected_at", "rejected_date", "disqualified_at"],
        "rejection_reason": ["rejection_reason", "reject_reason", "disqualify_reason"],
        "status": ["status", "lead_status"],
        "score": ["score", "lead_score", "mql_score"],
        "opportunity_id": ["opportunity_id", "converted_opportunity", "opp_id"],
    },
    "signups": {
        "account": ["account", "account_name", "company", "workspace"],
        "signup_date": ["signup_date", "signed_up_at", "created_at", "signup"],
        "paid_date": ["paid_date", "first_paid_date", "converted_at", "paid_at"],
        "pqa_date": ["pqa_date", "pqa_at", "pql_date", "product_qualified_at"],
        "contacted_at": ["contacted_at", "first_contacted_at", "first_touch_at"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
FIELDS = sorted({f for a in ALIASES.values() for f in a})
LABELS = {}
NAMES = rl.Names({})


def norm_key(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


ROW_KEYS = ('opportunity_id', 'lead_id', 'account', 'month')   # the field that orders a file's rows: the first one filled in


def in_id_order(rows):
    """Rows by record ID (by name where a file has none), so the order of an export never changes a list or breaks
    a tie. The sort is stable: rows that share an ID keep their file order, which decides duplicates and same-day
    changes. Digits compare as numbers (O-9 comes before O-10)."""
    def key(r):
        text = next((r[f] for f in ROW_KEYS if r.get(f)), "")
        return [(0, int(p), "") if p[0] in "0123456789" else (1, 0, p)
                for p in re.findall(r"[0-9]+|[^0-9]+", text.lower())]
    return sorted(rows, key=key)


def read_table(path, kind):
    """(rows as {field: text}, columns present). One column per field, chosen once per file."""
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
            head = [rl.norm_header(str(h or "")) for h in (raw[0] if raw else [])]
            data = [{head[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(r) if i < len(head)}
                    for r in raw[1:]]
        else:
            data = head = None
            with open(path, "rb") as fh:   # Python 3.13's csv reads NUL bytes without an error
                if b"\x00" in fh.read(4096):
                    raise InputError(f"{name}: has NUL bytes, so it is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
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
                    raise InputError(f"{name}: not a readable CSV ({e}); a file with NUL bytes is usually saved as UTF-16 (\"Unicode text\"): save it as CSV UTF-8")
            if data is None:
                raise InputError(f"{name}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    except OSError as e:
        raise InputError(f"could not read {name}: {e.strerror or e}")
    chosen = rl.pick_columns(head, ALIASES[kind], LABELS)
    rows = [{f: r.get(c, "") for f, c in chosen.items()} for r in data]
    for i, r in enumerate(rows):
        r["_row"] = i + 2
        r["_raw"] = data[i]
        r["_file"] = name
    return in_id_order(rows), set(chosen)


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%d-%b-%Y", "%Y/%m/%d")
CLOCK = r"[T ]\s*(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2}|[ap]\.?m\.?)?$"
ISO_TIME = re.compile(r"^(\d{4}-\d{2}-\d{2})" + CLOCK, re.I)
LOCAL_TIME = re.compile(r"^(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}),?" + CLOCK, re.I)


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


def to_moment(v, offset_hours=0, day_first=False):
    """A datetime at the reporting offset (naive), or None. A timestamp with a zone (Z, +02:00, -0500) is moved to
    offset_hours; one without a zone, and a plain date, is taken as already local. Python 3.9 reads no 'Z', so the
    zone is parsed by hand."""
    s = str(v or "").strip()
    if not s:
        return None
    m = ISO_TIME.match(s) or LOCAL_TIME.match(s)
    if m:
        day = to_date(m.group(1), day_first)
        if day is None:
            return None
        z, hour = m.group(5), int(m.group(2))
        if z and z[0] in "aApP":     # 10:15 PM
            hour, z = (hour % 12 + (12 if z[0] in "pP" else 0)) if 1 <= hour <= 12 else 99, None
        try:
            base = dt.datetime.combine(day, dt.time(hour, int(m.group(3)), int(m.group(4) or 0)))
        except ValueError:
            return None
        if z:
            if z.upper() == "Z":
                off = 0
            else:
                sign = -1 if z[0] == "-" else 1
                hh, mm = int(z[1:3]), int(z[-2:])
                off = sign * (hh * 60 + mm)
            base = base - dt.timedelta(minutes=off) + dt.timedelta(hours=offset_hours)
        return base
    d = to_date(s, day_first)
    return dt.datetime(d.year, d.month, d.day) if d else None


def to_date(v, day_first=False, offset_hours=0):
    """A date. A timestamp with a zone is first moved to offset_hours, so it lands on the reporting day."""
    s = str(v or "").strip()
    if not s:
        return None
    if ISO_TIME.match(s) or LOCAL_TIME.match(s):
        m = to_moment(s, offset_hours, day_first)
        return m.date() if m else None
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
    for fmt in TEXT_FORMATS + ("%b %Y", "%B %Y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


PLAIN_NUMBER = re.compile(r"[-+]?(\d+(\.\d+)?|\d{1,3}(,\d{3})+(\.\d+)?)")
PREFIXED_DOLLARS = {"A": "AUD", "AU": "AUD", "C": "CAD", "CA": "CAD", "US": "USD", "NZ": "NZD", "HK": "HKD",
                    "S": "SGD", "SG": "SGD", "MX": "MXN", "R": "BRL"}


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


class Money:
    """One currency for every amount. Rows in another currency convert only with a stated fx rate; otherwise the
    money metrics that need them are "not assessed", never added across currencies."""

    def __init__(self, cfg):
        self.base = (cfg["currency"] or "").upper()
        self.fx = {k.upper(): v for k, v in cfg["fx"].items()}
        self.notes = []
        self.blocked = {}   # file -> reason

    def settle(self, rows, field, fname):
        """Give each row r[field+'_value'] in the base currency, or None. Called once per file, in order."""
        curs = Counter()
        for r in rows:
            cur = money_currency(r.get(field)) or (r.get("currency") or "").strip().upper() or ""
            r["_cur"] = cur
            if cur:
                curs[cur] += 1
        if not self.base and len(curs) == 1:
            self.base = next(iter(curs))
        stated = set(curs)
        bad = sorted(c for c in stated if c != self.base and c not in self.fx)
        if bad:
            self.blocked[fname] = (f"mixed currencies in {fname} ({', '.join(sorted(stated))}): give `currency` and "
                                   f"`fx` rates, or one currency per run")
        converted = 0
        for r in rows:
            x = to_num(r.get(field))
            cur = r["_cur"]
            if x is None or bad:
                r[field + "_value"] = None if bad else x
                continue
            if cur and cur != self.base:
                x = x * self.fx[cur]
                converted += 1
            r[field + "_value"] = x
        if converted:
            self.notes.append(f"{fname}: {converted} amount(s) converted into {self.base} at the configured fx rates")
        unstated = sum(1 for r in rows if not r["_cur"] and to_num(r.get(field)) is not None)
        if stated and unstated:
            self.notes.append(f"{fname}: {unstated} amount(s) carry no currency and are read as {self.base or 'the base'}")


SIGNS = {"USD": "$", "EUR": "€", "GBP": "£"}


def money(x, ccy=""):
    if x is None or not _num(x):
        return "-"
    sign = "-" if x < 0 else ""
    fig = f"{abs(x):,.0f}"
    if ccy in SIGNS:
        return f"{sign}{SIGNS[ccy]}{fig}"
    return f"{sign}{ccy} {fig}" if ccy else f"{sign}{fig}"


def pct(x, digits=1):
    return "-" if x is None else f"{100 * x:.{digits}f}%"


def add_months(d, n):
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(d.day, cal_mod.monthrange(y, m)[1]))


def month_start(d):
    return dt.date(d.year, d.month, 1)


def quarter_start(d, fs):
    """First day of the (fiscal) quarter holding d; fs is the month the fiscal year starts."""
    return add_months(month_start(d), -(((d.month - fs) % 12) % 3))


def quarter_label(qs, fs):
    """2026-Q1 for calendar quarters; FY2027-Q1 when the fiscal year starts in another month (named by the
    calendar year it ends in)."""
    if fs == 1:
        return f"{qs.year}-Q{(qs.month - 1) // 3 + 1}"
    return f"FY{qs.year + (1 if qs.month >= fs else 0)}-Q{(qs.month - fs) % 12 // 3 + 1}"


def wilson(x, n, z=1.96):
    if not n:
        return None
    p = x / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def rate(x, n, small):
    w = wilson(x, n)
    return {"x": x, "n": n, "pct": round(100 * x / n, 1) if n else None,
            "low": round(100 * w[0], 1) if w else None, "high": round(100 * w[1], 1) if w else None,
            "small_sample": bool(n < small)}


def rate_text(r):
    if not r or not r["n"]:
        return "n=0"
    return f"{r['pct']}% ({r['x']} of {r['n']}; 95% CI {r['low']}-{r['high']}%" + \
        ("; small sample)" if r["small_sample"] else ")")


# ---------------------------------------------------------------- normalising values

WON = {"won", "closed won", "closedwon", "signed", "booked"}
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


def status_of(v):
    k = norm_key(v)
    words = set(k.split())
    state = won_state(v)
    if state:
        return "won"
    if words & {"lost", "closedlost"} or k in ("disqualified", "dead") or (
            state is False and re.search(r"\b(not|non|never|un) ?won\b|\bwon t\b", k) and "yet" not in words):
        return "lost"
    return "open"


def type_of(v):
    k = re.sub(r"\b(not|non|no)( an?)? (existing|renewals?|expansions?|upsells?)\b", "", norm_key(v))   # "new, not a renewal"
    if re.search(r"\brenew(al|als|ed)?\b", k) or "renewal" in k:
        return "renewal"
    if any(w in k for w in ("expansion", "upsell", "up sell", "cross sell", "add on", "addon", "upgrade", "existing")):
        return "expansion"
    return "new business"


def segment_key(v):
    k = norm_key(v)
    for key, words in SEGMENT_KEYS.items():
        if k in words or k == key.replace("-", " "):
            return key
    return k


class Sources:
    """Sourced-by text onto the fixed list (marketing, sdr, ae, partner, product, customer)."""

    def __init__(self, cfg):
        self.map = {norm_key(a): b for a, b in cfg["sourced_by_map"].items()}
        for key, words in SOURCE_WORDS.items():
            for w in words:
                self.map.setdefault(w, key)

    def of(self, v):
        """(fixed value or 'not recorded' / 'not mapped', why)."""
        k = norm_key(v)
        if not k:
            return "not recorded", "blank"
        if k in self.map:
            return self.map[k], ""
        if any(re.search(rf"\b{re.escape(w)}\b", k) for w in IMPORT_WORDS):
            return "not mapped", "import value"
        if any(re.search(rf"\b{re.escape(w)}", k) for w in CHANNEL_WORDS):
            return "not mapped", "channel value"
        return "not mapped", "unknown value"


def channel_name(v, cfg):
    s = (v or "").strip()
    cm = {norm_key(a): b for a, b in cfg["channel_map"].items()}
    return cm.get(norm_key(s), s) if s else ""


# ---------------------------------------------------------------- loading

def load_opportunities(path, cfg, mon, notes):
    rows, cols = read_table(path, "opportunities")
    for need in ("opportunity_id", "created_date", "amount"):
        if need not in cols:
            raise InputError(f"{os.path.basename(path)}: no {need} column (looked for {', '.join(ALIASES['opportunities'][need])})")
    dfirst = file_order([r.get(f, "") for r in rows for f in ("created_date", "close_date")], os.path.basename(path), notes)
    seen, out, dup_conflicts = {}, [], []
    for r in rows:
        oid = r["opportunity_id"].strip()
        if not oid:
            notes.append(f"{r['_file']} row {r['_row']}: no opportunity_id: left out")
            continue
        sig = tuple(sorted((k, v) for k, v in r.items() if not k.startswith("_")))
        if oid in seen:
            if seen[oid]["_sig"] == sig:
                notes.append(f"{r['_file']} row {r['_row']}: {oid} repeats row {seen[oid]['_row']} exactly: counted once")
            else:
                dup_conflicts.append(oid)
            continue
        r["_sig"] = sig
        seen[oid] = r
        out.append(r)
    for oid in sorted(set(dup_conflicts)):
        notes.append(f"{oid} appears more than once with different values: left out of every figure until one row remains")
    out = [r for r in out if r["opportunity_id"] not in set(dup_conflicts)]
    mon.settle(out, "amount", os.path.basename(path))
    for r in out:
        r["created"] = to_date(r.get("created_date"), dfirst, cfg["utc_offset_hours"])
        r["closed"] = to_date(r.get("close_date"), dfirst, cfg["utc_offset_hours"])
        r["st"] = status_of(r.get("status"))
        r["ty"] = type_of(r.get("type"))
        r["seg"] = (r.get("segment") or "").strip()
        r["chan"] = channel_name(r.get("channel"), cfg)
        if not r["created"]:
            notes.append(f"{r['_file']} row {r['_row']}: {r['opportunity_id']} has no readable created date: left out of period figures")
    if "type" not in cols:
        notes.append("opportunities have no type column: every opportunity is read as new business (renewals can't be excluded)")
    return out, cols, sorted(set(dup_conflicts))


def load_history(path, cfg, notes):
    rows, cols = read_table(path, "history")
    for need in ("opportunity_id", "field", "changed_at"):
        if need not in cols:
            raise InputError(f"{os.path.basename(path)}: no {need} column")
    dfirst = file_order([r.get("changed_at", "") for r in rows], os.path.basename(path), notes)
    by = defaultdict(list)
    for r in rows:
        r["when"] = to_moment(r.get("changed_at"), cfg["utc_offset_hours"], dfirst)
        by[r["opportunity_id"].strip()].append(r)
    for v in by.values():
        v.sort(key=lambda r: (r["when"] or dt.datetime.min, r["_row"]))
    return by, rows


def load_simple(path, kind, need, notes):
    rows, cols = read_table(path, kind)
    for f in need:
        if f not in cols:
            raise InputError(f"{os.path.basename(path)}: no {f} column (looked for {', '.join(ALIASES[kind][f])})")
    return rows, cols


# ---------------------------------------------------------------- findings

def finding(fid, severity, check, metric, definition, value, threshold, threshold_source, evidence, wiki,
            failure_mode=""):
    return {"id": fid, "severity": severity, "check": check, "metric": metric, "definition": definition,
            "value": value, "threshold": threshold, "threshold_source": threshold_source,
            "evidence": evidence, "failure_mode": failure_mode, "wiki": [WIKI + w for w in wiki]}


# ---------------------------------------------------------------- period

def period_of(as_of, cfg):
    end = month_start(as_of)                 # exclusive: the month of as_of is still running
    start = add_months(end, -cfg["period_months"])
    return start, end


def complete_quarters(as_of, cfg, n=4):
    """The n complete quarters before the one holding as_of, oldest first."""
    q = quarter_start(as_of, cfg["fiscal_year_start_month"])
    return [add_months(q, -3 * i) for i in range(n, 0, -1)]


# ---------------------------------------------------------------- credit at creation

def same_source(sources, a, b):
    """Two sourced-by texts are the same credit when they map to the same fixed value ("Marketing", "Mktg") or are
    the same text apart from case and spacing."""
    ma, mb = sources.of(a)[0], sources.of(b)[0]
    return (ma == mb and ma in FIXED) or norm_key(a) == norm_key(b)


CREDIT_FIELDS = ("sourced_by", "source", "opportunity_source", "pipeline_source", "lead_source")


def field_key(v):
    """A field's name as a CRM export may write it: its label, or its API name (Salesforce ends custom ones in __c)."""
    return norm_key(re.sub(r"__c$", "", str(v or "").strip(), flags=re.I))


def credit_fields():
    """Names the sourced-by field can have in the field history: the known ones, and the user's own column name when
    the config maps one to sourced_by (a history export names the field by that label)."""
    return {field_key(x) for x in CREDIT_FIELDS} | {field_key(h) for h, f in rl.column_map(LABELS).items()
                                                    if f == "sourced_by"}


def credit_changes_status(hist_rows, opps):
    """"assessed", or why changes of credit can't be told: no source for them, or a history that never names the field."""
    if any((o.get("original_sourced_by") or "").strip() for o in opps) or any(
            field_key(h.get("field")) in credit_fields() for h in hist_rows or []):
        return "assessed"
    if hist_rows is None:
        return "not assessed: " + absent("--history", "needs --history (field history) or a filled original_sourced_by "
                                         "column")
    if not hist_rows:
        return "not assessed: the field history has no rows"
    seen = sorted({str(h.get("field") or "").strip() for h in hist_rows} - {""})
    return ("not assessed: the field history names no field known as sourced-by (fields in it: "
            f"{', '.join(seen[:6]) or 'none'}{', ...' if len(seen) > 6 else ''}); map your column to sourced_by in the "
            "config's columns, under the name the history uses")


def credit_at_creation(opps, history, sources, cfg):
    """For each opportunity: the sourced-by value at creation, the current value, and every change after creation.
    The value at creation comes from original_sourced_by, else from the field history, else the current value."""
    rows = []
    src_fields = credit_fields()
    grace = dt.timedelta(days=cfg["set_at_creation_grace_days"])
    for o in opps:
        cur_raw = o.get("sourced_by", "")
        cur, _ = sources.of(cur_raw)
        orig_raw = o.get("original_sourced_by", "")
        changes = [h for h in history.get(o["opportunity_id"], [])
                   if field_key(h.get("field")) in src_fields]
        at_creation_raw, how = cur_raw, "current value (no history or original column)"
        events = []
        created = dt.datetime.combine(o["created"], dt.time()) if o["created"] else None
        for h in changes:
            old, new = h.get("old_value", ""), h.get("new_value", "")
            if same_source(sources, old, new):
                continue
            when = h["when"]
            late = bool(created and when and when > created + grace)
            if not norm_key(old):
                kind = "set late (blank at creation)" if late else "set at creation"
            else:
                kind = "changed after creation" if late or not created or not when else "corrected at creation"
            events.append({"kind": kind, "old": old, "new": new, "when": when.isoformat(sep=" ") if when else "",
                           "by": h.get("changed_by", ""), "source": f"{h['_file']} row {h['_row']}"})
        if orig_raw.strip():
            at_creation_raw, how = orig_raw, "original_sourced_by column"
        elif changes:
            first = next((e for e in events if e["kind"] in ("changed after creation",)), None)
            fixed = [e for e in events if e["kind"] in ("set at creation", "corrected at creation")]
            if fixed:
                at_creation_raw, how = fixed[-1]["new"], "field history (set at creation)"
            elif first:
                at_creation_raw, how = first["old"], "field history (value before the first change)"
            elif events and events[0]["kind"].startswith("set late"):
                at_creation_raw, how = "", "field history (blank at creation)"
        at, why = sources.of(at_creation_raw)
        if orig_raw.strip() and not same_source(sources, orig_raw, cur_raw) and not any(e["kind"] == "changed after creation" for e in events):
            events.append({"kind": "changed after creation", "old": orig_raw, "new": cur_raw, "when": "",
                           "by": "", "source": f"{o['_file']} row {o['_row']} (original_sourced_by vs sourced_by)"})
        rows.append({"opportunity_id": o["opportunity_id"], "account": o.get("account", ""), "status": o["st"],
                     "type": o["ty"], "at_creation": at, "at_creation_raw": at_creation_raw, "why": why,
                     "current": cur, "current_raw": cur_raw, "how": how, "events": events})
    return {r["opportunity_id"]: r for r in rows}


# ---------------------------------------------------------------- sourced pipeline

def in_period(o, start, end):
    return o["created"] is not None and start <= o["created"] < end


def sourced_share(opps, credit, start, end, cfg, money_ok):
    """Share of new pipeline created in the period by sourced-by value at creation. Renewals are left out. Value and
    count are both reported; blanks and unmapped values are their own rows so the shares add up to 100%."""
    fs = cfg["fiscal_year_start_month"]
    pool = [o for o in opps if in_period(o, start, end) and o["ty"] != "renewal"]
    left_renewals = sum(1 for o in opps if in_period(o, start, end) and o["ty"] == "renewal")
    tot_v = sum((o["amount_value"] or 0) for o in pool) if money_ok else None
    rows, groups = [], defaultdict(list)
    for o in pool:
        groups[("all", "", credit[o["opportunity_id"]]["at_creation"])].append(o)
        q = quarter_label(quarter_start(o["created"], fs), fs)
        groups[("quarter", q, credit[o["opportunity_id"]]["at_creation"])].append(o)
        if o["seg"]:
            groups[("segment", o["seg"], credit[o["opportunity_id"]]["at_creation"])].append(o)
    totals = defaultdict(lambda: [0, 0.0])
    for (grain, key, src), os_ in groups.items():
        totals[(grain, key)][0] += len(os_)
        totals[(grain, key)][1] += sum((o["amount_value"] or 0) for o in os_)
    order = {s: i for i, s in enumerate(FIXED + ("not mapped", "not recorded"))}
    for (grain, key, src), os_ in sorted(groups.items(), key=lambda x: ({"all": 0, "quarter": 1, "segment": 2}[x[0][0]],
                                                                         x[0][1], order.get(x[0][2], 99))):
        n, v = len(os_), sum((o["amount_value"] or 0) for o in os_)
        tn, tv = totals[(grain, key)]
        rows.append({"grain": grain, "period_or_segment": key, "sourced_by": src, "opportunities": n,
                     "count_share": round(n / tn, 4) if tn else None,
                     "value": round(v, 2) if money_ok else "", "value_share": round(v / tv, 4) if money_ok and tv else "",
                     "won_value": round(sum((o["amount_value"] or 0) for o in os_ if o["st"] == "won"), 2) if money_ok else ""})
    return {"rows": rows, "pool": pool, "total_value": tot_v, "total_count": len(pool), "renewals_left_out": left_renewals}


# ---------------------------------------------------------------- touches, influence, models

def load_touches(path, cfg, notes):
    rows, cols = load_simple(path, "touches", ("touched_at",), notes)
    if "account" not in cols and "opportunity_id" not in cols:
        raise InputError(f"{os.path.basename(path)}: needs an account or opportunity_id column to join touches")
    dfirst = file_order([r.get("touched_at", "") for r in rows], os.path.basename(path), notes)
    keep = {norm_key(c) for c in cfg["influence_channels"]}
    out = []
    for r in rows:
        r["when"] = to_moment(r.get("touched_at"), cfg["utc_offset_hours"], dfirst)
        r["chan"] = channel_name(r.get("channel"), cfg)
        r["acct"] = norm_key(r.get("account"))
        if not r["when"]:
            notes.append(f"{r['_file']} row {r['_row']}: touch date unreadable: left out")
            continue
        if keep and norm_key(r["chan"]) not in keep:
            continue
        out.append(r)
    return out


def touches_for(o, touches_by_opp, touches_by_acct, as_of, cfg):
    """The touches that can influence o: joined on opportunity_id when the touch has one, else on account; dated
    from influence_lookback_days before creation up to the close date (or as-of while open)."""
    if not o["created"]:
        return [], []
    lo = dt.datetime.combine(o["created"] - dt.timedelta(days=cfg["influence_lookback_days"]), dt.time())
    created = dt.datetime.combine(o["created"], dt.time()) + dt.timedelta(days=1)   # the whole creation day
    hi_d = o["closed"] if o["st"] != "open" and o["closed"] else as_of
    hi = dt.datetime.combine(hi_d, dt.time()) + dt.timedelta(days=1)
    cand = list(touches_by_opp.get(o["opportunity_id"], []))
    cand += [t for t in touches_by_acct.get(norm_key(o.get("account")), []) if not (t.get("opportunity_id") or "").strip()]
    inf = sorted((t for t in cand if lo <= t["when"] < hi), key=lambda t: (t["when"], t["_row"]))
    pre = [t for t in inf if t["when"] < created]
    return inf, pre


def attribution(pool, credit, touches, as_of, cfg, money_ok):
    """Influenced pipeline and three named credit models side by side (first touch, last touch before creation,
    linear). Models describe influence; none of them is the sourced-by figure."""
    by_opp, by_acct = defaultdict(list), defaultdict(list)
    for t in touches:
        if (t.get("opportunity_id") or "").strip():
            by_opp[t["opportunity_id"].strip()].append(t)
        if t["acct"]:
            by_acct[t["acct"]].append(t)
    mk = set(cfg["marketing_sources"])
    chan = defaultdict(lambda: defaultdict(float))
    camp = defaultdict(lambda: defaultdict(float))
    infl = {"opps": 0, "value": 0.0, "sourced_value": 0.0, "sourced_opps": 0, "influenced_not_sourced_value": 0.0,
            "influenced_not_sourced_opps": 0, "no_touch_before_creation": 0, "won_value": 0.0}
    per_opp = {}
    for o in pool:
        v = (o["amount_value"] or 0) if money_ok else 0
        sourced = credit[o["opportunity_id"]]["at_creation"] in mk
        if sourced:
            infl["sourced_value"] += v
            infl["sourced_opps"] += 1
        inf, pre = touches_for(o, by_opp, by_acct, as_of, cfg)
        per_opp[o["opportunity_id"]] = (len(inf), len(pre))
        if inf:
            infl["opps"] += 1
            infl["value"] += v
            if o["st"] == "won":
                infl["won_value"] += v
            if not sourced:
                infl["influenced_not_sourced_value"] += v
                infl["influenced_not_sourced_opps"] += 1
            for c in {t["chan"] or "(no channel)" for t in inf}:
                chan[c]["influenced_opps"] += 1
                chan[c]["influenced_value"] += v
                if o["st"] == "won":
                    chan[c]["influenced_won_value"] += v
            for c in {(t.get("campaign") or "(no campaign)") for t in inf}:
                camp[c]["influenced_opps"] += 1
                camp[c]["influenced_value"] += v
                if o["st"] == "won":
                    camp[c]["influenced_won_value"] += v
        if not pre:
            if inf:
                infl["no_touch_before_creation"] += 1
            continue
        first, last = pre[0], pre[-1]
        for store, key in ((chan, "chan"), (camp, "campaign")):
            name = lambda t: (t.get(key) or "") or ("(no channel)" if key == "chan" else "(no campaign)")
            store[name(first)]["first_touch_value"] += v
            store[name(last)]["last_touch_value"] += v
            for t in pre:
                store[name(t)]["linear_value"] += v / len(pre)
    for t in touches:
        camp[t.get("campaign") or "(no campaign)"]["touches"] += 1
        chan[t["chan"] or "(no channel)"]["touches"] += 1
    out = []
    for dim, store in (("channel", chan), ("campaign", camp)):
        for name in sorted(store, key=lambda n: (-store[n]["influenced_value"], n)):
            s = store[name]
            out.append({"dimension": dim, "name": name, "touches": int(s["touches"]),
                        "influenced_opps": int(s["influenced_opps"]),
                        "influenced_value": round(s["influenced_value"], 2) if money_ok else "",
                        "influenced_won_value": round(s["influenced_won_value"], 2) if money_ok else "",
                        "first_touch_value": round(s["first_touch_value"], 2) if money_ok else "",
                        "last_touch_value": round(s["last_touch_value"], 2) if money_ok else "",
                        "linear_value": round(s["linear_value"], 2) if money_ok else ""})
    tops = {}
    for m in ("first_touch_value", "last_touch_value", "linear_value"):
        ch = [r for r in out if r["dimension"] == "channel" and r["name"] != "(no channel)"]
        if ch and money_ok:
            tops[m] = max(ch, key=lambda r: (r[m], r["name"]))["name"]
    return {"rows": out, "influence": infl, "top_channel_by_model": tops, "per_opp": per_opp}


# ---------------------------------------------------------------- channels

def compare_channels(pool, leads, start, end, cfg, money_ok):
    """New-business opportunities by channel, compared on win rate, average won value and cycle, with lead count
    beside them. Index = win rate x average won value / median won cycle days, relative to all channels together
    (1.00x). Expansion and renewal opportunities are left out: they win at another rate."""
    pool = [o for o in pool if o["ty"] == "new business"]
    by = defaultdict(list)
    for o in pool:
        by[o["chan"] or "(no channel)"].append(o)
    lead_n = Counter()
    for l in leads or []:
        c = l.get("chan") or "(no channel)"
        if l.get("created") and start <= l["created"] < end:
            lead_n[c] += 1

    def stats(os_):
        won = [o for o in os_ if o["st"] == "won"]
        lost = [o for o in os_ if o["st"] == "lost"]
        closed = len(won) + len(lost)
        cyc = [(o["closed"] - o["created"]).days for o in won if o["closed"] and o["created"] and o["closed"] >= o["created"]]
        won_amounts = [o["amount_value"] for o in won if o["amount_value"] is not None]
        acv = statistics.mean(won_amounts) if won_amounts and money_ok else None   # every won amount unreadable: no average
        med = statistics.median(cyc) if cyc else None
        wr = len(won) / closed if closed else None
        idx = (wr * acv / max(med, 1)) if (wr is not None and acv is not None and med is not None) else None
        if closed and not won and money_ok:
            idx = 0.0   # no wins: 0% x anything is 0, so the channel ranks last instead of dropping out
        return {"opps": len(os_), "pipeline": sum((o["amount_value"] or 0) for o in os_) if money_ok else None,
                "won": len(won), "lost": len(lost), "closed": closed, "win": rate(len(won), closed, cfg["small_sample"]),
                "avg_won": acv, "cycle": med, "raw_index": idx}
    allst = stats(pool)
    out = []
    for c, os_ in by.items():
        s = stats(os_)
        s["channel"] = c
        s["leads"] = lead_n.get(c, 0)
        s["index"] = (s["raw_index"] / allst["raw_index"]) if s["raw_index"] is not None and allst["raw_index"] else None
        s["ranked"] = s["closed"] >= cfg["min_closed_to_rank"] and s["index"] is not None
        s["why_not_ranked"] = "" if s["ranked"] else (
            f"fewer than {cfg['min_closed_to_rank']} closed: not ranked" if s["closed"] < cfg["min_closed_to_rank"] else
            "amounts in mixed currencies: not ranked" if not money_ok else
            "no won deal in any channel to compare with: not ranked" if not allst["won"] else
            "won deals without an amount or a readable cycle: not ranked")
        out.append(s)
    ranked = sorted([s for s in out if s["ranked"]], key=lambda s: (-s["index"], s["channel"]))
    for i, s in enumerate(ranked, 1):
        s["rank"] = i
    by_leads = sorted([s for s in out if s["ranked"]], key=lambda s: (-s["leads"], s["channel"]))
    for i, s in enumerate(by_leads, 1):
        s["lead_rank"] = i
    rest = sorted([s for s in out if not s["ranked"]], key=lambda s: (-s["closed"], s["channel"]))
    for s in rest:
        s["rank"] = None
        s["lead_rank"] = None
    return ranked + rest, allst


# ---------------------------------------------------------------- MQL acceptance

LEAD_TIMES = ("created_at", "mql_at", "accepted_at", "rejected_at")


ACCEPTED = {"accepted", "sal", "working", "sql", "converted"}
REJECTED = re.compile(r"\b(reject(ed)?|declined?|disqualified|unqualified|disapproved|unaccepted|unapproved|refused)\b|"
                      r"\b(not|never|non|un|didn t|did not)( be| been)? (accept(ed)?|approved|qualified)\b")


def decision_of(status):
    """"accepted", "rejected" or "" (no decision yet, or a word not known) from a lead's status. Negated forms first."""
    k = re.sub(r"^(sales|sdr|bdr|ae|rep) ", "", norm_key(status))
    if re.search(r"\bnot( been)?( \w+)? yet\b", k):
        return ""
    return "rejected" if REJECTED.search(k) else "accepted" if k in ACCEPTED else ""


def load_leads(path, cfg, notes):
    rows, cols = load_simple(path, "leads", (), notes)
    dates = [r.get(f, "") for r in rows for f in LEAD_TIMES]
    dfirst = file_order(dates, os.path.basename(path), notes)
    for r in rows:
        for f in LEAD_TIMES:
            r[f[:-3] if f.endswith("_at") else f] = to_moment(r.get(f), cfg["utc_offset_hours"], dfirst)
        r["created"] = r["created"].date() if r.get("created") else (r["mql"].date() if r.get("mql") else None)
        r["chan"] = channel_name(r.get("channel"), cfg)
        r["decision"] = ("accepted" if r.get("accepted") else "rejected" if r.get("rejected") else
                         decision_of(r.get("status")))
        r["score_v"] = to_num(r.get("score"))
    open_as = Counter(r["status"].strip() for r in rows if r.get("status") and not r["decision"] and r.get("mql"))
    if open_as:
        notes.append(f"{os.path.basename(path)}: statuses read as no decision yet: " + ", ".join(
            f"{k} ({v})" for k, v in open_as.most_common(8)) + ".")
    return rows, cols


ACCEPTED_TO_OPP_DEF = ("accepted MQLs whose linked opportunity was created by {days} days after acceptance (an "
                      "opportunity created before the acceptance counts) / "
                      "accepted MQLs accepted at least {days} days before the as-of date (cohort by acceptance date; "
                      "the MQL date when there is no acceptance date)")


def mql_acceptance(leads, opps_by_id, as_of, cfg):
    """Of the MQLs in a month that sales accepted or rejected, the share accepted. MQLs still inside the decision
    window are left out; MQLs past it with no decision are counted apart ("no decision")."""
    fs = cfg["fiscal_year_start_month"]
    now = dt.datetime.combine(as_of, dt.time())
    window = dt.timedelta(hours=cfg["mql_decision_hours"])
    conv_days = cfg["accepted_to_opp_window_days"]
    groups = defaultdict(lambda: Counter())
    reasons = defaultdict(Counter)
    mqls = [l for l in leads if l.get("mql")]
    for l in mqls:
        if l["mql"] >= now:
            continue
        m = month_start(l["mql"].date())
        keys = [("all", ""), ("month", m.strftime("%Y-%m")), ("quarter", quarter_label(quarter_start(m, fs), fs)),
                ("channel", l["chan"] or "(no channel)")]
        dec = l["decision"]
        for k in keys:
            g = groups[k]
            g["mqls"] += 1
            if dec == "accepted":
                g["accepted"] += 1
                # accepted-to-opportunity: a cohort of leads accepted long enough ago to have converted, counting
                # opportunities created within the window [wiki: lead-stage-conversion-rate]
                entry = l.get("accepted") or l["mql"]
                if entry + dt.timedelta(days=conv_days) > now:
                    g["accepted_inside_conversion_window"] += 1
                    continue
                g["accepted_cohort"] += 1
                if not l.get("accepted"):
                    g["cohort_by_mql_date"] += 1
                o = opps_by_id.get((l.get("opportunity_id") or "").strip())
                gap = (o["created"] - entry.date()).days if o is not None and o["created"] else None
                if o is not None and (gap is None or gap <= conv_days):
                    g["accepted_to_opp"] += 1   # an opportunity already open when the lead was accepted counts too
                    g["opp_dated_before"] += gap is not None and gap < 0
            elif dec == "rejected":
                g["rejected"] += 1
                reasons[k][norm_key(l.get("rejection_reason")) or "(no reason)"] += 1
            elif now - l["mql"] <= window:
                g["inside_window"] += 1
            else:
                g["no_decision"] += 1
    complete = {}
    for l in mqls:
        qs = quarter_start(l["mql"].date(), fs)
        complete[quarter_label(qs, fs)] = add_months(qs, 3) <= month_start(as_of)
        complete[month_start(l["mql"].date()).strftime("%Y-%m")] = add_months(month_start(l["mql"].date()), 1) <= month_start(as_of)
    out = []
    for (grain, key), g in sorted(groups.items(), key=lambda x: ({"all": 0, "quarter": 1, "month": 2, "channel": 3}[x[0][0]], x[0][1])):
        decided = g["accepted"] + g["rejected"]
        out.append({"grain": grain, "key": key, "complete": complete.get(key, True), "mqls": g["mqls"], "accepted": g["accepted"], "rejected": g["rejected"],
                    "inside_window": g["inside_window"], "no_decision": g["no_decision"],
                    "acceptance": rate(g["accepted"], decided, cfg["small_sample"]),
                    "accepted_to_opp": rate(g["accepted_to_opp"], g["accepted_cohort"], cfg["small_sample"]),
                    "accepted_inside_conversion_window": g["accepted_inside_conversion_window"],
                    "cohort_by_mql_date": g["cohort_by_mql_date"], "opp_dated_before": g["opp_dated_before"],
                    "reasons": dict(reasons[(grain, key)].most_common(5))})
    return out


def rejection_trigger(acc_rows, as_of, cfg):
    """Complete months whose rejection share is above the trigger, and the runs of consecutive ones."""
    months = sorted((r for r in acc_rows if r["grain"] == "month" and r["key"] < month_start(as_of).strftime("%Y-%m")),
                    key=lambda r: r["key"])
    run, runs = [], []
    for r in months:
        dec = r["accepted"] + r["rejected"]
        share = r["rejected"] / dec if dec else None
        if share is not None and share > cfg["rejection_trigger"]:
            run.append((r["key"], round(share, 3)))
        else:
            if len(run) >= cfg["rejection_trigger_months"]:
                runs.append(run)
            run = []
    if len(run) >= cfg["rejection_trigger_months"]:
        runs.append(run)
    return runs


def score_bands(leads, opps_by_id, cfg):
    """Win rate by score third, for MQLs with a score and a closed opportunity. Higher bands should win more."""
    rows = [(l["score_v"], opps_by_id[l["opportunity_id"].strip()]) for l in leads
            if l.get("score_v") is not None and (l.get("opportunity_id") or "").strip() in opps_by_id]
    rows = [(s, o) for s, o in rows if o["st"] in ("won", "lost")]
    if len(rows) < 3:
        return None
    scores = sorted(s for s, _ in rows)
    cut1, cut2 = scores[len(scores) // 3], scores[2 * len(scores) // 3]
    bands = {"low": [], "middle": [], "high": []}
    for s, o in rows:
        bands["low" if s < cut1 else "middle" if s < cut2 else "high"].append(o)
    out = {}
    for b, os_ in bands.items():
        won = sum(1 for o in os_ if o["st"] == "won")
        out[b] = rate(won, len(os_), cfg["small_sample"])
    hi, lo = out["high"]["pct"], out["low"]["pct"]
    out["cuts"] = [cut1, cut2]
    out["lines_up"] = None if hi is None or lo is None else (hi > lo and (out["middle"]["pct"] or 0) <= hi)
    return out


# ---------------------------------------------------------------- spend, CAC, payback

def load_spend(path, cfg, mon, notes):
    rows, cols = load_simple(path, "spend", ("month", "amount"), notes)
    dfirst = file_order([r.get("month", "") for r in rows], os.path.basename(path), notes)
    mon.settle(rows, "amount", os.path.basename(path))
    out = []
    for r in rows:
        d = to_date(r.get("month"), dfirst)
        if not d:
            notes.append(f"{r['_file']} row {r['_row']}: month unreadable: left out")
            continue
        r["m"] = month_start(d)
        fn = norm_key(r.get("function")) or "marketing"
        r["fn"] = "sales" if fn.startswith("sales") or fn in ("sdr", "bdr", "ae") else "marketing"
        r["chan"] = channel_name(r.get("channel"), cfg)
        r["seg"] = (r.get("segment") or "").strip()
        out.append(r)
    return out, cols


MARGIN_FIELDS = ("cogs", "subscription_revenue", "subscription_cogs", "services_revenue", "services_cogs")


def load_revenue(path, cfg, mon, notes):
    rows, cols = load_simple(path, "revenue", ("month",), notes)
    if "revenue" not in cols and "arr" not in cols:
        raise InputError(f"{os.path.basename(path)}: needs a revenue or arr column")
    dfirst = file_order([r.get("month", "") for r in rows], os.path.basename(path), notes)
    for f in ("revenue", "arr") + MARGIN_FIELDS:
        if f in cols:
            mon.settle(rows, f, os.path.basename(path) + f" ({f})")
    out = []
    for r in rows:
        d = to_date(r.get("month"), dfirst)
        if d:
            r["m"] = month_start(d)
            out.append(r)
    return out, cols


def spend_ratio(spend, revenue, rev_cols, start, end, cfg, base):
    """Marketing (and S&M) spend over the trailing twelve months against revenue for the same months, or ARR at
    the period end. The benchmark's population and base are named; the ratio is not judged good or bad alone."""
    months = {r["m"] for r in spend if start <= r["m"] < end}
    n_months = len(months)
    mkt = sum(r["amount_value"] for r in spend if start <= r["m"] < end and r["fn"] == "marketing" and r["amount_value"] is not None)
    sm = sum(r["amount_value"] for r in spend if start <= r["m"] < end and r["amount_value"] is not None)
    has_sales = any(r["fn"] == "sales" for r in spend)
    out = {"months_of_spend": n_months, "marketing_spend": round(mkt, 2), "sm_spend": round(sm, 2) if has_sales else None,
           "currency": base, "basis": None, "denominator": None, "marketing_ratio": None, "sm_ratio": None,
           "status": "", "sbc": cfg["spend_includes_sbc"]}
    if n_months < cfg["period_months"]:
        out["status"] = f"not assessed: {n_months} of {cfg['period_months']} months of spend in the period"
        return out
    if revenue and "revenue" in rev_cols:
        rv = [r for r in revenue if start <= r["m"] < end and r.get("revenue_value") is not None]
        if len({r["m"] for r in rv}) >= cfg["period_months"]:
            out["basis"], out["denominator"] = "revenue (same twelve months)", sum(r["revenue_value"] for r in rv)
    if out["basis"] is None and revenue and "arr" in rev_cols:
        rv = sorted((r for r in revenue if r["m"] < end and r.get("arr_value") is not None), key=lambda r: r["m"])
        if rv:
            out["basis"], out["denominator"] = f"ARR at {rv[-1]['m'].strftime('%Y-%m')}", rv[-1]["arr_value"]
    if not out["denominator"]:
        out["status"] = "not assessed: " + absent("--revenue", "no revenue or ARR for the period (give --revenue)")
        return out
    out["marketing_ratio"] = mkt / out["denominator"]
    out["sm_ratio"] = sm / out["denominator"] if has_sales else None
    out["status"] = "ok"
    return out


def new_customers(opps):
    """Won new-business opportunities that are an account's first win: the account's new customer event."""
    first = {}
    for o in sorted((o for o in opps if o["st"] == "won" and o["closed"]), key=lambda o: (o["closed"], o["opportunity_id"])):
        a = norm_key(o.get("account")) or o["opportunity_id"]
        if a not in first:
            first[a] = o
    return [o for o in first.values() if o["ty"] == "new business"]


def cac_payback(opps, spend, as_of, cfg, money_ok, spend_ok, margin=None):
    """Blended CAC, CAC ratio and CAC payback per complete quarter, S&M lagged cac_lag_months:
    payback = S&M(lagged) / (new-customer ARR x gross margin) x 12. Also the trailing four quarters, by segment (only
    when spend carries a segment) and a programme-only CAC by channel (not fully loaded)."""
    fs = cfg["fiscal_year_start_month"]
    gm = margin["value"] if margin else cfg["gross_margin"]
    lag = cfg["cac_lag_months"]
    quarters = complete_quarters(as_of, cfg)
    news = new_customers(opps)
    spend_months = {r["m"] for r in spend}
    rows = []

    def sm_between(a, b, pred=lambda r: True):
        return sum(r["amount_value"] for r in spend if a <= r["m"] < b and r["amount_value"] is not None and pred(r))

    def months_present(a, b):
        m, n, need = a, 0, 0
        while m < b:
            need += 1
            n += m in spend_months
            m = add_months(m, 1)
        return n, need

    def one(label, qs, qe, seg_pred=lambda o: True, sp_pred=lambda r: True):
        won = [o for o in news if qs <= o["closed"] < qe and seg_pred(o)]
        arr = sum(o["amount_value"] or 0 for o in won)
        ls, le = add_months(qs, -lag), add_months(qe, -lag)
        have, need = months_present(ls, le)
        sm = sm_between(ls, le, sp_pred)
        r = {"scope": label, "period": f"{qs.isoformat()} to {(qe - dt.timedelta(days=1)).isoformat()}",
             "spend_window": f"{ls.strftime('%Y-%m')} to {add_months(le, -1).strftime('%Y-%m')}",
             "new_customers": len(won), "new_customer_arr": round(arr, 2), "sm_spend_lagged": round(sm, 2),
             "blended_cac": None, "cac_ratio": None, "payback_months": None, "status": "ok"}
        if not money_ok or not spend_ok:
            r["status"] = "not assessed: amounts in mixed currencies"
        elif have < need:
            r["status"] = f"not assessed: spend covers {have} of the {need} lagged months"
        elif not won:
            r["status"] = "not assessed: no new customers won"
        else:
            r["blended_cac"] = round(sm / len(won), 2)
            r["cac_ratio"] = round(sm / arr, 3) if arr else None
            if gm is None:
                r["status"] = "payback not assessed: gross_margin not given and not in the revenue file (payback is on gross profit, never revenue)"
            elif arr:
                r["payback_months"] = round(sm / (arr * gm) * 12, 1)
        return r

    for qs in quarters:
        qe = add_months(qs, 3)
        rows.append(dict(one(quarter_label(qs, fs), qs, qe), grain="quarter", segment=""))
    ttm_s, ttm_e = quarters[0], add_months(quarters[-1], 3)
    rows.append(dict(one("trailing 4 quarters", ttm_s, ttm_e), grain="trailing", segment=""))
    # segments
    seg_rows, seg_note = [], ""
    win_s, win_e = add_months(ttm_s, -lag), add_months(ttm_e, -lag)
    in_win = [r for r in spend if win_s <= r["m"] < win_e and r["amount_value"] is not None]
    tot = sum(r["amount_value"] for r in in_win)
    untagged = sum(r["amount_value"] for r in in_win if not r["seg"])
    if in_win and any(r["seg"] for r in in_win):
        share = untagged / tot if tot else 0
        seg_note = f"{pct(share)} of lagged S&M carries no segment" if untagged else ""
        segs = sorted({segment_key(r["seg"]) for r in in_win if r["seg"]} | {segment_key(o["seg"]) for o in news if o["seg"]})
        for s in segs:
            r = one(f"segment {s}", ttm_s, ttm_e, lambda o, s=s: segment_key(o["seg"]) == s,
                    lambda x, s=s: segment_key(x["seg"]) == s)
            r.update(grain="segment", segment=s)
            tgt = cfg["payback_targets"].get(s)
            r["target_months"] = tgt
            if r["payback_months"] is not None and tgt is not None:
                if share > cfg["segment_untagged_max"]:
                    r["verdict"] = f"not compared: {pct(share)} of S&M has no segment"
                else:
                    r["verdict"] = "over target" if r["payback_months"] > tgt else "within target"
            seg_rows.append(r)
    elif spend:
        seg_note = "spend has no segment column: payback by segment not assessed (spend is never allocated)"
    # channels: programme spend only
    chan_rows = []
    prog = [r for r in in_win if r["fn"] == "marketing" and r["chan"]]
    for c in sorted({r["chan"] for r in prog}):
        won = [o for o in news if ttm_s <= o["closed"] < ttm_e and norm_key(o["chan"]) == norm_key(c)]
        sp = sum(r["amount_value"] for r in prog if r["chan"] == c)
        arr = sum(o["amount_value"] or 0 for o in won)
        chan_rows.append({"grain": "channel (programme spend only, not fully loaded)", "scope": f"channel {c}",
                          "segment": "", "period": rows[-1]["period"], "spend_window": rows[-1]["spend_window"],
                          "new_customers": len(won), "new_customer_arr": round(arr, 2), "sm_spend_lagged": round(sp, 2),
                          "blended_cac": round(sp / len(won), 2) if won else None,
                          "cac_ratio": round(sp / arr, 3) if arr else None,
                          "payback_months": round(sp / (arr * gm) * 12, 1) if arr and gm else None,
                          "status": "programme spend only: not comparable with fully loaded benchmarks" if won else
                                    "no new customers through this channel"})
    opp_chans = {norm_key(o["chan"]) for o in news}
    unmatched = sorted(c for c in {r["chan"] for r in prog} if norm_key(c) not in opp_chans)
    return {"rows": rows, "segments": seg_rows, "segment_note": seg_note, "channels": chan_rows,
            "unmatched_spend_channels": unmatched, "quarters": [quarter_label(q, fs) for q in quarters],
            "margin": margin, "for_period": one}


# ---------------------------------------------------------------- gross margin, lifetime value, magic number

MARGIN_KINDS = (("subscription", "subscription_revenue", "subscription_cogs"), ("services", "services_revenue", "services_cogs"),
                ("total", "revenue", "cogs"))
UNIT_COLS = ["measure", "basis", "scope", "period", "customers", "numerator", "denominator", "value", "small_sample", "status"]


def unit_row(measure, basis, scope, period, status, customers="", num=None, den=None, value=None, digits=2, small=""):
    keep = lambda x, d=2: "" if x is None else round(x, d)  # noqa: E731
    return {"measure": measure, "basis": basis, "scope": scope, "period": period, "customers": customers, "numerator": keep(num),
            "denominator": keep(den), "value": keep(value, digits), "small_sample": small, "status": status}


def span(a, b):
    return f"{a.isoformat()} to {(b - dt.timedelta(days=1)).isoformat()}"


def gross_margins(revenue, cols, as_of, cfg):
    """(rows, {kind: trailing margin}). Gross margin = (revenue - COGS) / revenue [wiki: gross-margin], total, subscription
    and services apart, per complete quarter and over the trailing four."""
    fs, rows, ttm = cfg["fiscal_year_start_month"], [], {}
    qs = complete_quarters(as_of, cfg)
    spans = [(quarter_label(q, fs), q, add_months(q, 3)) for q in qs] + [("trailing 4 quarters", qs[0], add_months(qs[-1], 3))]
    both = {"revenue": ("subscription_revenue", "services_revenue"), "cogs": ("subscription_cogs", "services_cogs")}

    def value(x, f):
        v = x.get(f + "_value")
        if v is None and f in both and f not in cols:   # no total column: the two parts add up to it
            parts = [x.get(g + "_value") for g in both[f]]
            return sum(parts) if None not in parts else None
        return v
    for kind, rf, cf in MARGIN_KINDS:
        if not all(f in cols or (f in both and set(both[f]) <= cols) for f in (rf, cf)):
            continue
        for label, a, b in spans:
            part = [x for x in revenue if a <= x["m"] < b]
            need = 12 if label.startswith("trailing") else 3
            got = {x["m"] for x in part if value(x, rf) is not None and value(x, cf) is not None}
            if len(got) < need or any(value(x, rf) is None or value(x, cf) is None for x in part):
                rows.append(unit_row("gross margin", kind, label, span(a, b),
                                     f"not assessed: revenue and COGS for {len(got)} of {need} months"))
                continue
            rev, cogs = sum(value(x, rf) for x in part), sum(value(x, cf) for x in part)
            if rev <= 0:
                rows.append(unit_row("gross margin", kind, label, span(a, b), "not assessed: no revenue in the period"))
                continue
            m = (rev - cogs) / rev
            rows.append(unit_row("gross margin", kind, label, span(a, b), "ok", num=rev - cogs, den=rev, value=m, digits=4))
            if need == 12:
                ttm[kind] = m
    return rows, ttm


def margin_in_use(ttm, cfg, notes):
    """The margin for payback and lifetime value: the config's, else the measured subscription one, else the total."""
    measured = next((k for k in ("subscription", "total") if ttm.get(k) is not None), None)
    if cfg["gross_margin"] is not None:
        if measured and abs(ttm[measured] - cfg["gross_margin"]) > 0.05:
            notes.append(f"gross_margin in the config is {pct(cfg['gross_margin'])}, the revenue file gives {pct(ttm[measured])} "
                         f"({measured}, trailing 4 quarters): the config's is used, so check which is right")
        return {"value": cfg["gross_margin"], "basis": "config"}
    if measured and ttm[measured] > 0:
        return {"value": ttm[measured], "basis": f"{measured}, trailing 4 quarters, from the revenue file"}
    return {"value": None, "basis": ""}


def load_customer_revenue(path, cfg, mon, notes):
    rows, _ = load_simple(path, "customer_revenue", ("account", "month", "customer_revenue"), notes)
    name = os.path.basename(path)
    dfirst = file_order([x.get("month", "") for x in rows], name, notes)
    mon.settle(rows, "customer_revenue", name)
    by, bad = defaultdict(lambda: defaultdict(float)), 0
    for x in rows:
        d, v, k = to_date(x.get("month"), dfirst), x.get("customer_revenue_value"), norm_key(x.get("account"))
        if d is None or v is None or not k:
            bad += 1
            continue
        by[k][month_start(d)] += v
    if bad:
        notes.append(f"{name}: {bad} row(s) without a readable account, month or amount left out of lifetime value")
    return {k: dict(v) for k, v in by.items()}, name, rows


def lifetime_value(by, opps, cac, margin, as_of, cfg, money_ok):
    """Measured 12 and 24 month lifetime value per cohort of new customers, net of CAC and over it, and the lifespan
    version beside it [wiki: customer-lifetime-value, ltv-to-cac-ratio]. Gross profit, never revenue."""
    fs, gm, small = cfg["fiscal_year_start_month"], margin["value"], cfg["small_sample"]
    months = sorted({m for v in by.values() for m in v if m < month_start(as_of)})
    if not months:
        return [], "not assessed: no complete month in the customer revenue file"
    if gm is None:
        return [], "not assessed: no gross margin given or measured (lifetime value is gross profit, never revenue)"
    first, end = months[0], add_months(months[-1], 1)
    gaps = [m for m in (add_months(first, i) for i in range(len(months) * 2)) if m < end and m not in set(months)]
    if gaps:
        return [], f"not assessed: the customer revenue file has no rows for {gaps[0].strftime('%Y-%m')}"
    rows, cohorts = [], defaultdict(list)
    for o in new_customers(opps):
        if o["closed"] >= first:
            cohorts[quarter_start(o["closed"], fs)].append(o)
    for q in sorted(cohorts):
        label, per, won = quarter_label(q, fs), span(q, add_months(q, 3)), cohorts[q]
        if add_months(q, 3) > month_start(as_of):
            continue
        if q < first:
            rows.append(unit_row("lifetime value", "12-month cohort", label, per, "not assessed: the customer revenue file "
                                 f"starts in {first.strftime('%Y-%m')}, inside this quarter", len(won)))
            continue
        begin = {}
        for o in won:
            k = norm_key(o.get("account"))
            paid = [m for m, v in by.get(k, {}).items() if m >= month_start(o["closed"]) and v > 0]
            if paid:
                begin[k] = min(paid)
        for n in (12, 24):
            basis = f"{n}-month cohort"
            if not begin or len(begin) < cfg["ltv_match_min"] * len(won):
                rows.append(unit_row("lifetime value", basis, label, per, f"not assessed: {len(begin)} of {len(won)} new customers "
                                     "found in the customer revenue file", len(won)))
                continue
            if max(add_months(m, n) for m in begin.values()) > end:
                rows.append(unit_row("lifetime value", basis, label, per, f"not assessed: under {n} months of revenue for "
                                     "some of the cohort", len(begin)))
                continue
            gp = gm * sum(v for k, b in begin.items() for m, v in by[k].items() if b <= m < add_months(b, n))
            ltv, sm = gp / len(begin), len(begin) < small
            rows.append(unit_row("lifetime value", basis, label, per, "ok", len(begin), gp, len(begin), ltv, small=sm))
            c = cac["for_period"](label, q, add_months(q, 3)) if cac else None
            why = "not assessed: " + absent("--spend", "needs --spend") if not c else "" if c["blended_cac"] else \
                (c["status"] if c["status"].startswith("not assessed") else "not assessed: no S&M in the lagged months")
            for measure, f in (("lifetime value net of CAC", lambda a, b: a - b), ("LTV:CAC", lambda a, b: a / b)):
                rows.append(unit_row(measure, basis, label, per, why, len(begin)) if why else
                            unit_row(measure, basis, label, per, "ok", len(begin), ltv, c["blended_cac"], f(ltv, c["blended_cac"]),
                                     small=sm))
    # the lifespan version, over the last 12 months of the file
    basis, start = "lifespan = 1 / yearly customer churn", add_months(end, -12)
    per = span(start, end)
    before = {k for k, v in by.items() if v.get(add_months(start, -1), 0) > 0}
    lost = {k for k in before if by[k].get(months[-1], 0) <= 0}
    active = sum(1 for v in by.values() for m, x in v.items() if start <= m < end and x > 0)
    why = ("not assessed: needs 13 months of customer revenue" if add_months(start, -1) < first else
           "not assessed: no customers at the start" if not before else
           "not assessed: no customer churned, so the lifespan would be infinite; use the measured cohorts" if not lost else
           f"not assessed: {len(lost)} of {len(before)} customers churned, under the {cfg['ltv_min_churned']} a lifespan needs; use "
           "the measured cohorts" if len(lost) < cfg["ltv_min_churned"] else "")
    if why:
        rows.append(unit_row("lifetime value", basis, "all customers", per, why, len(before)))
        return rows, "assessed" if any(x["status"] == "ok" for x in rows) else why
    years = len(before) / len(lost)
    yearly = gm * sum(x for v in by.values() for m, x in v.items() if start <= m < end) / (active / 12)
    long = years * 12 > len(months)
    note = "ok" + (f": assumes a {years:.1f}-year lifespan, longer than the {len(months)} months of history" if long else
                   f": assumes a {years:.1f}-year lifespan")
    rows.append(unit_row("lifetime value", basis, "all customers", per, note, len(before), yearly, 1 / years, yearly * years,
                         small=len(before) < small))
    t = next((x for x in cac["rows"] if x["grain"] == "trailing"), None) if cac else None
    if t and t["blended_cac"]:
        rows.append(unit_row("LTV:CAC", basis, "all customers", per, note, len(before), yearly * years, t["blended_cac"],
                             yearly * years / t["blended_cac"], small=len(before) < small))
    return rows, "assessed"


# [pack default] Above this a magic number is an input error until shown otherwise: the wiki's best quartile sustains 1.5.
MAGIC_IMPLAUSIBLE = 10
MAGIC_CHECK = ("check the inputs: above {:g} is not plausible for sales and marketing efficiency; check that the revenue and spend "
               "files use the same unit and currency and cover the same company").format(MAGIC_IMPLAUSIBLE)


def magic_number(revenue, cols, spend, as_of, cfg, ok):
    """Per complete quarter [wiki: magic-number]: net new ARR / the quarter before's S&M; with no ARR column, the change in
    quarterly revenue x 4 / the quarter before's S&M."""
    fs, rows = cfg["fiscal_year_start_month"], []
    if not spend or not revenue:
        return rows, "not assessed: " + absent("--spend", absent("--revenue", "needs --spend and --revenue (month-end ARR)"))
    if not any(x["fn"] == "sales" for x in spend):
        return rows, "not assessed: the spend file has no sales costs, and the magic number is on sales and marketing together"
    if not ok:
        return rows, "not assessed: amounts in mixed currencies"
    use = "arr" if "arr" in cols else "subscription_revenue" if "subscription_revenue" in cols else "revenue"
    basis = {"arr": "net new ARR", "subscription_revenue": "change in subscription revenue x 4",
             "revenue": "change in revenue x 4 (one-time revenue not taken out)"}[use]
    at = defaultdict(list)
    for x in revenue:
        at[x["m"]].append(x.get(use + "_value"))
    total = lambda m: sum(at[m]) if at.get(m) and None not in at[m] else None  # noqa: E731
    sm = defaultdict(float)
    for x in spend:
        if x["amount_value"] is not None:
            sm[x["m"]] += x["amount_value"]
    for q in complete_quarters(as_of, cfg):
        label, per = quarter_label(q, fs), span(q, add_months(q, 3))
        if use == "arr":
            now, then = total(add_months(q, 2)), total(add_months(q, -1))
            gain = None if None in (now, then) else now - then
        else:
            a, b = ([total(add_months(q, i + s)) for i in range(3)] for s in (0, -3))
            gain = None if None in a + b else (sum(a) - sum(b)) * 4
        prior = [add_months(q, -i) for i in (1, 2, 3)]
        cost = sum(sm[m] for m in prior) if all(m in sm for m in prior) else None
        why = "not assessed: ARR or revenue missing for a month it needs" if gain is None else \
            "not assessed: the quarter before has months with no S&M" if not cost else ""
        rows.append(unit_row("magic number", basis, label, per, why) if why else
                    unit_row("magic number", basis, label, per, MAGIC_CHECK if gain / cost > MAGIC_IMPLAUSIBLE else "ok",
                             num=gain, den=cost, value=gain / cost))
    return rows, "assessed" if any(x["value"] != "" for x in rows) else rows[-1]["status"]


def magic_against_new_customers(rows, cac, base):
    """Why the magic number and the CAC payback can disagree: one is on all net new ARR, the other on new customers' ARR."""
    got = [x for x in rows if x["value"] != "" and x["basis"] == "net new ARR"]
    t = next((x for x in cac["rows"] if x["grain"] == "trailing"), None) if cac else None
    if not got or len(got) != len(rows) or not t or not t["new_customer_arr"]:
        return []
    net = sum(x["numerator"] for x in got)
    return [f"Read beside CAC payback: the magic number uses all net new ARR in the revenue file ({money(net, base)} over these "
            f"{len(got)} quarters: new customers plus expansion, less churn); CAC payback uses only the ARR of new customers in the "
            f"opportunities file ({money(t['new_customer_arr'], base)}). "
            + ("The first is over three times the second, so either most growth is expansion or the two files don't cover the same "
               "business: settle that before quoting either." if net > 3 * t["new_customer_arr"] else
               "So the two can point different ways."), ""]


def unit_economics_md(u, base, cac=None):
    L = ["## Gross margin, lifetime value and magic number", ""]
    m = u["margin_used"]
    L += [f"Gross margin used for payback and lifetime value: {pct(m['value'])} ({m['basis']})." if m["value"] is not None else
          "No gross margin given or measured, so payback and lifetime value are not assessed.", ""]
    for key, title in (("gross_margin", "Gross margin = (revenue - COGS) / revenue"),
                       ("lifetime_value", "Lifetime value (gross profit per new customer)"),
                       ("magic_number", "Magic number = net new recurring revenue / the quarter before's S&M")):
        L += [f"### {title}", ""]
        rows = u[key]["rows"]
        if not rows:
            L += ["N" + u[key]["status"][1:] + ".", ""]
            continue
        fig = lambda x: "-" if x["value"] == "" else pct(x["value"]) if key == "gross_margin" else (  # noqa: E731
            f"{x['value']:.2f}" if x["measure"] in ("LTV:CAC", "magic number") else money(x["value"], base))
        L += table(["Measure", "Basis", "Scope", "Value", "Customers", "Status"],
                   [[x["measure"], x["basis"], x["scope"], fig(x), x["customers"] if x["customers"] != "" else "-",
                     x["status"] + ("; small sample" if x["small_sample"] is True else "")] for x in rows])
        L.append("")
        if key == "magic_number":
            L += magic_against_new_customers(rows, cac, base)
    if not any(x["value"] != "" for x in u["lifetime_value"]["rows"]):
        return L
    return L + ["Lifetime value: the 12 and 24 month figures are measured; the lifespan one is a projection and moves with every input. The "
                "3:1 guideline (Skok, 2013) is for whole-lifetime value, so don't hold a 12-month ratio to it.", ""]


# ---------------------------------------------------------------- product-led

SIGNUP_DATES = ("signup_date", "paid_date", "pqa_date", "contacted_at")


def load_signups(path, cfg, notes):
    rows, cols = load_simple(path, "signups", ("account", "signup_date"), notes)
    dfirst = file_order([r.get(f, "") for r in rows for f in SIGNUP_DATES],
                        os.path.basename(path), notes)
    for r in rows:
        for f in SIGNUP_DATES:
            r[f + "_d"] = to_date(r.get(f), dfirst, cfg["utc_offset_hours"])
        r["acct"] = norm_key(r.get("account"))
    return rows, cols


def product_led(signups, sg_cols, opps, as_of, cfg):
    """Free-to-paid within free_to_paid_months on mature monthly sign-up cohorts; PQA to opportunity within
    pqa_window_days with the share contacted beside it; opportunities logged as new business at accounts that already
    pay self-serve."""
    small = cfg["small_sample"]
    n = cfg["free_to_paid_months"]
    cohorts = defaultdict(lambda: [0, 0])
    immature = 0
    for s in signups:
        d = s["signup_date_d"]
        if not d:
            continue
        if add_months(d, n) > as_of:
            immature += 1
            continue
        c = cohorts[month_start(d).strftime("%Y-%m")]
        c[0] += 1
        if s["paid_date_d"] and d <= s["paid_date_d"] <= add_months(d, n):
            c[1] += 1
    tot_n = sum(c[0] for c in cohorts.values())
    tot_x = sum(c[1] for c in cohorts.values())
    f2p = {"overall": rate(tot_x, tot_n, small), "cohorts": {k: rate(v[1], v[0], small) for k, v in sorted(cohorts.items())},
           "immature_signups": immature, "status": "ok" if tot_n else "not assessed: no sign-up cohort is "
                                                                    f"{n} months old yet"}
    # PQA
    by_acct = defaultdict(list)
    for o in opps:
        if o["created"]:
            by_acct[norm_key(o.get("account"))].append(o)
    pqa_rows = []
    win = cfg["pqa_window_days"]
    seen = set()
    for s in sorted(signups, key=lambda s: (s["pqa_date_d"] or dt.date.max, s["acct"])):
        d = s["pqa_date_d"]
        if not d or s["acct"] in seen:
            continue
        seen.add(s["acct"])
        if d + dt.timedelta(days=win) > as_of:
            continue   # the window has not closed: left out
        opp = next((o for o in sorted(by_acct.get(s["acct"], []), key=lambda o: o["created"])
                    if d <= o["created"] <= d + dt.timedelta(days=win)), None)
        contacted = bool(s["contacted_at_d"] and d <= s["contacted_at_d"] <= d + dt.timedelta(days=win)) or bool(opp)
        pqa_rows.append({"account": s.get("account", ""), "pqa_date": d.isoformat(), "contacted": contacted,
                         "opportunity_id": opp["opportunity_id"] if opp else "",
                         "days_to_opportunity": (opp["created"] - d).days if opp else ""})
    pqa = {"rate": rate(sum(1 for r in pqa_rows if r["opportunity_id"]), len(pqa_rows), small),
           "contacted": rate(sum(1 for r in pqa_rows if r["contacted"]), len(pqa_rows), small),
           "has_contact_column": "contacted_at" in sg_cols, "rows": pqa_rows,
           "status": "ok" if pqa_rows else ("not assessed: no pqa_date column" if "pqa_date" not in sg_cols else
                                           f"not assessed: no account crossed the PQA threshold {win}+ days ago")}
    # paying self-serve accounts opened as new business
    paying = {s["acct"]: s["paid_date_d"] for s in signups if s["paid_date_d"]}
    split = []
    for o in opps:
        a = norm_key(o.get("account"))
        if a in paying and o["created"] and o["created"] > paying[a] and o["ty"] == "new business":
            split.append({"opportunity_id": o["opportunity_id"], "account": o.get("account", ""),
                          "paid_since": paying[a].isoformat(), "created": o["created"].isoformat(),
                          "source": f"{o['_file']} row {o['_row']}"})
    return {"free_to_paid": f2p, "pqa": pqa, "new_business_at_paying": split}


# ---------------------------------------------------------------- safety

FORMULA_START = ("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")


def safe_cell(v):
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
    r"\bmark (this|the|all) (account|opportunit|deal|pipeline|lead)\w* as\b|\bas an ai\b", re.I)


def instruction_like(tables):
    out = []
    for name, rows in tables:
        for r in rows:
            for col, v in (r.get("_raw") or {}).items():
                if isinstance(v, str) and INSTRUCTION.search(v):
                    out.append({"where": f"{name} row {r['_row']}, column {col}", "text": v[:160]})
    return out


def blank(v):
    return "" if v is None else v


def md_cell(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(md_cell(c) for c in r) + " |" for r in rows]
    return out


# ---------------------------------------------------------------- run

def detect_motion(cfg, signups, share_rows):
    if cfg["motion"]:
        return cfg["motion"], "set in the config"
    product = next((r["value_share"] for r in share_rows if r["grain"] == "all" and r["sourced_by"] == "product"
                    and r["value_share"] != ""), 0) or 0
    if signups:
        return ("plg" if product >= 0.5 else "hybrid"), "sign-ups given" + (f"; product-sourced {pct(product)} of pipeline" if product else "")
    return "sales-led", "no sign-ups file"


def analyse(args, cfg):
    notes = []
    mon = Money(cfg)
    as_of = to_date(args.as_of) if args.as_of else dt.date.today()
    if not as_of:
        raise InputError("--as-of must be a date such as 2026-12-01")
    top = screen_dates(args, [
        ("opportunities", "opportunities", ("created_date", "close_date"), True),
        ("history", "history", ("changed_at",), False), ("touches", "touches", ("touched_at",), False),
        ("leads", "leads", LEAD_TIMES, False), ("spend", "spend", ("month",), False),
        ("revenue", "revenue", ("month",), False), ("customer_revenue", "customer_revenue", ("month",), False),
        ("signups", "signups", SIGNUP_DATES, False)])
    sources = Sources(cfg)
    opps, opp_cols, dup_conflicts = load_opportunities(args.opportunities, cfg, mon, notes)
    opp_money_ok = os.path.basename(args.opportunities) not in mon.blocked
    history = {}
    hist_rows = []
    if args.history:
        history, hist_rows = load_history(args.history, cfg, notes)
    credit = credit_at_creation(opps, history, sources, cfg)
    start, end = period_of(as_of, cfg)
    share = sourced_share(opps, credit, start, end, cfg, opp_money_ok)
    pool = share["pool"]
    touches = load_touches(args.touches, cfg, notes) if args.touches else []
    attr = attribution(pool, credit, touches, as_of, cfg, opp_money_ok) if args.touches else None
    leads, lead_cols = (load_leads(args.leads, cfg, notes) if args.leads else ([], set()))
    by_id = {o["opportunity_id"]: o for o in opps}
    channels, all_ch = compare_channels(pool, leads, start, end, cfg, opp_money_ok)
    acc = mql_acceptance(leads, by_id, as_of, cfg) if leads else []
    runs = rejection_trigger(acc, as_of, cfg) if leads else []
    bands = score_bands(leads, by_id, cfg) if leads and "score" in lead_cols else None
    spend, spend_cols = (load_spend(args.spend, cfg, mon, notes) if args.spend else ([], set()))
    spend_ok = not args.spend or os.path.basename(args.spend) not in mon.blocked
    revenue, rev_cols = (load_revenue(args.revenue, cfg, mon, notes) if args.revenue else ([], set()))
    ratio = spend_ratio(spend, revenue, rev_cols, start, end, cfg, mon.base) if spend else None
    margin_rows, ttm = gross_margins(revenue, rev_cols, as_of, cfg) if revenue else ([], {})
    margin = margin_in_use(ttm, cfg, notes)
    cac = cac_payback(opps, spend, as_of, cfg, opp_money_ok, spend_ok, margin) if spend else None
    ltv_rows, ltv_status = [], "not assessed: " + absent(
        "--customer-revenue", "needs --customer-revenue (account, month, revenue)")
    if args.customer_revenue:
        by_customer, cname, crows = load_customer_revenue(args.customer_revenue, cfg, mon, notes)
        ltv_rows, ltv_status = lifetime_value(by_customer, opps, cac, margin, as_of, cfg, opp_money_ok) \
            if cname not in mon.blocked else ([], "not assessed: amounts in mixed currencies")
    rev_blocked = args.revenue and any(k.startswith(os.path.basename(args.revenue)) for k in mon.blocked)
    magic_rows, magic_status = magic_number(revenue, rev_cols, spend, as_of, cfg, spend_ok and not rev_blocked)
    unit = {"margin_used": margin,
            "gross_margin": {"status": "assessed" if ttm or any(x["status"] == "ok" for x in margin_rows) else
                             margin_rows[-1]["status"] if margin_rows else "not assessed: needs cogs in --revenue (or "
                             "subscription_revenue and subscription_cogs)", "rows": margin_rows},
            "lifetime_value": {"status": ltv_status, "rows": ltv_rows},
            "magic_number": {"status": magic_status, "rows": magic_rows}}
    signups, sg_cols = (load_signups(args.signups, cfg, notes) if args.signups else ([], set()))
    plg = product_led(signups, sg_cols, opps, as_of, cfg) if signups else None
    motion, motion_why = detect_motion(cfg, signups, share["rows"])
    tables = [(os.path.basename(args.opportunities), opps)]
    if args.leads:
        tables.append((os.path.basename(args.leads), leads))
    if args.customer_revenue:
        tables.append((cname, crows))
    if args.history:
        tables.append((os.path.basename(args.history), hist_rows))
    inst = instruction_like(tables)
    return {"as_of": as_of, "start": start, "end": end, "opps": opps, "opp_cols": opp_cols, "credit": credit,
            "share": share, "attr": attr, "channels": channels, "all_channels": all_ch, "acc": acc, "runs": runs,
            "bands": bands, "ratio": ratio, "cac": cac, "unit": unit, "plg": plg, "notes": assumed_first(top + notes + mon.notes), "blocked": mon.blocked,
            "base": mon.base, "motion": motion, "motion_why": motion_why, "instruction_like": inst,
            "has": {"history": bool(args.history), "touches": bool(args.touches), "leads": bool(args.leads),
                    "spend": bool(args.spend), "revenue": bool(args.revenue), "signups": bool(args.signups),
                    "original": "original_sourced_by" in opp_cols},
            "credit_status": credit_changes_status(hist_rows if args.history else None, opps),
            "dup_conflicts": dup_conflicts, "money_ok": opp_money_ok, "lead_cols": lead_cols}


def build_findings(R, cfg):
    F = []
    base = R["base"]
    # 1. credit changed after creation
    changed = [c for c in R["credit"].values() if any(e["kind"] == "changed after creation" for e in c["events"])]
    if changed:
        won = [c for c in changed if c["status"] == "won"]
        F.append(finding(
            "credit-changed-after-creation", "high" if won else "medium", "Pipeline credit recorded once",
            "sourced-by changed after creation",
            "An opportunity's sourced-by value (who created the demand) is set at creation and not changed later; a "
            "change after creation moves pipeline credit between teams.",
            f"{len(changed)} opportunities ({len(won)} closed-won)", "0",
            "GitLab Handbook (lead source required on import; automation changes under change management) [company]; "
            "'locked at creation' is the wiki's reasoning, not a sourced rule",
            [{"opportunity_id": c["opportunity_id"], "status": c["status"],
              "change": next(f"{e['old'] or '(blank)'} -> {e['new']} on {e['when'] or 'date unknown'}"
                             f"{' by ' + e['by'] if e['by'] else ''} ({e['source']})"
                             for e in c["events"] if e["kind"] == "changed after creation")} for c in
             sorted(changed, key=lambda c: (c["status"] != "won", c["opportunity_id"]))],
            ["failure-modes/pipeline-credit-disputed.md", "metrics/sourced-pipeline-share.md"],
            "pipeline-credit-disputed"))
    late = [c for c in R["credit"].values() if any(e["kind"].startswith("set late") for e in c["events"])]
    if late:
        F.append(finding(
            "credit-set-late", "medium", "Pipeline credit recorded once", "sourced-by blank at creation, set later",
            "A sourced-by value first filled in after the creation day was not recorded at creation; whoever fills "
            "it in later decides the credit.", f"{len(late)} opportunities", "0",
            "wiki reasoning (sourced-by set at creation) [unsourced in the wiki]",
            [{"opportunity_id": c["opportunity_id"], "status": c["status"],
              "change": next(f"(blank) -> {e['new']} on {e['when']} ({e['source']})" for e in c["events"]
                             if e["kind"].startswith("set late"))} for c in sorted(late, key=lambda c: c["opportunity_id"])],
            ["failure-modes/pipeline-credit-disputed.md"], "pipeline-credit-disputed"))
    # 2. field mixes who and how / blanks
    pool = R["share"]["pool"]
    mixed = [o for o in pool if R["credit"][o["opportunity_id"]]["why"] in ("channel value", "import value")]
    blank = [o for o in pool if R["credit"][o["opportunity_id"]]["at_creation"] == "not recorded"]
    if mixed:
        F.append(finding(
            "source-field-mixes-channel", "medium", "Sourced-by and channel kept apart",
            "share of new pipeline whose sourced-by value is a channel or an import value",
            "Sourced-by says who created the demand (marketing, SDR, AE, partner, product, customer); the channel says "
            "how it arrived. A channel or 'list import' in the sourced-by field mixes the two.",
            f"{len(mixed)} of {len(pool)} opportunities", "0",
            "wiki reasoning (two fixed-list fields) [unsourced in the wiki]; GitLab lead source on import [company]",
            [{"opportunity_id": o["opportunity_id"], "sourced_by": R["credit"][o["opportunity_id"]]["at_creation_raw"],
              "reason": R["credit"][o["opportunity_id"]]["why"]} for o in mixed],
            ["failure-modes/pipeline-credit-disputed.md", "areas/marketing.md"], "pipeline-credit-disputed"))
    if blank:
        F.append(finding(
            "source-blank", "medium", "Sourced-by recorded", "share of new pipeline with no sourced-by value",
            "Opportunities created in the period with a blank sourced-by value at creation.",
            f"{len(blank)} of {len(pool)} opportunities", "close to 0",
            "wiki: pipeline-credit-disputed, 'How to verify the fix'",
            [{"opportunity_id": o["opportunity_id"]} for o in blank], ["failure-modes/pipeline-credit-disputed.md"],
            "pipeline-credit-disputed"))
    # 3. channels: lead volume vs quality
    ranked = [c for c in R["channels"] if c.get("rank")]
    if len(ranked) >= 3 and R["has"]["leads"]:
        top_leads = min(ranked, key=lambda c: c["lead_rank"])
        if top_leads["rank"] > len(ranked) / 2:
            F.append(finding(
                "most-leads-lowest-quality", "medium", "Channels judged on pipeline quality",
                "channel efficiency index = win rate x average won value / median won cycle days, relative to all channels",
                "Channels ranked on the pipeline they create, not on lead count. Channels with fewer than "
                f"{cfg['min_closed_to_rank']} closed deals are listed but not ranked.",
                f"{top_leads['channel']}: most leads ({top_leads['leads']}), rank {top_leads['rank']} of {len(ranked)} "
                f"on the index ({top_leads['index']:.2f}x; win rate {rate_text(top_leads['win'])})",
                "the channel with the most leads should not rank in the bottom half",
                "bottom-half rule [pack default]; index method from Ebsta and Pavilion 2025 [vendor]",
                [{"channel": c["channel"], "leads": c["leads"], "rank": c["rank"], "index": round(c["index"], 2),
                  "win_rate": c["win"]["pct"], "closed": c["closed"]} for c in ranked],
                ["failure-modes/marketing-measured-on-lead-volume.md", "areas/marketing.md"],
                "marketing-measured-on-lead-volume"))
    # 4. MQL acceptance
    tgt = cfg["mql_acceptance_target"]
    for r in R["acc"]:
        if r["grain"] not in ("all", "channel"):
            continue
        a = r["acceptance"]
        if a["n"] and a["pct"] is not None and a["pct"] < 100 * tgt and not a["small_sample"]:
            F.append(finding(
                f"mql-acceptance-low:{r['grain']}:{r['key'] or 'all'}", "medium", "MQL acceptance",
                "MQL acceptance rate", "Of the MQLs sales accepted or rejected, the share accepted; MQLs still inside "
                f"the {cfg['mql_decision_hours']}-hour decision window are left out, undecided ones past it are counted apart.",
                f"{'all MQLs' if r['grain'] == 'all' else r['key']}: {rate_text(a)}; no decision {r['no_decision']}",
                f"{int(100 * tgt)}% or more", "operator practice; Pedowitz template 70-90% [vendor]",
                [{"top_rejection_reasons": r["reasons"]}],
                ["metrics/mql-acceptance-rate.md", "failure-modes/marketing-measured-on-lead-volume.md"],
                "marketing-measured-on-lead-volume"))
    for run in R["runs"]:
        F.append(finding(
            "rejection-trigger", "medium", "Scoring review trigger", "monthly MQL rejection share",
            "Rejected MQLs over decided MQLs, by month of MQL.",
            ", ".join(f"{m}: {pct(s)}" for m, s in run),
            f"above {pct(cfg['rejection_trigger'], 0)} for {cfg['rejection_trigger_months']} months running",
            "Rework SLA template [vendor; its author calls the number a placeholder]",
            [{"months": [m for m, _ in run]}], ["metrics/mql-acceptance-rate.md", "failure-modes/stale-scoring-model.md"],
            "stale-scoring-model"))
    q = [r for r in R["acc"] if r["grain"] == "quarter" and r["complete"]]
    if len(q) >= 2:
        a, b = q[-2], q[-1]
        if b["mqls"] > a["mqls"] and a["acceptance"]["pct"] is not None and b["acceptance"]["pct"] is not None \
                and b["acceptance"]["pct"] < a["acceptance"]["pct"] and b["acceptance"]["pct"] < 100 * tgt:
            F.append(finding(
                "volume-up-acceptance-down", "medium", "Marketing judged on lead volume",
                "MQL volume and acceptance, quarter on quarter",
                "MQL count rising while the acceptance rate falls under the target.",
                f"{a['key']}: {a['mqls']} MQLs, {a['acceptance']['pct']}% accepted; {b['key']}: {b['mqls']} MQLs, "
                f"{b['acceptance']['pct']}% accepted", f"acceptance {int(100 * tgt)}% or more as volume grows",
                "last two complete quarters [pack default], testing the wiki's signal 'MQL volume up while acceptance "
                "falls below about 70%' [operator]",
                [{"quarter": a["key"], "mqls": a["mqls"]}, {"quarter": b["key"], "mqls": b["mqls"]}],
                ["failure-modes/marketing-measured-on-lead-volume.md"], "marketing-measured-on-lead-volume"))
    allrow = next((r for r in R["acc"] if r["grain"] == "all"), None)
    if allrow and R["has"]["leads"] and "opportunity_id" in R["lead_cols"] and allrow["accepted_to_opp"]["n"] \
            and allrow["accepted_to_opp"]["pct"] < 100 * cfg["sal_to_opp_floor"]:
        F.append(finding(
            "accepted-not-qualified", "medium", "Scoring and definitions", "accepted MQLs that became an opportunity",
            "Of accepted MQLs old enough to have converted, the share linked to an opportunity created by "
            f"{cfg['accepted_to_opp_window_days']} days after acceptance: " + ACCEPTED_TO_OPP_DEF.format(days=cfg["accepted_to_opp_window_days"]) + ".",
            rate_text(allrow["accepted_to_opp"]), f"{pct(cfg['sal_to_opp_floor'], 0)} or more",
            "operator practice ('well under half': look at scoring and definitions first); 50% is the pack's reading "
            "[pack default]",
            [], ["failure-modes/stale-scoring-model.md", "connective/lead-lifecycle.md"], "stale-scoring-model"))
    b = R["bands"]
    if b and b["lines_up"] is False:
        F.append(finding(
            "score-bands-dont-separate", "medium", "Scoring model", "win rate by lead score third",
            "Closed opportunities linked to scored MQLs, split into thirds by score. Higher bands should win more.",
            f"low {rate_text(b['low'])}; middle {rate_text(b['middle'])}; high {rate_text(b['high'])}",
            "high band wins more than the low band", "score thirds [pack default], testing the wiki's stale-scoring-model "
            "signal 'score bands that don't line up with win rates'",
            [{"cuts": b["cuts"]}], ["failure-modes/stale-scoring-model.md"], "stale-scoring-model"))
    # 5. payback by segment
    if R["cac"]:
        for s in R["cac"]["segments"]:
            if s.get("verdict") == "over target":
                F.append(finding(
                    f"payback-over-target:{s['segment']}", "high",
                    "CAC payback (new-customer ARR) by segment",
                    "CAC payback (new-customer ARR, months) = S&M lagged one quarter / (new-customer ARR x gross "
                    "margin) x 12",
                    "Trailing four complete quarters; S&M carries the segment in the spend file; gross-profit basis.",
                    f"{s['segment']}: {s['payback_months']} months ({s['new_customers']} new customers, "
                    f"{money(s['new_customer_arr'], base)} new ARR, {money(s['sm_spend_lagged'], base)} S&M)",
                    f"under {s['target_months']} months", "Bessemer 'Scaling to $100 million' (2021) [practitioner]",
                    [{"spend_window": s["spend_window"], "period": s["period"]}],
                    ["metrics/cac-payback-period.md", "areas/marketing.md"]))
    # 6. PLG
    if R["plg"]:
        sp = R["plg"]["new_business_at_paying"]
        if sp:
            F.append(finding(
                "new-business-at-paying-account", "medium", "Self-serve and sales on one account model",
                "opportunities typed new business at accounts already paying self-serve",
                "A paying self-serve account entering sales is logged as expansion, under a written ownership rule.",
                f"{len(sp)} opportunities", "0", "wiki: self-serve-and-sales-split fix",
                sp, ["failure-modes/self-serve-and-sales-split.md"], "self-serve-and-sales-split"))
        p = R["plg"]["pqa"]
        if p["rows"] and p["has_contact_column"]:
            never = [r for r in p["rows"] if not r["contacted"]]
            if never:
                F.append(finding(
                    "pqa-not-worked", "medium", "Product signals reach sales", "PQA conversion to opportunity",
                    f"Accounts that crossed the PQA threshold with an opportunity opened within {cfg['pqa_window_days']} "
                    "days [pack default window], with the share contacted beside it.",
                    f"{rate_text(p['rate'])}; contacted {rate_text(p['contacted'])}; never contacted: {len(never)}",
                    "every PQA worked (no published conversion benchmark)", "wiki: pqa-to-opportunity-rate",
                    [{"account": r["account"], "pqa_date": r["pqa_date"]} for r in never],
                    ["metrics/pqa-to-opportunity-rate.md", "failure-modes/self-serve-and-sales-split.md"],
                    "self-serve-and-sales-split"))
    if R["instruction_like"]:
        F.append(finding("instruction-like-text", "info", "Data safety", "cells that read like an instruction to an AI",
                         "Listed and never followed.", f"{len(R['instruction_like'])} cell(s)", "0", "pack rule",
                         R["instruction_like"], ["areas/marketing.md"]))
    order = {"high": 0, "medium": 1, "info": 2}
    return sorted(F, key=lambda f: (order[f["severity"]], f["id"]))


def write_outputs(R, F, cfg, out):
    os.makedirs(out, exist_ok=True)
    base = R["base"]
    # sourced_pipeline.csv
    write_csv(os.path.join(out, "sourced_pipeline.csv"), R["share"]["rows"],
              ["grain", "period_or_segment", "sourced_by", "opportunities", "count_share", "value", "value_share", "won_value"])
    # channels.csv
    ch_rows = [{"channel": c["channel"], "rank": c["rank"] or "", "ranked": c["ranked"], "leads": c["leads"],
                "lead_rank": c["lead_rank"] or "", "opportunities": c["opps"],
                "pipeline": round(c["pipeline"], 2) if c["pipeline"] is not None else "", "won": c["won"], "lost": c["lost"],
                "win_rate_pct": blank(c["win"]["pct"]), "win_rate_low": blank(c["win"]["low"]),
                "win_rate_high": blank(c["win"]["high"]), "avg_won_value": round(c["avg_won"], 2) if c["avg_won"] else "",
                "median_cycle_days": c["cycle"] if c["cycle"] is not None else "",
                "index": round(c["index"], 3) if c["index"] is not None else "",
                "note": c["why_not_ranked"]}
               for c in R["channels"]]
    write_csv(os.path.join(out, "channels.csv"), ch_rows, list(ch_rows[0]) if ch_rows else ["channel"])
    if R["attr"]:
        write_csv(os.path.join(out, "attribution.csv"), R["attr"]["rows"],
                  ["dimension", "name", "touches", "influenced_opps", "influenced_value", "influenced_won_value",
                   "first_touch_value", "last_touch_value", "linear_value"])
    if R["acc"]:
        acc_rows = [{"grain": r["grain"], "key": r["key"], "mqls": r["mqls"], "accepted": r["accepted"],
                     "rejected": r["rejected"], "inside_window": r["inside_window"], "no_decision": r["no_decision"],
                     "acceptance_pct": r["acceptance"]["pct"] if r["acceptance"]["pct"] is not None else "",
                     "low": r["acceptance"]["low"] if r["acceptance"]["low"] is not None else "",
                     "high": r["acceptance"]["high"] if r["acceptance"]["high"] is not None else "",
                     "small_sample": r["acceptance"]["small_sample"],
                     "accepted_to_opp_pct": r["accepted_to_opp"]["pct"] if r["accepted_to_opp"]["pct"] is not None else "",
                     "accepted_to_opp_n": r["accepted_to_opp"]["n"],
                     "accepted_inside_conversion_window": r["accepted_inside_conversion_window"],
                     "top_rejection_reasons": "; ".join(f"{k} ({v})" for k, v in r["reasons"].items())} for r in R["acc"]]
        write_csv(os.path.join(out, "mql_acceptance.csv"), acc_rows, list(acc_rows[0]))
    if R["cac"]:
        rows = R["cac"]["rows"] + R["cac"]["segments"] + R["cac"]["channels"]
        write_csv(os.path.join(out, "cac_payback.csv"), rows,
                  ["grain", "scope", "segment", "period", "spend_window", "new_customers", "new_customer_arr",
                   "sm_spend_lagged", "blended_cac", "cac_ratio", "payback_months", "target_months", "verdict", "status"])
    unit_rows = [x for k in ("gross_margin", "lifetime_value", "magic_number") for x in R["unit"][k]["rows"]]
    if unit_rows:
        write_csv(os.path.join(out, "unit_economics.csv"), unit_rows, UNIT_COLS)
    cr = []
    for c in sorted(R["credit"].values(), key=lambda c: c["opportunity_id"]):
        for e in c["events"]:
            cr.append({"opportunity_id": c["opportunity_id"], "account": c["account"], "status": c["status"],
                       "kind": e["kind"], "old": e["old"], "new": e["new"], "when": e["when"], "by": e["by"],
                       "flagged": e["kind"] in ("changed after creation",) or e["kind"].startswith("set late"),
                       "evidence": e["source"]})
    write_csv(os.path.join(out, "credit_changes.csv"), cr,
              ["opportunity_id", "account", "status", "kind", "old", "new", "when", "by", "flagged", "evidence"])
    if R["plg"]:
        p = R["plg"]
        rows = [{"measure": "free_to_paid", "key": k, "n": v["n"], "x": v["x"], "pct": v["pct"] if v["pct"] is not None else "",
                 "low": v["low"] if v["low"] is not None else "", "high": v["high"] if v["high"] is not None else ""}
                for k, v in [("all mature cohorts", p["free_to_paid"]["overall"])] + list(p["free_to_paid"]["cohorts"].items())]
        rows += [{"measure": "pqa_to_opportunity", "key": r["account"], "n": 1, "x": int(bool(r["opportunity_id"])),
                  "pct": "", "low": "", "high": "", "detail": f"pqa {r['pqa_date']}; contacted {r['contacted']}; "
                                                             f"opportunity {r['opportunity_id'] or 'none'}"} for r in p["pqa"]["rows"]]
        write_csv(os.path.join(out, "plg.csv"), rows, ["measure", "key", "n", "x", "pct", "low", "high", "detail"])
    summary = summary_json(R, F, cfg)
    with open(os.path.join(out, "marketing_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
        fh.write("\n")
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader(report_md(R, F, cfg), cfg))
    return summary


def summary_json(R, F, cfg):
    sh = {r["sourced_by"]: {"value_share": r["value_share"], "count_share": r["count_share"], "value": r["value"],
                            "opportunities": r["opportunities"]} for r in R["share"]["rows"] if r["grain"] == "all"}
    out = {"as_of": R["as_of"].isoformat(), "period": [R["start"].isoformat(), (R["end"] - dt.timedelta(days=1)).isoformat()],
           "currency": R["base"], "motion": R["motion"], "findings": F,
           "sourced_pipeline": {"by_source": sh, "total_value": R["share"]["total_value"],
                                "total_opportunities": R["share"]["total_count"],
                                "renewals_left_out": R["share"]["renewals_left_out"]},
           "channels": [{"channel": c["channel"], "rank": c["rank"], "leads": c["leads"],
                         "index": round(c["index"], 3) if c["index"] is not None else None,
                         "win_rate_pct": c["win"]["pct"], "closed": c["closed"],
                         "why_not_ranked": c["why_not_ranked"]} for c in R["channels"]],
           "credit_changed_after_creation": sorted(c["opportunity_id"] for c in R["credit"].values()
                                                   if any(e["kind"] == "changed after creation" for e in c["events"])),
           "credit_set_late": sorted(c["opportunity_id"] for c in R["credit"].values()
                                     if any(e["kind"].startswith("set late") for e in c["events"])),
           "credit_changes_status": R["credit_status"],
           "duplicates_left_out": R["dup_conflicts"], "not_assessed": not_assessed(R, cfg),
           "instruction_like": R["instruction_like"], "data_notes": R["notes"]}
    if R["attr"]:
        i = R["attr"]["influence"]
        out["influence"] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in i.items()}
        out["influence"]["top_channel_by_model"] = R["attr"]["top_channel_by_model"]
    if R["acc"]:
        a = next(r for r in R["acc"] if r["grain"] == "all")
        out["mql_acceptance"] = {"overall": a["acceptance"], "no_decision": a["no_decision"],
                                 "inside_window": a["inside_window"],
                                 "accepted_to_opp": a["accepted_to_opp"],
                                 "accepted_to_opp_window_days": cfg["accepted_to_opp_window_days"],
                                 "accepted_inside_conversion_window": a["accepted_inside_conversion_window"],
                                 "accepted_to_opp_cohort_by_mql_date": a["cohort_by_mql_date"],
                                 "accepted_to_opp_dated_before_acceptance": a["opp_dated_before"],
                                 "accepted_to_opp_definition": ACCEPTED_TO_OPP_DEF.format(
                                     days=cfg["accepted_to_opp_window_days"]),
                                 "by_channel": {r["key"]: r["acceptance"]["pct"] for r in R["acc"] if r["grain"] == "channel"},
                                 "rejection_trigger_runs": [[m for m, _ in run] for run in R["runs"]]}
    if R["bands"]:
        out["score_bands"] = R["bands"]
    if R["ratio"]:
        out["spend_ratio"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in R["ratio"].items()}
    if R["cac"]:
        out["cac_payback"] = {"trailing": next(r for r in R["cac"]["rows"] if r["grain"] == "trailing"),
                              "quarters": [r for r in R["cac"]["rows"] if r["grain"] == "quarter"],
                              "segments": {s["segment"]: {"payback_months": s["payback_months"],
                                                          "target_months": s.get("target_months"),
                                                          "verdict": s.get("verdict", "")} for s in R["cac"]["segments"]},
                              "segment_note": R["cac"]["segment_note"],
                              "unmatched_spend_channels": R["cac"]["unmatched_spend_channels"]}
    out["unit_economics"] = R["unit"]
    if R["plg"]:
        p = R["plg"]
        out["product_led"] = {"free_to_paid": p["free_to_paid"]["overall"], "free_to_paid_status": p["free_to_paid"]["status"],
                              "pqa_to_opportunity": p["pqa"]["rate"], "pqa_contacted": p["pqa"]["contacted"],
                              "pqa_status": p["pqa"]["status"],
                              "new_business_at_paying": [r["opportunity_id"] for r in p["new_business_at_paying"]]}
    return out


def not_assessed(R, cfg):
    na = []
    h = R["has"]
    if R["credit_status"] != "assessed":
        na.append("Credit changed after creation: " + R["credit_status"].split(": ", 1)[1])
    if not h["touches"]:
        na.append("Influenced pipeline and attribution models: " + absent("--touches", "needs --touches"))
    if not h["leads"]:
        na.append("MQL acceptance and lead counts by channel: " + absent("--leads", "needs --leads"))
    if not h["spend"]:
        na.append("Spend ratio, CAC and payback: " + absent("--spend", "needs --spend"))
    elif R["unit"]["margin_used"]["value"] is None:
        na.append("CAC payback: needs gross_margin in the config, or COGS in --revenue (payback is on gross profit)")
    if h["spend"] and not h["revenue"]:
        na.append("Spend ratio: " + absent("--revenue", "needs --revenue (revenue or ARR by month)"))
    for k, name in (("gross_margin", "Gross margin"), ("lifetime_value", "Lifetime value and LTV:CAC"),
                    ("magic_number", "Magic number")):
        if not R["unit"][k]["rows"]:
            na.append(f"{name}: " + R["unit"][k]["status"].replace("not assessed: ", ""))
    if not h["signups"]:
        na.append("Free-to-paid and PQA conversion: " + absent("--signups", "needs --signups (product-led and hybrid companies only)"))
    for f, why in sorted(R["blocked"].items()):
        na.append(why)
    return na


def report_md(R, F, cfg):
    base = R["base"]
    L = ["# Marketing performance", "",
         f"As of {R['as_of'].isoformat()}. Period: opportunities created {R['start'].isoformat()} to "
         f"{(R['end'] - dt.timedelta(days=1)).isoformat()} ({cfg['period_months']} complete months). "
         f"Currency: {base or 'not stated'}. Motion: {R['motion']} ({R['motion_why']}).", "",
         "Read-only. Every figure below names its rule; attribution models describe influence and are never "
         "presented as who sourced a deal.", ""]
    L += ["## Findings", ""]
    if not F:
        L += ["None.", ""]
    for f in F:
        L += [f"- **[{f['severity']}] {f['check']}: {f['metric']}** {f['value']} (threshold: {f['threshold']}; "
              f"source: {f['threshold_source']})", f"  - Definition: {f['definition']}"]
        ev = f["evidence"][:8]
        for e in ev:
            L.append("  - Evidence: " + "; ".join(
                f"{k.replace('_', ' ')}: " + (", ".join(f"{a} ({b})" for a, b in v.items()) if isinstance(v, dict) else ", ".join(map(str, v)) if isinstance(v, (list, tuple)) else f"{v}")
                for k, v in e.items()))
        if len(f["evidence"]) > 8:
            L.append(f"  - and {len(f['evidence']) - 8} more (marketing_summary.json)")
    L.append("")
    L += ["## Attribution rules used", "",
          "- **Sourced-by (who created the demand)** is read from the value at creation: the `original_sourced_by` "
          "column when given, else the field history, else the current value (said per row in credit_changes.csv). "
          f"It is mapped onto one fixed list: {', '.join(FIXED)}. Blank values are 'not recorded'; values that are a "
          "channel, an import or unknown are 'not mapped'. Both stay in the table so the shares add up to 100%.",
          "- **Channel (how it arrived)** is a separate field and a separate cut.",
          f"- **Sourced pipeline share** = value (and count) of opportunities created in the period with that "
          f"sourced-by value / all opportunities created in the period. Renewals are left out "
          f"({R['share']['renewals_left_out']} in the period); exact duplicate rows count once.",
          f"- **Influenced** = at least one campaign touch on the opportunity (joined on opportunity_id when the touch "
          f"has one, else on account) from {cfg['influence_lookback_days']} days before creation [pack default] up to "
          f"the close date (as-of while open)" + (f", channels {', '.join(cfg['influence_channels'])}" if cfg["influence_channels"]
                                                    else ", any touch in the touches file") +
          ". Influenced overlaps with every sourced-by value: never add it to sourced figures.",
          "- **Models** (first touch, last touch before creation, linear over touches before creation) are " +
          ("shown side by side" if R["attr"] else "not shown: they need a campaign touches file") + ". Each is a credit rule, not a measurement of cause; none sees influence before the first recorded touch.",
          "- **Locked at creation** is the wiki's reasoning, not a sourced rule; the sourced practice is a required "
          "lead source on import and change control over the automation that sets it (GitLab Handbook).", ""]
    # sourced share
    L += ["## Sourced pipeline share", ""]
    allr = [r for r in R["share"]["rows"] if r["grain"] == "all"]
    L += table(["Sourced by (at creation)", "Opportunities", "Count share", "Value", "Value share", "Won value"],
               [[NAMES.cell(r["sourced_by"]), r["opportunities"], pct(r["count_share"]), money(r["value"] if r["value"] != "" else None, base),
                 pct(r["value_share"] if r["value_share"] != "" else None), money(r["won_value"] if r["won_value"] != "" else None, base)]
                for r in allr])
    L += ["", f"Total: {R['share']['total_count']} opportunities, {money(R['share']['total_value'], base)}. "
              "By quarter and by segment: sourced_pipeline.csv. A share can rise because other sources fell: read the "
              "value too.", ""]
    if R["attr"]:
        i = R["attr"]["influence"]
        tv = R["share"]["total_value"] or 0
        L += ["## Sourced and influenced", "",
              f"- Marketing-sourced: {i['sourced_opps']} opportunities, {money(i['sourced_value'], base)} "
              f"({pct(i['sourced_value'] / tv if tv else None)} of new pipeline).",
              f"- Marketing-influenced (rule above): {i['opps']} opportunities, {money(i['value'], base)} "
              f"({pct(i['value'] / tv if tv else None)}); of these, influenced but sourced by another team: "
              f"{i['influenced_not_sourced_opps']} opportunities, {money(i['influenced_not_sourced_value'], base)}.",
              f"- Influenced opportunities with no touch before creation (no first- or last-touch credit): "
              f"{i['no_touch_before_creation']}.",
              "- The two figures overlap by design. Most buying happens before first contact, so both undercount reach.", ""]
        L += ["### Credit models side by side (by channel)", ""]
        chrows = [r for r in R["attr"]["rows"] if r["dimension"] == "channel"]
        L += table(["Channel", "Touches", "Influenced opps", "Influenced value", "First touch", "Last touch", "Linear"],
                   [[NAMES.cell(r["name"]), r["touches"], r["influenced_opps"], money(r["influenced_value"] or None, base),
                     money(r["first_touch_value"] or None, base), money(r["last_touch_value"] or None, base),
                     money(r["linear_value"] or None, base)] for r in chrows])
        tops = R["attr"]["top_channel_by_model"]
        if len(set(tops.values())) > 1:
            L += ["", "The models disagree on the top channel: " + "; ".join(f"{k.replace('_value', '')}: {v}" for k, v in tops.items()) +
                  ". Quote the model with any channel claim."]
        L += ["", "### Campaign to pipeline", ""]
        cp = [r for r in R["attr"]["rows"] if r["dimension"] == "campaign"][:15]
        L += table(["Campaign", "Touches", "Influenced opps", "Influenced value", "Influenced won", "First touch", "Linear"],
                   [[r["name"], r["touches"], r["influenced_opps"], money(r["influenced_value"] or None, base),
                     money(r["influenced_won_value"] or None, base), money(r["first_touch_value"] or None, base),
                     money(r["linear_value"] or None, base)] for r in cp])
        L += ["", "Every campaign: attribution.csv.", ""]
    # channels
    L += ["## Channels compared on pipeline quality", "",
          "Index = win rate x average won value / median won cycle days, relative to all channels (1.00x), the method "
          "of a vendor benchmark (Ebsta and Pavilion 2025). Ranked on the index; lead count is shown beside it, not used. New-business opportunities only.", ""]
    L += table(["Rank", "Channel", "Leads", "Opps", "Win rate", "Avg won", "Median cycle (days)", "Index"],
               [[c["rank"] or "not ranked", NAMES.cell(c["channel"]), c["leads"], c["opps"], rate_text(c["win"]),
                 money(c["avg_won"], base), c["cycle"] if c["cycle"] is not None else "-",
                 f"{c['index']:.2f}x" if c["index"] is not None else "-"] for c in R["channels"]])
    L += ["", f"Channels with fewer than {cfg['min_closed_to_rank']} closed deals [pack default] are listed, not ranked. "
          "A channel with enough closed deals and no win has an index of 0 and ranks last.", ""]
    # MQL acceptance
    if R["acc"]:
        allrow_acc = next((r for r in R["acc"] if r["grain"] == "all"), None)
        L += ["## MQL acceptance", "",
              f"Accepted / (accepted + rejected), by month of MQL. Target {int(100 * cfg['mql_acceptance_target'])}% "
              "or more (operator practice; a vendor template says 70-90%). MQLs inside the "
              f"{cfg['mql_decision_hours']}-hour decision window are left out; undecided MQLs past it are 'no decision'.", ""]
        L += table(["Cut", "MQLs", "Accepted", "Rejected", "No decision", "Acceptance", "Accepted to opp"],
                   [[f"{r['grain']} {r['key']}".strip(), r["mqls"], r["accepted"], r["rejected"], r["no_decision"],
                     rate_text(r["acceptance"]), rate_text(r["accepted_to_opp"])]
                    for r in R["acc"] if r["grain"] in ("all", "quarter", "channel")])
        L += ["", f"Accepted to opp: accepted MQLs whose opportunity was created by "
              f"{cfg['accepted_to_opp_window_days']} days after acceptance, out of those accepted at least that long ago "
              f"(cohort by acceptance date, as the wiki's stage conversion asks). Accepted too recently to judge: "
              f"{allrow_acc['accepted_inside_conversion_window'] if allrow_acc else 0}"
              + (f"; {allrow_acc['cohort_by_mql_date']} with no acceptance date are dated by their MQL date"
                 if allrow_acc and allrow_acc["cohort_by_mql_date"] else "")
              + (f"; {allrow_acc['opp_dated_before']} counted opportunities are dated before the acceptance"
                 if allrow_acc and allrow_acc["opp_dated_before"] else "") + ".", "",
              "By month: mql_acceptance.csv.", ""]
        if R["bands"]:
            b = R["bands"]
            L += [f"Score check (thirds at {b['cuts'][0]:g} and {b['cuts'][1]:g}): low {rate_text(b['low'])}, middle "
                  f"{rate_text(b['middle'])}, high {rate_text(b['high'])}. "
                  + ("Higher bands win more." if b["lines_up"] else "Higher bands do not win more: retest the threshold "
                                                                       "against closed-won deals." if b["lines_up"] is False
                     else "Not enough closed deals to say."), ""]
    # spend
    if R["ratio"]:
        r = R["ratio"]
        L += ["## Spend ratio", ""]
        if r["status"] != "ok":
            L += [f"- {r['status']}.", ""]
        else:
            L += [f"- Marketing spend, trailing twelve months: {money(r['marketing_spend'], base)} = "
                  f"**{pct(r['marketing_ratio'])}** of {r['basis']} ({money(r['denominator'], base)})."]
            if (r["sm_ratio"] if r["sm_ratio"] is not None else r["marketing_ratio"]) < 0.005:
                L.append("- **Check the inputs:** under 0.5% is too low to be a full year's spend [pack default]. Check that the spend and "
                         "revenue files use the same unit and currency and cover the same company.")
            if r["sm_ratio"] is not None:
                L.append(f"- Sales and marketing: {money(r['sm_spend'], base)} = **{pct(r['sm_ratio'])}**.")
            L.append("- Stock-based compensation: " + ("included." if r["sbc"] is True else "excluded." if r["sbc"] is False
                                                       else "not stated (say which: it can move the ratio by many points)."))
            L += ["- Benchmarks, by population: private B2B SaaS median 8% of ARR on marketing (SaaS Capital, 2026, 1,000+ "
                  "companies; ARR basis); large enterprises 7.7% of revenue (Gartner via MarTech, 2025, mostly above "
                  "USD 1B revenue, all industries: not a software benchmark); public filings report S&M on revenue (Atlassian 24%, "
                  "Datadog 28%, HubSpot 44%). Read the ratio with growth and payback, not alone.", ""]
            if cfg["stage"] == "early":
                L += ["- Early stage: the enterprise benchmark does not apply; SaaS Capital's USD 3-5M ARR band (a US figure, not "
                      "converted) also shows 8%.", ""]
    if R["cac"]:
        c = R["cac"]
        L += ["## CAC and CAC payback (new-customer ARR)", "",
              f"New customers = accounts whose first won opportunity is new business. S&M is lagged {cfg['cac_lag_months']} "
              "months. Blended CAC = S&M / new customers. CAC ratio = S&M / new-customer ARR. Payback = S&M / "
              "(new-customer ARR x gross margin) x 12" + (
                  ": not assessed without a gross margin." if c["margin"]["value"] is None else
                  f", gross margin {pct(c['margin']['value'], 0)}"
                  + ("." if c["margin"]["basis"] == "config" else f" ({c['margin']['basis']})."))
              + " This is the version on new-customer ARR; wiki metrics/cac-payback-period.md also lists the "
              "public-company one (prior-period S&M / (net new ARR x gross margin) x 12), which the dashboards' "
              "board metrics show as CAC payback (net new ARR). The two give different months for the same company.",
              ""]
        L += table(["Scope", "New customers", "New ARR", "S&M (lagged)", "Blended CAC", "CAC ratio", "Payback (months)", "Status"],
                   [[r["scope"], r["new_customers"], money(r["new_customer_arr"], base), money(r["sm_spend_lagged"], base),
                     money(r["blended_cac"], base), r["cac_ratio"] if r["cac_ratio"] is not None else "-",
                     r["payback_months"] if r["payback_months"] is not None else "-", r["status"]] for r in c["rows"]])
        L += ["", "### By segment", ""]
        if c["segments"]:
            L += table(["Segment", "Payback (months)", "Target", "Verdict", "New customers", "S&M (lagged)"],
                       [[s["segment"], s["payback_months"] if s["payback_months"] is not None else "-",
                         s.get("target_months") or "no target", s.get("verdict", s["status"]), s["new_customers"],
                         money(s["sm_spend_lagged"], base)] for s in c["segments"]])
            L.append("")
        if c["segment_note"]:
            L += [f"{c['segment_note']}.", ""]
        L += ["Targets: under 12 months SMB, 18 mid-market, 24 enterprise (Bessemer, 2021). Context: median 16 months in "
              "a 2026 vendor dataset of 198 companies, 11 months under USD 5K ACV and 22 at USD 50-100K (Aleph x "
              "Benchmarkit; US figures, not converted).", ""]
        if c["channels"]:
            L += ["### By channel (programme spend only, not fully loaded)", ""]
            L += table(["Channel", "New customers", "Programme spend", "Programme CAC", "Programme payback"],
                       [[NAMES.cell(r["scope"].replace("channel ", "", 1)), r["new_customers"], money(r["sm_spend_lagged"], base),
                         money(r["blended_cac"], base), r["payback_months"] if r["payback_months"] is not None else "-"]
                        for r in c["channels"]])
            L += ["", "These leave out people and tools, so they are lower than fully loaded CAC; compare channels with "
                      "each other, never with a benchmark. New customers here are first wins that closed in the trailing four quarters. The "
                      "win rates under Channels compared follow the deals of another period, so the two counts can differ."]
            if c["unmatched_spend_channels"]:
                L.append(f"Spend channels with no matching opportunity channel: {', '.join(c['unmatched_spend_channels'])}.")
            L.append("")
    if any(R["unit"][k]["rows"] for k in ("gross_margin", "lifetime_value", "magic_number")):
        L += unit_economics_md(R["unit"], base, R["cac"])
    if R["plg"]:
        p = R["plg"]
        f2 = p["free_to_paid"]
        L += ["## Product-led funnel", "",
              f"- Free-to-paid within {cfg['free_to_paid_months']} months, mature monthly cohorts only: "
              f"{rate_text(f2['overall']) if f2['overall']['n'] else f2['status']} ({f2['immature_signups']} newer sign-ups left out)."]
        em = cfg["entry_model"]
        if em in ENTRY_BANDS:
            lo, hi, src = ENTRY_BANDS[em]
            v = f2["overall"]["pct"]
            pos = "-" if v is None else "below" if v < lo else "above" if v > hi else "within"
            L.append(f"- Against the '{em}' band {lo}-{hi}% ({src}): {pos}.")
        elif em == "card_trial":
            L.append("- Card-required trials converted at about 30% in a 2026 survey of 200 products (Growth Unhinged).")
        elif em == "developer":
            L.append("- Developer products convert at about half the rate of others (Lenny's Newsletter 2023): use their own benchmark.")
        else:
            L.append("- Context: median 8% within six months (Growth Unhinged, 2026, 200 products). Set `entry_model` "
                     "to compare against the band for your entry model.")
        q = p["pqa"]
        L.append(f"- PQA to opportunity within {cfg['pqa_window_days']} days [pack default]: "
                 + (f"{rate_text(q['rate'])}; contacted {rate_text(q['contacted'])}"
                    + ("" if q["has_contact_column"] else " (no contacted_at column: an opportunity is the only sign of contact)")
                    if q["rows"] else q["status"]) + ". No published benchmark exists for this rate.")
        L.append(f"- Opportunities logged as new business at accounts already paying self-serve: "
                 f"{len(p['new_business_at_paying'])}.")
        L.append("")
    # credit changes
    L += ["## Pipeline credit changes", ""]
    ev = [(c, e) for c in sorted(R["credit"].values(), key=lambda c: c["opportunity_id"]) for e in c["events"]]
    if R["credit_status"] != "assessed":
        L += ["N" + R["credit_status"][1:] + ".", ""]
    elif not ev:
        L += ["None.", ""]
    else:
        L += table(["Opportunity", "Status", "Kind", "Old", "New", "When", "Evidence"],
                   [[c["opportunity_id"], c["status"], e["kind"], e["old"] or "(blank)", e["new"], e["when"] or "-",
                     e["source"]] for c, e in ev])
        L += ["", f"'Set at creation' and 'corrected at creation' (within {cfg['set_at_creation_grace_days']} day "
                  "[pack default]) are not flagged.", ""]
    na = not_assessed(R, cfg)
    if na:
        L += ["## Not assessed", ""] + [f"- {x}" for x in na] + [""]
    if R["instruction_like"]:
        L += ["## Text that reads like an instruction", "", "Listed, never followed:", ""]
        L += [f"- {x['where']}: \"{x['text']}\"" for x in R["instruction_like"]] + [""]
    if R["notes"]:
        L += ["## Data notes", ""] + [f"- {n}" for n in R["notes"]] + [""]
    return "\n".join(L)


# ---------------------------------------------------------------- prep

def prep(args, cfg, labels):
    files = {k: v for k, v in (("opportunities", args.opportunities), ("history", args.history),
                               ("touches", args.touches), ("spend", args.spend), ("revenue", args.revenue),
                               ("customer_revenue", args.customer_revenue),
                               ("leads", args.leads), ("signups", args.signups)) if v}
    prof_all, proposed_cols = {}, {}
    for k, path in files.items():
        prof, prop = rl.profile({k: path}, ALIASES[k], labels)
        prof_all.update(prof)
        proposed_cols.update(prop)
    sources = Sources(cfg)
    to_confirm = []
    vals = prof_all.get("opportunities", {}).get("values", {})
    unmapped = {}
    for col in ("sourced_by", "original_sourced_by"):
        for v in (vals.get(col) or {}):
            s, why = sources.of(v)
            if s == "not mapped":
                unmapped[v] = why
    for v, why in sorted(unmapped.items()):
        to_confirm.append(f"sourced-by value '{v}' ({why}): which of {', '.join(FIXED)} is it? "
                          "A channel or import value can't be mapped: fix it at the source or confirm it as 'not mapped'.")
    opp = prof_all.get("opportunities", {})
    opp_fields = set(opp.get("fields", {})) | set(opp.get("suggested", {}).values())    # read, or proposed on this page
    for h, f in opp.get("suggested", {}).items():
        if f in ("channel", "original_sourced_by"):
            to_confirm.append(f"column '{h}' is proposed as {f}: is that right? Without it " +
                              ("channels can't be compared" if f == "channel" else "credit changed after creation can't be "
                               "checked unless you give a field history"))
    if "original_sourced_by" not in opp_fields and "history" not in files:
        to_confirm.append("no original_sourced_by column and no field history: credit changed after creation can't be checked")
    if "channel" not in opp_fields:
        to_confirm.append("no channel column on opportunities: channels can't be compared")
    rev_fields = set(prof_all.get("revenue", {}).get("fields", {}))
    if "spend" in files and cfg["gross_margin"] is None and not rev_fields & {"cogs", "subscription_cogs"}:
        to_confirm.append("gross_margin is not set: payback will be 'not assessed' (ask for subscription gross margin)")
    if "spend" in files and cfg["spend_includes_sbc"] is None:
        to_confirm.append("does the spend include stock-based compensation? (spend_includes_sbc)")
    if "signups" in files and not cfg["entry_model"]:
        to_confirm.append("entry model for free-to-paid: freemium, freemium_sales_assist, free_trial, card_trial or developer?")
    proposal = {}
    if proposed_cols:
        proposal["columns"] = proposed_cols
    return rl.write_prep(args.out, "revops-marketing-performance", prof_all, proposal, to_confirm)


# ---------------------------------------------------------------- main


# ---------------------------------------------------------------- plain words for the report

# what each input is called in a report; the JSON and the run's own messages keep the option names
INPUT_WORDS = {
    "opportunities": "opportunities file",
    "history": "source change history file",
    "touches": "campaign touches file",
    "spend": "spend file",
    "revenue": "revenue file",
    "customer-revenue": "customer revenue file",
    "leads": "leads file",
    "signups": "sign-ups file",
}
SETTING_WORDS = {"entry_model": "the entry model", "gross_margin": "gross margin"}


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
    global LABELS, NAMES
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--opportunities", required=True)
    ap.add_argument("--history")
    ap.add_argument("--touches")
    ap.add_argument("--spend")
    ap.add_argument("--revenue")
    ap.add_argument("--customer-revenue", help="account, month, revenue: for lifetime value")
    ap.add_argument("--leads")
    ap.add_argument("--signups")
    ap.add_argument("--as-of")
    ap.add_argument("--config")
    ap.add_argument("--prep", action="store_true")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    try:
        user = {}
        if args.config:
            try:
                with open(args.config, encoding="utf-8") as fh:
                    user = json.load(fh)
            except (OSError, ValueError) as e:
                raise InputError(f"config {os.path.basename(args.config)}: {e}")
            if not isinstance(user, dict):
                raise InputError("config must be a JSON object")
        user, labels = rl.split(user)
        cfg = config(user)
        err = check_config(cfg) or rl.check(labels, FIELDS, STANDARD_NAMES)
        if err:
            raise InputError(f"config: {err}")
        DATE_ORDER["set"] = cfg["date_order"]
        LABELS, NAMES = labels, rl.Names(labels.get("names"))
        if args.prep:
            res = prep(args, cfg, labels)
            res["prep"] = os.path.basename(res["prep"])
            res["proposed_config"] = os.path.basename(res["proposed_config"])
            print(json.dumps(res))
            return 0
        R = analyse(args, cfg)
        F = build_findings(R, cfg)
        write_outputs(R, F, cfg, args.out)
        print(json.dumps({"ok": True, "out": os.path.basename(os.path.normpath(args.out)), "findings": len(F),
                          "high": sum(1 for f in F if f["severity"] == "high")}))
        return 0
    except (InputError, rl.PrepError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"ok": False, "error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
