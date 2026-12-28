#!/usr/bin/env python3
"""Lead lifecycle audit: routing, speed to lead, MQL decisions, outcomes, distribution and the SDR handoff.

Read-only: reads CSV/XLSX exports (leads, owners, accounts, meetings, owner history) and an optional routing-rule
spec, writes one output folder. Never network. Standard library only (openpyxl only if an .xlsx is given).

    python3 lead_lifecycle.py --leads leads.csv [--owners owners.csv] [--accounts accounts.csv]
        [--meetings meetings.csv] [--owner-history owner_history.csv] [--routing-rules routing_rules.json]
        [--as-of YYYY-MM-DD[THH:MM]] [--config config.json] [--prep] --out lead-lifecycle-report/
"""

import argparse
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
import revops_profile  # noqa: E402

try:
    from zoneinfo import ZoneInfo
except ImportError:   # Python < 3.9
    ZoneInfo = None

# ---------------------------------------------------------------- config

DEFAULTS = {
    "date_order": "auto",               # dmy, mdy or auto: whether 03/04/2026 is 3 April or 4 March. auto asks each file
    "timezone": "UTC",                    # [pack default] the zone of timestamps written without an offset
    "business_hours": {"start": "09:00", "end": "17:00", "days": [0, 1, 2, 3, 4]},   # [pack default] Mon-Fri
    "holidays": [],                       # [pack default] dates with no business hours
    "sla": {                              # minutes; touch in business minutes, assignment in wall-clock minutes
        "hand_raiser": {"assign_minutes": 5, "touch_business_minutes": 60},   # [vendor] ShoutEx template
        "mql": {"assign_minutes": None, "touch_business_minutes": 120},      # [company] GitLab: 2 working hours
    },
    "accept_window_hours": 24,            # [vendor] Pedowitz: accept or reject each MQL within 24 hours
    "acceptance_target": 0.70,            # [operator] about 70% or more; [vendor] Pedowitz 70-90%
    "rejection_alarm": 0.30,              # [vendor] Rework: rejection above 30% ...
    "rejection_alarm_months": 2,          # ... for two months running starts a scoring review
    "disposition_days": 10,               # [vendor] ShoutEx: an outcome for every accepted lead by day 10
    "handoff_accept_business_hours": 8,   # [company] GitLab: AEs accept handed-off opportunities in 8 working hours
    "pipeline_annualise_min_days": 90,    # [wiki] pipeline per SDR: "annualised from a quarter"; 90 days is the pack's reading of a quarter
    "reactivation_window_days": 180,      # [wiki] "for example 6 or 12 months"
    "conversion_window_days": 90,         # [wiki] lead stage conversion "for example 90 days"
    "ramp_months": 3,                     # [survey] Bridge Group 2025: SDR ramp about 3 months; linear ramp [pack default]
    "balance_band": [0.8, 1.25],          # [pack default] received / expected outside this band is flagged
    "balance_min_expected": 5,            # [pack default] fewer expected leads than this: not judged
    "balance_skip_teams": [],             # named-account teams judged on territory, not lead counts
    "small_sample": 20,                   # [pack default] a rate on fewer than this many is marked small sample
    "default_owner_roles": ["queue", "integration", "admin", "system", "default", "api", "unassigned"],
    "sdr_roles": ["sdr", "bdr", "sales development", "business development", "technical bdr"],
    "ae_roles": ["ae", "account executive", "account manager", "sales"],
    "csm_roles": ["csm", "customer success", "customer success manager"],
    "agent_words": ["ai", "agent", "bot", "assistant", "automated"],
    "hand_raiser_sources": ["demo request", "contact sales", "contact us", "talk to sales", "pricing request",
                            "request a demo", "sales inquiry"],
    "personal_domains": ["gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com",
                         "icloud.com", "me.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "mail.com"],
    "stages": {
        "inquiry": ["inquiry", "raw", "new lead", "lead", "subscriber", "prospect", "name"],
        "mal": ["mal", "marketing accepted lead", "marketing accepted"],
        "mql": ["mql", "marketing qualified lead", "marketing qualified"],
        "sal": ["sal", "sales accepted lead", "sales accepted", "accepted"],
        "sql": ["sql", "sales qualified lead", "sales qualified"],
        "sqo": ["sqo", "sales qualified opportunity", "opportunity"],
        "customer": ["customer", "evangelist"],
    },
    "status_words": ["new", "open", "attempting", "attempting contact", "attempted to contact", "working",
                     "in progress", "contacted", "connected", "meeting booked", "nurture", "nurturing",
                     "bad timing", "recycled", "recycle", "disqualified", "unqualified", "junk", "converted"],
    "exit_words": {
        "sql": ["sql", "converted", "qualified", "meeting booked", "opportunity"],
        "nurture": ["nurture", "nurturing", "bad timing", "not now"],
        "recycled": ["recycled", "recycle"],
        "disqualified": ["disqualified", "unqualified", "not qualified", "junk", "not a fit", "duplicate"],
    },
}
STAGE_ORDER = ("inquiry", "mal", "mql", "sal", "sql", "sqo", "customer")
STANDARD_NAMES = ("Hand-raiser", "MQL", "Other", "Within SLA", "Breach", "Open", "Unassigned")
METRICS = {
    "time_to_assignment": "routable time (hand-raise or MQL) to the moment a named, active person owns the lead; "
                          "a queue, default, integration or inactive owner is unassigned (wall-clock minutes)",
    "time_to_first_touch": "routable time to the first contact attempt by a person (not an automated send), in "
                           "business minutes because the SLA is written in business hours",
    "unassigned_lead_rate": "routable leads owned by nobody, a queue, a default or integration user, or an "
                            "inactive user / routable leads",
    "mql_acceptance_rate": "MQLs a rep accepted (SAL) / MQLs accepted or rejected; leads still inside the "
                           "acceptance window are left out",
    "lead_disposition_coverage": "SALs with an SQL or an exit status (nurture, recycled, disqualified) by day N / "
                                 "SALs whose day-N window has closed",
    "lead_disposition_coverage_with_reason": "stricter than the wiki's figure, shown beside it: SALs with an SQL, or "
                                             "an exit status with a reason, by day N / SALs whose day-N window has "
                                             "closed",
    "owned_account_routing": "leads matched to an owned account (customer, account owner or open opportunity) "
                             "whose owner is not that account's AE, CSM or opportunity owner",
    "lead_distribution_balance": "per rep and lead tier: leads of the tier received / leads of the tier expected "
                                 "from weight x available business days x ramp fraction, within one team and month; "
                                 "lowest and highest ratio per team, month and tier (the all-tier ratio is shown "
                                 "beside it)",
    "lead_reassignment_rate": "routed leads with an owner change that was not a planned SDR-to-AE handoff / "
                              "routed leads",
    "recycled_lead_reactivation_rate": "leads sent to nurture or recycled that reached MQL again within the "
                                       "window / such leads whose window has closed",
    "sdr_meeting_conversion_rate": "SDR-held meetings the AE accepted within the acceptance window / held "
                                   "meetings whose window has closed (no-shows left out)",
    "pipeline_per_sdr": "amount on SDR meetings the AE accepted in the period (inside the acceptance window or "
                        "late; rejected and undecided left out) / ramped SDRs (a ramping SDR counts at the ramp "
                        "fraction), each currency on its own; annualised only when the meetings span at least "
                        "pipeline_annualise_min_days, else given for the days covered; the amount is the meeting "
                        "row's amount, not a separate value-at-SQL field",
    "lead_stage_conversion_rate": "leads that entered the earlier stage in the cohort and reached the later one "
                                  "within the window / leads that entered the earlier stage, window closed",
    "stage_status_mixing": "stage values that describe activity, or status values that are stages",
    "routing_rule_conformance": "leads whose owner differs from what the first matching rule in the routing spec "
                                "assigns",
}


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


def config(user=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in (user or {}).items():
        if k in ("sla", "business_hours", "stages", "exit_words") and isinstance(v, dict) and isinstance(cfg.get(k), dict):
            for kk, vv in v.items():
                if k == "sla" and isinstance(vv, dict) and kk in cfg[k]:
                    cfg[k][kk].update(vv)
                else:
                    cfg[k][kk] = vv
        else:
            cfg[k] = v
    return cfg


def _hm(s):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", str(s or ""))
    if not m or int(m.group(1)) > 24 or int(m.group(2)) > 59:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def check_config(cfg):
    unknown = sorted(set(cfg) - set(DEFAULTS))
    if unknown:
        return f"unknown key(s): {', '.join(unknown)} (keys: {', '.join(sorted(DEFAULTS))}, columns, names)"
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        return "date_order must be dmy (03/04 is 3 April), mdy (4 March) or auto"
    if ZoneInfo is None:
        return "time zones need Python 3.9 or later (zoneinfo)"
    try:
        ZoneInfo(str(cfg["timezone"]))
    except Exception:
        return f"timezone '{cfg['timezone']}' is not an IANA zone name such as 'America/New_York' or 'UTC'"
    bh = cfg["business_hours"]
    if not isinstance(bh, dict) or _hm(bh.get("start")) is None or _hm(bh.get("end")) is None \
            or _hm(bh["start"]) >= _hm(bh["end"]):
        return "business_hours needs start and end as HH:MM, start before end"
    if not (isinstance(bh.get("days"), list) and bh["days"] and all(isinstance(d, int) and 0 <= d <= 6 for d in bh["days"])):
        return "business_hours.days is a list of weekdays, 0 = Monday to 6 = Sunday"
    if not isinstance(cfg["holidays"], list) or any(to_date(h) is None for h in cfg["holidays"]):
        return "holidays must be a list of YYYY-MM-DD dates"
    for tier in ("hand_raiser", "mql"):
        s = cfg["sla"].get(tier)
        if not isinstance(s, dict):
            return f"sla.{tier} must be an object"
        for k in ("assign_minutes", "touch_business_minutes"):
            v = s.get(k)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
                return f"sla.{tier}.{k} must be a number of 0 or more, or null"
    for k in ("accept_window_hours", "disposition_days", "handoff_accept_business_hours", "reactivation_window_days",
              "conversion_window_days", "ramp_months", "balance_min_expected", "small_sample",
              "rejection_alarm_months", "pipeline_annualise_min_days"):
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], (int, float)) or cfg[k] < 0:
            return f"{k} must be a number of 0 or more"
    for k in ("acceptance_target", "rejection_alarm"):
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], (int, float)) or not 0 <= cfg[k] <= 1:
            return f"{k} is a share from 0 to 1"
    b = cfg["balance_band"]
    if not (isinstance(b, list) and len(b) == 2 and all(isinstance(x, (int, float)) for x in b) and 0 <= b[0] <= 1 <= b[1]):
        return "balance_band must be [low, high] with low <= 1 <= high"
    for k in ("default_owner_roles", "sdr_roles", "ae_roles", "csm_roles", "agent_words", "hand_raiser_sources",
              "personal_domains", "status_words", "balance_skip_teams"):
        if not isinstance(cfg[k], list) or not all(isinstance(x, str) for x in cfg[k]):
            return f"{k} must be a list of text values"
    for k in ("stages", "exit_words"):
        if not isinstance(cfg[k], dict) or not all(isinstance(v, list) for v in cfg[k].values()):
            return f"{k} must map each name to a list of values"
    if set(cfg["stages"]) - set(STAGE_ORDER):
        return f"stages keys: {', '.join(STAGE_ORDER)}"
    if set(cfg["exit_words"]) - set(DEFAULTS["exit_words"]):
        return f"exit_words keys: {', '.join(DEFAULTS['exit_words'])}"
    return None


# ---------------------------------------------------------------- reading

