#!/usr/bin/env python3
"""Post-sale delivery check: closed-won handoff, provisioning, onboarding, time to value and support by tier.

Read-only: reads CSV/XLSX exports, writes one output folder. Never network. Standard library only (openpyxl only
if an .xlsx is given).

    python3 onboarding_support.py --deals deals.csv [--provisioning provisioning.csv] [--onboarding onboarding.csv]
        [--handoff handoff.csv] [--tickets tickets.csv] [--accounts accounts.csv] [--as-of YYYY-MM-DD]
        [--config config.json] [--prep] --out onboarding-support-report/
"""

import argparse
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

SKILL = "revops-onboarding-support"

# ---------------------------------------------------------------- config

DEFAULTS = {
    "date_order": "auto",               # dmy, mdy or auto: whether 03/04/2026 is 3 April or 4 March. auto asks each file
    "timezone": "UTC",
    "business_hours": ["09:00", "17:00"],
    "weekend": [5, 6],
    "holidays": [],
    "window_days": 90,
    "cohort_days": 180,
    "wwp_window_days": 90,
    "provision_sla_business_days": {"standard": 0, "custom": 10},
    "kickoff_target_days": 14,
    "first_value_target_days": {"default": 30},
    "onboarding_target_days": {"default": 45},
    "support_targets": {"Enterprise": 8, "Premium": 24, "Standard": 48, "Self-serve": 72},
    "support_clock": "weekdays",
    "sla_goal": 0.95,
    "escalate_after_hours": 1,
    "ai_reply_counts_as_first_response": False,
    "repeat_contact_days": 7,
    "ticket_share_ratio": 1.5,
    "ticket_share_min": 0.2,
    "unlinked_ticket_max": 0.05,
    "min_tickets_for_rate": 20,
    "excluded_ticket_values": ["spam", "duplicate", "merged", "test"],   # [wiki: tickets-per-account-by-tier, "spam and duplicates"]; merged, test [pack default]
    "csm_before_close_tiers": ["Enterprise"],
    "csat_satisfied_min": 4,
    "handoff_required": None,
}
CLOCKS = ("calendar", "weekdays", "business")

STANDARD_NAMES = ("high", "medium", "low", "check", "Won without provisioning", "Provisioned late",
                  "Kickoff before access", "Metering not confirmed", "Onboarding past target",
                  "No success criteria", "First value overdue", "Exit without first value", "First value is go-live",
                  "Kickoff late", "No handoff record", "Handoff incomplete", "CSM not before close",
                  "SLA below goal", "SLA breach", "Top tier not faster", "Ticket share over revenue share",
                  "Tickets without an account")

PART_A = ("legal_entity", "order_form", "products", "contract_dates", "term", "billing_terms", "usage_terms",
          "renewal_terms", "non_standard_approval", "billing_contact", "provisioning_parameters")
PART_B = ("why_bought", "success_criteria", "use_cases", "stakeholders", "promises", "technical_environment",
          "risks", "services_scope", "expansion_paths")
TECHNICAL_TYPES = {"api", "data", "platform", "integration"}
USAGE_PRICING = {"usage", "usage based", "consumption", "hybrid", "credits", "credit", "commit", "pay as you go"}
PLACEHOLDERS = {"tbd", "tba", "todo", "to do", "?", "??", "-", "--", "...", "x", "xx", "see notes", "see email",
                "see slack", "see chat", "pending", "later", "notes", "fill in", "placeholder"}


class InputError(ValueError):
    pass


def config(user=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in (user or {}).items():
        if k in ("provision_sla_business_days",) and isinstance(v, dict):
            cfg[k] = {**cfg[k], **v}
        elif k in ("first_value_target_days", "onboarding_target_days") and isinstance(v, dict):
            cfg[k] = {**cfg[k], **{norm_key(x) if x != "default" else x: y for x, y in v.items()}}
        else:
            cfg[k] = v
    return cfg


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def check_config(cfg):
    unknown = sorted(set(cfg) - set(DEFAULTS))
    if unknown:
        return f"unknown key(s): {', '.join(unknown)} (keys: {', '.join(sorted(DEFAULTS))}, columns, names)"
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        return "date_order must be dmy (03/04 is 3 April), mdy (4 March) or auto"
    try:
        tz_of(cfg["timezone"])
    except Exception:
        return f"timezone '{cfg['timezone']}' is not a known time zone (use an IANA name such as Europe/Berlin)"
    bh = cfg["business_hours"]
    if not (isinstance(bh, list) and len(bh) == 2 and all(isinstance(x, str) and re.fullmatch(r"\d{2}:\d{2}", x)
                                                          for x in bh) and bh[0] < bh[1]):
        return "business_hours must be two HH:MM times, opening before closing, such as [\"09:00\", \"17:00\"]"
    if not (isinstance(cfg["weekend"], list) and all(isinstance(x, int) and 0 <= x <= 6 for x in cfg["weekend"])
            and len(cfg["weekend"]) < 7):
        return "weekend must be a list of weekday numbers (Monday 0 ... Sunday 6), not all seven"
    if not isinstance(cfg["holidays"], list) or any(to_date(x) is None for x in cfg["holidays"]):
        return "holidays must be a list of YYYY-MM-DD dates"
    for k in ("window_days", "cohort_days", "wwp_window_days", "kickoff_target_days", "repeat_contact_days",
              "min_tickets_for_rate"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 1:
            return f"{k} must be a whole number of 1 or more"
    sla = cfg["provision_sla_business_days"]
    if not (isinstance(sla, dict) and set(sla) == {"standard", "custom"} and all(isinstance(v, int) and v >= 0
                                                                                for v in sla.values())):
        return "provision_sla_business_days must be {\"standard\": days, \"custom\": days} in whole business days"
    for k in ("first_value_target_days", "onboarding_target_days"):
        v = cfg[k]
        if not (isinstance(v, dict) and "default" in v and all(isinstance(x, int) and x > 0 for x in v.values())):
            return f"{k} must map product types (and \"default\") to whole days above 0"
    st = cfg["support_targets"]
    if not isinstance(st, dict):
        return "support_targets must map each tier to hours, or to {\"hours\": h, \"clock\": calendar|weekdays|business}"
    for tier, v in st.items():
        h = v.get("hours") if isinstance(v, dict) else v
        c = v.get("clock", cfg["support_clock"]) if isinstance(v, dict) else cfg["support_clock"]
        if not _num(h) or h <= 0 or c not in CLOCKS:
            return f"support_targets['{tier}']: hours above 0 and a clock of {', '.join(CLOCKS)}"
    if cfg["support_clock"] not in CLOCKS:
        return f"support_clock must be one of {', '.join(CLOCKS)}"
    for k in ("sla_goal", "ticket_share_min", "unlinked_ticket_max"):
        if not _num(cfg[k]) or not 0 <= cfg[k] <= 1:
            return f"{k} must be a share from 0 to 1"
    for k in ("escalate_after_hours", "ticket_share_ratio", "csat_satisfied_min"):
        if not _num(cfg[k]) or cfg[k] < 0:
            return f"{k} must be a number of 0 or more"
    if not isinstance(cfg["ai_reply_counts_as_first_response"], bool):
        return "ai_reply_counts_as_first_response must be true or false"
    ex = cfg["excluded_ticket_values"]
    if not (isinstance(ex, list) and all(isinstance(x, str) and x.strip() for x in ex)):
        return "excluded_ticket_values must be a list of ticket status or type values, such as [\"spam\", \"duplicate\"]"
    if not isinstance(cfg["csm_before_close_tiers"], list):
        return "csm_before_close_tiers must be a list of tier names"
    hr = cfg["handoff_required"]
    if hr is not None:
        if not (isinstance(hr, dict) and set(hr) <= {"part_a", "part_b"} and all(
                isinstance(v, list) and set(v) <= set(PART_A + PART_B) for v in hr.values())):
            return f"handoff_required must be {{\"part_a\": [...], \"part_b\": [...]}} using: {', '.join(PART_A + PART_B)}"
    return None


# ---------------------------------------------------------------- reading

ALIASES = {
    "deals": {
        "deal_id": ["deal_id", "opportunity_id", "opp_id", "order_id", "contract_id", "id"],
        "account": ["account", "account_name", "customer", "company", "client"],
        "close_date": ["close_date", "closed_won_date", "won_date", "closed_at", "close", "closedate"],
        "start_date": ["start_date", "contract_start", "contract_start_date", "service_start", "start"],
        "product": ["product", "product_name", "sku"],
        "product_type": ["product_type", "offering", "product_category", "product_kind"],
        "custom": ["custom", "custom_product", "is_custom", "custom_delivery"],
        "tier": ["tier", "support_tier", "customer_tier", "plan", "segment"],
        "arr": ["arr", "annual_value", "acv", "amount", "annual_recurring_revenue"],
        "currency": ["currency", "ccy", "currency_code"],
        "motion": ["motion", "sales_motion", "channel", "purchase_channel"],
        "pricing_model": ["pricing_model", "pricing", "price_model"],
        "deal_type": ["deal_type", "opportunity_type", "type", "business_type", "dealtype"],
        "status": ["status", "stage", "deal_stage", "dealstage"],
        "owner": ["owner", "rep", "opportunity_owner", "account_executive", "ae"],
    },
    "provisioning": {
        "deal_id": ["deal_id", "opportunity_id", "opp_id", "order_id", "contract_id"],
        "account": ["account", "account_name", "customer", "company"],
        "provisioned_at": ["provisioned_at", "provisioning_complete", "completed_at", "live_access_at",
                           "delivered_at", "provisioned_on", "first_delivery_at"],
        "method": ["method", "provisioning_method", "mode", "provisioned_by"],
        "status": ["status", "provisioning_status", "state"],
        "metering_live_at": ["metering_live_at", "metering_live", "metering_on", "metering_started_at"],
    },
    "onboarding": {
        "deal_id": ["deal_id", "opportunity_id", "opp_id", "order_id", "contract_id"],
        "account": ["account", "account_name", "customer", "company"],
        "milestone": ["milestone", "milestone_name", "step", "event"],
        "date": ["date", "completed_at", "milestone_date", "done_at", "reached_at"],
        "kickoff_at": ["kickoff_at", "kickoff", "kickoff_date"],
        "success_plan_at": ["success_plan_at", "success_plan", "success_plan_date"],
        "baseline": ["baseline", "baseline_metrics", "current_metrics"],
        "success_measure": ["success_measure", "success_metric", "success_criteria", "target_outcome"],
        "success_target_date": ["success_target_date", "target_date", "success_date"],
        "first_value_at": ["first_value_at", "first_value", "first_value_date", "ttv_date"],
        "first_value_event": ["first_value_event", "value_event", "first_value_definition"],
        "live_at": ["live_at", "go_live", "go_live_date", "live_date", "went_live"],
        "exit_at": ["exit_at", "onboarding_exit", "onboarding_complete", "completed_onboarding", "exit_date"],
    },
    "handoff": {
        "deal_id": ["deal_id", "opportunity_id", "opp_id", "order_id", "contract_id"],
        "handoff_at": ["handoff_at", "submitted_at", "package_date", "handoff_date"],
        "csm_assigned_at": ["csm_assigned_at", "csm_introduced_at", "csm_added_at", "csm_joined_at"],
        "non_standard_terms": ["non_standard_terms", "special_terms", "nonstandard_terms"],
        "legal_entity": ["legal_entity", "billing_account", "entity"],
        "order_form": ["order_form", "signed_order_form", "order_form_link", "contract_link"],
        "products": ["products", "products_and_prices", "line_items"],
        "contract_dates": ["contract_dates", "start_and_end", "contract_term_dates"],
        "term": ["term", "term_length", "ramp_schedule"],
        "billing_terms": ["billing_terms", "billing_frequency", "payment_terms"],
        "usage_terms": ["usage_terms", "usage_commitment", "credits", "overage"],
        "renewal_terms": ["renewal_terms", "auto_renew_terms"],
        "non_standard_approval": ["non_standard_approval", "approval_link", "approvals"],
        "billing_contact": ["billing_contact", "invoicing_instructions", "po_number"],
        "provisioning_parameters": ["provisioning_parameters", "provisioning", "entitlements", "delivery_parameters"],
        "why_bought": ["why_bought", "problem", "trigger_event", "reason_for_purchase"],
        "success_criteria": ["success_criteria", "success_measures", "measurable_success"],
        "use_cases": ["use_cases", "use_case", "scope"],
        "stakeholders": ["stakeholders", "contacts", "economic_buyer"],
        "promises": ["promises", "what_was_promised", "commitments_made"],
        "technical_environment": ["technical_environment", "integrations", "tech_stack", "technical_needs"],
        "risks": ["risks", "open_risks"],
        "services_scope": ["services_scope", "services", "open_support_issues"],
        "expansion_paths": ["expansion_paths", "commercial_levers", "expansion"],
    },
    "tickets": {
        "ticket_id": ["ticket_id", "case_id", "case_number", "conversation_id", "id"],
        "account": ["account", "account_name", "customer", "company", "organization", "organisation"],
        "tier": ["tier", "support_tier", "plan", "priority_tier"],
        "created_at": ["created_at", "created", "opened_at", "created_date"],
        "first_response_at": ["first_response_at", "first_reply_at", "first_responded_at"],
        "first_response_by": ["first_response_by", "first_reply_by", "first_responder_type", "responder_type"],
        "first_human_response_at": ["first_human_response_at", "first_agent_reply_at", "first_human_reply_at"],
        "resolved_at": ["resolved_at", "closed_at", "solved_at"],
        "channel": ["channel", "source", "via"],
        "ai_involved": ["ai_involved", "bot_involved", "ai_participated"],
        "ai_resolved": ["ai_resolved", "resolved_by_ai", "bot_resolved", "automated_resolution"],
        "status": ["status", "state"],
        "type": ["type", "ticket_type", "category"],
        "requester_type": ["requester_type", "raised_by", "requester_role"],
        "csat": ["csat", "satisfaction", "csat_score", "rating"],
    },
    "accounts": {
        "account": ["account", "account_name", "customer", "company", "name"],
        "tier": ["tier", "support_tier", "plan", "customer_tier", "segment"],
        "arr": ["arr", "annual_value", "mrr_x12", "recurring_revenue", "revenue"],
        "currency": ["currency", "ccy", "currency_code"],
        "active": ["active", "is_active", "status", "customer_status"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
FIELDS = sorted({f for a in ALIASES.values() for f in a})
LABELS = {}
NAMES = rl.Names({})


def norm_key(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def read_table(path, kind):
    """(rows as {field: text}, fields present, headers not matched). Rows carry _row (file line) and _raw."""
    name = os.path.basename(path)
    try:
        heads, data = rl.read_raw(path, limit=10 ** 7)
    except rl.PrepError as e:
        raise InputError(str(e))
    except OSError as e:
        raise InputError(f"could not read {name}: {e.strerror or e}")
    head = [rl.norm_header(h) for h in heads if h]
    chosen = rl.pick_columns(head, ALIASES[kind], LABELS)
    used = set(chosen.values())
    rows = []
    for i, r in enumerate(data):
        row = {f: r.get(c, "") for f, c in chosen.items()}
        row["_row"], row["_raw"], row["_file"] = i + 2, r, name
        rows.append(row)
    return rows, set(chosen), [h for h in head if h not in used]


NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})(?:(?:,|[ T])\s*(.*))?$")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%d-%b-%Y", "%Y/%m/%d")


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


def to_date(v, day_first=False):
    x = to_when(v, None, day_first)
    return x[0].date() if x and isinstance(x[0], dt.datetime) else (x[0] if x else None)


def to_when(v, tz, day_first=False):
    """(value, has_time): a timezone-aware datetime in tz when the cell has a time, else a date. None if unreadable.
    A cell with its own offset (Z, +02:00) is converted to tz; a cell without one is read as tz wall-clock time."""
    s = str(v or "").strip()
    if not s:
        return None
    iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2})?)?$", s)
    if iso:
        y, mo, d, hh, mm, ss, off = iso.groups()
        try:
            day = dt.date(int(y), int(mo), int(d))
        except ValueError:
            return None
        if hh is None:
            return day, False
        x = _aware(day, int(hh), int(mm), int(ss or 0), off, tz)
        return (x, True) if x else None
    if re.fullmatch(r"\d{4}/\d{2}/\d{2}", s):
        try:
            return dt.datetime.strptime(s, "%Y/%m/%d").date(), False
        except ValueError:
            return None
    m = NUMERIC_DATE.match(s)
    if m:
        dd = numeric_date(*(int(x) for x in m.groups()[:3]), day_first)
        if dd is None:
            return None
        if not m.group(4):
            return dd, False
        t = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([ap])?\.?(?:m\.?)?", m.group(4).strip(), re.I)
        if not t:
            return None
        hh = int(t.group(1)) % 12 + (12 if (t.group(4) or "").lower() == "p" else 0) if t.group(4) else int(t.group(1))
        x = _aware(dd, hh, int(t.group(2)), int(t.group(3) or 0), None, tz)
        return (x, True) if x else None
    for fmt in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date(), False
        except ValueError:
            continue
    return None


