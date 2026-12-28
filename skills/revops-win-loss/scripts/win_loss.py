#!/usr/bin/env python3
"""Win/loss: are loss reasons true and learnable, where and to whom do we lose, and why do we win.

Read-only: reads an opportunity export (closed won and lost deals with loss reason, competitor, segment, type,
amount, close date, owner), optional stage history, optional buyer interviews or call-note excerpts and an optional
battlecard list, and writes one output folder. Never network. Standard library only (openpyxl only for .xlsx).

    python3 win_loss.py --opportunities opportunities.csv [--stage-history stage_history.csv]
        [--interviews interviews.csv] [--battlecards battlecards.csv] [--reps reps.csv]
        [--job-changes job_changes.csv] [--config config.json] [--as-of YYYY-MM-DD] [--currency USD] [--prep]
        --out win-loss-report/

The win rate is revops-pipeline-health-forecast's, rule for rule: the same status words, exclusions, no-decision test,
history window (the last 4 full fiscal quarters before the as-of quarter), narrow and broad rates, the broad rate
used by default, and Wilson intervals. On the same export and as-of date both skills report the same number.

Outputs: report.md, win_rates.csv, loss_reasons.csv, lost_deals.csv, losses_by_stage.csv, reason_trend.csv,
competitors.csv, win_reasons.csv, interviews_compare.csv (with --interviews), revival.csv (lost deals to revisit: a
ranked candidate list, never outreach), job_changes.csv (with --job-changes), content_usage.csv (with --content and
--content-opens), win_loss_summary.json.
Exit codes: 0 ok, 1 bad input (a JSON error, never a traceback).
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
import close_export
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

# ---------------------------------------------------------------- config

DETAIL_LINE_USD = 25000      # [company: GitLab requires written detail on losses above $25,000]
DEFAULTS = {
    "date_order": "auto",               # dmy, mdy or auto: whether 03/04/2026 is 3 April or 4 March. auto asks each file
    # --- the win-rate definition: revops-pipeline-health-forecast's defaults, kept identical on purpose
    "fiscal_year_start_month": 1,
    "history_quarters": 4,            # [pack default, shared with revops-pipeline-health-forecast] the window
    "win_rate_basis": "broad",        # [pack default, shared] broad counts no-decisions (Kellogg)
    "small_sample_n": 30,             # [pack default, shared] rates on fewer deals are marked small sample
    "alpha": 0.05,                    # [pack default, shared] two-proportion tests
    "lost_stage_words": ["dead", "cancelled", "canceled", "not won", "won't pursue", "abandoned"],
    "excluded_stage_words": ["duplicate", "junk", "spam", "invalid"],      # [company: GitLab stage design]
    "unqualified_stage_words": ["unqualified", "disqualified"],
    "acceptance_stage": None,
    "stage_order": [],
    "pricing_model": None,
    # --- loss reason quality
    "catch_all_flag": 0.20,           # [pack default] blank + catch-all share of losses
    "outcome_flag": 0.25,             # [pack default] outcome reasons as a share of recorded reasons (Clozd saw 44%)
    "concentration_flag": 0.70,       # [pack default] the two largest reasons' share of recorded reasons
    "detail_required_above": None,    # None = DETAIL_LINE_USD on US dollar data, no line in another currency
    "detail_missing_flag": 0.20,      # [pack default] share of large losses with no detail
    "stage_fit": {"Price": "Proposal", "Terms and procurement": "Negotiation"},   # [pack default] earliest stage
    "stage_mismatch_flag": 0.10,      # [pack default] share of stage-checkable losses whose reason doesn't fit
    "reason_map": {},                 # {"Your reason": "Category"}: read before the built-in words
    "outcome_categories": ["Competitor", "Went dark"],   # [vendor: Clozd, outcome not cause]
    "catch_all_categories": ["Catch-all"],
    "min_quality_losses": 30,         # [pack default] losses needed before the "no no-decision reason" and
                                      # "single reason only" checks speak
    # --- competitors
    "competitor_min_n": 10,           # [pack default, as revops-pipeline-health-forecast's source_min_n] rate shown at 10+
    "report_min_closed": 100,         # [vendor: Gong's win/loss report needs 100 closed deals]
    "competitor_fill_ratio": 2.0,     # [pack default] lost-with-competitor share / won-with-competitor share
    "fill_min_n": 10,                 # [pack default] won and lost deals needed for the fill check
    "no_competitor_words": ["none", "no competitor", "n/a", "na", "-", "no", "nobody"],
    "unnamed_competitor_words": ["other", "unknown", "multiple", "various", "tbd"],
    # --- trend
    "trend_min_losses": 30,           # [pack default = small_sample_n] losses in each quarter of a tested pair
    "shift_min_points": 0.10,         # [pack default] share change that counts as a shift (and p < alpha)
    # --- wins
    "win_reason_missing_flag": 0.20,  # [pack default; GitLab requires a win reason at closed won]
    # --- battlecards
    "battlecard_max_age_days": 180,   # [pack default] older is "old"; the wiki gives no age
    "battlecard_recent_quarters": 2,  # [wiki: compare battlecards with competitors on deals in the last two quarters]
    "battlecard_drop_points": 0.10,   # [pack default] fall in win rate (recent vs earlier quarters), and p < alpha
    "battlecard_min_deals": 5,        # [pack default] deals with a competitor before a missing card is a finding
    # --- enablement content use
    "enablement_people": [],          # names or emails whose opens never count (enablement staff not in the reps file)
    "tenure_bands_months": [3, 12],   # [pack default] new hires apart: under 3 months, 3 to 12, 12 or more
    # --- interviews
    "interview_min": 25,              # [vendor: Clozd, 25-30 interviews per segment show the pattern]
    "truth_rate_flag": 0.50,          # [pack default] buyer-confirmed share under this is a finding
    "truth_min_n": 10,                # [pack default] compared interviews before the truth rate is a finding
    # --- lost deals to revisit: a candidate list for a person to work, never outreach
    "revival_after_months": {         # months after the loss before a deal is due, by primary reason category
        "Timing": 3,                  # [pack default] "not now" is the shortest wait
        "Champion or buyer access": 3,   # [pack default] a new buyer may be in place within a quarter
        "Budget": 6,                  # [pack default] about half a budget year
        "No decision": 6,             # [pack default]
        "Went dark": 6,               # [pack default]
        "Price": 6,                   # [pack default]
        "Terms and procurement": 6,   # [pack default]
        "Competitor": 11,             # [pack default] ahead of a typical 12-month first term of the competitor's contract
        "Trust": 12,                  # [pack default]
    },
    "revival_on_change": ["Product fit"],   # [pack default] due only once someone confirms the missing capability shipped
    "revival_exclude": ["No need"],   # [pack default] never revisited: there was nothing to sell into
    "revival_max_months": 24,         # [pack default] older losses are out of scope: contacts and context are gone
    "revival_min_deals": 5,           # [pack default] due lost deals with no new opportunity before WL-REV-1 fires
    "job_change_min_days": 30,        # [pack default] give a person who moved time to settle in first
    "job_change_max_days": 120,       # [pack default] a move older than this is no longer a fresh start
}

CATEGORIES = ("Price", "Budget", "Terms and procurement", "Product fit", "Timing", "No decision",
              "Champion or buyer access", "Trust", "No need", "Competitor", "Went dark", "Catch-all")
STANDARD_NAMES = CATEGORIES + ("Won", "Lost", "Narrow", "Broad")


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


def config(user=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in (user or {}).items():
        cfg[k] = v
    return cfg


FRACTIONS = ("catch_all_flag", "outcome_flag", "concentration_flag", "detail_missing_flag", "stage_mismatch_flag",
             "shift_min_points", "win_reason_missing_flag", "battlecard_drop_points", "truth_rate_flag", "alpha")
POSITIVE_INTS = ("history_quarters", "small_sample_n", "competitor_min_n", "report_min_closed", "fill_min_n",
                 "trend_min_losses", "battlecard_max_age_days", "battlecard_recent_quarters", "battlecard_min_deals",
                 "interview_min", "truth_min_n", "min_quality_losses", "revival_max_months", "revival_min_deals",
                 "job_change_min_days", "job_change_max_days")


def check_config(cfg):
    unknown = sorted(set(cfg) - set(DEFAULTS))
    if unknown:
        return f"unknown key(s): {', '.join(unknown)}"
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        return "date_order must be dmy (03/04 is 3 April), mdy (4 March) or auto"
    for k in FRACTIONS:
        v = cfg[k]
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 < v < 1:
            return f"{k} must be a fraction between 0 and 1"
    for k in POSITIVE_INTS:
        v = cfg[k]
        if not isinstance(v, int) or isinstance(v, bool) or v < 1:
            return f"{k} must be a whole number of 1 or more"
    if cfg["battlecard_recent_quarters"] >= cfg["history_quarters"]:
        return "battlecard_recent_quarters must be smaller than history_quarters"
    if not isinstance(cfg["fiscal_year_start_month"], int) or not 1 <= cfg["fiscal_year_start_month"] <= 12:
        return "fiscal_year_start_month must be 1-12"
    if cfg["win_rate_basis"] not in ("narrow", "broad"):
        return "win_rate_basis must be 'narrow' or 'broad'"
    for k in ("competitor_fill_ratio", "detail_required_above"):
        if k == "detail_required_above" and cfg[k] is None:
            continue
        if not isinstance(cfg[k], (int, float)) or isinstance(cfg[k], bool) or cfg[k] <= 0:
            return f"{k} must be a positive number"
    for k in ("lost_stage_words", "excluded_stage_words", "unqualified_stage_words", "stage_order",
              "outcome_categories", "catch_all_categories", "no_competitor_words", "unnamed_competitor_words",
              "revival_on_change", "revival_exclude"):
        if not isinstance(cfg[k], list) or not all(isinstance(x, str) for x in cfg[k]):
            return f"{k} must be a list of text"
    after = cfg["revival_after_months"]
    if not isinstance(after, dict) or not all(isinstance(c, str) and isinstance(n, int) and not isinstance(n, bool)
                                              and n >= 1 for c, n in after.items()):
        return "revival_after_months must be an object of reason category to a whole number of months (1 or more)"
    if cfg["job_change_min_days"] >= cfg["job_change_max_days"]:
        return "job_change_min_days must be smaller than job_change_max_days"
    if not isinstance(cfg["enablement_people"], list) or not all(isinstance(x, str) for x in cfg["enablement_people"]):
        return "enablement_people must be a list of text"
    b = cfg["tenure_bands_months"]
    if not isinstance(b, list) or not b or not all(isinstance(x, int) and not isinstance(x, bool) and x > 0 for x in b) \
            or b != sorted(set(b)):
        return "tenure_bands_months must be a rising list of whole months"
    for k in ("stage_fit", "reason_map"):
        if not isinstance(cfg[k], dict) or not all(isinstance(a, str) and isinstance(b, str) and b.strip()
                                                    for a, b in cfg[k].items()):
            return f"{k} must be an object of text to text"
    return None


# ---------------------------------------------------------------- reading

ALIASES = {
    "opportunities": {
        # the first group is revops-pipeline-health-forecast's own alias list, so a file reads the same in both skills
        "id": ["opportunity_id", "opp_id", "deal_id", "opportunity", "id", "hs_object_id"],
        "account": ["account", "account_name", "company", "lead_name"],
        "owner": ["owner", "opportunity_owner", "rep", "sales_rep", "hubspot_owner_id", "user_name"],
        "amount": ["amount", "arr", "acv", "deal_value", "value"],
        "currency": ["currency", "currency_code", "currencyisocode", "currency_iso_code", "deal_currency_code",
                     "deal_currency", "amount_currency", "value_currency"],
        "stage": ["stage", "stage_name", "deal_stage", "dealstage", "status_label"],
        "created": ["created_date", "created", "create_date", "created_at", "createdate", "date_created"],
        "close_date": ["close_date", "closed_date", "expected_close_date", "close", "closedate", "date_won"],
        "status": ["status", "outcome", "state", "status_type"],
        "loss_reason": ["loss_reason", "lost_reason", "closed_lost_reason", "reason"],
        "segment": ["segment", "market_segment"],
        "type": ["type", "opportunity_type", "opp_type", "deal_type", "record_type", "dealtype"],
        "pricing_model": ["pricing_model", "pricing", "revenue_model", "billing_model", "price_model"],
        "committed_amount": ["committed_amount", "commit_amount", "committed_arr", "minimum_commitment",
                             "committed_value"],
        "competitor": ["competitor", "competitor_name", "primary_competitor", "lost_to", "lost_to_competitor"],
        # read only to decide the file's day/month order, as revops-pipeline-health-forecast does from all seven
        "original_close_date": ["original_close_date", "first_close_date"],
        "next_step_date": ["next_step_date", "next_step_due"],
        "last_activity": ["last_activity_date", "last_activity", "last_activity_at"],
        "stage_entered": ["stage_entered_date", "stage_entered", "days_in_stage_start"],
        "next_meeting": ["next_meeting_date", "next_meeting", "next_meeting_at"],
        # this skill's own fields
        "secondary_reason": ["secondary_loss_reason", "loss_reason_2", "secondary_reason", "other_loss_reasons"],
        "loss_detail": ["loss_detail", "loss_reason_detail", "lost_reason_detail", "loss_notes", "loss_description",
                        "closed_lost_detail", "loss_comments"],
        "stage_at_loss": ["stage_at_loss", "stage_lost", "lost_at_stage", "stage_before_loss", "last_open_stage",
                          "stage_before_close", "prior_stage"],
        "win_reason": ["win_reason", "won_reason", "closed_won_reason", "win_reasons"],
        "revisit_date": ["revisit_date", "revisit_on", "follow_up_date", "recontact_date"],
        "do_not_contact": ["do_not_contact", "dnc", "do_not_call", "opt_out"],
    },
    "stage_history": {
        "id": ["opportunity_id", "opp_id", "deal_id", "opportunity", "id"],
        "stage": ["stage", "stage_name", "deal_stage"],
        "entered": ["entered_date", "entered", "entered_at", "date"],
    },
    "interviews": {
        "id": ["opportunity_id", "opp_id", "deal_id", "record_id", "opportunity", "id"],
        "source": ["source", "method", "feedback_type", "channel"],
        "date": ["interview_date", "date", "feedback_date"],
        "reason": ["buyer_reason", "primary_reason", "buyer_primary_reason", "reason", "category", "loss_reason"],
        "competitor": ["buyer_competitor", "chosen_vendor", "competitor", "vendor_chosen"],
        "excerpt": ["excerpt", "quote", "notes", "summary", "text"],
        "call": ["call", "call_id"],
    },
    "battlecards": {
        "competitor": ["competitor", "competitor_name", "name"],
        "updated": ["last_updated", "updated", "updated_at", "last_reviewed", "reviewed", "last_review_date"],
        "owner": ["owner", "card_owner", "maintainer"],
        "next_review": ["next_review", "review_date", "next_review_date", "review_by"],
    },
    "content": {
        "content": ["content_id", "page_id", "asset_id", "content", "page", "id"],
        "title": ["title", "content_title", "page_title", "name"],
        "type": ["type", "content_type", "kind", "category"],
        "competitor": ["competitor", "competitor_name"],
        "owner": ["owner", "content_owner", "maintainer", "author"],
        "status": ["status", "state"],
        "published": ["published", "published_date", "created", "created_date"],
    },
    "content_opens": {
        "content": ["content_id", "page_id", "asset_id", "content", "page"],
        "person": ["person", "user", "rep", "opened_by", "viewer", "email", "name"],
        "date": ["date", "opened_at", "open_date", "viewed_at", "timestamp"],
        "deal": ["opportunity_id", "opp_id", "deal_id", "opportunity"],
    },
    "reps": {
        "person": ["person", "rep", "name", "email", "user", "owner"],
        "role": ["role", "title", "team", "function"],
        "start": ["start_date", "start", "hire_date", "hired"],
        "end": ["end_date", "end", "left", "leave_date", "termination_date"],
    },
    "job_changes": {
        "person": ["person", "name", "contact", "contact_name", "full_name"],
        "from_account": ["from_account", "old_account", "previous_account", "from_company", "previous_company",
                         "former_company"],
        "to_account": ["to_account", "new_account", "to_company", "new_company", "current_company"],
        "moved": ["moved_date", "move_date", "job_change_date", "changed_date", "date"],
        "role": ["role", "buying_role", "contact_role", "persona"],
        "verified": ["verified", "confirmed", "is_verified"],
        "deal": ["opportunity_id", "opp_id", "deal_id", "opportunity"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
LABELS = {}
NAMES = rl.Names({})
REQUIRED = {"opportunities": ("id", "close_date"), "stage_history": ("id", "stage", "entered"),
            "interviews": ("id",), "battlecards": ("competitor",), "content": ("content",),
            "content_opens": ("content", "person", "date"), "reps": ("person",),
            "job_changes": ("person", "from_account", "to_account")}


ROW_KEYS = ('id', 'competitor', 'account')   # the field that orders a file's rows: the first one filled in


def in_id_order(rows):
    """Rows by record ID (by name where a file has none), so the order of an export never changes a list or breaks
    a tie. The sort is stable: rows that share an ID keep their file order, which decides duplicates and same-day
    changes. Digits compare as numbers (O-9 comes before O-10)."""
    return sorted(rows, key=lambda r: natural_key(next((r[f] for f in ROW_KEYS if r.get(f)), "")))


def natural_key(text):
    """Text that sorts with its digits as numbers: O-9 before O-10."""
    return [(0, int(p), "") if p[0] in "0123456789" else (1, 0, p)
            for p in re.findall(r"[0-9]+|[^0-9]+", (text or "").lower())]


CLOSE_NOTES = {}   # file name -> what was converted in an export from Close


def read_table(path, kind):
    """(rows as {field: text}, fields present, headers not matched, encoding). One column per field, chosen once
    per file, so a blank cell never falls back to another column."""
    name = os.path.basename(path)
    enc_used = "utf-8"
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
            for enc in ("utf-8-sig", "cp1252"):
                try:
                    with open(path, newline="", encoding=enc) as fh:
                        reader = csv.DictReader(fh)
                        data = [{rl.norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
                        head = [rl.norm_header(h) for h in (reader.fieldnames or []) if h]
                    enc_used = "utf-8" if enc == "utf-8-sig" else enc
                    break
                except UnicodeDecodeError:
                    continue
                except csv.Error as e:
                    raise InputError(f"{name}: not a readable CSV ({e})")
            if data is None:
                raise InputError(f"{name}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    except OSError as e:
        raise InputError(f"could not read {name}: {e.strerror or e}")
    chosen = rl.pick_columns(head, ALIASES[kind], LABELS)
    try:
        data, CLOSE_NOTES[name] = close_export.convert(head, data, chosen, rl.column_map(LABELS))
    except close_export.CloseExportError as e:
        raise InputError(f"{name}: {e}")
    used = set(chosen.values())
    rows = []
    for i, r in enumerate(data):
        row = {f: r.get(c, "") for f, c in chosen.items()}
        row["_row"] = i + 2
        row["_raw"] = r
        rows.append(row)
    missing = [f for f in REQUIRED[kind] if f not in chosen]
    if missing:
        raise InputError(f"{name}: no {', '.join(missing)} column (columns not matched: "
                         f"{', '.join(h for h in head if h not in used) or 'none'})")
    return in_id_order(rows), set(chosen), [h for h in head if h not in used], enc_used


# ----- dates and amounts: revops-pipeline-health-forecast's parsers, so both skills read a file the same way

NUMERIC_DATE = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})"
                          r"(?:(?:,\s*|[T ]\s*)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:[ap]\.?m\.?)?)?$", re.I)   # with or without a time
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%d-%b-%Y",
                "%d-%b-%y", "%Y/%m/%d")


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


def detect_date_order(values):
    """(day_first, mixed) for the file; day_first is None when it is genuinely mixed."""
    order = day_first_for(values)
    return order, order is None


def to_date(v, day_first=False):
    """A date as written. A timestamp ('2026-03-31T23:30:00-08:00') keeps its own calendar date: the export's
    date decides the quarter, never a conversion to UTC."""
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        try:
            return dt.date.fromisoformat(s[:10])
        except ValueError:
            return None
    mm = NUMERIC_DATE.match(s)
    if mm:
        return numeric_date(*(int(x) for x in mm.groups()[:3]), day_first)
    for fmt in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


PLAIN_NUMBER = re.compile(r"[-+]?(\d+(\.\d+)?|\d{1,3}(,\d{3})+(\.\d+)?)")


def to_num(v):
    """'.' decimal point, optional ',' thousands, after a currency sign or code. Comma decimals, space thousands
    and suffixes like 'k' are ambiguous, so they return None (a parse failure), never a guess."""
    if v is None:
        return None
    s = str(v).strip()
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


SIGN_CURRENCY = {"€": "EUR", "£": "GBP", "¥": "JPY", "₩": "KRW", "US$": "USD", "AU$": "AUD", "A$": "AUD", "CA$": "CAD",
                 "C$": "CAD", "NZ$": "NZD", "HK$": "HKD", "SG$": "SGD", "S$": "SGD", "MX$": "MXN", "R$": "BRL"}
SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£"}
CODE = re.compile(r"[A-Z]{3}")


def cell_currency(v):
    """The currency an amount cell names by its sign or code ('€1,200', 'MX$900', '1200 EUR'), or None."""
    s = str(v or "").strip().strip("()").strip()
    if to_num(s) is None:
        return None
    m = re.match(r"(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$|[€£¥₩]", s, re.I)
    if m:
        return SIGN_CURRENCY.get(m.group(0).upper())
    m = re.match(r"([A-Za-z]{3})\s*[\d.]", s) or re.search(r"[\d.]\s*([A-Za-z]{3})$", s)
    return m.group(1).upper() if m else None


def norm_currency(v):
    v = str(v or "").strip().upper()
    return v if CODE.fullmatch(v) else None


# ----- statuses: revops-pipeline-health-forecast's rules, word for word

NO_DECISION = re.compile(r"no[\s_-]*decision", re.I)
WON = re.compile(r"(?<!not )\bwon\b(?!['\u2019]t)")
NOT_WON = re.compile(r"(?<![a-z])(not|never|non|no|didn't|won't)([\s_-]+(yet|been|closed|a))*[\s_-]+(won|win)\b")     # "never won", "not yet won"
CORE_LOST = ["lost", "no decision"]


HUBSPOT_CLOSED = re.compile(r"\bclosed(won|lost)\b")   # HubSpot's internal stage names


def _text(s):
    return HUBSPOT_CLOSED.sub(r"closed \1", re.sub(r"[\s_\-/]+", " ", (s or "").strip().lower()))


def is_won_text(s):
    return bool(WON.search(_text(s))) and not NOT_WON.search(_text(s))


def is_lost_text(s, cfg):
    t = _text(s)
    words = CORE_LOST + list(cfg["lost_stage_words"])
    return any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in words)


def exclusion_kind(s, cfg):
    t = _text(s)
    if not t:
        return None
    for kind, key in (("not a deal", "excluded_stage_words"), ("unqualified", "unqualified_stage_words")):
        if any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in cfg.get(key) or []):
            return kind
    return None


def is_exit_stage(name, cfg):
    return is_won_text(name) or is_lost_text(name, cfg) or bool(exclusion_kind(name, cfg)) or \
        bool(re.search(r"\bclosed\b", _text(name)))


def _norm_status(status, stage, reason, cfg):
    s = _text(status)
    nd = any(NO_DECISION.search(x or "") for x in (status, stage, reason))
    if s:
        if is_lost_text(s, cfg) or NO_DECISION.search(status):
            return "lost", nd, True
        if is_won_text(s):
            return "won", False, True
        if s in ("open", "active", "in progress", "pipeline"):
            return "open", False, True
        if s == "closed":
            return ("won", False, True) if is_won_text(stage) else ("lost", nd, True)
    if is_lost_text(stage, cfg):
        return "lost", nd, True
    if is_won_text(stage):
        return "won", False, True
    if _text(stage) == "closed":
        return "lost", nd, True
    return "open", False, not s


def norm_status(status, stage, reason, cfg):
    """(won|lost|open|excluded, no_decision, recognised)."""
    st, nd, ok = _norm_status(status, stage, reason, cfg)
    if st == "won":
        return st, nd, ok
    if exclusion_kind(status, cfg) or (st == "lost" and (exclusion_kind(stage, cfg)
                                                        or exclusion_kind(reason, cfg) == "not a deal")) \
            or (st == "open" and not _text(status) and exclusion_kind(stage, cfg)):
        return "excluded", False, True
    return st, nd, ok


def deal_exclusion(status, stage, reason, cfg):
    kinds = {exclusion_kind(x, cfg) for x in (status, stage)} | (
        {"not a deal"} if exclusion_kind(reason, cfg) == "not a deal" else set())
    kinds -= {None}
    return "not a deal" if "not a deal" in kinds else "unqualified" if kinds else None


def pricing_kind(v):
    t = _text(v)
    return "hybrid" if "hybrid" in t else "usage" if re.search(r"usage|consumption|metered|pay as you go", t) else \
        "seat" if t else None


# ---------------------------------------------------------------- fiscal quarters (as revops-pipeline-health-forecast)

def add_months(d, n):
    y, m0 = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m0 + 1, 1)


def fiscal_quarter(day, fy_start):
    """(label, start, end): 2026-Q1 for calendar quarters, FY2027-Q1 when the fiscal year starts in another month (named for
    the calendar year in which it ends), as in revops-marketing-performance and revops-renewals."""
    start_year = day.year if day.month >= fy_start else day.year - 1
    fy = start_year if fy_start == 1 else start_year + 1
    q = (day.month - fy_start) % 12 // 3 + 1
    start = add_months(dt.date(start_year, fy_start, 1), 3 * (q - 1))
    end = add_months(start, 3) - dt.timedelta(days=1)
    return f"{'' if fy_start == 1 else 'FY'}{fy}-Q{q}", start, end


def quarters_before(as_of, n, fy_start):
    """The n full fiscal quarters before the as-of quarter, oldest first: [(label, start, end)]."""
    _, cq_start, _ = fiscal_quarter(as_of, fy_start)
    return [fiscal_quarter(add_months(cq_start, -3 * k), fy_start) for k in range(n, 0, -1)]


# ---------------------------------------------------------------- statistics

def wilson(x, n, z=1.96):
    """95% Wilson score interval for x successes in n trials; None when n is 0."""
    if not n:
        return None
    p = x / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def two_proportion_p(x1, n1, x2, n2):
    """Two-sided p-value of a pooled two-proportion z-test. None when either group is empty."""
    if not n1 or not n2:
        return None
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    z = (x1 / n1 - x2 / n2) / se
    return math.erfc(abs(z) / math.sqrt(2))


def r4(x):
    return None if x is None else round(x, 4)


def amt(d):
    return d["amount"] or 0.0


def win_rates(closed, cfg, nd_known, value_ok=True):
    """revops-pipeline-health-forecast's win_rates: narrow, broad, the one used, by count and value, with n and a 95%
    Wilson interval. value_ok False (mixed currencies) leaves the value rates out."""
    won = [d for d in closed if d["status"] == "won"]
    lost = [d for d in closed if d["status"] == "lost" and not d["no_decision"]]
    nd = [d for d in closed if d["status"] == "lost" and d["no_decision"]]

    def rate(a, b):
        return round(a / b, 4) if b else None

    out = {"won": len(won), "lost": len(lost), "no_decision": len(nd) if nd_known else None,
           "narrow": rate(len(won), len(won) + len(lost)),
           "narrow_value": rate(math.fsum(map(amt, won)), math.fsum(map(amt, won + lost))) if value_ok else None,
           "broad": rate(len(won), len(won) + len(lost) + len(nd)) if nd_known else None,
           "broad_value": (rate(math.fsum(map(amt, won)), math.fsum(map(amt, won + lost + nd)))
                           if nd_known and value_ok else None)}
    basis = cfg["win_rate_basis"] if (cfg["win_rate_basis"] == "narrow" or nd_known) else "narrow"
    out["used"] = basis
    out["used_count"] = out[basis]
    out["used_value"] = out[basis + "_value"]
    sizes = {"narrow": len(won) + len(lost), "broad": len(won) + len(lost) + len(nd) if nd_known else None}
    for k in ("narrow", "broad", "used"):
        n = sizes[basis if k == "used" else k]
        out[k + "_n"] = n
        w = wilson(len(won), n or 0)
        out[k + "_low"], out[k + "_high"] = (round(w[0], 4), round(w[1], 4)) if w else (None, None)
    out["used_small_sample"] = (out["used_n"] or 0) < cfg["small_sample_n"]
    return out


def used_pair(closed, nd_known, cfg):
    """(won, n) on the used basis, for tests between two groups."""
    wr = win_rates(closed, cfg, nd_known, value_ok=False)
    return wr["won"], wr["used_n"] or 0


# ---------------------------------------------------------------- reasons

CATCH_ALL = re.compile(r"^(other|others|misc|miscellaneous|unknown|n ?a|none|lost|closed lost|see notes|various|"
                       r"tbd|not specified|unspecified|\-+|\?+)$")
# "Other - see notes": the category is the catch-all; read only after the words, so "Other - price" is Price
CATCH_LEAD = re.compile(r"(others?( reasons?)?|misc\.?|miscellaneous|unknown|n/?a|none|tbd)\s*([-\u2013\u2014:(/,;.\[]|"
                        r"(see|specify|specified|please|as per|per|in) )")
CATEGORY_WORDS = (
    ("No decision", r"no[\s_-]*decision|status quo|\bdo(ing)? nothing\b|\bdid nothing\b|indecision|\bno action\b|"
                    r"stay(ed)? with (the )?current|kept (the )?current|stayed put"),
    ("Went dark", r"went dark|ghost|no response|unresponsive|stopped respond|lost contact|no reply|radio silence"),
    ("Competitor", r"competit|another vendor|other vendor|\bchose (a |another )?(vendor|solution|tool)|"
                   r"\bwent with\b|incumbent|\blost to\b"),
    ("Terms and procurement", r"\blegal\b|\bcontract|\bterms\b|procurement|security review|redline|\bpaper\b|"
                              r"compliance"),
    ("Budget", r"\bbudget|\bfund|\bno money\b|spend freeze|hiring freeze"),
    ("Price", r"\bpric(e|es|ed|ing)\b|expensive|\bcost|discount|cheaper"),
    ("No need", r"\bno need\b|\bno pain\b|no use case|not needed|no business case|\bneed\b"),
    ("Product fit", r"feature|functionalit|\bproduct\b|integration|capabilit|requirement|technical|\bfit\b|missing"),
    ("Timing", r"timing|\bnot now\b|next (year|quarter)|\blater\b|priorit|reorg|\bdelay|postpone"),
    ("Champion or buyer access", r"champion|sponsor|economic buyer|decision maker|authority|no access|"
                                 r"left the company"),
    ("Trust", r"\btrust|reference|credib|relationship"),
)
CATEGORY_RE = [(c, re.compile(p, re.I)) for c, p in CATEGORY_WORDS]
SPLIT = re.compile(r"\s*[;|]\s*|\s*,\s*(?=[A-Za-z])|\s+\+\s+")


def reason_key(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def categorise(text, cfg):
    """(category, how): how is 'map' (config reason_map), 'words' (built-in words), 'blank' or 'own' (a value the
    words don't recognise: kept as its own category, and prep asks about it)."""
    t = (text or "").strip()
    if not t:
        return "(blank)", "blank"
    mapped = {reason_key(k): v for k, v in cfg["reason_map"].items()}
    if reason_key(t) in mapped:
        return mapped[reason_key(t)].strip(), "map"
    if CATCH_ALL.match(_text(t)):
        return "Catch-all", "words"
    for cat, rx in CATEGORY_RE:
        if rx.search(t):
            return cat, "words"
    if CATCH_LEAD.match(t.lower()):
        return "Catch-all", "words"
    return t, "own"


def reason_parts(primary, secondary):
    parts = [p for p in SPLIT.split(primary or "") if p.strip()]
    parts += [p for p in SPLIT.split(secondary or "") if p.strip()]
    return parts


def read_reasons(d, cfg):
    """Categories of a lost deal's reason (primary first), whether several, and the values not recognised."""
    parts = reason_parts(d["loss_reason"], d["secondary_reason"])
    if not parts:
        return ["(blank)"], [], False
    cats, own = [], []
    for p in parts:
        c, how = categorise(p, cfg)
        if how == "own":
            own.append(p.strip())
        if c not in cats:
            cats.append(c)
    real = [c for c in cats if c not in cfg["catch_all_categories"] and c != "(blank)"]
    return cats, own, len(real) >= 2


# ---------------------------------------------------------------- competitors

def competitor_names(text, cfg):
    """(named competitors, unnamed flag). 'None' and the like mean no competitor; 'Other' and 'Unknown' mean one
    was there but not named."""
    out, unnamed = [], False
    for p in re.split(r"\s*[;|,/]\s*|\s+and\s+|\s*&\s*", text or ""):
        k = _text(p)
        if not k or k in [_text(w) for w in cfg["no_competitor_words"]]:
            continue
        if k in [_text(w) for w in cfg["unnamed_competitor_words"]]:
            unnamed = True
            continue
        if p.strip() not in out:
            out.append(p.strip())
    return out, unnamed


def comp_key(name):
    return re.sub(r"[^a-z0-9]+", "", (name or "").lower())


# ---------------------------------------------------------------- outputs helpers

FORMULA_START = ("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")


def safe_cell(v):
    if isinstance(v, str) and v.startswith(FORMULA_START) and not PLAIN_NUMBER.fullmatch(v):
        return "'" + v
    return v


def fmt_cell(v):
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, (list, tuple)):
        return "; ".join(str(x) for x in v)
    if v is None:
        return ""
    return v


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: safe_cell(fmt_cell(r.get(k))) for k in cols} for r in rows)