ALIASES = {
    "leads": {
        "lead_id": ["lead_id", "id", "contact_id", "record_id", "lead"],
        "email": ["email", "email_address", "work_email"],
        "company": ["company", "company_name", "account_name", "organisation", "organization"],
        "domain": ["domain", "company_domain", "website"],
        "account_id": ["account_id", "matched_account_id", "matched_account"],
        "created_at": ["created_at", "created", "create_date", "created_date"],
        "routable_at": ["routable_at", "mql_at", "mql_date", "became_mql_at", "hand_raise_at", "mql_timestamp"],
        "hand_raise": ["hand_raise", "hand_raiser", "hand_raised", "demo_request"],
        "tier": ["tier", "intent_tier", "lead_tier", "priority"],
        "source": ["source", "lead_source", "channel", "original_source"],
        "sourced_by": ["sourced_by", "source_team"],
        "stage": ["stage", "lifecycle_stage", "lead_stage", "lifecyclestage"],
        "status": ["status", "lead_status"],
        "owner": ["owner", "lead_owner", "owner_name", "assigned_to"],
        "assigned_at": ["assigned_at", "owner_assigned_at", "assignment_date", "assigned"],
        "routing_rule": ["routing_rule", "rule_id", "assignment_rule", "routed_by_rule"],
        "first_touch_at": ["first_touch_at", "first_touch", "first_activity_at", "first_contact_at"],
        "first_touch_type": ["first_touch_type", "first_activity_type", "first_contact_type"],
        "accepted_at": ["accepted_at", "sal_at", "sal_date", "accepted_date"],
        "rejected_at": ["rejected_at", "rejected_date", "mql_rejected_at"],
        "reject_reason": ["reject_reason", "rejection_reason", "rejected_reason"],
        "sql_at": ["sql_at", "sql_date", "qualified_at"],
        "sqo_at": ["sqo_at", "sqo_date", "opportunity_accepted_at"],
        "disposition": ["disposition", "outcome", "exit_status"],
        "disposition_at": ["disposition_at", "disposition_date", "outcome_at", "exit_at"],
        "disposition_reason": ["disposition_reason", "disqualify_reason", "disqualified_reason", "nurture_reason",
                               "outcome_reason", "exit_reason"],
        "return_date": ["return_date", "nurture_until", "recycle_date", "cooling_until"],
        "requalified_at": ["requalified_at", "re_mql_at", "reactivated_at"],
        "intent": ["intent", "request_type", "interest_type"],
        "notes": ["notes", "note", "comments", "description"],
    },
    "owners": {
        "owner": ["owner", "name", "user", "owner_name", "rep"],
        "role": ["role", "title", "user_role", "profile"],
        "team": ["team", "queue", "pod", "group"],
        "active": ["active", "is_active", "status"],
        "start_date": ["start_date", "start", "hire_date", "hired"],
        "end_date": ["end_date", "end", "left_date", "deactivated_at"],
        "weight": ["weight", "capacity", "capacity_weight", "share"],
        "away": ["away", "leave", "time_off", "out_of_office"],
    },
    "accounts": {
        "account_id": ["account_id", "id"],
        "account": ["account", "account_name", "name", "company"],
        "domain": ["domain", "domains", "website"],
        "owner": ["owner", "account_owner", "ae"],
        "csm": ["csm", "customer_success_manager", "cs_owner"],
        "customer": ["customer", "is_customer", "type", "account_type"],
        "opportunity_owner": ["opportunity_owner", "open_opportunity_owner", "opp_owner"],
    },
    "meetings": {
        "meeting_id": ["meeting_id", "id", "event_id"],
        "lead_id": ["lead_id", "contact_id"],
        "sdr": ["sdr", "bdr", "booked_by_rep", "setter"],
        "ae": ["ae", "account_executive", "assigned_ae", "closer"],
        "held_at": ["held_at", "meeting_at", "meeting_date", "held_date", "date"],
        "outcome": ["outcome", "status", "meeting_status"],
        "accepted_at": ["accepted_at", "ae_accepted_at", "sqo_at", "accepted_date"],
        "rejected_at": ["rejected_at", "ae_rejected_at", "rejected_date"],
        "reject_reason": ["reject_reason", "rejection_reason", "rejected_reason"],
        "amount": ["amount", "opportunity_amount", "pipeline", "value", "acv"],
        "currency": ["currency", "currency_code"],
        "booked_by": ["booked_by", "booked_via", "agent", "channel"],
    },
    "history": {
        "lead_id": ["lead_id", "record_id", "id"],
        "changed_at": ["changed_at", "date", "timestamp", "edited_at"],
        "from_owner": ["from_owner", "old_owner", "old_value", "previous_owner"],
        "to_owner": ["to_owner", "new_owner", "new_value"],
        "reason": ["reason", "reassign_reason", "change_reason"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
FIELDS = sorted({f for a in ALIASES.values() for f in a})
LABELS = {}
NAMES = rl.Names({})


def norm_header(h):
    return rl.norm_header(h)


def norm_key(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


ROW_KEYS = ('lead_id', 'account_id', 'meeting_id', 'email', 'account', 'owner')   # the field that orders a file's rows: the first one filled in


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
    """(rows as {field: text}, columns present, headers not matched)."""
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
    return in_id_order(rows), set(chosen), [h for h in head if h not in used]


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})"
                          r"(?:(?:,\s*|[T ]\s*)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:[ap]\.?m\.?)?)?$", re.I)   # with or without a time
TIME_PART = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([ap]\.?m\.?)?$", re.I)


def to_date(v, day_first=False):
    s = str(v or "").strip()
    if not s:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        try:
            return dt.date.fromisoformat(s[:10])
        except ValueError:
            return None
    m = NUMERIC_DATE.match(s)
    if m:
        return numeric_date(*(int(x) for x in m.groups()[:3]), day_first)
    return None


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


def to_moment(v, tz, day_first=False):
    """(aware datetime, has_time) or (None, False). An offset or Z in the text wins; otherwise the value is read
    in tz (the config's timezone). A date alone is midnight, with has_time False."""
    s = str(v or "").strip()
    if not s:
        return None, False
    iso = re.fullmatch(r"(\d{4}-\d{2}-\d{2})(?:[T ](\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?)\s*(Z|[+-]\d{2}:?\d{2})?)?", s)
    if iso:
        try:
            d = dt.date.fromisoformat(iso.group(1))
        except ValueError:
            return None, False
        if not iso.group(2):
            return dt.datetime(d.year, d.month, d.day, tzinfo=tz), False
        hms = iso.group(2).split(".")[0].split(":")
        h, mi, se = int(hms[0]), int(hms[1]), int(hms[2]) if len(hms) > 2 else 0
        if h > 23 or mi > 59 or se > 59:
            return None, False
        off = iso.group(3)
        if off:
            if off == "Z":
                zone = dt.timezone.utc
            else:
                sign = 1 if off[0] == "+" else -1
                digits = off[1:].replace(":", "")
                zone = dt.timezone(sign * dt.timedelta(hours=int(digits[:2]), minutes=int(digits[2:])))
            return dt.datetime(d.year, d.month, d.day, h, mi, se, tzinfo=zone), True
        return dt.datetime(d.year, d.month, d.day, h, mi, se, tzinfo=tz), True
    parts = [x for x in re.split(r"[T ,]\s*", s, maxsplit=1) if x]
    d = to_date(parts[0], day_first) if parts else None
    if d is None:
        return None, False
    if len(parts) == 1:
        return dt.datetime(d.year, d.month, d.day, tzinfo=tz), False
    m = TIME_PART.match(parts[1].strip())
    if not m:
        return None, False
    h, mi, se = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    ap = (m.group(4) or "").lower().replace(".", "")
    if ap:
        if not 1 <= h <= 12:
            return None, False
        h = (h % 12) + (12 if ap == "pm" else 0)
    if h > 23 or mi > 59 or se > 59:
        return None, False
    return dt.datetime(d.year, d.month, d.day, h, mi, se, tzinfo=tz), True


PLAIN_NUMBER = re.compile(r"[-+]?(\d+(\.\d+)?|\d{1,3}(,\d{3})+(\.\d+)?)")


def to_num(v):
    """'.' decimal point, optional ',' thousands, optional currency sign or code. Anything else is None."""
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
    t = str(text or "").strip().strip("()")
    m = re.match(r"^([A-Za-z]{1,2})\$", t)
    if m and m.group(1).upper() in PREFIXED_DOLLARS:
        return PREFIXED_DOLLARS[m.group(1).upper()]
    m = re.match(r"^([A-Za-z]{3})\b", t) or re.search(r"\b([A-Za-z]{3})$", t)
    if m:
        return m.group(1).upper()
    sym = {"€": "EUR", "£": "GBP", "₩": "KRW"}
    return next((v for k, v in sym.items() if t.startswith(k) or t.endswith(k)), None)


YES = {"yes", "y", "true", "1", "active", "x"}
NO = {"no", "n", "false", "0", "inactive", "deactivated", "disabled", "left"}


def to_bool(v):
    k = norm_key(v)
    return True if k in YES else False if k in NO else None


def words_in(text, words):
    k = norm_key(text)
    return bool(k) and any(k == norm_key(w) or re.search(rf"\b{re.escape(norm_key(w))}\b", k) for w in words if w)


def email_domain(email):
    m = re.search(r"@([A-Za-z0-9.-]+)\s*$", str(email or ""))
    return m.group(1).lower().strip(".") if m else ""


def clean_domain(d):
    d = str(d or "").strip().lower()
    d = re.sub(r"^https?://", "", d)
    d = re.sub(r"^www\.", "", d)
    return d.split("/")[0].strip(".")


# ---------------------------------------------------------------- clocks

class Clock:
    """Wall-clock and business-hour durations in the config's zone, holidays included."""

    def __init__(self, cfg):
        self.tz = ZoneInfo(str(cfg["timezone"]))
        bh = cfg["business_hours"]
        self.start, self.end = _hm(bh["start"]), _hm(bh["end"])
        self.days = set(bh["days"])
        self.holidays = {to_date(h) for h in cfg["holidays"]}

    def local(self, t):
        return t.astimezone(self.tz).replace(tzinfo=None)

    def is_business_day(self, d):
        return d.weekday() in self.days and d not in self.holidays

    def business_minutes(self, a, b):
        """Business minutes between two aware moments (0 if b is not after a)."""
        if a is None or b is None or b <= a:
            return 0.0
        la, lb = self.local(a), self.local(b)
        total = 0.0
        d = la.date()
        while d <= lb.date():
            if self.is_business_day(d):
                ws = dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=self.start)
                we = dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=self.end)
                s, e = max(ws, la), min(we, lb)
                if e > s:
                    total += (e - s).total_seconds() / 60
            d += dt.timedelta(days=1)
        return total

    def add_business_minutes(self, a, minutes):
        """The moment `minutes` business minutes after a (aware, in the config zone)."""
        la = self.local(a)
        left = float(minutes)
        d = la.date()
        for _ in range(3700):
            if self.is_business_day(d):
                ws = dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=self.start)
                we = dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=self.end)
                s = max(ws, la)
                if we > s:
                    room = (we - s).total_seconds() / 60
                    if room >= left:
                        return (s + dt.timedelta(minutes=left)).replace(tzinfo=self.tz)
                    left -= room
            d += dt.timedelta(days=1)
            la = dt.datetime(d.year, d.month, d.day)
        return None

    def business_days(self, d0, d1):
        """Business dates from d0 to d1 inclusive."""
        out, d = [], d0
        while d <= d1:
            if self.is_business_day(d):
                out.append(d)
            d += dt.timedelta(days=1)
        return out


def wall_minutes(a, b):
    if a is None or b is None:
        return None
    return (b - a).total_seconds() / 60


def pct(sorted_vals, p):
    """Nearest-rank percentile of an ascending list."""
    if not sorted_vals:
        return None
    k = max(1, math.ceil(p / 100 * len(sorted_vals)))
    return sorted_vals[k - 1]


def fmt_minutes(m):
    if m is None:
        return ""
    m = round(m)
    if m < 120:
        return f"{m} min"
    if m < 48 * 60:
        return f"{m / 60:.1f} h"
    return f"{m / 1440:.1f} d"


def business_day_minutes(cfg):
    bh = cfg["business_hours"]
    return _hm(bh["end"]) - _hm(bh["start"])


def fmt_business(m, cfg):
    """Business minutes in words. A business day is the length of one working day, never 24 hours."""
    day = business_day_minutes(cfg)
    if m is None or m < 2 * day:
        return f"{fmt_minutes(m)} of business time" if m is not None else "-"
    return f"{m / day:.1f} business days"


DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def weekday_words(days):
    """[0, 1, 2, 3, 4] -> 'Monday to Friday'."""
    days = sorted(set(days))
    if len(days) > 2 and days == list(range(days[0], days[-1] + 1)):
        return f"{DAY_NAMES[days[0]]} to {DAY_NAMES[days[-1]]}"
    return ", ".join(DAY_NAMES[d] for d in days)


SLA_SOURCE = {"hand_raiser": ("hand-raiser", "a first touch within 1 business hour", "[vendor: ShoutEx template]"),
              "mql": ("MQL", "a first touch within 2 working hours", "[company: GitLab]")}


def touch_sla_source(cfg, tier):
    """The target applied to this tier, and whether it is the published one or the company's own."""
    name, published, src = SLA_SOURCE[tier]
    got = cfg["sla"][tier]["touch_business_minutes"]
    if got is None:
        return f"{name}: no touch target set"
    if got == DEFAULTS["sla"][tier]["touch_business_minutes"]:
        return f"{name}: {published} {src}"
    return f"{name}: first touch within {got:g} business minutes, from your settings (published example: " \
           f"{published.split('within ')[1]} {src})"


def assign_sla_source(cfg, tier):
    got = cfg["sla"][tier]["assign_minutes"]
    if got is None:
        return ""
    if tier == "hand_raiser" and got == DEFAULTS["sla"][tier]["assign_minutes"]:
        return f"route and alert a hand-raiser within {got:g} minutes [vendor: ShoutEx]"
    return f"route a {SLA_SOURCE[tier][0]} within {got:g} minutes, from your settings" + (
        " (published example: 5 minutes [vendor: ShoutEx])" if tier == "hand_raiser" else "")


def rate(x, n, small):
    if not n:
        return {"value": None, "numerator": x, "denominator": n, "text": "no data (n=0)"}
    v = x / n
    tag = ", small sample" if n < small else ""
    return {"value": round(v, 4), "numerator": x, "denominator": n, "text": f"{v:.0%} ({x}/{n}{tag})"}


# ---------------------------------------------------------------- loading

def find_finding_seq():
    n = [0]

    def nxt():
        n[0] += 1
        return f"F-{n[0]:03d}"
    return nxt


class Data:
    pass


def load_owners(path, cfg, clock):
    rows, cols, unmatched = read_table(path, "owners")
    name = os.path.basename(path)
    if rows and "owner" not in cols:
        raise InputError(f"{name}: no owner name column (looked for: {', '.join(ALIASES['owners']['owner'])})")
    notes = []
    away_dates = [x for r in rows for x in re.findall(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}", r.get("away", ""))]
    day_first = file_order([r.get(f, "") for r in rows for f in ("start_date", "end_date")] + away_dates, name, notes)
    owners = {}
    for r in rows:
        o = r.get("owner", "")
        if not o:
            continue
        role = r.get("role", "")
        kind = ("default" if words_in(role, cfg["default_owner_roles"]) else
                "sdr" if words_in(role, cfg["sdr_roles"]) else
                "csm" if words_in(role, cfg["csm_roles"]) else
                "ae" if words_in(role, cfg["ae_roles"]) else "other")
        away = []
        for part in re.split(r"[;|,]", r.get("away", "")):
            m = re.fullmatch(r"\s*(\S+)\s*(?:\.\.|to|–|—)\s*(\S+)\s*", part)
            if m and to_date(m.group(1), day_first) and to_date(m.group(2), day_first):
                away.append((to_date(m.group(1), day_first), to_date(m.group(2), day_first)))
            elif part.strip():
                notes.append(f"{name} row {r['_row']}: away period '{part.strip()}' not read (use YYYY-MM-DD..YYYY-MM-DD)")
        w = to_num(r.get("weight", ""))
        owners[norm_key(o)] = {"owner": o, "role": role, "kind": kind, "team": r.get("team", ""),
                               "active": to_bool(r.get("active", "")) if r.get("active", "") else None,
                               "start": to_date(r.get("start_date", ""), day_first),
                               "end": to_date(r.get("end_date", ""), day_first),
                               "weight": w if w is not None and w >= 0 else 1.0, "away": away, "_row": r["_row"]}
    return owners, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched,
                    "raw": rows, "notes": notes}


def owner_state(owners, name, when):
    """(state, owner record): person, default, inactive, blank or unknown."""
    if not str(name or "").strip():
        return "blank", None
    o = owners.get(norm_key(name)) if owners else None
    if owners is None:
        return "person", None
    if o is None:
        return "unknown", None
    if o["kind"] == "default":
        return "default", o
    d = when.date() if isinstance(when, dt.datetime) else when
    if o["active"] is False and (o["end"] is None or d is None or d > o["end"]):
        return "inactive", o
    if o["end"] and d and d > o["end"]:
        return "inactive", o
    return "person", o


def load_accounts(path, cfg):
    rows, cols, unmatched = read_table(path, "accounts")
    name = os.path.basename(path)
    accounts, by_domain, by_id = [], {}, {}
    for r in rows:
        cust = r.get("customer", "")
        is_customer = to_bool(cust)
        if is_customer is None:
            is_customer = words_in(cust, ["customer", "client", "paying"]) and not words_in(cust, ["prospect", "former"])
        a = {"account_id": r.get("account_id", ""), "account": r.get("account", ""),
             "domains": [clean_domain(x) for x in re.split(r"[;|, ]+", r.get("domain", "")) if clean_domain(x)],
             "owner": r.get("owner", ""), "csm": r.get("csm", ""), "customer": bool(is_customer),
             "opportunity_owner": r.get("opportunity_owner", ""), "_row": r["_row"]}
        accounts.append(a)
        for d in a["domains"]:
            by_domain.setdefault(d, a)
        if a["account_id"]:
            by_id[norm_key(a["account_id"])] = a
    return {"list": accounts, "by_domain": by_domain, "by_id": by_id}, {
        "file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows}


def match_account(lead, accounts, cfg):
    """(account or None, how)."""
    if not accounts:
        return None, "no accounts file"
    if lead["account_id"]:
        a = accounts["by_id"].get(norm_key(lead["account_id"]))
        if a:
            return a, "account_id"
    dom = clean_domain(lead["domain"]) or email_domain(lead["email"])
    if not dom:
        return None, "no domain or email"
    personal = {d.lower() for d in cfg["personal_domains"]}
    if dom in personal:
        return None, "personal email domain: send to review, not matched by name"
    parts = dom.split(".")
    for i in range(len(parts) - 1):   # sub.example.example matches example.example
        a = accounts["by_domain"].get(".".join(parts[i:]))
        if a:
            return a, "domain"
    return None, "no account with this domain"


def stage_of(text, cfg):
    k = norm_key(text)
    if not k:
        return None
    for st in STAGE_ORDER:
        if k in {norm_key(x) for x in cfg["stages"].get(st, [])}:
            return st
    return None


NEGATED = re.compile(r"\b(not|never|non|no|un|didn t|did not|isn t|wasn t)( yet| an?| been| be)* \w+( booked)?")


def exit_of(text, cfg):
    k = norm_key(text)
    if not k:
        return None
    for ex, words in cfg["exit_words"].items():
        if k in {norm_key(w) for w in words}:
            return ex
    order = ["disqualified"] + [e for e in cfg["exit_words"] if e != "disqualified"]   # "not qualified" is not "qualified"
    for ex in order:
        if ex in cfg["exit_words"] and words_in(k, cfg["exit_words"][ex]):
            # "Not converted", "No opportunity": the word is there, the outcome isn't
            if ex == "sql" and not words_in(NEGATED.sub(" ", k), cfg["exit_words"][ex]):
                return "disqualified" if "qualified" in k else None
            return ex
    return None


LEAD_TIMES = ("created_at", "routable_at", "assigned_at", "first_touch_at", "accepted_at", "rejected_at", "sql_at",
              "sqo_at", "disposition_at", "requalified_at")
MEETING_TIMES = ("held_at", "accepted_at", "rejected_at")


def load_leads(path, cfg, clock):
    rows, cols, unmatched = read_table(path, "leads")
    name = os.path.basename(path)
    if rows and "lead_id" not in cols and "email" not in cols:
        raise InputError(f"{name}: no lead id or email column")
    time_fields = LEAD_TIMES
    leads, notes = [], []
    day_first = file_order([r.get(f, "") for r in rows for f in time_fields], name, notes)
    unreadable = Counter()
    for r in rows:
        L = {k: r.get(k, "") for k in ALIASES["leads"]}
        L["lead_id"] = L["lead_id"] or L["email"] or f"row {r['_row']}"
        L["tier_col"] = L["tier"]
        L["_row"], L["_raw"], L["_src"] = r["_row"], r["_raw"], f"{name} row {r['_row']}"
        L["t"], L["has_time"] = {}, {}
        for f in time_fields:
            t, has = to_moment(r.get(f, ""), clock.tz, day_first)
            if r.get(f, "") and t is None:
                unreadable[f] += 1
            L["t"][f], L["has_time"][f] = t, has
        L["return"] = to_date(r.get("return_date", ""), day_first) or (
            to_moment(r.get("return_date", ""), clock.tz, day_first)[0].date()
            if to_moment(r.get("return_date", ""), clock.tz, day_first)[0] else None)
        L["extra"] = {k: v for k, v in r["_raw"].items()}
        leads.append(L)
    for f, n in sorted(unreadable.items()):
        notes.append(f"{n} {f} value(s) in {name} could not be read as a date and time; those leads are not "
                     f"timed on {f}")
    return leads, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows,
                   "notes": notes}