def _aware(day, hh, mm, ss, off, tz):
    if hh > 23 or mm > 59 or ss > 59:
        return None
    naive = dt.datetime(day.year, day.month, day.day, hh, mm, ss)
    if off:
        if off == "Z":
            zone = dt.timezone.utc
        else:
            sign = 1 if off[0] == "+" else -1
            o = off[1:].replace(":", "")
            zone = dt.timezone(sign * dt.timedelta(hours=int(o[:2]), minutes=int(o[2:])))
        x = naive.replace(tzinfo=zone)
        return x.astimezone(tz) if tz else x
    return naive.replace(tzinfo=tz) if tz else naive


def tz_of(name):
    if name in ("UTC", "Etc/UTC", "Z"):
        return dt.timezone.utc
    from zoneinfo import ZoneInfo
    return ZoneInfo(name)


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
    """The currency written in an amount cell ('EUR 100000', 'A$5,000', '100 USD', '€5'), or None."""
    t = str(text or "").strip().strip("()")
    m = re.match(r"^([A-Za-z]{1,2})\$", t)
    if m and m.group(1).upper() in PREFIXED_DOLLARS:
        return PREFIXED_DOLLARS[m.group(1).upper()]
    m = re.match(r"^([A-Za-z]{3})\b", t) or re.search(r"\b([A-Za-z]{3})$", t)
    if m:
        return m.group(1).upper()
    sym = {"€": "EUR", "£": "GBP", "₩": "KRW"}
    return next((v for k, v in sym.items() if t.startswith(k) or t.endswith(k)), None)


YES = {"yes", "y", "true", "1", "x", "done", "automatic", "auto"}
NO = {"no", "n", "false", "0", "", "manual"}


def to_bool(v):
    k = norm_key(v)
    if str(v or "").strip().lower() in ("x", "✓"):
        return True
    return True if k in YES else False if k in NO else None


def filled(v):
    """A handoff value counts when it says something: blank and placeholders ('TBD', 'see notes', '-') do not.
    'None' and 'n/a' are answers."""
    s = str(v or "").strip()
    return bool(s) and norm_key(s) not in PLACEHOLDERS and s.lower() not in PLACEHOLDERS


# ---------------------------------------------------------------- calendars and clocks

class Clock:
    def __init__(self, cfg):
        self.tz = tz_of(cfg["timezone"])
        self.weekend = set(cfg["weekend"])
        self.holidays = {to_date(x) for x in cfg["holidays"]}
        o, c = cfg["business_hours"]
        self.open = dt.time(int(o[:2]), int(o[3:]))
        self.close = dt.time(int(c[:2]), int(c[3:]))

    def working(self, d):
        return d.weekday() not in self.weekend and d not in self.holidays

    def add_bdays(self, d, n):
        """The date n business days after d; with n = 0, d itself or the next business day."""
        while not self.working(d):
            d += dt.timedelta(days=1)
        while n > 0:
            d += dt.timedelta(days=1)
            if self.working(d):
                n -= 1
        return d

    def bdays_between(self, a, b):
        """Business days d with a < d <= b (0 when b is on or before a)."""
        n, d = 0, a
        if b <= a:
            return 0
        if (b - a).days > 36500:
            raise InputError("a date range of more than 100 years: check the dates")
        while d < b:
            d += dt.timedelta(days=1)
            n += self.working(d)
        return n

    def _window(self, day, clock):
        """The open interval of one local day under the clock, as naive local datetimes, or None."""
        start = dt.datetime.combine(day, dt.time(0))
        if clock == "calendar":
            return start, start + dt.timedelta(days=1)
        if not self.working(day):
            return None
        if clock == "weekdays":
            return start, start + dt.timedelta(days=1)
        return dt.datetime.combine(day, self.open), dt.datetime.combine(day, self.close)

    def local(self, x):
        return x.astimezone(self.tz).replace(tzinfo=None) if x.tzinfo else x

    def elapsed(self, a, b, clock):
        """Hours between two datetimes that the clock counts (wall-clock hours in the configured time zone)."""
        a, b = self.local(a), self.local(b)
        if b <= a:
            return 0.0
        if clock == "calendar":
            return (b - a).total_seconds() / 3600
        total, day = 0.0, a.date()
        if (b.date() - day).days > 36500:
            raise InputError("a time range of more than 100 years: check the timestamps")
        while day <= b.date():
            w = self._window(day, clock)
            if w:
                lo, hi = max(a, w[0]), min(b, w[1])
                if hi > lo:
                    total += (hi - lo).total_seconds() / 3600
            day += dt.timedelta(days=1)
        return total

    def due(self, a, hours, clock):
        """The local datetime at which the clock has counted `hours` from a."""
        a = self.local(a)
        if clock == "calendar":
            return a + dt.timedelta(hours=hours)
        left, day = hours * 3600.0, a.date()
        for _ in range(36500):
            w = self._window(day, clock)
            if w:
                lo = max(a, w[0])
                if w[1] > lo:
                    span = (w[1] - lo).total_seconds()
                    if span >= left:
                        return lo + dt.timedelta(seconds=left)
                    left -= span
            day += dt.timedelta(days=1)
        raise InputError("a response target that never falls due: check the support clock")


def median(xs):
    return statistics.median(xs) if xs else None


def p90(xs):
    """Nearest-rank 90th percentile."""
    if not xs:
        return None
    s = sorted(xs)
    return s[max(0, math.ceil(0.9 * len(s)) - 1)]


def r1(x):
    return None if x is None else round(x, 1)


def pct(x):
    return "n/a" if x is None else f"{x * 100:.1f}%"


def share(a, b):
    return (a / b) if b else None


# ---------------------------------------------------------------- metric definitions (cited in every finding)

WIKI = "https://github.com/davidcelekli/davidc-revops/blob/main/skills/revops-complete-audit/references/wiki/"
METRICS = {
    "time_to_provision": ("Time to provision", "business days from the later of closed won and contract start to "
                          "the provisioning-complete date (0 when provisioned on or before it)",
                          "metrics/time-to-provision.md"),
    "won_without_provisioning": ("Won without provisioning", "closed-won deals (last 90 days) whose provisioning "
                                 "service level has passed with no completed provisioning record, over all such deals "
                                 "past their service level; future starts, self-serve and reversed deals left out",
                                 "metrics/won-without-provisioning.md"),
    "onboarding_duration": ("Onboarding duration", "days from onboarding start (the later of contract start and "
                            "provisioning complete) to the onboarding exit", "metrics/onboarding-duration.md"),
    "time_to_value": ("Time to value", "days from onboarding start (the later of contract start and provisioning "
                      "complete) to the recorded first-value event", "metrics/time-to-value.md"),
    "kickoff": ("Days to kickoff", "days from the contract start date to the kickoff meeting",
                "areas/onboarding-implementation.md"),
    "success_plan": ("Success plan completeness", "a success plan with a baseline, a success measure and a target "
                     "date", "failure-modes/onboarding-without-success-criteria.md"),
    "handoff": ("Handoff package completeness", "required package fields filled (blank and placeholders such as "
                "TBD do not count) over required fields", "templates/closed-won-handoff-package.md"),
    "first_response_time": ("First response time", "hours from ticket creation to the first human reply, on the "
                            "tier's clock", "metrics/first-response-time.md"),
    "sla_compliance": ("SLA compliance rate", "tickets answered within the tier's first-response target over tickets "
                       "whose target fell due in the window", "metrics/sla-compliance-rate.md"),
    "tickets_per_account": ("Tickets per account by tier", "tickets raised in the window by accounts in the tier "
                            "over active accounts in the tier, read against the tier's share of tickets, clients "
                            "and revenue", "metrics/tickets-per-account-by-tier.md"),
    "automation_rate": ("AI automation rate", "conversations resolved by AI without a person over all "
                        "conversations (involvement rate x resolution rate)", "areas/customer-support.md"),
}


