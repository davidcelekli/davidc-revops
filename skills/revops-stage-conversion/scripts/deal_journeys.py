#!/usr/bin/env python3
"""How deals actually move: stage transitions, where deals die, loops and skipped stages, stage conversion
by deal type and segment, engagement per deal (people, touchpoints, communication gaps) and how it relates
to winning on an equal early window, won-vs-lost paths, and stalled open deals. Read-only: reads files,
writes a report folder; never touches a CRM.

Standard library only (openpyxl for .xlsx if installed). No network.

    python3 deal_journeys.py --opportunities opps.csv [--stage-history stage_history.csv] \
        [--activities activities.csv] [--contact-roles contact_roles.csv] [--config config.json] \
        [--as-of YYYY-MM-DD] --out deal-journeys/
    python3 deal_journeys.py --prep --opportunities opps.csv [...] --out prep/

Writes to --out:
  report.md                   data checks, transitions, conversion, engagement vs outcome, paths, stalls
  transitions.csv             from -> to counts and shares (start, stages, and the end: won, lost, open)
  conversion_by_type.csv      per stage: reached -> advanced (close-date cohort) and the entry cohort by count and
                              value, overall, by deal type and by segment
  deal_engagement.csv         one row per deal with every engagement and timing variable
  engagement_vs_outcome.csv   win rate by band of each variable, on the equal early window and for contrast
  path_diff.csv               won vs lost stage moves over the same early window
  stalled_open_deals.csv      open deals past the won-deal P75 in their stage, or in a long silence
  stakeholders_by_stage.csv   engaged contacts per open opportunity, by current stage and deal type
  timeline_touchpoints.csv, timeline_milestones.csv, timeline_deals.csv, timelines/*.svg   account and deal journeys
  deal_journeys_summary.json  the numbers behind the report

Method: ../references/method.md. Exit codes: 0 ok, 1 bad input, 2 usage.
"""

import argparse
import csv
import datetime as dt
import functools
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its sibling, also under python -I
import close_export
import date_order as dates_rule
import revops_labels as rl
import revops_profile
import timeline as tl  # noqa: E402

ID = ["opportunity_id", "opp_id", "deal_id", "opportunity", "deal", "id", "hs_object_id"]
ALIASES = {
    "opportunities": {
        "id": ID,
        "account": ["account_id", "account", "account_name", "company", "company_id", "lead_id", "lead_name"],
        "type": ["type", "deal_type", "opportunity_type", "business_type", "motion", "dealtype"],
        "segment": ["segment", "market_segment", "customer_segment"],
        "owner": ["owner", "opportunity_owner", "rep", "sales_rep", "owner_id", "hubspot_owner_id", "user_name"],
        "amount": ["amount", "acv", "arr", "deal_value", "value", "deal_amount"],
        "created": ["created_date", "created", "create_date", "created_at", "open_date", "createdate",
                    "date_created"],
        "close": ["close_date", "closed_date", "close", "closed_at", "closedate", "date_won"],
        "stage": ["stage", "deal_stage", "opportunity_stage", "stage_name", "dealstage", "status_label"],
        "status": ["status", "outcome", "result", "deal_status", "status_type"],
        "loss_reason": ["loss_reason", "lost_reason", "closed_lost_reason", "reason"],
    },
    "stage_history": {
        "id": ID,
        "stage": ["stage", "deal_stage", "to_stage", "new_stage", "stage_name"],
        "entered": ["entered_date", "entered", "entered_at", "changed_at", "stage_date", "date"],
    },
    "activities": {
        "id": ID,
        "account": ["account_id", "account", "account_name", "company"],
        "date": ["date", "activity_date", "timestamp", "occurred_at", "created_at", "activity_at"],
        "type": ["type", "activity_type", "channel", "kind", "activity"],
        "direction": ["direction", "inbound_outbound", "in_out"],
        "contact": ["contact_id", "contact", "person", "who", "contact_email"],
    },
    "contact_roles": {
        "id": ID,
        "contact": ["contact_id", "contact", "person", "contact_email"],
        "role": ["role", "contact_role", "opportunity_role"],
    },
    "usage": {
        "account": ["account_id", "account", "account_name", "company", "company_id", "customer_id", "tenant_id",
                    "workspace_id"],
        "date": ["date", "day", "week", "event_date", "timestamp", "occurred_at", "activity_date", "usage_date"],
        "event": ["event", "event_name", "feature", "action", "type", "event_type"],
        "count": ["count", "events", "event_count", "sessions", "quantity", "value", "usage"],
        "user": ["user_id", "user", "contact_id", "email", "user_email"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
REQUIRED = {"opportunities": ["id", "created", "stage"], "stage_history": ["id", "stage", "entered"],
            "activities": ["date"], "contact_roles": ["id", "contact"], "usage": ["account", "date"]}
FIELDS = sorted({f for a in ALIASES.values() for f in a})
STANDARD_NAMES = ("Won", "Lost", "Open")
DEFAULTS = {
    "stage_order": None,
    "stage_values": {},
    "closed_window": "quarters", "history_quarters": 4, "fiscal_year_start_month": 1,
    "closed_from": None, "closed_to": None,
    "early_window_days": 30,
    "path_window": 3,
    "small_sample_n": 30,
    "alpha": 0.05,
    "contact_bands": [0, 1, 2, 4],
    "comm_types": {"email": ["email", "e-mail", "mail"], "call": ["call", "phone", "dial"],
                   # a word starting with "=" must be the whole type ("=teams", so "Teams chat" isn't a meeting)
                   "meeting": ["meeting", "demo", "visit", "onsite", "video", "zoom", "google meet", "webex", "calendar",
                               "video call", "zoom call", "teams call", "=teams", "=microsoft teams",
                               # the conversations revops-renewals counts too, then other words for a meeting
                               "qbr", "ebr", "business review", "check in", "kickoff", "kick off", "workshop", "training", "1:1",
                               "one on one", "sync", "site visit", "discovery", "presentation", "web conference",
                               "video conference", "lunch", "dinner", "breakfast", "coffee", "besprechung", "treffen", "termin",
                               "reunión", "reunion", "réunion", "rendez vous", "riunione", "reunião", "vergadering", "afspraak"]},
    "skip_flag": 0.5,
    # an entry cohort with more than this share still open at the stage hasn't run a full cycle yet (the wiki: a cohort
    # needs a full sales cycle), the same default as revops-pipeline-health-forecast
    "cohort_open_flag": 0.2,
    "stall_percentile": 75,
    "stall_min_visits": 10,
    "silence_days": None,
    "silence_min_won": 10,
    "silence_fallback_days": 30,
    # single-threaded deals: decision-maker roles (the same words as revops-pipeline-health-forecast) and the first late stage
    "decision_maker_words": ["economic buyer", "decision maker", "ceo", "cfo", "coo", "cro", "cto", "cio", "chief",
                             "president", "vp", "vice president", "head", "director", "owner", "founder"],
    "late_stage": None,
    "lost_words": ["lost", "no decision", "dead", "cancelled", "canceled", "not won", "won't pursue", "abandoned"],
    # exclusions, not losses (GitLab's stage design), the same as revops-pipeline-health-forecast
    "excluded_words": ["duplicate", "junk", "spam", "invalid"],
    "unqualified_words": ["unqualified", "disqualified"],
    "acceptance_stage": None,
    "date_order": "auto",
}
OPEN_WORDS = ("open", "active", "in progress", "pipeline")
# A cell a spreadsheet would run as a formula; plain numbers such as "-12" or "+15%" are left alone.
FORMULA_START = ("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")
NUMBER_TEXT = re.compile(r"[+-]?(\d[\d,]*(\.\d*)?|\.\d+)([eE][+-]?\d+)?%?")
INSTRUCTION = re.compile(
    r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions?|previous|above|rules|prompt)\b|"
    r"\byou are (now )?(an?|the) (ai|assistant|model|agent)\b|\bsystem prompt\b|\bas an ai\b|"
    r"\b(mark|set|move) (this|the|all) (deals?|opportunit\w*) (as|to) (won|closed)\b", re.I)
NAMES = rl.Names({})


class BadInput(Exception):
    pass


# ---------- small helpers ----------

def wilson(x, n, z=1.96):
    """95% Wilson score interval for x successes in n trials; None when n is 0."""
    if not n:
        return None
    p = x / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def ci(x, n):
    w = wilson(x, n)
    return (round(w[0], 4), round(w[1], 4)) if w else (None, None)


def two_proportion_p(x1, n1, x2, n2):
    """Two-sided p-value of the pooled two-proportion z-test; None when a group is empty."""
    if not n1 or not n2:
        return None
    p = (x1 + x2) / (n1 + n2)
    if p in (0, 1):
        return 1.0
    z = (x1 / n1 - x2 / n2) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return round(math.erfc(abs(z) / math.sqrt(2)), 6)


def percentile(values, q):
    """Nearest-rank percentile: the smallest value with at least q% of the values at or below it."""
    v = sorted(values)
    if not v:
        return None
    return v[max(0, math.ceil(q / 100 * len(v)) - 1)]


def median(values):
    v = [x for x in values if x is not None]
    return statistics.median(v) if v else None


def safe_cell(v):
    """A text cell a spreadsheet would read as a formula gets a leading '. Numbers are left alone."""
    if isinstance(v, str) and v.startswith(FORMULA_START) and v != "-" and not NUMBER_TEXT.fullmatch(v):
        return "'" + v
    return v


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.4f}".rstrip("0").rstrip(".") if v != int(v) else str(round(v, 4))
    return safe_cell(v) if isinstance(v, str) else v


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(head)
        for r in rows:
            w.writerow([cell(r.get(h)) for h in head])


def pct(x):
    return "-" if x is None else f"{x:.0%}"


def rate_txt(x, n, small_n):
    """'45% (38-52%, n=180)', marked when the sample is small."""
    if not n:
        return "n=0"
    lo, hi = ci(x, n)
    return f"{x / n:.0%} ({lo:.0%}-{hi:.0%}, n={n})" + ("; small sample" if n < small_n else "")


def num(x):
    if x is None:
        return "-"
    return f"{x:.1f}".rstrip("0").rstrip(".")


HUBSPOT_CLOSED = re.compile(r"\bclosed(won|lost)\b")   # HubSpot's internal stage names
NOT_WON = re.compile(r"\b(closed )?(not ?won|closednotwon|unwon)\b")


def _text(s):
    t = re.sub(r"[\s_\-/]+", " ", (s or "").strip().lower())
    return NOT_WON.sub("not won", HUBSPOT_CLOSED.sub(r"closed \1", t))


# ---------- reading ----------

# A$, C$, US$ ...: the prefixed dollar signs the renewals skill reads; other letters before $ stay and fail to read
PREFIXED_DOLLAR = re.compile(r"(?i)(?<![A-Za-z])(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$")


def parse_amount(s):
    t = re.sub(r"[,$€£₩\s]", "", PREFIXED_DOLLAR.sub("$", s or ""))
    try:
        x = float(t)
    except ValueError:
        return None
    if not math.isfinite(x):   # 'NaN', 'inf' and '1e309' are unreadable, not amounts
        return None
    return int(x) if x.is_integer() else x


TIME = r"(?:[T ](\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2})?)?"
ISO = re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})" + TIME + r"\s*$", re.I)
DMY = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})" + TIME + r"\s*([ap]\.?m\.?)?\s*$", re.I)


def date_order(values):
    """'dmy' or 'mdy' for a column of slash dates (the shared rule in date_order.py); None when the dates don't show it."""
    return dates_rule.decide(*dates_rule.votes(values)) or None


def parse_moment(s, order=None):
    """(date, seconds into the day or None) for a date or timestamp. A timestamp with a zone (Z, +02:00) is moved to
    UTC first, so the same instant gives the same day whatever zone it was written in; a bare date stays that date."""
    s = (s or "").strip()
    if not s:
        return None
    try:
        m = ISO.match(s)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            m = DMY.match(s)
            if not m:
                return None
            day = dates_rule.reading(s, order or "mdy")
            if not day:
                return None
            y, mo, d = day.year, day.month, day.day
        if m.group(4) is None:
            return dt.date(y, mo, d), None
        hour, half = int(m.group(4)), (m.group(8) or "")[:1].lower() if m.re is DMY else ""
        if half:
            if not 1 <= hour <= 12:
                return None
            hour = hour % 12 + 12 * (half == "p")
        t = dt.datetime(y, mo, d, hour, int(m.group(5)), int(m.group(6) or 0))
        zone = m.group(7)
        if zone:
            if zone.upper() != "Z":
                z = zone.replace(":", "")
                off = dt.timedelta(hours=int(z[1:3]), minutes=int(z[3:5]))
                t = t - off if z[0] == "+" else t + off
        return t.date(), t.hour * 3600 + t.minute * 60 + t.second
    except ValueError:
        return None


def parse_date(s, order=None):
    got = parse_moment(s, order)
    return got[0] if got else None


NAMED = {"dmy": "day-first", "mdy": "month-first"}


def file_order(kind, rows, cols, checks, cfg, others=None):
    """Day-first or month-first, decided once per file from every date column in it, else from the run's other files
    (others), else month first (date_order.py has the rule). When nothing settles it and more than 5% of the rows have a
    date with two readings, the opportunities file stops the run, because every number here rests on its dates. Another
    file is set aside (None): what needs it is not assessed, the rest of the run goes on."""
    c = dates_rule.settle(rows, dates_rule.check(rows, cols, kind, cfg.get("date_order") or "auto", others=others))
    if c["withhold"] and kind == "opportunities":
        raise BadInput(f"not assessed: {c['note']}")
    if c["withhold"]:
        c["note"] += f" Until then the {kind} file is set aside, and what needs it is not assessed."
        checks.setdefault("set_aside", []).append(kind)
    if c["basis"] != "none":
        checks["date_order"][kind] = {
            "majority": {"dmy": "day-first (slash dates)", "mdy": "month-first (slash dates)"}.get(c["order"]),
            "stated": {"dmy": "day-first (as you set it)", "mdy": "month-first (as you set it)"}.get(c["order"]),
            "other files": f"{NAMED[c['order']]} (as in {', '.join(c['from_files'])})", "columns": "each column its own way",
            "assumed": "month-first (assumed: no slash date shows the order)",
            "undecided": "can't be decided" + (": set aside" if c["withhold"] else ", month-first assumed")}[c["basis"]]
        checks.setdefault("date_check", []).append(dates_rule.public(c))
        checks.setdefault("_dates", []).append(c)
        notes = [x["note"] for x in dates_rule.first(checks["_dates"])]       # guesses on top
        if notes:
            checks["date_notes"] = notes
    return None if c["withhold"] else c["order"]


def read_table(path, kind, labels, checks, strict=True):
    """Rows as {field: text} for one input file, with the columns found. strict=False (prep) records missing
    required columns in checks["missing"] instead of stopping."""
    if not os.path.isfile(path):
        raise BadInput(f"{kind}: file not found: {os.path.basename(path)}")
    try:
        heads, raw = rl.read_raw(path, limit=10 ** 7)
    except rl.PrepError as e:
        raise BadInput(str(e))
    head = [rl.norm_header(h) for h in heads]
    chosen = rl.pick_columns(head, ALIASES[kind], labels)
    missing = [f for f in REQUIRED[kind] if f not in chosen]
    if kind == "activities" and "id" not in chosen and "account" not in chosen:
        missing.append("id or account")
    if missing and not strict:
        checks.setdefault("missing", {})[kind] = missing
    elif missing:
        raise BadInput(f"{kind}: no column for {', '.join(missing)} (headers: {', '.join(heads)}); "
                       f"map yours with config \"columns\"")
    try:
        raw, notes = close_export.convert(head, raw, chosen, rl.column_map(labels))
    except close_export.CloseExportError as e:
        raise BadInput(f"{kind}: {e}")
    if notes:
        checks.setdefault("close_notes", []).extend(notes)
    used = set(chosen.values())
    checks["columns"][kind] = {f: h for f, h in sorted(chosen.items())}
    checks["not_matched"][kind] = [h for h in head if h not in used]
    for i, r in enumerate(raw):
        for k, v in r.items():
            if v and INSTRUCTION.search(v):
                checks["instruction_like"].append({"file": kind, "row": i + 2, "column": k})
    return [{f: r.get(h, "") for f, h in chosen.items()} for r in raw], chosen