def classify(L, cfg):
    """tier: hand_raiser, mql or other; and where the clock starts."""
    hr = to_bool(L["hand_raise"]) if L["hand_raise"] else None
    st = stage_of(L["stage"], cfg)
    if hr is True or words_in(L["tier_col"], ["hand raiser", "hand raise", "hot", "demo", "contact sales"]) \
            or words_in(L["source"], cfg["hand_raiser_sources"]):
        tier = "hand_raiser"
    elif L["t"]["routable_at"] or words_in(L["tier_col"], ["mql", "warm", "standard"]) \
            or (st and STAGE_ORDER.index(st) >= STAGE_ORDER.index("mql")):
        tier = "mql"
    else:
        tier = "other"
    if L["t"]["routable_at"]:
        start, how = L["t"]["routable_at"], "routable_at"
    elif tier != "other" and L["t"]["created_at"]:
        start, how = L["t"]["created_at"], "created_at (no MQL or hand-raise time)"
    else:
        start, how = None, "no routable time"
    has_time = L["has_time"]["routable_at"] if how == "routable_at" else L["has_time"]["created_at"]
    return tier, start, how, has_time


# ---------------------------------------------------------------- analysis

def timing(leads, owners, accounts, cfg, clock, as_of, add, cols=None):
    """Per routable lead: owner state, time to assignment, time to first touch, verdicts."""
    rows = []
    for L in leads:
        tier, start, how, start_time = classify(L, cfg)
        L["tier"], L["start"], L["start_how"], L["start_has_time"] = tier, start, how, start_time
        acct, match_how = match_account(L, accounts, cfg)
        L["account"], L["match_how"] = acct, match_how
        if tier == "other":
            continue
        sla = cfg["sla"]["hand_raiser" if tier == "hand_raiser" else "mql"]
        assigned = L["t"]["assigned_at"]
        closed = L["t"]["rejected_at"] or L["t"]["sql_at"] or exit_of(L["disposition"], cfg) in ("sql", "disqualified")
        state, orec = owner_state(owners, L["owner"], (assigned or as_of) if closed else as_of)
        L["owner_state"], L["owner_rec"] = state, orec
        row = {"lead_id": L["lead_id"], "_src": L["_src"], "tier": tier, "source": L["source"], "owner": L["owner"],
               "owner_state": state, "team": (orec or {}).get("team", ""), "clock_from": how,
               "routable_at": start.isoformat() if start else "",
               "assigned_at": assigned.isoformat() if assigned else "", "minutes_to_assign": "",
               "assign_sla_minutes": "" if sla["assign_minutes"] is None else sla["assign_minutes"],
               "assign_verdict": "", "first_touch_at": "", "touch_type": L["first_touch_type"],
               "business_minutes_to_touch": "", "touch_sla_business_minutes":
                   "" if sla["touch_business_minutes"] is None else sla["touch_business_minutes"],
               "touch_verdict": "", "account": (acct or {}).get("account", ""), "match": match_how}
        # assignment: a queue, default, integration or inactive owner is not an assignment
        if start is None or not start_time:
            row["assign_verdict"] = row["touch_verdict"] = "not assessed: no time of day for the clock start"
        else:
            if state in ("default", "inactive", "blank"):
                row["assign_verdict"] = "Unassigned"
            elif assigned is None or not L["has_time"]["assigned_at"]:
                row["assign_verdict"] = "not assessed: no assignment time"
            else:
                m = max(0.0, wall_minutes(start, assigned))
                L["assign_minutes"] = m
                row["minutes_to_assign"] = round(m, 1)
                if sla["assign_minutes"] is None:
                    row["assign_verdict"] = "no SLA set"
                else:
                    row["assign_verdict"] = "Within SLA" if m <= sla["assign_minutes"] else "Breach"
            # first touch, by a person, in business minutes
            ft = L["t"]["first_touch_at"]
            if cols is not None and "first_touch_at" not in cols:
                row["touch_verdict"] = "not assessed: no first_touch_at column"
                rows.append(row)
                continue
            automated = words_in(L["first_touch_type"], ["automated", "auto", "sequence auto", "system", "workflow"]) \
                and not words_in(L["first_touch_type"], ["manual"])
            target = sla["touch_business_minutes"]
            if ft is not None and not automated and L["has_time"]["first_touch_at"]:
                bm = clock.business_minutes(start, ft)
                L["touch_minutes"] = bm
                row["first_touch_at"] = ft.isoformat()
                row["business_minutes_to_touch"] = round(bm, 1)
                row["touch_verdict"] = "no SLA set" if target is None else ("Within SLA" if bm <= target else "Breach")
            elif ft is not None and not L["has_time"]["first_touch_at"]:
                row["touch_verdict"] = "not assessed: first touch has a date but no time"
            else:
                elapsed = clock.business_minutes(start, as_of)
                why = "automated send only, no touch by a person" if automated else "no touch"
                if target is not None and elapsed > target:
                    row["touch_verdict"] = f"Breach ({why}; {fmt_business(elapsed, cfg)} so far)"
                    L["touch_breach_open"] = True
                else:
                    row["touch_verdict"] = f"Open ({why} yet; inside the SLA)"
                row["touch_type"] = L["first_touch_type"] or ""
        rows.append(row)
    return rows


def timing_summary(rows, cfg, small):
    out = {}
    for tier in ("hand_raiser", "mql"):
        t = [r for r in rows if r["tier"] == tier]
        assign = sorted(float(r["minutes_to_assign"]) for r in t if r["minutes_to_assign"] != "")
        touch = sorted(float(r["business_minutes_to_touch"]) for r in t if r["business_minutes_to_touch"] != "")
        judged_t = [r for r in t if r["touch_verdict"].startswith(("Within SLA", "Breach"))]
        within_t = sum(r["touch_verdict"] == "Within SLA" for r in judged_t)
        judged_a = [r for r in t if r["assign_verdict"] in ("Within SLA", "Breach", "Unassigned")]
        within_a = sum(r["assign_verdict"] == "Within SLA" for r in judged_a)
        by_source = {}
        for src in sorted({r["source"] or "(blank)" for r in t}):
            s = sorted(float(r["business_minutes_to_touch"]) for r in t if (r["source"] or "(blank)") == src
                       and r["business_minutes_to_touch"] != "")
            js = [r for r in t if (r["source"] or "(blank)") == src and r["touch_verdict"].startswith(("Within SLA", "Breach"))]
            sa = sorted(float(r["minutes_to_assign"]) for r in t if (r["source"] or "(blank)") == src
                        and r["minutes_to_assign"] != "")
            by_source[src] = {"leads": sum((r["source"] or "(blank)") == src for r in t),
                              "median_assign_minutes": pct(sa, 50),
                              "median_touch_business_minutes": pct(s, 50), "p90": pct(s, 90),
                              "within_touch_sla": rate(sum(r["touch_verdict"] == "Within SLA" for r in js), len(js), small)}
        sla = cfg["sla"][tier]
        out[tier] = {"leads": len(t),
                     "assign": {"median_minutes": pct(assign, 50), "p90_minutes": pct(assign, 90), "n": len(assign),
                                "sla_minutes": sla["assign_minutes"],
                                "within_sla": rate(within_a, len(judged_a), small) if sla["assign_minutes"] is not None
                                else None},
                     "touch": {"median_business_minutes": pct(touch, 50), "p90_business_minutes": pct(touch, 90),
                               "n": len(touch), "sla_business_minutes": sla["touch_business_minutes"],
                               "within_sla": rate(within_t, len(judged_t), small)},
                     "by_source": by_source}
    return out


def unassigned(leads, owners, as_of, add, small):
    routable = [L for L in leads if L["tier"] != "other"]
    bad = [L for L in routable if L.get("owner_state") in ("default", "inactive", "blank")]
    unknown = sorted(L["owner"] for L in routable if L.get("owner_state") == "unknown")
    for L in bad:
        since = L["t"]["assigned_at"] or L["start"]
        age = wall_minutes(since, as_of) if since else None
        if L["owner_state"] == "default":
            what = f"owned by '{L['owner']}' (role {(L['owner_rec'] or {}).get('role') or 'default'}: a queue or system user)"
        elif L["owner_state"] == "inactive":
            what = f"owned by '{L['owner']}', who is no longer active"
        else:
            what = "no owner"
        add("unassigned_lead", "high" if L["tier"] == "hand_raiser" else "medium", L["lead_id"], "unassigned_lead_rate",
            f"{what}; {TIER_NAME[L['tier']]} lead, sitting {fmt_minutes(age) if age is not None else 'unknown time'} "
            f"({L['_src']})", "near zero for leads older than the routing SLA [wiki reasoning, pack default]")
    return {"rate": rate(len(bad), len(routable), small),
            "by_state": dict(Counter(L["owner_state"] for L in bad)),
            "leads": [L["lead_id"] for L in bad],
            "not_in_owners_file": sorted(set(unknown)) if owners else [],
            "status": "assessed" if owners else "partly assessed: no owners file, so queue, integration and "
                                                "inactive owners can't be told from people (only blanks counted)"}


def owned_routing(leads, owners, cfg, add):
    flagged, ok, unmatched = [], [], Counter()
    for L in leads:
        if L["tier"] == "other":
            continue
        a = L.get("account")
        if a is None:
            unmatched[L["match_how"]] += 1
            continue
        owned = a["customer"] or a["owner"] or a["opportunity_owner"]
        if not owned:
            continue
        expected = [x for x in (a["opportunity_owner"], a["owner"], a["csm"]) if x]
        expand = words_in(L["intent"], ["expansion", "upsell", "renewal", "add on", "more seats", "existing"])
        if a["customer"] and expand and a["csm"]:
            expected = [x for x in (a["opportunity_owner"], a["csm"]) if x]
        if norm_key(L["owner"]) in {norm_key(x) for x in expected}:
            ok.append(L["lead_id"])
            continue
        if L.get("owner_state") in ("default", "inactive", "blank"):
            continue   # already an unassigned finding; matched owner shown there
        rec = L.get("owner_rec") or (owners or {}).get(norm_key(L["owner"])) or {}
        role = rec.get("kind", "")
        sev = "high" if role == "sdr" else "medium"
        kind = "customer" if a["customer"] else "owned prospect"
        add("owned_account_misrouted", sev, L["lead_id"], "owned_account_routing",
            f"{kind} account {a['account']} (matched on {L['match_how']}; AE {a['owner'] or '-'}, CSM "
            f"{a['csm'] or '-'}{', open opportunity ' + a['opportunity_owner'] if a['opportunity_owner'] else ''}) "
            f"but owned by {L['owner']} ({rec.get('role') or 'role unknown'}); expected "
            f"{' or '.join(dict.fromkeys(expected))}{' (expansion intent: CSM)' if a['customer'] and expand else ''} ({L['_src']})",
            "leads at owned accounts go to the AE (new team, new product) or CSM (expansion) [operator]")
        flagged.append(L["lead_id"])
    return {"misrouted": flagged, "routed_to_owner": ok, "not_matched": dict(unmatched)}


def acceptance(leads, cfg, as_of, add, small, clock, cols=None):
    if cols is not None and not ({"accepted_at", "rejected_at"} & cols):
        return {"rate": rate(0, 0, small), "target": cfg["acceptance_target"], "by_month": [],
                "rejection_alarm_months": [], "no_decision": [], "inside_window": [], "rejected_without_reason": [],
                "late_decisions": [], "caution": None,
                "status": "not assessed: no accepted_at or rejected_at column"}
    win = dt.timedelta(hours=cfg["accept_window_hours"])
    decided, pending_open, no_decision, no_reason = [], [], [], []
    by_month = defaultdict(lambda: [0, 0])
    for L in leads:
        if L["tier"] == "other" or L["start"] is None:
            continue
        acc, rej = L["t"]["accepted_at"], L["t"]["rejected_at"]
        if acc or rej:
            decided.append(L)
            mk = clock.local(L["start"]).strftime("%Y-%m")
            by_month[mk][0] += 1
            by_month[mk][1] += 1 if (rej and not acc) else 0
            if rej and not acc and not L["reject_reason"].strip():
                no_reason.append(L["lead_id"])
                add("rejected_without_reason", "medium", L["lead_id"], "mql_acceptance_rate",
                    f"MQL rejected on {rej.date()} with no reason ({L['_src']})",
                    "accept or reject each MQL with a reason [vendor: Pedowitz]")
            when = acc or rej
            if when - L["start"] > win:
                L["late_decision"] = True
        elif as_of - L["start"] <= win:
            pending_open.append(L["lead_id"])
        else:
            no_decision.append(L["lead_id"])
            add("mql_no_decision", "medium" if L["tier"] == "mql" else "high", L["lead_id"], "mql_acceptance_rate",
                f"no accept or reject {fmt_minutes(wall_minutes(L['start'], as_of))} after it became routable "
                f"(window {cfg['accept_window_hours']} h; owner {L['owner'] or '-'}) ({L['_src']})",
                f"decision within {cfg['accept_window_hours']} hours [vendor: Pedowitz]")
    accepted = sum(1 for L in decided if L["t"]["accepted_at"])
    r = rate(accepted, len(decided), small)
    months = [{"month": m, "decided": v[0], "rejected": v[1], "rejection_rate": rate(v[1], v[0], small)}
              for m, v in sorted(by_month.items())]
    streak, alarm, runs = 0, [], []          # runs: each unbroken stretch of months over the line
    for m in months:
        if m["decided"] and m["rejected"] / m["decided"] > cfg["rejection_alarm"]:
            streak += 1
            if streak == 1:
                runs.append([])
            runs[-1].append(m["month"])
            if streak >= cfg["rejection_alarm_months"]:
                alarm.append(m["month"])
        else:
            streak = 0
    if r["value"] is not None and r["value"] < cfg["acceptance_target"]:
        add("low_mql_acceptance", "high", "all MQLs", "mql_acceptance_rate",
            f"acceptance {r['text']}, hand-raisers and other MQLs together, is under {cfg['acceptance_target']:.0%}",
            f"about {cfg['acceptance_target']:.0%} or more [operator]; 70-90% [vendor: Pedowitz]")
    if alarm:
        runs = [x for x in runs if len(x) >= cfg["rejection_alarm_months"]]
        add("rejection_alarm", "high", "; ".join(f"{x[0]} to {x[-1]}" if len(x) > 1 else x[0] for x in runs), "mql_acceptance_rate",
            f"rejection above {cfg['rejection_alarm']:.0%} for "
            + ", and again for ".join(f"{len(x)} month{'s' if len(x) != 1 else ''} running" for x in runs)
            + ": start a scoring review",
            f"{cfg['rejection_alarm_months']} or more months running [vendor: Rework template, called a placeholder]")
    caution = None
    if r["value"] is not None and r["value"] >= 0.98 and r["denominator"] >= small:
        caution = ("acceptance near 100% can mean reps accept everything and reject later out of sight: read it "
                   "beside SAL-to-SQL conversion")
    return {"rate": r, "target": cfg["acceptance_target"], "by_month": months, "rejection_alarm_months": alarm,
            "no_decision": no_decision, "inside_window": pending_open, "rejected_without_reason": no_reason,
            "late_decisions": [L["lead_id"] for L in decided if L.get("late_decision")], "caution": caution,
            "status": "assessed" if cols is None or {"accepted_at", "rejected_at"} <= cols else
            "assessed; no " + ("rejected_at" if "accepted_at" in cols else "accepted_at") +
            " column, so leads without the other date may be listed as undecided"}