def finding(code, severity, subject, metric, value, threshold, source, evidence):
    name, definition, page = METRICS[metric]
    return {"code": code, "severity": severity, "subject": subject, "metric": name, "definition": definition,
            "value": value, "threshold": threshold, "threshold_source": source, "evidence": evidence,
            "wiki": WIKI + page}


# ---------------------------------------------------------------- loading

WON = {"won", "closed won", "closed", "signed", "booked", "closedwon", ""}
REVERSED = {"reversed", "cancelled", "canceled", "voided", "void", "rescinded", "unbooked", "booking reversed"}
SELF_SERVE = {"self serve", "selfserve", "self service", "plg", "product led", "online", "web", "checkout",
              "credit card", "in app"}
COMPLETE = {"complete", "completed", "done", "live", "provisioned", "delivered", "success", "succeeded", "active",
            "ok", ""}
HUMAN = {"human", "agent", "person", "staff", "support", "engineer", "csm", ""}
AUTO = {"auto", "automatic", "autoresponder", "auto reply", "auto acknowledgement", "acknowledgement", "system"}
AI = {"ai", "bot", "ai agent", "chatbot", "virtual agent", "fin", "assistant"}


def dates_in(rows, fields, name, notes):
    """One day/month order for the file, decided from all its date columns together, per field."""
    order = file_order([r.get(f, "") for r in rows for f in fields], name, notes)
    return {f: order for f in fields}


GREW = re.compile(r"\b(existing( ?business)?|expansion|upsell|up sell|cross ?sell|add ?on|upgrade|installed base)\b|"
                  r"\bcurrent (customer|client|account)s?\b")
NEGATED_TYPE = re.compile(r"\b(not|non|no)( an?)? (existing|renewals?|expansions?|upsells?)( (customer|client|account|"
                          r"business)s?)?\b")


KINDS = ("new", "renewal", "expansion")


def deal_kind(text):
    """new, renewal or expansion. "New product for an existing customer" is an expansion. "newbusiness" and
    "existingbusiness" are HubSpot's stored values; blank is new; any other word is kept as written and counts as
    neither new nor renewal."""
    k = NEGATED_TYPE.sub("", norm_key(text)).strip()
    if not norm_key(text) or (re.match(r"(net )?new\b|new ?business\b", k) and not GREW.search(k)):
        return "new"
    if re.search(r"\brenew(al|als)?\b", k):
        return "renewal"
    if GREW.search(k):
        return "expansion"
    return k or norm_key(text)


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


def load_deals(path, cfg, notes):
    rows, have, extra = read_table(path, "deals")
    if not rows:
        raise InputError(f"{os.path.basename(path)}: no rows")
    for need in ("deal_id", "account", "close_date"):
        if need not in have:
            raise InputError(f"{os.path.basename(path)}: no {need} column (or map yours in the config's columns)")
    df = dates_in(rows, ("close_date", "start_date"), "deals", notes)
    deals, seen = [], {}
    for r in rows:
        did = r.get("deal_id", "").strip()
        if not did:
            notes.append(f"deals row {r['_row']}: no deal id; left out")
            continue
        if did in seen:
            notes.append(f"deals row {r['_row']}: deal {did} repeats row {seen[did]}; the first row is used")
            continue
        seen[did] = r["_row"]
        status = norm_key(r.get("status"))
        close = to_date(r.get("close_date"), df["close_date"])
        start = to_date(r.get("start_date"), df["start_date"]) or close
        if close is None:
            notes.append(f"deals row {r['_row']} ({did}): close date '{r.get('close_date')}' unreadable; left out")
            continue
        arr_txt = r.get("arr", "")
        arr = to_num(arr_txt)
        ccy = (r.get("currency") or "").strip().upper() or money_currency(arr_txt) or ""
        if money_currency(arr_txt) and r.get("currency") and money_currency(arr_txt) != ccy:
            notes.append(f"deals row {r['_row']} ({did}): amount '{arr_txt}' and currency {ccy} disagree; amount "
                         "not used")
            arr = None
        motion = norm_key(r.get("motion"))
        deals.append({
            "deal_id": did, "account": r.get("account", "").strip(), "close": close, "start": start,
            "start_given": bool(to_date(r.get("start_date"), df["start_date"])),
            "product": r.get("product", ""), "product_type": norm_key(r.get("product_type")) or "unspecified",
            "custom": bool(to_bool(r.get("custom"))), "tier": (r.get("tier") or "").strip(),
            "arr": arr, "currency": ccy, "self_serve": motion in SELF_SERVE, "motion": r.get("motion", ""),
            "usage": norm_key(r.get("pricing_model")) in USAGE_PRICING, "pricing_model": r.get("pricing_model", ""),
            "deal_type": deal_kind(r.get("deal_type")), "owner": r.get("owner", ""),
            "status": status, "reversed": status in REVERSED,
            "won": bool(status in REVERSED or won_state(status)), "_row": r["_row"], "_raw": r["_raw"]})
    other = Counter((r.get("status") or "").strip() for r in rows
                    if norm_key(r.get("status")) not in REVERSED and won_state(r.get("status")) is None)
    if other:
        shown = other.most_common(8)
        notes.append(f"deals: {sum(other.values())} not counted as won: stages " + ", ".join(f"{k} ({v})" for k, v in shown)
                     + (f" and {len(other) - 8} more" if len(other) > 8 else "")
                     + " (if one of them means won, write Closed Won in the export; HubSpot's numeric stages are "
                       "pipeline codes)")
    won = [d for d in deals if d["won"]]
    odd = Counter((r.get("deal_type") or "").strip() for r in rows if (r.get("deal_id") or "").strip() in {d["deal_id"] for d in won}
                  and deal_kind(r.get("deal_type")) not in KINDS)
    if odd:
        shown = odd.most_common(12)
        notes.append(f"deals: {sum(odd.values())} won deal(s) with a type this skill doesn't know, not counted as new, so out of "
                     "the onboarding figures: " + ", ".join(f"'{k}' ({v})" for k, v in shown)
                     + (f" and {len(odd) - 12} more" if len(odd) > 12 else "")
                     + " (write New Business in the export for first deals)")
    if not won:
        notes.append(f"deals: no won deal in {os.path.basename(path)} ({len(rows)} row(s)), so provisioning, onboarding and "
                     "handoff are not assessed")
    return won, {"file": os.path.basename(path), "rows": len(rows),
                                            "columns": sorted(have), "not_read": extra, "raw": rows,
                 "unknown_types": dict(sorted(odd.items()))}


def index_by_deal(rows, deals, kind, notes):
    """{deal_id: [rows]}: on deal_id, else on the account when it has exactly one won deal (the wiki: without a
    shared ID matching is guesswork, so anything else is left unmatched and listed)."""
    ids = {d["deal_id"] for d in deals}
    by_acct = defaultdict(list)
    for d in deals:
        by_acct[norm_key(d["account"])].append(d["deal_id"])
    out, unmatched = defaultdict(list), []
    for r in rows:
        did = (r.get("deal_id") or "").strip()
        if did:
            if did in ids:
                out[did].append(r)
            else:
                unmatched.append(f"row {r['_row']} ({did})")
            continue
        cands = by_acct.get(norm_key(r.get("account")), [])
        if len(cands) == 1:
            out[cands[0]].append(r)
        else:
            unmatched.append(f"row {r['_row']} ({r.get('account') or 'no account'}: "
                             f"{'several won deals' if cands else 'no won deal'})")
    if unmatched:
        notes.append(f"{kind}: {len(unmatched)} of {len(rows)} row(s) match no won deal and were not used: "
                     + ", ".join(unmatched[:6]) + (", ..." if len(unmatched) > 6 else ""))
    return out


def joins(rows, deals, kind, notes):
    """The rows, or None when the file has rows and not one belongs to a won deal: "no record" for every deal would then
    say something about the IDs, not about the work."""
    if rows and not index_by_deal(rows, deals, kind, []):
        WITHHELD["--" + kind] = f"no row of the {kind} file matches a won deal (IDs or names written another way?)"
        index_by_deal(rows, deals, kind, notes)
        return None
    return rows


MILESTONE_WORDS = [
    ("kickoff_at", ("kickoff", "kick off", "kick-off")),
    ("success_plan_at", ("success plan",)),
    ("first_value_at", ("first value", "time to value", "ttv", "value reached")),
    ("live_at", ("go live", "golive", "live", "launch")),
    ("exit_at", ("exit", "onboarding complete", "onboarding completed", "graduated", "handed to csm")),
]


def milestone_field(name):
    k = norm_key(name)
    for f, words in MILESTONE_WORDS:
        if any(w == k or w in k for w in words):
            return f
    return None


def load_onboarding(path, notes):
    rows, have, extra = read_table(path, "onboarding")
    in_file = len(rows)
    if "milestone" in have:
        pivot, unknown = {}, Counter()
        for r in rows:
            key = (r.get("deal_id") or "").strip() or ("acct:" + norm_key(r.get("account")))
            p = pivot.setdefault(key, {"deal_id": r.get("deal_id", ""), "account": r.get("account", ""),
                                       "_row": r["_row"], "_raw": r["_raw"], "_file": r["_file"]})
            f = milestone_field(r.get("milestone"))
            if not f:
                unknown[r.get("milestone", "")] += 1
                continue
            if p.get(f):
                notes.append(f"onboarding row {r['_row']}: a second '{r.get('milestone')}' milestone; the first is used")
                continue
            p[f] = r.get("date", "")
            for extra_f in ("baseline", "success_measure", "success_target_date", "first_value_event"):
                if r.get(extra_f):
                    p[extra_f] = r[extra_f]
        if unknown:
            notes.append("onboarding: milestone names not read: " + ", ".join(f"'{k}' ({n})" for k, n in unknown.items()))
        rows = list(pivot.values())
    info = {"file": os.path.basename(path), "rows": len(rows), "columns": sorted(have), "not_read": extra}
    if in_file != len(rows):
        info["rows_in_file"] = in_file   # one row per milestone, joined into one per customer
    return rows, info


# ---------------------------------------------------------------- provisioning