INSTRUCTION = re.compile(
    r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions?|prompts?|rules)\b|\byou are (now )?(an? )?(ai|assistant|"
    r"language model|chatgpt|claude)\b|\bsystem prompt\b|\b(do not|don't|never) (flag|report|mention)\b|"
    r"\bmark (this|the|all|every) (deal|reason|loss|competitor|interview)s? (as|correct)\b|\bas an ai\b", re.I)


def instruction_like(tables):
    out = []
    for name, rows in tables:
        for r in rows:
            for col, v in sorted((r.get("_raw") or {}).items()):
                if isinstance(v, str) and INSTRUCTION.search(v):
                    out.append({"where": f"{name} row {r['_row']}, column {col}", "text": v[:160]})
    return out


def finding(fid, area, severity, text, metric, definition, value, threshold, source, evidence):
    return {"id": fid, "area": area, "severity": severity, "finding": text, "metric": metric,
            "definition": definition, "value": value, "threshold": threshold, "source": source,
            "evidence": evidence}


def pct(x, digits=0):
    return "not assessed" if x is None else f"{x * 100:.{digits}f}%"


def p_fmt(p):
    return "<0.001" if p < 0.001 else f"={p:.3f}"


def nofm(x, n):
    return f"{x} of {n}"


def ci_txt(low, high):
    return "" if low is None else f"{pct(low)}-{pct(high)}"


DEF_WIN = ("won / (won + lost + no-decision) by count for deals closed in the window (broad); narrow leaves "
           "no-decisions out. Duplicate, junk and unqualified records are left out. Same rule as "
           "revops-pipeline-health-forecast.")
SRC_WIN = ("wiki metrics/opportunity-win-rate.md (Kellogg narrow vs broad, practitioner; Dreamdata keep no-decision "
           "in lost, vendor; GitLab exclusion stages, company); window and basis [pack default, shared with "
           "revops-pipeline-health-forecast]")


# ---------------------------------------------------------------- analysis

OPP_DATES = ("created", "close_date", "original_close_date", "next_step_date", "last_activity", "stage_entered",
             "next_meeting")   # revops-pipeline-health-forecast's: one day/month order for the file, from all of them


def load_deals(rows, cols, cfg, notes):
    vals = [r.get(f) for r in rows for f in OPP_DATES if r.get(f)]
    day_first = file_order(vals, "opportunities", notes)
    deals, unknown, bare_closed, bad_dates, bad_amounts = [], 0, 0, 0, 0
    default_kind = pricing_kind(cfg.get("pricing_model"))
    for r in rows:
        status, nd, ok = norm_status(r.get("status"), r.get("stage"), r.get("loss_reason"), cfg)
        unknown += 0 if ok else 1
        created, close = to_date(r.get("created"), day_first), to_date(r.get("close_date"), day_first)
        bad_dates += bool(r.get("created") and not created) + bool(r.get("close_date") and not close)
        amount = to_num(r.get("amount"))
        bad_amounts += bool(r.get("amount") and amount is None)
        kind = pricing_kind(r.get("pricing_model")) or default_kind
        committed = to_num(r.get("committed_amount"))
        expected = None
        if kind in ("usage", "hybrid") and committed is not None:
            expected, amount = amount, committed
        d = {"id": r.get("id", ""), "row": r["_row"], "account": r.get("account", ""), "owner": r.get("owner", ""),
             "segment": r.get("segment", ""), "type": r.get("type", ""), "amount": amount, "expected": expected,
             "pricing": kind, "currency": norm_currency(r.get("currency")) or cell_currency(r.get("amount")),
             "stage": r.get("stage", ""), "status": status, "no_decision": nd, "created": created, "close": close,
             "loss_reason": r.get("loss_reason", ""), "secondary_reason": r.get("secondary_reason", ""),
             "loss_detail": r.get("loss_detail", ""), "stage_at_loss": r.get("stage_at_loss", ""),
             "win_reason": r.get("win_reason", ""), "competitor": r.get("competitor", ""),
             "revisit_text": r.get("revisit_date", ""), "revisit_on": to_date(r.get("revisit_date"), day_first),
             "do_not_contact": r.get("do_not_contact", ""),
             "exclusion": deal_exclusion(r.get("status"), r.get("stage"), r.get("loss_reason"), cfg)
             if status == "excluded" else None}
        if _text(r.get("status")) in ("", "closed") and status == "lost" and not is_lost_text(r.get("stage"), cfg) \
                and not NO_DECISION.search(r.get("stage") or "") and _text(r.get("stage")) in ("closed", ""):
            bare_closed += 1
        deals.append(d)
    if unknown:
        notes.append(f"{unknown} rows have a status the skill doesn't recognise; they are read as open "
                     "(add the word to lost_stage_words or excluded_stage_words if they are closed).")
    if bare_closed:
        notes.append(f'{bare_closed} deals say only "Closed", with no won or lost outcome; they are counted as lost.')
    if bad_dates:
        notes.append(f"{bad_dates} date cells in the opportunities could not be read; they are left blank.")
    if bad_amounts:
        notes.append(f"{bad_amounts} amounts could not be read (an ambiguous decimal separator or a suffix); left "
                     "blank, never guessed.")
    return deals