def dispositions(leads, cfg, as_of, add, small, cols=None):
    if cols is not None and ("accepted_at" not in cols or not ({"sql_at", "disposition", "status"} & cols)):
        return {"coverage": rate(0, 0, small), "coverage_with_reason": rate(0, 0, small),
                "day": cfg["disposition_days"], "without_outcome": [],
                "exit_without_reason": [], "inside_window": [],
                "status": "not assessed: needs accepted_at and an sql_at, disposition or status column"}
    days = dt.timedelta(days=cfg["disposition_days"])
    closed, covered, open_window, missing = [], [], [], []
    no_reason_exit = []
    for L in leads:
        acc = L["t"]["accepted_at"]
        if not acc:
            continue
        if acc + days > as_of:
            open_window.append(L["lead_id"])
            continue
        closed.append(L)
        deadline = acc + days
        sql = L["t"]["sql_at"]
        ex = exit_of(L["disposition"], cfg) or exit_of(L["status"], cfg)
        ex_at = L["t"]["disposition_at"]
        if sql and sql <= deadline:
            covered.append(L["lead_id"])
            continue
        if ex == "sql" and ex_at and ex_at <= deadline:
            covered.append(L["lead_id"])
            continue
        if ex in ("nurture", "recycled", "disqualified") and ex_at and ex_at <= deadline:
            covered.append(L["lead_id"])   # the wiki's numerator: any exit status counts
            if L["disposition_reason"].strip():
                continue
            no_reason_exit.append(L["lead_id"])
            add("exit_without_reason", "medium", L["lead_id"], "lead_disposition_coverage",
                f"accepted {acc.date()}, {L['disposition'] or L['status']} on {ex_at.date()} with no reason ({L['_src']})",
                f"an exit status with a reason by day {cfg['disposition_days']} [vendor: ShoutEx]")
            continue
        missing.append(L["lead_id"])
        late = ""
        if (sql and sql > deadline) or (ex and ex_at and ex_at > deadline):
            late = f"; outcome came later ({(sql or ex_at).date()})"
        add("no_disposition_by_day_n", "high", L["lead_id"], "lead_disposition_coverage",
            f"accepted {acc.date()}, no SQL or exit status by day {cfg['disposition_days']} ({deadline.date()}); "
            f"status now '{L['status'] or '-'}', owner {L['owner'] or '-'}{late} ({L['_src']})",
            f"SQL, disqualified with a reason, or recycled by day {cfg['disposition_days']} [vendor: ShoutEx]; "
            "close to 100% [operator]")
    return {"coverage": rate(len(covered), len(closed), small),
            "coverage_with_reason": rate(len(covered) - len(no_reason_exit), len(closed), small),
            "day": cfg["disposition_days"],
            "without_outcome": missing, "exit_without_reason": no_reason_exit, "inside_window": open_window,
            "status": "assessed"}


def stage_status(leads, info, cfg, add):
    cols = set(info["columns"])
    out = {"stage_values": {}, "status_values": {}, "activity_in_stage": [], "stage_in_status": [],
           "unrecognised_stages": {}, "backward_moves": "not assessed: needs stage field history",
           "definitions": "not assessed from data: ask for the written, signed stage definitions"}
    if "stage" not in cols:
        out["status"] = "not assessed: no stage column"
        return out
    out["stage_values"] = dict(Counter(L["stage"] for L in leads if L["stage"]).most_common())
    if "status" in cols:
        out["status_values"] = dict(Counter(L["status"] for L in leads if L["status"]).most_common())
    status_words = {norm_key(w) for w in cfg["status_words"]}
    for L in leads:
        st = L["stage"]
        if st and stage_of(st, cfg) is None:
            if norm_key(st) in status_words or exit_of(st, cfg) in ("nurture", "recycled", "disqualified"):
                out["activity_in_stage"].append(L["lead_id"])
                add("stage_holds_status", "medium", L["lead_id"], "stage_status_mixing",
                    f"stage is '{st}', an activity or exit status, not a stage ({L['_src']})",
                    "stage moves forward only; working, nurture and recycle live in status [vendor docs: HubSpot]")
            else:
                out["unrecognised_stages"][st] = out["unrecognised_stages"].get(st, 0) + 1
        if "status" in cols and L["status"] and stage_of(L["status"], cfg) in ("mql", "sal", "sql", "sqo", "mal"):
            out["stage_in_status"].append(L["lead_id"])
            add("status_holds_stage", "low", L["lead_id"], "stage_status_mixing",
                f"status is '{L['status']}', a stage name ({L['_src']})",
                "stage and status in separate fields [vendor docs: HubSpot]")
    if "status" not in cols:
        out["status"] = "one field: no status column, so stage and status can't be told apart"
        add("no_status_field", "medium", "leads file", "stage_status_mixing",
            "the leads file has a stage but no status column", "two fields [vendor docs: HubSpot]")
    else:
        out["status"] = "assessed"
    for st, n in sorted(out["unrecognised_stages"].items()):
        add("undefined_stage_value", "low", st, "stage_status_mixing",
            f"stage value '{st}' on {n} lead(s) is not in the configured stage list: confirm its written definition",
            "one written definition per stage [company: Forrester]")
    return out


def recycling(leads, cfg, as_of, add, small):
    window = dt.timedelta(days=cfg["reactivation_window_days"])
    exits, closed, back = [], 0, 0
    no_reason, no_return = [], []
    for L in leads:
        ex = exit_of(L["disposition"], cfg) or exit_of(L["status"], cfg)
        if ex not in ("nurture", "recycled"):
            continue
        exits.append(L["lead_id"])
        if not L["disposition_reason"].strip():
            no_reason.append(L["lead_id"])
        if not L["return"]:
            no_return.append(L["lead_id"])
        if not L["disposition_reason"].strip() or not L["return"]:
            missing = " and ".join(x for x, bad in (("reason", not L["disposition_reason"].strip()),
                                                   ("return date", not L["return"])) if bad)
            add("nurture_without_path_back", "medium", L["lead_id"], "recycled_lead_reactivation_rate",
                f"{L['disposition'] or L['status']} with no {missing} ({L['_src']})",
                "nurture carries a reason code and a cooling period [operator]")
        at = L["t"]["disposition_at"]
        if at and at + window <= as_of:
            closed += 1
            rq = L["t"]["requalified_at"]
            if rq and at < rq <= at + window:
                back += 1
    return {"leads": len(exits), "reactivation": rate(back, closed, small), "window_days": cfg["reactivation_window_days"],
            "without_reason": no_reason, "without_return_date": no_return,
            "status": "assessed" if any(L["t"]["requalified_at"] for L in leads) or not exits
            else "partly assessed: no requalified_at column, so no lead can be seen coming back"}


def ramp_fraction(o, d, cfg):
    if not o or not o["start"] or not cfg["ramp_months"]:
        return 1.0
    days = (d - o["start"]).days
    if days < 0:
        return 0.0
    return min(1.0, days / (cfg["ramp_months"] * 30.4375))


def available(o, d):
    if o["start"] and d < o["start"]:
        return False
    if o["end"] and d > o["end"]:
        return False
    if o["active"] is False and not o["end"]:
        return False
    return not any(a <= d <= b for a, b in o["away"])


def judge_ratio(got, exp, cfg, skip):
    """(ratio, ratio as shown, verdict) for one rep's received / expected; the shown ratio keeps the side of the band."""
    lo, hi = cfg["balance_band"]
    ratio = got / exp if exp else None
    if skip:
        verdict = "skipped: named-account team (judge on territory)"
    elif ratio is None:
        verdict = "no share expected but leads received"
    elif exp < cfg["balance_min_expected"] and got < cfg["balance_min_expected"]:
        verdict = "too few to judge"
    else:
        verdict = "in band" if lo <= ratio <= hi else "over" if ratio > hi else "under"
    shown = None if ratio is None else round(ratio, 2)
    if shown is not None and (lo <= shown <= hi) != (lo <= ratio <= hi):
        shown = round(ratio, 4)   # two decimals would put it on the other side of the limit
    return ratio, shown, verdict


BALANCE_TIERS = ("hand_raiser", "mql")
OUT_OF_BAND = ("over", "under", "no share expected but leads received")


def balance(leads, owners, cfg, clock, add, small):
    """Per team, calendar month and lead tier: each rep's leads received / expected (weight x available business
    days x ramp fraction), with the all-tier ratio beside it. Leads at owned accounts follow the account and are
    left out."""
    if not owners:
        return {"status": "not assessed: needs an owners file with teams", "rows": []}
    pool = []
    for L in leads:
        if L["tier"] == "other" or L.get("owner_state") != "person" or not (L.get("owner_rec") or {}).get("team"):
            continue
        if L.get("account") and (L["account"]["customer"] or L["account"]["owner"] or L["account"]["opportunity_owner"]):
            continue
        when = L["t"]["assigned_at"] or L["start"]
        if when is None:
            continue
        L["assigned_day"] = clock.local(when).date()
        pool.append(L)
    if not pool:
        return {"status": "not assessed: no routed leads with a team owner", "rows": []}
    rows, notes, by_tier = [], [], []
    lo, hi = cfg["balance_band"]
    for team in sorted({L["owner_rec"]["team"] for L in pool}):
        reps = [o for o in owners.values() if o["team"] == team and o["kind"] != "default"]
        skip = team in cfg["balance_skip_teams"]
        for month in sorted({L["assigned_day"].strftime("%Y-%m") for L in pool if L["owner_rec"]["team"] == team}):
            tl = [L for L in pool if L["owner_rec"]["team"] == team and L["assigned_day"].strftime("%Y-%m") == month]
            y, m = int(month[:4]), int(month[5:])
            d0 = dt.date(y, m, 1)
            d1 = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
            bdays = clock.business_days(d0, d1)
            w = {o["owner"]: sum(o["weight"] * ramp_fraction(o, d, cfg) for d in bdays if available(o, d)) for o in reps}
            total_w = sum(w.values())
            received = Counter(L["owner_rec"]["owner"] for L in tl)
            tiers = Counter((L["owner_rec"]["owner"], L["tier"]) for L in tl)
            tier_leads = Counter(L["tier"] for L in tl)
            spread = defaultdict(list)   # tier -> (ratio, rep) for the lowest and highest
            for o in reps:
                got = received.get(o["owner"], 0)
                days_avail = sum(1 for d in bdays if available(o, d))
                if not got and not w[o["owner"]]:
                    continue   # not on the team this month
                share_w = w[o["owner"]] / total_w if total_w else 0.0
                exp = len(tl) * share_w
                ramping = any(ramp_fraction(o, d, cfg) < 1 for d in bdays if available(o, d))
                ratio, shown, verdict = judge_ratio(got, exp, cfg, skip)
                row = {"team": team, "month": month, "rep": o["owner"], "role": o["role"], "weight": o["weight"],
                       "available_business_days": days_avail, "ramping_in_period": "yes" if ramping else "no",
                       "received": got, "expected": round(exp, 1), "ratio": "" if shown is None else shown,
                       "hand_raiser": tiers.get((o["owner"], "hand_raiser"), 0), "mql": tiers.get((o["owner"], "mql"), 0),
                       "verdict": verdict}
                for tier in BALANCE_TIERS:   # the wiki's ratio: within one lead tier
                    t_got, t_exp = tiers.get((o["owner"], tier), 0), tier_leads.get(tier, 0) * share_w
                    if not tier_leads.get(tier):
                        row.update({f"{tier}_expected": "", f"{tier}_ratio": "", f"{tier}_verdict": "no leads of this tier"})
                        continue
                    t_ratio, t_shown, t_verdict = judge_ratio(t_got, t_exp, cfg, skip)
                    row.update({f"{tier}_expected": round(t_exp, 1), f"{tier}_ratio": "" if t_shown is None else t_shown,
                                f"{tier}_verdict": t_verdict})
                    if t_ratio is not None:
                        spread[tier].append((t_ratio, t_shown, o["owner"], t_verdict))
                    if (t_verdict in OUT_OF_BAND and len(reps) > 1 and t_verdict != verdict):
                        add("uneven_distribution_by_tier", "medium", f"{team} / {o['owner']} / {month} / {TIER_NAME[tier]}",
                            "lead_distribution_balance",
                            f"{month}: received {t_got} of the team's {tier_leads[tier]} {TIER_NAME[tier]} leads, expected "
                            f"{t_exp:.1f} (ratio {t_shown if t_shown is not None else 'n/a'}); across all tiers "
                            f"{got} of {len(tl)}, ratio {row['ratio'] if row['ratio'] != '' else 'n/a'} ({verdict})",
                            f"ratio {lo}-{hi} within each lead tier [pack default; wiki: lead-distribution-balance, "
                            "'check balance by tier']")
                rows.append(row)
                if verdict in OUT_OF_BAND and len(reps) > 1:
                    why = "; the rotation ignores ramp" if ramping and verdict == "over" else ""
                    add("uneven_distribution", "medium", f"{team} / {o['owner']} / {month}", "lead_distribution_balance",
                        f"{month}: received {got} of the team's {len(tl)} leads, expected {exp:.1f} from weight "
                        f"{o['weight']:g}, {days_avail} available business days"
                        f"{' and ramp (hired ' + str(o['start']) + ')' if ramping else ''} (ratio "
                        f"{row['ratio'] if row['ratio'] != '' else 'n/a'}){why}",
                        f"ratio {lo}-{hi} [pack default]; ramp {cfg['ramp_months']} months, linear [survey: Bridge "
                        "Group 2025; linear shape pack default]")
            for tier in BALANCE_TIERS:
                sp = spread.get(tier)
                if not sp:
                    continue
                low, high = min(sp), max(sp)
                by_tier.append({"team": team, "month": month, "tier": TIER_NAME[tier], "leads": tier_leads[tier],
                                "reps": len(sp), "lowest_ratio": low[1], "lowest_rep": low[2],
                                "highest_ratio": high[1], "highest_rep": high[2],
                                "out_of_band": sum(1 for x in sp if x[3] in OUT_OF_BAND)})
        for L in (x for x in pool if x["owner_rec"]["team"] == team):
            o = L["owner_rec"]
            if any(a <= L["assigned_day"] <= b for a, b in o["away"]):
                add("assigned_during_leave", "medium", L["lead_id"], "lead_distribution_balance",
                    f"assigned to {o['owner']} on {L['assigned_day']}, inside their time off ({L['_src']})",
                    "pause reps who are on leave [wiki: uneven-lead-distribution]")
        if len(reps) <= 3:
            notes.append(f"{team}: {len(reps)} people on the team; a small team can run a simple rotation with a "
                         "shared holiday calendar, so read the ratios as a check, not a verdict")
    return {"status": "assessed", "rows": rows, "notes": notes, "band": [lo, hi], "by_tier": by_tier}