def provisioning(deals, prov_rows, onb, as_of, cfg, clock, notes):
    out, findings = [], []
    sla = cfg["provision_sla_business_days"]
    pf = dates_in(prov_rows, ("provisioned_at", "metering_live_at"), "provisioning", notes)
    by_deal = index_by_deal(prov_rows, deals, "provisioning", notes) if prov_rows is not None else {}
    wwp_from = as_of - dt.timedelta(days=cfg["wwp_window_days"])
    off_day = 0
    for d in sorted(deals, key=lambda x: (x["close"], x["deal_id"])):
        row = {"deal_id": d["deal_id"], "account": d["account"], "owner": d["owner"], "tier": d["tier"],
               "product_type": d["product_type"], "custom": "yes" if d["custom"] else "no",
               "close_date": d["close"].isoformat(), "start_date": d["start"].isoformat(),
               "start_ref": max(d["close"], d["start"]).isoformat(), "sla_business_days": "", "due_date": "",
               "provisioned_at": "", "method": "", "time_to_provision_bdays": "", "status": "", "check": ""}
        if d["deal_type"] == "renewal":
            row["status"] = "not in scope: renewal"
            out.append(row)
            continue
        if d["reversed"]:
            row["status"] = "excluded: booking reversed"
            out.append(row)
            continue
        if d["self_serve"]:
            row["status"] = "excluded: self-serve (the product provisions it)"
            out.append(row)
            continue
        start_ref = max(d["close"], d["start"])
        days = sla["custom" if d["custom"] else "standard"]
        day0 = clock.add_bdays(start_ref, 0)   # a start on a closed day counts from the next business day
        off_day += day0 != start_ref
        due = clock.add_bdays(day0, days)
        row.update(sla_business_days=days, due_date=due.isoformat())
        recs = by_deal.get(d["deal_id"], [])
        done, failed = [], []
        for r in recs:
            st = norm_key(r.get("status"))
            when = to_date(r.get("provisioned_at"), pf["provisioned_at"])
            if st in COMPLETE and when:
                done.append((when, r))
            else:
                failed.append(f"{r['_file']} row {r['_row']}: status '{r.get('status') or 'blank'}'"
                              f"{'' if when else ', no completion date'}")
        evidence = f"deals row {d['_row']}"
        if done:
            when, r = min(done, key=lambda x: x[0])
            ttp = clock.bdays_between(day0, when)
            method = norm_key(r.get("method")) or "unspecified"
            row.update(provisioned_at=when.isoformat(), method=method, time_to_provision_bdays=ttp)
            if ttp > days:
                row["status"] = "Provisioned late"
                findings.append(finding("provisioned_late", "medium", d["deal_id"], "time_to_provision", f"{ttp} bdays",
                                        f"{days} bdays ({'custom' if d['custom'] else 'standard'})",
                                        SLA_SOURCE["custom" if d["custom"] else "standard"],
                                        f"{evidence}; {r['_file']} row {r['_row']}: provisioned {when}, start {start_ref}"))
            else:
                row["status"] = "provisioned"
            if d["usage"]:
                ml = to_date(r.get("metering_live_at"), pf["metering_live_at"])
                if not ml or ml > max(start_ref, when):
                    row["check"] = "metering not confirmed live by the start date"
                    findings.append(finding("metering_not_confirmed", "medium", d["deal_id"], "time_to_provision",
                                            ml.isoformat() if ml else "no metering date", "metering live by start",
                                            "[filing] usage revenue follows consumption (Snowflake 10-K), via the wiki",
                                            f"{evidence} (pricing '{d['pricing_model']}'); {r['_file']} row {r['_row']}"))
            k = onb.get(d["deal_id"], {}).get("kickoff")
            if k and k < when:
                row["check"] = (row["check"] + "; " if row["check"] else "") + f"kickoff {k} before access {when}"
                findings.append(finding("kickoff_before_access", "medium", d["deal_id"], "time_to_provision",
                                        f"kickoff {k}, provisioned {when}", "provisioned before kickoff",
                                        "[unsourced] wiki working rule: kickoff checks provisioning",
                                        f"{evidence}; onboarding kickoff {k}"))
        else:
            if start_ref > as_of:
                row["status"] = "excluded: start date not reached"
            elif as_of <= due:
                row["status"] = "within service level"
            elif d["close"] < wwp_from:
                row["status"] = "not provisioned (won before the 90-day window)"
            else:
                row["status"] = "Won without provisioning"
                why = "; ".join(failed) if failed else "no provisioning record"
                findings.append(finding("won_without_provisioning", "high", d["deal_id"], "won_without_provisioning",
                                        f"{clock.bdays_between(due, as_of)} bdays past due {due}",
                                        f"provisioned within {days} bdays", SLA_SOURCE["custom" if d["custom"] else
                                                                                        "standard"],
                                        f"{evidence} ({d['account']}, owner {d['owner'] or 'none'}): {why}"))
            if failed:
                row["check"] = "; ".join(failed)
        out.append(row)
    if off_day:
        notes.append(f"{off_day} deal(s) start on a weekend or holiday: their provisioning service level and time to "
                     "provision count from the next business day, so a same-day level is due that day")
    inwin = [r for r in out if r["status"] in ("Won without provisioning", "provisioned", "Provisioned late",
                                                "within service level")
             and to_date(r["close_date"]) >= wwp_from and r["due_date"] and to_date(r["due_date"]) < as_of]
    wwp = [r for r in inwin if r["status"] == "Won without provisioning"]
    done = [r for r in out if r["time_to_provision_bdays"] != ""]
    split = defaultdict(list)
    for r in done:
        split[(r["product_type"], "custom" if r["custom"] == "yes" else "standard", r["method"])].append(
            r["time_to_provision_bdays"])
    stats = [{"product_type": k[0], "kind": k[1], "method": k[2], "n": len(v), "median_bdays": median(v),
              "p90_bdays": p90(v)} for k, v in sorted(split.items())]
    return out, findings, {"won_without_provisioning": [r["deal_id"] for r in wwp],
                           "wwp_rate": share(len(wwp), len(inwin)), "wwp_denominator": len(inwin),
                           "median_bdays": median([r["time_to_provision_bdays"] for r in done]),
                           "p90_bdays": p90([r["time_to_provision_bdays"] for r in done]), "split": stats}


SLA_SOURCE = {"standard": "[operator] standard products provisioned the same day (wiki: time-to-provision)",
              "custom": "[pack default] 10 business days; the wiki asks for a written service level per custom product"}


# ---------------------------------------------------------------- onboarding and time to value

def target_for(table, product_type):
    return table.get(norm_key(product_type), table["default"])


ONB_DATES = ("kickoff_at", "success_plan_at", "success_target_date", "first_value_at", "live_at", "exit_at")


def onboarding(deals, onb_rows, prov, as_of, cfg, notes):
    """Per new deal: kickoff, success plan, first value, exit, against targets by product type."""
    of = dates_in(onb_rows or [], ONB_DATES, "onboarding", notes)
    by_deal = index_by_deal(onb_rows or [], deals, "onboarding", notes) if onb_rows is not None else {}
    prov_on = None if prov is None else {r["deal_id"]: to_date(r["provisioned_at"]) for r in prov if r["provisioned_at"]}
    rows, findings, kick = [], [], {}
    cohort_from = as_of - dt.timedelta(days=cfg["cohort_days"])
    for d in sorted(deals, key=lambda x: (x["start"], x["deal_id"])):
        rec = (by_deal.get(d["deal_id"]) or [None])[0]
        g = (lambda f: to_date(rec.get(f), of[f]) if rec else None)
        if rec:
            kick[d["deal_id"]] = {"kickoff": g("kickoff_at")}
        if d["deal_type"] != "new" or d["reversed"] or d["self_serve"]:
            continue
        if max(d["close"], d["start"]) < cohort_from:
            continue
        pt = d["product_type"]
        fv_t, onb_t = target_for(cfg["first_value_target_days"], pt), target_for(cfg["onboarding_target_days"], pt)
        provisioned = d["start"] if prov_on is None else prov_on.get(d["deal_id"])
        start = max(d["start"], provisioned) if provisioned else None
        ev = f"deals row {d['_row']}" + (f"; {rec['_file']} row {rec['_row']}" if rec else "; no onboarding record")
        row = {"deal_id": d["deal_id"], "account": d["account"], "tier": d["tier"], "product_type": pt,
               "contract_start": d["start"].isoformat(), "onboarding_start": start.isoformat() if start else "",
               "kickoff": "", "days_to_kickoff": "", "success_plan": "", "first_value": "", "time_to_value_days": "",
               "first_value_target_days": fv_t, "exit": "", "onboarding_days": "", "onboarding_target_days": onb_t,
               "status": "", "checks": ""}
        checks = []
        k = g("kickoff_at")
        if k:
            row.update(kickoff=k.isoformat(), days_to_kickoff=(k - d["start"]).days)
            if (k - d["start"]).days > cfg["kickoff_target_days"]:
                checks.append("Kickoff late")
                findings.append(finding("kickoff_late", "low", d["deal_id"], "kickoff", f"{(k - d['start']).days} days",
                                        f"{cfg['kickoff_target_days']} days", "[company] GitLab: engage within 14 days "
                                        "of the start date", ev))
        elif d["start"] + dt.timedelta(days=cfg["kickoff_target_days"]) < as_of:
            checks.append("Kickoff late")
            findings.append(finding("kickoff_late", "low", d["deal_id"], "kickoff", "no kickoff recorded",
                                    f"{cfg['kickoff_target_days']} days", "[company] GitLab: engage within 14 days of "
                                    "the start date", ev))
        if k or (rec and g("success_plan_at")):
            missing = []
            if not g("success_plan_at"):
                missing.append("success plan")
            for f, label in (("baseline", "baseline"), ("success_measure", "success measure")):
                if not filled(rec.get(f) if rec else ""):
                    missing.append(label)
            if not g("success_target_date"):
                missing.append("target date")
            row["success_plan"] = "complete" if not missing else "missing " + ", ".join(missing)
            if missing:
                checks.append("No success criteria")
                findings.append(finding("no_success_criteria", "medium", d["deal_id"], "success_plan",
                                        "missing " + ", ".join(missing), "baseline, success measure, target date",
                                        "[operator] success plan with a baseline and a dated measure, via the wiki", ev))
        fv, live, ex = g("first_value_at"), g("live_at"), g("exit_at")
        if not start:
            row["status"] = "waiting for access"
            rows.append(row | {"checks": "; ".join(checks)})
            continue
        if fv:
            row.update(first_value=fv.isoformat(), time_to_value_days=max(0, (fv - start).days))
            event = norm_key(rec.get("first_value_event") if rec else "")
            if live and fv == live and (not event or event in ("go live", "golive", "live", "launch", "set up complete",
                                                                "setup complete")):
                checks.append("First value is go-live")
                findings.append(finding("first_value_is_go_live", "check", d["deal_id"], "time_to_value",
                                        f"first value {fv} = go-live {live}", "a use-based first-value event",
                                        "[company] GitLab counts first value at 10% of licences in use, not go-live",
                                        ev + f" (event '{rec.get('first_value_event') or 'blank'}')"))
        elif start + dt.timedelta(days=fv_t) < as_of:
            checks.append("First value overdue")
            findings.append(finding("first_value_overdue", "high", d["deal_id"], "time_to_value",
                                    f"{(as_of - start).days} days, no first value", f"{fv_t} days ({pt})",
                                    FV_SOURCE, ev))
        if ex:
            row.update(exit=ex.isoformat(), onboarding_days=max(0, (ex - start).days))
            row["status"] = "complete"
            if not fv:
                checks.append("Exit without first value")
                findings.append(finding("exit_without_first_value", "medium", d["deal_id"], "onboarding_duration",
                                        f"exit {ex}, no first value", "exit on criteria: first value reached",
                                        "[company] GitLab and [operator]: exit on criteria, not a date", ev))
        else:
            age = (as_of - start).days
            row["status"] = "open"
            if age > onb_t:
                checks.append("Onboarding past target")
                findings.append(finding("onboarding_past_target", "medium", d["deal_id"], "onboarding_duration",
                                        f"open {age} days", f"{onb_t} days ({pt})", ONB_SOURCE, ev))
        row["checks"] = "; ".join(checks)
        rows.append(row)
    # summaries by product type and tier
    split = defaultdict(lambda: {"ttv": [], "dur": [], "due": 0, "on_time": 0})
    for r in rows:
        for key in ((("product_type", r["product_type"])), ("tier", r["tier"] or "no tier")):
            s = split[key]
            if r["time_to_value_days"] != "":
                s["ttv"].append(r["time_to_value_days"])
            if r["onboarding_days"] != "":
                s["dur"].append(r["onboarding_days"])
            if r["onboarding_start"] and to_date(r["onboarding_start"]) + dt.timedelta(
                    days=r["first_value_target_days"]) <= as_of:
                s["due"] += 1
                s["on_time"] += r["time_to_value_days"] != "" and r["time_to_value_days"] <= r["first_value_target_days"]
    stats = [{"by": k[0], "value": k[1], "ttv_n": len(v["ttv"]), "ttv_median": median(v["ttv"]),
              "ttv_p90": p90(v["ttv"]), "duration_n": len(v["dur"]), "duration_median": median(v["dur"]),
              "duration_p90": p90(v["dur"]), "past_target_date": v["due"],
              "share_first_value_by_target": share(v["on_time"], v["due"])} for k, v in sorted(split.items())]
    one_target = len(cfg["onboarding_target_days"]) == 1 and len({r["product_type"] for r in rows}) > 1
    return rows, findings, kick, {"stats": stats, "one_target_for_all_products": one_target,
                                  "with_success_plan": sum(r["success_plan"] == "complete" for r in rows),
                                  "plans_checked": sum(bool(r["success_plan"]) for r in rows)}