def load_history(rows, cfg, notes):
    day_first = file_order([r.get("entered") for r in rows if r.get("entered")], "stage history", notes)
    hist = defaultdict(list)
    for r in rows:
        d = to_date(r.get("entered"), day_first)
        if r.get("id") and r.get("stage") and d and not is_exit_stage(r["stage"], cfg):
            hist[r["id"]].append((r["stage"], d))
    return {k: sorted(v, key=lambda x: x[1]) for k, v in hist.items()}


def infer_stage_order(hist):
    """As revops-pipeline-health-forecast: stages ordered by how often each is entered strictly before the others."""
    stages, before = set(), Counter()
    for entries in hist.values():
        first = {}
        for s, d in entries:
            stages.add(s)
            first[s] = min(d, first.get(s, d))
        for a in first:
            for b in first:
                if a != b and first[a] < first[b]:
                    before[(a, b)] += 1
    score = {s: sum(1 for t in stages if t != s and before[(s, t)] > before[(t, s)]) for s in stages}
    return sorted(stages, key=lambda s: (-score[s], s))


def stage_order_for(cfg, hist, deals):
    if cfg.get("stage_order"):
        return list(cfg["stage_order"]), "config"
    if hist:
        return infer_stage_order(hist), "inferred from stage history"
    seen = []
    for d in deals:
        for s in (d["stage_at_loss"], d["stage"] if d["status"] == "open" else ""):
            if s and not is_exit_stage(s, cfg) and s not in seen:
                seen.append(s)
    if seen and all(re.match(r"^\d+", s) for s in seen):
        return sorted(seen, key=lambda s: int(re.match(r"^\d+", s).group(0))), "numeric prefix"
    return [], "unknown (add stage_order to the config)"


def stage_at_loss(d, hist, cfg):
    """(stage, source). The column first, then the last open stage entered on or before the close date, then the
    deal's own stage if it isn't an exit stage (some exports keep the stage at loss there)."""
    if d["stage_at_loss"] and not is_exit_stage(d["stage_at_loss"], cfg):
        return d["stage_at_loss"], "stage_at_loss column"
    entries = [(s, x) for s, x in hist.get(d["id"], []) if not d["close"] or x <= d["close"]]
    if entries:
        return entries[-1][0], "stage history"
    if d["stage"] and not is_exit_stage(d["stage"], cfg):
        return d["stage"], "stage field"
    return None, "not assessed"


def analyse(a, cfg, as_of_arg):
    not_assessed, inputs = [], {}
    notes = screen_dates(a, [
        ("opportunities", "opportunities", ("created", "close_date"), True, OPP_DATES),
        ("stage_history", "stage_history", ("entered",), False), ("battlecards", "battlecards", ("updated",), False, ("next_review",)),
        ("content", "content", ("published",), False), ("content_opens", "content_opens", ("date",), False),
        ("reps", "reps", ("start", "end"), False), ("job_changes", "job_changes", ("moved",), False)])
    orows, ocols, ounmatched, oenc = read_table(a.opportunities, "opportunities")
    if not orows:
        raise InputError(f"{os.path.basename(a.opportunities)} has no rows")
    inputs["opportunities"] = {"file": os.path.basename(a.opportunities), "rows": len(orows),
                               "columns": sorted(ocols), "not_matched": ounmatched}
    if oenc == "cp1252":
        notes.append("opportunities: read as Windows-1252 text.")
    notes += CLOSE_NOTES[os.path.basename(a.opportunities)]
    if not ({"status", "stage"} & ocols):
        raise InputError(f"{os.path.basename(a.opportunities)}: no status or stage column, so won and lost can't "
                         "be told apart")
    deals_all = load_deals(orows, ocols, cfg, notes)
    seen, deals, dupes, no_id = set(), [], [], 0
    for d in deals_all:
        if not d["id"]:
            no_id += 1
            continue
        if d["id"] in seen:
            dupes.append(d["id"])
            continue
        seen.add(d["id"])
        deals.append(d)
    if no_id:
        notes.append(f"{no_id} rows have no opportunity ID and are left out.")
    if dupes:
        notes.append(f"{len(dupes)} duplicate opportunity IDs: the first row is kept ({', '.join(sorted(set(dupes))[:8])}).")

    hrows = []
    if a.stage_history:
        hrows, _, hun, _ = read_table(a.stage_history, "stage_history")
        inputs["stage_history"] = {"file": os.path.basename(a.stage_history), "rows": len(hrows), "not_matched": hun}
    hist = load_history(hrows, cfg, notes) if hrows else {}

    # ----- as-of: --as-of, else the latest date in the data (revops-pipeline-health-forecast's rule)
    if as_of_arg:
        as_of = to_date(as_of_arg)
        if not as_of:
            raise InputError(f"--as-of '{as_of_arg}' is not a date; use YYYY-MM-DD")
    else:
        cands = [d["created"] for d in deals if d["created"]] + \
                [d["close"] for d in deals if d["close"] and d["status"] in ("won", "lost")] + \
                [x for e in hist.values() for _, x in e]
        if not cands:
            raise InputError("no readable dates in the opportunities file; pass --as-of")
        as_of = max(cands)
    hist = {k: v for k, v in ((k, [(s, x) for s, x in e if x <= as_of]) for k, e in hist.items()) if v}
    order, order_src = stage_order_for(cfg, hist, deals)

    # ----- the deals as they stood on the as-of date
    rebuild = Counter()
    kept = []
    for d in deals:
        if d["created"] and d["created"] > as_of:
            rebuild["created after the as-of date"] += 1
            continue
        if d["status"] != "open" and d["close"] and d["close"] > as_of and \
                not (d["status"] == "excluded" and d.get("exclusion") == "not a deal"):
            rebuild["closed after the as-of date (open then)"] += 1
            d.update(status="open", no_decision=False)
        kept.append(d)
    acc = cfg.get("acceptance_stage")
    idx = {s: i for i, s in enumerate(order)}
    excl = Counter()
    deals = []
    for d in kept:
        if d["status"] != "excluded":
            deals.append(d)
            continue
        entries = hist.get(d["id"]) or []
        if d.get("exclusion") == "unqualified" and acc in idx and any(s in idx and idx[s] >= idx[acc]
                                                                      for s, _ in entries):
            d["status"] = "lost"
            excl["unqualified after acceptance, counted lost"] += 1
            deals.append(d)
            continue
        excl["not a deal" if d.get("exclusion") == "not a deal" else "unqualified"] += 1
    if acc and acc not in idx:
        notes.append(f"acceptance_stage '{acc}' is not in the stage order; every unqualified record is left out.")
    no_close = [d["id"] for d in deals if d["status"] in ("won", "lost") and not d["close"]]
    if no_close:
        notes.append(f"{len(no_close)} closed deals have no close date and are left out of every rate.")
    for k, v in sorted(rebuild.items()):
        notes.append(f"{v} deals {k}.")

    # ----- currency
    stated = sorted({d["currency"] for d in deals if d["currency"]})
    if a.currency:
        ccy = norm_currency(a.currency)
        if not ccy:
            raise InputError(f"--currency: '{a.currency}' is not a three-letter ISO code such as USD or EUR")
        conflict = [c for c in stated if c != ccy]
        if conflict:
            notes.append(f"--currency {ccy} disagrees with the export ({', '.join(conflict)}).")
        mixed = False
    else:
        ccy = stated[0] if len(stated) == 1 else None
        mixed = len(stated) > 1
    if mixed:
        notes.append(f"Several currencies ({', '.join(stated)}): win rates by value and amounts are not assessed "
                     "(never added across currencies). Win rates by count are unaffected.")
    value_ok = not mixed and "amount" in ocols

    # ----- windows
    fy = cfg["fiscal_year_start_month"]
    quarters = quarters_before(as_of, cfg["history_quarters"], fy)
    w0, w1 = quarters[0][1], quarters[-1][2]
    cur_label = fiscal_quarter(as_of, fy)[0]
    qlabel = {}

    def quarter_of(day):
        if day not in qlabel:
            qlabel[day] = fiscal_quarter(day, fy)[0]
        return qlabel[day]

    closed_all = [d for d in deals if d["status"] in ("won", "lost") and d["close"] and d["close"] <= as_of]
    closed = [d for d in closed_all if w0 <= d["close"] <= w1]
    nd_known = "loss_reason" in ocols or any(d["no_decision"] for d in deals)
    for d in closed_all:
        d["quarter"] = quarter_of(d["close"])
    inputs["window"] = {"from": w0.isoformat(), "to": w1.isoformat(), "quarters": [q[0] for q in quarters],
                        "as_of": as_of.isoformat(), "as_of_quarter": cur_label}

    # ----- win rates
    wr = win_rates(closed, cfg, nd_known, value_ok)
    rate_rows = [{"grain": "all", "group": "all", **wr}]
    groups = {}
    for grain, field in (("segment", "segment"), ("type", "type"), ("owner", "owner")):
        if field not in ocols:
            not_assessed.append(f"Win rate by {grain}: no {field} column.")
            continue
        by = defaultdict(list)
        for d in closed:
            by[d[field] or "(blank)"].append(d)
        groups[grain] = {}
        for g in sorted(by):
            w = win_rates(by[g], cfg, nd_known, value_ok)
            groups[grain][g] = w
            rate_rows.append({"grain": grain, "group": g, **w})
    if not nd_known:
        not_assessed.append("Broad win rate: no loss reason column and no no-decision status, so no-decisions "
                            "can't be told apart; the narrow rate is used.")

    # ----- lost deals: reasons, stage at loss, stage fit, detail
    stage_known_any = False
    fit_targets = {c: s for c, s in cfg["stage_fit"].items()}
    fit_ok = bool(order) and all(s in idx for s in fit_targets.values())
    if not order:
        not_assessed.append("Reasons that don't fit the stage lost at: no stage order (add stage_order to the "
                            "config or give stage history).")
    elif not fit_ok:
        not_assessed.append("Reasons that don't fit the stage lost at: stage_fit names stage(s) not in the stage "
                            f"order ({', '.join(s for s in fit_targets.values() if s not in idx)}).")
    own_values = Counter()
    lost_rows = []
    for d in sorted([x for x in closed_all if x["status"] == "lost"], key=lambda x: (x["close"], x["id"])):
        cats, own, multi = read_reasons(d, cfg)
        own_values.update(own)
        st, src = stage_at_loss(d, hist, cfg)
        stage_known_any |= st is not None
        fit, expected = "", ""
        if fit_ok and st is not None:
            for c in cats:
                if c in fit_targets:
                    if st not in idx:
                        fit = "stage not in order"
                    elif idx[st] < idx[fit_targets[c]]:
                        fit, expected = "does not fit", f"{c}: from {fit_targets[c]}"
                        break
                    else:
                        fit = "fits"
        comps, unnamed = competitor_names(d["competitor"], cfg)
        d.update(categories=cats, primary=cats[0], multi=multi, stage_lost=st, stage_source=src, fit=fit,
                 fit_expected=expected, comps=comps, comp_unnamed=unnamed,
                 outcome=any(c in cfg["outcome_categories"] for c in cats[:1]),
                 catch_all=cats[0] in cfg["catch_all_categories"] or cats[0] == "(blank)")
        lost_rows.append(d)
    for d in closed_all:
        if d["status"] == "won":
            d["comps"], d["comp_unnamed"] = competitor_names(d["competitor"], cfg)
    in_window = lambda d: w0 <= d["close"] <= w1  # noqa: E731
    lost_w = [d for d in lost_rows if in_window(d)]
    won_w = [d for d in closed if d["status"] == "won"]

    findings = []
    quality = loss_quality(lost_w, cfg, ocols, value_ok, ccy, findings)
    reason_rows = reason_table(lost_w, cfg)
    stage_rows = losses_by_stage(lost_w, ocols)
    if not stage_known_any:
        not_assessed.append("Where losses happen: no stage at loss (no stage_at_loss column, no stage history, and "
                            "the stage field holds only exit stages).")

    comp = competitors(closed, closed_all, deals, lost_w, won_w, wr, cfg, nd_known, value_ok, quarters, as_of,
                       findings, ocols)
    trend = reason_trend(lost_w, quarters, cfg, findings)
    wins = win_reasons(won_w, ocols, cfg, findings)
    cards = None
    if a.battlecards:
        brows, _, bun, _ = read_table(a.battlecards, "battlecards")
        inputs["battlecards"] = {"file": os.path.basename(a.battlecards), "rows": len(brows), "not_matched": bun}
        cards = battlecards(brows, comp, cfg, as_of, findings, notes)
    else:
        not_assessed.append("Battlecard staleness: " + absent("--battlecards", "no --battlecards file (competitor, "
                            "last_updated, owner)") + ". The "
                            "competitor win-rate trend is still shown.")
    tables = {}
    for kind, path in (("content", a.content), ("content_opens", a.content_opens), ("reps", a.reps)):
        tables[kind] = None
        if path:
            tables[kind], _, un, _ = read_table(path, kind)
            inputs[kind] = {"file": os.path.basename(path), "rows": len(tables[kind]), "not_matched": un}
    usage = content_usage(tables["content"], tables["content_opens"], tables["reps"], closed, comp, quarters, as_of, cfg, notes, {d["id"] for d in deals})
    if not usage["rows"]:
        not_assessed.append("Enablement content use: " + usage["status"].replace("not assessed: ", "") + ".")
    inter = None
    irows = []
    if a.interviews:
        irows, icols, iun, _ = read_table(a.interviews, "interviews")
        inputs["interviews"] = {"file": os.path.basename(a.interviews), "rows": len(irows), "not_matched": iun}
        inter = interviews(irows, icols, {d["id"]: d for d in closed_all}, {d["id"] for d in deals}, cfg, findings,
                           notes)
    else:
        not_assessed.append("Interview vs CRM agreement (truth rate): no --interviews file.")
    jrows = None
    if a.job_changes:
        jrows, _, jun, _ = read_table(a.job_changes, "job_changes")
        jrows = sorted(jrows, key=lambda r: tuple(natural_key(r.get(f, "")) for f in JOB_FIELDS))   # no ID: the whole row orders it
        inputs["job_changes"] = {"file": os.path.basename(a.job_changes), "rows": len(jrows), "not_matched": jun}
    rev = revival(deals, lost_rows, closed_all, cfg, as_of, order, idx, ocols, tables["reps"], jrows, (w0, w1), wr,
                  findings, notes, not_assessed)

    if wr["used_n"] is not None and wr["used_n"] < cfg["report_min_closed"]:
        notes.append(f"{wr['used_n']} closed deals in the window: under the {cfg['report_min_closed']} one vendor's "
                     "win/loss report needs (Gong). Read every split as indicative.")
    status_quo = [d["id"] for d in lost_w if d["primary"] == "No decision" and not d["no_decision"]]
    if status_quo:
        notes.append(f"{len(status_quo)} losses carry a no-decision reason without the words \"no decision\" "
                     f"(e.g. status quo): like revops-pipeline-health-forecast, the win rate counts them as ordinary "
                     f"losses, not no-decisions. Rename the reason to \"No decision - ...\" to count them as "
                     "no-decisions.")
    if own_values:
        notes.append("Loss reasons the built-in words don't recognise, kept as their own category (map them with "
                     "reason_map): " + ", ".join(f"{k} ({v})" for k, v in sorted(own_values.items(),
                                                                                key=lambda x: (-x[1], x[0]))[:12]))
    flagged = instruction_like([(inputs["opportunities"]["file"], orows)] +
                               ([(inputs["interviews"]["file"], irows)] if a.interviews else []) +
                               [(inputs[k]["file"], v) for k, v in tables.items() if v] +
                               ([(inputs["job_changes"]["file"], jrows)] if jrows else []))
    sev = {"high": 0, "medium": 1, "review": 2}
    findings.sort(key=lambda f: (sev[f["severity"]], f["id"], f["finding"]))
    return {"as_of": as_of, "window": (w0, w1), "quarters": quarters, "cur_label": cur_label, "ccy": ccy,
            "mixed": mixed, "value_ok": value_ok, "nd_known": nd_known, "wr": wr, "groups": groups,
            "rate_rows": rate_rows, "quality": quality, "reason_rows": reason_rows, "lost_rows": lost_rows,
            "stage_rows": stage_rows, "order": order, "order_src": order_src, "comp": comp, "trend": trend,
            "wins": wins, "cards": cards, "usage": usage, "inter": inter, "revival": rev, "findings": findings, "notes": assumed_first(notes),
            "not_assessed": not_assessed, "inputs": inputs, "instruction_like": flagged,
            "exclusions": dict(sorted(excl.items())), "duplicates": len(dupes), "no_id": no_id,
            "lenses": lenses(closed, deals, wr, cfg), "closed_n": len(closed)}