def reassignment(leads, history, owners, add, small):
    if history is None:
        return {"status": "not assessed: needs owner field history (--owner-history)", "rate": None}
    routed = {L["lead_id"] for L in leads if L["tier"] != "other" and L["owner"]}
    by_lead = defaultdict(list)
    for h in history:
        by_lead[h["lead_id"]].append(h)
    unplanned, planned, no_reason = set(), 0, []
    for lid, hs in by_lead.items():
        for h in hs:
            fo = (owners or {}).get(norm_key(h["from_owner"])) or {}
            to = (owners or {}).get(norm_key(h["to_owner"])) or {}
            if not h["from_owner"].strip() or fo.get("kind") == "default":
                continue   # the first assignment, out of a queue
            if fo.get("kind") == "sdr" and to.get("kind") == "ae":
                planned += 1
                continue
            if norm_key(h["from_owner"]) == norm_key(h["to_owner"]):
                continue
            unplanned.add(lid)
            if not h["reason"].strip():
                no_reason.append(lid)
                add("reassigned_without_reason", "low", lid, "lead_reassignment_rate",
                    f"owner changed {h['from_owner']} -> {h['to_owner']} on {h['changed_at'] or 'unknown date'} "
                    f"with no reason ({h['_src']})", "a reason code on every reassignment [wiki reasoning]")
    return {"status": "assessed", "rate": rate(len(unplanned & routed), len(routed), small),
            "planned_handoffs_left_out": planned, "without_reason": sorted(set(no_reason))}


def load_history(path):
    rows, cols, unmatched = read_table(path, "history")
    name = os.path.basename(path)
    for r in rows:
        r["_src"] = f"{name} row {r['_row']}"
        for k in ALIASES["history"]:
            r.setdefault(k, "")
    return rows, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows}


def load_meetings(path, clock):
    rows, cols, unmatched = read_table(path, "meetings")
    name = os.path.basename(path)
    if rows and "held_at" not in cols:
        raise InputError(f"{name}: no meeting date column (looked for: {', '.join(ALIASES['meetings']['held_at'])})")
    out, notes = [], []
    day_first = file_order([r.get(f, "") for r in rows for f in ("held_at", "accepted_at", "rejected_at")], name, notes)
    for r in rows:
        m = {k: r.get(k, "") for k in ALIASES["meetings"]}
        m["meeting_id"] = m["meeting_id"] or f"row {r['_row']}"
        m["_src"], m["_row"], m["_raw"] = f"{name} row {r['_row']}", r["_row"], r["_raw"]
        for f in ("held_at", "accepted_at", "rejected_at"):
            m[f + "_t"], m[f + "_has_time"] = to_moment(r.get(f, ""), clock.tz, day_first)
        m["amount_n"] = to_num(m["amount"])
        m["ccy"] = (m["currency"] or money_currency(m["amount"]) or "").upper()
        out.append(m)
    return out, {"file": name, "rows": len(rows), "columns": sorted(cols), "not_matched": unmatched, "raw": rows,
                 "notes": notes}


def handoffs(meetings, owners, cfg, clock, as_of, add, small, cols=None):
    if meetings is None:
        return {"status": "not assessed: " + absent("--meetings", "no meetings file (--meetings)"), "per_sdr": []}
    if cols is not None and not ({"accepted_at", "rejected_at"} & cols):
        return {"status": "not assessed: the meetings file has no accepted_at or rejected_at column", "per_sdr": []}
    win_min = cfg["handoff_accept_business_hours"] * 60
    noshow_words = ["no show", "noshow", "no-show", "no shows", "no showed", "cancelled", "canceled", "rescheduled", "missed", "not held", "never held", "did not attend", "didn't attend", "not attended", "did not happen",
                    "didn't happen", "did not show", "didn't show", "unattended"]
    held, open_win, noshows = [], [], 0
    for m in meetings:
        if m["held_at_t"] is None:
            continue
        if words_in(m["outcome"], noshow_words) or (norm_key(m["outcome"]) in ("declined", "invite declined", "invitation declined")
                                                    and not (m["accepted_at_t"] or m["rejected_at_t"])):
            noshows += 1
            continue
        if m["held_at_t"] > as_of:
            continue
        if m["held_at_has_time"]:
            deadline = clock.add_business_minutes(m["held_at_t"], win_min)
        else:   # a date alone: the window can't be timed; any acceptance counts, and no decision is judged a day later
            deadline = clock.add_business_minutes(m["held_at_t"] + dt.timedelta(days=1), win_min)
            m["date_only"] = True
        m["deadline"] = deadline
        if (m["accepted_at_t"] is None and m["rejected_at_t"] is None) and deadline and deadline > as_of:
            open_win.append(m["meeting_id"])
            continue
        held.append(m)
    agent_words = cfg["agent_words"]
    conv_by = defaultdict(lambda: {"held": 0, "accepted": 0, "late": 0, "rejected": 0, "no_decision": 0,
                                   "pipeline": defaultdict(float), "late_pipeline": defaultdict(float), "agent": False})
    no_decision, no_reason, late = [], [], []
    for m in held:
        key = m["sdr"] or "(no SDR)"
        c = conv_by[key]
        c["held"] += 1
        is_agent = words_in(m["booked_by"], agent_words) or words_in(m["sdr"], agent_words)
        m["is_agent"] = is_agent
        if is_agent:
            c["agent"] = True
        acc, rej = m["accepted_at_t"], m["rejected_at_t"]
        if acc and (acc <= m["deadline"] or m.get("date_only")):
            c["accepted"] += 1
            m["converted"] = True
        elif acc:
            c["late"] += 1
            late.append(m["meeting_id"])
            add("handoff_accepted_late", "low", m["meeting_id"], "sdr_meeting_conversion_rate",
                f"AE {m['ae'] or '-'} accepted {fmt_business(clock.business_minutes(m['held_at_t'], acc), cfg)} "
                f"after the meeting (window {cfg['handoff_accept_business_hours']} working hours) ({m['_src']})",
                f"accept within {cfg['handoff_accept_business_hours']} working hours [company: GitLab]")
        elif rej:
            c["rejected"] += 1
            if not m["reject_reason"].strip():
                no_reason.append(m["meeting_id"])
                add("handoff_rejected_without_reason", "medium", m["meeting_id"], "sdr_meeting_conversion_rate",
                    f"AE {m['ae'] or '-'} rejected SDR {m['sdr'] or '-'}'s meeting with no reason ({m['_src']})",
                    "written qualified-meeting criteria, a reason on every rejection [company: GitLab; vendor data]")
        else:
            c["no_decision"] += 1
            no_decision.append(m["meeting_id"])
            add("handoff_without_decision", "high", m["meeting_id"], "sdr_meeting_conversion_rate",
                f"meeting held {clock.local(m['held_at_t']):%Y-%m-%d %H:%M} by {m['sdr'] or '-'}, no AE accept or "
                f"reject after {cfg['handoff_accept_business_hours']} working hours (AE {m['ae'] or '-'}) ({m['_src']})",
                f"AE accepts or rejects within {cfg['handoff_accept_business_hours']} working hours [company: GitLab]")
        m["ae_accepted"] = bool(acc)   # pipeline: every AE-accepted meeting, late or not [wiki: pipeline-per-sdr]
        if acc and m["amount_n"] is not None:
            c["pipeline"][m["ccy"] or "(no currency)"] += m["amount_n"]
            if not m.get("converted"):
                c["late_pipeline"][m["ccy"] or "(no currency)"] += m["amount_n"]
    # pipeline per SDR: ramp-weighted headcount; annualised only from a long enough span
    days = sorted(clock.local(m["held_at_t"]).date() for m in held)
    period = (days[0], days[-1]) if days else None
    span_days = ((period[1] - period[0]).days + 1) if period else 0
    per_sdr = []
    fte_total = 0.0
    for sdr, c in sorted(conv_by.items()):
        o = (owners or {}).get(norm_key(sdr))
        if period and o:
            ds = [period[0] + dt.timedelta(days=i) for i in range(span_days)]
            emp = [d for d in ds if (not o["start"] or d >= o["start"]) and (not o["end"] or d <= o["end"])]
            fte = sum(ramp_fraction(o, d, cfg) for d in emp) / span_days if span_days else 0
        else:
            fte = 1.0 if not c["agent"] else 0.0
        if not c["agent"]:
            fte_total += fte
        r = rate(c["accepted"], c["held"], small)
        if c["agent"]:
            fte = None
        per_sdr.append({"sdr": sdr, "agent": "yes" if c["agent"] else "no", "held": c["held"],
                        "accepted_in_window": c["accepted"], "accepted_late": c["late"], "rejected": c["rejected"],
                        "no_decision": c["no_decision"], "conversion": r["text"], "conversion_value": r["value"],
                        "ramped_fte": "" if fte is None else round(fte, 2),
                        "pipeline": "; ".join(f"{k} {v:,.0f}" for k, v in sorted(c["pipeline"].items())),
                        "pipeline_accepted_late": "; ".join(f"{k} {v:,.0f}" for k, v in sorted(c["late_pipeline"].items()))})
    human = [m for m in held if not m.get("is_agent")]
    agent = [m for m in held if m.get("is_agent")]
    pipe, valued = defaultdict(float), Counter()   # AE-accepted meetings (late included) with an amount, per currency
    late_pipe, conv_valued = defaultdict(float), Counter()
    for m in human:
        if m.get("ae_accepted") and m["amount_n"] is not None:
            k = m["ccy"] or "(no currency)"
            pipe[k] += m["amount_n"]
            valued[k] += 1
            if m.get("converted"):
                conv_valued[k] += 1
            else:
                late_pipe[k] += m["amount_n"]
    in_period = {k: round(v / fte_total) for k, v in pipe.items()} if fte_total else {}
    min_days = cfg["pipeline_annualise_min_days"]
    annualised = bool(span_days) and span_days >= min_days
    pps = ({k: round(v * 365 / span_days / fte_total) for k, v in pipe.items()} if fte_total else {}) if annualised else None
    basis = ("no held meetings" if not span_days else
             f"annualised from the {span_days} days covered ({period[0]}..{period[1]})" if annualised else
             f"over the {span_days} days covered ({period[0]}..{period[1]}), not annualised: fewer than "
             f"{min_days} days [wiki: pipeline-per-sdr, 'annualised from a quarter']")
    ai = {"status": "no agent-booked meetings"}
    if agent:
        first = min(m["held_at_t"] for m in agent)
        base = [m for m in human if m["held_at_t"] < first]
        same = [m for m in human if m["held_at_t"] >= first]
        ai = {"agent_meetings": len(agent), "agent_conversion": rate(sum(1 for m in agent if m.get("converted")), len(agent), small),
              "human_same_period": rate(sum(1 for m in same if m.get("converted")), len(same), small),
              "human_baseline_before_agent": rate(sum(1 for m in base if m.get("converted")), len(base), small),
              "definition": "same definition for both: held meetings accepted by the AE within the window"}
        if not base:
            ai["status"] = "no baseline"
            add("ai_sdr_without_baseline", "high", "agent meetings", "sdr_meeting_conversion_rate",
                f"{len(agent)} agent-booked meetings and no human meetings before the agent's first one "
                f"({clock.local(first):%Y-%m-%d}): no baseline to judge it against",
                "run the agent in shadow mode against a human baseline first [practitioner: Vercel, self-reported]")
        else:
            ai["status"] = "compared on one definition"
    tot_acc = sum(1 for m in human if m.get("converted"))
    all_acc = sum(1 for m in human if m.get("ae_accepted"))
    date_only = sum(1 for m in held if m.get("date_only"))
    return {"status": "assessed" + (f"; {date_only} meeting(s) have a date but no time, so their acceptance "
                                    "window was not timed and any acceptance counts" if date_only else ""), "conversion": rate(tot_acc, len(human), small), "no_shows_left_out": noshows,
            "inside_window": open_win, "without_decision": no_decision, "rejected_without_reason": no_reason,
            "accepted_late": late, "per_sdr": per_sdr, "pipeline_per_sdr_annualised": pps,
            "pipeline_per_sdr_in_period": {"value": in_period, "days": span_days, "annualised": annualised,
                                           "from": str(period[0]) if period else None,
                                           "to": str(period[1]) if period else None,
                                           "min_days_to_annualise": min_days, "basis": basis},
            "pipeline_accepted_late": {k: round(v) for k, v in sorted(late_pipe.items())},
            "ramped_sdr_fte": round(fte_total, 2), "period": [str(period[0]), str(period[1])] if period else None,
            "decomposition": {"meetings_held": len(human), "converted": tot_acc,
                              "converted_by_currency": dict(sorted(conv_valued.items())),
                              "converted_without_amount": tot_acc - sum(conv_valued.values()),
                              "accepted": all_acc, "accepted_late": all_acc - tot_acc,
                              "accepted_by_currency": dict(sorted(valued.items())),
                              "accepted_without_amount": all_acc - sum(valued.values()),
                              "avg_value": {k: round(v / valued[k]) for k, v in pipe.items()}},
            "ai_agent": ai}


BEFORE_MAX = 0.1       # [pack default] over this share with the later stage first, the rate is not given