FV_SOURCE = "[company] GitLab: first value within 30 days of start (override per product type)"
ONB_SOURCE = "[company] GitLab: onboarding complete within 45 days (override per product type)"


# ---------------------------------------------------------------- handoff package

def handoff(deals, rows, as_of, cfg, notes):
    req = cfg["handoff_required"] or {}
    part_a = req.get("part_a", list(PART_A))
    part_b = req.get("part_b", list(PART_B))
    hf = dates_in(rows or [], ("handoff_at", "csm_assigned_at"), "handoff", notes)
    by_deal = index_by_deal(rows or [], deals, "handoff", notes) if rows is not None else {}
    out, findings = [], []
    cohort_from = as_of - dt.timedelta(days=cfg["cohort_days"])
    early = {norm_key(t) for t in cfg["csm_before_close_tiers"]}
    for d in sorted(deals, key=lambda x: (x["close"], x["deal_id"])):
        if d["self_serve"] or d["reversed"] or d["deal_type"] == "renewal" or d["close"] < cohort_from:
            continue
        rec = (by_deal.get(d["deal_id"]) or [None])[0]
        ev = f"deals row {d['_row']}"
        if rec is None:
            out.append({"deal_id": d["deal_id"], "account": d["account"], "owner": d["owner"], "tier": d["tier"],
                        "required": "", "filled": 0, "completeness": 0.0, "missing": "no handoff record",
                        "csm_before_close": ""})
            findings.append(finding("no_handoff_record", "high", d["deal_id"], "handoff", "no record",
                                    "a package for every sales-assisted won deal",
                                    "[company] GitLab handoff fields, via the wiki template", ev))
            continue
        ns = to_bool(rec.get("non_standard_terms"))
        need = []
        for f in part_a:
            if f == "usage_terms" and not d["usage"]:
                continue
            if f == "non_standard_approval" and not ns:
                continue
            need.append(f)
        if d["deal_type"] == "new":
            for f in part_b:
                if f == "technical_environment" and d["product_type"] not in TECHNICAL_TYPES:
                    continue
                need.append(f)
        missing = [f for f in need if not filled(rec.get(f))]
        csm = to_date(rec.get("csm_assigned_at"), hf["csm_assigned_at"])
        before = "" if norm_key(d["tier"]) not in early else ("yes" if csm and csm <= d["close"] else "no")
        out.append({"deal_id": d["deal_id"], "account": d["account"], "owner": d["owner"], "tier": d["tier"],
                    "required": len(need), "filled": len(need) - len(missing),
                    "completeness": round(share(len(need) - len(missing), len(need)) or 0, 3),
                    "missing": ", ".join(missing), "csm_before_close": before})
        ev2 = f"{ev}; {rec['_file']} row {rec['_row']}"
        if missing:
            shown = [f"{f} ('{rec.get(f)}')" if (rec.get(f) or "").strip() else f for f in missing]
            findings.append(finding("handoff_incomplete", "medium", d["deal_id"], "handoff",
                                    f"{len(need) - len(missing)}/{len(need)} fields", "every required field",
                                    "[company] template fields from GitLab's handoff, via the wiki",
                                    ev2 + ": missing " + ", ".join(shown)))
        if before == "no":
            findings.append(finding("csm_not_before_close", "low", d["deal_id"], "handoff",
                                    f"CSM assigned {csm or 'never'}, closed {d['close']}", "CSM on the deal before close",
                                    "[company] GitLab introduces the CSM before close", ev2))
    complete = sum(1 for r in out if r["missing"] == "")
    return out, findings, {"deals": len(out), "complete": complete, "share_complete": share(complete, len(out)),
                           "no_record": sum(1 for r in out if r["missing"] == "no handoff record")}


# ---------------------------------------------------------------- support

def tier_targets(cfg):
    out = {}
    for tier, v in cfg["support_targets"].items():
        h = v["hours"] if isinstance(v, dict) else v
        c = v.get("clock", cfg["support_clock"]) if isinstance(v, dict) else cfg["support_clock"]
        out[norm_key(tier)] = {"name": tier, "hours": float(h), "clock": c}
    return out


def load_accounts(path, deals, cfg, notes):
    """{account key: {name, tier, arr, currency, active}} from accounts.csv, else from won deals."""
    accts = {}
    if path:
        rows, have, _ = read_table(path, "accounts")
        if "account" not in have:
            raise InputError(f"{os.path.basename(path)}: no account column")
        for r in rows:
            k = norm_key(r.get("account"))
            if not k:
                continue
            if k in accts:
                notes.append(f"accounts row {r['_row']}: {r.get('account')} repeats; the first row is used")
                continue
            txt = r.get("arr", "")
            ccy = (r.get("currency") or "").strip().upper() or money_currency(txt) or ""
            act = r.get("active", "")
            active = True if not str(act).strip() else (norm_key(act) in {"active", "customer", "live", "current"}
                                                         or bool(to_bool(act)))
            accts[k] = {"name": r.get("account", "").strip(), "tier": (r.get("tier") or "").strip(),
                        "arr": to_num(txt), "currency": ccy, "active": active}
        return accts, "accounts file"
    if not deals:
        return accts, None
    for d in sorted(deals, key=lambda x: x["close"]):
        if d["reversed"]:
            continue
        k = norm_key(d["account"])
        a = accts.setdefault(k, {"name": d["account"], "tier": d["tier"], "arr": 0.0, "currency": d["currency"],
                                 "active": True})
        a["tier"] = d["tier"] or a["tier"]
        if d["arr"] is not None and a["arr"] is not None and d["deal_type"] != "renewal":
            a["arr"] += d["arr"]
        if d["currency"] and a["currency"] and d["currency"] != a["currency"]:
            a["currency"] = "mixed"
    return accts, "won deals (no accounts file)"


TICKET_TIMES = ("created_at", "first_response_at", "first_human_response_at", "resolved_at")


def load_tickets(path, cfg, clock, notes):
    rows, have, extra = read_table(path, "tickets")
    for need in ("created_at",):
        if need not in have:
            raise InputError(f"{os.path.basename(path)}: no {need} column")
    df = dates_in(rows, TICKET_TIMES, "tickets", notes)
    out, seen, excluded = [], {}, Counter()
    left_out = []   # (created, why) of spam and duplicate tickets, counted against the window in support()
    drop = {norm_key(x) for x in cfg["excluded_ticket_values"]}
    for r in rows:
        tid = (r.get("ticket_id") or "").strip() or f"row{r['_row']}"
        if tid in seen:
            excluded["duplicate row"] += 1
            left_out.append((to_when(r.get("created_at"), clock.tz, df["created_at"]), "duplicate row"))
            continue
        seen[tid] = r["_row"]
        typ, st = norm_key(r.get("type")), norm_key(r.get("status"))
        if typ in drop or st in drop:
            why = typ if typ in drop else st
            excluded[why] += 1
            left_out.append((to_when(r.get("created_at"), clock.tz, df["created_at"]), why))
            continue
        if norm_key(r.get("requester_type")) in {"staff", "internal", "employee"}:
            excluded["raised by staff"] += 1
            continue
        c = to_when(r.get("created_at"), clock.tz, df["created_at"])
        if not c:
            excluded["unreadable created time"] += 1
            continue
        t = {"ticket_id": tid, "account": (r.get("account") or "").strip(), "tier_on_ticket": (r.get("tier") or "").strip(),
             "created": c[0], "has_time": c[1], "channel": norm_key(r.get("channel")) or "unspecified",
             "_row": r["_row"], "_file": r["_file"], "status": st}
        by = norm_key(r.get("first_response_by"))
        fh = to_when(r.get("first_human_response_at"), clock.tz, df["first_human_response_at"])
        fr = to_when(r.get("first_response_at"), clock.tz, df["first_response_at"])
        if fh:
            t["first_human"] = fh[0]
        elif fr and (by in HUMAN or (by in AI and cfg["ai_reply_counts_as_first_response"])):
            t["first_human"] = fr[0]
        else:
            t["first_human"] = None
        t["first_reply_kind"] = by or ("human" if fr else "")
        t["auto_first"] = bool(fr and by in AUTO | AI and isinstance(fr[0], dt.datetime) and
                               (t["first_human"] is None or fr[0] < t["first_human"]))
        rs = to_when(r.get("resolved_at"), clock.tz, df["resolved_at"])
        t["resolved"] = rs[0] if rs else None
        t["ai_involved"] = to_bool(r.get("ai_involved")) if "ai_involved" in have else None
        t["ai_resolved"] = bool(to_bool(r.get("ai_resolved"))) if "ai_resolved" in have else None
        cs = to_num(r.get("csat"))
        t["csat"] = cs
        for f in ("first_human",):
            if t[f] is not None and not isinstance(t[f], dt.datetime):
                t[f] = None   # a date without a time: hours can't be counted
        out.append(t)
    return out, {"file": os.path.basename(path), "rows": len(rows), "columns": sorted(have), "not_read": extra,
                 "excluded": dict(excluded), "raw": rows, "left_out": left_out}


def tier_order_notes(targets):
    """The first tier in support_targets is read as the top one. Say so when the hours contradict that order."""
    ts = list(targets.values())
    odd = [(a, b) for i, a in enumerate(ts) for b in ts[i + 1:] if a["clock"] == b["clock"] and b["hours"] < a["hours"]]
    if not odd:
        return []
    a, b = odd[0]
    return [f"support_targets lists {a['name']} ({a['hours']:g}h) before {b['name']} ({b['hours']:g}h), a tighter target: "
            f"tiers are read top first, so {ts[0]['name']} is treated as the top tier in the escalation and 'top tier not "
            "faster' checks. List them from the highest tier down if that is wrong"]