def loss_quality(lost, cfg, cols, value_ok, ccy, findings):
    n = len(lost)
    q = {"lost": n, "no_decision": sum(1 for d in lost if d["no_decision"]),
         "reason_column": "loss_reason" in cols}
    if not n:
        return q
    if "loss_reason" not in cols:
        q["note"] = "no loss reason column"
        findings.append(finding(
            "WL-LRQ-0", "loss reasons", "high", "The export has no loss reason column: nothing can be learned "
            "about why deals are lost, and no-decisions can't be told apart.", "loss reason quality",
            "lost with a reason / lost", 0.0, "a reason on every loss", "wiki metrics/loss-reason-quality.md "
            "(GitLab requires a reason at closed lost, company)", {"lost": n}))
        return q
    blank = [d for d in lost if d["primary"] == "(blank)"]
    catch = [d for d in lost if d["primary"] in cfg["catch_all_categories"]]
    with_reason = [d for d in lost if d["primary"] != "(blank)"]
    outcome = [d for d in with_reason if d["outcome"]]
    cause = [d for d in with_reason if not d["outcome"] and d["primary"] not in cfg["catch_all_categories"]]
    multi = [d for d in with_reason if d["multi"]]
    nd_reason = [d for d in lost if "No decision" in d["categories"] or d["no_decision"]]
    counts = Counter(d["primary"] for d in with_reason)
    top2 = sum(v for _, v in counts.most_common(2))
    q.update({
        "recorded": len(with_reason), "recorded_share": r4(len(with_reason) / n),
        "blank": len(blank), "catch_all": len(catch), "blank_or_catch_all_share": r4((len(blank) + len(catch)) / n),
        "outcome": len(outcome), "outcome_share": r4(len(outcome) / len(with_reason)) if with_reason else None,
        "cause": len(cause), "cause_share": r4(len(cause) / len(with_reason)) if with_reason else None,
        "multi": len(multi), "multi_share": r4(len(multi) / len(with_reason)) if with_reason else None,
        "no_decision_reason": len(nd_reason),
        "top_two_share": r4(top2 / len(with_reason)) if with_reason else None,
        "top_two": [k for k, _ in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:2]], "top_two_losses": top2})
    share = q["blank_or_catch_all_share"]
    if share >= cfg["catch_all_flag"]:
        findings.append(finding(
            "WL-LRQ-1", "loss reasons", "medium",
            f"{pct(share)} of losses in the window have a blank or catch-all reason ({len(blank)} blank, "
            f"{len(catch)} catch-all such as \"Other\").", "loss reason quality: reason recorded",
            "(blank + catch-all reasons) / lost, deals closed lost in the window", share,
            f"{pct(cfg['catch_all_flag'])} [pack default]",
            "wiki failure-modes/unreliable-loss-reasons.md (signal: most losses coded to a few broad reasons or "
            "\"other\"; Clozd, vendor)", {"blank": [d["id"] for d in blank][:15], "catch_all": [d["id"] for d in catch][:15]}))
    if q["outcome_share"] is not None and q["outcome_share"] >= cfg["outcome_flag"]:
        findings.append(finding(
            "WL-LRQ-2", "loss reasons", "medium",
            f"{pct(q['outcome_share'])} of recorded loss reasons name an outcome (lost to a competitor, went dark), "
            "not a cause: they say what happened, not why.", "loss reason quality: cause, not outcome",
            "lost whose primary reason is an outcome / lost with a reason", q["outcome_share"],
            f"{pct(cfg['outcome_flag'])} [pack default]; one vendor found 44% (Clozd, vendor)",
            "wiki metrics/loss-reason-quality.md", {"outcome_deals": [d["id"] for d in outcome][:15],
                                                    "by_reason": dict(Counter(d["primary"] for d in outcome))}))
    if n >= cfg["min_quality_losses"] and not nd_reason:
        findings.append(finding(
            "WL-LRQ-3", "loss reasons", "high",
            f"None of {n} losses is recorded as no decision. 40-60% of deals end in no decision in one practitioner "
            "account, so the reasons are probably hiding it and the broad win rate can't be computed honestly.",
            "loss reason quality: no decision as its own reason", "lost with a no-decision reason or status / lost",
            0.0, "at least one, once there are 30+ losses [pack default]",
            "wiki failure-modes/unreliable-loss-reasons.md (Dixon and McKenna 2022, practitioner)", {"lost": n}))
    if len(with_reason) >= cfg["min_quality_losses"] and not multi:
        findings.append(finding(
            "WL-LRQ-4", "loss reasons", "review",
            f"Every one of {len(with_reason)} recorded losses carries a single reason. Buyers usually name 4 or 5 "
            "factors; a single picklist value can't hold them.", "loss reason quality: more than one reason",
            "lost with 2+ distinct reason categories / lost with a reason", 0.0,
            "more than none [pack default]", "wiki metrics/loss-reason-quality.md (Clozd, vendor)",
            {"recorded": len(with_reason)}))
    if q["top_two_share"] is not None and len(with_reason) >= cfg["min_quality_losses"] and \
            q["top_two_share"] >= cfg["concentration_flag"]:
        findings.append(finding(
            "WL-LRQ-7", "loss reasons", "review",
            f"Two reasons ({', '.join(q['top_two'])}) hold {pct(q['top_two_share'])} of recorded losses: a few broad "
            "reasons usually mean the picklist is closing records, not explaining them.",
            "loss reason concentration", "the two largest primary reasons / lost with a reason", q["top_two_share"],
            f"{pct(cfg['concentration_flag'])} [pack default]",
            "wiki failure-modes/unreliable-loss-reasons.md (signal: most losses coded to a few broad reasons)",
            {"top_two": q["top_two"]}))
    # written detail on large losses (GitLab: above $25,000)
    if "loss_detail" in cols and "amount" in cols:
        line = cfg["detail_required_above"] or (DETAIL_LINE_USD if ccy in (None, "USD") else None)
        source = ("[set by you]" if cfg["detail_required_above"] else "[company: GitLab, USD 25,000]"
                  + ("" if ccy else "; the data names no currency, read as US dollars"))
        if value_ok and line is None:
            q["detail_note"] = (f"not assessed: no line is set for amounts in {ccy}. GitLab's line is USD 25,000, a US figure, not "
                                f"converted; set detail_required_above to your own amount in {ccy}")
        elif value_ok:
            q["detail_line"] = line
            q["detail_line_text"] = at = amount_text(line, ccy or (None if cfg["detail_required_above"] else "USD"))
            large = [d for d in lost if (d["amount"] or 0) > line]
            no_detail = [d for d in large if not d["loss_detail"].strip()]
            q.update(large_losses=len(large), large_without_detail=len(no_detail),
                     detail_missing_share=r4(len(no_detail) / len(large)) if large else None)
            if large and len(no_detail) / len(large) >= cfg["detail_missing_flag"]:
                findings.append(finding(
                    "WL-LRQ-5", "loss reasons", "medium",
                    f"{nofm(len(no_detail), len(large))} losses above {at} have no "
                    "written detail.", "loss reason quality: required detail",
                    f"losses above {at} with a blank detail / losses above {at}",
                    r4(len(no_detail) / len(large)), f"{pct(cfg['detail_missing_flag'])} [pack default]; the "
                    f"line {at} {source}", "wiki sources/gitlab-handbook-gtm-stages.md",
                    {"deals": [d["id"] for d in no_detail][:15]}))
        else:
            q["detail_note"] = "not assessed: several currencies"
    # stage fit
    checkable = [d for d in lost if d["fit"] in ("fits", "does not fit")]
    bad = [d for d in checkable if d["fit"] == "does not fit"]
    q.update(stage_checkable=len(checkable), stage_mismatch=len(bad),
             stage_mismatch_share=r4(len(bad) / len(checkable)) if checkable else None)
    if checkable and len(bad) / len(checkable) >= cfg["stage_mismatch_flag"]:
        findings.append(finding(
            "WL-LRQ-6", "loss reasons", "medium",
            f"{nofm(len(bad), len(checkable))} losses give a reason that can't apply at the stage they were lost at "
            f"(e.g. price lost in {bad[0]['stage_lost']}, before any proposal).", "reason fits the stage lost at",
            "losses whose reason's earliest stage comes after the stage lost at / losses whose reason has a stage rule",
            r4(len(bad) / len(checkable)), f"{pct(cfg['stage_mismatch_flag'])} [pack default]; earliest stage "
            f"for each reason: {stage_rules(cfg)} [pack default]",
            "pack default reasoning on wiki failure-modes/unreliable-loss-reasons.md (reps pick \"price\" to close "
            "the record)", {"deals": [f"{d['id']} ({d['primary']} at {d['stage_lost']})" for d in bad][:15]}))
    return q


def stage_rules(cfg):
    """The stage rules in words: 'Price from Proposal, Terms and procurement from Negotiation'."""
    return ", ".join(f"{reason} from {stage}" for reason, stage in cfg["stage_fit"].items()) or "none"


def reason_table(lost, cfg):
    n = len(lost)
    by = defaultdict(list)
    for d in lost:
        by[d["primary"]].append(d)
    rows = []
    for c, ds in sorted(by.items(), key=lambda x: (-len(x[1]), x[0])):
        vals = Counter(d["loss_reason"].strip() or "(blank)" for d in ds)
        kind = ("blank" if c == "(blank)" else "catch-all" if c in cfg["catch_all_categories"] else
                "outcome" if c in cfg["outcome_categories"] else
                "cause" if c in CATEGORIES or c in cfg["reason_map"].values() else "not recognised")
        rows.append({"category": c, "kind": kind, "losses": len(ds),
                     "no_decision_status": sum(1 for d in ds if d["no_decision"]),
                     "share": r4(len(ds) / n) if n else None,
                     "values": [f"{k} ({v})" for k, v in sorted(vals.items(), key=lambda x: (-x[1], x[0]))[:6]]})
    return rows


def losses_by_stage(lost, cols):
    """Where losses happen: per segment and type, the stage lost at, losses and no-decisions kept apart."""
    rows = []
    seg_known, type_known = "segment" in cols, "type" in cols
    keys = [("all", "all")]
    if seg_known:
        keys += [(s, "all") for s in sorted({d["segment"] or "(blank)" for d in lost})]
    if type_known:
        keys += [("all", t) for t in sorted({d["type"] or "(blank)" for d in lost})]
    if seg_known and type_known:
        keys += sorted({(d["segment"] or "(blank)", d["type"] or "(blank)") for d in lost})
    for seg, typ in keys:
        ds = [d for d in lost if (seg == "all" or (d["segment"] or "(blank)") == seg)
              and (typ == "all" or (d["type"] or "(blank)") == typ)]
        total_lost = sum(1 for d in ds if not d["no_decision"])
        by = defaultdict(list)
        for d in ds:
            by[d["stage_lost"] or "(not assessed)"].append(d)
        for st, xs in sorted(by.items()):
            ls = [d for d in xs if not d["no_decision"]]
            nds = [d for d in xs if d["no_decision"]]
            top = Counter(d["primary"] for d in ls).most_common()
            top = sorted(top, key=lambda x: (-x[1], x[0]))[:3]
            rows.append({"segment": seg, "type": typ, "stage_lost": st, "lost": len(ls), "no_decision": len(nds),
                         "share_of_lost": r4(len(ls) / total_lost) if total_lost else None,
                         "top_reasons": [f"{k} ({v})" for k, v in top]})
    return rows


def competitors(closed, closed_all, deals, lost_w, won_w, wr, cfg, nd_known, value_ok, quarters, as_of, findings,
                cols):
    out = {"known": "competitor" in cols}
    if "competitor" not in cols:
        return out
    for d in closed:
        if "comps" not in d:
            d["comps"], d["comp_unnamed"] = competitor_names(d["competitor"], cfg)
    competitive = [d for d in closed if d["comps"] or d["comp_unnamed"]]
    none = [d for d in closed if not (d["comps"] or d["comp_unnamed"])]
    wc, wn = win_rates(competitive, cfg, nd_known, value_ok), win_rates(none, cfg, nd_known, value_ok)
    p = two_proportion_p(wc["won"], wc["used_n"] or 0, wn["won"], wn["used_n"] or 0)
    tested = (wc["used_n"] or 0) >= cfg["competitor_min_n"] and (wn["used_n"] or 0) >= cfg["competitor_min_n"]
    out["competitive"], out["no_competitor"] = wc, wn
    out["competitive_vs_none"] = {"p": r4(p), "tested": tested,
                                  "verdict": ("not tested: too few" if not tested else
                                              "different" if p is not None and p < cfg["alpha"] else
                                              "no clear difference")}
    # fill bias: competitor recorded mainly on losses
    lost_only = [d for d in closed if d["status"] == "lost" and not d["no_decision"]]
    won = [d for d in closed if d["status"] == "won"]
    lf = sum(1 for d in lost_only if d["comps"] or d["comp_unnamed"])
    wf = sum(1 for d in won if d["comps"] or d["comp_unnamed"])
    ls, ws = (lf / len(lost_only) if lost_only else None), (wf / len(won) if won else None)
    ratio = (ls / ws if ws else (math.inf if ls else None)) if ls is not None and ws is not None else None
    out["fill"] = {"lost_with_competitor": nofm(lf, len(lost_only)), "won_with_competitor": nofm(wf, len(won)),
                   "lost_share": r4(ls), "won_share": r4(ws),
                   "ratio": None if ratio is None else ("inf" if ratio == math.inf else r4(ratio))}
    out["fill_bias"] = bool(ratio is not None and len(lost_only) >= cfg["fill_min_n"] and len(won) >= cfg["fill_min_n"]
                            and ratio >= cfg["competitor_fill_ratio"])
    if out["fill_bias"]:
        findings.append(finding(
            "WL-CMP-1", "competitors", "medium",
            f"The competitor is recorded on {pct(ls)} of losses but {pct(ws)} of wins: reps fill it mainly when they "
            "lose, so every competitive win rate here reads low and the competitive vs no-competitor gap is "
            "overstated.", "competitor field fill by outcome",
            "(lost with a competitor / lost) / (won with a competitor / won), narrow losses, window",
            out["fill"]["ratio"], f"{cfg['competitor_fill_ratio']}x [pack default]",
            "wiki metrics/competitive-win-rate.md (pitfall: competitor recorded only on losses)",
            out["fill"]))
    # lost to a competitor with none named
    unnamed = [d for d in lost_w if "Competitor" in d["categories"] and not d["comps"]]
    out["competitor_reason_unnamed"] = [d["id"] for d in unnamed]
    if unnamed:
        findings.append(finding(
            "WL-CMP-2", "competitors", "review",
            f"{len(unnamed)} losses give a competitor as the reason but name no competitor.",
            "competitor named on competitive losses", "lost with a competitor reason and a blank or unnamed "
            "competitor", len(unnamed), "none [company: GitLab requires the competitor when lost to one]",
            "wiki sources/gitlab-handbook-gtm-stages.md; wiki failure-modes/unreliable-loss-reasons.md",
            {"deals": [d["id"] for d in unnamed][:15]}))
    # per competitor, over the window, with a recent vs earlier split for the battlecard check
    k_recent = cfg["battlecard_recent_quarters"]
    recent_q = {q[0] for q in quarters[-k_recent:]}
    by = defaultdict(list)
    display = {}
    for d in closed:
        for c in d["comps"]:
            key = comp_key(c)
            display.setdefault(key, c)
            by[key].append(d)
    # deals carrying the competitor from the start of the recent quarters to the as-of date (open ones too)
    recent_start = quarters[-k_recent][1]
    seen_recent, open_recent = Counter(), Counter()
    for d in deals:
        when = d["close"] if d["status"] in ("won", "lost") else (d["created"] or d["close"])
        if d["status"] == "excluded" or not when or not recent_start <= when <= as_of:
            continue
        cs, _ = competitor_names(d["competitor"], cfg)
        for c in cs:
            display.setdefault(comp_key(c), c)
            seen_recent[comp_key(c)] += 1
            open_recent[comp_key(c)] += d["status"] not in ("won", "lost")
    rows = []
    # with the competitor filled mainly on losses every competitive rate reads low, so a competitor is compared
    # with all competitive deals instead of the overall rate
    overall = wc["used_count"] if out["fill_bias"] else wr["used_count"]
    ref_name = "the rate on all competitive deals" if out["fill_bias"] else "the overall win rate"
    for key in sorted(set(by) | set(seen_recent), key=lambda k: (-len(by.get(k, [])), display[k].lower())):
        ds = by.get(key, [])
        w = win_rates(ds, cfg, nd_known, value_ok)
        shown = (w["used_n"] or 0) >= cfg["competitor_min_n"]
        rec = [d for d in ds if d["quarter"] in recent_q]
        ear = [d for d in ds if d["quarter"] not in recent_q]
        xr, nr = used_pair(rec, nd_known, cfg)
        xe, ne = used_pair(ear, nd_known, cfg)
        rr, re_ = (xr / nr if nr else None), (xe / ne if ne else None)
        if nr < cfg["competitor_min_n"] or ne < cfg["competitor_min_n"]:
            trend = "not tested: too few"
            pt = None
        else:
            pt = two_proportion_p(xr, nr, xe, ne)
            drop = re_ - rr
            trend = ("fell" if drop >= cfg["battlecard_drop_points"] and pt < cfg["alpha"] else
                     "lower, not significant" if drop > 0 else "steady or up")
        below = bool(shown and overall is not None and w["used_high"] is not None and w["used_high"] < overall)
        rows.append({"competitor": display[key], "key": key, "closed": w["used_n"] or 0, "won": w["won"],
                     "lost": w["lost"], "no_decision": w["no_decision"], "win_rate": w["used_count"] if shown else None,
                     "low": w["used_low"] if shown else None, "high": w["used_high"] if shown else None,
                     "narrow": w["narrow"] if shown else None, "broad": w["broad"] if shown else None,
                     "shown": "yes" if shown else f"too few (under {cfg['competitor_min_n']})",
                     "small_sample": w["used_small_sample"], "below_overall": below,
                     "earlier_rate": r4(re_), "earlier_n": ne, "recent_rate": r4(rr), "recent_n": nr,
                     "trend_p": r4(pt), "trend": trend, "deals_recent": seen_recent.get(key, 0),
                     "deals_recent_open": open_recent.get(key, 0)})
        if below:
            findings.append(finding(
                "WL-CMP-3", "competitors", "medium",
                f"Against {display[key]} the win rate is {pct(w['used_count'])} (95% interval "
                f"{ci_txt(w['used_low'], w['used_high'])}, n={w['used_n']}), wholly below {ref_name} "
                f"({pct(overall)}).", "competitive win rate", DEF_WIN.replace("deals closed", "deals with this "
                                                                             "competitor recorded, closed"),
                w["used_count"], f"the 95% interval's upper end below {ref_name}, with "
                f"{cfg['competitor_min_n']}+ deals [pack default]", "wiki metrics/competitive-win-rate.md",
                {"won": w["won"], "lost": w["lost"], "no_decision": w["no_decision"], "n": w["used_n"]}))
    out["rows"] = rows
    out["recent_quarters"] = sorted(recent_q)
    return out


def amount_text(x, ccy):
    """One way to print an amount in the report: "$25,000", "SEK 25,000", or the bare number with no currency."""
    sign = {"USD": "$", "EUR": "€", "GBP": "£"}.get(ccy or "")
    return f"{sign}{x:,.0f}" if sign else f"{ccy + ' ' if ccy else ''}{x:,.0f}"