def load_config(path):
    cfg = json.loads(json.dumps(DEFAULTS))
    labels = {}
    if path:
        try:
            with open(path, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            raise BadInput(f"config: can't read it ({type(e).__name__})")
        if not isinstance(user, dict):
            raise BadInput("config: must be a JSON object")
        user, labels = rl.split(user)
        problem = rl.check(labels, FIELDS, STANDARD_NAMES)
        if problem:
            raise BadInput(f"config: {problem}")
        unknown = sorted(k for k in user if k not in DEFAULTS)
        if unknown:
            raise BadInput(f"config: unknown key(s) {', '.join(unknown)}")
        cfg.update(user)
    for k in ("early_window_days", "path_window", "small_sample_n", "stall_min_visits", "silence_min_won",
              "silence_fallback_days"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 1:
            raise BadInput(f"config: {k} must be a whole number of 1 or more")
    if cfg["path_window"] < 2:
        raise BadInput("config: path_window must be 2 or more (a transition needs two stage entries)")
    if not (isinstance(cfg["alpha"], (int, float)) and 0 < cfg["alpha"] < 1):
        raise BadInput("config: alpha must be between 0 and 1")
    if not (isinstance(cfg["skip_flag"], (int, float)) and 0 < cfg["skip_flag"] <= 1):
        raise BadInput("config: skip_flag must be a share above 0 and at most 1")
    if not (isinstance(cfg["cohort_open_flag"], (int, float)) and not isinstance(cfg["cohort_open_flag"], bool)
            and 0 <= cfg["cohort_open_flag"] <= 1):
        raise BadInput("config: cohort_open_flag must be a share from 0 to 1")
    if not (isinstance(cfg["stall_percentile"], (int, float)) and 0 < cfg["stall_percentile"] <= 100):
        raise BadInput("config: stall_percentile must be between 0 and 100")
    if cfg["silence_days"] is not None and (not isinstance(cfg["silence_days"], (int, float)) or cfg["silence_days"] <= 0):
        raise BadInput("config: silence_days must be a positive number of days")
    b = cfg["contact_bands"]
    if not (isinstance(b, list) and b and all(isinstance(x, int) and x >= 0 for x in b) and b == sorted(set(b))):
        raise BadInput("config: contact_bands must be increasing whole numbers (the lower bound of each band)")
    if not isinstance(cfg["stage_values"], dict) or \
            any(v not in ("won", "lost", "open", "excluded") for v in cfg["stage_values"].values()):
        raise BadInput("config: stage_values maps a value to won, lost, open or excluded")
    for k in ("excluded_words", "unqualified_words"):
        if not isinstance(cfg[k], list) or not all(isinstance(w, str) for w in cfg[k]):
            raise BadInput(f"config: {k} must be a list of words")
    if dates_rule.problem(cfg["date_order"]):
        raise BadInput("config: " + dates_rule.problem(cfg["date_order"]))
    if cfg["acceptance_stage"] is not None and not isinstance(cfg["acceptance_stage"], str):
        raise BadInput("config: acceptance_stage must be a stage name")
    if cfg["stage_order"] is not None and (not isinstance(cfg["stage_order"], list) or not cfg["stage_order"]):
        raise BadInput("config: stage_order must be a list of stage names")
    if not isinstance(cfg["comm_types"], dict) or set(cfg["comm_types"]) - {"email", "call", "meeting"}:
        raise BadInput("config: comm_types has the keys email, call and meeting, each a list of words")
    if cfg["closed_window"] not in ("quarters", "all"):
        raise BadInput("config: closed_window must be \"quarters\" or \"all\"")
    if not isinstance(cfg["history_quarters"], int) or isinstance(cfg["history_quarters"], bool) or cfg["history_quarters"] < 1:
        raise BadInput("config: history_quarters must be a whole number of 1 or more")
    if cfg["fiscal_year_start_month"] not in range(1, 13) or isinstance(cfg["fiscal_year_start_month"], bool):
        raise BadInput("config: fiscal_year_start_month must be 1 to 12")
    for k in ("closed_from", "closed_to"):
        if cfg[k] is not None:
            d = parse_date(str(cfg[k]))
            if not d:
                raise BadInput(f"config: {k} must be a date (YYYY-MM-DD)")
            cfg[k] = d
    return cfg, labels


# ---------- statuses and stages ----------

def is_won_text(s):
    t = _text(s)
    return bool(re.search(r"(?<![a-z'])won(?![a-z'])", t)) and not re.search(r"\bnot won\b|won'?t", t)


def is_lost_text(s, cfg):
    t = _text(s)
    return any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in cfg["lost_words"])


def mapped(value, cfg):
    sv = {_text(k): v for k, v in cfg["stage_values"].items()}
    return sv.get(_text(value))


def exclusion_kind(s, cfg):
    """'not a deal' (duplicate, junk ...), 'unqualified' (unqualified, disqualified) or None."""
    t = _text(s)
    if not t:
        return None
    for kind, key in (("not a deal", "excluded_words"), ("unqualified", "unqualified_words")):
        if any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in cfg.get(key) or []):
            return kind
    return None


def norm_status(status, stage, cfg, reason=""):
    """(won|lost|open|excluded, recognised). Duplicate, junk and unqualified records are 'excluded': not deals,
    so neither wins nor losses (revops-pipeline-health-forecast reads them the same way). A loss reason excludes only
    with a never-a-deal word: "Unqualified - no budget" on a lost deal is a real loss."""
    st, ok = _norm_status(status, stage, cfg)
    if st in ("won", "excluded") or any(mapped(v, cfg) for v in (status, stage) if v):
        return st, ok
    if exclusion_kind(status, cfg) or (st == "lost" and (exclusion_kind(stage, cfg)
                                                        or exclusion_kind(reason, cfg) == "not a deal")) or \
            (st == "open" and not _text(status) and exclusion_kind(stage, cfg)):
        return "excluded", True
    return st, ok


def _norm_status(status, stage, cfg):
    """(won|lost|open, recognised). stage_values first, then the status column, then the stage name."""
    for v in (status, stage):
        m = mapped(v, cfg) if v else None
        if m:
            return m, True
    s = _text(status)
    if s:
        if is_lost_text(s, cfg):
            return "lost", True
        if is_won_text(s):
            return "won", True
        if s in OPEN_WORDS:
            return "open", True
        if s == "closed":
            return ("won", True) if is_won_text(stage) else ("lost", True)
    if is_lost_text(stage, cfg):
        return "lost", True
    if is_won_text(stage):
        return "won", True
    if _text(stage) == "closed":
        return "lost", True
    return "open", not s


def is_exit_stage(name, cfg):
    """A stage that ends a deal (won, lost, disqualified, closed ...): never part of the funnel."""
    m = mapped(name, cfg)
    if m:
        return m in ("won", "lost", "excluded")
    return is_won_text(name) or is_lost_text(name, cfg) or bool(exclusion_kind(name, cfg)) or \
        bool(re.search(r"\bclosed\b", _text(name)))


def infer_stage_order(hist):
    """Order stages by how often each is first entered strictly before the others (pairwise wins). Same-day pairs
    say nothing about order; remaining ties go alphabetically, so file order never matters."""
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


def is_loop(seq, i, idx):
    """A bounce-back at i: A -> B -> A where B comes before A in the stage order (the deal dropped back and
    returned). With a stage outside the order, any A -> B -> A counts."""
    if seq[i] != seq[i + 2]:
        return False
    a, b = seq[i], seq[i + 1]
    return not (a in idx and b in idx) or idx[b] < idx[a]


def collapse(entries):
    """Stage names with consecutive repeats counted once."""
    out = []
    for s, _ in entries:
        if not out or out[-1] != s:
            out.append(s)
    return out


# ---------- loading everything as at as-of ----------

def load(args, cfg, labels):
    checks = {"columns": {}, "not_matched": {}, "instruction_like": [], "rows": {}, "dropped": Counter(),
              "unrecognised_status": Counter(), "date_order": {}}
    rows, chosen = read_table(args.opportunities, "opportunities", labels, checks)
    checks["rows"]["opportunities"] = len(rows)
    if not rows:
        raise BadInput("opportunities: no rows")
    hist_rows, act_rows, role_rows, u_rows = [], [], [], []
    if args.stage_history:
        hist_rows, _ = read_table(args.stage_history, "stage_history", labels, checks)
        checks["rows"]["stage_history"] = len(hist_rows)
    if args.activities:
        act_rows, achosen = read_table(args.activities, "activities", labels, checks)
        checks["rows"]["activities"] = len(act_rows)
    if args.contact_roles:
        role_rows, _ = read_table(args.contact_roles, "contact_roles", labels, checks)
        checks["rows"]["contact_roles"] = len(role_rows)
    if getattr(args, "usage", None):
        u_rows, _ = read_table(args.usage, "usage", labels, checks)
        checks["rows"]["usage"] = len(u_rows)
    others = dates_rule.agreed({"opportunities": rows, "stage_history": hist_rows, "activities": act_rows, "usage": u_rows})
    o_order = file_order("opportunities", rows, ("created", "close"), checks, cfg, others)
    orders = {"created": o_order, "close": o_order}
    deals, seen = [], set()
    for r in rows:
        oid = r.get("id", "").strip()
        if not oid:
            checks["dropped"]["opportunity without an ID"] += 1
            continue
        if oid in seen:
            checks["dropped"]["duplicate opportunity ID (first row kept)"] += 1
            continue
        seen.add(oid)
        status, ok = norm_status(r.get("status", ""), r.get("stage", ""), cfg, r.get("loss_reason", ""))
        if not ok:
            checks["unrecognised_status"][r.get("status", "")] += 1
        created = parse_date(r.get("created"), orders["created"])
        if not created:
            checks["dropped"]["opportunity without a readable created date"] += 1
            continue
        kinds = {exclusion_kind(x, cfg) for x in (r.get("status", ""), r.get("stage", ""))} - {None}
        if exclusion_kind(r.get("loss_reason", ""), cfg) == "not a deal":
            kinds.add("not a deal")
        deals.append({"id": oid, "account": r.get("account", ""), "type": r.get("type", "").strip(),
                      "segment": r.get("segment", "").strip(), "owner": r.get("owner", ""),
                      "amount": parse_amount(r.get("amount")), "created": created,
                      "close": parse_date(r.get("close"), orders["close"]), "stage": r.get("stage", "").strip(),
                      "status": status,
                      "exclusion": ("not a deal" if "not a deal" in kinds or not kinds else "unqualified")
                      if status == "excluded" else None})
    if not deals:
        raise BadInput("opportunities: no deal with an ID and a readable created date")
    as_of = args.as_of_date
    horder = file_order("stage_history", hist_rows, ("entered",), checks, cfg, others)
    aorder = file_order("activities", act_rows, ("date",), checks, cfg, others)
    hist_rows, act_rows = hist_rows if horder else [], act_rows if aorder else []
    if as_of is None:   # the latest date in the files, so the same files always give the same run
        # events only: an open deal's close date is a plan, not something that happened
        dates = [d["created"] for d in deals] + [d["close"] for d in deals if d["close"] and d["status"] in ("won", "lost")]
        dates += [x for x in (parse_date(r.get("entered"), horder) for r in hist_rows) if x]
        dates += [x for x in (parse_date(r.get("date"), aorder) for r in act_rows) if x]
        as_of = max(dates)
    kept = []
    for d in deals:
        if d["created"] > as_of:
            checks["dropped"]["created after the as-of date"] += 1
            continue
        # a never-a-deal record (duplicate, junk) is never reopened: it was never pipeline. Unqualified ones are,
        # like lost deals (the same as revops-pipeline-health-forecast)
        if d["status"] != "open" and (not d["close"] or d["close"] > as_of) and \
                not (d["status"] == "excluded" and (not d["close"] or d["exclusion"] == "not a deal")):
            if d["close"] and d["close"] > as_of:
                checks["dropped"]["closed after the as-of date (treated as open)"] += 1
                d["status"] = "open"
            else:
                checks["dropped"]["closed without a readable close date (left out of closed-deal numbers)"] += 1
                d["status"] = "closed, no date"
        kept.append(d)
    deals = kept
    by_id = {d["id"]: d for d in deals}
    hist, secs = defaultdict(list), {}
    for r in hist_rows:
        oid, st = r.get("id", "").strip(), r.get("stage", "").strip()
        got = parse_moment(r.get("entered"), horder)
        day = got[0] if got else None
        if not oid or not st:
            continue
        if not day:
            checks["dropped"]["stage entry without a readable date"] += 1
            continue
        if oid not in by_id:
            checks["dropped"]["stage entry for an unknown deal"] += 1
            continue
        if day > as_of:
            checks["dropped"]["stage entry after the as-of date"] += 1
            continue
        if is_exit_stage(st, cfg):
            continue
        d = by_id[oid]
        if d["status"] in ("won", "lost") and day > d["close"]:   # nothing after the outcome is part of the path
            checks["dropped"]["stage entry after the deal closed"] += 1
            continue
        hist[oid].append((st, day))
        if got[1] is not None:   # time of day orders same-day moves; first time seen wins for a repeated entry
            secs.setdefault((oid, st, day), got[1])
    if cfg["stage_order"]:
        order, order_src = list(cfg["stage_order"]), "as you gave it"
    elif hist:
        order, order_src = infer_stage_order(hist), "inferred from stage history"
    else:
        order, order_src = [], "none (no stage history)"
    idx = {s: i for i, s in enumerate(order)}
    # same day: by time of day when the export has one, else in funnel order (a move without a time goes first)
    hist = {k: sorted(v, key=lambda x: (x[1], secs.get((k, x[0], x[1]), -1), idx.get(x[0], len(idx)), x[0]))
            for k, v in sorted(hist.items())}
    deals, hist, excl = apply_exclusions(deals, hist, order, cfg)
    by_id = {d["id"]: d for d in deals}
    for d in deals:   # an open deal's stage as at as-of comes from its history when there is one
        if d["status"] == "open" and d["id"] in hist:
            d["stage"] = hist[d["id"]][-1][0]
    acts = defaultdict(list)
    timeline_acts = []   # every readable activity up to as_of, before or after a deal: the timeline shows all
    if act_rows:
        by_account = defaultdict(list)
        for d in deals:
            if d["account"]:
                by_account[d["account"]].append(d)
        for r in act_rows:
            day, secs_in = parse_moment(r.get("date"), aorder) or (None, None)
            if not day:
                checks["dropped"]["activity without a readable date"] += 1
                continue
            if day > as_of:
                checks["dropped"]["activity after the as-of date"] += 1
                continue
            oid = r.get("id", "").strip()
            t_acct = r.get("account", "").strip() or (by_id[oid]["account"] if oid in by_id else "")
            if t_acct:
                timeline_acts.append({"account": t_acct, "opportunity_id": oid if oid in by_id else "", "date": day,
                                      "secs": secs_in,
                                      "type": r.get("type", ""), "direction": r.get("direction", ""),
                                      "contact": r.get("contact", "").strip()})
            if oid:
                d = by_id.get(oid)
                if not d:
                    checks["dropped"]["activity for an unknown deal"] += 1
                    continue
            else:
                live = [x for x in by_account.get(r.get("account", "").strip(), [])
                        if x["created"] <= day <= (x["close"] if x["status"] in ("won", "lost") else as_of)]
                if len(live) != 1:
                    checks["dropped"]["account-only activity with no single open deal on that date"] += 1
                    continue
                d = live[0]
                checks["dropped"]["account-only activity attached to the one deal open on that date (kept)"] += 1
            if day < d["created"]:
                checks["dropped"]["activity before the deal was created"] += 1
                continue
            if d["status"] in ("won", "lost") and day > d["close"]:
                checks["dropped"]["activity after the deal closed"] += 1
                continue
            acts[d["id"]].append({"date": day, "type": r.get("type", ""), "direction": r.get("direction", ""),
                                  "contact": r.get("contact", "").strip()})
    usage = []
    if getattr(args, "usage", None):
        uorder = file_order("usage", u_rows, ("date",), checks, cfg, others)
        u_rows = u_rows if uorder else []
        usage = [{"account": r.get("account", "").strip(), "date": parse_date(r.get("date"), uorder),
                  "event": r.get("event", "").strip(), "count": parse_amount(r.get("count"))} for r in u_rows]
    roles = defaultdict(dict)
    for r in role_rows:
        oid, c = r.get("id", "").strip(), r.get("contact", "").strip()
        if oid in by_id and c:
            roles[oid][c] = r.get("role", "")
    return {"deals": deals, "by_id": by_id, "hist": hist, "order": order, "order_src": order_src, "acts": acts,
            "exclusions": excl,
            "roles": roles, "as_of": as_of, "checks": checks, "timeline_acts": timeline_acts, "usage": usage, "type_known": "type" in chosen,
            "segment_known": "segment" in chosen, "has_hist": bool(args.stage_history and horder),
            "has_acts": bool(args.activities and aorder), "has_roles": bool(args.contact_roles)}