def stage_conversion(leads, meetings, cfg, as_of, small, cols):
    """Both ends of a step count a skipped stage as passed through, on the day of the next stage the lead reached: without
    that the leads that skipped SAL and reached SQL are missing from SAL->SQL. A stage nobody's date records is not
    assessed, never 0%."""
    win = dt.timedelta(days=cfg["conversion_window_days"])
    sqo_by_lead = {}
    for m in meetings or []:
        if m["accepted_at_t"] and m["lead_id"]:
            when = (m["accepted_at_t"], m["accepted_at_has_time"])
            sqo_by_lead[m["lead_id"]] = min(when, sqo_by_lead.get(m["lead_id"], when))       # the first one, in any row order
    pairs = [("MQL->SAL", "start", "accepted_at"), ("SAL->SQL", "accepted_at", "sql_at"), ("SQL->SQO", "sql_at", "sqo_at")]
    out = []

    def reached(L, stage):
        """(moment, has a time) the lead reached the stage or, with that one skipped, the next one it has; or None."""
        own = {f: (L["t"][f], L["has_time"][f]) if L["t"][f] else None for f in order}
        own["sqo_at"] = own["sqo_at"] or sqo_by_lead.get(L["lead_id"])
        return next((own[f] for f in order[order.index(stage):] if own[f]), None)
    order = ("accepted_at", "sql_at", "sqo_at")
    dated = {s: any(L["t"][s] for L in leads) or (s == "sqo_at" and bool(sqo_by_lead)) for s in order}

    def unrecorded(stage):
        """Why the stage can't be read: no column, or a blank one that isn't simply the next stage nobody reached yet."""
        if dated[stage]:
            return ""
        if stage not in cols:
            return f"the leads file has no {stage} column"
        i = order.index(stage)
        waiting = any(dated[s] for s in order[:i]) and not any(dated[s] for s in order[i + 1:])
        return "" if waiting else f"no lead has a {stage} date"
    for label, a, b in pairs:
        why = next((w for w in (unrecorded(s) for s in (a, b) if s != "start") if w), "")
        if why:
            out.append({"step": label, "source": "all", "converted": "", "entered": "", "rate": f"not assessed: {why}",
                        "conversion_rate": "", "window_days": cfg["conversion_window_days"], "small_sample": "",
                        "status": f"not assessed: {why}", "dated_before": "", "not_passed_dated_before": ""})
            continue
        by_src = defaultdict(lambda: [0, 0, 0, 0])
        for L in leads:
            t0 = (L["start"], L["start_has_time"]) if a == "start" and L["start"] else None if a == "start" else reached(L, a)
            if a == "start" and L["tier"] == "other":
                continue
            if t0 is None or t0[0] + win > as_of:
                continue
            t1, how = reached(L, b), 0
            if t1:
                if t0[1] and t1[1]:
                    gap, limit = t1[0] - t0[0], win
                else:        # a date alone: whole days
                    gap = dt.timedelta(days=(t1[0].astimezone(as_of.tzinfo).date() - t0[0].astimezone(as_of.tzinfo).date()).days)
                    limit = win
                zero = dt.timedelta(0)
                how = 1 if zero <= gap <= limit else 2 if -limit <= gap < zero and a != "start" else 3 if gap < zero else 0
            for key in (L["source"] or "(blank)", "all"):
                by_src[key][1] += 1
                by_src[key][0] += how in (1, 2)
                by_src[key][2] += how == 2
                by_src[key][3] += how == 3      # entered and not passed since: an earlier cycle, or a wrong date
        for src, (x, n, early, out_of) in sorted(by_src.items(), key=lambda kv: (kv[0] != "all", kv[0])):
            rt = rate(x, n, small)
            bad = out_of > 1 and out_of > BEFORE_MAX * n      # so many that the two dates don't follow the stages
            why = f"not assessed: {out_of} of {n} leads have the later stage dated before they entered the earlier one" if bad else ""
            out.append({"step": label, "source": src, "converted": x, "entered": n, "rate": why or rt["text"],
                        "conversion_rate": "" if bad else rt["value"], "window_days": cfg["conversion_window_days"],
                        "small_sample": "yes" if n < small else "no", "status": why or "assessed",
                        "dated_before": early, "not_passed_dated_before": out_of})
    return out


# ---------------------------------------------------------------- routing spec

ASSIGN = re.compile(r"^(account_owner|csm|opportunity_owner|nurture|(team|owner|queue):\s*(.+))$", re.I)


def load_rules(path):
    try:
        with open(path, encoding="utf-8") as fh:
            spec = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"routing rules: {e}")
    rules = spec.get("rules") if isinstance(spec, dict) else None
    if not isinstance(rules, list) or not rules:
        raise InputError("routing rules: expected {\"rules\": [{\"id\", \"if\", \"assign\"}, ...], \"fallback\": ...}")
    for i, r in enumerate(rules):
        if not isinstance(r, dict) or not isinstance(r.get("if", {}), dict) or not ASSIGN.match(str(r.get("assign", ""))):
            raise InputError(f"routing rules: rule {i + 1} needs 'if' (an object of field: value) and 'assign' "
                             "(account_owner, csm, opportunity_owner, nurture, team:<name>, owner:<name> or queue:<name>)")
        r.setdefault("id", f"rule {i + 1}")
    fb = spec.get("fallback")
    if fb is not None and not ASSIGN.match(str(fb)):
        raise InputError("routing rules: fallback must be queue:<name>, owner:<name> or team:<name>")
    for r in rules:
        r["if"] = {rl.norm_header(k): v for k, v in r.get("if", {}).items()}
    return {"rules": rules, "fallback": fb}


def lead_facts(L, cfg):
    a = L.get("account")
    facts = {rl.norm_header(k): v for k, v in L["extra"].items()}
    facts.update({k: L[k] for k in ("source", "tier", "intent", "stage", "status") if L.get(k) is not None})
    facts.update({"hand_raiser": L["tier"] == "hand_raiser", "customer": bool(a and a["customer"]),
                  "owned_account": bool(a and (a["owner"] or a["customer"])),
                  "open_opportunity": bool(a and a["opportunity_owner"]), "matched_account": bool(a),
                  "personal_email": email_domain(L["email"]) in {d.lower() for d in cfg["personal_domains"]}})
    return facts


def cond_ok(value, want):
    if isinstance(want, list):
        return any(cond_ok(value, w) for w in want)
    if isinstance(want, bool):
        return (to_bool(value) if isinstance(value, str) else bool(value)) is want
    return norm_key(str(value)) == norm_key(str(want))


def first_match(facts, rules):
    """The first rule whose every condition holds (first match wins), or None."""
    for r in rules:
        if all(cond_ok(facts.get(rl.norm_header(k), ""), v) for k, v in r.get("if", {}).items()):
            return r
    return None


def _vals(v):
    return {norm_key(str(x)) for x in (v if isinstance(v, list) else [v])}


def shadowed(rules):
    """[(later rule id, earlier rule id)]: a later rule can never fire because an earlier, more general rule
    matches every lead it would match."""
    out = []
    for j, rj in enumerate(rules):
        for ri in rules[:j]:
            ci, cj = ri.get("if", {}), rj.get("if", {})
            if all(k in cj and _vals(cj[k]) <= _vals(ci[k]) for k in ci):
                out.append((rj["id"], ri["id"]))
                break
    return out


def target_ok(target, L, owners):
    t = str(target)
    a = L.get("account") or {}
    m = ASSIGN.match(t)
    kind = m.group(2).lower() if m.group(2) else m.group(1).lower()
    if kind in ("account_owner", "csm", "opportunity_owner"):
        want = a.get({"account_owner": "owner"}.get(kind, kind), "")
        return (bool(want) and norm_key(want) == norm_key(L["owner"])), (want or f"(no {kind} on the account)")
    name = m.group(3).strip()
    if kind == "team":
        team = ((owners or {}).get(norm_key(L["owner"])) or {}).get("team", "")
        return norm_key(team) == norm_key(name), f"team {name}"
    if kind == "nurture":
        return not L["owner"] or L.get("owner_state") == "default", "nurture (no person)"
    return norm_key(L["owner"]) == norm_key(name), name


DERIVED_FACTS = {"hand_raiser", "customer", "owned_account", "open_opportunity", "matched_account", "personal_email",
                 "source", "tier", "intent", "stage", "status"}


def routing_check(leads, spec, owners, cfg, add):
    rows = []
    known = set(DERIVED_FACTS) | {k for L in leads for k in L["extra"]}
    for r in spec["rules"]:
        for k in r.get("if", {}):
            if k not in known:
                add("rule_field_not_in_data", "high", r["id"], "routing_rule_conformance",
                    f"rule {r['id']} tests '{k}', which is neither a column in the leads file nor a field the skill "
                    "derives, so the rule can never match", "every rule input is filled before routing [wiki template]")
    for sh, by in shadowed(spec["rules"]):
        add("shadowed_rule", "high", sh, "routing_rule_conformance",
            f"rule {sh} can never fire: the earlier rule {by} matches every lead it would match",
            "first match wins, so a specific rule must sit above a general one [vendor docs: Salesforce]")
    for L in leads:
        if L["tier"] == "other":
            continue
        facts = lead_facts(L, cfg)
        r = first_match(facts, spec["rules"])
        target = r["assign"] if r else spec["fallback"]
        rid = r["id"] if r else "fallback"
        if target is None:
            rows.append({"lead_id": L["lead_id"], "rule": "none", "expected": "no rule and no fallback",
                         "owner": L["owner"], "logged_rule": L["routing_rule"], "verdict": "no rule matched"})
            add("no_rule_matched", "medium", L["lead_id"], "routing_rule_conformance",
                f"no rule matched and the spec has no fallback ({L['_src']})", "a named fallback owner [vendor docs: Salesforce]")
            continue
        ok, want = target_ok(target, L, owners)
        verdict = "as spec" if ok else "owner differs"
        if L["routing_rule"] and norm_key(L["routing_rule"]) != norm_key(rid):
            verdict += "; logged rule differs"
        rows.append({"lead_id": L["lead_id"], "rule": rid, "expected": want, "owner": L["owner"],
                     "logged_rule": L["routing_rule"], "verdict": verdict})
        if not ok:
            add("routed_outside_spec", "medium", L["lead_id"], "routing_rule_conformance",
                f"first matching rule {rid} assigns {want}; owner is {L['owner'] or '(blank)'}"
                f"{'; record says rule ' + L['routing_rule'] if L['routing_rule'] else ''} ({L['_src']})",
                "first match wins; every record stores the rule that fired [wiki template]")
    differ = sum(1 for r in rows if not r["verdict"].startswith("as spec"))
    logged = sum(1 for L in leads if L["routing_rule"])
    return {"rows": rows, "differ": differ, "checked": len(rows), "shadowed": shadowed(spec["rules"]),
            "rule_logged_share": rate(logged, sum(1 for L in leads if L["tier"] != "other"), 1)}


def spec_draft(leads, owners, accounts, spec, cfg, res):
    """A routing spec draft in the wiki template's shape, filled from the data; blanks are ___."""
    teams = sorted({o["team"] for o in (owners or {}).values() if o["team"] and o["kind"] != "default"})
    defaults = sorted(o["owner"] for o in (owners or {}).values() if o["kind"] == "default")
    hr, mq = cfg["sla"]["hand_raiser"], cfg["sla"]["mql"]
    L = ["# Lead and account routing spec (draft)", "",
         "Drafted by revops-lead-lifecycle from your files, in the shape of the wiki's routing spec template. "
         "Blanks (___) are decisions for your team; nothing here was agreed by anyone yet.", "",
         "## 1. Scope and owner", "", "- Objects routed: leads", "- Routing tool and where the rules live: ___",
         "- Spec owner, and who approves changes: ___", "- Effective date and version: ___", "",
         "## 2. Inputs the rules read", "", "| Input | Column in your leads file | Filled on |", "|---|---|---|"]
    cols = res["inputs"]["leads"]["columns"]
    for label, f in (("Company domain", "domain"), ("Email", "email"), ("Matched account", "account_id"),
                     ("Hand-raise flag", "hand_raise"), ("Intent", "intent"), ("Tier", "tier_col"), ("Source", "source")):
        filled = sum(1 for x in leads if x.get(f))
        col = "tier" if f == "tier_col" else f
        L.append(f"| {label} | {col if col in cols else '___ (not in the file)'} | {filled} of {len(leads)} leads |")
    L += ["", "## 3. Matching", "",
          f"- Personal email domains ({len(cfg['personal_domains'])} configured) go to the review queue, not matched by name.",
          f"- Leads not matched to an account in this run: {sum(res['owned']['not_matched'].values())} "
          f"({'; '.join(f'{k}: {v}' for k, v in sorted(res['owned']['not_matched'].items())) or 'none'}).",
          "- Duplicates: merge on email; keep the oldest owner unless inactive.", "",
          "## 4. Ordered rules (first match wins)", "", "| Order | Rule ID | Condition | Assign to |", "|---|---|---|---|"]
    if spec:
        for i, r in enumerate(spec["rules"], 1):
            cond = " and ".join(f"{k} = {v}" for k, v in r.get("if", {}).items()) or "always"
            L.append(f"| {i} | {r['id']} | {cond} | {r['assign']} |")
        L.append(f"| {len(spec['rules']) + 1} | fallback | nothing matched | {spec['fallback'] or '___'} |")
        if res["routing"] and res["routing"]["shadowed"]:
            L += ["", "Rules that can never fire, from your spec: " + ", ".join(f"{a} (under {b})" for a, b in res["routing"]["shadowed"])]
    else:
        rows = [("R01", "open opportunity on the matched account", "opportunity_owner"),
                ("R02", "customer account, expansion intent", "csm"),
                ("R03", "customer account, new team or product", "account_owner"),
                ("R04", "owned prospect account", "account_owner"),
                ("R05", "partner-registered deal", "___"),
                ("R06", "low fit", "nurture"),
                ("R07", "hand-raiser, fit", f"team:{teams[0] if teams else '___'} (hot SLA)"),
                ("R08", "fit, reached MQL", "team round robin, weighted by capacity and ramp"),
                ("R09", "nothing matched, or owner inactive", f"queue:{defaults[0] if defaults else '___'} (watched)")]
        for i, (rid, c, t) in enumerate(rows, 1):
            L.append(f"| {i} | {rid} | {c} | {t} |")
    L += ["", "## 5. Team, territory and person", "", "| Team | Reps | Person selection | Capacity cap | Skip when |",
          "|---|---|---|---|---|"]
    for t in teams:
        reps = sorted(o["owner"] for o in owners.values() if o["team"] == t and o["kind"] != "default")
        L.append(f"| {t} | {', '.join(reps)} | round robin weighted by capacity | ___ | on leave, over cap, ramping "
                 f"({cfg['ramp_months']} months) |")
    if not teams:
        L.append("| ___ | ___ | ___ | ___ | ___ |")
    L += ["", "## 6. Service levels (copied from this run's config)", "",
          "| Lead tier | Routed within | First touch within | Accept or reject within | Outcome within |",
          "|---|---|---|---|---|",
          f"| Hand-raiser | {hr['assign_minutes'] if hr['assign_minutes'] is not None else '___'} minutes | "
          f"{hr['touch_business_minutes']} business minutes | {cfg['accept_window_hours']} hours, with a reason | "
          f"{cfg['disposition_days']} days |",
          f"| MQL | {mq['assign_minutes'] if mq['assign_minutes'] is not None else '___'} minutes | "
          f"{mq['touch_business_minutes']} business minutes | {cfg['accept_window_hours']} hours, with a reason | "
          f"{cfg['disposition_days']} days |",
          f"| Fallback queue | ___ | ___ | ___ | ___ |", "",
          f"Business hours: {cfg['business_hours']['start']}-{cfg['business_hours']['end']} "
          f"({cfg['timezone']}), days {cfg['business_hours']['days']}; out-of-hours cover: ___", "",
          "## 7. Reclaim and reassignment", "",
          f"- Owner deactivated: scheduled job moves records to an active rep. This run found "
          f"{res['unassigned']['by_state'].get('inactive', 0)} routable lead(s) with an inactive owner.",
          "- No follow-up and no open opportunity for ___ days: account returns to the pool.",
          "- Owner misses the SLA: reassign once, log the reason.", "",
          "## 8. Logging and testing", "",
          f"- Every routed record stores the rule ID that fired: {res['routing']['rule_logged_share']['text'] if res['routing'] else 'no routing_rule column in this file'}.",
          "- Before release, replay the last ___ weeks of leads through the new rules and compare owners "
          "(this check does that when it gets the rules).",
          "- Changes go through change control.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- lenses

def lenses(leads, owners, meetings, cfg):
    srcs = " ".join(norm_key(L["source"]) for L in leads)
    plg = any(w in srcs for w in ("signup", "sign up", "free trial", "product", "pql", "self serve"))
    reps = sum(1 for o in (owners or {}).values() if o["kind"] in ("sdr", "ae") and o["active"] is not False
               and not o["end"] and not words_in(o["role"], cfg["agent_words"]))
    motion = "hybrid (product signups and sales-led sources)" if plg and any(
        words_in(L["source"], cfg["hand_raiser_sources"]) for L in leads) else "product-led" if plg else "sales-led"
    signup_to_rep = []
    if plg:
        for L in leads:
            if words_in(L["source"], ["signup", "sign up", "free trial", "self serve"]) and L["tier"] == "other" \
                    and L["owner"] and L.get("owner_state", "person") == "person":
                signup_to_rep.append(L["lead_id"])
    return {"motion": motion, "reps": reps,
            "size": "early (3 or fewer reps): one owner and a watched fallback may be enough" if reps <= 3
            else "scaled team",
            "pricing": "seat vs usage does not change these checks; for usage pricing, route accounts that cross a "
                       "usage threshold (PQA), not every signup",
            "signups_owned_by_reps_without_mql": signup_to_rep}


# ---------------------------------------------------------------- output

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
    r"\bmark (this|the|all) (lead|account|leads)s? as\b|\bas an ai\b", re.I)