def reason_trend(lost, quarters, cfg, findings):
    labels = [q[0] for q in quarters]
    per_q = {lab: [d for d in lost if d["quarter"] == lab] for lab in labels}
    cats = sorted({d["primary"] for d in lost})
    rows = []
    for lab in labels:
        n = len(per_q[lab])
        c = Counter(d["primary"] for d in per_q[lab])
        for cat in cats:
            rows.append({"quarter": lab, "category": cat, "losses": c.get(cat, 0), "quarter_losses": n,
                         "share": r4(c.get(cat, 0) / n) if n else None})
    shifts = []
    for a_lab, b_lab in zip(labels, labels[1:]):
        na, nb = len(per_q[a_lab]), len(per_q[b_lab])
        ca, cb = Counter(d["primary"] for d in per_q[a_lab]), Counter(d["primary"] for d in per_q[b_lab])
        small = na < cfg["trend_min_losses"] or nb < cfg["trend_min_losses"]
        for cat in cats:
            xa, xb = ca.get(cat, 0), cb.get(cat, 0)
            sa, sb = (xa / na if na else None), (xb / nb if nb else None)
            if sa is None or sb is None:
                continue
            diff = sb - sa
            if abs(diff) < cfg["shift_min_points"]:
                continue
            p = None if small else two_proportion_p(xb, nb, xa, na)   # not tested: no p-value to misread
            status = ("small sample: not tested" if small else
                      "shift" if p is not None and p < cfg["alpha"] else "no clear change")
            shifts.append({"from": a_lab, "to": b_lab, "category": cat, "from_share": r4(sa), "to_share": r4(sb),
                           "from_losses": nofm(xa, na), "to_losses": nofm(xb, nb), "p": r4(p), "status": status})
            if status == "shift":
                findings.append(finding(
                    "WL-TRD-1", "reasons over time", "medium",
                    f"{cat} moved from {pct(sa)} of losses in {a_lab} to {pct(sb)} in {b_lab} "
                    f"({nofm(xa, na)} to {nofm(xb, nb)}, p{p_fmt(p)}). Check what changed before acting on it: a new "
                    "picklist, a price change, a competitor, or reps' habits.", "loss reason share by quarter",
                    "lost with this primary reason / lost, per fiscal quarter", r4(diff),
                    f"{pct(cfg['shift_min_points'])} change and p < {cfg['alpha']}, each quarter with "
                    f"{cfg['trend_min_losses']}+ losses [pack default]",
                    "wiki connective/pipeline-management.md (review results each quarter); two-proportion z-test "
                    "[research]", {"from": a_lab, "to": b_lab}))
    return {"rows": rows, "shifts": shifts,
            "quarter_losses": {lab: len(per_q[lab]) for lab in labels}}


def win_reasons(won, cols, cfg, findings):
    out = {"known": "win_reason" in cols, "won": len(won)}
    if "win_reason" not in cols or not won:
        return out
    blank = [d for d in won if not d["win_reason"].strip()]
    out["blank"] = len(blank)
    out["blank_share"] = r4(len(blank) / len(won))
    c = Counter()
    by_comp = defaultdict(Counter)
    for d in won:
        for p in reason_parts(d["win_reason"], ""):
            k = p.strip()
            c[k] += 1
            for comp_name in d.get("comps") or []:
                by_comp[comp_name][k] += 1
    out["rows"] = [{"competitor": "all", "win_reason": k, "wins": v, "share_of_won": r4(v / len(won))}
                   for k, v in sorted(c.items(), key=lambda x: (-x[1], x[0].lower()))]
    for comp_name in sorted(by_comp, key=str.lower):
        tot = sum(1 for d in won if comp_name in (d.get("comps") or []))
        out["rows"] += [{"competitor": comp_name, "win_reason": k, "wins": v, "share_of_won": r4(v / tot)}
                        for k, v in sorted(by_comp[comp_name].items(), key=lambda x: (-x[1], x[0].lower()))]
    if out["blank_share"] >= cfg["win_reason_missing_flag"]:
        findings.append(finding(
            "WL-WIN-1", "why we win", "review",
            f"{nofm(len(blank), len(won))} won deals in the window have no win reason, so battlecards and messaging "
            "can't be built from what actually wins.", "win reason recorded", "won with a blank win reason / won",
            out["blank_share"], f"{pct(cfg['win_reason_missing_flag'])} [pack default]",
            "wiki connective/pipeline-management.md (closed won needs a win reason; GitLab, company); "
            "wiki connective/enablement-playbooks.md (battlecards from won-deal evidence, operator)",
            {"deals": [d["id"] for d in blank][:15]}))
    return out


def fall_words(row):
    """What the two win rates allow saying: only a tested, steady rate is 'not falling'."""
    n = f"earlier n={row.get('earlier_n', 0)}, recent n={row.get('recent_n', 0)}"
    if str(row["trend"]).startswith("not tested"):
        return f"too few deals to call it falling or steady ({n})"
    if row["trend"] == "lower, not significant":
        return f"rate lower, within chance ({n})"
    return "rate not falling"


def cards_why(out):
    return ", ".join(f"{c} ({out['unowned_or_old_why'][c]})" for c in out["unowned_or_old"])


def battlecards(rows, comp, cfg, as_of, findings, notes):
    vals = [r.get(f) for r in rows for f in ("updated", "next_review") if r.get(f)]
    day_first = file_order(vals, "battlecards", notes)
    cards = {}
    for r in rows:
        key = comp_key(r.get("competitor"))
        if not key:
            continue
        upd = to_date(r.get("updated"), day_first)
        nxt = to_date(r.get("next_review"), day_first)
        age = (as_of - upd).days if upd else None
        why = [x for x in (
            "no update date" if age is None else f"updated {age} days ago, over the {cfg['battlecard_max_age_days']}-day limit"
            if age > cfg["battlecard_max_age_days"] else "",
            "" if r.get("owner", "").strip() else "no owner",
            f"review was due {nxt.isoformat()}" if nxt and nxt < as_of else "") if x]
        cards[key] = {"competitor": r.get("competitor"), "why": why, "updated": upd.isoformat() if upd else "",
                      "age_days": age, "owner": r.get("owner", ""), "next_review": nxt.isoformat() if nxt else "",
                      "old": age is None or age > cfg["battlecard_max_age_days"],
                      "review_overdue": bool(nxt and nxt < as_of)}
    out = {"cards": cards, "stale_falling": [], "missing": [], "unowned_or_old": [], "unowned_or_old_why": {}}
    comp_rows = {r["key"]: r for r in comp.get("rows", [])}
    for key, row in comp_rows.items():
        card = cards.get(key)
        row["battlecard_updated"] = card["updated"] if card else ""
        row["battlecard_age_days"] = card["age_days"] if card else None
        if card is None:
            status = "no battlecard"
            if row["deals_recent"] >= cfg["battlecard_min_deals"]:
                out["missing"].append(row["competitor"])
                findings.append(finding(
                    "WL-BC-2", "battlecards", "medium",
                    f"{row['competitor']} is on {row['deals_recent']} deals since {comp['recent_quarters'][0]} "
                    f"({row['deals_recent'] - row['deals_recent_open']} closed, {row['deals_recent_open']} open) and "
                    "has no battlecard." + (f" The Competitors table's recent n ({row['recent_n']}) counts only deals "
                                            "closed in the window." if row["deals_recent"] > row["recent_n"] else ""), "battlecard coverage", "competitors on deals in the last two quarters with "
                    "no battlecard", row["deals_recent"], f"{cfg['battlecard_min_deals']}+ deals [pack default]",
                    "wiki failure-modes/stale-playbooks-and-battlecards.md (how to check: compare the battlecard list "
                    "with competitors on deals in the last two quarters)", {"deals_recent": row["deals_recent"]}))
        elif row["trend"] == "fell" and card["old"]:
            age_txt = "" if card["age_days"] is None else f" ({card['age_days']} days ago)"
            status = "stale: rate fell, card old"
            out["stale_falling"].append(row["competitor"])
            findings.append(finding(
                "WL-BC-1", "battlecards", "medium",
                f"Against {row['competitor']} the win rate fell from {pct(row['earlier_rate'])} (n={row['earlier_n']}) "
                f"to {pct(row['recent_rate'])} (n={row['recent_n']}) while its battlecard was last updated "
                f"{card['updated'] or 'never'}{age_txt}. "
                "A hint to refresh it from recent deals, not proof the card caused the fall.",
                "competitive win rate trend vs battlecard age",
                "used win rate against the competitor, last quarters vs the earlier quarters of the window; days "
                "since the card was updated", {"earlier": row["earlier_rate"], "recent": row["recent_rate"],
                                               "card_age_days": card["age_days"]},
                f"fall of {pct(cfg['battlecard_drop_points'])}+ with p < {cfg['alpha']}, {cfg['competitor_min_n']}+ "
                f"deals in each part, card older than {cfg['battlecard_max_age_days']} days [pack default]",
                "wiki failure-modes/stale-playbooks-and-battlecards.md (competitive win rate as a trend, correlation "
                "only; Crayon, vendor)", {"p": row["trend_p"], "owner": card["owner"]}))
        elif row["trend"] == "fell":
            status = "rate fell; card recent"
        elif card["old"]:
            status = "card old; " + fall_words(row)
        else:
            status = "card recent"
        if card:
            extra = [w for w in card["why"] if not w.startswith(("updated ", "no update date"))]
            status = "; ".join([status] + extra) if extra else "current" if status == "card recent" else status
        row["battlecard_status"] = status
    for key, card in sorted(cards.items()):
        if card["old"] or not card["owner"].strip() or card["review_overdue"]:
            out["unowned_or_old"].append(card["competitor"])
            out["unowned_or_old_why"][card["competitor"]] = "; ".join(card["why"])
        if key not in comp_rows:
            comp.setdefault("rows", []).append({
                "competitor": card["competitor"], "key": key, "closed": 0, "won": 0, "lost": 0, "no_decision": 0,
                "shown": f"too few (under {cfg['competitor_min_n']})", "trend": "not tested: too few",
                "deals_recent": 0, "battlecard_updated": card["updated"], "battlecard_age_days": card["age_days"],
                "battlecard_status": "card for a competitor on no deal in the window"})
    if out["unowned_or_old"]:
        findings.append(finding(
            "WL-BC-3", "battlecards", "review",
            f"{len(out['unowned_or_old'])} battlecard(s) need an update, an owner or a review: {cards_why(out)}.",
            "battlecard owner and review date", "cards with no owner, no update date, an update older than the age "
            "limit or a passed review date", len(out["unowned_or_old"]),
            f"{cfg['battlecard_max_age_days']} days [pack default]",
            "wiki failure-modes/stale-playbooks-and-battlecards.md (fix: an owner and a review date for every page)",
            {"cards": out["unowned_or_old"]}))
    return out


# ---------------------------------------------------------------- enablement content use

NOT_LIVE = re.compile(r"\b(retired|archived?|draft|deleted|deprecated|unpublished|inactive|offline|expired|withdrawn|obsolete|"
                      r"(not|never|no longer)( yet)? (live|published|active|current|in use))\b")
USAGE_COLS = ["measure", "group", "period", "used", "base", "share", "low", "high", "small_sample", "competitive_win_rate",
              "competitive_win_rate_n", "status"]
USAGE_LIMITS = ["pasted copies, content in other tools and answers from AI agents never register as opens, so this undercounts use",
                "use beside a win rate is a question to ask, not proof that the content changed the rate",
                "only a page's present status is known, so a page retired since then counts as never available"]