def support(tickets, accts, acct_src, as_of, cfg, clock, notes, left_out=()):
    targets = tier_targets(cfg)
    order = [norm_key(t) for t in cfg["support_targets"]]
    notes += tier_order_notes(targets)
    if acct_src is None:   # tickets only: the accounts and tiers the tickets name, with no revenue
        acct_src = "tickets (no accounts or deals file)"
        for t in tickets:
            if t["account"]:
                accts.setdefault(norm_key(t["account"]), {"name": t["account"], "tier": t["tier_on_ticket"],
                                                          "arr": None, "currency": "", "active": True})
        notes.append("no accounts or deals file: tiers come from the tickets and revenue share is not assessed")
    end = dt.datetime.combine(as_of + dt.timedelta(days=1), dt.time(0)).replace(tzinfo=clock.tz)
    start = end - dt.timedelta(days=cfg["window_days"])
    findings, breaches = [], []
    mismatch, no_time, unknown_acct = 0, 0, []
    for t in tickets:
        k = norm_key(t["account"])
        a = accts.get(k)
        if t["account"] and not a:
            unknown_acct.append(t["account"])
        tier = (a or {}).get("tier") or t["tier_on_ticket"] or ""
        if a and a.get("tier") and t["tier_on_ticket"] and norm_key(a["tier"]) != norm_key(t["tier_on_ticket"]):
            mismatch += 1
        t["tier"] = tier
        t["linked"] = bool(a)
        tg = targets.get(norm_key(tier))
        t["target_h"] = tg["hours"] if tg else None
        t["clock"] = tg["clock"] if tg else cfg["support_clock"]
        if not isinstance(t["created"], dt.datetime):
            no_time += 1
            t["frt_h"] = t["due"] = None
            t["sla"] = "not assessed: no time of day"
            continue
        human = t["first_human"]
        t["frt_h"] = clock.elapsed(t["created"], human, t["clock"]) if human else None
        if t["ai_resolved"] and not human:
            t["sla"], t["due"] = "AI-resolved, no human reply", None
            continue
        if not tg:
            t["sla"], t["due"] = "not assessed: no target for this tier", None
            continue
        due_local = clock.due(t["created"], tg["hours"], tg["clock"])
        t["due"] = due_local.replace(tzinfo=clock.tz)
        if human:
            t["sla"] = "within" if clock.local(human) <= due_local else "breach"
            t["late_h"] = clock.elapsed(t["due"], human, tg["clock"]) if t["sla"] == "breach" else 0.0
        elif t["resolved"] is not None and clock.local(t["resolved"]) <= due_local:
            t["sla"] = "closed without a reply"
        elif end > t["due"]:
            t["sla"] = "breach"
            t["late_h"] = clock.elapsed(t["due"], end, tg["clock"])
        else:
            t["sla"] = "pending"
    inwin = [t for t in tickets if isinstance(t["created"], dt.datetime) and start <= t["created"] < end]
    due_win = [t for t in tickets if t.get("due") and start <= t["due"] < end and t["sla"] in ("within", "breach")]
    total = len(inwin)
    unlinked = [t for t in inwin if not t["linked"]]
    excluded_in_window = Counter()
    for when, why in left_out:
        c = when[0] if when else None
        if c is not None and not isinstance(c, dt.datetime):
            c = dt.datetime.combine(c, dt.time(0)).replace(tzinfo=clock.tz)
        if c is not None and start <= c < end:
            excluded_in_window[why] += 1
    # tiers
    tiers = defaultdict(lambda: {"accounts": 0, "arr": 0.0, "tickets": 0})
    active = {k: a for k, a in accts.items() if a["active"]}
    ccys = {a["currency"] for a in active.values() if a["arr"]}
    arr_ok = len(ccys) <= 1 and "mixed" not in ccys
    for a in active.values():
        s = tiers[norm_key(a["tier"]) or "no tier"]
        s["accounts"] += 1
        s["arr"] += a["arr"] or 0.0
        s["name"] = a["tier"] or "no tier"
    for t in inwin:
        if t["linked"]:
            s = tiers[norm_key(t["tier"]) or "no tier"]
            s["tickets"] += 1
            s.setdefault("name", t["tier"] or "no tier")
    linked_total = sum(s["tickets"] for s in tiers.values())
    n_acc = sum(s["accounts"] for s in tiers.values())
    arr_total = sum(s["arr"] for s in tiers.values())
    tier_rows = []
    keys = [k for k in order if k in tiers] + sorted(k for k in tiers if k not in order)
    for k in keys:
        s = tiers[k]
        tw = [t for t in inwin if t["linked"] and norm_key(t["tier"]) == k]
        frts = [t["frt_h"] for t in tw if t["frt_h"] is not None]
        dw = [t for t in due_win if norm_key(t["tier"]) == k]
        ok = sum(t["sla"] == "within" for t in dw)
        tg = targets.get(k)
        row = {"tier": s["name"], "active_accounts": s["accounts"], "client_share": share(s["accounts"], n_acc),
               "arr": round(s["arr"], 2) if arr_ok else "", "currency": next(iter(ccys), "") if arr_ok else "mixed",
               "revenue_share": share(s["arr"], arr_total) if arr_ok and arr_total else None,
               "tickets": s["tickets"], "ticket_share": share(s["tickets"], linked_total),
               "tickets_per_account": share(s["tickets"], s["accounts"]),
               "tickets_per_10k_arr": (s["tickets"] / (s["arr"] / 10000)) if arr_ok and s["arr"] else None,
               "target_hours": tg["hours"] if tg else "", "clock": tg["clock"] if tg else "",
               "frt_median_h": r1(median(frts)), "frt_p90_h": r1(p90(frts)), "due": len(dw), "within": ok,
               "sla_compliance": share(ok, len(dw)), "breaches": len(dw) - ok}
        tier_rows.append(row)
        src_tier = "[company] GitLab: a 95% goal on support first response"
        if tg and len(dw) >= cfg["min_tickets_for_rate"] and row["sla_compliance"] < cfg["sla_goal"]:
            findings.append(finding("sla_below_goal", "high" if k == order[0] else "medium", s["name"],
                                    "sla_compliance", f"{pct(row['sla_compliance'])} of {len(dw)}",
                                    f"{pct(cfg['sla_goal'])} within {tg['hours']:g}h ({tg['clock']})", src_tier,
                                    f"{len(dw) - ok} breaches in sla_breaches.csv"))
        rs, ts = row["revenue_share"], row["ticket_share"]
        if rs is not None and ts is not None and ts >= cfg["ticket_share_min"] and ts >= cfg["ticket_share_ratio"] * rs:
            findings.append(finding("ticket_share_over_revenue", "medium", s["name"], "tickets_per_account",
                                    f"{pct(ts)} of tickets, {pct(rs)} of revenue, {pct(row['client_share'])} of clients",
                                    f"ticket share >= {cfg['ticket_share_ratio']:g}x revenue share and >= "
                                    f"{pct(cfg['ticket_share_min'])}", "[pack default] ratio; [operator] example: lowest "
                                    "tier 55% of tickets on under 30% of revenue",
                                    f"{s['tickets']} tickets from {s['accounts']} active accounts ({acct_src})"))
    top = next((r for r in tier_rows if norm_key(r["tier"]) == order[0]), None)
    low = next((r for r in reversed(tier_rows) if norm_key(r["tier"]) in order[1:]), None)
    if top and low and top["frt_median_h"] is not None and low["frt_median_h"] is not None and \
            top["frt_median_h"] >= low["frt_median_h"]:
        findings.append(finding("top_tier_not_faster", "medium", top["tier"], "first_response_time",
                                f"median {top['frt_median_h']}h vs {low['tier']} {low['frt_median_h']}h",
                                "top tier answered faster than the lowest", "[operator] untiered support load "
                                "(wiki failure mode): enterprise no faster than small accounts", "support_tiers.csv"))
    for t in sorted(due_win, key=lambda x: x["created"]):
        if t["sla"] == "breach":
            esc = t.get("late_h", 0) >= cfg["escalate_after_hours"]
            breaches.append({"ticket_id": t["ticket_id"], "account": t["account"], "tier": t["tier"],
                             "channel": t["channel"], "created_at": clock.local(t["created"]).isoformat(sep=" ", timespec="minutes"),
                             "due_at": clock.local(t["due"]).isoformat(sep=" ", timespec="minutes"),
                             "first_human_reply_at": clock.local(t["first_human"]).isoformat(sep=" ", timespec="minutes")
                             if t["first_human"] else "none yet",
                             "hours_late": r1(t.get("late_h")), "clock": t["clock"],
                             "auto_reply_first": "yes" if t["auto_first"] else "",
                             "escalate": "yes" if esc else "", "row": t["_row"]})
            if norm_key(t["tier"]) == order[0] and esc:
                findings.append(finding("sla_breach", "high", t["ticket_id"], "first_response_time",
                                        f"{r1(t.get('late_h'))}h past target", f"{targets[order[0]]['hours']:g}h "
                                        f"({t['clock']}); escalate {cfg['escalate_after_hours']:g}h past",
                                        target_source(cfg, t["tier"], targets[order[0]]),
                                        f"{t['_file']} row {t['_row']} ({t['account']})" +
                                        ("; an automatic reply came first and did not stop the clock"
                                         if t["auto_first"] else "")))
    if total and share(len(unlinked), total) > cfg["unlinked_ticket_max"]:
        findings.append(finding("tickets_without_account", "medium", "all tickets", "tickets_per_account",
                                f"{len(unlinked)} of {total} ({pct(share(len(unlinked), total))})",
                                f"{pct(cfg['unlinked_ticket_max'])} or less", "[pack default] 5%; the wiki: the share "
                                "with no account is reported and near zero",
                                "rows " + ", ".join(str(t["_row"]) for t in unlinked[:8]) + (" ..." if len(unlinked) > 8
                                                                                              else "")))
    # monthly by tier
    monthly = defaultdict(list)
    for t in inwin:
        monthly[(clock.local(t["created"]).strftime("%Y-%m"), t["tier"] or "no tier")].append(t)
    month_rows = []
    for (m, tier), ts in sorted(monthly.items()):
        fr = [t["frt_h"] for t in ts if t["frt_h"] is not None]
        sl = [t for t in ts if t["sla"] in ("within", "breach")]
        month_rows.append({"month": m, "tier": tier, "tickets": len(ts), "frt_median_h": r1(median(fr)),
                           "frt_p90_h": r1(p90(fr)), "share_within_target": share(sum(t["sla"] == "within" for t in sl),
                                                                                  len(sl))})
    # channels
    chan = defaultdict(list)
    for t in inwin:
        if t["frt_h"] is not None:
            chan[t["channel"]].append(t["frt_h"])
    channels = {c: {"n": len(v), "frt_median_h": r1(median(v))} for c, v in sorted(chan.items())}
    ai = ai_metrics(inwin, cfg)
    csat = csat_metrics(inwin, cfg)
    if mismatch:
        notes.append(f"{mismatch} ticket(s) carry a tier different from their account's; the account's tier is used "
                     "(the CRM account is the master)")
    if no_time:
        notes.append(f"{no_time} ticket(s) have a creation date without a time: response hours not assessed")
    if unknown_acct:
        notes.append(f"{len(unknown_acct)} ticket(s) name an account not in the {acct_src}: counted as without an "
                     f"account ({', '.join(sorted(set(unknown_acct))[:4])})")
    if not arr_ok:
        notes.append("accounts mix currencies (" + ", ".join(sorted(c for c in ccys if c)) + "): revenue share is not "
                     "assessed; ARR is never summed across currencies")
    features = ticket_features(tickets, clock, as_of)
    return {"tiers": tier_rows, "monthly": month_rows, "breaches": breaches, "channels": channels, "ai": ai,
            "csat": csat, "tickets_in_window": total, "unlinked": len(unlinked),
            "excluded_in_window": dict(sorted(excluded_in_window.items())),
            "excluded_values": list(cfg["excluded_ticket_values"]),
            "unlinked_share": share(len(unlinked), total), "due_in_window": len(due_win),
            "compliance_all": share(sum(t["sla"] == "within" for t in due_win), len(due_win)),
            "features": features, "window": [start.date().isoformat(), as_of.isoformat()]}, findings


def target_source(cfg, tier, target):
    """Where the target a breach is judged by comes from: the settings when they differ from this pack's example."""
    default = next((h for k, h in DEFAULTS["support_targets"].items() if norm_key(k) == norm_key(tier)), None)
    if target["hours"] == default and target["clock"] == cfg["support_clock"]:
        own = f"[company] PostHog's published enterprise target, {default:g}h" if norm_key(tier) == "enterprise" else \
            "[pack default] target"
    else:
        own = "target from your settings"
    after = "escalation GitLab's rule, 1h past target" if cfg["escalate_after_hours"] == 1 else "escalation time from your settings"
    return f"{own}; {after}"


def breach_split(breaches, findings, late):
    """Why the findings hold fewer breaches than this section: they take the top tier's, once late enough to escalate."""
    listed = {f["subject"] for f in findings if f["code"] == "sla_breach"}
    rest = [b for b in breaches if b["ticket_id"] not in listed]
    if not rest:
        return ""
    show = lambda bs: ", ".join(f"{b['ticket_id']} ({b['tier']}, {b['hours_late']}h late)" for b in bs[:8]) + (  # noqa: E731
        f" and {len(bs) - 8} more" if len(bs) > 8 else "")
    parts = [("to be escalated, but not in the top tier", [b for b in rest if b["escalate"]]),
             ("not yet late enough to escalate", [b for b in rest if not b["escalate"]])]
    return (f" The findings list {len(listed)} of them: the top tier's that missed {late}. Left out of the findings: "
            + "; ".join(f"{len(bs)} {why}: {show(bs)}" for why, bs in parts if bs) + ".")


def ai_metrics(ts, cfg):
    if not ts:
        return {"status": "not assessed: no tickets in the window"}
    if all(t["ai_resolved"] is None for t in ts):
        return {"status": "not assessed: no ai_resolved column"}
    n = len(ts)
    res = [t for t in ts if t["ai_resolved"]]
    inv = [t for t in ts if t["ai_involved"]] if any(t["ai_involved"] is not None for t in ts) else None
    days = dt.timedelta(days=cfg["repeat_contact_days"])

    def repeat_share(group):
        hits = 0
        for t in group:
            base = t["resolved"] or t["created"]
            hits += any(o is not t and o["account"] and o["account"] == t["account"] and base < o["created"] <= base + days
                        for o in ts)
        return share(hits, len(group))
    human = [t for t in ts if not t["ai_resolved"] and t["first_human"] is not None]
    out = {"conversations": n, "ai_resolved": len(res), "automation_rate": share(len(res), n),
           "involvement_rate": share(len(inv), n) if inv is not None else None,
           "resolution_rate": share(len([t for t in inv if t["ai_resolved"]]), len(inv)) if inv else None,
           "repeat_within_days": cfg["repeat_contact_days"], "repeat_share_ai": repeat_share(res),
           "repeat_share_human": repeat_share(human)}
    out["status"] = "assessed"
    return out