def instruction_like(raw_tables):
    out = []
    for name, rows in raw_tables:
        for r in rows:
            for col, v in (r.get("_raw") or {}).items():
                if isinstance(v, str) and INSTRUCTION.search(v):
                    out.append({"where": f"{name} row {r['_row']}, column {col}", "text": v[:160]})
    return out


def md_cell(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(md_cell(x) for x in r) + " |" for r in rows]
    return out


TIMING_COLS = ["lead_id", "tier", "source", "owner", "owner_state", "team", "account", "match", "clock_from",
               "routable_at", "assigned_at", "minutes_to_assign", "assign_sla_minutes", "assign_verdict",
               "first_touch_at", "touch_type", "business_minutes_to_touch", "touch_sla_business_minutes", "touch_verdict"]
FINDING_COLS = ["id", "check", "severity", "subject", "metric", "definition", "evidence", "threshold"]
BALANCE_COLS = ["team", "month", "rep", "role", "weight", "available_business_days", "ramping_in_period", "received", "expected",
                "ratio", "hand_raiser", "mql", "verdict", "hand_raiser_expected", "hand_raiser_ratio", "hand_raiser_verdict",
                "mql_expected", "mql_ratio", "mql_verdict"]
SDR_COLS = ["sdr", "agent", "held", "accepted_in_window", "accepted_late", "rejected", "no_decision", "conversion",
            "ramped_fte", "pipeline", "pipeline_accepted_late"]
STAGE_COLS = ["step", "source", "converted", "entered", "conversion_rate", "window_days", "small_sample", "status", "dated_before",
              "not_passed_dated_before"]
STAGE_LIMITS = [
    "cohort by the day the lead entered the earlier stage; only leads whose window has closed are counted",
    "MAL->MQL is not assessed: the leads file has no time for entering MAL (marketing accepted)",
    "MQL entry is the MQL or hand-raise time, else the creation time when the file has none",
    "split by source only; compare with your own trend, as published rates use other stage definitions"]
ROUTING_COLS = ["lead_id", "rule", "expected", "owner", "logged_rule", "verdict"]
TIER_NAME = {"hand_raiser": "Hand-raiser", "mql": "MQL", "other": "Other"}


def mins(x):
    return fmt_minutes(x) if x is not None else "-"


def bmins(x, cfg):
    return "-" if x is None else fmt_business(x, cfg).replace(" of business time", "")