def person_key(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def day_texts(rows, field):
    """Cells of a date column with the clock dropped from numeric timestamps."""
    return [re.split(r"[T ,]", r.get(field, ""))[0] if re.match(r"\d+[-/.]\d", r.get(field, "")) else r.get(field, "") for r in rows]


JOIN_MIN = 0.9      # [pack default, as revops-pipeline-health-forecast] under this share matched, the files don't join


def written_as(key):
    """How a person is written: an email, an ID (digits, no space) or a name."""
    return "email" if "@" in key else "ID" if re.search(r"\d", key) and " " not in key else "name"


def same_record(ids):
    """Reads an ID written the other way: Salesforce gives one record a 15-character ID (reports) and an 18-character one
    (the same 15 plus a check suffix: API and data loaders). Nothing shorter is folded."""
    short = defaultdict(set)
    for i in ids:
        if re.fullmatch(r"[A-Za-z0-9]{18}", i):
            short[i[:15]].add(i)

    def find(i):
        if i in ids:
            return i
        if re.fullmatch(r"[A-Za-z0-9]{18}", i) and i[:15] in ids:
            return i[:15]
        return next(iter(short[i])) if len(i) == 15 and len(short.get(i, ())) == 1 else None
    return find


def content_usage(lib, opens, reps, deals, comp, quarters, as_of, cfg, notes, all_ids=()):
    """Deal-level use, library coverage and rep reach [wiki: enablement-content-usage]."""
    out = {"status": "", "rows": [], "excluded_opens": {}, "limits": USAGE_LIMITS}
    if lib is None or opens is None:
        return {**out, "status": "not assessed: " + absent("--content", absent(
            "--content-opens", "needs --content (the live pages) and --content-opens (who opened what, when, on which "
                               "opportunity)"))}
    first = file_order(day_texts(lib, "published"), "content library", notes)
    pages = {}
    for x, text in zip(lib, day_texts(lib, "published")):
        k = person_key(x.get("content"))
        if k and k not in pages:
            pages[k] = {"id": x["content"].strip(), "live": not NOT_LIVE.search(_text(x.get("status"))), "owner": person_key(x.get("owner")),
                        "comps": {comp_key(n) for n in competitor_names(x.get("competitor"), cfg)[0]},
                        "published": to_date(text, first)}
    staff, people = {person_key(x) for x in cfg["enablement_people"]}, {}
    if reps:
        texts = day_texts(reps, "start"), day_texts(reps, "end")
        first = file_order(texts[0] + texts[1], "reps", notes)
        for x, s, e in zip(reps, *texts):
            k = person_key(x.get("person"))
            if re.search(r"\benablement\b", _text(x.get("role"))):
                staff.add(k)
            elif k and k not in people:
                people[k] = {"start": to_date(s, first), "end": to_date(e, first), "left": bool(e)}
        for k in staff:
            people.pop(k, None)
    first = file_order(day_texts(opens, "date"), "content opens", notes)
    skip, good, seen = Counter(), [], set()
    for x, text in zip(opens, day_texts(opens, "date")):
        c, who, d = person_key(x.get("content")), person_key(x.get("person")), to_date(text, first)
        deal = x.get("deal", "").strip()
        if d is None or not who or d > as_of:
            skip["no readable date or person, or after the as-of date"] += 1
        elif c not in pages:
            skip["page not in the library"] += 1
        elif who in staff:
            skip["by enablement staff"] += 1
        elif who == pages[c]["owner"]:
            skip["by the page's owner"] += 1
        elif (c, who, d, deal) not in seen:
            seen.add((c, who, d, deal))
            good.append({"page": c, "who": who, "date": d, "deal": deal})
    distinct = {(g["page"], g["who"], g["date"]) for g in good}
    counted = sum(1 for x in opens) - sum(skip.values())
    skip["repeat by one person in a day"] = counted - len(distinct)
    out["excluded_opens"] = {k: v for k, v in sorted(skip.items()) if v}
    out["opens_counted"] = len(distinct)
    dates = [g["date"] for g in good]
    if not dates:
        return {**out, "status": "not assessed: no usable open in the opens file"}
    log = min(d for d in (to_date(x, first) for x in day_texts(opens, "date")) if d)
    out["log_starts"] = log.isoformat()
    small = cfg["small_sample_n"]

    def add(measure, group, period, used, base, why="", **kw):
        w = wilson(used, base) if base else None
        row = {"measure": measure, "group": group, "period": period, "used": "" if why else used, "base": "" if why else base,
               "share": None if why or not base else r4(used / base), "low": r4(w[0]) if w and not why else None,
               "high": r4(w[1]) if w and not why else None, "small_sample": "" if why or not base else base < small,
               "status": f"not assessed: {why}" if why else "assessed" if base else "not assessed: nothing to count", **kw}
        out["rows"].append(row)

    # deal-level use: closed deals with a page for a recorded competitor available
    used_by, find = defaultdict(set), same_record(set(all_ids) | {d["id"] for d in deals})
    named = [(g, find(g["deal"])) for g in good if g["deal"]]
    for g, i in named:
        if i and (not people or g["who"] in people):
            used_by[i].add((g["page"], g["date"]))
    out["opens_matched"] = {"deals": nofm(sum(1 for _, i in named if i), len(named)),
                            "reps": nofm(sum(1 for g in good if g["who"] in people), len(good)) if people else ""}
    hit, forms = sum(1 for _, i in named if i), {written_as(k) for k in people}
    strangers = [g for g in good if people and g["who"] not in people and written_as(g["who"]) not in forms]
    unknown = (f"{len(strangers)} of {len(good)} opens are by a person written as an {written_as(strangers[0]['who'])}, which the reps "
               "file doesn't use" if strangers and len(strangers) > (1 - JOIN_MIN) * len(good) else "").replace("an name", "a name")
    if not named:
        add("deal-level use", "all", "", 0, 0, "no open names an opportunity; page views alone can't show it")
    elif not any(i for _, i in named):
        add("deal-level use", "all", "", 0, 0, "no open names an opportunity in the deals file (IDs written another way?)")
    elif hit < JOIN_MIN * len(named):
        add("deal-level use", "all", "", 0, 0, f"only {hit} of {len(named)} opens that name an opportunity match one in the deals "
            "file (IDs written another way?)")
    elif people and not any(g["who"] in people for g in good):
        add("deal-level use", "all", "", 0, 0, "no person in the opens file matches the reps file (names against emails?)")
    elif unknown:
        add("deal-level use", "all", "", 0, 0, unknown)
    else:
        base = []
        for d in deals:
            names = {comp_key(n): n for n in competitor_names(d["competitor"], cfg)[0]}
            for k, n in names.items():
                have = [c for c, pg in pages.items() if pg["live"] and k in pg["comps"]
                        and (pg["published"] is None or pg["published"] <= d["close"])]
                if have:
                    base.append((d, k, n, any(c in have and day <= d["close"] for c, day in used_by.get(d["id"], ()))))
        rate_of = {x["key"]: x for x in comp.get("rows", [])}
        span = f"{quarters[0][0]} to {quarters[-1][0]}"
        for label, a, b in [(span, quarters[0][1], quarters[-1][2])] + list(quarters):
            whole = label == span
            if log > a:
                add("deal-level use", "all", label, 0, 0, f"the opens file starts on {log.isoformat()}, after this period")
                continue
            part = [x for x in base if a <= x[0]["close"] <= b]
            ids = {x[0]["id"] for x in part}
            add("deal-level use", "all", label, len({x[0]["id"] for x in part if x[3]}), len(ids))
            for k in sorted({x[1] for x in part}) if whole else []:
                mine = [x for x in part if x[1] == k]
                c = rate_of.get(k) or {}
                add("deal-level use", c.get("competitor") or mine[0][2], label, sum(x[3] for x in mine), len(mine),
                    competitive_win_rate=c.get("win_rate"), competitive_win_rate_n=c.get("closed"))
    # library coverage: the last two full quarters
    two = quarters[-2:]
    a, b, label = two[0][1], two[-1][2], f"{two[0][0]} to {two[-1][0]}"
    lost = skip["page not in the library"]
    astray = f"{lost} of {len(opens)} opens name a page that isn't in the library (IDs written another way?)" if 2 * lost > len(opens) else ""
    live = {c for c, pg in pages.items() if pg["live"] and (pg["published"] is None or pg["published"] <= b)}
    opened = {g["page"] for g in good if a <= g["date"] <= b}
    add("library coverage", "all live pages", label, len(live & opened), len(live),
        f"the opens file starts on {log.isoformat()}, after this period" if log > a else astray)
    out["never_opened"] = [] if log > a or astray else sorted(pages[c]["id"] for c in live - opened)
    # rep reach: the last full month
    last = as_of.replace(day=1) - dt.timedelta(days=1)
    a, label = last.replace(day=1), last.strftime("%Y-%m")
    active = {k: v for k, v in people.items() if not (v["start"] and v["start"] > last)
              and not (v["left"] and (v["end"] is None or v["end"] <= last))}
    who = {g["who"] for g in good if a <= g["date"] <= last}
    why = (absent("--reps", "needs --reps (person, start_date, end_date)") if not people else
           f"the opens file starts on {log.isoformat()}, after this period" if log > a else
           "no person in the opens file matches the reps file" if not {g["who"] for g in good} & set(people) else unknown)
    add("rep reach", "all", label, len(who & set(active)), len(active), why)
    if not why:
        edges = cfg["tenure_bands_months"]
        names = [f"under {edges[0]} months"] + [f"{x} to {y} months" for x, y in zip(edges, edges[1:])] + \
                [f"{edges[-1]} months or more", "start date not given"]
        band = defaultdict(set)
        for k, v in active.items():
            i = len(edges) + 1 if v["start"] is None else sum(add_months(v["start"], e) <= last for e in edges)
            band[names[i]].add(k)
        for n in names:
            if band[n]:
                add("rep reach", n, label, len(who & band[n]), len(band[n]))
    out["status"] = "assessed" if any(x["status"] == "assessed" for x in out["rows"]) else out["rows"][0]["status"]
    return out


def content_usage_md(cu):
    L = ["", "## Enablement content use", ""]
    if not cu["rows"]:
        return L + [cu["status"][0].upper() + cu["status"][1:] + "."]
    L += ["Deal-level use = closed deals where a rep opened a page for the competitor on the deal, by the close date / closed "
          "deals with such a page. Coverage = live pages opened in the last two full quarters. Reach = active reps who opened "
          "anything in the last full month.", "",
          "| Measure | Group | Period | Used | Share | Win rate vs them |", "|---|---|---|---|---|---|"]
    for r in cu["rows"]:
        share = r["status"] if r["share"] is None else \
            f"{pct(r['share'])} ({ci_txt(r['low'], r['high'])}{'; small sample' if r['small_sample'] else ''})"
        n, rate = r.get("competitive_win_rate_n"), r.get("competitive_win_rate")
        beside = "-" if n is None else f"{pct(rate)} (n={n})" if rate is not None else f"too few (n={n})"
        L.append(f"| {r['measure']} | {fmt_cell(r['group'])} | {r['period'] or '-'} | "
                 f"{'-' if r['base'] == '' else nofm(r['used'], r['base'])} | {share} | {beside} |")
    m = cu.get("opens_matched") or {}
    if m:
        L += ["", f"Opens that name a deal in the deals file: {m['deals']} of those naming a deal."
              + (f" Opens by a person in the reps file: {m['reps']}; the rest don't count as use." if m["reps"] else "")]
    if cu["excluded_opens"]:
        L += ["", "Opens left out: " + ", ".join(f"{v} {k}" for k, v in cu["excluded_opens"].items()) + "."]
    if cu.get("never_opened"):
        x = cu["never_opened"]
        L += ["", f"Live pages nobody opened in that time ({len(x)}): {', '.join(fmt_cell(y) for y in x[:15])}"
              + (", ..." if len(x) > 15 else "") + "."]
    return L + ["", "Limits: " + "; ".join(cu["limits"]) + "."]


def interviews(rows, cols, closed_by_id, all_ids, cfg, findings, notes):
    """Buyer interviews and surveys give the truth rate; call excerpts are the seller's side and are reported
    apart. The CRM reason is never changed: both are kept."""
    out_rows, unknown = [], []
    for r in rows:
        oid = r.get("id", "")
        d = closed_by_id.get(oid)
        if d is None:
            if oid not in all_ids:
                unknown.append(oid)
            continue
        src = _text(r.get("source"))
        if not src:
            src = "call" if (r.get("call") or ("excerpt" in cols and "reason" not in cols)) else "interview"
        kind = "call" if re.search(r"call|transcript|recording|meeting", src) else "buyer"
        how = "stated"
        cat, h = categorise(r.get("reason"), cfg) if r.get("reason") else ("(blank)", "blank")
        if cat == "(blank)" and r.get("excerpt"):
            cat, h = categorise(r.get("excerpt"), cfg)
            how = "keyword reading of the excerpt: confirm" if h != "own" else "excerpt not recognised"
            if h == "own":
                cat = "(not read)"
        # call-notes objection categories
        cat = {"competitor/vendor": "Competitor", "authority": "Champion or buyer access", "need": "No need",
               "trust": "Trust"}.get(_text(cat), cat)
        bcomps, _ = competitor_names(r.get("competitor"), cfg)
        crm_cats = d.get("categories") or []
        row = {"opportunity_id": oid, "outcome": d["status"], "source": kind, "source_value": r.get("source", ""),
               "buyer_reason": r.get("reason", ""), "buyer_category": cat, "how_read": how,
               "crm_reason": d["loss_reason"] if d["status"] == "lost" else d["win_reason"],
               "crm_categories": crm_cats, "buyer_competitor": "; ".join(bcomps),
               "crm_competitor": d["competitor"]}
        if d["status"] == "lost":
            if not crm_cats or crm_cats == ["(blank)"]:
                row["agreement"] = "CRM blank"
            elif cat in ("(blank)", "(not read)"):
                row["agreement"] = "buyer reason not read"
            else:
                row["agreement"] = "match" if cat in crm_cats else "differs"
            row["competitor_said_no_decision"] = ("Competitor" in crm_cats[:1] and cat == "No decision")
            if bcomps and d.get("comps"):
                row["competitor_agreement"] = ("match" if {comp_key(x) for x in bcomps} &
                                               {comp_key(x) for x in d["comps"]} else "differs")
        else:
            row["agreement"] = "won deal (not compared)"
        out_rows.append(row)
    if unknown:
        notes.append(f"{len(unknown)} interview rows name an opportunity not in the export: "
                     f"{', '.join(sorted(set(unknown))[:8])}.")

    def agree(kind):
        xs = [r for r in out_rows if r["source"] == kind and r["agreement"] in ("match", "differs")]
        m = sum(1 for r in xs if r["agreement"] == "match")
        w = wilson(m, len(xs))
        return {"compared": len(xs), "match": m, "rate": r4(m / len(xs)) if xs else None,
                "low": r4(w[0]) if w else None, "high": r4(w[1]) if w else None}

    buyer, call = agree("buyer"), agree("call")
    nd = [r for r in out_rows if r.get("competitor_said_no_decision") and r["source"] == "buyer"]
    comp_cmp = [r for r in out_rows if r.get("competitor_agreement") and r["source"] == "buyer"]
    res = {"rows": out_rows, "truth_rate": buyer, "call_agreement": call,
           "buyer_interviews": sum(1 for r in out_rows if r["source"] == "buyer"),
           "call_excerpts": sum(1 for r in out_rows if r["source"] == "call"),
           "crm_blank": sum(1 for r in out_rows if r["agreement"] == "CRM blank"),
           "competitor_said_no_decision": [r["opportunity_id"] for r in nd],
           "competitor_match": nofm(sum(1 for r in comp_cmp if r["competitor_agreement"] == "match"), len(comp_cmp)),
           "indicative": buyer["compared"] < cfg["interview_min"]}
    if buyer["compared"] >= cfg["truth_min_n"] and buyer["rate"] < cfg["truth_rate_flag"]:
        findings.append(finding(
            "WL-INT-1", "interviews", "medium",
            f"Buyers confirmed the CRM loss reason in {nofm(buyer['match'], buyer['compared'])} interviewed losses "
            f"({pct(buyer['rate'])}, 95% interval {ci_txt(buyer['low'], buyer['high'])})"
            f"{'; fewer than ' + str(cfg['interview_min']) + ' interviews, so indicative' if res['indicative'] else ''}"
            ". Read the CRM loss reasons as the reps' view, not the buyers'.", "loss reason quality: truth rate",
            "buyer interviews or surveys whose main reason's category is among the CRM reason's categories / "
            "interviewed losses with a CRM reason", buyer["rate"],
            f"{pct(cfg['truth_rate_flag'])} [pack default]; vendors report 15% agreement (Clozd) and 50-70% "
            "disagreement (Corporate Visions)",
            "wiki metrics/loss-reason-quality.md (truth rate, Corporate Visions, vendor)",
            {"differs": [r["opportunity_id"] for r in out_rows if r["agreement"] == "differs" and
                         r["source"] == "buyer"][:15]}))
    if nd:
        findings.append(finding(
            "WL-INT-2", "interviews", "medium",
            f"{len(nd)} losses recorded as lost to a competitor were, to the buyer, no decision. They inflate "
            "competitive losses and hide no-decisions from the broad win rate.",
            "competitive losses that were no decision", "interviewed losses with a CRM competitor reason where the "
            "buyer's main reason is no decision", len(nd), "any [vendor: Corporate Visions found 24%]",
            "wiki connective/pipeline-management.md (Corporate Visions, vendor)",
            {"deals": res["competitor_said_no_decision"]}))
    return res


# ---------------------------------------------------------------- lost deals to revisit (read-only)

TRUTHY = {"yes", "true", "1", "y", "x"}
MONTH_DAYS = 365.25 / 12
REVIVAL_SRC = ("wiki metrics/lost-deal-return-rate.md and wiki templates/lost-deal-revisit-rules.md (GitLab: a follow-up time "
               "set at closed lost, and a new opportunity when a lost buyer returns, company); wiki "
               "failure-modes/lost-deals-never-reopened.md; waits and thresholds [pack default]")
REVIVAL_COLS = ["opportunity_id", "account", "owner", "segment", "amount", "currency", "close_date", "stage_lost_at",
                "loss_category", "loss_reason", "loss_detail", "competitor", "months_since_loss", "revisit_from",
                "revisit_rule", "status", "rank", "next_opportunity_id", "next_status", "next_created", "note"]
STATUS_ORDER = ("due", "not yet", "confirm the gap is closed", "needs a cause", "excluded: do not contact", "excluded",
                "back")
JOB_FIELDS = ("to_account", "person", "from_account", "moved", "role", "verified", "deal")
JOB_COLS = ["person", "role", "verified", "from_account", "to_account", "moved_date", "days_since_move",
            "buying_history", "opportunity_id", "status"]
JOB_ORDER = ("due", "not yet", "too old", "existing customer: tell the account owner", "already open",
             "excluded: competitor", "no buying history", "verify the move first", "not a buyer contact")
BUYER_ROLE = re.compile(r"champion|economic buyer|\beb\b")


def months_on(d, n):
    """The date n calendar months after d (before it when n < 0), the day kept and cut to the month's last day."""
    y, m0 = divmod(d.month - 1 + n, 12)
    first = dt.date(d.year + y, m0 + 1, 1)
    last = (add_months(first, 1) - dt.timedelta(days=1)).day
    return first.replace(day=min(d.day, last))


def months_between(a, b):
    """Months from a to b, to one decimal: days / (365.25 / 12)."""
    return round((b - a).days / MONTH_DAYS, 1)


def account_key(s):
    """An account name matched ignoring case and spacing; blank never matches blank."""
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    mid = len(xs) // 2
    return xs[mid] if len(xs) % 2 else round((xs[mid - 1] + xs[mid]) / 2, 2)


def rule_label(cfg, key, cat=None):
    """[pack default] when the value is the pack's own, else [company setting]."""
    mine, pack = cfg[key], DEFAULTS[key]
    if cat is not None:
        same = cat in pack if isinstance(pack, list) else pack.get(cat) == mine.get(cat)
    else:
        same = mine == pack
    return "[pack default]" if same else "[company setting]"


def status_rank(status):
    head = status if status in STATUS_ORDER else status.split(":")[0]
    return STATUS_ORDER.index(head) if head in STATUS_ORDER else len(STATUS_ORDER)


def amounts_by_currency(rows):
    """{currency: total} over rows with an amount, one total per currency, never added across them."""
    out = defaultdict(float)
    for r in rows:
        if r["amount"] is not None:
            out[r["currency"] or "(no currency)"] += r["amount"]
    return {k: round(v, 2) for k, v in sorted(out.items())}


def money_text(by_ccy):
    return ", ".join(amount_text(v, None if k == "(no currency)" else k) + (" (no currency)" if k == "(no currency)"
                                                                           else "") for k, v in by_ccy.items()) or "no amounts"


def revival(deals, lost_rows, closed_all, cfg, as_of, order, idx, cols, reps, jobs, window, wr, findings, notes,
            not_assessed):
    """Lost deals to revisit: each lost deal of the last revival_max_months gets one status, the due ones a rank. A
    candidate list for a person to work: nothing is drafted, sent or changed."""
    has_account = "account" in cols
    can_return = has_account and "created" in cols      # "back" needs both: the account, and when the new deal began
    by_account = defaultdict(list)
    if can_return:
        for d in deals:
            if account_key(d["account"]) and d["created"]:
                by_account[account_key(d["account"])].append(d)
        for v in by_account.values():
            v.sort(key=lambda x: (x["created"], natural_key(x["id"])))

    def back(d):
        """The first opportunity on the same account created after this loss closed, or None."""
        return next((x for x in by_account.get(account_key(d["account"]), []) if x["id"] != d["id"]
                     and x["created"] > d["close"]), None) if can_return else None

    left = {}
    if reps:
        texts = day_texts(reps, "start"), day_texts(reps, "end")
        first = file_order(texts[0] + texts[1], "reps", notes)
        for x, e in zip(reps, texts[1]):
            k, end = account_key(x.get("person")), to_date(e, first)
            if k and k not in left:
                left[k] = end
    after, on_change, exclude = cfg["revival_after_months"], cfg["revival_on_change"], cfg["revival_exclude"]
    proposal = cfg["stage_fit"].get("Price")
    proposal_ok = proposal in idx
    cutoff = months_on(as_of, -cfg["revival_max_months"])
    scope = [d for d in lost_rows if d["close"] >= cutoff]
    rows, unread_revisit, no_account = [], 0, 0
    for d in scope:
        cat, nxt = d["primary"], back(d)
        no_account += can_return and not account_key(d["account"])
        unread_revisit += bool(d["revisit_text"].strip() and not d["revisit_on"])
        revisit, rule = None, ""
        if d["revisit_on"]:
            revisit, rule = d["revisit_on"], "revisit_date column"
        elif cat in after:
            revisit = months_on(d["close"], after[cat])
            rule = f"{cat}: {after[cat]} months after loss {rule_label(cfg, 'revival_after_months', cat)}"
        blank = cat == "(blank)" or cat in cfg["catch_all_categories"]
        if nxt:
            status = "back"
        elif _text(d["do_not_contact"]) in TRUTHY:
            status = "excluded: do not contact"
        elif cat in exclude:
            status, rule = f"excluded: {cat.lower()}", rule or f"{cat}: never revisited {rule_label(cfg, 'revival_exclude', cat)}"
        elif blank or (cat not in after and cat not in on_change):
            status = "needs a cause"
            rule = rule or ("blank or catch-all reason: no cause to plan a revisit on" if blank else
                            f"{cat}: no rule for this reason (map it to a category, or give it a revisit rule)")
        elif cat in on_change:
            status = "confirm the gap is closed"
            rule = rule or f"{cat}: once someone confirms the missing capability shipped {rule_label(cfg, 'revival_on_change', cat)}"
        else:
            status = "due" if revisit <= as_of else "not yet"
        owner_end = left.get(account_key(d["owner"]))
        rows.append({
            "opportunity_id": d["id"], "account": d["account"], "owner": d["owner"], "segment": d["segment"],
            "amount": d["amount"], "currency": d["currency"], "close": d["close"], "close_date": d["close"].isoformat(),
            "stage_lost_at": d["stage_lost"] or "", "loss_category": cat, "loss_reason": d["loss_reason"],
            "loss_detail": d["loss_detail"], "competitor": d["competitor"],
            "months_since_loss": months_between(d["close"], as_of), "revisit": revisit,
            "revisit_from": revisit.isoformat() if revisit else "", "revisit_rule": rule, "status": status, "rank": None,
            "next_opportunity_id": nxt["id"] if nxt else "",
            "next_status": ("no decision" if nxt["no_decision"] else nxt["status"]) if nxt else "",
            "next_created": nxt["created"].isoformat() if nxt else "",
            "note": "owner left: reassign first" if owner_end and owner_end <= as_of else "",
            "late": proposal_ok and d["stage_lost"] in idx and idx[d["stage_lost"]] >= idx[proposal]})

    def rank_key(r):
        st = r["stage_lost_at"]
        return (0 if st in idx else 1, -idx.get(st, 0), r["currency"] or "", r["amount"] is None, -(r["amount"] or 0),
                -r["close"].toordinal(), natural_key(r["opportunity_id"]))
    due = sorted([r for r in rows if r["status"] == "due"], key=rank_key)
    for i, r in enumerate(due, 1):
        r["rank"] = i
    rest = sorted([r for r in rows if r["status"] != "due"],
                  key=lambda r: (status_rank(r["status"]), r["status"], r["revisit"] or r["close"],
                                 natural_key(r["opportunity_id"])))
    rows = due + rest
    if unread_revisit:
        notes.append(f"{unread_revisit} revisit dates could not be read; those deals use their loss reason's rule.")
    if no_account:
        notes.append(f"{no_account} lost deals have no account name, so a return can't be seen for them.")
    counts = Counter(r["status"] for r in rows)
    by_status = {k: counts[k] for k in sorted(counts, key=lambda s: (status_rank(s), s))}
    value = amounts_by_currency(due)
    late = sum(1 for r in due if r["late"]) if proposal_ok else None
    left_due = [r for r in due if r["note"]]
    out = {"assessed": True, "account_column": has_account, "return_check": can_return, "lost_in_scope": len(rows),
           "due": len(due), "back": counts.get("back", 0) if can_return else None, "by_status": by_status,
           "scope_from": cutoff.isoformat(), "due_value_by_currency": value, "due_lost_at_proposal_or_later": late,
           "proposal_stage": proposal if proposal_ok else None,
           "owner_left_due": len(left_due) if reps else None,
           "rules": {"after_months": dict(after), "on_change": list(on_change), "exclude": list(exclude),
                     "max_months": cfg["revival_max_months"], "min_deals": cfg["revival_min_deals"],
                     "revisit_date_column": "revisit_date" in cols, "do_not_contact_column": "do_not_contact" in cols},
           "rows": rows}
    out["payoff"] = payoff(lost_rows, scope, back, window, wr, cfg) if can_return else None
    missing = [c for c, ok in (("account", has_account), ("created date", "created" in cols)) if not ok]
    out["return_check_note"] = "" if can_return else f"no {' or '.join(missing)} column"
    if not can_return:
        not_assessed.append(f"Lost deals to revisit: {out['return_check_note']}, so a lost deal whose account already has "
                            "a new opportunity can't be seen. Statuses are listed without that check, and the return rate "
                            "and the due-deal finding are not assessed.")
    elif len(due) >= cfg["revival_min_deals"]:
        pay = out["payoff"]
        findings.append(finding(
            "WL-REV-1", "lost deals to revisit", "medium",
            f"{len(due)} lost deals are due a revisit and their account has no newer opportunity ({money_text(value)}); "
            + (f"{late} were lost at {proposal} or later. " if late is not None else "the stage they were lost at "
               "can't be compared with the proposal stage. ")
            + "revival.csv ranks them. It is a candidate list for a person to work, never sent automatically.",
            "Lost-deal return rate",
            f"due: lost deals closed in the last {cfg['revival_max_months']} months whose revisit date (the loss "
            "reason's wait, or the revisit_date column) has passed, with no newer opportunity on the same account, "
            "not excluded and with a known cause; the return rate beside it: lost deals with a newer opportunity "
            "on the account / lost deals", len(due),
            f"{cfg['revival_min_deals']}+ due lost deals with no new opportunity [pack default]", REVIVAL_SRC,
            {"deals": [r["opportunity_id"] for r in due][:20], "value_by_currency": value,
             "lost_at_proposal_or_later": late, "return_rate": pay["return_rate"] if pay else None}))
    if left_due:
        findings.append(finding(
            "WL-REV-2", "lost deals to revisit", "review",
            f"{len(left_due)} lost deals due a revisit belong to an owner who has left: reassign them before anyone "
            "works the list.", "due lost deals with a departed owner",
            "due lost deals whose owner has an end date on or before the as-of date in the reps file", len(left_due),
            "any [pack default]", REVIVAL_SRC, {"deals": [r["opportunity_id"] for r in left_due][:20]}))
    if not reps:
        out["owner_left_note"] = absent("--reps", "no --reps file (person, end_date)")
    out["job_changes"] = None
    if jobs is not None:
        out["job_changes"] = job_changes(jobs, deals, lost_rows, closed_all, cfg, as_of, idx, has_account, findings,
                                         notes)
    return out


def payoff(lost_rows, scope, back, window, wr, cfg):
    """What happened to past lost deals: the share that came back as a new opportunity, how long it took, and how
    the return opportunities did. Descriptive: never proof that revisiting causes a return."""
    w0, w1 = window
    pop, basis = [d for d in lost_rows if w0 <= d["close"] <= w1], "window"
    if len(pop) < cfg["small_sample_n"]:
        pop, basis = scope, "max_months"
    pairs = [(d, back(d)) for d in pop]
    came = [(d, n) for d, n in pairs if n]
    w = wilson(len(came), len(pop))
    returns = {n["id"]: n for _, n in came}
    closed = [n for n in returns.values() if n["status"] in ("won", "lost")]
    won = sum(1 for n in closed if n["status"] == "won")
    enough = len(closed) >= cfg["competitor_min_n"]
    wr_ret = wilson(won, len(closed)) if enough else None
    overall = wr["broad"] if wr["broad"] is not None else wr["used_count"]
    return {"basis": basis, "from": (w0 if basis == "window" else min((d["close"] for d in pop), default=w0)).isoformat(),
            "to": (w1 if basis == "window" else max((d["close"] for d in pop), default=w1)).isoformat(),
            "lost": len(pop), "back": len(came), "return_rate": r4(len(came) / len(pop)) if pop else None,
            "low": r4(w[0]) if w else None, "high": r4(w[1]) if w else None,
            "median_months_to_return": median([months_between(d["close"], n["created"]) for d, n in came]),
            "return_opportunities": len(returns), "return_closed": len(closed), "return_won": won,
            "return_win_rate": r4(won / len(closed)) if enough else None,
            "return_low": r4(wr_ret[0]) if wr_ret else None, "return_high": r4(wr_ret[1]) if wr_ret else None,
            "return_win_rate_note": "" if enough else f"too few to compare (under {cfg['competitor_min_n']} closed)",
            "overall_win_rate": overall, "overall_basis": "broad" if wr["broad"] is not None else wr["used"]}


def job_changes(rows, deals, lost_rows, closed_all, cfg, as_of, idx, has_account, findings, notes):
    """Former champions and economic buyers who moved: each move gets one status. Read-only: nobody is contacted."""
    if not has_account:
        return {"status": "not assessed: no account column in the opportunities, so moves can't be matched to "
                          "accounts", "rows": [], "by_status": {}, "due": 0}
    first = file_order(day_texts(rows, "moved"), "job changes", notes)
    proposal = cfg["stage_fit"].get("Price")
    won_at = {account_key(d["account"]) for d in closed_all if d["status"] == "won"}
    late_lost = {account_key(d["account"]) for d in lost_rows
                 if proposal in idx and d["stage_lost"] in idx and idx[d["stage_lost"]] >= idx[proposal]}
    open_at = {account_key(d["account"]) for d in deals if d["status"] == "open"}
    rivals = {comp_key(c) for d in deals for c in competitor_names(d["competitor"], cfg)[0]} - {""}
    out = []
    for r, text in zip(rows, day_texts(rows, "moved")):
        frm, to = account_key(r.get("from_account")), account_key(r.get("to_account"))
        moved = to_date(text, first)
        days = (as_of - moved).days if moved else None
        history = ("won deal" if frm in won_at else f"lost at {proposal} or later" if frm in late_lost else "none")
        if not BUYER_ROLE.search(_text(r.get("role"))):
            status = "not a buyer contact"
        elif _text(r.get("verified")) not in TRUTHY or moved is None:
            status = "verify the move first"
        elif not frm or history == "none":
            status = "no buying history"
        elif comp_key(r.get("to_account")) in rivals:
            status = "excluded: competitor"
        elif to in open_at:
            status = "already open"
        elif to in won_at:
            status = "existing customer: tell the account owner"
        elif days > cfg["job_change_max_days"]:
            status = "too old"
        elif days < cfg["job_change_min_days"]:
            status = "not yet"
        else:
            status = "due"
        out.append({"person": r.get("person", ""), "role": r.get("role", ""), "verified": r.get("verified", ""),
                    "from_account": r.get("from_account", ""), "to_account": r.get("to_account", ""),
                    "moved_date": moved.isoformat() if moved else r.get("moved", ""), "days_since_move": days,
                    "buying_history": history, "opportunity_id": r.get("deal", ""), "status": status})
    out.sort(key=lambda x: (JOB_ORDER.index(x["status"]), natural_key(x["to_account"]), natural_key(x["person"])))
    counts = Counter(x["status"] for x in out)
    due = [x for x in out if x["status"] == "due"]
    if due:
        findings.append(finding(
            "WL-REV-3", "lost deals to revisit", "review",
            f"{len(due)} verified champion or economic-buyer moves are due: each went from an account that bought or "
            "got to a proposal to one with no open deal and no contract. job_changes.csv lists them for a person to "
            "check and work; nobody is contacted automatically.", "former champions who moved",
            f"verified moves of a champion or economic buyer, {cfg['job_change_min_days']} to "
            f"{cfg['job_change_max_days']} days ago, from an account with a won deal or a loss at {proposal} or later, "
            "to an account that is not a competitor, has no open opportunity and no won deal", len(due),
            f"1+ [pack default]; {cfg['job_change_min_days']} to {cfg['job_change_max_days']} days since the move "
            "[pack default]", REVIVAL_SRC,
            {"moves": [f"{x['person']}: {x['from_account']} to {x['to_account']}" for x in due][:20]}))
    return {"status": "assessed", "rows": out, "by_status": {k: counts[k] for k in JOB_ORDER if counts.get(k)},
            "due": len(due)}


def lenses(closed, deals, wr, cfg):
    out = []
    n = wr["used_n"] or 0
    if n < cfg["report_min_closed"]:
        out.append(("Early stage or low volume", f"{n} closed deals in the window: per-competitor and per-quarter "
                    "splits are mostly 'too few'; lean on buyer interviews (25-30 per segment show the pattern)."))
    types = Counter(_text(d["type"]) for d in closed if d["type"])
    if any(re.search(r"self serve|self-serve|product led|plg|trial|online", t) for t in types):
        out.append(("Product-led or hybrid", "self-serve or trial deals are in the export: keep them out of the "
                    "sales win rate (their own type) and read their cancellation reasons in the product."))
    if any(d.get("pricing") in ("usage", "hybrid") for d in deals):
        out.append(("Usage-based pricing", "usage deals count their committed amount in value rates; "
                    "consumption lost after signature is churn, not a loss reason here."))
    segs = Counter(d["segment"] for d in closed if d["segment"])
    if any(re.search(r"enterprise|strategic|large", s, re.I) for s in segs):
        out.append(("Enterprise", "few large deals: interview most strategic losses; human interviews for "
                    "strategic deals, surveys or AI-led interviews for the rest (Klue, vendor)."))
    if len([t for t in types if re.search(r"new", t)]) and len([t for t in types if re.search(r"expan|upsell|add|existing",
                                                                                              t)]):
        out.append(("New business and expansion", "rates differ widely (19% vs 45% in one vendor dataset): read "
                    "the by-type rows, not the blended headline."))
    return out


# ---------------------------------------------------------------- report

def revival_md(rv, cfg):
    """The report section: lost deals to revisit, what happened to past losses, the rules, and champion moves."""
    L = ["", "## Lost deals to revisit", ""]
    by = rv["by_status"]
    back_txt = (f"; {by.get('back', 0)} already have a newer opportunity on the account" if rv["return_check"] else
                f"; whether any already came back is not assessed ({rv['return_check_note']})")
    L.append(f"{rv['due']} of {rv['lost_in_scope']} lost deals closed since {rv['scope_from']} are due a revisit"
             + (" and have no newer opportunity on the account" if rv["return_check"] else "") + back_txt + "."
             + (f" Their value: {money_text(rv['due_value_by_currency'])}." if rv["due_value_by_currency"] else "")
             + (f" {rv['due_lost_at_proposal_or_later']} were lost at {rv['proposal_stage']} or later."
                if rv["due"] and rv["due_lost_at_proposal_or_later"] is not None else ""))
    pay = rv.get("payoff")
    if pay:
        span = ("the window" if pay["basis"] == "window" else
                f"the last {cfg['revival_max_months']} months (the window had under {cfg['small_sample_n']} losses)")
        L += ["", f"- Return rate: {nofm(pay['back'], pay['lost'])} lost deals closed in {span} ({pay['from']} to "
                  f"{pay['to']}) came back as a new opportunity on the same account ({pct(pay['return_rate'])}"
                  + (f", 95% interval {ci_txt(pay['low'], pay['high'])}" if pay["low"] is not None else "") + ")"
                  + (f", a median {pay['median_months_to_return']} months after the loss" if pay["back"] else "")
                  + ". Recent losses have had less time to come back."]
        L.append(f"- Return opportunities that closed: {pay['return_closed']} of {pay['return_opportunities']}. "
                 + (f"Won {nofm(pay['return_won'], pay['return_closed'])} ({pct(pay['return_win_rate'])}, 95% interval "
                    f"{ci_txt(pay['return_low'], pay['return_high'])}) against the overall {pay['overall_basis']} win "
                    f"rate of {pct(pay['overall_win_rate'])}." if pay["return_win_rate"] is not None else
                    f"Win rate: {pay['return_win_rate_note']}.")
                 + " What happened, not proof that a revisit causes a return.")
    else:
        L += ["", f"- Return rate: not assessed ({rv['return_check_note']})."]
    due = [r for r in rv["rows"] if r["status"] == "due"]
    if due:
        L += ["", "Top due deals (latest stage first, then amount within one currency, then the most recent loss):", "",
              "| Rank | Deal | Account | Stage lost at | Amount | Reason | Lost on | Revisit from | Note |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in due[:10]:
            amount = "" if r["amount"] is None else amount_text(r["amount"], r["currency"])
            L.append(f"| {r['rank']} | {r['opportunity_id']} | {r['account']} | {r['stage_lost_at'] or 'not assessed'} | "
                     f"{amount} | {r['loss_category']} | {r['close_date']} | {r['revisit_from']} | {r['note']} |")
        if len(due) > 10:
            L += ["", f"{len(due) - 10} more in revival.csv."]
    L += ["", "By status: " + (", ".join(f"{k} {v}" for k, v in by.items()) or "no lost deals in scope") + "."]
    if rv.get("owner_left_note"):
        L.append(f"Owners who have left: not assessed, {rv['owner_left_note']}.")
    rules = rv["rules"]
    L += ["", "| Loss reason | Revisit | Source |", "|---|---|---|"]
    for cat, n in rules["after_months"].items():
        L.append(f"| {cat} | {n} months after the loss | {rule_label(cfg, 'revival_after_months', cat)} |")
    for cat in rules["on_change"]:
        L.append(f"| {cat} | once someone confirms the missing capability shipped | "
                 f"{rule_label(cfg, 'revival_on_change', cat)} |")
    for cat in rules["exclude"]:
        L.append(f"| {cat} | never | {rule_label(cfg, 'revival_exclude', cat)} |")
    L.append("| blank, catch-all or not recognised | needs a cause first | [pack default] |")
    L += ["", f"A revisit date in the export overrides the wait; a do-not-contact flag excludes the deal. Losses older than "
              f"{rules['max_months']} months are out of scope. A deal is back when its account has an opportunity created "
              "after the loss closed.",
          "", "This is a candidate list for a person to work, never sent automatically: nothing is drafted, nobody is "
              "contacted and no record is changed."]
    jc = rv["job_changes"]
    L += ["", "### Champion moves", ""]
    if jc is None:
        L.append("Not provided: " + absent("--job-changes", "no job changes file (person, from and to account, move "
                                           "date, role, verified)") + ".")
    elif jc["status"] != "assessed":
        L.append(jc["status"][0].upper() + jc["status"][1:] + ".")
    else:
        L.append(f"{len(jc['rows'])} moves read: " + (", ".join(f"{k} {v}" for k, v in jc["by_status"].items()) or "none")
                 + ". Due: a verified champion or economic buyer who moved "
                 f"{cfg['job_change_min_days']} to {cfg['job_change_max_days']} days ago from an account that bought or "
                 "lost at a proposal or later, to one that is not a competitor, has no open deal and is not a customer. "
                 "A name match alone is not proof of a move: unverified moves wait.")
        for r in [x for x in jc["rows"] if x["status"] == "due"][:10]:
            L.append(f"- {r['person']} ({r['role']}): {r['from_account']} to {r['to_account']}, moved {r['moved_date']}.")
    return L


def report(R, cfg):
    wr, q, comp = R["wr"], R["quality"], R["comp"]
    L = [f"# Win/loss report as of {R['as_of'].isoformat()}", "",
         f"Window: deals closed {R['window'][0].isoformat()} to {R['window'][1].isoformat()} "
         f"({', '.join(x[0] for x in R['quarters'])}; the {cfg['history_quarters']} full fiscal quarters before "
         f"{R['cur_label']}). Fiscal years are named for the calendar year they end in.", "",
         "Win rate definition (the same as revops-pipeline-health-forecast): " + DEF_WIN, ""]
    L += ["## Findings", ""]
    if not R["findings"]:
        L.append("None.")
    for f in R["findings"]:
        L.append(f"- **{f['severity']}** `{f['id']}` {f['finding']} *Metric:* {f['metric']}. *Threshold:* "
                 f"{f['threshold']}. *Source:* {f['source']}.")
    L += ["", "## Win rate", ""]
    L.append(f"- Used: **{wr['used']}**, {pct(wr['used_count'])} by count (95% interval "
             f"{ci_txt(wr['used_low'], wr['used_high'])}, n={wr['used_n']})"
             f"{', small sample' if wr['used_small_sample'] else ''}; by value "
             f"{pct(wr['used_value']) if R['value_ok'] else 'not assessed (several currencies)'}.")
    L.append(f"- Narrow (no-decisions left out): {pct(wr['narrow'])} (n={wr['narrow_n']}).")
    L.append(f"- Broad (counting {wr['no_decision'] if wr['no_decision'] is not None else 'no'} no-decisions): "
             f"{pct(wr['broad'])} (n={wr['broad_n']}).")
    L.append(f"- Won {wr['won']}, lost {wr['lost']}, no decision {wr['no_decision']}.")
    for grain in ("segment", "type"):
        if grain in R["groups"]:
            L += ["", f"| {grain.title()} | Win rate | 95% interval | n | Narrow | Broad |", "|---|---|---|---|---|---|"]
            for g, w in R["groups"][grain].items():
                L.append(f"| {g} | {pct(w['used_count'])} | {ci_txt(w['used_low'], w['used_high'])} | {w['used_n']}"
                         f"{' (small)' if w['used_small_sample'] else ''} | {pct(w['narrow'])} | {pct(w['broad'])} |")
    L += ["", "## Loss reason quality", ""]
    if q.get("lost") and "recorded" in q:
        L += [f"- Losses in the window: {q['lost']} (no-decisions among them: {q['no_decision']}).",
              f"- Reason recorded: {pct(q['recorded_share'])}; blank or catch-all: "
              f"{pct(q['blank_or_catch_all_share'])} ({q['blank']} blank, {q['catch_all']} catch-all).",
              f"- Of recorded reasons: cause {pct(q['cause_share'])}, outcome {pct(q['outcome_share'])} "
              f"(one vendor found 44% outcomes), more than one reason {pct(q['multi_share'])}.",
              f"- Two largest reasons: {', '.join(q['top_two'])}: {q['top_two_losses']} of the {q['recorded']} losses "
              f"with a reason ({pct(q['top_two_share'])})." +
              (f" The shares in the table below are of all {q['lost']} losses." if q["recorded"] != q["lost"] else ""),
              f"- No-decision reasons: {q['no_decision_reason']}."]
        if "large_losses" in q:
            L.append(f"- Losses above {q['detail_line_text']} without written detail: "
                     f"{nofm(q['large_without_detail'], q['large_losses'])}.")
        elif q.get("detail_note"):
            L.append(f"- Written detail on large losses: {q['detail_note']}.")
        if q.get("stage_checkable"):
            L.append(f"- Reasons that don't fit the stage lost at: {nofm(q['stage_mismatch'], q['stage_checkable'])} "
                     f"losses with a stage rule (earliest stage for each: {stage_rules(cfg)}). Rows in lost_deals.csv.")
        L += ["", "| Reason | Kind | Losses | Share | Values |", "|---|---|---|---|---|"]
        for r in R["reason_rows"]:
            L.append(f"| {r['category']} | {r['kind']} | {r['losses']} | {pct(r['share'])} | "
                     f"{'; '.join(r['values'])} |")
    else:
        L.append("Not assessed: " + (q.get("note") or "no losses in the window."))
    L += ["", "## Where losses happen", "",
          f"Stage order: {', '.join(R['order']) or 'unknown'} ({R['order_src']}). No-decisions are counted apart "
          "from other losses. Full split by segment and type in losses_by_stage.csv.", "",
          "| Stage lost at | Lost | No decision | Share of lost | Top reasons |", "|---|---|---|---|---|"]
    for r in [x for x in R["stage_rows"] if x["segment"] == "all" and x["type"] == "all"]:
        L.append(f"| {r['stage_lost']} | {r['lost']} | {r['no_decision']} | {pct(r['share_of_lost'])} | "
                 f"{'; '.join(r['top_reasons'])} |")
    L += ["", "## Competitors", ""]
    if not comp.get("known"):
        L.append("Not assessed: no competitor column.")
    else:
        wc, wn, cv = comp["competitive"], comp["no_competitor"], comp["competitive_vs_none"]
        p_txt = "" if cv["p"] is None else f" (p{p_fmt(cv['p'])})"
        L.append(f"- With a competitor recorded: {pct(wc['used_count'])} ({ci_txt(wc['used_low'], wc['used_high'])}, "
                 f"n={wc['used_n']}); none recorded: {pct(wn['used_count'])} "
                 f"({ci_txt(wn['used_low'], wn['used_high'])}, n={wn['used_n']}); {cv['verdict']}"
                 f"{p_txt}.")
        f = comp["fill"]
        L.append(f"- Competitor recorded on {f['lost_with_competitor']} losses and {f['won_with_competitor']} wins"
                 f"{': recorded mainly on losses, so competitive rates read low' if comp['fill_bias'] else ''}.")
        L += ["", "| Competitor | Win rate | 95% interval | n | Earlier | Recent | Trend | Battlecard |",
              "|---|---|---|---|---|---|---|---|"]
        for r in comp.get("rows", []):
            L.append(f"| {r['competitor']} | {pct(r.get('win_rate')) if r['shown'] == 'yes' else r['shown']} | "
                     f"{ci_txt(r.get('low'), r.get('high'))} | {r['closed']} | "
                     f"{pct(r.get('earlier_rate'))} (n={r.get('earlier_n', 0)}) | "
                     f"{pct(r.get('recent_rate'))} (n={r.get('recent_n', 0)}) | {r['trend']} | "
                     f"{r.get('battlecard_status', 'not assessed')} |")
    L += ["", "## Reasons over time", "",
          "Quarter-on-quarter changes of 10+ points in a reason's share; tested only when both quarters have "
          f"{cfg['trend_min_losses']}+ losses. Losses per quarter: " +
          ", ".join(f"{k} {v}" for k, v in R["trend"]["quarter_losses"].items()) + ".", ""]
    if R["trend"]["shifts"]:
        L += ["| From | To | Reason | Share then | Share now | p | Status |", "|---|---|---|---|---|---|---|"]
        for s in R["trend"]["shifts"]:
            L.append(f"| {s['from']} | {s['to']} | {s['category']} | {pct(s['from_share'])} ({s['from_losses']}) | "
                     f"{pct(s['to_share'])} ({s['to_losses']}) | {'-' if s['p'] is None else 'p' + p_fmt(s['p'])} | "
                     f"{s['status']} |")
    else:
        L.append("No reason moved 10 points between quarters.")
    L += ["", "## Why we win", ""]
    w = R["wins"]
    if not w.get("known"):
        L.append("Not assessed: no win reason column.")
    elif not w["won"]:
        L.append("No won deals in the window.")
    else:
        L.append(f"Win reason blank on {nofm(w['blank'], w['won'])} won deals.")
        for r in [x for x in w["rows"] if x["competitor"] == "all"][:8]:
            L.append(f"- {r['win_reason']}: {r['wins']} ({pct(r['share_of_won'])})")
    L += ["", "## Battlecards", ""]
    if R["cards"] is None:
        L.append("Not assessed: no battlecards file.")
    else:
        c = R["cards"]
        L.append(f"- {len(c['cards'])} battlecards read. Stale with a falling win rate: "
                 f"{', '.join(c['stale_falling']) or 'none'}. Frequent competitors with no card: "
                 f"{', '.join(c['missing']) or 'none'}. Old, unowned or past review: "
                 f"{cards_why(c) or 'none'}.")
        unsure = [r["competitor"] for r in comp.get("rows", []) if "too few deals" in (r.get("battlecard_status") or "")]
        if unsure:
            L.append(f"- Old card, and too few deals to say whether the win rate is falling: {', '.join(unsure)}.")
        L.append("- A falling rate next to an old card is a prompt to refresh it from recent won and lost deals, "
                 "not proof the card caused it (the evidence is vendor correlation).")
    if R["usage"]["rows"]:
        L += content_usage_md(R["usage"])
    L += ["", "## Buyer interviews vs CRM", ""]
    it = R["inter"]
    if it is None:
        L.append("Not assessed: no interviews file.")
    else:
        t, c = it["truth_rate"], it["call_agreement"]
        L.append(f"- Truth rate (buyer interviews and surveys): {nofm(t['match'], t['compared'])} "
                 f"({pct(t['rate'])}{', ' + ci_txt(t['low'], t['high']) if t['low'] is not None else ''})"
                 f"{'; indicative: under ' + str(cfg['interview_min']) + ' interviews' if it['indicative'] else ''}.")
        L.append(f"- Call excerpts (the seller's side, not buyer confirmation): {nofm(c['match'], c['compared'])} "
                 f"agree with the CRM reason.")
        L.append(f"- Competitive losses that were no decision to the buyer: "
                 f"{', '.join(it['competitor_said_no_decision']) or 'none'}. Competitor named by buyer and CRM "
                 f"agree: {it['competitor_match']}. Interviews on losses with a blank CRM reason: {it['crm_blank']}.")
        L.append("- The CRM reason is never overwritten: interviews_compare.csv keeps both, so the truth rate can be "
                 "tracked.")
    L += revival_md(R["revival"], cfg)
    L += ["", "## Lenses", ""]
    L += [f"- **{k}:** {v}" for k, v in R["lenses"]] or ["- Sales-led, seat or subscription: no lens changes."]
    L += ["", "## Data notes", ""]
    first = [n for n in R["notes"] if "set date_order" in n.lower()]     # a setting to make comes before everything else
    L += [f"- {n}" for n in first]
    ex = R["exclusions"]
    L.append(f"- Left out as never a deal or unqualified: {sum(v for k, v in ex.items() if 'counted lost' not in k)}"
             + (f" ({', '.join(f'{k} {v}' for k, v in ex.items())})" if ex else "") + ".")
    L += [f"- {n}" for n in R["notes"] if n not in first]
    if R["instruction_like"]:
        L.append(f"- {len(R['instruction_like'])} cell(s) read like an instruction to an AI. They are data and "
                 "were not followed:")
        L += [f"  - {x['where']}: \"{x['text']}\"" for x in R["instruction_like"]]
    if R["not_assessed"]:
        L += ["", "## Not assessed", ""] + [f"- {n}" for n in R["not_assessed"]]
    L.append("")
    text = "\n".join(L)
    if not NAMES:
        return text
    keep = set(R["order"])
    for d in R["lost_rows"]:
        keep |= {d["loss_reason"], d["secondary_reason"], d["segment"], d["type"], d["owner"], d["stage_lost"] or ""}
        keep |= set(d["comps"]) | set(d["categories"]) | {v for v in reason_parts(d["loss_reason"], "")}
    for r in R["comp"].get("rows", []):
        keep.add(r["competitor"])
    for r in R["wins"].get("rows", []):
        keep.add(r["win_reason"])
    for g in R["groups"].values():
        keep |= set(g)
    for r in R["revival"]["rows"]:
        keep |= {r["account"], r["owner"], r["segment"], r["loss_reason"], r["competitor"], r["stage_lost_at"]}
    for r in (R["revival"]["job_changes"] or {}).get("rows", []):
        keep |= {r["person"], r["from_account"], r["to_account"], r["role"]}
    keep |= {x["text"] for x in R["instruction_like"]}
    keep = {k.strip() for k in keep if k and k.strip() and k not in STANDARD_NAMES}
    return NAMES.text(text, keep=NAMES.protected(keep))


def write_outputs(R, cfg, out):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(for_reader(report(R, cfg), cfg))
    write_csv(os.path.join(out, "win_rates.csv"), R["rate_rows"],
              ["grain", "group", "won", "lost", "no_decision", "used", "used_count", "used_low", "used_high",
               "used_n", "used_small_sample", "narrow", "narrow_n", "broad", "broad_n", "used_value"])
    write_csv(os.path.join(out, "loss_reasons.csv"), R["reason_rows"],
              ["category", "kind", "losses", "no_decision_status", "share", "values"])
    write_csv(os.path.join(out, "lost_deals.csv"),
              [{**d, "close_date": d["close"].isoformat(), "categories": d["categories"],
                "competitors": d["comps"]} for d in R["lost_rows"]],
              ["id", "close_date", "quarter", "segment", "type", "owner", "amount", "no_decision", "loss_reason",
               "secondary_reason", "categories", "primary", "outcome", "catch_all", "multi", "stage_lost",
               "stage_source", "fit", "fit_expected", "competitors", "loss_detail"])
    write_csv(os.path.join(out, "losses_by_stage.csv"), R["stage_rows"],
              ["segment", "type", "stage_lost", "lost", "no_decision", "share_of_lost", "top_reasons"])
    write_csv(os.path.join(out, "reason_trend.csv"), R["trend"]["rows"],
              ["quarter", "category", "losses", "quarter_losses", "share"])
    write_csv(os.path.join(out, "competitors.csv"), R["comp"].get("rows", []),
              ["competitor", "closed", "won", "lost", "no_decision", "shown", "win_rate", "low", "high", "narrow",
               "broad", "small_sample", "below_overall", "earlier_rate", "earlier_n", "recent_rate", "recent_n",
               "trend_p", "trend", "deals_recent", "battlecard_updated", "battlecard_age_days", "battlecard_status"])
    write_csv(os.path.join(out, "win_reasons.csv"), R["wins"].get("rows", []),
              ["competitor", "win_reason", "wins", "share_of_won"])
    if R["usage"]["rows"]:
        write_csv(os.path.join(out, "content_usage.csv"), R["usage"]["rows"], USAGE_COLS)
    if R["inter"] is not None:
        write_csv(os.path.join(out, "interviews_compare.csv"), R["inter"]["rows"],
                  ["opportunity_id", "outcome", "source", "source_value", "buyer_reason", "buyer_category", "how_read",
                   "crm_reason", "crm_categories", "agreement", "competitor_said_no_decision", "buyer_competitor",
                   "crm_competitor", "competitor_agreement"])
    rev = R["revival"]
    write_csv(os.path.join(out, "revival.csv"), rev["rows"], REVIVAL_COLS)
    if rev["job_changes"] is not None:
        write_csv(os.path.join(out, "job_changes.csv"), rev["job_changes"]["rows"], JOB_COLS)
    wr = R["wr"]
    comp = R["comp"]
    summary = {
        "as_of": R["as_of"].isoformat(), "window": R["inputs"]["window"], "currency": R["ccy"],
        "currency_mixed": R["mixed"], "inputs": {k: v for k, v in R["inputs"].items() if k != "window"},
        "win_rate": {**wr, "definition": DEF_WIN, "source": SRC_WIN},
        "win_rate_by": {g: {k: {"used_count": v["used_count"], "used_n": v["used_n"], "low": v["used_low"],
                                "high": v["used_high"], "narrow": v["narrow"], "broad": v["broad"]}
                            for k, v in d.items()} for g, d in R["groups"].items()},
        "loss_reason_quality": R["quality"],
        "competitors": None if not comp.get("known") else {
            "competitive": {k: comp["competitive"][k] for k in ("used_count", "used_n", "used_low", "used_high")},
            "no_competitor": {k: comp["no_competitor"][k] for k in ("used_count", "used_n", "used_low", "used_high")},
            "competitive_vs_none": comp["competitive_vs_none"], "fill": comp["fill"], "fill_bias": comp["fill_bias"],
            "competitor_reason_unnamed": comp["competitor_reason_unnamed"],
            "by_competitor": {r["competitor"]: {k: r.get(k) for k in ("closed", "win_rate", "low", "high", "shown",
                                                                      "below_overall", "trend", "deals_recent",
                                                                      "battlecard_status")}
                              for r in comp.get("rows", [])}},
        "reason_shifts": R["trend"]["shifts"], "quarter_losses": R["trend"]["quarter_losses"],
        "win_reasons": {k: v for k, v in R["wins"].items() if k != "rows"},
        "battlecards": None if R["cards"] is None else {k: v for k, v in R["cards"].items() if k != "cards"},
        "content_usage": R["usage"],
        "interviews": None if R["inter"] is None else {k: v for k, v in R["inter"].items() if k != "rows"},
        "revival": {**{k: v for k, v in rev.items() if k not in ("rows", "job_changes")},
                    "job_changes": None if rev["job_changes"] is None else
                    {k: v for k, v in rev["job_changes"].items() if k != "rows"}},
        "exclusions": R["exclusions"], "duplicates": R["duplicates"], "missing_id": R["no_id"],
        "lenses": [k for k, _ in R["lenses"]],
        "findings": R["findings"], "notes": R["notes"], "not_assessed": R["not_assessed"],
        "instruction_like": R["instruction_like"],
    }
    with open(os.path.join(out, "win_loss_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)   # standard names: `names` renames report.md only
        fh.write("\n")
    return summary


# ---------------------------------------------------------------- prep

def prep(a, cfg):
    files = {k: v for k, v in (("opportunities", a.opportunities), ("stage_history", a.stage_history),
                               ("interviews", a.interviews), ("battlecards", a.battlecards)) if v}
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
    rows, _, _, _ = read_table(a.opportunities, "opportunities")
    st = Counter()
    for r in rows:
        s, nd, ok = norm_status(r.get("status"), r.get("stage"), r.get("loss_reason"), cfg)
        st[(r.get("status") or r.get("stage") or "(blank)", s + (" (no decision)" if nd else ""), ok)] += 1
    lines.append("Outcomes read: " + ", ".join(f"{v} ({n}) as {s}" for (v, s, _), n in
                                               sorted(st.items(), key=lambda x: (-x[1], x[0][0]))[:12]) + ".")
    for (v, s, ok), n in sorted(st.items()):
        if not ok:
            confirm.append(f"status '{v}' ({n} rows) is read as open: won, lost, no decision, or never a deal?")
    reasons = Counter()
    for r in rows:
        if r.get("loss_reason") and norm_status(r.get("status"), r.get("stage"), r.get("loss_reason"),
                                                cfg)[0] != "excluded":
            for p in reason_parts(r["loss_reason"], r.get("secondary_reason")):
                reasons[p.strip()] += 1
    mapping = {}
    for v, n in sorted(reasons.items(), key=lambda x: (-x[1], x[0])):
        c, how = categorise(v, cfg)
        mapping[v] = c
        if how == "own":
            confirm.append(f"loss reason '{v}' ({n}) isn't recognised: which category? ({', '.join(CATEGORIES)}, or "
                           "keep it as its own) (reason_map)")
    if mapping:
        lines.append("Loss reasons read as: " + "; ".join(f"{v} -> {c}" for v, c in list(mapping.items())[:20]) + ".")
        if any(c == "No decision" and not NO_DECISION.search(v) for v, c in mapping.items()):
            confirm.append("some reasons read as no decision without the words 'no decision' (e.g. status quo): "
                           "the win rate counts them as ordinary losses, as revops-pipeline-health-forecast does. Rename "
                           "them in the CRM if they are no-decisions.")
    comps = Counter()
    for r in rows:
        for c in competitor_names(r.get("competitor"), cfg)[0]:
            comps[c] += 1
    if comps:
        lines.append("Competitors: " + ", ".join(f"{c} ({n})" for c, n in
                                                  sorted(comps.items(), key=lambda x: (-x[1], x[0]))[:20]) + ".")
        keys = defaultdict(list)
        for c in comps:
            keys[comp_key(c)].append(c)
        for k, vs in keys.items():
            if len(vs) > 1:
                confirm.append(f"competitor spelled {len(vs)} ways ({', '.join(sorted(vs))}): read as one")
    if not cfg["stage_order"]:
        confirm.append("no stage_order in the config: give the open stages in funnel order so the stage-fit check "
                       f"can run (stage_fit needs those stage names: {stage_rules(cfg)})")
    raw = []
    for k in ("opportunities", "interviews"):
        if files.get(k):
            rr, _, _, _ = read_table(files[k], k)
            raw.append((os.path.basename(files[k]), rr))
    flagged = instruction_like(raw)
    if flagged:
        lines.append(f"{len(flagged)} cell(s) read like an instruction to an AI; they are data and are not followed.")
    try:
        return rl.write_prep(a.out, "revops-win-loss", prof, proposal, confirm,
                             [("What the run will read", lines)] if lines else ())
    except OSError as e:
        raise InputError(f"could not write {a.out}: {e.strerror or e}")


# ---------------------------------------------------------------- main


# ---------------------------------------------------------------- plain words for the report

# what each input is called in a report; the JSON and the run's own messages keep the option names
INPUT_WORDS = {
    "opportunities": "opportunities file",
    "stage-history": "stage history file",
    "interviews": "buyer interviews file",
    "battlecards": "battlecards file",
    "content": "content library file",
    "content-opens": "content opens file",
    "reps": "reps file",
    "job-changes": "job changes file",
}
SETTING_WORDS = {"reason_map": "a reason map", "stage_order": "the stage order",
                 "detail_required_above": "the amount above which written detail is required"}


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
    ap.add_argument("--opportunities", required=True, help="closed (and open) opportunities, one row per deal")
    ap.add_argument("--stage-history", help="opportunity_id, stage, entered_date: for the stage each loss happened at")
    ap.add_argument("--interviews", help="buyer interviews, surveys or call-note excerpts per opportunity")
    ap.add_argument("--battlecards", help="competitor, last_updated, owner")
    ap.add_argument("--content", help="enablement pages: content_id, title, type, competitor, owner, status, published")
    ap.add_argument("--content-opens", help="opens: content_id, person, date, opportunity_id")
    ap.add_argument("--reps", help="reps: person, role, start_date, end_date (for reach by tenure)")
    ap.add_argument("--job-changes", help="contacts who moved: person, from_account, to_account, moved_date, role, verified")
    ap.add_argument("--config")
    ap.add_argument("--as-of")
    ap.add_argument("--fiscal-year-start", type=int)
    ap.add_argument("--currency", help="ISO code of the amounts when the export has no currency column")
    ap.add_argument("--prep", action="store_true", help="profile the files and propose a config, then stop")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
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
            raise InputError(f"config could not be read: {e}")
        if not isinstance(user, dict):
            raise InputError("config must be a JSON object")
        user, LABELS = rl.split(user)
    msg = rl.check(LABELS, {f for k in ALIASES.values() for f in k}, STANDARD_NAMES)
    if msg:
        raise InputError(f"config: {msg}")
    NAMES = rl.Names(LABELS.get("names"))
    cfg = config(user)
    if a.fiscal_year_start:
        cfg["fiscal_year_start_month"] = a.fiscal_year_start
    msg = check_config(cfg)
    if msg:
        raise InputError(f"config: {msg}")
    DATE_ORDER["set"] = cfg["date_order"]
    if a.prep:
        print(json.dumps(prep(a, cfg)))
        return 0
    R = analyse(a, cfg, a.as_of)
    try:
        s = write_outputs(R, cfg, a.out)
    except OSError as e:
        raise InputError(f"could not write {a.out}: {e.strerror or e}")
    print(json.dumps({"ok": True, "out": a.out, "findings": len(s["findings"]), "closed": R["closed_n"],
                      "win_rate": s["win_rate"]["used_count"], "basis": s["win_rate"]["used"]}))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