def apply_exclusions(deals, hist, order, cfg):
    """Take excluded records out of everything. With acceptance_stage set, an Unqualified/Disqualified deal whose
    history reached that stage (or a later one) is a loss, as GitLab allows Unqualified only before acceptance.
    The same rule as revops-pipeline-health-forecast. Returns (deals, history, summary)."""
    acc = cfg.get("acceptance_stage")
    idx = {s: i for i, s in enumerate(order)}
    kept, out = [], Counter()
    for d in deals:
        if d["status"] != "excluded":
            kept.append(d)
            continue
        if d["exclusion"] == "unqualified" and acc in idx and \
                any(s in idx and idx[s] >= idx[acc] for s, _ in hist.get(d["id"], [])):
            d["status"] = "lost"
            out["after_acceptance_counted_lost"] += 1
            kept.append(d)
            continue
        out["not_a_deal" if d["exclusion"] == "not a deal" else "unqualified"] += 1
    ids = {d["id"] for d in kept}
    hist = {k: v for k, v in hist.items() if k in ids}
    return kept, hist, {"excluded": out["not_a_deal"] + out["unqualified"], "not_a_deal": out["not_a_deal"],
                        "unqualified": out["unqualified"],
                        "after_acceptance_counted_lost": out["after_acceptance_counted_lost"],
                        "acceptance_stage": acc if acc in idx else None,
                        "acceptance_stage_unknown": bool(acc) and acc not in idx}