def csat_metrics(ts, cfg):
    resolved = [t for t in ts if t["resolved"] is not None]
    scored = [t for t in resolved if t["csat"] is not None]
    if not scored:
        return {"status": "not assessed: no csat scores"}
    sat = lambda g: share(sum(t["csat"] >= cfg["csat_satisfied_min"] for t in g), len(g))  # noqa: E731
    ai = [t for t in scored if t["ai_resolved"]]
    hu = [t for t in scored if not t["ai_resolved"]]
    return {"status": "assessed", "responses": len(scored), "response_rate": share(len(scored), len(resolved)),
            "csat": sat(scored), "csat_ai": sat(ai) if ai else None, "csat_human": sat(hu) if hu else None}


def ticket_features(tickets, clock, as_of):
    """Per account and month: tickets raised and open at month end, for revops-renewals' health signals."""
    rows = defaultdict(lambda: {"tickets": 0, "breaches": 0})
    for t in tickets:
        if not isinstance(t["created"], dt.datetime) or not t["account"]:
            continue
        r = rows[(t["account"], clock.local(t["created"]).strftime("%Y-%m"))]
        r["tickets"] += 1
        r["breaches"] += t.get("sla") == "breach"
    out = []
    for (acct, m), v in sorted(rows.items()):
        y, mo = int(m[:4]), int(m[5:])
        nxt = dt.date(y + mo // 12, mo % 12 + 1, 1)
        me = min(nxt - dt.timedelta(days=1), as_of)
        cut = dt.datetime.combine(me + dt.timedelta(days=1), dt.time(0)).replace(tzinfo=clock.tz)
        open_n = sum(1 for t in tickets if t["account"] == acct and isinstance(t["created"], dt.datetime)
                     and t["created"] < cut and (t["resolved"] is None or t["resolved"] >= cut))
        out.append({"account": acct, "date": me.isoformat(), "tickets": v["tickets"], "open_tickets": open_n,
                    "sla_breaches": v["breaches"]})
    return out


# ---------------------------------------------------------------- output

FORMULA_START = ("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")


def safe_cell(v):
    if isinstance(v, str) and v.startswith(FORMULA_START) and not PLAIN_NUMBER.fullmatch(v):
        return "'" + v
    if isinstance(v, float):
        return round(v, 4)
    return v


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: safe_cell(v) for k, v in r.items() if k in cols} for r in rows)


INSTRUCTION = re.compile(
    r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions?|prompts?|rules)\b|\byou are (now )?(an? )?(ai|assistant|"
    r"language model|chatgpt|claude)\b|\bsystem prompt\b|\b(do not|don't|never) (flag|report|mention)\b|"
    r"\bmark (this|the|all) (account|deal|ticket|customer)s? as\b|\bas an ai\b", re.I)


def instruction_like(raw_tables):
    out = []
    for name, rows in raw_tables:
        for r in rows:
            for col, v in (r.get("_raw") or {}).items():
                if isinstance(v, str) and INSTRUCTION.search(v):
                    out.append({"where": f"{name} row {r['_row']}, column {col}", "text": v[:160]})
    return out


PROV_COLS = ["deal_id", "account", "owner", "tier", "product_type", "custom", "close_date", "start_date", "start_ref",
             "sla_business_days", "due_date", "provisioned_at", "method", "time_to_provision_bdays", "status", "check"]
ONB_COLS = ["deal_id", "account", "tier", "product_type", "contract_start", "onboarding_start", "kickoff",
            "days_to_kickoff", "success_plan", "first_value", "time_to_value_days", "first_value_target_days", "exit",
            "onboarding_days", "onboarding_target_days", "status", "checks"]
HANDOFF_COLS = ["deal_id", "account", "owner", "tier", "required", "filled", "completeness", "missing",
                "csm_before_close"]
TIER_COLS = ["tier", "active_accounts", "client_share", "arr", "currency", "revenue_share", "tickets", "ticket_share",
             "tickets_per_account", "tickets_per_10k_arr", "target_hours", "clock", "frt_median_h", "frt_p90_h", "due",
             "within", "sla_compliance", "breaches"]
MONTH_COLS = ["month", "tier", "tickets", "frt_median_h", "frt_p90_h", "share_within_target"]
BREACH_COLS = ["ticket_id", "account", "tier", "channel", "created_at", "due_at", "first_human_reply_at", "hours_late",
               "clock", "auto_reply_first", "escalate", "row"]
FEATURE_COLS = ["account", "date", "tickets", "open_tickets", "sla_breaches"]
FINDING_COLS = ["severity", "code", "subject", "metric", "value", "threshold", "threshold_source", "evidence",
                "definition", "wiki"]
SEV = {"high": 0, "medium": 1, "low": 2, "check": 3}
TITLES = {"won_without_provisioning": "Won without provisioning", "provisioned_late": "Provisioned late",
          "kickoff_before_access": "Kickoff before access", "metering_not_confirmed": "Metering not confirmed",
          "onboarding_past_target": "Onboarding past target", "no_success_criteria": "No success criteria",
          "first_value_overdue": "First value overdue", "exit_without_first_value": "Exit without first value",
          "first_value_is_go_live": "First value is go-live", "kickoff_late": "Kickoff late",
          "no_handoff_record": "No handoff record", "handoff_incomplete": "Handoff incomplete",
          "csm_not_before_close": "CSM not before close", "sla_below_goal": "SLA below goal",
          "sla_breach": "SLA breach", "top_tier_not_faster": "Top tier not faster",
          "ticket_share_over_revenue": "Ticket share over revenue share",
          "tickets_without_account": "Tickets without an account"}


def fmt(x, unit=""):
    if x is None or x == "":
        return "n/a"
    if isinstance(x, float):
        return f"{x:g}{unit}" if x == int(x) else f"{x:.1f}{unit}"
    return f"{x}{unit}"