def report(res, cfg):
    s = res
    T = s["timing"]
    L = ["# Lead lifecycle report", "",
         f"As of {s['as_of']} ({cfg['timezone']}). Business hours {cfg['business_hours']['start']}-"
         f"{cfg['business_hours']['end']}, {weekday_words(cfg['business_hours']['days'])}"
         f"{', holidays ' + ', '.join(cfg['holidays']) if cfg['holidays'] else ''}. A business day below is "
         f"{business_day_minutes(cfg) / 60:g} hours. Read-only: no record was changed.", "",
         "Every finding names its metric, the metric's definition and the evidence row. Thresholds carry their "
         "source: [vendor], [company], [operator], [survey] or [pack default] (see references/method.md).", "",
         "## Speed to lead", ""]
    for tier in ("hand_raiser", "mql"):
        t = T[tier]
        a, tt = t["assign"], t["touch"]
        L.append(f"**{TIER_NAME[tier]}** ({t['leads']} leads). Time to assignment: median {mins(a['median_minutes'])}, "
                 f"p90 {mins(a['p90_minutes'])} (n={a['n']})"
                 + (f"; within {a['sla_minutes']} min: {a['within_sla']['text']}" if a["within_sla"] else "; no assignment SLA set")
                 + f". Time to first touch: median {fmt_business(tt['median_business_minutes'], cfg)}, p90 "
                 f"{fmt_business(tt['p90_business_minutes'], cfg)} (n={tt['n']}); within "
                 f"{tt['sla_business_minutes']} business minutes: {tt['within_sla']['text']}.")
        L.append("")
    rows = []
    for tier in ("hand_raiser", "mql"):
        for src, v in T[tier]["by_source"].items():
            rows.append([TIER_NAME[tier], src, v["leads"], mins(v["median_assign_minutes"]),
                         bmins(v["median_touch_business_minutes"], cfg), bmins(v["p90"], cfg), v["within_touch_sla"]["text"]])
    L += table(["Tier", "Source", "Leads", "Median to assign", "Median to touch (business time)", "p90 to touch (business time)", "Within touch SLA"],
               rows) + [""]
    src = [x for tier in ("hand_raiser", "mql") for x in (assign_sla_source(cfg, tier), touch_sla_source(cfg, tier)) if x]
    L += ["Targets applied: " + "; ".join(src) + ". Published templates differ (15 min to 4 h for hand-raisers): these "
          "are targets, not measurements. Automated sends are not a first touch.", ""]
    breaches = [f for f in s["findings"] if f["check"] in ("slow_first_touch", "slow_assignment")]
    if breaches:
        L += ["Breaches:", ""] + [f"- {f['subject']}: {f['evidence']}" for f in breaches] + [""]
    u = s["unassigned"]
    L += ["## Unassigned and default-owner leads", "",
          f"Unassigned lead rate: {u['rate']['text']} ({u['status']}). By state: "
          f"{', '.join(f'{k} {v}' for k, v in sorted(u['by_state'].items())) or 'none'}.", ""]
    L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] == "unassigned_lead"] or ["- None."]
    if u["not_in_owners_file"]:
        L += ["", f"Owners not in the owners file (not judged): {', '.join(u['not_in_owners_file'])}."]
    o = s["owned"]
    L += ["", "## Leads at owned accounts", "",
          f"Routed to the account's owner: {len(o['routed_to_owner'])}. Routed elsewhere: {len(o['misrouted'])}. "
          f"Not matched: {', '.join(f'{k} ({v})' for k, v in sorted(o['not_matched'].items())) or 'none'}.", ""]
    L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] == "owned_account_misrouted"] or ["- None."]
    A = s["acceptance"]
    L += ["", "## MQL acceptance", "",
          f"Counts every lead passed to sales: hand-raisers as well as the other MQLs. Status: {A['status']}. Acceptance: {A['rate']['text']} against a target of {A['target']:.0%} or more [operator; vendor: Pedowitz "
          f"70-90%]. Left out, still inside the {cfg['accept_window_hours']} h window: {len(A['inside_window'])}. "
          f"No decision past the window: {len(A['no_decision'])}. Rejected without a reason: "
          f"{len(A['rejected_without_reason'])}.", ""]
    L += table(["Month (became routable)", "Decided", "Rejected", "Rejection rate"],
               [[m["month"], m["decided"], m["rejected"], m["rejection_rate"]["text"]] for m in A["by_month"]]) + [""]
    if A["caution"]:
        L += [A["caution"] + ".", ""]
    L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] in
          ("mql_no_decision", "rejected_without_reason", "low_mql_acceptance", "rejection_alarm")] or ["- None."]
    D = s["dispositions"]
    L += ["", f"## Outcome by day {D['day']}", "",
          f"Status: {D['status']}. Lead disposition coverage: {D['coverage']['text']} of accepted leads whose day-{D['day']} window has closed "
          f"had an SQL or an exit status by day {D['day']} (the wiki's definition). Stricter, with a reason on every exit: "
          f"{D['coverage_with_reason']['text']}. Left out, window still open: {len(D['inside_window'])}.", ""]
    L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] in
          ("no_disposition_by_day_n", "exit_without_reason")] or ["- None."]
    B = s["balance"]
    L += ["", "## Lead distribution across reps", "", f"Status: {B['status']}. Expected share = weight x available "
          f"business days x ramp fraction (linear over {cfg['ramp_months']} months), within the team; leads at owned "
          "accounts are left out because they follow the account." + (
              f" In band = received / expected of {B['band'][0]:g} to {B['band'][1]:g}, read before rounding." if B.get("band") else ""), ""]
    if B["rows"]:
        L += table(["Team", "Month", "Rep", "Received", "Expected", "Ratio", "Ramping", "Days available", "Verdict"],
                   [[r["team"], r["month"], r["rep"], r["received"], r["expected"], r["ratio"], r["ramping_in_period"],
                     r["available_business_days"], r["verdict"]] for r in B["rows"]]) + [""]
    if B.get("by_tier"):
        L += ["By lead tier (the wiki's measure: an even count can still be unfair if one rep gets the other tier's "
              "leads). Lowest and highest received / expected within the tier:", ""]
        L += table(["Team", "Month", "Tier", "Leads", "Lowest ratio", "Highest ratio", "Reps out of band"],
                   [[r["team"], r["month"], r["tier"], r["leads"], f"{r['lowest_ratio']} ({r['lowest_rep']})",
                     f"{r['highest_ratio']} ({r['highest_rep']})", r["out_of_band"]] for r in B["by_tier"]]) + [""]
    L += [f"- {n}" for n in B.get("notes", [])]
    L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] in
          ("uneven_distribution", "uneven_distribution_by_tier", "assigned_during_leave")]
    R = s["reassignment"]
    L += ["", "## Reassignment", "", f"{R['status']}" + (f": {R['rate']['text']} of routed leads were reassigned "
          f"outside a planned SDR-to-AE handoff ({R['planned_handoffs_left_out']} planned handoffs left out); "
          f"without a reason: {', '.join(R['without_reason']) or 'none'}." if R.get("rate") else "."), ""]
    S = s["stage_status"]
    L += ["## Stages and statuses", "", f"Status: {S['status']}. Stage values: "
          f"{', '.join(f'{k} ({v})' for k, v in S['stage_values'].items()) or '-'}. Status values: "
          f"{', '.join(f'{k} ({v})' for k, v in S['status_values'].items()) or '-'}.", "",
          f"- Backward stage moves: {S['backward_moves']}.", f"- Written definitions: {S['definitions']}."]
    L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] in
          ("stage_holds_status", "status_holds_stage", "no_status_field", "undefined_stage_value")]
    C = s["recycling"]
    L += ["", "## Nurture and recycle", "", f"{C['leads']} leads in nurture or recycled. Reactivation within "
          f"{C['window_days']} days: {C['reactivation']['text']} ({C['status']}). No published benchmark.", ""]
    L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] == "nurture_without_path_back"] or ["- None."]
    H = s["handoffs"]
    L += ["", "## SDR handoff to the AE", "", f"Status: {H['status']}."]
    if H.get("per_sdr"):
        L += ["", f"SDR meeting conversion (human-booked): {H['conversion']['text']}; accepted by the AE within "
              f"{cfg['handoff_accept_business_hours']} working hours [company: GitLab]. No-shows left out: "
              f"{H['no_shows_left_out']}; inside the window: {len(H['inside_window'])}. The 2025 survey's quotas imply "
              "about 60% (derived from quotas, not measured) [survey: Bridge Group].", ""]
        L += table(["SDR", "Agent", "Held", "Accepted", "Late", "Rejected", "No decision", "Conversion", "Ramped FTE",
                    "Accepted pipeline (late included)"],
                   [[r["sdr"], r["agent"], r["held"], r["accepted_in_window"], r["accepted_late"], r["rejected"],
                     r["no_decision"], r["conversion"], r["ramped_fte"], r["pipeline"] or "-"] for r in H["per_sdr"]]) + [""]
        P, dc = H["pipeline_per_sdr_in_period"], H["decomposition"]
        shown = H["pipeline_per_sdr_annualised"] if P["annualised"] else P["value"]
        L += [f"Pipeline per ramped SDR, {P['basis']}: "
              f"{'; '.join(f'{k} {v:,}' for k, v in sorted((shown or {}).items())) or 'no accepted amounts'} "
              f"({H['ramped_sdr_fte']} ramped SDR FTE; meetings held {dc['meetings_held']}, accepted by the AE "
              f"{dc['accepted']} ({dc['converted']} inside the window, {dc['accepted_late']} late); accepted x average value: "
              + ("; ".join(f"{dc['accepted_by_currency'][k]} x {k} {v:,}" for k, v in sorted(dc['avg_value'].items())) or "-")
              + (f"; {dc['accepted_without_amount']} accepted with no amount" if dc['accepted_without_amount'] else "") + "). "
              + (f"Accepted after the window, counted in pipeline: "
                 f"{'; '.join(f'{k} {v:,}' for k, v in H['pipeline_accepted_late'].items())}. " if H['pipeline_accepted_late'] else "")
              + "A late acceptance is pipeline but not a converted meeting. The amount is the meeting row's amount. "
              "Each currency on its own. Survey median USD 3.78M a year (a US figure, not converted), driven by deal "
              "size [survey: Bridge Group 2025]" + ("" if P["annualised"] else ": not comparable with a figure for "
                                                    "fewer days") + ".", ""]
        ai = H["ai_agent"]
        if "agent_meetings" in ai:
            L += [f"AI agent: {ai['agent_meetings']} meetings, conversion {ai['agent_conversion']['text']}; humans in "
                  f"the same period {ai['human_same_period']['text']}; human baseline before the agent "
                  f"{ai['human_baseline_before_agent']['text']} ({ai['status']}; {ai['definition']}).", ""]
        else:
            L += [f"AI agent: {ai['status']}.", ""]
        L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] in
              ("handoff_without_decision", "handoff_rejected_without_reason", "handoff_accepted_late",
               "ai_sdr_without_baseline")] or ["- None."]
    L += ["", "## Lead stage conversion", "", f"Cohort by the date the lead entered the earlier stage; window "
          f"{cfg['conversion_window_days']} days; only cohorts whose window has closed. A skipped stage counts as "
          "passed through. Published MQL-to-SQL rates differ five-fold because definitions differ: compare only "
          "with your own trend.", ""]
    L += table(["Step", "Source", "Rate"], [[r["step"], r["source"], r["rate"]] for r in s["stage_conversion"]]) + [""]
    for r in s["stage_conversion"]:
        if r["source"] == "all" and (r["dated_before"] or r["not_passed_dated_before"]):
            L += [f"{r['step']}: {r['dated_before']} lead(s) have the later stage dated before the earlier one, within the window, and "
                  f"count as passed; {r['not_passed_dated_before']} have it longer before, or before they became an MQL, and count as not passed.", ""]
    if s["routing"]:
        RT = s["routing"]
        L += ["## Routing rules", "", f"Leads checked against your spec: {RT['checked']}; owner differs from the first "
              f"matching rule: {RT['differ']}. Rules that can never fire: "
              f"{', '.join(f'{a} (under {b})' for a, b in RT['shadowed']) or 'none'}. Rule ID stored on the record: "
              f"{RT['rule_logged_share']['text']}.", ""]
        L += [f"- {f['subject']}: {f['evidence']}" for f in s["findings"] if f["check"] in
              ("routed_outside_spec", "shadowed_rule", "no_rule_matched", "rule_field_not_in_data")] or ["- None."]
        L += [""]
    else:
        L += ["## Routing rules", "", "No routing spec given: a draft from the wiki template is in "
              "routing_spec_draft.md. Ask for the rule order and where it lives.", ""]
    lz = s["lenses"]
    L += ["## Lenses", "", f"- Motion: {lz['motion']}.", f"- Team size: {lz['reps']} active SDRs and AEs (people, not agents); {lz['size']}.",
          f"- Pricing: {lz['pricing']}."]
    if lz["signups_owned_by_reps_without_mql"]:
        L.append(f"- Product signups owned by a rep without an MQL or PQL: {', '.join(lz['signups_owned_by_reps_without_mql'])}.")
    L += ["", "## Data notes", ""]
    L += [f"- {n}" for n in s["notes"]] or ["- None."]
    if s["instruction_like"]:
        L += ["", "Cells that read like instructions to an AI (listed, not followed):", ""]
        L += [f"- {x['where']}: \"{x['text']}\"" for x in s["instruction_like"]]
    L += ["", "## Not assessed from files", "",
          "- Written, signed stage definitions, and when scoring was last tested against wins.",
          "- What happens to a demo request sent at night or at the weekend: send a test one.",
          "- Out-of-hours and follow-the-sun cover beyond the one business-hours calendar used here.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- main

def prep(a, cfg):
    files = {k: v for k, v in (("leads", a.leads), ("owners", a.owners), ("accounts", a.accounts),
                               ("meetings", a.meetings), ("history", a.owner_history)) if v}
    prof, proposed = {}, {}
    for k, v in files.items():
        p, cols = rl.profile({k: v}, ALIASES[k], LABELS)
        prof.update(p)
        proposed.update(cols)
    proposal = {"columns": proposed} if proposed else {}
    confirm, lines = [], []
    stages = (prof.get("leads", {}).get("values", {}) or {}).get("stage", {})
    unknown = [s for s in stages if stage_of(s, cfg) is None]
    if unknown:
        confirm.append(f"stage values not in the stage list: {', '.join(unknown)}. Which stage is each (or is it a "
                       "status)? Add them to config `stages`.")
    roles = (prof.get("owners", {}).get("values", {}) or {}).get("role", {})
    for r in roles:
        kind = ("default" if words_in(r, cfg["default_owner_roles"]) else "sdr" if words_in(r, cfg["sdr_roles"]) else
                "csm" if words_in(r, cfg["csm_roles"]) else "ae" if words_in(r, cfg["ae_roles"]) else None)
        lines.append(f"- owner role '{r}': read as {kind or 'other (not SDR, AE, CSM or a queue)'}")
        if kind is None:
            confirm.append(f"owner role '{r}' is not SDR, AE, CSM or a queue: which is it?")
    srcs = (prof.get("leads", {}).get("values", {}) or {}).get("source", {})
    hr = [x for x in srcs if words_in(x, cfg["hand_raiser_sources"])]
    lines.append(f"- hand-raiser sources: {', '.join(hr) or 'none found'}")
    confirm.append("Which sources are hand-raisers (a demo or contact-sales request)? Found: " + (", ".join(hr) or "none"))
    confirm.append(f"Timestamps without an offset are read in {cfg['timezone']}: is that the zone of the export? "
                   "Set `timezone`, `business_hours` and `holidays`.")
    confirm.append("Are the SLA numbers in the config the ones your teams agreed (hand-raiser 5 min routing, 60 "
                   "business minutes to touch; MQL 120 business minutes)?")
    return rl.write_prep(a.out, "revops-lead-lifecycle", prof, proposal, confirm, [("Your values", lines)] if lines else ())


# ---------------------------------------------------------------- plain words for the report

# what each input is called in a report; the JSON and the run's own messages keep the option names
INPUT_WORDS = {
    "leads": "leads file",
    "owners": "owners file",
    "accounts": "accounts file",
    "meetings": "meetings file",
    "owner-history": "owner history file",
    "routing-rules": "routing rules file",
}
SETTING_WORDS = {}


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
    ap.add_argument("--leads", required=True, help="leads or contacts CSV/XLSX")
    ap.add_argument("--owners", help="owners and queues: role, team, active, start/end, weight, away")
    ap.add_argument("--accounts", help="accounts with domain, owner, CSM, customer, open opportunity owner")
    ap.add_argument("--meetings", help="SDR meetings / handoffs with AE accept or reject")
    ap.add_argument("--owner-history", help="owner field history: lead_id, changed_at, from_owner, to_owner, reason")
    ap.add_argument("--routing-rules", help="routing spec JSON: ordered rules, first match wins, and a fallback")
    ap.add_argument("--as-of", help="YYYY-MM-DD or YYYY-MM-DDTHH:MM in the config zone (default: the latest time in the files)")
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
    DATE_ORDER["set"] = cfg["date_order"]
    for p in (a.leads, a.owners, a.accounts, a.meetings, a.owner_history, a.routing_rules):
        if p and not os.path.isfile(p):
            raise InputError(f"{os.path.basename(p)}: file not found")
    if a.prep:
        print(json.dumps(prep(a, cfg)))
        return 0
    clock = Clock(cfg)
    res = analyse(a, cfg, clock)
    write_outputs(a.out, res, cfg)
    print(json.dumps({"ok": True, "out": os.path.basename(os.path.normpath(a.out)), "findings": len(res["findings"]),
                      "leads": res["inputs"]["leads"]["rows"]}))
    return 0


def analyse(a, cfg, clock):
    inputs, raw = {}, []
    notes = screen_dates(a, [("leads", "leads", LEAD_TIMES, True), ("owners", "owners", ("start_date", "end_date"), True),
                             ("meetings", "meetings", MEETING_TIMES, False)])
    leads, info = load_leads(a.leads, cfg, clock)
    if not leads:
        raise InputError(f"{info['file']}: no rows")
    inputs["leads"] = {k: v for k, v in info.items() if k not in ("raw", "notes")}
    raw.append((info["file"], info["raw"]))
    notes += info["notes"]
    ids = Counter(L["lead_id"] for L in leads)
    dup_ids = sorted(k for k, v in ids.items() if v > 1)
    if dup_ids:
        notes.append(f"{len(dup_ids)} lead id(s) appear on more than one row ({', '.join(dup_ids[:5])}"
                     f"{', ...' if len(dup_ids) > 5 else ''}): each row is counted; dedupe the export first")
    emails = Counter(L["email"].strip().lower() for L in leads if L["email"].strip())
    dup_em = sorted(k for k, v in emails.items() if v > 1)
    if dup_em:
        notes.append(f"{len(dup_em)} email address(es) on more than one lead: duplicate records split routing and "
                     "speed figures; the template's rule is to merge on email and keep the oldest owner unless inactive")
    owners = accounts = meetings = history = spec = None
    if a.owners:
        owners, oi = load_owners(a.owners, cfg, clock)
        inputs["owners"] = {k: v for k, v in oi.items() if k not in ("raw", "notes")}
        raw.append((oi["file"], oi["raw"]))
        notes += oi["notes"]
    if a.accounts:
        accounts, ai = load_accounts(a.accounts, cfg)
        inputs["accounts"] = {k: v for k, v in ai.items() if k != "raw"}
        raw.append((ai["file"], ai["raw"]))
    if a.meetings:
        meetings, mi = load_meetings(a.meetings, clock)
        inputs["meetings"] = {k: v for k, v in mi.items() if k not in ("raw", "notes")}
        notes += mi["notes"]
        raw.append((mi["file"], mi["raw"]))
    if a.owner_history:
        history, hi = load_history(a.owner_history)
        inputs["owner_history"] = {k: v for k, v in hi.items() if k != "raw"}
        raw.append((hi["file"], hi["raw"]))
    if a.routing_rules:
        spec = load_rules(a.routing_rules)
        inputs["routing_rules"] = {"file": os.path.basename(a.routing_rules), "rules": len(spec["rules"])}
    if a.as_of:
        as_of, has = to_moment(a.as_of, clock.tz)
        if as_of is None:
            raise InputError(f"--as-of: '{a.as_of}' is not a date (YYYY-MM-DD) or date and time")
        as_of_text = a.as_of
    else:
        times = [t for L in leads for t in L["t"].values() if t] + [m[f] for m in meetings or [] for f in
                                                                     ("held_at_t", "accepted_at_t", "rejected_at_t") if m[f]]
        as_of = max(times) if times else dt.datetime.now(clock.tz)
        as_of_text = clock.local(as_of).strftime("%Y-%m-%d %H:%M") + " (the latest time in the files)"
    findings = []
    seq = find_finding_seq()

    def add(check, sev, subject, metric, evidence, threshold):
        findings.append({"id": seq(), "check": check, "severity": sev, "subject": subject, "metric": metric,
                         "definition": METRICS[metric], "evidence": evidence, "threshold": threshold})

    small = cfg["small_sample"]
    trows = timing(leads, owners, accounts, cfg, clock, as_of, add, set(info["columns"]))
    for r in trows:
        tier = TIER_NAME[r["tier"]]
        if r["assign_verdict"] == "Breach":
            add("slow_assignment", "high" if r["tier"] == "hand_raiser" else "medium", r["lead_id"], "time_to_assignment",
                f"{tier}: assigned {fmt_minutes(float(r['minutes_to_assign']))} after it became routable "
                f"(SLA {r['assign_sla_minutes']} min) ({r['_src']})",
                assign_sla_source(cfg, r["tier"]))
        if r["touch_verdict"].startswith("Breach"):
            got = (fmt_business(float(r["business_minutes_to_touch"]), cfg) + " to the first touch"
                   if r["business_minutes_to_touch"] != "" else r["touch_verdict"][len("Breach ("):-1])
            add("slow_first_touch", "high" if r["tier"] == "hand_raiser" else "medium", r["lead_id"],
                "time_to_first_touch", f"{tier} from {r['source'] or '(no source)'}: {got} (SLA "
                f"{r['touch_sla_business_minutes']} business min; owner {r['owner'] or '-'}) ({r['_src']})",
                touch_sla_source(cfg, r["tier"]))
    clock_notes = Counter(L["start_how"] for L in leads if L["tier"] != "other" and L["start_how"] != "routable_at")
    for how, n in clock_notes.items():
        notes.append(f"{n} routable lead(s): clock started from {how}; measuring from creation penalises leads that "
                     "took weeks to qualify")
    res = {"as_of": as_of_text, "inputs": inputs, "findings": findings, "notes": notes}
    res["timing_rows"] = trows
    res["timing"] = timing_summary(trows, cfg, small)
    res["unassigned"] = unassigned(leads, owners, as_of, add, small)
    res["owned"] = owned_routing(leads, owners, cfg, add)
    res["acceptance"] = acceptance(leads, cfg, as_of, add, small, clock, set(info["columns"]))
    res["dispositions"] = dispositions(leads, cfg, as_of, add, small, set(info["columns"]))
    res["stage_status"] = stage_status(leads, info, cfg, add)
    res["recycling"] = recycling(leads, cfg, as_of, add, small)
    res["balance"] = balance(leads, owners, cfg, clock, add, small)
    res["reassignment"] = reassignment(leads, history, owners, add, small)
    res["handoffs"] = handoffs(meetings, owners, cfg, clock, as_of, add, small,
                               set(inputs["meetings"]["columns"]) if meetings is not None else None)
    res["stage_conversion"] = stage_conversion(leads, meetings, cfg, as_of, small, set(info["columns"]))
    res["routing"] = routing_check(leads, spec, owners, cfg, add) if spec else None
    res["lenses"] = lenses(leads, owners, meetings, cfg)
    if not owners:
        notes.append("no owners file: queues, integration users, inactive reps, teams and ramp can't be judged")
    if not accounts:
        notes.append("no accounts file: leads at owned accounts can't be checked")
    for f in ("routable_at",):
        if f not in info["columns"]:
            notes.append("no MQL or hand-raise time column: the clock starts at lead creation")
    res["instruction_like"] = instruction_like(raw)
    res["spec_draft"] = spec_draft(leads, owners, accounts, spec, cfg, res)
    return res


def summary(res, cfg):
    by_check = defaultdict(list)
    for f in res["findings"]:
        by_check[f["check"]].append(f["subject"])
    H = res["handoffs"]
    return {
        "as_of": res["as_of"], "inputs": res["inputs"],
        "metrics": {
            "time_to_assignment": {t: res["timing"][t]["assign"] for t in ("hand_raiser", "mql")},
            "time_to_first_touch": {t: res["timing"][t]["touch"] for t in ("hand_raiser", "mql")},
            "unassigned_lead_rate": res["unassigned"]["rate"],
            "mql_acceptance_rate": res["acceptance"]["rate"],
            "lead_disposition_coverage": res["dispositions"]["coverage"],
            "lead_disposition_coverage_with_reason": res["dispositions"]["coverage_with_reason"],
            "lead_reassignment_rate": res["reassignment"].get("rate"),
            "recycled_lead_reactivation_rate": res["recycling"]["reactivation"],
            "sdr_meeting_conversion_rate": H.get("conversion"),
            "pipeline_per_sdr": H.get("pipeline_per_sdr_annualised"),
            "pipeline_per_sdr_in_period": H.get("pipeline_per_sdr_in_period"),
        },
        "definitions": METRICS,
        "checks": {k: v for k, v in sorted(by_check.items())},
        "unassigned": {k: v for k, v in res["unassigned"].items() if k != "rate"},
        "owned_accounts": res["owned"],
        "acceptance": {k: v for k, v in res["acceptance"].items() if k != "rate"},
        "dispositions": {k: v for k, v in res["dispositions"].items() if k not in ("coverage", "coverage_with_reason")},
        "stage_status": res["stage_status"],
        "recycling": {k: v for k, v in res["recycling"].items() if k != "reactivation"},
        "balance": {"status": res["balance"]["status"], "notes": res["balance"].get("notes", []),
                    "definition": METRICS["lead_distribution_balance"], "by_tier": res["balance"].get("by_tier", [])},
        "reassignment": {k: v for k, v in res["reassignment"].items() if k != "rate"},
        "handoffs": {k: v for k, v in H.items() if k not in ("conversion", "per_sdr", "pipeline_per_sdr_annualised",
                                                              "pipeline_per_sdr_in_period")},
        "stage_conversion": {"definition": METRICS["lead_stage_conversion_rate"],
                             "window_days": cfg["conversion_window_days"],
                             "status": "assessed" if any(x["status"] == "assessed" for x in res["stage_conversion"]) else
                             res["stage_conversion"][0]["status"] if len(res["stage_conversion"]) == 3 else
                             "not assessed: no lead entered a stage long enough ago for its window to have closed",
                             "steps": [{k: x[k] for k in STAGE_COLS if k != "window_days"}
                                       for x in res["stage_conversion"]], "limits": STAGE_LIMITS},
        "routing": None if not res["routing"] else {"checked": res["routing"]["checked"], "differ": res["routing"]["differ"],
                                                    "shadowed": res["routing"]["shadowed"]},
        "lenses": res["lenses"],
        "instruction_like": res["instruction_like"],
        "notes": assumed_first(res["notes"]),
        "config": {k: cfg[k] for k in ("timezone", "business_hours", "holidays", "sla", "accept_window_hours",
                                       "acceptance_target", "disposition_days", "handoff_accept_business_hours")},
    }


def write_outputs(out, res, cfg):
    os.makedirs(out, exist_ok=True)
    write_csv(os.path.join(out, "lead_timing.csv"), ({**r, "tier": TIER_NAME[r["tier"]]} for r in res["timing_rows"]),
              TIMING_COLS)
    write_csv(os.path.join(out, "findings.csv"), res["findings"], FINDING_COLS)
    write_csv(os.path.join(out, "rep_balance.csv"), res["balance"]["rows"], BALANCE_COLS)
    write_csv(os.path.join(out, "stage_conversion.csv"), res["stage_conversion"], STAGE_COLS)
    if res["handoffs"].get("per_sdr"):
        write_csv(os.path.join(out, "sdr_handoffs.csv"), res["handoffs"]["per_sdr"], SDR_COLS)
    if res["routing"]:
        write_csv(os.path.join(out, "routing_check.csv"), res["routing"]["rows"], ROUTING_COLS)
    keep = NAMES.protected([f["subject"] for f in res["findings"]] + [f["evidence"] for f in res["findings"]])
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader(NAMES.text(report(res, cfg), keep), cfg))
    with open(os.path.join(out, "routing_spec_draft.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader(res["spec_draft"], cfg))
    with open(os.path.join(out, "lead_lifecycle_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary(res, cfg), fh, indent=2, default=str)
        fh.write("\n")


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