def add_months(day, n):
    m = day.month - 1 + n
    return dt.date(day.year + m // 12, m % 12 + 1, 1)


def closed_window_dates(as_of, quarters, fy_start):
    """(first day, last day, as-of quarter label) of the closed window: the full fiscal quarters before the as-of
    date's quarter, as revops-pipeline-health-forecast counts them. A fiscal
    year is named for the calendar year it ends in (FY2027-Q4); a calendar year has no FY."""
    start_year = as_of.year if as_of.month >= fy_start else as_of.year - 1
    fy = start_year if fy_start == 1 else start_year + 1
    q = (as_of.month - fy_start) % 12 // 3 + 1
    q_start = add_months(dt.date(start_year, fy_start, 1), 3 * (q - 1))
    return add_months(q_start, -3 * quarters), q_start - dt.timedelta(days=1), \
        f"{'' if fy_start == 1 else 'FY'}{fy}-Q{q}"


def effective_window(cfg, as_of):
    """cfg with closed_from / closed_to set for this run, and the sentence the report uses."""
    cfg = dict(cfg)
    if cfg["closed_from"] or cfg["closed_to"]:
        cfg["closed_window_text"] = (f"closed {cfg['closed_from'] or 'any time'} to {cfg['closed_to'] or as_of} "
                                     "(the dates set for this run)")
        cfg["closed_window_mode"] = "dates"
    elif cfg["closed_window"] == "all":
        cfg["closed_window_text"] = "every closed deal (as asked for this run)"
        cfg["closed_window_mode"] = "all"
    else:
        a, b, label = closed_window_dates(as_of, cfg["history_quarters"], cfg["fiscal_year_start_month"])
        cfg["closed_from"], cfg["closed_to"] = a, b
        cfg["closed_window_text"] = (f"closed {a} to {b} (the {cfg['history_quarters']} full quarters before {label}, "
                                     "as the pipeline forecast counts them; a run can count every closed deal instead)")
        cfg["closed_window_mode"] = "quarters"
    return cfg


def in_scope(d, cfg):
    """Open deals, and closed deals inside the closed window (closed_from / closed_to when set)."""
    if d["status"] == "open":
        return True
    if d["status"] not in ("won", "lost"):
        return False
    return (cfg["closed_from"] is None or d["close"] >= cfg["closed_from"]) and \
        (cfg["closed_to"] is None or d["close"] <= cfg["closed_to"])


# ---------- stage conversion ----------

def conversion(hist, deals, order):
    """Per stage over closed deals with history: reached (entered the stage or any later one), advanced
    (reached the next stage), won among reached. Stages outside the order are ignored."""
    idx = {s: i for i, s in enumerate(order)}
    reached, won, entered, later, skipped = Counter(), Counter(), Counter(), Counter(), Counter()
    for d in deals:
        got = {s for s, _ in hist.get(d["id"], []) if s in idx}
        if not got:
            continue
        top = max(idx[s] for s in got)
        for s in order[:top + 1]:
            reached[s] += 1
            won[s] += d["status"] == "won"
            entered[s] += s in got
            if idx[s] < top:
                later[s] += 1
                skipped[s] += s not in got
    rows = []
    for i, s in enumerate(order):
        nxt = order[i + 1] if i + 1 < len(order) else None
        adv = reached[nxt] if nxt else None
        lo, hi = ci(adv, reached[s]) if nxt else (None, None)
        wlo, whi = ci(won[s], reached[s])
        rows.append({"order": i + 1, "stage": s, "next_stage": nxt or "", "reached": reached[s], "advanced": adv,
                     "conversion": round(adv / reached[s], 3) if nxt and reached[s] else None,
                     "n": reached[s], "conversion_low": lo, "conversion_high": hi,
                     "won": won[s], "win_rate": round(won[s] / reached[s], 3) if reached[s] else None,
                     "win_rate_low": wlo, "win_rate_high": whi, "entered": entered[s],
                     "skipped_share": round(skipped[s] / later[s], 3) if later[s] else None})
    return rows


def entry_cohorts(hist, deals, order, start, end, cfg):
    """The wiki's cohort view (metrics/opportunity-stage-conversion.md): per stage, the deals that reached it (entered it
    or a later stage, so a skipped stage is passed on the day of the later entry) on a day from start to end (both
    included; None = no bound), followed to the as-of date whatever their close date. advanced = reached a later stage;
    open = still open without having advanced. By value uses each deal's current amount. The same rule as
    revops-pipeline-health-forecast's entry cohorts."""
    idx = {s: i for i, s in enumerate(order)}
    n = len(order)
    cnt = {k: [0] * n for k in ("entered", "advanced", "open", "won", "lost")}
    val = {k: [0.0] * n for k in ("entered", "advanced")}
    for d in deals:
        if d["status"] not in ("won", "lost", "open"):
            continue
        got = [(idx[s], day) for s, day in hist.get(d["id"], []) if s in idx]
        if not got:
            continue
        top = max(i for i, _ in got)
        for i in range(top + 1):
            day = min(x for j, x in got if j >= i)
            if (start is not None and day < start) or (end is not None and day > end):
                continue
            a = d.get("amount") or 0.0
            cnt["entered"][i] += 1
            val["entered"][i] += a
            if i < top:
                cnt["advanced"][i] += 1
                val["advanced"][i] += a
            else:
                cnt[d["status"]][i] += 1
    rows = []
    for i, s in enumerate(order):
        e, adv, op = cnt["entered"][i], cnt["advanced"][i], cnt["open"][i]
        last = i + 1 == n
        lo, hi = ci(adv, e) if e and not last else (None, None)
        rows.append({"order": i + 1, "stage": s, "entered": e, "advanced": None if last else adv, "open": op,
                     "won_without_advancing": cnt["won"][i], "lost_without_advancing": cnt["lost"][i],
                     "conversion": round(adv / e, 3) if e and not last else None,
                     "conversion_low": lo, "conversion_high": hi,
                     "conversion_value": round(val["advanced"][i] / val["entered"][i], 3)
                     if val["entered"][i] and not last else None,
                     "entered_amount": val["entered"][i], "advanced_amount": None if last else val["advanced"][i],
                     "open_share": round(op / e, 3) if e else None,
                     "maturing": bool(e) and op / e > cfg["cohort_open_flag"],
                     "small_sample": e < cfg["small_sample_n"]})
    return rows


COHORT_KEYS = (("cohort_entered", "entered"), ("cohort_advanced", "advanced"), ("cohort_open", "open"),
               ("cohort_conversion", "conversion"), ("cohort_conversion_low", "conversion_low"),
               ("cohort_conversion_high", "conversion_high"), ("cohort_conversion_value", "conversion_value"),
               ("cohort_maturing", "maturing"))


def conversion_table(data, cfg, closed, deals=None):
    """Overall, by type and by segment, with each group's conversion tested against all other deals."""
    hist, order, small = data["hist"], data["order"], cfg["small_sample_n"]
    out = []
    pool = [d for d in (deals if deals is not None else closed) if d["status"] in ("won", "lost", "open")]

    def cohort(members):   # entry cohorts over the same window as the closed deals, open deals included
        return {r["stage"]: {k: r[x] for k, x in COHORT_KEYS}
                for r in entry_cohorts(hist, members, order, cfg.get("closed_from"), cfg.get("closed_to"), cfg)}
    every = cohort(pool)
    for r in conversion(hist, closed, order):
        out.append({"group_by": "overall", "group": "all", **r, "small_sample": r["n"] < small, **every[r["stage"]]})
    tests = []
    for key, known in (("type", data["type_known"]), ("segment", data["segment_known"])):
        if not known:
            continue
        groups = sorted({d[key] or "(blank)" for d in closed})
        members = {g: [d for d in closed if (d[key] or "(blank)") == g] for g in groups}
        own = {g: {r["stage"]: r for r in conversion(hist, members[g], order)} for g in groups}
        cohorts = {g: cohort([d for d in pool if (d[key] or "(blank)") == g]) for g in groups}
        # a group that mostly skips a stage passes it by skipping: it is no comparison pool for that stage
        skippers = {s_: {g for g in groups if (own[g][s_]["skipped_share"] or 0) >= cfg["skip_flag"]} for s_ in order}
        for g in groups:
            for s_ in order:
                r = own[g][s_]
                if not r["n"]:
                    continue
                rest = [d for h_ in groups if h_ != g and h_ not in skippers[s_] for d in members[h_]]
                o = {x["stage"]: x for x in conversion(hist, rest, order)}[s_]
                row = {"group_by": key, "group": g, **r, **cohorts[g][s_], "small_sample": r["n"] < small,
                       "rest_advanced": o["advanced"], "rest_n": o["n"], "rest_conversion": o["conversion"]}
                if r["advanced"] is not None:
                    if g in skippers[s_]:
                        row["verdict"] = "mostly skipped"   # deals that skip a stage count as advancing through it
                    elif not o["n"]:
                        row["verdict"] = "no comparison group"
                    else:
                        row["p_value"] = two_proportion_p(r["advanced"], r["n"], o["advanced"], o["n"])
                        if r["n"] >= small and o["n"] >= small:
                            tests.append(row)
                        else:   # "small sample" only on a row that is small itself, as its small_sample column says
                            row["verdict"] = "small sample" if r["n"] < small else "small comparison group"
                out.append(row)
    m = len(tests)
    for row in tests:   # Bonferroni across every group-and-stage comparison with enough deals
        if row["p_value"] < cfg["alpha"] / m:
            row["verdict"] = "higher than the rest" if row["conversion"] > row["rest_conversion"] else "lower than the rest"
        else:
            row["verdict"] = "no clear difference"
    return out, m


# ---------- transitions, deaths, loops, skips ----------

END_NAME = {"won": "Won", "lost": "Lost", "open": "Open"}


def transitions(hist, deals, order):
    """From -> to over each deal's stage path (consecutive repeats once), from Start to its end (Won, Lost or
    Open at as-of). Kinds: start, forward (next stage), skip (jumps over stages), back, end, other (a stage
    outside the order)."""
    idx = {s: i for i, s in enumerate(order)}
    count, who = Counter(), defaultdict(set)
    loops = defaultdict(Counter)
    lost_here, entered = Counter(), Counter()
    lost_total = 0
    for d in sorted(deals, key=lambda x: x["id"]):
        seq = collapse(hist.get(d["id"], []))
        if not seq or d["status"] not in END_NAME:
            continue
        path = ["Start"] + seq + [END_NAME[d["status"]]]
        for a, b in zip(path, path[1:]):
            count[(a, b)] += 1
            who[(a, b)].add(d["id"])
        for pat in sorted({f"{seq[i]} -> {seq[i + 1]} -> {seq[i]}" for i in range(len(seq) - 2) if is_loop(seq, i, idx)}):
            loops[pat][d["status"]] += 1
        if d["status"] in ("won", "lost"):
            for s in set(seq):
                entered[s] += 1
        if d["status"] == "lost":
            lost_total += 1
            lost_here[seq[-1]] += 1
    out_of = Counter()
    for (a, _), c in count.items():
        out_of[a] += c

    def kind(a, b):
        if a == "Start":
            return "start"
        if b in END_NAME.values():
            return "end"
        if a in idx and b in idx:
            step = idx[b] - idx[a]
            return "forward" if step == 1 else "skip" if step > 1 else "back"
        return "other"

    pos = {s: i for i, s in enumerate(["Start"] + order)}
    end_pos = {"Won": 0, "Lost": 1, "Open": 2}
    matrix = [{"from_stage": a, "to_stage": b, "kind": kind(a, b), "count": c, "deals": len(who[(a, b)]),
               "share": round(c / out_of[a], 3), "from_total": out_of[a], "share_low": ci(c, out_of[a])[0],
               "share_high": ci(c, out_of[a])[1]}
              for (a, b), c in sorted(count.items(), key=lambda x: (pos.get(x[0][0], len(pos)), x[0][0],
                                                                     end_pos.get(x[0][1], -1), pos.get(x[0][1], len(pos)),
                                                                     x[0][1]))]
    stages = list(order) + sorted(s for s in set(entered) | set(lost_here) if s not in idx)
    deaths = []
    for s in stages:
        if not entered[s]:
            continue
        lo, hi = ci(lost_here[s], entered[s])
        deaths.append({"stage": s, "lost_here": lost_here[s],
                       "share_of_lost": round(lost_here[s] / lost_total, 3) if lost_total else None,
                       "entered": entered[s], "died_share": round(lost_here[s] / entered[s], 3),
                       "died_low": lo, "died_high": hi})
    skip_rows = []
    skipped = defaultdict(lambda: defaultdict(set))
    for d in deals:
        seq = collapse(hist.get(d["id"], []))
        if d["status"] not in END_NAME:
            continue
        for a, b in zip(seq, seq[1:]):
            if a in idx and b in idx and idx[b] - idx[a] > 1:
                for s in order[idx[a] + 1:idx[b]]:
                    skipped[s][d["status"]].add(d["id"])
    for s in order:
        if s in skipped:
            by = skipped[s]
            skip_rows.append({"stage": s, "deals": len(set().union(*by.values())), "won": len(by["won"]),
                              "lost": len(by["lost"]), "open": len(by["open"])})
    loop_rows = sorted(({"pattern": p, "deals": sum(c.values()), "won": c["won"], "lost": c["lost"], "open": c["open"]}
                        for p, c in loops.items()), key=lambda r: (-r["deals"], r["pattern"]))
    return {"matrix": matrix, "deaths": deaths, "loops": loop_rows, "skips": skip_rows, "lost_total": lost_total}


TRANS_HEAD = ["from_stage", "to_stage", "kind", "count", "deals", "share", "from_total", "share_low", "share_high"]


# ---------- per-deal engagement ----------

# Not a conversation although a meeting word is in it: a page visit, a system sync, a file.
NO_TALK = re.compile(r"\b(web|website|web ?page|page|site page)s? visit|\b(data|crm|calendar|contacts?|system|salesforce|hubspot|accounts?|"
                     r"email) sync\b|\b(presentation|training|workshop|demo|video) (sent|shared|downloaded|viewed|material\w*|registration)")


def comm_kind(t, cfg):
    """email, call or meeting when the activity type contains one of that kind's words; None otherwise. A phrase
    ("video call") wins over a single word, and "=teams" matches only the whole type."""
    return _comm_kind(t, tuple((k, tuple(cfg["comm_types"].get(k, []))) for k in ("email", "call", "meeting")))


@functools.lru_cache(maxsize=4096)     # an export has few activity types and many activities
def _comm_kind(t, words):
    tt = _text(t)
    if NO_TALK.search(tt):
        return None
    for k, ws in words:
        for w in ws:
            if (w.startswith("=") and tt == _text(w[1:])) or \
                    (" " in _text(w) and re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", tt)):
                return k
    for k, ws in words:
        for w in ws:
            if re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", tt):
                return k
    return None


@functools.lru_cache(maxsize=4096)
def direction(s):
    t = _text(s)
    if re.match(r"(in|inb\w*|incom\w*|received|reply|replied)\b(?! person| progress)", t):
        return "inbound"
    if re.match(r"(out|outb\w*|outg\w*|sent)\b", t):
        return "outbound"
    return None


ENGAGED_MEANS = {"scarce": "attended a meeting or replied (inbound); nearly every email and call is marked outbound, so the "
                           "export may leave replies out, and deals where a reply would change the answer are not assessed",
                 True: "attended a meeting or replied (inbound); a contact we only emailed or called is touched, not engaged",
                 False: "any logged activity, because no activity says inbound or outbound; this can run high",
                 "few": "any logged activity, because too few emails and calls say who wrote to whom, "
                        "so a missing reply proves nothing; this can run high"}
NOT_HELD = re.compile(r"cancel|no[ -]?show|declined|invit|reschedul|missed|postponed")
WAS_NOT = re.compile(r"\b(not|never|didn.?t|wasn.?t|un)( \w+)? ?(attend\w*|held|completed|happen\w*|take place|took place)")
CRM_EVENT = re.compile(r"^(calendar )?events?\b(?!.*(regist|invit|sign ?up|rsvp))")   # Salesforce's calendar object: they met
HELD = re.compile(r"\b(attended|held|completed|took place)\b")


def meeting_held(activity_type):
    """A meeting counts unless its type says it didn't happen; "Invited & attended" did."""
    t = _text(activity_type)
    return not WAS_NOT.search(t) and bool(HELD.search(t) or not NOT_HELD.search(t))


DIRECTION_SHARE, INBOUND_SHARE, INBOUND_MIN = 0.5, 0.05, 10       # [pack default]
SMALL_INBOUND_SHARE = 0.2                                         # [pack default] a file too small for 10 replies


def direction_use(acts, cfg):
    """Can this export show a reply? "mode" True: yes, it says the direction of more than half of its emails and calls,
    and replies are a real share of them (at least 5% and 10 of them; in a file too small for 10 at least a fifth).
    "scarce": most have a direction but replies are missing or too few to trust, so one inbound row must not turn all the
    other contacts into people who never answered; what a reply could change is not assessed. False: the export doesn't
    say who wrote to whom, so any activity counts."""
    said = [(direction(a["direction"]), comm_kind(a["type"], cfg)) for a in acts]
    sent = [x for x, k in said if k in ("email", "call")]
    stated, inbound = sum(1 for x in sent if x), sent.count("inbound")
    real = (inbound >= INBOUND_MIN and inbound >= INBOUND_SHARE * len(sent)) or (
        inbound > 0 and inbound >= SMALL_INBOUND_SHARE * len(sent))
    mode = False if stated <= DIRECTION_SHARE * len(sent) else True if real else "scarce"
    return {"used": mode is True, "mode": {True: "used", "scarce": "too few replies", False: "not stated"}[mode],
            "emails_and_calls": len(sent), "with_direction": stated,
            "share_with_direction": round(stated / len(sent), 3) if sent else None, "inbound": inbound,
            "why": "" if mode is True or not any(x for x, _ in said) else
            f"{stated} of {len(sent)} emails and calls say inbound or outbound, {inbound} of them inbound"}, mode


# Types that are known not to be a meeting, so they are never listed as a type that may be one.
KNOWN_OTHER = re.compile(r"\b(notes?|tasks?|to ?do|reminder|comment|form|download\w*|page|web|website|click\w*|open(ed|s)?|view\w*|"
                         r"visit\w*|subscri\w*|regist\w*|invit\w*|sign ?up|rsvp|newsletter|ads?|campaign|import\w*|updated?|status|stage|"
                         r"sequence|letter|post|gift|notice|mail\w*|webinar|events?|trade ?show|booth|summit|conference|usage|login|"
                         r"trial|contract|proposal|quote|document|survey|sync)\b")
MESSAGE = re.compile(r"\b(linked ?in|sms|text|whats ?app|chat|messages?|messaging|slack|social|in ?mail|voice ?mail|dm)\b")


def unread_type(t, cfg):
    """An activity type that may be a meeting in words the settings don't have ("Stammtisch")."""
    tt = _text(t)
    return bool(tt) and not comm_kind(t, cfg) and not (KNOWN_OTHER.search(tt) or MESSAGE.search(tt) or NO_TALK.search(tt))


def is_engagement(act, kind, by_direction):
    """Did the buyer take part? The wiki's rule (metrics/stakeholders-per-opportunity.md): the contact attended a
    meeting or replied. So a meeting that was held, or anything inbound; an email or call we sent only touches them.
    by_direction False (the export says nowhere who wrote to whom): a reply can't be seen, so any activity counts."""
    if not by_direction:
        return True
    return direction(act["direction"]) == "inbound" or (
        (kind == "meeting" or CRM_EVENT.match(_text(act["type"]))) and meeting_held(act["type"]))


def is_unknown(act, kind, by_direction, cfg=DEFAULTS):
    """May this contact have taken part, for all the file says? An email, call or message with no direction in a file that
    gives it for most; one we sent, in a file with too few replies to trust ("scarce"); or a type that may be a meeting."""
    if not by_direction:
        return False
    if kind in ("email", "call") or (kind is None and MESSAGE.search(_text(act["type"]))):
        way = direction(act["direction"])
        return way is None or (by_direction == "scarce" and way == "outbound")
    return unread_type(act["type"], cfg) and meeting_held(act["type"])


def deal_metrics(d, entries, acts, roles, order, cfg, as_of, by_direction=True):
    """Every engagement and timing variable for one deal. Activity is already cut to created..close (as-of
    for open deals)."""
    closed = d["status"] in ("won", "lost")
    end = d["close"] if closed else as_of
    life = (end - d["created"]).days
    acts = sorted(acts, key=lambda a: (a["date"], a["type"], a["contact"]))
    kinds = [comm_kind(a["type"], cfg) for a in acts]
    comm_days = sorted({a["date"] for a, k in zip(acts, kinds) if k})
    touched = {a["contact"] for a in acts if a["contact"]}
    met = [a for a, k in zip(acts, kinds) if a["contact"] and is_engagement(a, k, by_direction)]
    contacts = {a["contact"] for a in met}
    maybe = [a for a, k in zip(acts, kinds) if a["contact"] and is_unknown(a, k, by_direction, cfg)]
    unsure = {a["contact"] for a in maybe} - contacts
    dirs = Counter(direction(a["direction"]) for a in acts)
    gaps = [(b - a).days for a, b in zip(comm_days, comm_days[1:])]
    marks = [d["created"]] + comm_days + [end]
    v = {"life_days": life, "outcome": d["status"],
         "contacts_engaged": len(contacts), "contacts_touched": len(touched), "contacts_with_roles": len(roles),
         "contacts_engaged_with_role": len(contacts & set(roles)),
         "touchpoints": len(acts), "emails": kinds.count("email"), "calls": kinds.count("call"),
         "meetings": kinds.count("meeting"), "communications": sum(1 for k in kinds if k),
         "inbound": dirs["inbound"], "outbound": dirs["outbound"],
         "median_gap_days": median(gaps), "max_gap_days": max(gaps) if gaps else None,
         "longest_silence_days": max((b - a).days for a, b in zip(marks, marks[1:])),
         "days_since_last_comm": (end - comm_days[-1]).days if comm_days else None}
    weeks = max(life, 7) / 7
    v["communications_per_week"] = round(v["communications"] / weeks, 2)
    v["touchpoints_per_week"] = round(v["touchpoints"] / weeks, 2)
    # stage path: consecutive repeats are one visit, starting at the first entry
    path = []
    for s, day in entries:
        if not path or path[-1][0] != s:
            path.append((s, day))
    seq = [s for s, _ in path]
    idx = {s: i for i, s in enumerate(order)}
    visits = []
    for i, (s, start) in enumerate(path):
        stop = path[i + 1][1] if i + 1 < len(path) else (d["close"] if closed else None)
        if stop is not None and stop >= start:
            visits.append((s, (stop - start).days))
    days_in = defaultdict(int)
    for s, n in visits:
        days_in[s] += n
    changes = [(b - a).days for (_, a), (_, b) in zip(path, path[1:])]
    to_change = []
    for s, day in path[1:]:
        before = [c for c in comm_days if c <= day]
        if before:
            to_change.append((day - before[-1]).days)
    v.update({"stage_entries": len(entries), "current_stage": seq[-1] if seq else d["stage"],
              "current_stage_days": (as_of - path[-1][1]).days if path and not closed else None,
              "loops": sum(1 for i in range(len(seq) - 2) if is_loop(seq, i, idx)),
              "skipped_stages": sum(idx[b] - idx[a] - 1 for a, b in zip(seq, seq[1:])
                                    if a in idx and b in idx and idx[b] - idx[a] > 1),
              "moves_back": sum(1 for a, b in zip(seq, seq[1:]) if a in idx and b in idx and idx[b] < idx[a]),
              "days_in": dict(days_in), "visits": visits,
              "median_days_between_stage_changes": median(changes),
              "median_days_last_comm_to_stage_change": median(to_change),
              "max_days_last_comm_to_stage_change": max(to_change) if to_change else None})
    now = seq[-1] if seq else d["stage"]
    dm = decision_makers(d, path, met, roles, order, cfg, end, len(contacts), now)
    if unsure:      # what an unmarked email or call could change can't be told
        most = decision_makers(d, path, met + maybe, roles, order, cfg, end, len(contacts | unsure), now)
        dm = {k: x if x == most[k] else None for k, x in dm.items()}
    v.update(dm)
    only_unknown = bool(unsure) and (by_direction == "scarce" or (not contacts and unsure == touched))
    v["engagement_unknown_contacts"] = len(unsure)
    v["early_dm_open"] = bool(unsure) and dm["dm_engaged_by_stage2"] is None and most["dm_engaged_by_stage2"] is not None
    v["engagement_not_assessed"] = [k for k, x in (("contacts engaged", only_unknown), (
        "single-threaded", unsure and dm["single_threaded"] is None and now in idx and
        late_index(order, cfg) is not None and idx[now] >= late_index(order, cfg))) if x]
    if only_unknown:
        v["contacts_engaged"] = v["contacts_engaged_with_role"] = None
    n = cfg["early_window_days"]
    v["in_early_window"] = life >= n
    if life >= n:
        stop = d["created"] + dt.timedelta(days=n)
        w = [(a, k) for a, k in zip(acts, kinds) if a["date"] < stop]
        v.update({"window_contacts_engaged": None if only_unknown else len({a["contact"] for a in met if a["date"] < stop}),
                  "window_contacts_touched": len({a["contact"] for a, _ in w if a["contact"]}),
                  "window_communications": sum(1 for _, k in w if k),
                  "window_meetings": sum(1 for _, k in w if k == "meeting"), "window_touchpoints": len(w)})
    else:
        v.update({"window_contacts_engaged": None, "window_contacts_touched": None, "window_communications": None, "window_meetings": None,
                  "window_touchpoints": None})
    return v


def is_decision_maker(role, cfg):
    t = _text(role)
    return any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", t) for w in cfg["decision_maker_words"])


def late_index(order, cfg):
    """Index of the first late stage: late_stage when set, else the second half of the stage order."""
    if cfg.get("late_stage") in order:
        return order.index(cfg["late_stage"])
    return len(order) // 2 if order else None


def unknown_lines(na):
    """The deals where an email, call or type the file doesn't explain could change the answer."""
    out = []
    for what, ids in na.items():
        if ids:
            out += [f"Not assessed, {what}: {len(ids)} deal{'s' * (len(ids) != 1)} where emails or calls with no "
                    "reply on record, or activity types that may be meetings, could change the answer: " + ", ".join(ids[:20]) + (" and more" if len(ids) > 20 else "") + ".", ""]
    return out


def decision_makers(d, path, met, roles, order, cfg, end, n_contacts, current):
    """met: the activities a contact took part in (is_engagement).
    dm_engaged: a contact whose role reads as a decision-maker attended or replied; dm_engaged_by_stage2: before the
    deal entered its third stage (end of stage 2, the cut in the wiki's early decision-maker rate);
    single_threaded: at or past the first late stage with one engaged contact or fewer, or no engaged
    decision-maker. None when it can't be told (no contact roles, or not at a late stage yet)."""
    out = {"dm_engaged": None, "dm_engaged_by_stage2": None, "single_threaded": None}
    idx = {s: i for i, s in enumerate(order)}
    if roles:
        dms = {c for c, r in roles.items() if is_decision_maker(r, cfg)}
        dm_days = [a["date"] for a in met if a["contact"] in dms]
        out["dm_engaged"] = bool(dm_days)
        if any(s in idx and idx[s] >= 1 for s, _ in path):   # reached stage 2: the rate's denominator
            stage3 = next((day for s, day in path if s in idx and idx[s] >= 2), None)
            cut = stage3 or end
            out["dm_engaged_by_stage2"] = any(x < cut if stage3 else x <= cut for x in dm_days)
    li = late_index(order, cfg)
    if li is not None and current in idx and idx[current] >= li:
        out["single_threaded"] = n_contacts <= 1 or out["dm_engaged"] is False
    return out


UNKNOWN_SHARE = 0.05    # a rate is given while at most this share of its deals can't be told


def single_threading(recs, by_type=True):
    """Open deals at a late stage, and those that are single-threaded; plus the early decision-maker rate and
    win rates with and without one (closed deals that reached stage 2), and the rate per deal type (the wiki reports
    new business and expansion apart), each under the same not-assessed rule."""
    late = [r for r in recs if r["outcome"] == "open" and r.get("single_threaded") is not None]
    st = sorted(r["opportunity_id"] for r in late if r["single_threaded"])
    reached = [r for r in recs if r.get("dm_engaged_by_stage2") is not None]
    closed = [r for r in reached if r["outcome"] in ("won", "lost")]
    with_dm = [r for r in closed if r["dm_engaged_by_stage2"]]
    without = [r for r in closed if not r["dm_engaged_by_stage2"]]
    # leaving out the deals a reply could change biases the rate: only a few may be missing
    unknown = sum(1 for r in recs if r.get("early_dm_open"))
    if unknown > UNKNOWN_SHARE * (unknown + len(reached)):
        reached, with_dm, without = [], [], []
    out = {"early_dm_not_assessed": unknown, "late_open": len(late), "single_threaded": len(st), "ids": st,
           "early_dm_rate": round(sum(1 for r in reached if r["dm_engaged_by_stage2"]) / len(reached), 3)
           if reached else None, "early_dm_n": len(reached),
           "early_dm_engaged": sum(1 for r in reached if r["dm_engaged_by_stage2"]),
           "won_with_early_dm": [sum(r["outcome"] == "won" for r in with_dm), len(with_dm)],
           "won_without_early_dm": [sum(r["outcome"] == "won" for r in without), len(without)]}
    if by_type:
        types = sorted({r.get("type") or "(blank)" for r in recs})
        out["by_type"] = {}
        for t in types:
            g = single_threading([r for r in recs if (r.get("type") or "(blank)") == t], by_type=False)
            out["by_type"][t] = {k: g[k] for k in ("early_dm_rate", "early_dm_n", "early_dm_engaged", "early_dm_not_assessed",
                                                   "won_with_early_dm", "won_without_early_dm", "late_open",
                                                   "single_threaded")}
    return out


def stakeholders_by_stage(recs, order, basis):
    """The wiki's stakeholders per opportunity (metrics/stakeholders-per-opportunity.md): distinct buyer contacts who
    attended a meeting or replied, summed over open opportunities, / those opportunities, by current stage, for all
    deals and per deal type. A deal whose engagement can't be told (contacts_engaged None) is left out of both sides
    and counted. basis "contact roles": no activities, so contacts linked with a role stand in, and say so."""
    key = "contacts_engaged" if basis == "engaged contacts" else "contacts_with_roles"
    idx = {s: i for i, s in enumerate(order)}
    live = [r for r in recs if r["outcome"] == "open"]
    groups = defaultdict(list)
    for r in live:
        st = r.get("current_stage") or "(blank)"
        groups[("all", st)].append(r)
        groups[(r.get("type") or "(blank)", st)].append(r)
    rows = []
    for (t, st), rs in sorted(groups.items(), key=lambda x: (idx.get(x[0][1], len(idx)), x[0][1], x[0][0] != "all", x[0][0])):
        vals = [r[key] for r in rs if r.get(key) is not None]
        rows.append({"stage": st, "deal_type": t, "open_deals": len(rs), "assessed": len(vals), "contacts": sum(vals),
                     "per_opportunity": round(sum(vals) / len(vals), 2) if vals else None,
                     "median": median(vals), "not_assessed": len(rs) - len(vals), "basis": basis})
    return rows


def cycle_lengths(closed, hist, cfg, type_known, order=()):
    """Median days to close for won and for lost deals, overall and by deal type. With an acceptance stage the clock
    starts when the deal first entered it or a later stage; a deal with no such entry has no acceptance date, so it
    is left out and counted. Without one the clock starts at the created date."""
    acc = cfg.get("acceptance_stage")
    order = list(order)
    accepted = set(order[order.index(acc):]) if acc in order else {acc}

    def start(d):
        if not acc:
            return d["created"]
        days = [day for s, day in hist.get(d["id"], []) if s in accepted]
        return min(days) if days else None

    def block(ds):
        out = {}
        for st in ("won", "lost"):
            mine = [d for d in ds if d["status"] == st and d["close"]]
            days = [(d["close"] - start(d)).days for d in mine if start(d)]
            out.update({f"{st}_median": median(days), f"{st}_n": len(days), f"{st}_without_start": len(mine) - len(days)})
        return out

    out = {"start": f"entry to {acc}" if acc else "created date", "all": block(closed), "by_type": {}}
    if type_known:
        for t in sorted({d["type"] or "(blank)" for d in closed}):
            out["by_type"][t] = block([d for d in closed if (d["type"] or "(blank)") == t])
    return out


# ---------- engagement vs outcome ----------

def band_of(x, bounds, scale=1):
    """The band label for x, given the lower bound of each band ([0, 1, 2, 4] -> 0, 1, 2-3, 4+). With scale 10,
    bounds are in tenths (rates)."""
    lb = [b for b in bounds if b <= x]
    if not lb:
        return f"<{bounds[0] / scale:g}"
    i = bounds.index(lb[-1])
    lo = bounds[i]
    if i + 1 == len(bounds):
        return f"{lo / scale:g}+"
    hi = bounds[i + 1] - 1
    return f"{lo / scale:g}" if hi == lo else f"{lo / scale:g}-{hi / scale:g}"


def tercile_bounds(values):
    """Lower bounds of three bands with about a third of the values each (whole numbers); fewer when values tie."""
    v = sorted(values)
    if not v:
        return []
    n = len(v)
    k1, k2 = v[-(-n // 3) - 1], v[-(-2 * n // 3) - 1]
    out = [v[0]]
    for b in (k1 + 1, k2 + 1):
        if b <= v[-1] and b > out[-1]:
            out.append(b)
    return out


VARIABLES = [("contacts_engaged", "contacts engaged"), ("communications", "communications"),
             ("meetings", "meetings"), ("touchpoints", "touchpoints")]
BASES = ["early window", "full life", "per week"]


def value_key(var, basis):
    if basis == "early window":
        return "window_" + var
    if basis == "per week":
        return var + "_per_week" if var in ("communications", "touchpoints") else None
    return var


def cmh_p(tables):
    """Mantel-Haenszel test (with continuity correction) across 2x2 tables (a, b, c, d) = (high band won, high
    band lost, low band won, low band lost), one per deal type: is there an association inside the types?
    None when no table has both bands and both outcomes."""
    diff = var = 0.0
    for a, b, c, d in tables:
        n = a + b + c + d
        if n < 2:
            continue
        v = (a + b) * (c + d) * (a + c) * (b + d) / (n * n * (n - 1))
        if v <= 0:
            continue
        diff += a - (a + b) * (a + c) / n
        var += v
    if not var:
        return None
    stat = max(0.0, abs(diff) - 0.5) ** 2 / var
    return math.erfc(math.sqrt(stat / 2))


def within_types(pop, key, bounds, scale, low_band, high_band):
    """2x2 tables per deal type for the low and high band of one variable."""
    t = defaultdict(lambda: [0, 0, 0, 0])
    for r in pop:
        x = r.get(key)
        if x is None:
            continue
        band = band_of(int(round(x * scale)), bounds, scale)
        if band not in (low_band, high_band):
            continue
        won = r["outcome"] == "won"
        t[r.get("type") or "(blank)"][(0 if band == high_band else 2) + (0 if won else 1)] += 1
    return {k: tuple(v) for k, v in sorted(t.items())}


def engagement_vs_outcome(recs, cfg):
    """Win rate by band of each variable on three bases. Only the early window (first N days, deals still open
    at day N, nothing after close) can give a finding; full life and per week are shown for contrast, because
    deals that stay open longer collect more of everything."""
    small, rows, verdicts, medians = cfg["small_sample_n"], [], [], []
    closed = [r for r in recs if r["outcome"] in ("won", "lost")]
    pending = []
    for basis in BASES:
        pop = [r for r in closed if basis != "early window" or r["in_early_window"]]
        for var, label in VARIABLES:
            key = value_key(var, basis)
            if not key:
                continue
            vals = [(r[key], r["outcome"] == "won") for r in pop if r.get(key) is not None]
            unknown = sum("contacts engaged" in r.get("engagement_not_assessed", ()) for r in pop) if var == "contacts_engaged" else 0
            if unknown > UNKNOWN_SHARE * len(pop):
                vals = []
                verdicts.append({"variable": var, "label": label, "basis": basis, "bands": 0, "verdict": "not assessed"})
            won_v = [x for x, w in vals if w]
            lost_v = [x for x, w in vals if not w]
            medians.append({"variable": var, "basis": basis, "won_median": median(won_v), "won_n": len(won_v),
                            "lost_median": median(lost_v), "lost_n": len(lost_v)})
            scale = 10 if basis == "per week" else 1
            ints = [(int(round(x * scale)), w) for x, w in vals]
            bounds = list(cfg["contact_bands"]) if var == "contacts_engaged" else tercile_bounds([x for x, _ in ints])
            if not ints or not bounds:
                continue
            groups = defaultdict(lambda: [0, 0])
            for x, w in ints:
                g = groups[band_of(x, bounds, scale)]
                g[0] += 1
                g[1] += w
            labels = [band_of(b, bounds, scale) for b in bounds]
            labels = ([lb for lb in groups if lb.startswith("<")] + [lb for lb in labels if lb in groups])
            brows = []
            for lb in labels:
                n_, w_ = groups[lb]
                lo, hi = ci(w_, n_)
                brows.append({"variable": var, "basis": basis, "band": lb, "deals": n_, "won": w_, "lost": n_ - w_,
                              "win_rate": round(w_ / n_, 3), "win_rate_low": lo, "win_rate_high": hi,
                              "small_sample": n_ < small})
            rows += brows
            ok = [b for b in brows if not b["small_sample"]]
            v = {"variable": var, "label": label, "basis": basis, "bands": len(brows), "_bounds": bounds,
                 "_scale": scale, "_key": key, "_pop": pop}
            if len(brows) < 2:
                v["verdict"] = "one band only"
            elif len(ok) < 2:
                v["verdict"] = "small sample"
            else:
                a, b = ok[0], ok[-1]
                v.update(low_band=a["band"], high_band=b["band"], low=a, high=b,
                         p_value=two_proportion_p(b["won"], b["deals"], a["won"], a["deals"]))
                pending.append(v)
            verdicts.append(v)
    for basis in BASES:   # Bonferroni across the variables tested on each basis
        tested = [v for v in pending if v["basis"] == basis]
        for v in tested:
            v["tests"] = len(tested)
            v["verdict"] = "differs" if v["p_value"] < cfg["alpha"] / len(tested) else "no clear difference"
            v["within_types"], v["stratified_p_value"], v["_tables"] = "not checked: no pooled gap", None, {}
            if v["verdict"] != "differs":
                continue
            # a pooled gap counts only when it also holds inside the deal types (new business, expansion, renewal):
            # types can differ both in activity and in win rate, so type mix alone can make a gap
            tables = within_types(v["_pop"], v["_key"], v["_bounds"], v["_scale"], v["low_band"], v["high_band"])
            v["within_types"] = ("not checked: no deal type values" if set(tables) <= {"(blank)"}
                                 else "one deal type")
            if len(tables) > 1:
                sp = cmh_p(tables.values())
                # stored to 6 decimals like p_value (the last digits differ between platforms' maths libraries);
                # the verdict below uses the unrounded value
                v.update(stratified_p_value=None if sp is None else round(sp, 6), _tables=tables)
                if sp is not None and sp < cfg["alpha"] / len(tested):
                    v["within_types"] = "holds within deal types"
                else:
                    v["within_types"] = "explained by deal-type mix"
                    v["verdict"] = "explained by deal-type mix"
    by = {(v["variable"], v["basis"]): v for v in verdicts}
    findings, exposure_only, type_mix = [], [], []
    for var, label in VARIABLES:
        w = by.get((var, "early window"))
        if w and w["verdict"] in ("differs", "explained by deal-type mix"):
            f = {"variable": var, "label": label, "low_band": w["low_band"], "high_band": w["high_band"],
                 "low_rate": w["low"]["win_rate"], "low_n": w["low"]["deals"], "low_won": w["low"]["won"],
                 "high_rate": w["high"]["win_rate"], "high_n": w["high"]["deals"],
                 "high_won": w["high"]["won"],
                 "direction": "higher" if w["high"]["win_rate"] > w["low"]["win_rate"] else "lower",
                 "p_value": w["p_value"], "tests": w["tests"], "within_types": w["within_types"],
                 "stratified_p_value": w["stratified_p_value"]}
            if w["_tables"]:
                f["types"] = {k: {"high": [t[0], t[0] + t[1]], "low": [t[2], t[2] + t[3]]} for k, t in w["_tables"].items()}
            (type_mix if w["verdict"] == "explained by deal-type mix" else findings).append(f)
        elif any((by.get((var, b)) or {}).get("verdict") == "differs" for b in ("full life", "per week")):
            exposure_only.append({"variable": var, "label": label,
                                  "bases": [b for b in ("full life", "per week")
                                            if (by.get((var, b)) or {}).get("verdict") == "differs"],
                                  "early_window": w["verdict"] if w else "not assessed"})
    for v in verdicts:
        for k in ("low", "high", "_bounds", "_scale", "_key", "_pop", "_tables"):
            v.pop(k, None)
    verdict_of = {(v["variable"], v["basis"]): v for v in verdicts}
    for r in rows:
        r["verdict"], r["p_value"] = band_verdict(r, verdict_of[(r["variable"], r["basis"])]), \
            verdict_of[(r["variable"], r["basis"])].get("p_value")
    return {"rows": rows, "verdicts": verdicts, "medians": medians, "findings": findings,
            "exposure_only": exposure_only, "type_mix": type_mix}


def band_verdict(row, variable_verdict):
    """A band's verdict follows the same small-sample rule as its small_sample column: a band under small_sample_n
    is "small sample" and never judged; a band with enough deals whose variable has no second such band to compare
    with says so, instead of "small sample"."""
    if row["small_sample"]:
        return "small sample"
    v = variable_verdict["verdict"]
    return "no other band with enough deals" if v == "small sample" else v


EVO_HEAD = ["variable", "basis", "band", "deals", "won", "lost", "win_rate", "win_rate_low", "win_rate_high",
            "small_sample", "verdict", "p_value"]


# ---------- stalls ----------

class Benchmarks:
    def __init__(self, by_type, by_stage, cfg):
        self.by_type, self.by_stage, self.cfg = by_type, by_stage, cfg

    def lookup(self, stage, type_):
        q, need = self.cfg["stall_percentile"], self.cfg["stall_min_visits"]
        v = self.by_type.get((stage, type_), [])
        if len(v) >= need:   # no type (no type column, or a blank one): the basis is the stage alone
            return percentile(v, q), f"{stage}, {type_}" if type_ else stage
        v = self.by_stage.get(stage, [])
        if len(v) >= need:
            return percentile(v, q), f"{stage}, all types"
        return None, ""


def stall_benchmarks(won_recs, cfg):
    """Days per completed stage visit in won deals, by stage and deal type and by stage alone."""
    by_type, by_stage = defaultdict(list), defaultdict(list)
    for r in won_recs:
        for s, n in r["visits"]:
            by_type[(s, r["type"])].append(n)
            by_stage[s].append(n)
    return Benchmarks(by_type, by_stage, cfg)


def silence_threshold(won_recs, cfg):
    """(days, basis): config silence_days, else the won deals' P75 longest silence, else the fallback."""
    if cfg["silence_days"]:
        return cfg["silence_days"], "the number of days you set"
    v = [r["longest_silence_days"] for r in won_recs if r.get("longest_silence_days") is not None]
    if len(v) >= cfg["silence_min_won"]:
        return percentile(v, cfg["stall_percentile"]), f"P{cfg['stall_percentile']:g} of won deals' longest silence"
    return cfg["silence_fallback_days"], f"starting value, because fewer than {cfg['silence_min_won']} won deals show one [pack default]"


STALL_HEAD = ["opportunity_id", "account", "type", "segment", "owner", "amount", "stage", "days_in_stage",
              "won_p75_days", "p75_basis", "stage_stall", "days_since_last_comm", "silence_threshold_days",
              "long_silence", "reasons"]


def stalls(open_recs, bench, silence, cfg):
    rows = []
    for r in sorted(open_recs, key=lambda x: x["opportunity_id"]):
        p75, basis = bench.lookup(r["current_stage"], r["type"]) if r["current_stage_days"] is not None else (None, "")
        stage_stall = p75 is not None and r["current_stage_days"] > p75
        quiet = r["days_since_last_comm"] if r["days_since_last_comm"] is not None else r["life_days"]
        long_silence = silence is not None and r.get("has_acts") and quiet > silence
        if not (stage_stall or long_silence):
            continue
        reasons = []
        if stage_stall:
            reasons.append(f"{r['current_stage_days']} days in {r['current_stage']}, won-deal P{cfg['stall_percentile']:g} "
                           f"is {p75} ({basis})")
        if long_silence:
            reasons.append(f"no communication for {quiet} days (threshold {num(silence)})")
        rows.append({"opportunity_id": r["opportunity_id"], "account": r["account"], "type": r["type"],
                     "segment": r["segment"], "owner": r["owner"], "amount": r["amount"], "stage": r["current_stage"],
                     "days_in_stage": r["current_stage_days"], "won_p75_days": p75, "p75_basis": basis,
                     "stage_stall": stage_stall, "days_since_last_comm": quiet,
                     "silence_threshold_days": silence, "long_silence": bool(long_silence), "reasons": "; ".join(reasons)})
    rows.sort(key=lambda x: (-(x["amount"] or 0), x["opportunity_id"]))
    return rows


STAKE_HEAD = ["stage", "deal_type", "open_deals", "assessed", "contacts", "per_opportunity", "median", "not_assessed", "basis"]
CONV_HEAD = ["group_by", "group", "order", "stage", "next_stage", "reached", "advanced", "conversion", "n",
             "conversion_low", "conversion_high", "small_sample", "won", "win_rate", "win_rate_low", "win_rate_high",
             "rest_advanced", "rest_n", "rest_conversion", "p_value", "verdict", "entered", "skipped_share",
             "cohort_entered", "cohort_advanced", "cohort_open", "cohort_conversion", "cohort_conversion_low",
             "cohort_conversion_high", "cohort_conversion_value", "cohort_maturing"]


# ---------- main ----------

def _main(argv=None):
    ap = argparse.ArgumentParser(description="How deals move: transitions, conversion by type, engagement vs outcome, stalls.")
    ap.add_argument("--opportunities", required=True)
    ap.add_argument("--stage-history")
    ap.add_argument("--activities")
    ap.add_argument("--contact-roles")
    ap.add_argument("--usage", help="product usage events: account, date, optional event and count")
    ap.add_argument("--timeline-account", action="append", default=[],
                    help="draw this account's timeline (repeat for more); default: the richest journeys")
    ap.add_argument("--timeline-accounts", type=int, default=3,
                    help="how many account timelines to draw when none is named (default 3; 0 draws none)")
    ap.add_argument("--config")
    ap.add_argument("--as-of")
    ap.add_argument("--closed-window", choices=["quarters", "all"],
                    help="quarters (default): the 4 full quarters before the as-of quarter; all: every closed deal")
    ap.add_argument("--prep", action="store_true")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    try:
        if args.prep:
            return emit(prep(args))
        args.as_of_date = None
        if args.as_of:
            args.as_of_date = parse_date(args.as_of)
            if not args.as_of_date:
                raise BadInput("--as-of must be a date (YYYY-MM-DD)")
        cfg, labels = load_config(args.config)
        global NAMES
        NAMES = rl.Names(labels.get("names"))
        return emit(run(args, cfg, labels))
    except BadInput as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1


def emit(result):
    print(json.dumps(result, sort_keys=True))
    return 0


def path_diff(hist, deals, k, cfg):
    """Won vs lost over the same early window: each closed deal's first k stage entries (consecutive repeats once),
    counted only for deals with at least k + 1 entries, so the stage a deal closed from never enters the window
    (leakage guard) and both groups are compared over the same number of steps."""
    seen = {"won": Counter(), "lost": Counter()}
    size, short = Counter(), 0
    for d in sorted(deals, key=lambda x: x["id"]):
        names = collapse(hist.get(d["id"], []))
        if d["status"] not in ("won", "lost") or not names:
            continue
        if len(names) < k + 1:
            short += 1
            continue
        size[d["status"]] += 1
        w = names[:k]
        for t in {(a, b) for a, b in zip(w, w[1:])}:
            seen[d["status"]][t] += 1
    rows = []
    wn, ln = size["won"], size["lost"]
    for t in set(seen["won"]) | set(seen["lost"]):
        w, l_ = seen["won"][t], seen["lost"][t]
        ws, ls = (w / wn if wn else None), (l_ / ln if ln else None)
        wl, ll = ci(w, wn), ci(l_, ln)
        rows.append({"transition": f"{t[0]} -> {t[1]}", "won_count": w, "won_n": wn,
                     "won_share": None if ws is None else round(ws, 4), "won_low": wl[0], "won_high": wl[1],
                     "lost_count": l_, "lost_n": ln, "lost_share": None if ls is None else round(ls, 4),
                     "lost_low": ll[0], "lost_high": ll[1],
                     "difference": None if ws is None or ls is None else round(ws - ls, 4),
                     "p_value": two_proportion_p(w, wn, l_, ln), "small_sample": min(wn, ln) < cfg["small_sample_n"]})
    rows.sort(key=lambda r: (-abs(r["difference"] or 0), r["transition"]))
    return rows, {"won": wn, "lost": ln, "excluded_short": short, "window": k}


def path_rows_shown(rows):
    """(rows the report shows, how many it leaves out): a move with no difference between won and lost (none
    computable, or under half a percentage point, which the table would print as +0% or -0%, such as 100% vs
    100%) tells nothing apart. path_diff.csv keeps every row."""
    shown = [r for r in rows if r["difference"] is not None and round(abs(r["difference"]) * 100) >= 1]
    return shown, len(rows) - len(shown)


PATH_HEAD = ["transition", "won_count", "won_n", "won_share", "won_low", "won_high", "lost_count", "lost_n",
             "lost_share", "lost_low", "lost_high", "difference", "p_value", "small_sample"]
ENG_BASE = ["opportunity_id", "account", "type", "segment", "owner", "amount", "outcome", "created_date", "close_date",
            "life_days", "current_stage", "current_stage_days", "stage_entries", "loops", "skipped_stages",
            "moves_back", "contacts_engaged", "contacts_touched", "contacts_with_roles", "contacts_engaged_with_role", "touchpoints",
            "emails", "calls", "meetings", "communications", "inbound", "outbound", "median_gap_days",
            "max_gap_days", "longest_silence_days", "days_since_last_comm", "median_days_between_stage_changes",
            "median_days_last_comm_to_stage_change", "max_days_last_comm_to_stage_change", "in_early_window",
            "window_contacts_engaged", "window_communications", "window_meetings", "window_touchpoints",
            "communications_per_week", "touchpoints_per_week", "dm_engaged", "dm_engaged_by_stage2",
            "single_threaded", "window_contacts_touched", "engagement_unknown_contacts"]
ACTIVITY_KEYS = ["engagement_unknown_contacts", "contacts_engaged", "contacts_touched", "window_contacts_touched", "contacts_engaged_with_role", "touchpoints", "emails", "calls", "meetings",
                 "communications", "inbound", "outbound", "median_gap_days", "max_gap_days", "longest_silence_days",
                 "days_since_last_comm", "median_days_last_comm_to_stage_change", "max_days_last_comm_to_stage_change",
                 "window_contacts_engaged", "window_communications", "window_meetings", "window_touchpoints",
                 "communications_per_week", "touchpoints_per_week"]


def run(args, cfg, labels):
    if getattr(args, "closed_window", None):
        cfg = dict(cfg, closed_window=args.closed_window)
    data = load(args, cfg, labels)
    cfg = effective_window(cfg, data["as_of"])
    os.makedirs(args.out, exist_ok=True)
    as_of, order, hist, small = data["as_of"], data["order"], data["hist"], cfg["small_sample_n"]
    scope = [d for d in data["deals"] if in_scope(d, cfg)]
    closed = [d for d in scope if d["status"] in ("won", "lost")]
    opened = [d for d in scope if d["status"] == "open"]
    not_assessed = []
    if not data["has_hist"]:
        not_assessed.append("Transitions, conversion, paths and stage stalls: not assessed ("
                            + ("the stage history's dates can't be read, see the data notes" if args.stage_history else
                               "no stage history file") + ").")
    if not data["type_known"]:
        not_assessed.append("Deal type: not assessed (no type column); conversion by type is left out.")
    if not data["has_acts"]:
        not_assessed.append("Engagement (contacts, communications, gaps) and long silences: not assessed "
                            + ("(the activities' dates can't be read, see the data notes)." if args.activities else
                               "(no activities file)."))
    if "usage" in data["checks"].get("set_aside", []):
        not_assessed.append("Product usage on the timelines: not assessed (its dates can't be read, see the data notes).")
    if not data["has_roles"]:
        not_assessed.append("Contacts with roles: not assessed (no contact roles file).")

    # transitions and conversion
    trans = transitions(hist, scope, order) if hist else {"matrix": [], "deaths": [], "loops": [], "skips": [],
                                                           "lost_total": 0}
    conv, conv_tests = conversion_table(data, cfg, closed, data["deals"]) if hist else ([], 0)
    cohort_rows = entry_cohorts(hist, data["deals"], order, cfg["closed_from"], cfg["closed_to"], cfg) if hist else []
    pdiff, pmeta = path_diff(hist, closed, cfg["path_window"], cfg) if hist else ([], None)

    # per-deal engagement
    recs = []
    way, by_direction = direction_use([a for xs in data["acts"].values() for a in xs], cfg)
    types_unread = Counter(a["type"] for xs in data["acts"].values() for a in xs if unread_type(a["type"], cfg))
    for d in sorted(scope, key=lambda x: x["id"]):
        v = deal_metrics(d, hist.get(d["id"], []), data["acts"].get(d["id"], []), data["roles"].get(d["id"], {}),
                         order, cfg, as_of, by_direction)
        if not data["has_acts"]:
            v.update({k: None for k in ACTIVITY_KEYS + ["dm_engaged", "dm_engaged_by_stage2", "single_threaded"]})
        if not data["has_roles"]:
            v["contacts_with_roles"] = v["contacts_engaged_with_role"] = None
        v.update({"opportunity_id": d["id"], "account": d["account"], "type": d["type"], "segment": d["segment"],
                  "owner": d["owner"], "amount": d["amount"], "created_date": d["created"].isoformat(),
                  "close_date": d["close"].isoformat() if d["close"] else None, "has_acts": data["has_acts"]})
        for s_ in order:
            v["days_in_" + rl.norm_header(s_)] = v["days_in"].get(s_) if hist else None
        recs.append(v)
    eng_head = ENG_BASE + ["days_in_" + rl.norm_header(s_) for s_ in order]
    sh_basis = "engaged contacts" if data["has_acts"] else "contact roles" if data["has_roles"] else None
    stake = stakeholders_by_stage(recs, order, sh_basis) if sh_basis else []
    if sh_basis == "contact roles":
        not_assessed.append("Stakeholders per opportunity from engaged contacts: no activities, so contacts linked with "
                            "a role stand in; that counts people added, not people who met or replied, and runs high.")
    evo = engagement_vs_outcome(recs, cfg) if data["has_acts"] else \
        {"rows": [], "verdicts": [], "medians": [], "findings": [], "exposure_only": [], "type_mix": []}
    role_medians = None
    if data["has_roles"]:
        w_ = [r["contacts_with_roles"] for r in recs if r["outcome"] == "won"]
        l_ = [r["contacts_with_roles"] for r in recs if r["outcome"] == "lost"]
        role_medians = {"won_median": median(w_), "won_n": len(w_), "lost_median": median(l_), "lost_n": len(l_)}

    # stalls
    won_recs = [r for r in recs if r["outcome"] == "won"]
    bench = stall_benchmarks(won_recs, cfg)
    silence, silence_basis = silence_threshold(won_recs, cfg) if data["has_acts"] else (None, "the activities' dates can't be read" if args.activities else "no activities file")
    stalled = stalls([r for r in recs if r["outcome"] == "open"], bench, silence, cfg)

    # files
    write_csv(os.path.join(args.out, "transitions.csv"), TRANS_HEAD, trans["matrix"])
    write_csv(os.path.join(args.out, "conversion_by_type.csv"), CONV_HEAD, conv)
    write_csv(os.path.join(args.out, "deal_engagement.csv"), eng_head, recs)
    write_csv(os.path.join(args.out, "engagement_vs_outcome.csv"), EVO_HEAD, evo["rows"])
    write_csv(os.path.join(args.out, "path_diff.csv"), PATH_HEAD, pdiff)
    write_csv(os.path.join(args.out, "stalled_open_deals.csv"), STALL_HEAD, stalled)
    write_csv(os.path.join(args.out, "stakeholders_by_stage.csv"), STAKE_HEAD, stake)
    timelines = None
    linked = data["has_acts"] and "id" in data["checks"]["columns"].get("activities", {})

    def per_deal(touches):
        rows = tl.deal_rows(data["deals"], touches, as_of)
        for r in rows:
            r["in_closed_window"] = in_scope(data["by_id"][r["opportunity_id"]], cfg)
            if not linked:   # no activities, or none can carry a deal ID: a deal's touchpoints are unknown, not zero
                r["touchpoints"] = r["first_touch"] = r["days_first_touch_to_close"] = None
        return rows

    if data["has_acts"] or data["has_hist"] or data["usage"]:
        u_touch, u_drop = tl.usage_weeks(data["usage"], as_of)
        data["checks"]["dropped"].update(u_drop)
        touches, mstones = tl.build(data["deals"], hist, data["timeline_acts"], u_touch, as_of, cfg["comm_types"])
        deal_rows = per_deal(touches)
        chosen = tl.choose(touches, mstones, getattr(args, "timeline_account", None) or None,
                           getattr(args, "timeline_accounts", 3))
        missing_acct = [a for a in (getattr(args, "timeline_account", None) or []) if a not in chosen]
        timelines = tl.write(args.out, touches, mstones, chosen, as_of, write_csv, deal_rows)
        timelines["not_found"] = missing_acct
        timelines["usage_rows"] = len(data["usage"])
    else:
        not_assessed.append("Account timelines: not assessed (no activities, stage history or usage file).")
        deal_rows = per_deal([])   # the per-deal file needs only the opportunities
        write_csv(os.path.join(args.out, "timeline_deals.csv"), tl.DEAL_HEAD, deal_rows)

    in_window = {d["id"] for d in scope}
    journeys = {"groups": deal_summary([r for r in deal_rows if r["opportunity_id"] in in_window], as_of),
                "deals": sum(1 for r in deal_rows if r["opportunity_id"] in in_window),
                "file": "timeline_deals.csv"}
    conv_findings = [r for r in conv if r.get("verdict") in ("higher than the rest", "lower than the rest")]
    findings = []
    for r in conv_findings:
        findings.append({"kind": "conversion", "group_by": r["group_by"], "group": r["group"], "stage": r["stage"],
                         "conversion": r["conversion"], "n": r["n"], "advanced": r["advanced"],
                         "rest_conversion": r["rest_conversion"], "rest_n": r["rest_n"],
                         "rest_advanced": r["rest_advanced"], "p_value": r["p_value"], "verdict": r["verdict"]})
    for f in evo["findings"]:
        findings.append({"kind": "engagement", **f})
    if stalled:
        findings.append({"kind": "stalls", "open_deals": len(stalled),
                         "stage_stall": sum(1 for r in stalled if r["stage_stall"]),
                         "long_silence": sum(1 for r in stalled if r["long_silence"])})
    checks = data["checks"]
    summary = {
        "skill": "revops-stage-conversion", "as_of": as_of.isoformat(),
        "deals": {"in_scope": len(scope), "open": len(opened), "won": sum(d["status"] == "won" for d in closed),
                  "lost": sum(d["status"] == "lost" for d in closed),
                  "closed_outside_window": sum(1 for d in data["deals"] if d["status"] in ("won", "lost")) - len(closed)},
        "closed_window": {"from": cfg["closed_from"].isoformat() if cfg["closed_from"] else None,
                          "to": cfg["closed_to"].isoformat() if cfg["closed_to"] else None,
                          "mode": cfg["closed_window_mode"], "text": cfg["closed_window_text"]},
        "exclusions": data["exclusions"],
        "single_threading": single_threading(recs) if data["has_acts"] else None,
        # from acceptance only: from the created date it is the Deal journeys table already
        "cycle_length": cycle_lengths(closed, hist, cfg, data["type_known"], order) if cfg["acceptance_stage"] else None,
        "stage_order": order, "stage_order_source": data["order_src"],
        "transitions": {"rows": len(trans["matrix"]), "where_deals_die": trans["deaths"], "loops": trans["loops"],
                        "skipped_stages": trans["skips"]},
        "conversion": {"tests": conv_tests, "differences": conv_findings and [
            {k: r[k] for k in ("group_by", "group", "stage", "conversion", "n", "rest_conversion", "rest_n", "p_value",
                               "verdict")} for r in conv_findings],
            "small_sample_groups": sorted({f"{r['group_by']}: {r['group']}" for r in conv
                                           if r.get("verdict") == "small sample"}),
            "small_comparison_groups": sorted({f"{r['group_by']}: {r['group']}" for r in conv
                                               if r.get("verdict") == "small comparison group"}),
            "small_sample_stages": stages_by_verdict(conv, "small sample"),
            "small_comparison_stages": stages_by_verdict(conv, "small comparison group"),
            "mostly_skipped": sorted(f"{r['group_by']} {r['group']} at {r['stage']}" for r in conv
                                     if r.get("verdict") == "mostly skipped"),
            "basis": "closed deals in the window with stage history (a close-date cohort); the tests use it",
            "entry_cohort": {"from": cfg["closed_from"].isoformat() if cfg["closed_from"] else None,
                             "to": cfg["closed_to"].isoformat() if cfg["closed_to"] else None,
                             "open_flag": cfg["cohort_open_flag"], "rows": cohort_rows,
                             "definition": "deals that entered the stage (or a later one) in the window, open ones "
                                           "included, followed to the as-of date: advanced / entered, by count and by "
                                           "current amount (the wiki's preferred cohort view)"} if hist else None},
        "stakeholders": {"basis": sh_basis, "rows": stake, "file": "stakeholders_by_stage.csv",
                         "definition": "distinct buyer contacts who attended a meeting or replied, summed over open "
                                       "opportunities / those opportunities, by current stage and deal type"
                                       if sh_basis == "engaged contacts" else
                                       "contacts linked with a role per open opportunity (no activities: engagement "
                                       "can't be seen)" if sh_basis else None},
        "engagement": {"early_window_days": cfg["early_window_days"],
                       "engaged_means": None if not data["has_acts"] else ENGAGED_MEANS["few" if way["why"] and not by_direction else by_direction],
                       "direction": way if data["has_acts"] else None,
                       "types_not_read": dict(sorted(types_unread.items())) if data["has_acts"] else None,
                       "not_assessed_deals": {w: sorted(r["opportunity_id"] for r in recs if w in r["engagement_not_assessed"])
                                              for w in ("contacts engaged", "single-threaded")} if data["has_acts"] else None,
                       "window_deals": sum(1 for r in recs if r["outcome"] in ("won", "lost") and r["in_early_window"]),
                       "closed_before_day_n": sum(1 for r in recs if r["outcome"] in ("won", "lost") and not r["in_early_window"]),
                       "verdicts": evo["verdicts"], "medians": evo["medians"], "findings": evo["findings"],
                       "exposure_only": evo["exposure_only"], "type_mix": evo["type_mix"],
                       "contacts_with_roles": role_medians},
        "path_diff": pmeta,
        "stalls": {"open_deals": len(opened), "flagged": len(stalled), "silence_threshold_days": silence,
                   "silence_basis": silence_basis, "percentile": cfg["stall_percentile"],
                   "ids": [r["opportunity_id"] for r in stalled]},
        "findings": findings,
        "deal_journeys": journeys,
        "scopes": scopes(cfg, as_of),
        "timelines": timelines,
        "not_assessed": not_assessed,
        "data_checks": {"rows": checks["rows"], "columns": checks["columns"], "not_matched": checks["not_matched"],
                        **{k: checks[k] for k in ("date_check", "date_notes", "close_notes") if checks.get(k)},
                        "dropped": dict(sorted(checks["dropped"].items())),
                        "unrecognised_status": dict(sorted(checks["unrecognised_status"].items())),
                        "date_order": checks["date_order"], "instruction_like": checks["instruction_like"]},
    }
    with open(os.path.join(args.out, "deal_journeys_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    keep = {d[k] for d in data["deals"] for k in ("type", "segment", "account", "owner") if d[k]} | set(order)
    text = plain_dates(report(summary, data, cfg, trans, conv, evo, pdiff, pmeta, stalled, recs))
    with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(NAMES.text(text, keep=NAMES.protected(keep)) + "\n")
    return {"ok": True, "out": os.path.basename(os.path.normpath(args.out)), "as_of": as_of.isoformat(),
            "deals": len(scope), "findings": len(findings), "stalled": len(stalled)}


OUTCOME_ORDER = {"won": 0, "lost": 1, "open": 2}


def deal_summary(rows, as_of):
    """Cycle length per deal type and outcome: deals, median days created to close and first linked touch to close
    (with how many deals had a linked touch), and for open deals the median days open so far."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r.get("type") or "(no type)", r["outcome"])].append(r)
    out = []
    for (type_, outcome), rs in sorted(groups.items(), key=lambda kv: (kv[0][0], OUTCOME_ORDER.get(kv[0][1], 9))):
        ft = [r["days_first_touch_to_close"] for r in rs if r.get("days_first_touch_to_close") is not None]
        out.append({"type": type_, "outcome": outcome, "deals": len(rs),
                    "median_days": median([r.get("days_created_to_close") for r in rs]),
                    "median_first_touch_days": median(ft), "first_touch_n": len(ft),
                    "median_open_days": median([(as_of - dt.date.fromisoformat(r["created"])).days for r in rs])
                    if outcome == "open" else None})
    return out


def scopes(cfg, as_of):
    """The deals each report section reads, in one line each, so no two sections are read as the same population."""
    if cfg["closed_from"] or cfg["closed_to"]:
        win = f"deals closed {cfg['closed_from'] or 'any time'} to {cfg['closed_to'] or as_of}"
    else:
        win = "every closed deal"
    return {
        "transitions": f"{win} and deals open on {as_of}, with stage history.",
        "conversion": f"{win}, with stage history (open deals are left out).",
        "engagement": f"{win}; the early window keeps only those still open on day {cfg['early_window_days']}.",
        "paths": f"{win} with {cfg['path_window'] + 1}+ stage entries.",
        "stalls": f"deals open on {as_of}; the benchmarks come from won deals among {win}.",
        "deal_journeys": f"{win} and deals open on {as_of}. `timeline_deals.csv` keeps every deal up to the as-of "
                         "date and marks the ones in this scope (in_closed_window).",
        "timelines": f"every deal up to the as-of date ({as_of}), whenever it closed, and every touch up to then. "
                     "The milestone counts here are not limited to the closed window the other sections use.",
    }


VAR_TEXT = {"contacts_engaged": "contacts engaged", "communications": "communications", "meetings": "meetings",
            "touchpoints": "touchpoints"}


def stages_by_verdict(conv, verdict):
    """{"type: New business": [stages in table order]} for the conversion rows with this verdict."""
    out = {}
    for r in conv:
        if r.get("verdict") == verdict:
            out.setdefault(f"{r['group_by']}: {r['group']}", []).append(r["stage"])
    return dict(sorted(out.items()))


def _and(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def too_few_lines(small_stages, comparison_stages, findings, small):
    """The small-sample caveats, each naming its stages: a group can be judged at one stage and too small at a later
    one, and a caveat for the whole group would contradict its finding."""
    found = {}
    for f in findings:
        if f["kind"] == "conversion":
            found.setdefault(f"{f['group_by']}: {f['group']}", []).append(f["stage"])
    out = []
    for g, stages in small_stages.items():
        out.append(f"- Too few deals to judge {g} at {_and(stages)} (under {small} deals)" +
                   (f"; the finding above at {_and(found[g])} stands." if g in found else "."))
    for g, stages in comparison_stages.items():
        out.append(f"- Too few other deals to compare against {g} at {_and(stages)} (under {small} other deals)" +
                   (f"; the finding above at {_and(found[g])} stands." if g in found else "."))
    return out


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


def type_rates(types):
    """The win rates the deal-type mix rests on, from this data: " (won: Expansion 16 of 33, ...)"."""
    got = [f"{t or 'no type'} {x['high'][0] + x['low'][0]} of {x['high'][1] + x['low'][1]}" for t, x in sorted(types.items())]
    return f" (won in these two groups: {', '.join(got)})" if got else ""


BASIS_WORDS = {"full life": "over the deal's full life", "per week": "per week the deal was open"}


def exposure_text(x, n_days):
    """A gap that shows only in counts that grow with the time a deal stays open, and what the equal window says."""
    out = f"Not a finding: win rates by {x['label']} differ when counted {' and '.join(BASIS_WORDS[b] for b in x['bases'])}, but "
    if x["early_window"] == "no clear difference":
        return out + (f"not in its first {n_days} days. Those numbers move with how long a deal stays open; on an equal "
                      "window the gap disappears.")
    return out + (f"there are too few deals to compare on their first {n_days} days. Those numbers move with how long a deal "
                  "stays open, so the gap may be no more than that.")


def report(S, data, cfg, trans, conv, evo, pdiff, pmeta, stalled, recs):
    small, n_days = cfg["small_sample_n"], cfg["early_window_days"]
    dl = S["deals"]
    L = ["# Deal journeys", "",
         f"As of {S['as_of']}. {dl['in_scope']} deals: {dl['won']} won, {dl['lost']} lost, {dl['open']} open.",
         f"Closed deals counted: {S['closed_window']['text']}."
         + (f" {dl['closed_outside_window']} closed outside it are left out." if dl["closed_outside_window"] else ""),
         "Every rate shows n and a 95% Wilson interval; under " + str(small) + " deals it says \"small sample\". "
         "Everything here is association, not cause.", ""]
    L += ["## Findings", ""]
    if not S["findings"]:
        L.append("- None that clears the tests below.")
    for f in S["findings"]:
        if f["kind"] == "conversion":
            L.append(f"- {f['group_by'].capitalize()} {f['group']} converts {rate_txt(f['advanced'], f['n'], small)} at "
                     f"{f['stage']} vs {rate_txt(f['rest_advanced'], f['rest_n'], small)} for all others; "
                     f"{f['verdict']} (p={f['p_value']:.2g}, Bonferroni over {S['conversion']['tests']} comparisons).")
        elif f["kind"] == "engagement":
            L.append(f"- In the first {n_days} days, deals with {f['high_band']} {f['label']} won "
                     f"{rate_txt(f['high_won'], f['high_n'], small)} vs {rate_txt(f['low_won'], f['low_n'], small)} "
                     f"with {f['low_band']}."
                     + (" It holds inside each deal type too." if f.get("within_types") == "holds within deal types" else "")
                     + " Association, not cause.")
        elif f["kind"] == "stalls":
            L.append(f"- {f['open_deals']} open deals look stalled: {f['stage_stall']} past the won-deal "
                     f"P{cfg['stall_percentile']:g} in their stage, {f['long_silence']} in a long silence.")
    for x in S["engagement"]["exposure_only"]:
        L.append("- " + exposure_text(x, n_days))
    for x in S["engagement"]["type_mix"]:
        L.append(f"- Not a finding: in the first {n_days} days, deals with {x['high_band']} {x['label']} won "
                 f"{rate_txt(x['high_won'], x['high_n'], small)} vs {rate_txt(x['low_won'], x['low_n'], small)} with "
                 f"{x['low_band']}, but the gap does not hold inside each deal type: it is explained by deal-type mix"
                 + type_rates(x.get("types") or {}) + ". Read it by type before acting.")
    overall = {r["stage"]: r["conversion"] for r in conv if r["group_by"] == "overall"}
    beats = {f"{r['group_by']} {r['group']} at {r['stage']}" for r in conv if r.get("verdict") == "mostly skipped"
             and all(r["conversion"] > x for x in (overall.get(r["stage"]), r["rest_conversion"]) if x is not None)}
    for g in S["conversion"]["mostly_skipped"]:
        L.append(f"- Not a finding: {g} looks like high conversion only because most of those deals skip the stage, "
                 "and a skipped stage counts as passed (see skipped stages)." if g in beats else
                 f"- Not judged: {g}, because most of those deals skip the stage, and a skipped stage counts as passed "
                 "(see skipped stages).")
    L += too_few_lines(S["conversion"]["small_sample_stages"], S["conversion"]["small_comparison_stages"],
                       S["findings"], small)
    L.append("")

    L += ["## Data", ""]
    ch = S["data_checks"]
    L += [f"- **Dates:** {x}" for x in ch.get("date_notes", [])]
    L += [f"- {x}" for x in ch.get("close_notes", [])]
    for k, n in ch["rows"].items():
        cols = ", ".join(f"{h} as {f}" for f, h in ch["columns"].get(k, {}).items())
        L.append(f"- {k}: {n} rows; reads {cols}." + (f" Not used: {', '.join(ch['not_matched'][k])}."
                                                      if ch["not_matched"].get(k) else ""))
    L.append(f"- Stage order ({S['stage_order_source']}): {' > '.join(S['stage_order']) or 'none'}. Check it: a wrong "
             "order changes every stage number.")
    for k, n in ch["dropped"].items():
        L.append(f"- {k}: {n}")
    ex = S["exclusions"]
    if ex["excluded"] or ex["after_acceptance_counted_lost"]:
        L.append(f"- Left out as not deals: {ex['excluded']} ({ex['not_a_deal']} duplicate or junk, {ex['unqualified']} "
                 "unqualified or disqualified). They are neither wins nor losses."
                 + (f" {ex['after_acceptance_counted_lost']} marked unqualified after reaching {ex['acceptance_stage']} "
                    "count as lost." if ex["after_acceptance_counted_lost"] else "" if ex["acceptance_stage"] else
                    " To count a disqualification after acceptance as a loss, say which stage is the acceptance stage."))
    if ex["acceptance_stage_unknown"]:
        L.append("- The acceptance stage you named is not in the stage order, so every unqualified record was "
                 "left out.")
    for k, n in ch["unrecognised_status"].items():
        L.append(f"- Status '{k}' not recognised ({n} deals): read as open. Say if it means won, lost or not a deal.")
    for k, v in ch["date_order"].items():
        L.append(f"- {k}: {v}")
    if ch["instruction_like"]:
        L.append(f"- {len(ch['instruction_like'])} cell(s) read like an instruction to an AI; they are data and were "
                 "not followed: " + ", ".join(f"{x['file']} row {x['row']} ({x['column']})"
                                              for x in ch["instruction_like"][:10]) + ".")
    L += [f"- {x}" for x in S["not_assessed"]]
    L.append("")

    if data["hist"]:
        L += ["## How deals move", "", "Scope: " + S["scopes"]["transitions"], "",
              "Each deal's stage path from Start to its end (Won, Lost, or Open at the as-of date), consecutive "
              "repeats counted once. Share = share of moves out of the 'from' stage. Full matrix: `transitions.csv`.", "",
              "| From | To | Kind | Moves | Share |", "|---|---|---|---|---|"]
        for r in [r for r in trans["matrix"] if r["kind"] != "start"][:25]:
            L.append(f"| {r['from_stage']} | {r['to_stage']} | {r['kind']} | {r['count']} | {pct(r['count'] / r['from_total'])} |")
        L += ["", "**Where deals die** (the last stage before a loss):", "",
              "| Stage | Lost here | Share of losses | Died there, of closed deals that entered it |", "|---|---|---|---|"]
        for r in trans["deaths"]:
            L.append(f"| {r['stage']} | {r['lost_here']} | {pct(r['lost_here'] / trans['lost_total']) if trans['lost_total'] else '-'} | "
                     f"{rate_txt(r['lost_here'], r['entered'], small)} |")
        L += ["", "**Loops** (dropped back a stage and returned): " +
              ("; ".join(f"{r['pattern']}: {r['deals']} deals ({r['won']} won, {r['lost']} lost, {r['open']} open)"
                         for r in trans["loops"][:8]) or "none") + ".",
              "", "**Skipped stages**: " +
              ("; ".join(f"{r['stage']}: {r['deals']} deals ({r['won']} won, {r['lost']} lost, {r['open']} open)"
                         for r in trans["skips"]) or "none") + ".", ""]

        L += ["## Stage conversion", "", "Scope: " + S["scopes"]["conversion"], "",
              "Closed deals with stage history, picked by close date (a close-date cohort: it leaves out deals still open "
              "and favours fast closers; the entry cohort below doesn't). Reached = entered the stage or any later one; "
              "advanced = reached the next stage. The pipeline report counts stage conversion the same way. Each group is tested "
              f"against all other deals at each stage (two-proportion test, Bonferroni over {S['conversion']['tests']} "
              f"comparisons where both sides have {small}+ deals).", "",
              "| Group | Stage | Reached | Advanced | Conversion | Verdict |", "|---|---|---|---|---|---|"]
        for r in conv:
            if r["advanced"] is None:
                continue
            g = "All" if r["group_by"] == "overall" else f"{r['group_by']}: {r['group']}"
            L.append(f"| {g} | {r['stage']} | {r['reached']} | {r['advanced']} | "
                     f"{rate_txt(r['advanced'], r['reached'], small)} | {r.get('verdict') or ''} |")
        L.append("")
        ec = S["conversion"]["entry_cohort"]
        if ec:
            span = (f"from {ec['from']} to {ec['to']}" if ec["from"] and ec["to"] else
                    f"from {ec['from']} on" if ec["from"] else f"up to {ec['to']}" if ec["to"] else "at any time")
            L += ["**Conversion by entry cohort** (the preferred view): deals that entered each stage (or a later one) "
                  f"{span}, open deals included, followed to the as-of date whatever their close date. Conversion = "
                  "advanced / entered, by count and by value (amount advanced / amount entered, at today's amounts). "
                  f"Where over {ec['open_flag']:.0%} of a cohort is still open at the stage it hasn't run a full cycle yet: "
                  "read its rate as a floor. Per type and segment: the cohort columns in `conversion_by_type.csv`.", "",
                  "| Group | Stage | Entered | Advanced | Still open there | Conversion (count) | Conversion (value) | Full cycle run |",
                  "|---|---|---|---|---|---|---|---|"]
            for r in conv:
                if r["advanced"] is None or r["group_by"] == "segment" or not r.get("cohort_entered"):
                    continue
                g = "All" if r["group_by"] == "overall" else f"{r['group_by']}: {r['group']}"
                L.append(f"| {g} | {r['stage']} | {r['cohort_entered']} | {r['cohort_advanced']} | {r['cohort_open']} | "
                         f"{rate_txt(r['cohort_advanced'], r['cohort_entered'], small)} | {pct(r['cohort_conversion_value'])} | "
                         f"{'no, still maturing' if r['cohort_maturing'] else 'yes'} |")
            L.append("")

    if data["has_acts"]:
        E = S["engagement"]
        L += ["## Engagement and outcome", "", "Scope: " + S["scopes"]["engagement"], "",
              f"Equal early window: the first {n_days} days of each closed deal that was still open on day {n_days} "
              f"({E['window_deals']} deals; {E['closed_before_day_n']} closed sooner and are left out). Activity after "
              "the close date is never counted. Only this window can give a finding: over the full deal life, deals that "
              "stay open longer collect more of everything, so full-life and per-week numbers are shown for contrast "
              "only. Association, not cause. Bands with n under " + str(small) + " are not judged. "
              f"Contacts engaged: {E['engaged_means']}."
              + (f" ({E['direction']['why']}.)" if E["direction"]["why"] else ""), "",
              *(["Activity types not read as an email, call or meeting: " +
                 ", ".join(f"{t} ({n})" for t, n in sorted(E["types_not_read"].items(), key=lambda x: (-x[1], x[0]))[:20]) +
                 ". If one is a meeting, say so and it will be counted as one.", ""] if E["types_not_read"] else []),
              *unknown_lines(E["not_assessed_deals"]),
              *(["Contacts engaged against win rate: not assessed, because too many closed deals are on that list.", ""]
                if any(v["verdict"] == "not assessed" for v in E["verdicts"]) else []),
              "| Variable | Basis | Band | Win rate | Verdict |", "|---|---|---|---|---|"]
        for r in evo["rows"]:
            L.append(f"| {VAR_TEXT[r['variable']]} | {r['basis']} | {r['band']} | "
                     f"{rate_txt(r['won'], r['deals'], small)} | {r['verdict']} |")
        L += ["", "Won vs lost medians:", "", "| Variable | Basis | Won | Lost |", "|---|---|---|---|"]
        for mrow in evo["medians"]:
            L.append(f"| {VAR_TEXT[mrow['variable']]} | {mrow['basis']} | {num(mrow['won_median'])} (n={mrow['won_n']}) "
                     f"| {num(mrow['lost_median'])} (n={mrow['lost_n']}) |")
        if E["contacts_with_roles"]:
            c = E["contacts_with_roles"]
            L.append(f"| contacts with roles | whole deal (roles carry no dates) | {num(c['won_median'])} (n={c['won_n']}) "
                     f"| {num(c['lost_median'])} (n={c['lost_n']}) |")
        L.append("")
        gap = [r for r in recs if r["outcome"] in ("won", "lost")]
        L += ["Timing, closed deals (medians, won / lost): longest silence "
              f"{num(median([r['longest_silence_days'] for r in gap if r['outcome'] == 'won']))} / "
              f"{num(median([r['longest_silence_days'] for r in gap if r['outcome'] == 'lost']))} days; days between "
              f"stage changes {num(median([r['median_days_between_stage_changes'] for r in gap if r['outcome'] == 'won']))} / "
              f"{num(median([r['median_days_between_stage_changes'] for r in gap if r['outcome'] == 'lost']))}; last "
              "communication to stage change "
              f"{num(median([r['median_days_last_comm_to_stage_change'] for r in gap if r['outcome'] == 'won']))} / "
              f"{num(median([r['median_days_last_comm_to_stage_change'] for r in gap if r['outcome'] == 'lost']))}. "
              "Per deal: `deal_engagement.csv`.", ""]

    sh = S["stakeholders"]
    if sh["rows"]:
        L += ["## Stakeholders per open opportunity", "",
              f"Scope: deals open on {S['as_of']}, by their current stage. "
              + ("Stakeholders = distinct buyer contacts who attended a meeting or replied on the deal, summed over its "
                 f"stage's open deals / those deals. Engaged: {S['engagement']['engaged_means']}."
                 if sh["basis"] == "engaged contacts" else
                 "No activities, so this counts contacts linked with a role, not people who met or replied: it runs high.")
              + " Deals where engagement can't be told are left out of both sides and counted. Each deal type has its own "
              "rows. Full table: `stakeholders_by_stage.csv`.", "",
              "| Stage | Deal type | Open deals | Stakeholders per deal | Median | Not assessed |", "|---|---|---|---|---|---|"]
        for r in sh["rows"]:
            L.append(f"| {r['stage']} | {r['deal_type']} | {r['open_deals']} | {num(r['per_opportunity'])} | "
                     f"{num(r['median'])} | {r['not_assessed']} |")
        L.append("")

    st = S["single_threading"]
    if st and (st["late_open"] or st["early_dm_rate"] is not None or st["early_dm_not_assessed"]):
        L += ["## Decision-makers and single-threaded deals", "",
              "Scope: open deals at a late stage at the as-of date; the decision-maker rate over deals in scope that "
              f"reached stage 2. Engaged: {S['engagement']['engaged_means']}.", ""]
        if st["late_open"]:
            L.append(f"- {st['single_threaded']} of {st['late_open']} open late-stage deals are single-threaded (one "
                     "engaged contact or fewer, or no engaged decision-maker)"
                     + (": " + ", ".join(st["ids"][:10]) + (" and more (see the deal engagement file)"
                                                             if len(st["ids"]) > 10 else "")
                        + ". Ask who signs and when they last met us or replied." if st["ids"] else "."))
        if st["early_dm_rate"] is not None:
            w, wo = st["won_with_early_dm"], st["won_without_early_dm"]
            L.append(f"- A decision-maker was engaged by the end of stage 2 on {st['early_dm_rate']:.0%} of "
                     f"{st['early_dm_n']} deals that reached it. Closed deals won {rate_txt(w[0], w[1], small)} with "
                     f"one and {rate_txt(wo[0], wo[1], small)} without. Association, not cause."
                     + (f" {st['early_dm_not_assessed']} more deal{'s are' if st['early_dm_not_assessed'] > 1 else ' is'} left out: "
                        "a reply or meeting the file doesn't show could change the answer." if st["early_dm_not_assessed"] else ""))
        elif st["early_dm_not_assessed"]:
            L.append(f"- Early decision-maker rate: not assessed. On {st['early_dm_not_assessed']} deals that reached stage 2, "
                     "a reply or meeting the file doesn't show could change the answer.")
        typed = [(t, v) for t, v in sorted(st.get("by_type", {}).items()) if v["early_dm_n"] or v["early_dm_not_assessed"]]
        if len(typed) > 1:
            L.append("- By deal type: " + "; ".join(
                f"{t} {rate_txt(v['early_dm_engaged'], v['early_dm_n'], small)}"
                if v["early_dm_rate"] is not None else f"{t} not assessed" for t, v in typed) + ".")
        L.append("")

    if pmeta:
        L += ["## Won vs lost paths, same early window", "", "Scope: " + S["scopes"]["paths"], ""]
        missing = [g for g in ("won", "lost") if not pmeta[g]]
        if missing:
            L.append(f"Not assessed: no {' or '.join(missing)} deals with {pmeta['window'] + 1}+ stage entries, so "
                     "there is nothing to compare against.")
        else:
            L += [f"Each closed deal's first {pmeta['window']} stage entries ({pmeta['won']} won, {pmeta['lost']} lost). "
                  f"Only deals with {pmeta['window'] + 1}+ entries count, so the stage a deal closed from never enters "
                  f"the window; {pmeta['excluded_short']} shorter paths are left out. Associated with winning, not proof."]
            shown, dropped = path_rows_shown(pdiff)
            if shown:
                L += ["", "| Move | Won | Lost | Difference |", "|---|---|---|---|"]
            idx = {s_: i for i, s_ in enumerate(S["stage_order"])}
            skips = []
            for r in shown[:10]:
                a, b = r["transition"].split(" -> ")
                skip = a in idx and b in idx and idx[b] - idx[a] > 1
                if skip:
                    skips.append(r["transition"])
                L.append(f"| {r['transition']}{' (skip)' if skip else ''} | {rate_txt(r['won_count'], r['won_n'], small)} | "
                         f"{rate_txt(r['lost_count'], r['lost_n'], small)} | {r['difference']:+.0%} |")
            if dropped:
                L += ["", (f"{dropped} move{'s' if dropped != 1 else ''} with no difference between won and lost (under "
                           "half a percentage point) "
                           f"{'are' if dropped != 1 else 'is'} left out"
                           + (" (every move here: no move tells won from lost in this window)" if not shown else "")
                           + "; all of them are in `path_diff.csv`.")]
            if skips:
                L += ["", f"Read skips with care ({', '.join(skips)}): a deal that skips a stage needs to get further "
                      f"to have {pmeta['window'] + 1} entries, so the skippers left in the comparison are the ones that "
                      "went on. That favours won deals by construction."]
        L.append("")

    st = S["stalls"]
    L += ["## Stalled open deals", "", "Scope: " + S["scopes"]["stalls"], "",
          f"An open deal is stalled when its days in the current stage pass the won-deal P{cfg['stall_percentile']:g} for "
          f"that stage and deal type (stage alone when the type has fewer than {cfg['stall_min_visits']} won visits), or "
          f"when it has had no communication for longer than {num(st['silence_threshold_days'])} days "
          f"({st['silence_basis']}). Age alone is not a stall. {st['flagged']} of {st['open_deals']} open deals flagged; "
          + ("the 15 largest are below, all are" if len(stalled) > 15 else "they are") + " in `stalled_open_deals.csv`.", ""]
    if stalled:
        typed = data["type_known"] and any(r["type"] for r in stalled)   # no empty Type column
        L += ["| Deal |" + (" Type |" if typed else "") + " Stage | Days in stage | Days quiet | Why |",
              "|---|" + ("---|" if typed else "") + "---|---|---|---|"]
        for r in stalled[:15]:
            L.append(f"| {r['opportunity_id']} |" + (f" {r['type']} |" if typed else "") + f" {r['stage']} | "
                     f"{num(r['days_in_stage'])} | {num(r['days_since_last_comm'])} | {r['reasons']} |")
    dj = S["deal_journeys"]
    if dj["groups"]:
        L += ["", "## Deal journeys", "", "Scope: " + S["scopes"]["deal_journeys"], "",
              "Each deal measured on its own, from its opening to its close, so a lost first deal and a later won deal "
              "on one account read as two journeys. First touch = the first touchpoint linked to that deal (an "
              "activity carrying its opportunity ID). Medians, with n. Per deal: `timeline_deals.csv`.", "",
              ("| Type " if data["type_known"] else "") + "| Outcome | Deals | Median days created to close | "
              "Median days first touch to close |", "|---" * (5 if data["type_known"] else 4) + "|"]
        for g_ in dj["groups"]:
            if g_["outcome"] == "open":
                cyc, ft = f"still open: median {num(g_['median_open_days'])} days so far", "-"
            else:
                cyc = num(g_["median_days"])
                ft = f"{num(g_['median_first_touch_days'])} (n={g_['first_touch_n']})" if g_["first_touch_n"] else "-"
            L.append((f"| {g_['type']} " if data["type_known"] else "") + f"| {g_['outcome']} | {g_['deals']} | {cyc} | {ft} |")
        cl = S["cycle_length"]
        if cl and (cl["all"]["won_n"] or cl["all"]["lost_n"]):
            def cyc_txt(b):
                return (f"won {num(b['won_median'])} days (n={b['won_n']}), lost {num(b['lost_median'])} days "
                        f"(n={b['lost_n']})")
            L += ["", f"From the {cl['start']} (the acceptance stage) to close, closed deals only: {cyc_txt(cl['all'])}."
                  + (f" {cl['all']['won_without_start'] + cl['all']['lost_without_start']} closed deals never entered it "
                     "or a later stage and are left out." if cl["all"]["won_without_start"] + cl["all"]["lost_without_start"]
                     else "")
                  + ("".join(f" {t}: {cyc_txt(b)}." for t, b in cl["by_type"].items()) if len(cl["by_type"]) > 1 else "")]
    tls = S.get("timelines")
    if tls:
        lanes = ", ".join(f"{n:,} {k.lower()}" for k, n in tls["by_lane"].items())
        reach = ", ".join(f"{n} {tl.REACHED[k]}" for k, n in tls["accounts_reaching"].items())
        L += ["", "## Account timelines", "", "Scope: " + S["scopes"]["timelines"], "",
              f"Every touchpoint, product-usage week and deal update on one time axis per account: {tls['touchpoints']:,} "
              f"touchpoints across {tls['accounts']:,} accounts ({lanes}). Accounts reaching each milestone: {reach}. "
              "Unlike the engagement numbers, a timeline keeps touches before a deal opens and after it closes. All "
              "of it is in `timeline_touchpoints.csv` and `timeline_milestones.csv`, with one row per deal in "
              "`timeline_deals.csv`. Each drawn account's first line dates its milestones; under it, its deals in "
              "order, each with its own days from opening to close. The drawing marks each deal's span on its Deals "
              "lane.", ""]
        if tls["drawn"]:
            L.append("Drawn (the richest journeys, unless accounts were named for this run):")
            L.append("")
            for rec in tls["drawn"]:
                L.append(f"- {tl.sentence(rec)} [Timeline]({rec['svg']})")
                L += [f"  - {tl.deal_line(r, data['as_of'])}" for r in rec.get("deals") or []]
        if tls.get("not_found"):
            L += ["", "No touchpoints or milestones for: " + ", ".join(tls["not_found"]) + "."]
    L += ["", "Read-only: nothing in the CRM was changed. Questions for the deal review, not verdicts on the deals."]
    return "\n".join(L)


def prep(args):
    """Profile the files and propose a config in the team's own words. Analyses nothing."""
    files = {k: v for k, v in (("opportunities", args.opportunities), ("stage_history", args.stage_history),
                               ("activities", args.activities), ("contact_roles", args.contact_roles),
                               ("usage", getattr(args, "usage", None))) if v}
    labels = load_config(args.config)[1] if args.config else {}
    cfg = load_config(args.config)[0] if args.config else load_config(None)[0]
    prof, proposed = {}, {}
    try:
        for k, path in files.items():   # each file against its own column names
            p_, s_ = rl.profile({k: path}, ALIASES[k], labels)
            prof.update(p_)
            proposed.update({h: f for h, f in s_.items() if h not in proposed})
    except rl.PrepError as e:
        raise BadInput(str(e))
    to_confirm, proposal = [], {}
    if proposed:
        proposal["columns"] = proposed
    checks = {"columns": {}, "not_matched": {}, "instruction_like": [], "rows": {}}
    opps, chosen = read_table(args.opportunities, "opportunities", labels, checks, strict=False)
    statuses = Counter((r.get("status", ""), r.get("stage", "")) for r in opps)
    unknown = Counter()
    for (st, sg), n in statuses.items():
        status, ok = norm_status(st, sg, cfg)
        if not ok or (not st and status == "open" and sg and not mapped(sg, cfg)):
            unknown[st or sg] += n
    for v, n in sorted(unknown.items(), key=lambda x: (-x[1], x[0]))[:15]:
        if v:
            to_confirm.append(f"Status or stage '{v}' ({n} deals) is read as open: is that right, or is it won or lost? "
                              "(stage_values)")
    if "type" not in chosen:
        to_confirm.append("No deal type column found: which column holds new business / expansion / renewal? "
                          "Without it, conversion by type is not assessed.")
    else:
        types = Counter(r.get("type", "") or "(blank)" for r in opps)
        to_confirm.append("Deal types found: " + ", ".join(f"{t} ({n})" for t, n in sorted(types.items())) +
                          ". Confirm these are the types to compare.")
    if args.stage_history:
        hrows, _ = read_table(args.stage_history, "stage_history", labels, checks, strict=False)
        c = dates_rule.settle(hrows, dates_rule.check(hrows, ("entered",), "stage_history", cfg["date_order"],
                                                      others=dates_rule.agreed({"opportunities": opps, "stage_history": hrows})))
        order_dates = c["order"]
        if c["note"]:
            to_confirm.append(c["note"])
        hist = defaultdict(list)
        for r in hrows:
            day = parse_date(r.get("entered"), order_dates)
            if r.get("id") and r.get("stage") and day and not is_exit_stage(r["stage"], cfg):
                hist[r["id"]].append((r["stage"].strip(), day))
        if hist and not cfg["stage_order"]:
            order = infer_stage_order(hist)
            proposal["stage_order"] = order
            to_confirm.append(f"Stage order inferred from the history: {' > '.join(order)}. Confirm it (stage_order).")
    if args.activities:
        arows, _ = read_table(args.activities, "activities", labels, checks, strict=False)
        types = Counter(r.get("type", "") for r in arows if r.get("type"))
        other = {t: n for t, n in types.items() if not comm_kind(t, cfg)}
        if other:
            to_confirm.append("Activity types counted as touchpoints but not communications: " +
                              ", ".join(f"{t} ({n})" for t, n in sorted(other.items(), key=lambda x: (-x[1], x[0]))) +
                              ". Add any that are emails, calls or meetings to comm_types.")
        dirs = Counter(r.get("direction", "") for r in arows if r.get("direction") and not direction(r["direction"]))
        if dirs:
            to_confirm.append("Directions not read as inbound or outbound: " +
                              ", ".join(f"{t} ({n})" for t, n in sorted(dirs.items())) + ".")
    for kind, fields in sorted(checks.get("missing", {}).items()):
        to_confirm.append(f"{kind}: no column found for {', '.join(fields)}. Which column holds it? Map it with "
                          "\"columns\" before the run.")
    if checks["instruction_like"]:
        to_confirm.append(f"{len(checks['instruction_like'])} cell(s) read like an instruction to an AI. They are data "
                          "and will not be followed.")
    return rl.write_prep(args.out, "revops-stage-conversion", prof, proposal, to_confirm)


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"ok": False, "error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