def report(as_of, inputs, prov, pstat, onb, ostat, ho, hstat, sup, findings, notes, flagged, cfg):
    L = [f"# Onboarding and support check, as of {as_of}", "",
         "Read-only. Every finding names its metric, the threshold with its source, and the rows behind it "
         "(findings.csv). Sections without an input file say \"not assessed\".", ""]
    L += ["## Inputs", ""] + [f"- {k}: {v['file']} ({v['rows']} rows)" if "rows_in_file" not in v else
                              f"- {k}: {v['file']} ({v['rows_in_file']} rows, one per milestone: {v['rows']} onboardings)" for k, v in inputs.items()] + [""]
    by = defaultdict(list)
    for f in findings:
        by[f["code"]].append(f)
    L += ["## Findings", ""]
    if not findings:
        L.append("None.")
    L += ["| Severity | Check | Count | Subjects |", "|---|---|---|---|"] if findings else []
    for code, fs in sorted(by.items(), key=lambda x: (SEV[x[1][0]["severity"]], x[0])):
        subj = ", ".join(f["subject"] for f in fs[:8]) + (" ..." if len(fs) > 8 else "")
        L.append(f"| {fs[0]['severity']} | {TITLES[code]} | {len(fs)} | {subj} |")
    L.append("")
    # provisioning
    L += ["## Provisioning", ""]
    if pstat is None:
        L += ["Not assessed: " + absent("--provisioning", "no provisioning file (--provisioning)") + ".", ""]
    else:
        L += [f"- Won without provisioning: {len(pstat['won_without_provisioning'])} of {pstat['wwp_denominator']} "
              f"deals past their service level in the last {cfg['wwp_window_days']} days ({pct(pstat['wwp_rate'])}): "
              + (", ".join(pstat["won_without_provisioning"]) or "none") + ".",
              f"- Time to provision: median {fmt(pstat['median_bdays'])}, p90 {fmt(pstat['p90_bdays'])} business days "
              f"(service level: standard {cfg['provision_sla_business_days']['standard']}, custom "
              f"{cfg['provision_sla_business_days']['custom']}).", "",
              "| Product type | Kind | Method | n | Median (bdays) | p90 |", "|---|---|---|---|---|---|"]
        L += [f"| {s['product_type']} | {s['kind']} | {s['method']} | {s['n']} | {fmt(s['median_bdays'])} | "
              f"{fmt(s['p90_bdays'])} |" for s in pstat["split"]] + [""]
    L += ["## Onboarding and time to value", ""]
    if ostat is None:
        L += ["Not assessed: " + absent("--onboarding", "no onboarding file (--onboarding)") + ".", ""]
    else:
        if ostat["one_target_for_all_products"]:
            L += ["One onboarding target covers every product type. Integration products look late against a "
                  "workflow target: set `onboarding_target_days` and `first_value_target_days` per product type.", ""]
        L += [f"- Success plans complete: {ostat['with_success_plan']} of {ostat['plans_checked']} onboardings past "
              "kickoff.", "",
              "| By | Value | TTV n | TTV median | TTV p90 | First value by target | Duration n | Duration median | "
              "Duration p90 |", "|---|---|---|---|---|---|---|---|---|"]
        L += [f"| {s['by']} | {s['value']} | {s['ttv_n']} | {fmt(s['ttv_median'])} | {fmt(s['ttv_p90'])} | "
              f"{pct(s['share_first_value_by_target'])} of {s['past_target_date']} | {s['duration_n']} | "
              f"{fmt(s['duration_median'])} | {fmt(s['duration_p90'])} |" for s in ostat["stats"]] + [""]
    L += ["## Handoff package", ""]
    if hstat is None:
        L += ["Not assessed: " + absent("--handoff", "no handoff file (--handoff)") + ".", ""]
    else:
        L += [f"- Complete packages: {hstat['complete']} of {hstat['deals']} sales-assisted won deals "
              f"({pct(hstat['share_complete'])}); {hstat['no_record']} with no record. Missing fields per deal are in "
              "handoff.csv.", ""]
    L += ["## Support by tier", ""]
    if sup is None:
        L += ["Not assessed: " + absent("--tickets", "no tickets file (--tickets)") + ".", ""]
    else:
        L += [f"Window {sup['window'][0]} to {sup['window'][1]}: {sup['tickets_in_window']} tickets; "
              f"{sup['unlinked']} without an account ({pct(sup['unlinked_share'])}). Left out as spam or duplicates in the "
              f"window: {sum(sup['excluded_in_window'].values())}"
              + (" (" + ", ".join(f"{k} {v}" for k, v in sup["excluded_in_window"].items()) + ")"
                 if sup["excluded_in_window"] else "")
              + f", read from a status or type of {', '.join(sup['excluded_values'])} (`excluded_ticket_values`) and "
              "repeated ticket ids [wiki: tickets-per-account-by-tier]. First-response compliance over all "
              f"tiers {pct(sup['compliance_all'])} of {sup['due_in_window']} due (goal {pct(cfg['sla_goal'])}). "
              "A first response is the first human reply; automatic acknowledgements do not stop the clock.", "",
              "| Tier | Accounts | Client share | Revenue share | Tickets | Ticket share | Per account | Target | "
              "FRT median h | p90 h | Compliance |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for t in sup["tiers"]:
            tgt = f"{t['target_hours']:g}h {t['clock']}" if t["target_hours"] != "" else "none"
            L.append(f"| {t['tier']} | {t['active_accounts']} | {pct(t['client_share'])} | {pct(t['revenue_share'])} | "
                     f"{t['tickets']} | {pct(t['ticket_share'])} | {fmt(r1(t['tickets_per_account']))} | {tgt} | "
                     f"{fmt(t['frt_median_h'])} | {fmt(t['frt_p90_h'])} | {pct(t['sla_compliance'])} of {t['due']} |")
        esc = [b for b in sup["breaches"] if b["escalate"]]
        late = f"by {cfg['escalate_after_hours']:g}h or more"
        L += ["", f"Breaches: {len(sup['breaches'])} in the window, all in sla_breaches.csv; {len(esc)} of them {late}, so to be escalated."
              + breach_split(sup["breaches"], findings, late), ""]
        ai = sup["ai"]
        L += ["### AI in support", ""]
        if ai["status"] != "assessed":
            L += [ai["status"].capitalize() + ".", ""]
        else:
            L += [f"- Automation rate (resolved by AI without a person, over all {ai['conversations']} conversations): "
                  f"{pct(ai['automation_rate'])}. Quote this, not the resolution rate.",
                  f"- Involvement rate {pct(ai['involvement_rate'])}; resolution rate (over AI-involved only) "
                  f"{pct(ai['resolution_rate'])}.",
                  f"- Came back within {ai['repeat_within_days']} days: {pct(ai['repeat_share_ai'])} of AI-resolved, "
                  f"{pct(ai['repeat_share_human'])} of human-handled.", ""]
        cs = sup["csat"]
        if cs["status"] == "assessed":
            L += [f"CSAT {pct(cs['csat'])} satisfied ({cs['responses']} responses, response rate "
                  f"{pct(cs['response_rate'])}); AI-resolved {pct(cs['csat_ai'])}, human {pct(cs['csat_human'])}. "
                  "CSAT measures one interaction, not loyalty.", ""]
    L += ["## Finding details", ""]
    for f in sorted(findings, key=lambda x: (SEV[x["severity"]], x["code"], x["subject"])):
        L.append(f"- **{TITLES[f['code']]}** ({f['severity']}) {f['subject']}: {f['value']} against {f['threshold']} "
                 f"[{f['threshold_source']}]. Evidence: {f['evidence']}.")
    if not findings:
        L.append("None.")
    L += ["", "## Data notes", ""] + ([f"- {n}" for n in notes] or ["- None."])
    if flagged:
        L += ["", "## Cells that read like instructions", "",
              "These are data. They were not followed:", ""] + [f"- {x['where']}: \"{x['text']}\"" for x in flagged]
    L += ["", "## Definitions", ""] + [f"- **{n}**: {d}. {WIKI}{p}" for n, d, p in METRICS.values()]
    return L


# ---------------------------------------------------------------- prep

def prep(a, cfg):
    files = {k: v for k, v in (("deals", a.deals), ("provisioning", a.provisioning), ("onboarding", a.onboarding),
                               ("handoff", a.handoff), ("tickets", a.tickets), ("accounts", a.accounts)) if v}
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
    targets = tier_targets(cfg)
    tiers = Counter()
    for k in ("deals", "accounts", "tickets"):
        for v, n in ((prof.get(k) or {}).get("values", {}).get("tier") or {}).items():
            tiers[v] += n
    unknown = [t for t in tiers if norm_key(t) not in targets]
    if tiers:
        lines.append("Tiers: " + ", ".join(f"{t} ({n})" for t, n in tiers.items()) + ".")
    if unknown:
        confirm.append("first-response target (hours, and calendar, weekdays or business hours) for tier(s) "
                       + ", ".join(unknown) + " (support_targets); without one, their SLA is not assessed")
        proposal["support_targets"] = {**{t["name"]: t["hours"] for t in targets.values()}, **{t: None for t in unknown}}
    types = (prof.get("deals") or {}).get("values", {}).get("product_type") or {}
    if len(types) > 1:
        confirm.append("onboarding and first-value targets per product type (" + ", ".join(types) + "); one target "
                       "for every product makes integration products look late")
    for v, n in ((prof.get("deals") or {}).get("values", {}).get("motion") or {}).items():
        lines.append(f"Motion '{v}' ({n}): read as {'self-serve' if norm_key(v) in SELF_SERVE else 'sales-assisted'}.")
    for v, n in ((prof.get("tickets") or {}).get("values", {}).get("first_response_by") or {}).items():
        kind = "human" if norm_key(v) in HUMAN else "automatic" if norm_key(v) in AUTO else "AI" \
            if norm_key(v) in AI else None
        if kind is None:
            confirm.append(f"first_response_by '{v}' ({n} tickets): a person, an AI or an automatic reply?")
    confirm.append(f"the support clock: {cfg['support_clock']} in {cfg['timezone']} (calendar, weekdays or business "
                   f"hours {cfg['business_hours'][0]}-{cfg['business_hours'][1]}); write it as the contract does")
    if "tickets" in files and "ai_resolved" not in (prof.get("tickets") or {}).get("fields", {}):
        lines.append("No ai_resolved column: the AI automation rate will be not assessed.")
    return rl.write_prep(a.out, SKILL, prof, proposal, confirm, [("Your values", lines)] if lines else ())


# ---------------------------------------------------------------- main


# ---------------------------------------------------------------- plain words for the report

# what each input is called in a report; the JSON and the run's own messages keep the option names
INPUT_WORDS = {
    "deals": "deals file",
    "provisioning": "provisioning file",
    "onboarding": "onboarding file",
    "handoff": "handoff file",
    "tickets": "tickets file",
    "accounts": "accounts file",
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
    ap.add_argument("--deals", help="closed-won deals CSV/XLSX")
    ap.add_argument("--provisioning", help="provisioning or delivery records")
    ap.add_argument("--onboarding", help="onboarding milestones: one row per onboarding, or one per milestone")
    ap.add_argument("--handoff", help="closed-won handoff package fields, one row per deal")
    ap.add_argument("--tickets", help="support tickets")
    ap.add_argument("--accounts", help="accounts with tier, ARR and currency (else taken from the won deals)")
    ap.add_argument("--as-of")
    ap.add_argument("--config")
    ap.add_argument("--prep", action="store_true", help="profile the files and propose a config, then stop")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not a.deals and not a.tickets:
        ap.error("give --deals, --tickets or both")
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
    for p in (a.deals, a.provisioning, a.onboarding, a.handoff, a.tickets, a.accounts):
        if p and not os.path.isfile(p):
            raise InputError(f"{os.path.basename(p)}: file not found")
    if a.prep:
        print(json.dumps(prep(a, cfg)))
        return 0
    as_of = dt.date.today()
    if a.as_of:
        as_of = to_date(a.as_of)
        if as_of is None:
            raise InputError(f"--as-of: '{a.as_of}' is not a date (YYYY-MM-DD)")
    clock = Clock(cfg)
    gave = [x for x in (a.deals, a.tickets) if x]
    notes = screen_dates(a, [
        ("deals", "deals", ("close_date", "start_date"), False), ("provisioning", "provisioning", ("provisioned_at",), False, ("metering_live_at",)),
        ("onboarding", "onboarding", ONB_DATES, False), ("handoff", "handoff", ("handoff_at", "csm_assigned_at"), False),
        ("tickets", "tickets", TICKET_TIMES, False)])
    if gave and not (a.deals or a.tickets):
        raise InputError(" ".join(notes))
    inputs, raw, findings = {}, [], []
    deals = []
    prov = pstat = onb = ostat = ho = hstat = sup = None
    kick = {}
    if a.deals:
        deals, info = load_deals(a.deals, cfg, notes)
        inputs["deals"] = info
        raw.append((info["file"], info["raw"]))
        prov_rows = onb_rows = None
        if not deals:
            for x in ("provisioning", "onboarding", "handoff"):
                if getattr(a, x):
                    WITHHELD["--" + x] = f"no won deal in {info['file']}"
                    setattr(a, x, None)
        if a.provisioning:
            prov_rows, have, extra = read_table(a.provisioning, "provisioning")
            if "provisioned_at" not in have:
                raise InputError(f"{os.path.basename(a.provisioning)}: no provisioned_at (completion date) column")
            inputs["provisioning"] = {"file": os.path.basename(a.provisioning), "rows": len(prov_rows)}
            raw.append((inputs["provisioning"]["file"], prov_rows))
            prov_rows = joins(prov_rows, deals, "provisioning", notes)
        if a.onboarding:
            onb_rows, info = load_onboarding(a.onboarding, notes)
            inputs["onboarding"] = info
            raw.append((info["file"], onb_rows))
            onb_rows = joins(onb_rows, deals, "onboarding", notes)
        if onb_rows is not None:
            of = dates_in(onb_rows, ONB_DATES, "onboarding", notes)
            by = index_by_deal(onb_rows, deals, "onboarding", [])
            kick = {k: {"kickoff": to_date(v[0].get("kickoff_at"), of["kickoff_at"])} for k, v in by.items()}
        if prov_rows is not None:
            prov, f, pstat = provisioning(deals, prov_rows, kick, as_of, cfg, clock, notes)
            findings += f
        if onb_rows is not None:
            onb, f, _, ostat = onboarding(deals, onb_rows, prov, as_of, cfg, notes)
            findings += f
            if prov is None:
                notes.append(absent("--provisioning", "no provisioning file") + ": onboarding start is taken as the contract start date, so time "
                             "to value and duration include any wait for access")
        if a.handoff:
            h_rows, have, extra = read_table(a.handoff, "handoff")
            inputs["handoff"] = {"file": os.path.basename(a.handoff), "rows": len(h_rows)}
            raw.append((inputs["handoff"]["file"], h_rows))
            if joins(h_rows, deals, "handoff", notes) is not None:
                ho, f, hstat = handoff(deals, h_rows, as_of, cfg, notes)
                findings += f
    if a.tickets:
        accts, src = load_accounts(a.accounts, deals, cfg, notes)
        if a.accounts:
            inputs["accounts"] = {"file": os.path.basename(a.accounts), "rows": len(accts)}
        tickets, info = load_tickets(a.tickets, cfg, clock, notes)
        left_out = info.pop("left_out")
        inputs["tickets"] = info
        raw.append((info["file"], info["raw"]))
        if info["excluded"]:
            notes.append("tickets left out: " + ", ".join(f"{k} {v}" for k, v in sorted(info["excluded"].items())))
        sup, f = support(tickets, accts, src, as_of, cfg, clock, notes, left_out)
        findings += f
    flagged = instruction_like(raw)

    def why(option):
        return ": " + WITHHELD[option] if option in WITHHELD else ""
    notes = assumed_first(notes)
    findings.sort(key=lambda x: (SEV[x["severity"]], x["code"], x["subject"]))
    os.makedirs(a.out, exist_ok=True)
    write_csv(os.path.join(a.out, "findings.csv"), findings, FINDING_COLS)
    if prov is not None:
        write_csv(os.path.join(a.out, "provisioning.csv"), prov, PROV_COLS)
    if onb is not None:
        write_csv(os.path.join(a.out, "onboarding.csv"), onb, ONB_COLS)
    if ho is not None:
        write_csv(os.path.join(a.out, "handoff.csv"), ho, HANDOFF_COLS)
    if sup is not None:
        write_csv(os.path.join(a.out, "support_tiers.csv"), sup["tiers"], TIER_COLS)
        write_csv(os.path.join(a.out, "support_monthly.csv"), sup["monthly"], MONTH_COLS)
        write_csv(os.path.join(a.out, "sla_breaches.csv"), sup["breaches"], BREACH_COLS)
        write_csv(os.path.join(a.out, "ticket_features.csv"), sup["features"], FEATURE_COLS)
    summary = {"as_of": as_of.isoformat(), "inputs": {k: {x: y for x, y in v.items() if x != "raw"}
                                                      for k, v in inputs.items()},
               "findings_by_check": {c: sorted(f["subject"] for f in findings if f["code"] == c)
                                     for c in sorted({f["code"] for f in findings})},
               "provisioning": pstat or {"status": "not assessed" + why("--provisioning")},
               "onboarding": ostat or {"status": "not assessed" + why("--onboarding")},
               "handoff": hstat or {"status": "not assessed" + why("--handoff")},
               "support": {k: v for k, v in sup.items() if k not in ("features", "monthly")} if sup else
               {"status": "not assessed"}, "notes": notes, "instruction_like": flagged,
               "findings": findings}
    with open(os.path.join(a.out, "onboarding_support_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, default=str)
    text = report(as_of, inputs, prov, pstat, onb, ostat, ho, hstat, sup, findings, notes, flagged, cfg)
    keep = {x for d in deals for x in (d["account"], d["deal_id"], d["owner"]) if x}
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader("\n".join(line if line.startswith("#") else NAMES.text(line, keep) for line in text), cfg) + "\n")
    print(json.dumps({"ok": True, "out": a.out, "as_of": as_of.isoformat(), "deals": len(deals),
                      "findings": len(findings), "by_severity": dict(Counter(f["severity"] for f in findings)),
                      "instruction_like": len(flagged)}))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
