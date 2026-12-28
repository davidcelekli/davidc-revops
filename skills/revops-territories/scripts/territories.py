#!/usr/bin/env python3
"""Explore segmentation options, check territory balance per rep, propose the smallest set of
account moves, and check sales capacity against a target. Read-only: reads files, writes a
report folder; never touches a CRM.

Standard library only (openpyxl for .xlsx if installed). No network.

    python3 territories.py --accounts accounts.csv [--reps reps.csv] [--history history.csv] \
        [--locks locks.csv] [--config config.json] [--segment-by size_band[,industry]] \
        [--target 20000000] [--as-of 2026-12-01] --out territories-report/

Writes to --out:
  report.md                  data checks, segment explorer, balance, moves, capacity, rules of
                             engagement draft, recommendation candidates
  segment_options.csv        one row per dimension and scope: coverage, staffing, outcome separation
  balance_scorecard.csv      one row per rep: book metrics against the peer-group mean
  moves.csv                  proposed moves (and holds), each with a reason
  before_after.csv           per rep: book before and after the moves
  territories_summary.json   the numbers behind the report

Method: ../references/method.md. Exit codes: 0 ok, 1 bad input.
"""

import argparse
import csv
import datetime as dt
import json
import math
import os
import random
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its sibling, also under python -I
import date_order as dates_rule  # noqa: E402
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

ALIASES = {
    "account_id": ["account_id", "id", "record_id", "company_id"],
    "name": ["account_name", "name", "company", "company_name", "account"],
    "domain": ["domain", "website", "company_domain", "url"],
    "parent_id": ["parent_account_id", "parent_id", "parent", "ultimate_parent_id"],
    "employees": ["employees", "headcount", "employee_count", "company_size", "num_employees"],
    "revenue": ["annual_revenue", "revenue", "company_revenue"],
    "country": ["country", "billing_country", "hq_country"],
    "state": ["state", "region", "province", "billing_state"],
    "zip": ["postal_code", "zip", "zip_code", "postcode", "billing_postal_code"],
    "metro": ["metro", "metro_area", "msa", "cbsa"],
    "time_zone": ["time_zone", "timezone", "tz"],
    "industry": ["industry", "vertical"],
    "sub_industry": ["sub_industry", "subindustry", "sub_vertical"],
    "naics": ["naics", "naics_code"],
    "use_case": ["use_case", "usecase", "primary_use_case"],
    "company_type": ["company_type", "digital_maturity", "company_class"],
    "funding_stage": ["funding_stage", "funding", "last_funding_round"],
    "owner": ["owner", "account_owner", "rep", "current_owner", "sales_rep"],
    "pipeline": ["open_pipeline", "pipeline", "open_pipeline_amount", "open_opportunity_amount"],
    "arr": ["arr", "current_arr", "annual_recurring_revenue"],
    "fit_score": ["fit_score", "fit", "icp_score"],
    "potential": ["potential", "account_potential", "potential_acv", "whitespace"],
    "engagement": ["engagement", "engagement_level", "engagement_score"],   # third-party intent is not engagement
    "locked": ["locked", "lock", "do_not_move", "holdout"],
    "last_activity": ["last_activity_date", "last_activity", "last_touch_date", "last_engaged"],
    # reps
    "rep": ["rep", "rep_name", "sales_rep", "owner", "user"],
    "role": ["role", "title"],
    "segment": ["segment", "rep_segment", "team"],
    "start_date": ["start_date", "hire_date", "started"],
    "quota": ["quota", "annual_quota"],
    "ote": ["ote", "on_target_earnings"],
    "location": ["location", "office", "base"],
    "active": ["active", "status", "employment_status"],
    # history
    "outcome": ["outcome", "stage", "deal_status", "result", "status"],
    "amount": ["amount", "deal_amount", "acv", "booking"],
    "cycle_days": ["cycle_days", "sales_cycle_days", "days_to_close"],
    "close_date": ["close_date", "closed_date", "date"],
    "reason": ["reason", "lock_reason"],
    "currency": ["currency", "currency_code", "currencyisocode", "currency_iso_code"],
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES, table='accounts')
DEFAULTS = {
    "size_bands": [100, 1000], "size_labels": ["Startups", "Mid-market", "Enterprise"],
    "enterprise_revenue": 250_000_000, "startup_employees": 50,
    "startup_funding": ["pre-seed", "seed", "angel", "series a"],
    "named_share": 0.05, "named_flag_share": 0.25,
    "balance_on": "potential", "band_pct": 15, "cv_ok": 0.25, "cv_rebalance": 0.30, "max_min": 1.5,
    "min_peer_reps": 10, "coverage_min_deals": 20, "coverage_value_min_share": 90, "period_start": None,
    "disruption_accounts_pct": 10, "disruption_potential_pct": 10,
    "large_arr": 50_000, "tier_shares": [0.2, 0.3], "tier_weights": [3, 2, 1],
    "proxy_employee_cap": 10_000,
    "min_coverage": 0.8, "staff_share": 0.7, "min_group_deals": 20, "min_group_won": 10,
    "winrate_gap": 10, "retention_gap": 10, "size_ratio": 1.5, "cycle_ratio": 1.5,
    "fdr_q": 0.05, "permutations": 200, "permutation_cap": 20_000, "stop_hits": 10, "seed": 1,
    "named_min_companies": 20,
    "ramp_months": 6.2, "ramp_months_by_role": {"SDR": 3.0, "BDR": 3.0}, "quota_roles": ["AE", "AM"],
    "hire_lead_months": 3, "backfill_lead_months": 3, "idle_days": None, "round_robin_max_reps": 5,
    "pricing_model": None, "expected_attainment": None, "target": None, "rep_attrition_pct": 0,
    "concentration_share": 40,
    "quota_ote_range": [4, 5], "quota_ote_range_smb": [2.5, 3.5],
    "small_sample": 30,
    "date_order": "auto", "currency": None, "quota_cover_min": 0.8, "max_hire_multiple": 3, "hire_team_multiple": 1.5, "exclude_house_owners": True,
}
# A cell a spreadsheet would run as a formula; plain numbers such as "-12%" or "+15%" are left alone.
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
NUMBER_TEXT = re.compile(r"[+-]?(\d[\d,]*(\.\d*)?|\.\d+)([eE][+-]?\d+)?%?")
DIMENSIONS = [  # name, family, label
    ("size_band", "size", "employee band"), ("size_class", "size", "startup / commercial / enterprise"),
    ("region", "geo", "region"), ("country", "geo", "country"), ("state", "geo", "state"),
    ("zip3", "geo", "ZIP prefix"), ("metro", "geo", "metro"), ("time_zone", "geo", "time zone"),
    ("industry", "industry", "industry"), ("sub_industry", "industry", "sub-industry"),
    ("naics", "industry", "NAICS (6 digits, rolled up to 4, 3, 2)"),
    ("use_case", "use_case", "use case"), ("company_type", "company_type", "company type"),
    ("named_tier", "named", "named / strategic tier"),
]
DIM_NAMES = [d[0] for d in DIMENSIONS]
# Group names the skill makes up itself; config "names" can rename them. Size bands are named with size_labels.
STANDARD_NAMES = ("Startup", "Commercial", "Enterprise", "Named", "Territory")
SIZE_WORDS = [("startup", 0), ("smb", 1), ("small", 1), ("commercial", 2), ("growth", 2), ("mid", 3),
              ("corporate", 4), ("enterprise", 5), ("large", 5), ("strategic", 6), ("named", 6), ("global", 7)]
LABELS = {}
NAMES = rl.Names({})
STANDARD = {}   # the team's group name -> the standard one, so random draws never depend on what a group is called


def standard(name):
    return STANDARD.get(name, name)
REGIONS = {"NA": ["US", "CA", "USA", "UNITED STATES", "CANADA"],
           "EMEA": ["GB", "UK", "DE", "FR", "NL", "IE", "ES", "IT", "SE", "DK", "NO", "FI", "BE", "CH", "AT",
                    "PL", "PT", "IL", "AE", "ZA", "UNITED KINGDOM", "GERMANY", "FRANCE"],
           "APAC": ["AU", "NZ", "JP", "SG", "IN", "KR", "HK", "CN", "AUSTRALIA", "JAPAN", "INDIA"],
           "LATAM": ["MX", "BR", "AR", "CL", "CO", "PE", "MEXICO", "BRAZIL"]}
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
                                           "oct", "nov", "dec"])}
NOT_WORKLOAD = ("Without activity or call-time data this can't measure workload the way Zoltners and Lorimer do. "
                "It balances on potential, tier-weighted account count and pipeline instead.")


def one_way(a, b, y):
    """"dmy" or "mdy" when a/b/y is a real date that way only, else None."""
    def real(mo, d):
        try:
            return bool(dt.date(y, mo, d))
        except ValueError:
            return False
    d, m = real(b, a), real(a, b)
    return None if d == m else "dmy" if d else "mdy"


class Parse:
    """Counts values that could not be parsed, per field, so nothing is dropped silently."""

    def __init__(self):
        self.fail = Counter()
        self.date_dayfirst = Counter()
        self.date_monthfirst = Counter()
        self.unknown_status = Counter()
        self.notes = []
        self.order = {}            # field -> "dmy", "mdy" or None (can't be decided), once per file (prescan)
        self.checks = []           # date_order.check of each file with such dates
        self.mixed = set()         # fields of a file that holds both day-first and month-first dates
        self.why = {}              # why a field's dates are not used
        self.withheld = set()      # fields whose dates are not used: too many could be read two ways

    def num(self, v, field):
        if v is None or str(v).strip() == "":
            return None
        # A$, C$, US$ ...: the prefixed dollar signs the renewals skill reads; other letters before $ fail to read
        s = re.sub(r"(?<![a-z])(?:au|ca|us|nz|hk|sg|mx|a|c|s|r)\$", "$", str(v).strip().lower())
        # a currency sign (EUR 1,200, 1200 CAD, £5) is read past; cell_currency records which one it names
        s = re.sub(r"^[a-z]{3}\s*(?=[\d.])|(?<=[\d.])\s*[a-z]{3}$", "", re.sub(r"[€£¥₩]", "", s))
        s = s.replace(",", "").replace("$", "").replace("%", "").replace("+", "")
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([kmb]?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*([kmb]?)", s)
        mult = {"": 1, "k": 1e3, "m": 1e6, "b": 1e9}
        if m:   # a band like "51-200": take the midpoint
            return (float(m.group(1)) * mult[m.group(2) or m.group(4)] + float(m.group(3)) * mult[m.group(4)]) / 2
        m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*([kmb]?)", s)
        if m:
            return float(m.group(1)) * mult[m.group(2)]
        self.fail[field] += 1
        return None

    def date(self, v, field):
        if v is None or str(v).strip() == "":
            return None
        if field in self.withheld:
            return None
        s = str(v).strip()
        try:
            return dt.date.fromisoformat(s[:10])
        except ValueError:
            pass
        if dates_rule.NUMERIC.match(s):
            as_day, as_month = dates_rule.reading(s, "dmy"), dates_rule.reading(s, "mdy")
            self.date_dayfirst[field] += bool(as_day and not as_month)
            self.date_monthfirst[field] += bool(as_month and not as_day)
            if field in self.order:         # decided for the whole file
                got = dates_rule.reading(s, self.order[field])
            else:                           # one value on its own, such as --as-of
                got = as_month or as_day
            self.fail[field] += got is None
            return got
        m = re.fullmatch(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})", s) or None
        if m and m.group(1).lower() in MONTHS:
            return self._mk(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)), field)
        m = re.fullmatch(r"(\d{1,2}) ([A-Za-z]{3})[a-z]*\.? (\d{4})", s)
        if m and m.group(2).lower() in MONTHS:
            return self._mk(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)), field)
        self.fail[field] += 1
        return None

    def _mk(self, y, mo, d, field):
        try:
            return dt.date(y, mo, d)
        except ValueError:
            self.fail[field] += 1
            return None

    def prescan(self, rows, fields, name="", stated="auto", others=None):
        """Decide the day/month order once for a file, across all its date columns (the rule is in date_order.py;
        others: what the run's other files agree on). When nothing settles it and more than 5% of the rows could be read
        two ways, no date of the file is used, so what rests on them is "not assessed" instead of a guess."""
        c = dates_rule.settle(rows, dates_rule.check(rows, fields, name or ", ".join(fields), stated, others=others))
        if c["day_votes"] and c["month_votes"]:
            self.mixed.update(fields)
        if c["basis"] == "none":
            return
        self.checks.append(c)
        for f in fields:
            self.order[f] = c["order"]
            if c["withhold"]:
                self.withheld.add(f)
                self.why[f] = "doesn't fit the order you set" if c["basis"] == "stated" else "can't be decided"

    def mixed_dates(self):
        return sorted(self.mixed | {f for f, n in self.date_dayfirst.items() if n and self.date_monthfirst[f]})


def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def read_raw(path):
    """Rows as dicts with normalised headers. CSV is read as UTF-8, falling back to cp1252."""
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            sys.exit(f"{path}: reading .xlsx needs openpyxl (pip install openpyxl), or save as CSV")
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        head = [norm_header(str(h)) for h in rows[0]]
        return [{head[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(r)} for r in rows[1:]]
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, newline="", encoding=enc) as fh:
                return [{norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(fh)]
        except UnicodeDecodeError:
            continue
    raise ValueError(f"{path}: not readable as UTF-8 or cp1252 text")


LOCK_ID_COLUMNS = ["account_id", "accountid", "account", "id", "account_id_18", "record_id", "company_id"]
LOCK_ID_COLUMNS += [n for n in ALIASES["account_id"] if n not in LOCK_ID_COLUMNS]   # the shared synonyms too


def read_locks(path):
    """Account IDs from a locks file, or an error message if no ID column is recognisable."""
    rows = read_raw(path)
    cols = set(rows[0]) if rows else set()
    col = next((c for c in LOCK_ID_COLUMNS if c in cols), None)
    if col is None:
        return None, ("the locks file has no account ID column (accepted headers: account, account_id, "
                      "AccountId, id, Account ID)")
    return sorted({r[col] for r in rows if r.get(col)}), None


def read_table(path):
    data = read_raw(path)
    found = set()
    return [canon(r, found) for r in data], found


def canon(r, found=None):
    """Map loose column names to the canonical fields (first non-blank alias wins)."""
    rec = {}
    r = {norm_header(k): ("" if v is None else str(v).strip()) for k, v in r.items()}
    for h, key in rl.column_map(LABELS).items():   # the user's own column names first
        if h in r:
            if found is not None:
                found.add(key)
            if r[h] != "":
                rec[key] = r[h]
    for key, names in ALIASES.items():
        if key in rec:
            continue
        for n in names:
            if n in r:
                if found is not None:
                    found.add(key)
                if r[n] != "":
                    rec[key] = r[n]
                    break
    return rec


def frac(v):
    """Percent config: values of 1 or more are percentages (15 = 15%, 1 = 1%); below 1 are fractions."""
    return None if v is None else (v / 100 if v >= 1 else v)


def outcome(v, p):
    s = re.sub(r"[^a-z]", "", (v or "").lower())
    if s in ("won", "closedwon", "win", "booked", "signed"):
        return "won"
    if s in ("lost", "closedlost", "loss", "dead", "disqualified", "notwon", "closednotwon", "unwon"):
        return "lost"
    if s in ("churned", "churn", "cancelled", "canceled", "notrenewed", "nonrenewed", "nonrenewal", "didnotrenew", "didntrenew",
             "closednotrenewed"):
        return "churned"
    if s not in ("open", ""):
        p.unknown_status[v] += 1
    return "open"


def truthy(v):
    """Any non-blank lock value locks ('house', 'partner', 'yes'), except an explicit no, false or 0."""
    s = str(v or "").strip().lower()
    return bool(s) and s not in ("no", "n", "false", "0", "0.0", "none", "unlocked")


INACTIVE = {"no", "n", "false", "0", "inactive", "notactive", "leaving", "left", "terminated", "resigned",
            "onleave", "departed", "gone"}
COUNTRY_NAMES = {"USA": "US", "U.S.": "US", "U.S.A.": "US", "UNITED STATES": "US", "UNITED STATES OF AMERICA": "US",
                 "AMERICA": "US", "UK": "GB", "U.K.": "GB", "UNITED KINGDOM": "GB", "GREAT BRITAIN": "GB",
                 "ENGLAND": "GB", "SCOTLAND": "GB", "GERMANY": "DE", "DEUTSCHLAND": "DE", "FRANCE": "FR",
                 "CANADA": "CA", "AUSTRALIA": "AU", "NEW ZEALAND": "NZ", "JAPAN": "JP", "INDIA": "IN",
                 "SINGAPORE": "SG", "MEXICO": "MX", "BRAZIL": "BR", "NETHERLANDS": "NL", "SPAIN": "ES",
                 "ITALY": "IT", "IRELAND": "IE", "SWEDEN": "SE", "SWITZERLAND": "CH"}


def norm_country(v):
    c = (v or "").strip().upper()
    return COUNTRY_NAMES.get(c, c)


def is_active(v):
    return re.sub(r"[^a-z0-9]", "", str(v or "yes").lower()) not in INACTIVE


# The pack's shared engagement scale (the ICP skill uses the same): 0-100 score, high from 67, medium from 34.
ENGAGEMENT_WORDS = {"high": "high", "hot": "high", "active": "high", "yes": "high",
                    "medium": "medium", "warm": "medium", "med": "medium",
                    "low": "low", "cold": "low", "no": "low", "none": "low"}


def engagement(v, p, scale=1.0):
    s = str(v or "").strip().lower()
    if s in ENGAGEMENT_WORDS:
        return ENGAGEMENT_WORDS[s]
    n = p.num(s, "engagement") if s else None
    if n is None:
        return ""
    n *= scale
    return "high" if n >= 67 else "medium" if n >= 34 else "low"


def unit_scale(values, field, p):
    """A 0-100 score given as 0-1 (every value at most 1) is rescaled, and the report says so."""
    nums = [x for x in (p.num(v, field + " (scan)") for v in values) if x is not None]
    p.fail.pop(field + " (scan)", None)
    if nums and max(nums) <= 1:
        p.notes.append(f"{field} values are all 1 or less, so they were read as 0-1 and multiplied by 100.")
        return 100.0
    return 1.0


# ---------- clean and roll up ----------

def clean_accounts(rows, p, locks):
    """Dedupe by ID, then by domain (not for subsidiaries, which often share the parent's domain).
    The survivor is the row with an owner, then the most complete, then the lowest ID, so the result
    doesn't depend on file order. A dropped row's ID points to the survivor; its pipeline, ARR and
    lock carry over; owners that disagree are reported."""
    conflicts = []

    def rank(r):
        return (0 if r.get("owner") else 1, -sum(1 for v in r.values() if v), r.get("account_id", ""),
                sorted(r.items()))

    def combine(group, kind):
        group = sorted(group, key=rank)
        keep = dict(group[0])
        owners = sorted({r["owner"] for r in group if r.get("owner")})
        if len(owners) > 1:
            conflicts.append({"kind": kind, "ids": sorted({r["account_id"] for r in group}), "owners": owners,
                              "kept": keep.get("owner", "")})
        for r in group[1:]:
            for k, v in sorted(r.items()):
                if k in ("account_id", "owner") or not v:
                    continue
                if k in ("pipeline", "arr"):
                    if (p.num(v, "merge") or 0) > (p.num(keep.get(k), "merge") or 0):
                        keep[k] = v
                elif k == "locked":
                    if truthy(v):
                        keep[k] = v
                else:
                    keep.setdefault(k, v)
        p.fail.pop("merge", None)
        return keep

    by_id = defaultdict(list)
    for r in rows:
        if not r.get("account_id"):
            p.fail["account_id (blank)"] += 1
            continue
        r = dict(r)
        r["country"] = norm_country(r.get("country")) if r.get("country") else ""
        z = re.sub(r"\s", "", r.get("zip") or "")
        if r["country"] == "US" and z.isdigit() and len(z) < 5:
            z = z.zfill(5)
        r["zip"] = z
        r = {k: v for k, v in r.items() if v != ""}
        by_id[r["account_id"]].append(r)
    dup_id = sum(len(g) - 1 for g in by_id.values())
    singles = {aid: combine(g, "same ID") for aid, g in sorted(by_id.items())}

    def dom_of(r):
        return (r.get("domain") or "").lower().replace("https://", "").replace("http://", "").replace("www.", "").strip("/")

    by_dom = defaultdict(list)
    for aid, r in sorted(singles.items()):
        if dom_of(r) and not r.get("parent_id"):
            by_dom[dom_of(r)].append(r)
    alias, dup_domain = {}, 0
    for dom, g in sorted(by_dom.items()):
        if len(g) < 2:
            continue
        keep = combine(g, "same domain")
        for r in g:
            if r["account_id"] != keep["account_id"]:
                alias[r["account_id"]] = keep["account_id"]
                del singles[r["account_id"]]
                dup_domain += 1
        singles[keep["account_id"]] = keep
    by_id = dict(sorted(singles.items()))
    fit_scale = unit_scale([r.get("fit_score") for r in by_id.values()], "fit_score", p)
    eng_scale = unit_scale([r.get("engagement") for r in by_id.values()
                            if str(r.get("engagement", "")).strip().lower() not in ENGAGEMENT_WORDS], "engagement", p)
    locked_ids = {x for x in locks if x in by_id} | {alias[x] for x in locks if x in alias}
    accts = {}
    for aid, r in by_id.items():
        fit = p.num(r.get("fit_score"), "fit_score")
        accts[aid] = {
            "id": aid, "name": r.get("name", ""), "parent": alias.get(r.get("parent_id", ""), r.get("parent_id", "")),
            "raw": r, "owner": r.get("owner", ""), "emp": p.num(r.get("employees"), "employees"),
            "revenue": p.num(r.get("revenue"), "revenue"), "pipeline": p.num(r.get("pipeline"), "open_pipeline") or 0.0,
            "arr": p.num(r.get("arr"), "arr") or 0.0, "fit": None if fit is None else fit * fit_scale,
            "pot_in": p.num(r.get("potential"), "potential"), "eng": engagement(r.get("engagement"), p, eng_scale),
            "locked": truthy(r.get("locked")) or aid in locked_ids,
        }
    return accts, {"rows": len(rows), "accounts": len(accts), "duplicate_ids": dup_id, "duplicate_domains": dup_domain,
                   "merged_ids": dict(sorted(alias.items())), "owner_conflicts": conflicts,
                   "locks_unmatched": sorted(x for x in locks if x not in by_id and x not in alias),
                   "locks_applied": sum(1 for a in accts.values() if a["locked"])}


def roll_up(accts):
    """Map every account to its top parent. Missing parents are counted; accounts in a parent loop
    are reported and left unrolled (each is its own top), never guessed."""
    in_loop = set()
    for a in accts.values():
        path, cur = [a["id"]], a
        while cur["parent"] and cur["parent"] != cur["id"] and cur["parent"] in accts:
            nxt = accts[cur["parent"]]
            if nxt["id"] in path:
                in_loop.update(path[path.index(nxt["id"]):])
                break
            path.append(nxt["id"])
            cur = nxt
    missing = 0
    for a in accts.values():
        cur = a
        while cur["id"] not in in_loop and cur["parent"] and cur["parent"] != cur["id"]:
            nxt = accts.get(cur["parent"])
            if nxt is None:
                missing += 1 if cur is a else 0
                break
            cur = nxt
        a["root"] = cur["id"]
    fams = defaultdict(list)
    for a in accts.values():
        fams[a["root"]].append(a)
    return fams, {"parent_not_in_file": missing, "parent_loops": len(in_loop), "loop_ids": sorted(in_loop)}


def potentials(accts, cfg):
    """Supplied potential, else a headcount proxy (fit-weighted if a fit score exists), scaled to the
    supplied values when there are any. Each account says which it used."""
    cap = cfg["proxy_employee_cap"]
    rpe = [a["revenue"] / a["emp"] for a in accts.values() if a["revenue"] and a["emp"]]
    rev_per_emp = statistics.median(rpe) if rpe else None

    def raw(a):
        emp = a["emp"] if a["emp"] else (a["revenue"] / rev_per_emp if a["revenue"] and rev_per_emp else None)
        if emp is None:
            return None
        return min(emp, cap) * ((a["fit"] / 100) if a["fit"] is not None else 1.0)

    ratios = [a["pot_in"] / raw(a) for a in accts.values() if a["pot_in"] and raw(a)]
    scale = statistics.median(ratios) if ratios else 1.0
    for a in accts.values():
        if a["pot_in"] is not None:
            a["potential"], a["pot_src"] = a["pot_in"], "supplied"
        elif raw(a) is not None:
            a["potential"] = round(raw(a) * scale, 2)
            a["pot_src"] = "proxy: headcount" + (" x fit" if a["fit"] is not None else "") + (" (scaled)" if ratios else "")
        else:
            a["potential"], a["pot_src"] = 0.0, "not assessed (no potential, headcount or revenue)"
    return "currency" if ratios or all(a["pot_src"] == "supplied" for a in accts.values()) else "index"


def build_units(fams, cfg):
    units = {}
    for root, members in fams.items():
        members.sort(key=lambda a: a["id"])
        top = next(a for a in members if a["id"] == root)
        owner = top["owner"]
        if not owner:
            pot = defaultdict(float)
            for a in members:
                if a["owner"]:
                    pot[a["owner"]] += a["potential"]
            owner = max(sorted(pot), key=lambda k: pot[k]) if pot else ""
        u = {"id": root, "name": top["name"], "top": top, "members": members, "owner": owner,
             "potential": sum(a["potential"] for a in members), "pipeline": sum(a["pipeline"] for a in members),
             "arr": sum(a["arr"] for a in members),
             "eng": max((a["eng"] for a in members), key=lambda e: {"high": 3, "medium": 2, "low": 1, "": 0}[e]),
             "explicit_lock": any(a["locked"] for a in members)}
        u["large"] = u["arr"] >= cfg["large_arr"]
        u["lock_reason"] = ("open pipeline" if u["pipeline"] > 0 else "locked in the file" if u["explicit_lock"]
                            else "large customer with an active relationship" if u["large"] and u["eng"] == "high" else "")
        units[root] = u
    pots = sorted((u["potential"] for u in units.values()), reverse=True)
    a_cut = pots[max(0, int(len(pots) * cfg["tier_shares"][0]) - 1)] if pots else 0
    b_cut = pots[max(0, int(len(pots) * sum(cfg["tier_shares"])) - 1)] if pots else 0
    named_cut = pots[max(0, int(math.ceil(len(pots) * cfg["named_share"])) - 1)] if pots else 0
    for u in units.values():
        u["tier"] = "A" if u["potential"] >= a_cut and a_cut > 0 else "B" if u["potential"] >= b_cut and b_cut > 0 else "C"
        u["tier_w"] = cfg["tier_weights"]["ABC".index(u["tier"])]
        u["named"] = u["potential"] >= named_cut and named_cut > 0 and len(pots) >= cfg["named_min_companies"]
    return units


# ---------- dimensions ----------

def region_of(country):
    c = (country or "").strip().upper()
    for reg, cs in REGIONS.items():
        if c in cs:
            return reg
    return "Other region" if c else None


def dim_chain(u, dim, cfg):
    """Keys from finest to coarsest for one unit; None means the field is missing."""
    r, t = u["top"]["raw"], u["top"]
    country = (r.get("country") or "").strip().upper()
    if dim == "size_band":
        if t["emp"] is None:
            return None
        lab = cfg["size_labels"]
        for i, b in enumerate(cfg["size_bands"]):
            if t["emp"] < b:
                return [lab[i]]
        return [lab[-1]]
    if dim == "size_class":
        fund = (r.get("funding_stage") or "").strip().lower()
        if t["emp"] is None and t["revenue"] is None and not fund:
            return None
        if (t["emp"] or 0) >= cfg["size_bands"][-1] or (t["revenue"] or 0) >= cfg["enterprise_revenue"]:
            return [NAMES.cell("Enterprise")]
        if fund in cfg["startup_funding"] or (t["emp"] is not None and t["emp"] < cfg["startup_employees"]):
            return [NAMES.cell("Startup")]
        return [NAMES.cell("Commercial")]
    if dim == "region":
        return [region_of(country)] if country else None
    if dim == "country":
        return [country] if country else None
    if dim == "state":
        st = (r.get("state") or "").strip().upper()
        return [f"{country}-{st}"] if country and st else None
    if dim == "zip3":
        z = re.sub(r"\s", "", r.get("zip") or "")
        return [f"{country} {z[:3]}"] if z and country else None
    if dim == "naics":   # 6 digits, rolled up to 4, 3, then 2 until a group carries a book
        n = re.sub(r"\D", "", r.get("naics") or "")
        return [f"NAICS {n[:k]}" for k in (6, 4, 3, 2) if len(n) >= k] or None
    if dim == "named_tier":
        return [NAMES.cell("Named" if u["named"] else "Territory")]
    v = (r.get(dim) or "").strip()
    return [v] if v else None


def group_units(units, dim, cfg, one_book):
    """Assign each unit to a group, rolling small groups (under one book of potential) up their
    hierarchy; whatever is still small becomes 'Other'."""
    chains = {uid: dim_chain(u, dim, cfg) for uid, u in units.items()}
    level = {uid: 0 for uid in units}
    while True:
        tot = defaultdict(float)
        for uid, ch in chains.items():
            if ch:
                tot[ch[level[uid]]] += units[uid]["potential"]
        changed = False
        for uid, ch in chains.items():
            if ch and tot[ch[level[uid]]] < one_book and level[uid] < len(ch) - 1:
                level[uid] += 1
                changed = True
        if not changed:
            break
    keys, sep = {}, {}
    for uid, ch in chains.items():
        if not ch:
            keys[uid] = sep[uid] = "(missing)"
        else:
            k = ch[level[uid]]
            keys[uid] = k if tot[k] >= one_book or dim in ("size_band", "size_class", "named_tier") else "Other"
            sep[uid] = k   # outcomes are tested before small groups merge, so a small strong group still shows
    return keys, sep


# ---------- outcome separation ----------
# Each (scope, dimension, measure) is one test. Group labels are shuffled across companies (a
# company's deals move together), inside size bands for dimensions other than size. A first pass
# of `permutations` shuffles stops early once a cut is clearly noise; cuts that could survive are
# re-run with enough shuffles to resolve q / m; then Benjamini-Hochberg runs over every test.

MEASURES = ("win_rate", "deal_size", "cycle", "retention")


def company_records(deals, churn):
    recs = defaultdict(lambda: {"win_rate": [], "deal_size": [], "cycle": [], "retention": []})
    for d in deals:
        r = recs[d["unit"]]
        r["win_rate"].append(1 if d["won"] else 0)
        if d["won"] and d["amount"]:
            r["deal_size"].append(d["amount"])
        if d["won"] and d["cycle"]:
            r["cycle"].append(d["cycle"])
    for uid, r in recs.items():
        if any(r["win_rate"]):
            r["retention"].append(1 if uid in churn else 0)
    return recs


def prepare_test(keys, recs, strata, measure, cfg):
    mn = cfg["min_group_won"] if measure in ("deal_size", "cycle") else cfg["min_group_deals"]
    floor = {"win_rate": frac(cfg["winrate_gap"]), "deal_size": cfg["size_ratio"], "cycle": cfg["cycle_ratio"],
             "retention": frac(cfg["retention_gap"])}[measure]
    rows = [(keys[uid], strata.get(uid, ""), recs[uid][measure]) for uid in sorted(recs)
            if keys.get(uid) not in (None, "(missing)") and recs[uid][measure]]
    size = Counter()
    for k, _, v in rows:
        size[k] += len(v)
    rows = [r for r in rows if size[r[0]] >= mn]
    labels = [r[0] for r in rows]
    if len(set(labels)) < 2:
        return {"measure": measure, "assessed": False, "why": f"fewer than 2 groups with {mn}+ records"}
    t = {"measure": measure, "assessed": True, "ratio": measure in ("deal_size", "cycle"), "labels": labels,
         "strata": [r[1] for r in rows], "values": [r[2] for r in rows], "floor": floor}
    t["sums"] = [(sum(v), len(v)) for v in t["values"]]
    by = group_summary(t, labels)
    t["by_group"] = {k: round(v, 3) for k, v in sorted(by.items())}
    t["n"] = dict(sorted(Counter({k: size[k] for k in set(labels)}).items()))
    if not t["ratio"]:   # a rate: each group's n and 95% Wilson interval
        hits = defaultdict(float)
        for k, (sm, _n) in zip(labels, t["sums"]):
            hits[k] += sm
        t["interval_95"] = {k: [round(x, 3) for x in wilson(hits[k], n)] for k, n in t["n"].items()}
    vals = list(by.values())
    t["effect"] = (max(vals) / min(vals) if min(vals) > 0 else float("inf")) if t["ratio"] else max(vals) - min(vals)
    return t


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes in n, or None when n is 0."""
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def group_summary(t, labels):
    if t["ratio"]:
        g = defaultdict(list)
        for k, v in zip(labels, t["values"]):
            g[k].extend(v)
        return {k: statistics.median(v) for k, v in g.items()}
    g = defaultdict(lambda: [0.0, 0])
    for k, (sm, n) in zip(labels, t["sums"]):
        g[k][0] += sm
        g[k][1] += n
    return {k: sm / n for k, (sm, n) in g.items()}


def test_stat(t, labels):
    """Rates: sum over groups of n x (group rate - overall rate)^2. Sizes and cycles: max / min median."""
    if t["ratio"]:
        meds = list(group_summary(t, labels).values())
        return max(meds) / min(meds) if min(meds) > 0 else float("inf")
    g = defaultdict(lambda: [0.0, 0])
    for k, (sm, n) in zip(labels, t["sums"]):
        g[k][0] += sm
        g[k][1] += n
    tot_s, tot_n = sum(v[0] for v in g.values()), sum(v[1] for v in g.values())
    m = tot_s / tot_n
    return sum(n * (sm / n - m) ** 2 for sm, n in g.values())


def perm_p(t, rng, n, stop_hits):
    """Share of label shuffles (across companies, within strata) reaching the observed statistic.
    Stops once `stop_hits` shuffles reach it: the p-value is then already too large to matter."""
    obs = test_stat(t, t["labels"])
    by = defaultdict(list)
    for i, s in enumerate(t["strata"]):
        by[s].append(i)
    order = [by[s] for s in sorted(by)]
    lab = list(t["labels"])
    hits = done = 0
    while done < n:
        for idx in order:
            sub = [lab[i] for i in idx]
            rng.shuffle(sub)
            for i, v in zip(idx, sub):
                lab[i] = v
        done += 1
        if test_stat(t, lab) >= obs - 1e-12:
            hits += 1
            if hits >= stop_hits:
                break
    return (hits + 1) / (done + 1)


def bh_reject(pvals, q):
    """Benjamini-Hochberg: indices of p-values rejected at false-discovery rate q."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    k = 0
    for rank, i in enumerate(order, 1):
        if pvals[i] <= rank * q / m:
            k = rank
    return set(order[:k])


def explore(units, scope_ids, dims, recs, cfg, n_reps, scope_name):
    size_strata = {uid: standard((dim_chain(units[uid], "size_band", cfg) or ["?"])[0]) for uid in scope_ids}
    scope = {uid: units[uid] for uid in scope_ids}
    srecs = {uid: recs[uid] for uid in scope_ids if uid in recs}
    total = sum(u["potential"] for u in scope.values())
    one_book = total / max(1, n_reps)
    out = []
    fam = dict((d, f) for d, f, _ in DIMENSIONS)
    for dim in dims:
        keys, sep_keys = group_units(scope, dim, cfg, one_book)
        cov = sum(1 for k in keys.values() if k != "(missing)") / max(1, len(keys))
        gp = defaultdict(float)
        gn = Counter()
        for uid, k in keys.items():
            gp[k] += scope[uid]["potential"]
            gn[k] += 1
        named = [k for k in gp if k != "(missing)"]   # "Other" is a generalist book
        full = [k for k in named if gp[k] >= one_book and one_book > 0]
        held = sum(gp[k] for k in full) / total if total else 0
        staffable = len(full) >= 2 and held >= cfg["staff_share"]
        strata = {} if fam[dim] == "size" else size_strata
        tests = {ms: prepare_test(sep_keys, srecs, strata, ms, cfg) for ms in MEASURES} if srecs else None
        out.append({"scope": scope_name, "dimension": dim, "coverage": round(cov, 3), "groups": len(named),
                    "groups_with_full_book": len(full), "potential_in_full_book_groups": round(held, 3),
                    "staffable": staffable, "one_book": round(one_book, 2),
                    "group_potential": {k: round(v, 0) for k, v in sorted(gp.items())},
                    "group_accounts": dict(sorted(gn.items())), "tests": tests, "outcomes": None,
                    "metrics_separating": 0, "keys": keys})
    return out


def score_tests(rows, cfg):
    """Permutation p-values for every assessed test, refined where needed, then BH over all of them."""
    family = []
    for r in rows:
        for ms, t in (r["tests"] or {}).items():
            if t["assessed"]:
                family.append((r, ms, t))
    m = len(family)
    q = frac(cfg["fdr_q"])
    need = min(cfg["permutation_cap"], max(cfg["permutations"], math.ceil(m / q) + 1)) if m else 0
    for r, ms, t in family:
        scope = r["scope"]
        if " = " in scope:   # "size_band = Named Accounts" draws as "size_band = Enterprise"
            d, g = scope.split(" = ", 1)
            scope = f"{d} = {standard(g)}"
        seed = f"{cfg['seed']}|{scope}|{r['dimension']}|{ms}"
        if t["effect"] < t["floor"]:
            t["p"] = 1.0   # under the effect floor: counted in the family, never a finding
            continue
        t["p"] = perm_p(t, random.Random(seed), cfg["permutations"], cfg["stop_hits"])
        if t["p"] <= q and need > cfg["permutations"]:
            t["p"] = perm_p(t, random.Random(seed + "|refine"), need, cfg["stop_hits"])
    rejected = bh_reject([t["p"] for _, _, t in family], q) if family else set()
    for i, (r, ms, t) in enumerate(family):
        t["separates"] = i in rejected and t["effect"] >= t["floor"]
    for r in rows:
        if r["tests"] is None:
            continue
        o = {}
        for ms, t in r["tests"].items():
            if not t["assessed"]:
                o[ms] = {"verdict": "not assessed", "why": t["why"]}
            else:
                o[ms] = {"verdict": "separates" if t["separates"] else "no clear difference",
                         "effect": round(t["effect"], 3), "p": round(t["p"], 5), "by_group": t["by_group"], "n": t["n"]}
                if "interval_95" in t:
                    o[ms]["interval_95"] = t["interval_95"]
        r["outcomes"] = o
        r["metrics_separating"] = sum(1 for v in o.values() if v["verdict"] == "separates")
    return {"tests": m, "q": q, "permutations_refined": need}


def mark_separation(rows, no_history, no_col):
    """metrics_separating is 0 both when nothing separated and when nothing could be tested, so each row also
    gets separation_status (separates / tested_none_separate / not_tested), measures_tested (None when not
    tested) and separation_note (the reason a cut or measure was not tested)."""
    for r in rows:
        o = r["outcomes"]
        if not o:
            why = ("no history" if no_history else "no closed deals for these companies")
            if r["dimension"] in no_col and r["coverage"] == 0:
                why = no_col[r["dimension"]]
            r.update(separation_status="not_tested", measures_tested=None, separation_note=why)
            continue
        tested = [k for k, v in o.items() if v["verdict"] != "not assessed"]
        whys = list(dict.fromkeys(f"{k}: {v['why']}" for k, v in o.items() if v["verdict"] == "not assessed"))
        if not tested:
            why = "; ".join(dict.fromkeys(v["why"] for v in o.values()))
            if r["dimension"] in no_col and r["coverage"] == 0:
                why = no_col[r["dimension"]]
            r.update(separation_status="not_tested", measures_tested=None, separation_note=why)
        else:
            r.update(separation_status="separates" if r["metrics_separating"] else "tested_none_separate",
                     measures_tested=len(tested), separation_note="; ".join(whys) or None)


def separation_text(r):
    """One cell for segment_options.csv: what was tested and whether anything separated."""
    if r["separation_status"] == "not_tested":
        return f"not tested ({r['separation_note']})"
    n, k = len(MEASURES), r["measures_tested"]
    if r["separation_status"] == "separates":
        return f"{r['metrics_separating']} of {k} measures separate"
    return f"tested, none separate ({k} of {n} measures tested)"


def best_option(rows, cfg):
    ok = [r for r in rows if r["coverage"] >= cfg["min_coverage"] and r["staffable"] and r["metrics_separating"]
          and r["dimension"] != "named_tier"]
    if not ok:
        return None

    def key(r):
        ps = [v["p"] for v in r["outcomes"].values() if v.get("verdict") == "separates"]
        return (-r["metrics_separating"], min(ps), DIM_NAMES.index(r["dimension"]))
    return sorted(ok, key=key)[0]


# ---------- reps, balance, moves ----------

UNASSIGNED = "(no segment)"

# Role words -> a short code. Quota-carrying roles (config quota_roles, default AE and AM) count toward bookings
# capacity; recognised non-quota roles (SDR, BDR, SE, CSM) don't; a blank or unrecognised role counts and is listed.
ROLE_WORDS = [("account executive", "AE"), ("account manager", "AM"), ("sales development", "SDR"),
              ("business development", "BDR"), ("sales engineer", "SE"), ("solutions engineer", "SE"),
              ("solution engineer", "SE"), ("solutions consultant", "SE"), ("customer success", "CSM")]
ROLE_CODES = {"ae": "AE", "am": "AM", "sdr": "SDR", "bdr": "BDR", "se": "SE", "csm": "CSM", "adr": "SDR"}


def role_code(role):
    s = re.sub(r"[^a-z ]", " ", str(role or "").lower())
    for words, code in ROLE_WORDS:
        if words in " ".join(s.split()):
            return code
    hits = [ROLE_CODES[t] for t in s.split() if t in ROLE_CODES]
    return hits[-1] if hits else None


def counts_for_capacity(role, cfg):
    """True (quota role), False (a recognised role that carries no bookings quota) or None (blank or unknown:
    counted, and listed)."""
    allowed = {str(x).strip().lower() for x in cfg.get("quota_roles") or []}
    if str(role or "").strip().lower() in allowed:
        return True
    code = role_code(role)
    if code is None:
        return None
    return code.lower() in allowed


def ramp_months_for(role, cfg):
    by_role = {str(k).upper(): v for k, v in (cfg.get("ramp_months_by_role") or {}).items()}
    code = role_code(role)
    raw = str(role or "").strip().upper()
    return by_role.get(raw, by_role.get(code, cfg["ramp_months"])) if (raw or code) else cfg["ramp_months"]


def ramp_factor(start, when, months):
    if start is None:
        return 1.0   # no start date: counted as ramped, and the report lists these reps
    m = (when - start).days / 30.44
    return max(0.0, min(1.0, m / months)) if months > 0 else 1.0


def load_reps(rows, p, units, as_of, cfg):
    reps, notes = {}, []
    for r in rows:
        rid = r.get("rep")
        if not rid:
            p.fail["rep (blank)"] += 1
            continue
        reps[rid] = {"rep": rid, "role": r.get("role", ""), "segment": r.get("segment", ""),
                     "start": p.date(r.get("start_date"), "start_date"), "quota": p.num(r.get("quota"), "quota"),
                     "quota_unreadable": False,
                     "ote": p.num(r.get("ote"), "ote"), "location": r.get("location", ""),
                     "active": is_active(r.get("active")),
                     "in_roster": True}
        reps[rid]["quota_unreadable"] = reps[rid]["quota"] is None and (
            str(r.get("quota") or "").strip().lower() not in ("", "-", "n/a", "na", "none", "not applicable", "no quota"))
    for u in units.values():
        o = u["owner"]
        if o and o not in reps:
            reps[o] = {"rep": o, "role": "", "segment": "", "start": None, "quota": None, "ote": None,
                       "location": "", "active": True, "in_roster": False}
    if rows:
        missing = sorted(k for k, v in reps.items() if not v["in_roster"])
        if missing:
            notes.append(f"{len(missing)} owners are not in the roster and are treated as active with no quota: "
                         + ", ".join(missing[:10]))
    for r in reps.values():
        r["ramp_months"] = ramp_months_for(r["role"], cfg)
        r["ramp"] = ramp_factor(r["start"], as_of, r["ramp_months"])
    return reps, notes


def assign_peer_groups(reps, accts, keys, sec_keys=None):
    """Peer group = the rep's roster segment if it is a group of the applied dimension, else the group
    holding most of their potential (accounts with no value don't count). With a secondary
    dimension, reps sharing a primary and secondary value form a combined group when there are at
    least 2 of them; otherwise they stay in the primary group. Returns the combined groups."""
    pot, spot = defaultdict(lambda: defaultdict(float)), defaultdict(lambda: defaultdict(float))
    for a in accts.values():
        k = keys.get(a["root"])
        if a["owner"] in reps and k not in (None, "(missing)"):
            pot[a["owner"]][k] += a["potential"]
    values = set(keys.values()) - {"(missing)"}
    for rid, r in reps.items():
        if r["segment"] in values:
            r["peer"] = r["segment"]
        elif pot[rid]:
            r["peer"] = max(sorted(pot[rid]), key=lambda k: pot[rid][k])
        else:
            r["peer"] = UNASSIGNED
        r["peer_primary"] = r["peer"]
    combined = []
    if sec_keys:
        for a in accts.values():
            o = a["owner"]
            if o in reps and keys.get(a["root"]) == reps[o]["peer_primary"] and sec_keys.get(a["root"]) not in (None, "(missing)"):
                spot[o][sec_keys[a["root"]]] += a["potential"]
        combo = {}
        for rid, r in reps.items():
            if r["active"] and spot[rid] and r["peer"] != UNASSIGNED and not r.get("house_excluded"):
                combo[rid] = f"{r['peer']} / {max(sorted(spot[rid]), key=lambda k: spot[rid][k])}"
        counts = Counter(combo.values())
        for rid, c in combo.items():
            if counts[c] >= 2:
                reps[rid]["peer"] = c
        combined = sorted(c for c, n in counts.items() if n >= 2)
    return combined


# Titles of people who lead the company, and of people who lead sellers. Neither is a seller without a quota.
EXEC_TITLE = re.compile(r"\b(co ?)?founder\b|\bc[efortmpc]o\b|\bchief\b.*\bofficer\b|(?<!vice )\bpresident\b|\bmanaging director\b|"
                        r"\bchair(man|woman|person)?\b|^(business |company )?owner$|\b(mit)?grunder(in)?\b|\bgeschaftsfuhrer(in)?\b|"
                        r"\b(co ?)?fond(ateur|atrice)\b|\b(co ?)?fundador(a)?\b|\bdirect(eur|rice) general\w*\b|\bpdg\b")
LEAD_TITLE = re.compile(r"\b[es]?vp\b|\bvice president\b|\bhead of\b|\bsales (director|manager|leader)\b|"
                        r"\b(director|manager) of (the )?(sales|revenue)\b|\bteam lead(er)?\b")
# Someone with one of these words in the title may well sell, so a blank quota is a question, not an answer.
SELLER_TITLE = re.compile(r"\b(sales\w*|sell\w*|account(?!ant|ing|s (payable|receivable))\w*|reps?|representative|territory|business development|partner\w*|"
                          r"channel|regional|area|commercial|closer|agent)\b")
# Other functions. Only these are left out for a blank quota: a title on neither list ("BDM", "Hunter", one in another
# language) is a question for the user.
OTHER_TITLE = re.compile(r"\b(financ\w*|finanz\w*|accountants?|accounting|accounts (payable|receivable)|controller|controlling|treasur\w*|"
                         r"payroll|bookkeep\w*|buchhalt\w*|comptab\w*|operations?|ops|\w+ops|engineer\w*|developer|software|it|data|"
                         r"analy\w*|scien\w*|research\w*|technical|security|systems?|integration|hr|human resources|people|talent|"
                         r"recruit\w*|legal|counsel|lawyer|attorney|compliance|marketing|communications|design\w*|"
                         r"product (manager|owner|lead|director)|project manager|admin\w*|assistant|office|support|"
                         r"customer service|procurement|purchasing|logistics|facilities|quality|warehouse)\b")
SMALL_BOOK = 0.5        # a leader's book under half the other owners' median is "a few accounts"


def not_sellers(reps, books=None):
    """Account owners who aren't sellers, by role and quota: ({rep: reason}, {rep: why kept}, status).

    Left out, with no quota: a company leader (CEO, founder, president ...); a sales leader, or a title from another
    function (finance, operations, engineering, HR ...), when nobody with the same title has a quota and the roster
    gives them no segment. Anyone with a quota stays, whatever the title: that is a player-coach. So does a seller
    whose quota is blank or unreadable, and a title not recognised, which is a question for the user. With no quota
    anywhere a leader is left out only when the book is small next to the others' (books: {rep: companies owned}).
    With no role on any row nobody can be told apart."""
    def words(v):
        s = unicodedata.normalize("NFKD", str(v or "").lower().replace("ß", "ss"))
        s = "".join(c for c in s if not unicodedata.combining(c))
        return " ".join(re.sub(r"[^a-z ]", " ", s).split())
    act = {k: r for k, r in reps.items() if r["active"]}
    if not any(words(r.get("role")) for r in act.values()):
        return {}, {}, "not possible: the files give no role or title, so nobody could be left out by role"
    quotas = any(r.get("quota") for r in act.values())
    with_quota = {words(r.get("role")) for r in reps.values() if r.get("quota")}
    out, kept = {}, {}
    chiefs = {k for k, r in act.items() if EXEC_TITLE.search(words(r.get("role")))}
    sizes = sorted((books or {}).get(k, 0) for k in act if k not in chiefs and (books or {}).get(k))
    usual = statistics.median(sizes) if sizes else None
    for rid, r in sorted(act.items()):
        role, shown = words(r.get("role")), str(r.get("role") or "").strip()
        chief, lead = bool(EXEC_TITLE.search(role)), bool(LEAD_TITLE.search(role))
        if r.get("quota"):
            if chief:
                kept[rid] = f"{shown} with a quota: counted as a rep"
            continue
        if r.get("quota_unreadable"):
            kept[rid] = "the quota can't be read" + (f" (role {shown})" if shown else "")
        elif chief and quotas:
            out[rid] = f"role {shown}, no quota"
        elif chief and not r.get("segment"):
            n = (books or {}).get(rid, 0)
            if usual is not None and n >= SMALL_BOOK * usual:
                kept[rid] = (f"role {shown}; the files have no quotas, and {n} companies is a book like the others' "
                             f"(median {usual:g}), so they may sell")
            else:
                out[rid] = f"role {shown}, no roster segment (the files have no quotas)" + (
                    f", {n} companies against a median of {usual:g}" if usual is not None else "")
        elif not quotas:
            continue                             # no quota anywhere: a blank one says nothing
        elif not role:
            kept[rid] = "no quota and no role on file" + ("" if r["in_roster"] else " (not in the roster)")
        elif role_code(role):
            continue                             # a known role with a blank quota: a gap in the roster, not a non-seller
        elif role not in with_quota and not r.get("segment") and (
                lead or (OTHER_TITLE.search(role) and not SELLER_TITLE.search(role))):
            out[rid] = f"role {shown}, no quota and no roster segment; nobody with that role has a quota"
        else:
            kept[rid] = f"no quota, but the role ({shown}) may sell"
    owners = [k for k in act if (books or {}).get(k)] if books else list(act)
    if out and (all(k in out for k in owners) or all(
            EXEC_TITLE.search(words(act[k].get("role"))) or LEAD_TITLE.search(words(act[k].get("role"))) for k in owners)):
        # only leaders own accounts, whatever their titles: they are the sales team
        return {}, {k: "the only owners are leaders, so they are the sales team" for k in owners}, "assessed"
    return out, kept, "assessed"


def house_owners(reps, books, metric):
    """Likely house or catch-all owners: an active rep with no quota and no roster segment who holds the
    largest book in their peer group, by companies or by the balance metric, in a group where another rep
    has a quota or a segment (so a run with no roster, or a roster with neither, flags nobody)."""
    groups = defaultdict(list)
    for rid, r in sorted(reps.items()):
        if r["active"] and r["peer"] != UNASSIGNED:
            groups[r["peer"]].append(rid)
    out = []
    for g, mem in sorted(groups.items()):
        if not any(reps[x].get("quota") or reps[x].get("segment") for x in mem):
            continue
        top_n = max(books[x]["companies"] for x in mem)
        top_m = max(books[x][metric] for x in mem)
        for rid in mem:
            r = reps[rid]
            if (not r.get("quota") and not r.get("segment") and len(mem) >= 2 and books[rid]["companies"] > 0
                    and (books[rid]["companies"] >= top_n or books[rid][metric] >= top_m)):
                out.append(rid)
    return sorted(out)


def book_accounts(rid, accts, units, owner_map):
    """A rep's book from account-level owners, so roll-ups and holds count where the rows sit."""
    mine = [a for a in accts.values() if owner_map.get(a["id"]) == rid]
    roots = {a["root"] for a in mine}
    return {"companies": len(roots), "accounts": len(mine), "tier_weighted": sum(units[r]["tier_w"] for r in roots),
            "potential": sum(a["potential"] for a in mine), "pipeline": sum(a["pipeline"] for a in mine),
            "arr": sum(a["arr"] for a in mine)}


def group_stats(vals, cfg):
    vals = [v for v in vals]
    if not vals:
        return {"reps": 0}
    mean = sum(vals) / len(vals)
    if len(vals) > 1 and mean == 0:
        return {"reps": len(vals), "mean": 0.0, "cv": 0.0, "max_min": None, "outside_band": 0,
                "indicative": len(vals) < cfg["min_peer_reps"], "verdict": "fine (every book is empty)"}
    cv = statistics.pstdev(vals) / mean if mean > 0 and len(vals) > 1 else None
    mn = min(vals)
    band = frac(cfg["band_pct"])
    out_band = sum(1 for v in vals if mean > 0 and abs(v / mean - 1) > band)
    return {"reps": len(vals), "mean": mean, "cv": None if cv is None else round(cv, 3),
            "max_min": round(max(vals) / mn, 2) if mn > 0 else None, "outside_band": out_band,
            "indicative": len(vals) < cfg["min_peer_reps"],
            "verdict": ("not assessed (one rep)" if cv is None
                        else "rebalance" if (cv >= cfg["cv_rebalance"] or out_band
                                             or mn <= 0 or max(vals) / mn > cfg["max_min"])
                        else "fine" if cv <= cfg["cv_ok"] else "watch")}


def thresholds_met(vals, cfg):
    s = group_stats(vals, cfg)
    if s["reps"] < 2:
        return True
    return s["outside_band"] == 0 and (s["cv"] or 0) <= cfg["cv_ok"] and s["max_min"] is not None and s["max_min"] <= cfg["max_min"]


def propose_moves(accts, units, reps, owner_before, keys, cfg):
    """Roll subsidiaries up to the parent's rep (holding any with an open deal), then balance each
    peer group on the same account-level books the scorecard uses. Moves always go from a rep above
    the group mean to one below it, never overshoot, skip locked and off-segment companies, and
    never send accounts to a rep already above their ramp-adjusted share."""
    moves, holds = [], []
    owner = dict(owner_before)
    active = {r for r, v in reps.items() if v["active"]}
    for u in sorted(units.values(), key=lambda u: u["id"]):
        if not u["owner"] or u["owner"] not in active:
            continue
        for a in u["members"]:
            if a["owner"] and a["owner"] != u["owner"]:
                row = {"account_id": a["id"], "account_name": a["name"], "company_id": u["id"],
                       "from_rep": a["owner"], "to_rep": u["owner"], "peer_group": reps[u["owner"]]["peer"],
                       "type": "roll-up", "potential": round(a["potential"], 2), "open_pipeline": a["pipeline"],
                       "arr": a["arr"], "handover_note": "yes" if a["arr"] >= cfg["large_arr"] else ""}
                if a["pipeline"] > 0 or a["locked"]:
                    row.update(action="hold", to_rep="", reason=f"subsidiary of {u['id']} (owned by {u['owner']}), but "
                               + ("it has an open deal: hand over after the deal closes" if a["pipeline"] > 0 else "it is locked in the file"))
                    holds.append(row)
                else:
                    row.update(action="move", reason=f"subsidiary of {u['id']}; one owner per company, so it goes to the parent's rep")
                    moves.append(row)
                    owner[a["id"]] = u["owner"]
    after_rollup = dict(owner)

    stop = {}
    metric = cfg["balance_on"]
    groups = defaultdict(list)
    for rid in sorted(active):
        if reps[rid]["peer"] != UNASSIGNED and not reps[rid].get("house_excluded"):   # house owners: listed, not balanced
            groups[reps[rid]["peer"]].append(rid)
    eng_rank = {"low": 0, "": 1, "medium": 1, "high": 2}
    held_by = defaultdict(lambda: defaultdict(list))   # rep -> company -> accounts
    for aid, a in accts.items():
        held_by[owner[aid]][a["root"]].append(a)
    for g, members in sorted(groups.items()):
        if len(members) < 2:
            stop[g] = "one rep in the group: nothing to balance"
            continue
        vals = {r: book_accounts(r, accts, units, owner)[metric] for r in members}
        total = sum(vals.values())
        mean = total / len(members)
        ramp_sum = sum(reps[r]["ramp"] for r in members) or 1
        share = {r: total * reps[r]["ramp"] / ramp_sum for r in members}
        n_companies = len({c for r in members for c in held_by[r]})
        budget_n = math.floor(n_companies * frac(cfg["disruption_accounts_pct"]))
        group_pot = sum(book_accounts(r, accts, units, owner)["potential"] for r in members)
        budget_p = group_pot * frac(cfg["disruption_potential_pct"])
        used_n, used_p, reason = 0, 0.0, ""

        def weight(company_accts, uid):
            if metric == "tier_weighted":
                return units[uid]["tier_w"]
            return sum(a[metric] for a in company_accts)

        def candidates(donor):
            out = []
            for uid, held in sorted(held_by[donor].items()):
                u = units[uid]
                if u["lock_reason"] or keys.get(uid) != reps[donor]["peer_primary"]:   # missing or off-segment: listed, not balanced
                    continue
                if len(held) != len(u["members"]):   # part of the company sits elsewhere (held): keep it together
                    continue
                out.append((eng_rank[u["eng"]], weight(held, uid), uid))
            return sorted(out)

        for _ in range(100_000):
            if thresholds_met(list(vals.values()), cfg):
                reason = "thresholds met"
                break
            pick = None
            donors = sorted((r for r in members if vals[r] > mean), key=lambda r: (-vals[r], r))
            recips = sorted((r for r in members if vals[r] < mean and vals[r] < share[r]), key=lambda r: (vals[r], r))
            for donor in donors:
                cands = candidates(donor)
                for recip in recips:
                    c = next((c for c in cands if c[1] > 0 and vals[donor] - c[1] >= vals[recip] + c[1]), None)
                    if c:
                        pick = (donor, recip, c[2], c[1])
                        break
                if pick:
                    break
            if pick is None:
                ramp_blocked = sorted(r for r in members if vals[r] < mean and vals[r] >= share[r])
                reason = "no unlocked company can move from a rep above the mean to one below it without overshooting"
                if ramp_blocked:
                    reason += "; " + ", ".join(ramp_blocked) + " sit below the mean but at or above their ramp-adjusted share, so they receive nothing"
                if metric == "pipeline":
                    reason += "; accounts with pipeline are locked by rule, so pipeline balance can only be fixed by where new pipeline is assigned"
                break
            donor, recip, uid, w = pick
            u = units[uid]
            pot = sum(a["potential"] for a in held_by[donor][uid])
            # the budget is a cap: say what actually moved, which is at or under it
            if used_n + 1 > budget_n:
                reason = (f"disruption budget reached: {used_n} of {n_companies} companies moved "
                          f"({used_n / n_companies:.1%}); one more would pass the "
                          f"{frac(cfg['disruption_accounts_pct']):.0%} cap on companies")
                break
            if used_p + pot > budget_p:
                reason = (f"disruption budget reached: {used_n} of {n_companies} companies moved, "
                          f"{(used_p / group_pot if group_pot else 0):.1%} of the group's potential moved; one more would "
                          f"pass the {frac(cfg['disruption_potential_pct']):.0%} cap on potential")
                break
            used_n += 1
            used_p += pot
            large = u["arr"] >= cfg["large_arr"]
            dv, rv = vals[donor] / mean - 1, vals[recip] / mean - 1
            ramp_note = (f"; {recip} is {reps[recip]['ramp']:.0%} ramped and still under their ramp-adjusted share"
                         if reps[recip]["ramp"] < 1 else "")
            why = (f"{donor} is {dv:+.0%} vs the {g} mean on {metric}, {recip} is {rv:+.0%}; "
                   f"{u['eng'] or 'unknown'} engagement, no open pipeline, {len(u['members'])} account(s) move together")
            for a in sorted(held_by[donor].pop(uid), key=lambda a: a["id"]):
                owner[a["id"]] = recip
                held_by[recip][uid].append(a)
                moves.append({"account_id": a["id"], "account_name": a["name"], "company_id": uid,
                              "from_rep": donor, "to_rep": recip, "peer_group": g, "type": "balance",
                              "action": "move", "potential": round(a["potential"], 2), "open_pipeline": a["pipeline"],
                              "arr": a["arr"], "handover_note": "yes" if large else "",
                              "from_vs_mean": round(dv, 4), "to_vs_mean": round(rv, 4),
                              "reason": why + ramp_note + ("; large customer: joint handover call before the switch" if large else "")})
            vals[donor] = book_accounts(donor, accts, units, owner)[metric]
            vals[recip] = book_accounts(recip, accts, units, owner)[metric]
        stop[g] = reason or "iteration limit"
    return moves, holds, stop, after_rollup, owner


# ---------- capacity ----------

def coverage_need(deals, as_of, cfg):
    """Pipeline coverage needed, from the team's own closed deals (pipeline-coverage: required coverage comes from
    history, not a rule). Required = 1 / win rate of deals closed in the last 12 months. That leaves out slipped
    deals, so it is a floor; a fixed-point conversion from pipeline snapshots is better where kept.
    The count rate (won deals / closed deals) is always worked out. The value rate (won amount / closed amount) is
    used only when won and lost deals both carry real amounts: many CRMs zero or blank a lost deal's amount, and a
    value rate on those reads near 100%. When both can be read, the lower rate sets the multiple, so a few large
    wins don't set a floor the count history doesn't support; both are reported."""
    start = as_of - dt.timedelta(days=365)
    closed = [d for d in deals if d.get("date") and start <= d["date"] <= as_of]
    undated = sum(1 for d in deals if not d.get("date"))
    res = {"closed_deals": len(closed), "won_deals": sum(1 for d in closed if d["won"]),
           "min_deals": cfg["coverage_min_deals"], "required": None, "win_rate": None, "basis": None,
           "count_win_rate": None, "value_win_rate": None, "median_won_cycle_days": None, "notes": []}
    cycles = [d["cycle"] for d in closed if d["won"] and d.get("cycle") is not None]
    if cycles:
        res["median_won_cycle_days"] = round(statistics.median(cycles), 1)
    if len(closed) < cfg["coverage_min_deals"]:
        res["status"] = (f"not assessed: {len(closed)} deals closed in the last 12 months, under the "
                         f"{cfg['coverage_min_deals']} needed to set a coverage target from history"
                         + (f"; {undated} closed deals have no readable close date, so they can't be placed in "
                            "the last 12 months" if undated else ""))
        return res
    count_wr = res["won_deals"] / len(closed)
    res["count_win_rate"] = round(count_wr, 3)
    won = [d for d in closed if d["won"]]
    lost = [d for d in closed if not d["won"]]
    share = frac(cfg["coverage_value_min_share"])

    def valued(ds):
        return sum(1 for d in ds if d.get("amount") is not None and d["amount"] > 0) / len(ds) if ds else 0.0
    value_ok = bool(won) and bool(lost) and valued(won) >= share and valued(lost) >= share
    wr = count_wr
    res["basis"] = f"win rate by count ({res['won_deals']} of {len(closed)} closed deals won)"
    if value_ok:
        pos = [d for d in closed if d.get("amount") is not None and d["amount"] > 0]
        value_wr = sum(d["amount"] for d in pos if d["won"]) / sum(d["amount"] for d in pos)
        res["value_win_rate"] = round(value_wr, 3)
        if value_wr < count_wr:
            wr = value_wr
            res["basis"] = f"value win rate (won amount / closed amount, {len(pos)} closed deals)"
        elif value_wr > count_wr + 0.005:
            res["notes"].append(f"the value win rate is {value_wr:.1%} (larger deals won more often); the lower "
                                f"count rate, {count_wr:.1%}, sets the multiple")
    elif won and lost and valued(lost) < share:
        res["notes"].append(f"only {valued(lost):.0%} of lost deals carry an amount above zero, so a value win rate "
                            "would overstate conversion; the count rate is used")
    elif won and lost:
        res["notes"].append(f"only {valued(won):.0%} of won deals carry an amount, so the count rate is used")
    res["win_rate"] = round(wr, 3)
    if wr <= 0:
        res["status"] = "not assessed: no won deals in the last 12 months"
        return res
    res["required"] = round(1 / wr, 1)
    res["status"] = "assessed"
    return res


def period_bounds(as_of, cfg):
    ps = cfg.get("period_start")
    if ps:
        p0 = ps if isinstance(ps, dt.date) else Parse().date(str(ps), "period_start")
        if p0 and p0 <= as_of:
            return p0, p0 + dt.timedelta(days=365)
    return as_of, as_of + dt.timedelta(days=365)


def remaining_target(r, won_deals, as_of, cfg):
    """What the rep still has to close this period: quota, ramp-adjusted month by month, less what they have
    already won in the period (to-go coverage uses target - closed won)."""
    p0, _ = period_bounds(as_of, cfg)
    months = r.get("ramp_months", cfg["ramp_months"])
    adj = sum(ramp_factor(r.get("start"), p0 + dt.timedelta(days=30.44 * (m + 0.5)), months) for m in range(12)) / 12
    closed = sum(d["amount"] for d in won_deals if d["won"] and d.get("rep") == r["rep"] and d.get("amount") is not None
                 and d.get("date") and p0 <= d["date"] <= as_of) if p0 < as_of else 0.0
    return max(0.0, r["quota"] * adj - closed)


def idle_owned(accts, acc_cols, as_of, cfg, median_cycle, inactive=(), dates=None):
    """Idle owned account rate: owned accounts with no open pipeline and no activity for longer than idle_days.
    The period is set beyond the sales cycle (60 days in the wiki's operator example)."""
    if "last_activity" not in acc_cols:
        return {"status": "not assessed (no last activity date column)"}
    if dates and "last_activity" in dates.withheld:
        return {"status": f"not assessed (the day/month order of the last activity dates {dates.why['last_activity']})"}
    days = cfg["idle_days"] or max(60, math.ceil(median_cycle or 0))
    cut = as_of - dt.timedelta(days=days)
    p = Parse()
    p.order = dict(dates.order) if dates else {}
    by_rep = defaultdict(lambda: {"owned": 0, "idle": 0})
    no_date = 0
    for x in accts.values():
        o = x["owner"]
        if not o:
            continue
        by_rep[o]["owned"] += 1
        d = p.date(x["raw"].get("last_activity"), "last_activity") if x["raw"].get("last_activity") else None
        if x["pipeline"] > 0:
            continue
        if d is None:
            no_date += 1
        if d is None or d < cut:
            by_rep[o]["idle"] += 1
    owned = sum(v["owned"] for v in by_rep.values())
    idle = sum(v["idle"] for v in by_rep.values())
    return {"status": "assessed", "idle_days": days,
            "idle_days_source": "config" if cfg["idle_days"] else "60 days or the median won cycle, whichever is longer",
            "owned": owned, "idle": idle, "rate": round(idle / owned, 3) if owned else None,
            "idle_without_activity_date": no_date,
            "owned_by_inactive_reps": sum(v["owned"] for k, v in by_rep.items() if k in inactive),
            "by_rep": {k: {**v, "rate": round(v["idle"] / v["owned"], 3)} for k, v in sorted(by_rep.items())}}


def some(names, n):
    """The first n names, and how many more there are."""
    return ", ".join(names[:n]) + (f" and {len(names) - n} more" if len(names) > n else "")


def unit_load(unit, metric):
    return unit["tier_w" if metric == "tier_weighted" else metric]


def territories_premature(n_quota_reps, cfg):
    """A few reps are healthy on round robin; territories added too early is a known failure (wiki:
    icp-segmentation-territories)."""
    return 0 < n_quota_reps <= cfg["round_robin_max_reps"]


def capacity(reps, history, p, cfg, as_of, target):
    act = [r for r in reps.values() if r["active"]]
    # bookings capacity counts quota-carrying roles only (capacity-coverage: by role); SDR, BDR, SE and CSM quotas
    # are meetings or assists, not bookings. A blank or unrecognised role still counts and is listed.
    role_ok = {r["rep"]: counts_for_capacity(r.get("role"), cfg) for r in act}
    excluded_roles = sorted(r["rep"] for r in act if role_ok[r["rep"]] is False and r["quota"])
    cap_reps = [r for r in act if role_ok[r["rep"]] is not False]
    quotas = [r["quota"] for r in cap_reps if r["quota"]]
    res = {"target": target, "reps_active": len(act), "reps_with_quota": len(quotas),
           "quota_roles": list(cfg.get("quota_roles") or []), "roles_excluded": excluded_roles,
           "roles_unknown_counted": sorted(r["rep"] for r in cap_reps if role_ok[r["rep"]] is None and r["quota"]),
           "reference": {"reps_at_quota": "48% (Bridge Group 2026)", "median_saas_quota": 875_000,
                         "average_ramp_months": 6.2, "quota_to_ote_note": "roughly 4-5x (Bridge Group 2026: 4.6x across B2B)"}}
    if "start_date" in p.withheld:
        res["status"] = f"not assessed: the day/month order of the start dates {p.why['start_date']}, so ramp is unknown"
        return res
    if not quotas:
        res["status"] = ("not assessed: no quotas (no rep roster, or no quota column)" if not excluded_roles else
                         "not assessed: no rep in a quota-carrying role has a quota")
        return res
    ea = cfg["expected_attainment"]
    att, att_src = (None if ea is None else frac(ea)), "config"   # 85 is 85%, 0.85 is 85%, 105 is 105%
    # trailing 12-month bookings per rep: only wins with a readable amount, a date and a rep count
    start = as_of - dt.timedelta(days=365)
    won = defaultdict(float)
    readable = 0
    for h in history:
        d = h.get("date")
        if h["won"] and h.get("rep") and d and start <= d <= as_of and h.get("amount") is not None:
            won[h["rep"]] += h["amount"]
            readable += 1
    per_rep = {}
    if readable:
        for r in act:
            per_rep[r["rep"]] = {"bookings": round(won.get(r["rep"], 0.0), 0),
                                 "attainment": round(won.get(r["rep"], 0.0) / r["quota"], 3) if r["quota"] else None}
    res["trailing_12m"] = dict(sorted(per_rep.items()))

    def ramped_by(r):   # the date a rep finished ramping
        return r["start"] + dt.timedelta(days=30.44 * r.get("ramp_months", cfg["ramp_months"]))
    # quota-attainment: only reps fully ramped for the whole window (start <= window start - ramp months)
    trailing = {r["rep"]: won.get(r["rep"], 0.0) / r["quota"] for r in cap_reps
                if readable and r["quota"] and r["start"] and ramped_by(r) <= start}
    res["trailing_attainment"] = {k: round(v, 3) for k, v in sorted(trailing.items())}
    res["ramping_in_window"] = sorted(r["rep"] for r in cap_reps if readable and r["quota"] and r["start"]
                                      and ramped_by(r) > start and r["start"] <= as_of)
    if att is None and trailing:
        att, att_src = statistics.median(trailing.values()), "trailing 12 months, median of reps ramped for the whole window"
    if att is None:
        res["status"] = ("not assessed: no expected attainment was given, and no rep with a quota was fully ramped "
                         "for the whole 12-month window, so there is no steady-state attainment to measure"
                         if readable else
                         "not assessed: no expected attainment was given and no dated, rep-level wins with a readable "
                         "amount in the last 12 months of history")
        return res
    res["attainment"], res["attainment_source"] = round(att, 3), att_src
    months = cfg["ramp_months"]

    def year_factor(start, offset_months=0, ramp=months):
        tot = 0.0
        for m in range(offset_months, 12):
            when = as_of + dt.timedelta(days=30.44 * (m + 0.5))
            tot += ramp_factor(start, when, ramp) / 12
        return tot

    cap = 0.0
    for r in cap_reps:
        if r["quota"]:
            cap += r["quota"] * att * year_factor(r["start"], 0, r.get("ramp_months", months))
    # attrition (a user input, default 0): departures spread evenly over the year; each departed rep's
    # remaining months are lost until a backfill starts (backfill_lead_months after the departure), less what
    # the backfill delivers while it ramps
    rate = frac(cfg["rep_attrition_pct"] or 0)
    departures = rate * len(quotas)
    med_q = statistics.median(quotas)
    bf_lead = cfg["backfill_lead_months"] or 0
    lost_one = 0.0   # capacity one departure costs this year
    for mo in range(12):
        backfill_start = as_of + dt.timedelta(days=30.44 * (mo + bf_lead))
        for k in range(mo, 12):
            when = as_of + dt.timedelta(days=30.44 * (k + 0.5))
            f = ramp_factor(backfill_start, when, months) if when >= backfill_start else 0.0
            lost_one += med_q * att * (1 - f) / 12 / 12
    lost = departures * lost_one
    backfills = math.ceil(departures - 1e-9) if departures else 0
    res["attrition"] = {"rate": rate, "source": "user input" if rate else "none assumed (user input, default 0)",
                        "expected_departures": round(departures, 2), "backfills": backfills,
                        "capacity_lost": round(lost, 0), "loss_per_departure": round(lost_one, 0),
                        "backfill_lead_months": bf_lead}
    res["gross_capacity"] = round(cap, 0)
    cap -= lost
    res["capacity"] = round(cap, 0)
    oq = [r["quota"] / r["ote"] for r in cap_reps if r["quota"] and r["ote"]]
    if oq:
        res["quota_to_ote"] = round(statistics.median(oq), 2)
    # quota-to-OTE by segment: about 3x for SMB, 4-5x for mid-market and enterprise (Lemkin)
    outside = []
    for r in sorted(cap_reps, key=lambda x: x["rep"]):
        if r["quota"] and r["ote"]:
            smb = size_rank(r.get("segment") or "") in (0, 1)
            band = list(cfg["quota_ote_range_smb"] if smb else cfg["quota_ote_range"])
            ratio = r["quota"] / r["ote"]
            if not band[0] <= ratio <= band[1]:
                outside.append({"rep": r["rep"], "segment": r.get("segment") or "", "ratio": round(ratio, 2), "band": band})
    res["quota_to_ote_outside"] = outside
    res["median_quota"] = med_q
    if target:
        res["quota_to_target"] = round(sum(quotas) / target, 2)
        # quotas well under the target: capacity is quota x attainment, so the gap mostly measures the
        # unassigned quota, and the hire counts below are conditional on quotas staying as they are
        res["quota_shortfall"] = sum(quotas) / target < frac(cfg["quota_cover_min"])
    if target is None:
        res["status"] = "capacity shown; gap not assessed: no target given"
        return res
    res["gap"] = round(target - cap, 0)
    lead = cfg["hire_lead_months"] or 0
    res["hire_lead_months"] = lead
    hires = []
    if res["gap"] > 0:
        # a role opened at each point starts lead months later (capacity-coverage: allow about three months to hire)
        for q, label in enumerate(["beginning of the plan year", "beginning of Q2", "beginning of Q3", "beginning of Q4"]):
            first = 3 * q + lead
            hire_start = as_of + dt.timedelta(days=30.44 * first)
            contrib = res["median_quota"] * att * year_factor(hire_start, min(12, math.ceil(first - 1e-9)))
            for_gap = math.ceil(res["gap"] / contrib) if contrib > 0 else None
            hires.append({"start": label, "starts_work_month": round(first, 1), "contribution_each": round(contrib, 0),
                          "hires_for_gap": for_gap, "backfills": backfills,
                          "hires_needed": None if for_gap is None else for_gap + backfills})
    # a hire count above max_hire_multiple x the current team is not a plan; it is kept in the list, flagged
    res["max_plausible_hires"] = math.floor(cfg["max_hire_multiple"] * len(act))
    for h in hires:
        h["exceeds_team_multiple"] = h["hires_needed"] is not None and h["hires_needed"] > res["max_plausible_hires"]
        # a team past hire_team_multiple x today's size: the count says how big the gap is, not whom to hire
        n = h["hires_needed"]
        h["team_after"] = None if n is None else len(act) + n
        h["shows_gap_only"] = n is not None and n > 1 and len(act) + n > cfg["hire_team_multiple"] * len(act)
    res["hires"] = hires
    res["status"] = "gap" if res["gap"] > 0 else "covered"
    return res


# ---------- main ----------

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


# where the currency came from, in the reader's words (the summary keeps the short source)
CURRENCY_SOURCE_TEXT = {"--currency": "currency given for this run", "config currency": "currency you gave"}
# The run's currency, set once in main() from --currency, the config, a currency column or the signs on the
# amounts (resolve_currency); the same convention as the pipeline-forecast skill. None keeps the old "$".
# Only these three have a sign here; any other currency is written as its code before the figure.
CURRENCY = {"code": None, "mixed": False}
SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£"}
# a sign in front of an amount that names one currency; a bare $ names no country, so it states no currency
SIGN_CURRENCY = {"€": "EUR", "£": "GBP", "¥": "JPY", "₩": "KRW", "US$": "USD", "AU$": "AUD", "A$": "AUD", "CA$": "CAD",
                 "C$": "CAD", "NZ$": "NZD", "HK$": "HKD", "SG$": "SGD", "S$": "SGD", "MX$": "MXN", "R$": "BRL"}
CODE = re.compile(r"[A-Z]{3}")
MONEY_FIELDS = ("pipeline", "arr", "potential", "revenue", "quota", "ote", "amount")


def cell_currency(v):
    """The currency an amount cell names by its sign or code ('€1,200', 'CA$900', '1200 EUR'), or None."""
    s = str(v or "").strip().strip("()").strip()
    if Parse().num(s, "currency scan") is None:
        return None
    m = re.match(r"(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$|[€£¥₩]", s, re.I)
    if m:
        return SIGN_CURRENCY.get(m.group(0).upper())
    m = re.match(r"([A-Za-z]{3})\s*[\d.]", s) or re.search(r"[\d.]\s*([A-Za-z]{3})$", s)
    return m.group(1).upper() if m else None


def norm_currency(v):
    v = str(v or "").strip().upper()
    return v if CODE.fullmatch(v) else None


def resolve_currency(rows, flag=None):
    """The run's currency: --currency (or config "currency") first, else the one currency the currency column
    or the amounts' signs state. Two or more stated currencies are 'mixed': amounts are added as written, so
    the report shows no sign and says so. Returns {code, source, found, mixed, conflict}."""
    col = {norm_currency(r.get("currency")) for r in rows} - {None}
    signs = {cell_currency(r.get(f)) for r in rows for f in MONEY_FIELDS if r.get(f)} - {None}
    found = sorted(col | signs)
    if flag:
        code = norm_currency(flag)
        return {"code": code, "source": "--currency", "found": found, "mixed": False,
                "conflict": [c for c in found if c != code]}
    if len(found) == 1:
        return {"code": found[0], "source": "currency column" if col else "amount signs", "found": found,
                "mixed": False, "conflict": []}
    return {"code": None, "source": "not stated" if not found else "several stated", "found": found,
            "mixed": len(found) > 1, "conflict": []}


def money(x, unit="currency"):
    if unit != "currency":
        return f"{x:,.0f} pts"
    code = CURRENCY["code"]
    if code is None or code in SYMBOL:
        return f"{SYMBOL.get(code, '$') if not CURRENCY.get('mixed') else ''}{x:,.0f}"
    return f"{code} {x:,.0f}"


def threshold_money(x):
    """A fixed threshold such as the large-customer ARR: in the run's currency, or, when the amounts mix
    currencies, as a number in the data's own currency."""
    return f"{x:,.0f} (in the data's currency)" if CURRENCY.get("mixed") else money(x)


def pct(x):
    return "-" if x is None else f"{x:.0%}"


def short_code(name):
    """A territory code for a group name with no code set: the initials of a name of several words
    ("Named Accounts" -> "NA"), else its first four letters ("Commercial" -> "COMM")."""
    words = re.findall(r"[A-Za-z0-9]+", name)
    if len(words) > 1:
        code = "".join(w[0] for w in words).upper()[:4]
        # a code that reads as a region ("NA") would make names like NA-NA-01; use the first word instead
        return words[0].upper()[:5] if code in REGIONS or code in ("XX", "GEN") else code
    return re.sub(r"[^A-Z0-9]", "", name.upper())[:4] or "GEN"


def csv_safe(v):
    """A text cell starting = + - @ tab or CR gets a leading ' so a spreadsheet shows it instead of running it.
    Numbers, and text that is only a number ("-12%"), are left as they are."""
    if isinstance(v, str) and v.startswith(FORMULA_START) and v != "-" and not NUMBER_TEXT.fullmatch(v):
        return "'" + v
    return v


def rate_text(group, rate, n, interval, cfg, word=""):
    """'Fintech 68% (n=74, 95% 57%-77%)', with 'small sample' under cfg small_sample."""
    small = ", small sample" if n < cfg["small_sample"] else ""
    return f"{group} {rate:.0%}{word} (n={n}, 95% {interval[0]:.0%}-{interval[1]:.0%}{small})"


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: csv_safe(v) for k, v in r.items()} for r in rows)


def fail(msg):
    print(json.dumps({"error": msg}))
    return 1


def size_rank(name):
    """Where a segment name sits from small to large, from the words in it; None when no word says."""
    n = name.lower()
    hits = [r for w, r in SIZE_WORDS if w in n]
    return min(hits) if hits else None


OPEN_WORDS = re.compile(r"(?<![a-z])(?:open|active|progress|pipeline|\bnew\b|prospect|qualif|discover|demo|propos|quot|negotiat|commit|contract|"
                        r"evaluat|trial|pilot|verbal|stage ?\d)", re.I)


def prep(a, cfg):
    """Profile the files and propose a config in the team's words. Changes nothing."""
    files = {k: v for k, v in (("accounts", a.accounts), ("reps", a.reps), ("history", a.history)) if v}
    for k, v in files.items():
        if not os.path.isfile(v):
            return fail(f"{v}: file not found")
    try:
        prof, cols = rl.profile(files, ALIASES, LABELS)
    except rl.PrepError as e:
        return fail(str(e))
    proposal, confirm, lines = {}, [], []
    if cols or LABELS.get("columns"):
        proposal["columns"] = {**cols, **(LABELS.get("columns") or {})}
        confirm += [f"column '{h}' read as {f}" for h, f in cols.items()]
    segs = (prof.get("reps") or {}).get("values", {}).get("segment") or {}
    if segs:
        lines.append("Your reps file names these segments: " + ", ".join(f"{v} ({n} reps)" for v, n in segs.items()) + ".")
        n_bands = len(cfg["size_bands"]) + 1
        ranks = {v: size_rank(v) for v in segs}
        if len(segs) == n_bands and all(r is not None for r in ranks.values()) and len(set(ranks.values())) == n_bands:
            order = sorted(segs, key=lambda v: ranks[v])
            if order != cfg["size_labels"]:
                proposal["size_labels"] = order
            lines.append(f"Proposed size_labels, smallest to largest: {', '.join(order)}. Accounts under "
                         f"{cfg['size_bands'][0]:,} employees fall in {order[0]}, and {cfg['size_bands'][-1]:,}+ in {order[-1]}.")
            confirm.append("the employee cut-offs between " + ", ".join(order) + f" ({', '.join(f'{b:,}' for b in cfg['size_bands'])}) match how your team splits them")
        else:
            lines.append(f"These are not {n_bands} size segments the words make clear, so the rep's segment is "
                         "matched to account groups by name only. Set size_labels (smallest first) and size_bands "
                         "if the segments are size bands; segment by another column (--segment-by) if they are not.")
            confirm.append("whether the rep segments are size bands, and their order from smallest to largest")
        codes = {v: short_code(v) for v in segs}
        known = {"Startups": "ST", "SMB": "SMB", "Mid-market": "MM", "Enterprise": "ENT"}
        codes = {v: known.get(v, c) for v, c in codes.items()}
        if len(set(codes.values())) < len(codes):
            confirm.append("two segments get the same territory code (" + ", ".join(f"{v}: {c}" for v, c in codes.items())
                           + "); set segment_codes")
        lines.append("Territory codes: " + ", ".join(f"{v} = {c}" for v, c in codes.items()) + " (segment_codes changes them).")
    else:
        lines.append("No rep segment column found, so segments keep the standard names: "
                     + ", ".join(cfg["size_labels"]) + ". size_labels renames them.")
    known_groups = {v.lower() for f in ((prof.get("accounts") or {}).get("values") or {}).values() for v in f}
    for v, n in segs.items():
        if size_rank(v) is None and v.lower() not in known_groups:
            confirm.append(f"rep segment '{v}' ({n} rep{'s' if n != 1 else ''}) is not a size word and no account column holds it: what "
                           "does it cover? Until it matches a group, each of those reps is compared with the group holding most of "
                           "their accounts")
    seen = Parse()
    for v, n in ((prof.get("history") or {}).get("values", {}).get("outcome") or {}).items():
        if outcome(v, seen) == "open" and re.sub(r"[^a-z]", "", v.lower()) != "open" and not OPEN_WORDS.search(v):
            confirm.append(f"deal outcome '{v}' ({n} rows) is read as open, so those rows count as neither won nor lost: is it open, "
                           "won, lost or churned?")
    lines.append("Other group names (Startup, Commercial, Enterprise for --segment-by size_class; Named, Territory "
                 "for named_tier) can be renamed under names.")
    return emit(rl.write_prep(a.out, "revops-territories", prof, proposal, confirm, [("Segments", lines)]))


def emit(result):
    print(json.dumps(result, indent=1))
    return 0


def _main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--accounts", required=True)
    ap.add_argument("--reps")
    ap.add_argument("--history")
    ap.add_argument("--locks")
    ap.add_argument("--config")
    ap.add_argument("--segment-by")
    ap.add_argument("--target")
    ap.add_argument("--as-of")
    ap.add_argument("--currency", help="ISO code of the amounts (e.g. CAD) when the files state no currency")
    ap.add_argument("--prep", action="store_true",
                    help="profile the files and propose a config in the team's own names, then stop")
    ap.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                 "guidance for its segments and the closest worked case")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    global LABELS, NAMES
    CURRENCY.update(code=None, mixed=False)
    cfg = json.loads(json.dumps(DEFAULTS))
    LABELS, NAMES = {}, rl.Names({})
    if a.config:
        try:
            with open(a.config, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            return fail(f"config: {e}")
        if not isinstance(user, dict):
            return fail("config: must be a JSON object")
        user, LABELS = rl.split(user)
        problem = rl.check(LABELS, ALIASES, STANDARD_NAMES)
        if problem:
            return fail(f"config: {problem}")
        NAMES = rl.Names(LABELS.get("names"))
        cfg.update(user)
    labs = cfg["size_labels"]
    if (not isinstance(labs, list) or len(labs) != len(cfg["size_bands"]) + 1
            or not all(isinstance(x, str) and x.strip() for x in labs) or len({x.strip().lower() for x in labs}) != len(labs)):
        return fail(f"config: size_labels needs {len(cfg['size_bands']) + 1} different names, one more than size_bands")
    global STANDARD
    std_bands = DEFAULTS["size_labels"] if len(labs) == len(DEFAULTS["size_labels"]) else [f"band {i + 1}" for i in range(len(labs))]
    STANDARD = {**NAMES.back, **dict(zip(labs, std_bands))}
    if not isinstance(cfg.get("segment_codes", {}), dict):
        return fail("config: segment_codes must be an object of group name to code")
    if a.prep:
        return prep(a, cfg)
    try:   # share keys are read once here; the other percent keys go through frac() where they are used
        for k in ("min_coverage", "staff_share", "named_share", "named_flag_share"):
            cfg[k] = frac(float(cfg[k]))
        cfg["tier_shares"] = [frac(float(x)) for x in cfg["tier_shares"]]
    except (TypeError, ValueError):
        return fail("config: min_coverage, staff_share, named_share, named_flag_share and tier_shares must be numbers")
    p = Parse()
    as_of = dt.date.today()
    if a.as_of:
        as_of = p.date(a.as_of, "--as-of")
        if as_of is None:
            return fail(f"--as-of '{a.as_of}' is not a date (use YYYY-MM-DD)")
    target = p.num(a.target, "--target") if a.target else (p.num(cfg["target"], "target") if cfg["target"] else None)
    if a.target and target is None:
        return fail(f"--target '{a.target}' is not a number")
    seg_by = [s.strip() for s in (a.segment_by or "size_band").split(",") if s.strip()]
    bad = [s for s in seg_by if s not in DIM_NAMES]
    if bad or not 1 <= len(seg_by) <= 2:
        return fail(f"--segment-by takes one or two of: {', '.join(DIM_NAMES)}")
    if cfg["balance_on"] not in ("potential", "tier_weighted", "pipeline"):
        return fail("balance_on must be potential, tier_weighted or pipeline")

    try:
        acc_rows, acc_cols = read_table(a.accounts)
        rep_rows, rep_cols = read_table(a.reps) if a.reps else ([], set())
        hist_rows, hist_cols = read_table(a.history) if a.history else ([], set())
        locks, lock_err = read_locks(a.locks) if a.locks else ([], None)
    except (OSError, ValueError, csv.Error) as e:
        return fail(str(e))
    if lock_err:
        return fail(lock_err)
    cur_flag = a.currency or cfg.get("currency")
    if cur_flag and not norm_currency(cur_flag):
        return fail(f"{'--currency' if a.currency else 'config currency'}: '{cur_flag}' is not a three-letter ISO code "
                    "such as USD, EUR or CAD")
    cur_check = resolve_currency(acc_rows + rep_rows + hist_rows, cur_flag)
    if cur_flag and not a.currency:
        cur_check["source"] = "config currency"
    CURRENCY.update(code=cur_check["code"], mixed=cur_check["mixed"])

    if dates_rule.problem(cfg["date_order"]):
        return fail("config: " + dates_rule.problem(cfg["date_order"]))
    others = dates_rule.agreed({"accounts": acc_rows, "reps": rep_rows, "history": hist_rows})
    for rows, col, name in ((acc_rows, "last_activity", "accounts"), (rep_rows, "start_date", "reps"), (hist_rows, "close_date", "history")):
        p.prescan(rows, [col], name, cfg["date_order"], others)      # before sorting, so row numbers are the file's

    def sort_rows(rows):   # file order must never change a result
        return sorted(rows, key=lambda r: sorted(r.items()))
    acc_rows, rep_rows, hist_rows = sort_rows(acc_rows), sort_rows(rep_rows), sort_rows(hist_rows)
    if not acc_rows:
        return fail("the accounts file has no rows")
    if "account_id" not in acc_cols or "owner" not in acc_cols:
        return fail("the accounts file needs an account ID and an owner column; "
                    "found: " + ", ".join(sorted(acc_cols)))

    accts, dq = clean_accounts(acc_rows, p, locks)
    if not accts:
        return fail("no accounts with an ID")
    fams, ru = roll_up(accts)
    dq.update(ru)
    unit_kind = potentials(accts, cfg)
    units = build_units(fams, cfg)
    reps, rep_notes = load_reps(rep_rows, p, units, as_of, cfg)
    if not any(v["active"] for v in reps.values()):
        return fail("no active rep: the owner column is empty and no roster lists an active rep")

    # history -> deals per company
    acct_unit = {aid: x["root"] for aid, x in accts.items()}
    acct_unit.update({old: acct_unit[new] for old, new in dq["merged_ids"].items() if new in acct_unit})
    deals, churn, unmatched = [], set(), 0
    team_deals = []   # every closed deal, matched to an account or not: the team's win rate for coverage
    for h in hist_rows:
        uid = acct_unit.get(h.get("account_id", ""))
        if uid is None:
            unmatched += 1
            o = outcome(h.get("outcome"), Parse())
            if o in ("won", "lost"):
                q = Parse()
                q.order, q.withheld, q.why = p.order, p.withheld, p.why
                team_deals.append({"won": o == "won", "amount": q.num(h.get("amount"), "amount"),
                                   "cycle": q.num(h.get("cycle_days"), "cycle_days"), "rep": h.get("rep", ""),
                                   "date": q.date(h.get("close_date"), "close_date")})
            continue
        o = outcome(h.get("outcome"), p)
        rec = {"unit": uid, "won": o == "won", "amount": p.num(h.get("amount"), "amount"),
               "cycle": p.num(h.get("cycle_days"), "cycle_days"), "rep": h.get("rep", ""),
               "date": p.date(h.get("close_date"), "close_date")}
        if o == "churned":
            churn.add(uid)
        elif o in ("won", "lost"):
            deals.append(rec)
            team_deals.append(rec)

    hist_dates = sorted(d["date"] for d in deals if d["date"])
    history_range = (hist_dates[0].isoformat(), hist_dates[-1].isoformat()) if hist_dates else None
    recs_by_co = company_records(deals, churn)
    active_reps = [r for r in reps.values() if r["active"]]
    all_ids = sorted(units)
    explorer = explore(units, all_ids, DIM_NAMES, recs_by_co, cfg, len(active_reps), "all accounts")
    applied = seg_by[0]
    applied_row = next(r for r in explorer if r["dimension"] == applied)
    keys = applied_row["keys"]
    seg_note = ""
    if applied_row["coverage"] < cfg["min_coverage"]:
        if a.segment_by:
            return fail(f"--segment-by {applied}: only {applied_row['coverage']:.0%} of companies have a value, under the "
                        f"{cfg['min_coverage']:.0%} minimum. Fill the field (or infer it, labelled inferred) or choose another dimension.")
        roster_seg = {r["rep"]: r["segment"] for r in reps.values() if r["segment"]}
        keys = {uid: roster_seg.get(u["owner"], "All accounts") if roster_seg else "All accounts" for uid, u in units.items()}
        applied = "roster segment" if roster_seg else "one peer group"
        seg_note = (f"Size bands are not assessed ({applied_row['coverage']:.0%} of companies have a headcount), so peer "
                    + ("groups follow the roster segments." if roster_seg else "groups are not split: every rep is compared with every other."))
    second_rows = []
    fam = {d: f for d, f, _ in DIMENSIONS}
    tot_potential = max(1e-9, sum(u["potential"] for u in units.values()))
    for g in sorted({k for k in keys.values() if k not in ("(missing)", "Other")} if applied in DIM_NAMES else []):
        ids = sorted(uid for uid, k in keys.items() if k == g)
        n_g = sum(1 for r in active_reps if r["segment"] == g) or max(
            1, round(len(active_reps) * applied_row["group_potential"].get(g, 0) / tot_potential))
        dims = [d for d in DIM_NAMES if fam[d] != fam.get(applied) and d != "named_tier"]
        second_rows += explore(units, ids, dims, recs_by_co, cfg, n_g, f"{applied} = {g}")
    stats = score_tests(explorer + second_rows, cfg)
    dim_src = {"size_band": "employees", "size_class": "employees", "region": "country", "country": "country",
               "state": "state", "zip3": "zip"}
    no_col = {d: f"no {dim_src.get(d, d)} column" for d in DIM_NAMES
              if d != "named_tier" and dim_src.get(d, d) not in acc_cols}
    mark_separation(explorer + second_rows, not hist_rows, no_col)
    primary, primary_basis = best_option(explorer, cfg), "outcomes"
    if primary is None:
        conv = next((r for r in explorer if r["dimension"] == "size_band" and r["coverage"] >= cfg["min_coverage"]), None)
        primary, primary_basis = (conv, "convention") if conv else (None, None)
    secondary = None
    cands = [r for r in second_rows if r["outcomes"] and r["outcomes"]["win_rate"]["verdict"] == "separates"
             and r["coverage"] >= cfg["min_coverage"] and r["staffable"]]
    if cands:
        secondary = sorted(cands, key=lambda r: (r["outcomes"]["win_rate"]["p"], -r["metrics_separating"],
                                                 r["scope"], DIM_NAMES.index(r["dimension"])))[0]
    pots_sorted = sorted((u["potential"] for u in units.values()), reverse=True)
    named_n = max(1, math.ceil(len(pots_sorted) * cfg["named_share"]))
    named_share = sum(pots_sorted[:named_n]) / max(1e-9, sum(pots_sorted))
    named_ok = len(units) >= cfg["named_min_companies"]
    need_named = named_ok and named_share >= cfg["named_flag_share"]
    if not named_ok:   # the report calls the named tier not assessed, so its separation is not tested either
        for r in explorer + second_rows:
            if r["dimension"] == "named_tier":
                r.update(separation_status="not_tested", measures_tested=None,
                         separation_note=f"fewer than {cfg['named_min_companies']} companies")

    # balance on the applied segmentation
    sec_keys = next(r for r in explorer if r["dimension"] == seg_by[1])["keys"] if len(seg_by) > 1 else None
    # a CEO who owns a few accounts is no peer of the reps: left out before any group is formed
    non_sellers, kept_owners, role_check = not_sellers(
        reps, Counter({o: len({x["root"] for x in accts.values() if x["owner"] == o}) for o in {x["owner"] for x in accts.values()} if o})
    ) if rep_rows else (
        {}, {}, "not possible: no rep roster, so there is no role to go by")
    if cfg["exclude_house_owners"]:
        for rid in non_sellers:
            reps[rid]["house_excluded"] = True
    combined = assign_peer_groups(reps, accts, keys, sec_keys)
    owner_before = {aid: x["owner"] for aid, x in accts.items()}
    before = {rid: book_accounts(rid, accts, units, owner_before) for rid in reps}
    active = sorted(r for r, v in reps.items() if v["active"])
    metric = cfg["balance_on"]
    # a catch-all owner's book would set the peer mean and drain into moves; flagged always, left out by default
    house = house_owners(reps, before, metric) if rep_rows else []
    house_out = set(house) if cfg["exclude_house_owners"] else set()
    owning = {o for o in owner_before.values() if o}
    non_sellers = {k: v for k, v in non_sellers.items() if k in owning and k not in house}   # house owners have their own line
    kept_owners = {k: v for k, v in kept_owners.items() if k in owning and k not in house}
    excluded = house_out | (set(non_sellers) if cfg["exclude_house_owners"] else set())
    for rid in excluded:
        reps[rid]["house_excluded"] = True
    peer = defaultdict(list)
    for rid in active:
        if rid not in excluded:
            peer[reps[rid]["peer"]].append(rid)
    gstats_before = {g: group_stats([before[r][metric] for r in m], cfg) for g, m in sorted(peer.items())}
    moves, holds, stop, owner_mid, owner_after = propose_moves(accts, units, reps, owner_before, keys, cfg)
    mid = {rid: book_accounts(rid, accts, units, owner_mid) for rid in reps}
    gstats_mid = {g: group_stats([mid[r][metric] for r in m], cfg) for g, m in sorted(peer.items())}
    after = {rid: book_accounts(rid, accts, units, owner_after) for rid in reps}
    gstats_after = {g: group_stats([after[r][metric] for r in m], cfg) for g, m in sorted(peer.items())}

    cap = capacity(reps, deals, p, cfg, as_of, target)
    t12 = cap.get("trailing_12m", {})

    # scorecard
    region_pot = defaultdict(lambda: defaultdict(float))
    sec_pot = defaultdict(lambda: defaultdict(float))
    off_seg_sets = defaultdict(set)
    co_pot = defaultdict(lambda: defaultdict(float))
    co_arr = defaultdict(lambda: defaultdict(float))
    for aid, x in accts.items():
        o, uid = owner_before[aid], x["root"]
        co_pot[o][uid] += x["potential"]
        co_arr[o][uid] += x["arr"]
        region_pot[o][region_of(units[uid]["top"]["raw"].get("country")) or "XX"] += x["potential"]
        if sec_keys:
            sec_pot[o][sec_keys[uid]] += x["potential"]
        if o in reps and keys[uid] != "(missing)" and keys[uid] != reps[o]["peer_primary"]:
            off_seg_sets[o].add(uid)
    off_seg = Counter({o: len(v) for o, v in off_seg_sets.items()})
    seg_code = {"Startups": "ST", "SMB": "SMB", "Mid-market": "MM", "Enterprise": "ENT",
                **{k: str(v) for k, v in (cfg.get("segment_codes") or {}).items()}}
    fam_of = {d: f for d, f, _ in DIMENSIONS}
    name_n = Counter()
    # pipeline coverage: open pipeline / remaining ramp-adjusted target, against a multiple from the team's own
    # win rate; without enough history it is not assessed (no fixed 3x rule)
    need = coverage_need(team_deals, as_of, cfg)
    p0, p1 = period_bounds(as_of, cfg)
    need["period"] = [p0.isoformat(), p1.isoformat()]
    need["period_source"] = "config period_start" if p0 < as_of else "the next 12 months from the as-of date"
    days_left = (p1 - as_of).days
    if need["required"] and need["median_won_cycle_days"] and need["median_won_cycle_days"] > days_left:
        need["status"] = (f"not assessed: the median won cycle ({need['median_won_cycle_days']:g} days) is longer than "
                          f"the {days_left} days left in the period, so most open pipeline can't close in it")
        need["required"] = None
    if str(cfg.get("pricing_model") or "").lower() in ("usage", "usage-based", "hybrid", "consumption"):
        need["notes"].append("usage or hybrid pricing: count committed new business only; consumption expansion "
                             "shouldn't use pipeline coverage")
    score_rows = []
    conc_cut = frac(cfg["concentration_share"])
    concentrated = []
    for rid in sorted(reps, key=lambda r: (reps[r]["peer"], r)):
        r = reps[rid]
        b = before[rid]
        book_pot = sum(co_pot[rid].values())
        top_co = max(sorted(co_pot[rid]), key=lambda k: co_pot[rid][k]) if co_pot[rid] else None
        top_share = co_pot[rid][top_co] / book_pot if top_co and book_pot > 0 else None
        if top_share is not None and top_share > conc_cut and r["active"]:
            concentrated.append((rid, top_co, top_share))
        gs = gstats_before.get(r["peer"], {})
        mean = gs.get("mean") if r["active"] else None
        reg = max(sorted(region_pot[rid]), key=lambda k: region_pot[rid][k]) if region_pot[rid] else "XX"
        code = seg_code.get(r["peer"]) or short_code(r["peer"])
        sec = ""
        if sec_keys and sec_pot[rid]:
            sv = max(sorted(sec_pot[rid]), key=lambda k: sec_pot[rid][k])
            sec = "-" + (re.sub(r"[^A-Z0-9]", "", sv.upper())[:4] or "X")
        base = f"{code}{sec}" if fam_of.get(applied) == "geo" else f"{reg}-{code}{sec}"
        name_n[base] += 1
        group_ramp = sum(reps[x]["ramp"] for x in peer.get(r["peer"], []))
        group_tot = sum(before[x][metric] for x in peer.get(r["peer"], []))
        fair = group_tot * r["ramp"] / group_ramp if r["active"] and group_ramp and rid not in excluded else None
        cov = b["pipeline"] / r["quota"] if r["quota"] else None
        cov_flag, cov_left = "", None
        if r["quota"] and r["active"] and counts_for_capacity(r.get("role"), cfg) is not False:
            if need["required"] is None:
                cov_flag = "not assessed"
            else:
                left = remaining_target(r, deals, as_of, cfg)
                if left > 0:
                    cov_left = b["pipeline"] / left
                    cov_flag = "low" if cov_left < need["required"] else "ok"
        dev = (b[metric] / mean - 1) if mean else None
        score_rows.append({
            "rep": rid, "territory": f"{base}-{name_n[base]:02d}" if r["active"] else "", "peer_group": r["peer"],
            "roster_segment": r["segment"], "active": "yes" if r["active"] else "no", "in_roster": "yes" if r["in_roster"] else "no",
            "ramp_pct": round(r["ramp"] * 100) if r["start"] else "", "quota": r["quota"] or "",
            "ramp_adjusted_capacity": round(r["quota"] * r["ramp"]) if r["quota"] else "", "companies": b["companies"], "accounts": b["accounts"],
            "tier_weighted": b["tier_weighted"], "potential": round(b["potential"], 0), "pipeline": round(b["pipeline"], 0),
            "arr": round(b["arr"], 0), "customers": sum(1 for v in co_arr[rid].values() if v > 0),
            "largest_company": top_co or "", "largest_company_share": "" if top_share is None else f"{top_share:.0%}",
            "concentrated": "yes" if top_share is not None and top_share > conc_cut else "",
            f"{metric}_vs_peer_mean": "" if dev is None else f"{dev:+.0%}",
            "in_band": "" if dev is None else ("yes" if abs(dev) <= frac(cfg["band_pct"]) else "no"),
            "ramp_adjusted_vs_fair_share": "" if not fair else f"{b[metric] / fair - 1:+.0%}",
            "pipeline_x_quota": "" if cov is None else round(cov, 2),
            "pipeline_coverage": cov_flag,
            "pipeline_x_remaining_target": "" if cov_left is None else round(cov_left, 2),
            "required_coverage": need["required"] if cov_flag in ("low", "ok") else "",
            "trailing_12m_bookings": t12[rid]["bookings"] if rid in t12 else "",
            "trailing_12m_attainment": "" if rid not in t12 or t12[rid]["attainment"] is None else f"{t12[rid]['attainment']:.0%}",
            "off_segment_companies": off_seg[rid], "peer_group_indicative": "yes" if gs.get("indicative") else "",
            "house_account": "likely" if rid in house else "",
            "not_a_seller": non_sellers.get(rid, ""),
        })
    os.makedirs(a.out, exist_ok=True)
    write_csv(os.path.join(a.out, "balance_scorecard.csv"), score_rows, list(score_rows[0]))

    # companies kept out of balancing: listed for a separate assignment step
    review = []
    by_group = defaultdict(list)
    for rid in active:
        if rid not in excluded:
            by_group[reps[rid]["peer_primary"]].append(rid)
    # suggestions are spread: each one counts toward the next (largest first), one rep per company, and a rep who
    # hands companies over in the balance moves is asked last, so no rep is told both to give and to take
    givers = {m["from_rep"] for m in moves if m["type"] == "balance"}
    pending = set(house) | set(non_sellers)   # owners whose books wait on a decision of their own
    load, pick = {r: after[r][metric] for r in active}, {}
    off_units = {x["root"]: keys.get(x["root"]) for aid, x in accts.items() if owner_after[aid] in active and
                 keys.get(x["root"]) not in ("(missing)", reps[owner_after[aid]]["peer_primary"])}
    for uid in sorted(off_units, key=lambda u: (-unit_load(units[u], metric), u)):
        reps_in = [r for r in by_group.get(off_units[uid], []) if r not in givers] or by_group.get(off_units[uid])
        if reps_in:
            pick[uid] = min(reps_in, key=lambda r: (load[r], r))
            load[pick[uid]] += unit_load(units[uid], metric)
    for aid, x in sorted(accts.items()):
        o, uid = owner_after[aid], x["root"]
        k = keys.get(uid)
        base = {"action": "review", "account_id": aid, "account_name": x["name"], "company_id": uid, "from_rep": o,
                "potential": round(x["potential"], 2), "open_pipeline": x["pipeline"], "arr": x["arr"], "handover_note": ""}
        if k == "(missing)":
            review.append({**base, "type": "missing segment value", "to_rep": "", "peer_group": "",
                           "reason": f"no {applied} value: fill it (or infer it, labelled inferred), then assign it to a rep in the matching group"})
        elif o in active and k != reps[o]["peer_primary"] and by_group.get(k):
            to, lock = pick[uid], units[uid]["lock_reason"]
            when = (f"move only if {o}'s companies are to change hands: see the decision on {o}" if o in pending else
                    "move at the next planning cycle")
            review.append({**base, "type": "off-segment", "to_rep": to, "peer_group": k,
                           "reason": f"{applied} is {k} but {o} works {reps[o]['peer_primary']}; suggested: {to}, the "
                                     f"least-loaded {k} rep, counting the other suggestions. One rep, one segment: {when}" + (f", and not while it is locked ({lock})" if lock else "")})
        elif o in active and k != reps[o]["peer_primary"]:
            review.append({**base, "type": "off-segment, no rep in group", "to_rep": "", "peer_group": k,
                           "reason": f"{applied} is {k} but no active rep works {k}: decide whether to staff it or keep it with {o}"})

    mv_cols = ["action", "type", "account_id", "account_name", "company_id", "from_rep", "to_rep", "peer_group",
               "potential", "open_pipeline", "arr", "handover_note", "from_vs_mean", "to_vs_mean", "reason"]
    write_csv(os.path.join(a.out, "moves.csv"), moves + holds + review, mv_cols)

    ba = []
    for rid in sorted(active, key=lambda r: (reps[r]["peer"], r)):
        b0, b1 = before[rid], after[rid]
        # a group whose only owners are left out of the peer means has no stats: no mean to compare with
        m0 = gstats_before.get(reps[rid]["peer"], {}).get("mean")
        m1 = gstats_after.get(reps[rid]["peer"], {}).get("mean")
        ba.append({"rep": rid, "peer_group": reps[rid]["peer"],
                   "companies_before": b0["companies"], "companies_after": b1["companies"],
                   "accounts_before": b0["accounts"], "accounts_after": b1["accounts"],
                   "potential_before": round(b0["potential"]), "potential_after": round(b1["potential"]),
                   "potential_change": round(b1["potential"] - b0["potential"]),
                   "pipeline_before": round(b0["pipeline"]), "pipeline_after": round(b1["pipeline"]),
                   f"{metric}_vs_mean_before": f"{b0[metric] / m0 - 1:+.0%}" if m0 else "",
                   f"{metric}_vs_mean_after": f"{b1[metric] / m1 - 1:+.0%}" if m1 else ""})
    write_csv(os.path.join(a.out, "before_after.csv"), ba, list(ba[0]) if ba else ["rep"])

    opt_rows = []
    for r in explorer + second_rows:
        o = r["outcomes"] or {}

        def cell(k):
            v = o.get(k)
            if not v:
                return "not assessed (no history)"
            if v["verdict"] == "not assessed":
                return f"not assessed ({v['why']})"
            return f"{v['verdict']} (effect {v['effect']}, p={v['p']})"

        def rates(k, word=""):
            v = o.get(k)
            if not v or "interval_95" not in v:
                return ""
            return "; ".join(rate_text(g, v["by_group"][g], v["n"][g], v["interval_95"][g], cfg, word) for g in v["by_group"])
        opt_rows.append({"scope": r["scope"], "dimension": r["dimension"], "coverage": r["coverage"],
                         "groups": r["groups"], "groups_with_full_book": r["groups_with_full_book"],
                         "potential_in_full_book_groups": r["potential_in_full_book_groups"],
                         "staffable": "yes" if r["staffable"] else "no",
                         "win_rate": cell("win_rate"), "deal_size": cell("deal_size"), "cycle": cell("cycle"),
                         "retention": cell("retention"), "metrics_separating": r["metrics_separating"] if o else "",
                         "groups_detail": "; ".join(f"{k}: {r['group_accounts'][k]} cos, {v:,.0f}"
                                                    for k, v in r["group_potential"].items())
                         if r["coverage"] > 0 else f"not assessed ({no_col.get(r['dimension'], 'no values')})",
                         "win_rate_by_group": rates("win_rate"), "retention_by_group": rates("retention", " churned"),
                         "separation": separation_text(r)})
    write_csv(os.path.join(a.out, "segment_options.csv"), opt_rows, list(opt_rows[0]))

    # data checks
    fields = ["parent_id", "employees", "revenue", "country", "state", "zip", "industry", "sub_industry", "naics",
              "use_case", "company_type", "funding_stage", "pipeline", "arr", "fit_score", "potential", "engagement"]
    coverage = {f: (round(sum(1 for x in accts.values() if x["raw"].get(f)) / len(accts), 3) if f in acc_cols else None)
                for f in fields}
    unowned = [u for u in units.values() if not u["owner"]]
    leavers = sorted(r for r, v in reps.items() if not v["active"])
    leaver_books = {r: before[r] for r in leavers}
    split_fams = sorted({m["company_id"] for m in moves + holds if m["type"] == "roll-up"})
    multinational = sum(1 for u in units.values()
                        if len({(a["raw"].get("country") or "").upper() for a in u["members"]} - {""}) > 1)
    proxy_n = sum(1 for x in accts.values() if x["pot_src"].startswith("proxy"))
    no_pot = sum(1 for x in accts.values() if x["pot_src"].startswith("not assessed"))
    not_assessed = []
    if not hist_rows:
        not_assessed.append("outcome separation in the segment explorer (no history file)")
    else:
        for col, what in (("account_id", "all history (no account ID column)"),
                          ("outcome", "all history (no outcome column: expected won / lost / churned)"),
                          ("amount", "deal size and history-based attainment (no amount column)"),
                          ("cycle_days", "sales cycle (no cycle days column)"),
                          ("rep", "history-based attainment (no rep column)")):
            if col not in hist_cols:
                not_assessed.append(what)
    no_start = sorted(r for r, v in reps.items() if v["active"] and v["in_roster"] and v["start"] is None)
    if "close_date" in p.withheld:
        not_assessed.append("everything that rests on close dates (the history file's day/month order " + p.why["close_date"] + ")")
    if "start_date" in p.withheld:
        not_assessed.append(f"ramp (the day/month order of the start dates {p.why['start_date']})")
    elif no_start:
        not_assessed.append("ramp for " + ", ".join(no_start[:8]) + " (no start date; counted as fully ramped)")
    if not rep_rows:
        not_assessed.append("ramp, quota, pipeline / quota and capacity (no rep roster)")
    elif "quota" not in rep_cols:
        not_assessed.append("pipeline / quota and capacity (no quota column in the roster)")
    if "pipeline" not in acc_cols:
        not_assessed.append("open-pipeline locks and pipeline balance (no open pipeline column)")
    if "engagement" not in acc_cols:
        not_assessed.append("engagement ordering of moves and active-relationship locks (no engagement column)")
    if "arr" not in acc_cols:
        not_assessed.append("large-customer locks and handover notes (no ARR column)")
    if cap.get("status", "").startswith("not assessed") and rep_rows:
        not_assessed.append("capacity: " + cap["status"].replace("not assessed: ", ""))

    if need["required"] is None and any(r["quota"] for r in reps.values()):
        not_assessed.append("pipeline coverage: " + need["status"].replace("not assessed: ", ""))
    idle = idle_owned(accts, acc_cols, as_of, cfg, need["median_won_cycle_days"], set(leavers), p)
    if idle["status"] != "assessed":
        not_assessed.append("idle owned accounts " + idle["status"].replace("not assessed ", ""))
    n_quota_reps = cap.get("reps_with_quota", 0)
    premature = territories_premature(n_quota_reps, cfg)

    off_rows = {r["company_id"]: r for r in review if r["type"] == "off-segment"}

    def off_hint(owners):
        n = sum(r["from_rep"] in owners for r in off_rows.values())
        return f" (if they move, `moves.csv` suggests a rep for the {n} outside the owner's segment)" if n else ""

    # recommendations
    recs = []
    if premature:
        recs.append({"when": "this quarter", "what": f"Consider staying on round robin (or an open pool) instead of fixed "
                     f"territories while the team has {n_quota_reps} quota-carrying reps",
                     "why": f"with {cfg['round_robin_max_reps']} or fewer reps, ownership rarely matters yet and fixed books "
                            "lock accounts away from reps; territories added too early is a known failure [operator]",
                     "measure": "share of accounts worked in the last quarter", "owner": "sales leader", "effort": "S",
                     "decision": True})
    if idle["status"] == "assessed" and idle["idle"]:
        recs.append({"when": "this quarter", "what": f"Return or review the {idle['idle']} owned accounts idle for over "
                     f"{idle['idle_days']} days (no open pipeline, no activity)",
                     "why": f"{idle['rate']:.0%} of owned accounts are held but not worked, so nobody else can work them",
                     "measure": "idle owned account rate", "owner": "RevOps and sales leader", "effort": "M",
                     "decision": True})
    band_s = f"±{frac(cfg['band_pct']):.0%}"
    for g, s in gstats_before.items():
        gm = sorted({m["company_id"] for m in moves if m["peer_group"] == g and m["type"] == "balance"})
        if s.get("reps", 0) >= 2 and (s["outside_band"] or (s["cv"] or 0) >= cfg["cv_rebalance"]):
            worst = max(peer[g], key=lambda r: (abs(before[r][metric] / s["mean"] - 1) if s["mean"] else 0, r))
            dev = before[worst][metric] / s["mean"] - 1 if s["mean"] else 0
            recs.append({"when": "this quarter", "what": f"Apply the {len(gm)} proposed balance moves in {g} at the start of the next quarter",
                         "why": f"{s['outside_band']} of {s['reps']} reps sit outside the {band_s} band on {metric} "
                                f"(worst: {worst} at {dev:+.0%}); CV {s['cv']}"
                                + ("; fewer than %d reps, so indicative only" % cfg["min_peer_reps"] if s["indicative"] else ""),
                         "measure": f"reps inside the {band_s} band and CV in {g} after the moves", "owner": "RevOps and sales leader",
                         "effort": "M", "decision": True})
    roll = [m for m in moves if m["type"] == "roll-up"]
    if roll or holds:
        recs.append({"when": "this week", "what": f"Move {len(roll)} subsidiaries to their parent's rep"
                     + (f"; hold {len(holds)} until their open deal closes" if holds else ""),
                     "why": f"{len(split_fams)} companies are split across reps; one company should have one owner",
                     "measure": "companies with more than one owner", "owner": "RevOps", "effort": "S"})
    if leavers and any(leaver_books[r]["companies"] for r in leavers):
        n = sum(leaver_books[r]["companies"] for r in leavers)
        recs.append({"when": "this week", "what": f"Decide how to cover the books of reps marked inactive ({', '.join(leavers)}): split now, hold for the backfill, or move strategic accounts now",
                     "why": f"{n} companies sit with reps who are leaving", "measure": "days any active account goes without an owner",
                     "owner": "sales leader", "effort": "S", "decision": True})
    if house:
        recs.append({"when": "this quarter", "what": f"Confirm whether {', '.join(house)} {'is a house or catch-all owner' if len(house) == 1 else 'are house or catch-all owners'}; "
                     "if so, decide which of those companies go to segment reps and which stay as house accounts" + off_hint(house),
                     "why": "no quota, no roster segment and the largest book in the peer group"
                            + ("; left out of the peer means and balance moves until you decide" if house_out else ""),
                     "measure": "companies held by owners with no quota", "owner": "sales leader and RevOps",
                     "effort": "S", "decision": True})
    if non_sellers:
        n = sum(before[k]["companies"] for k in non_sellers)
        recs.append({"when": "this quarter", "what": f"Decide who takes the {n} compan{'y' if n == 1 else 'ies'} owned by {', '.join(sorted(non_sellers))}, or confirm that they sell them or that the accounts stay there" + off_hint(non_sellers),
                     "why": "; ".join(f"{k}: {v}" for k, v in sorted(non_sellers.items())),
                     "measure": "companies held by owners with no quota", "owner": "sales leader and RevOps",
                     "effort": "S", "decision": True})
    if unowned:
        recs.append({"when": "this week", "what": f"Assign the {len(unowned)} companies with no owner",
                     "why": "no active account should be unowned for more than a week", "measure": "unowned companies",
                     "owner": "RevOps", "effort": "S"})
    if secondary:
        wr = secondary["outcomes"]["win_rate"]
        detail = ""
        if wr["verdict"] == "separates":
            hi = max(wr["by_group"], key=lambda k: (wr["by_group"][k], k))
            lo = min(wr["by_group"], key=lambda k: (wr["by_group"][k], k))
            detail = f": win rate {wr['by_group'][hi]:.0%} in {hi} vs {wr['by_group'][lo]:.0%} in {lo}"
        recs.append({"when": "this quarter", "what": f"Within {secondary['scope']}, specialise by {secondary['dimension']}",
                     "why": f"it separates outcomes there{detail}, and each group can carry a full book",
                     "measure": "win rate by group two quarters after the change", "owner": "sales leader",
                     "effort": "L", "decision": True})
    for rid, co, sh in concentrated:
        recs.append({"when": "this quarter", "what": f"Consider a named-account owner or a co-owner for {co} ({units[co]['name'] or 'no name'}) in {rid}'s book",
                     "why": f"it holds {sh:.0%} of {rid}'s potential, so one account decides the book",
                     "measure": "largest company's share of the book", "owner": "sales leader", "effort": "S", "decision": True})
    if need_named:
        recs.append({"when": "this quarter", "what": f"Carve out a named-account tier for the top {named_n} companies by potential",
                     "why": f"they hold {named_share:.0%} of all potential", "measure": "coverage and pipeline on named accounts",
                     "owner": "sales leader", "effort": "M", "decision": True})
    hires_ok = [h for h in cap.get("hires", []) if h["hires_needed"] is not None]
    plausible = [h for h in hires_ok if not h["exceeds_team_multiple"]]
    if cap.get("status") == "gap" and cap.get("quota_shortfall"):
        cond = ((f"if quotas stay as they are, the gap equals {plausible[0]['hires_needed']} hires for a team of "
                 f"{cap['reps_active']}, a sign to check the target, quotas and ramp, not a hiring plan"
                 if plausible[0]["shows_gap_only"] else
                 f"if quotas stay as they are, {plausible[0]['hires_needed']} hire(s) opened at the {plausible[0]['start']} "
                 "would close the gap") if plausible else
                f"if quotas stay as they are, every hiring option needs more than {cfg['max_hire_multiple']}x the current "
                f"team of {cap['reps_active']} active reps, which is not a plan")
        recs.append({"when": "this quarter", "what": "Set or raise quotas to cover the target before deciding on hires",
                     "why": f"quotas cover only {cap['quota_to_target']}x of the {money(target)} target, so most of the "
                            f"{money(cap['gap'])} gap is quota nobody carries; {cond}",
                     "measure": "quota assigned vs target, then capacity vs target", "owner": "sales leader and finance",
                     "effort": "M", "decision": True})
    elif cap.get("status") == "gap" and hires_ok and hires_ok[0]["shows_gap_only"]:
        h, sold = hires_ok[0], sum(v["bookings"] for v in (cap.get("trailing_12m") or {}).values())
        recs.append({"when": "this quarter", "what": "Check the target, the quotas and the ramp and attainment behind the "
                     f"{money(cap['gap'])} capacity gap before planning any hires",
                     "why": f"capacity {money(cap['capacity'])} vs target {money(target)}"
                            + (f" ({money(sold)} booked in the last 12 months)" if sold else "")
                            + f": closing the gap by hiring alone would mean {h['hires_needed']} hires on a team of "
                            f"{cap['reps_active']}, opened at the {h['start']}, which shows the size of the gap, not a plan",
                     "measure": "capacity vs target once target, quotas and ramp are confirmed; then agree a hiring number "
                                "or a lower target", "owner": "sales leader and finance", "effort": "M", "decision": True})
    elif cap.get("status") == "gap" and plausible:
        h = plausible[0]
        h2 = plausible[1] if len(plausible) > 1 and not plausible[1]["shows_gap_only"] else None
        recs.append({"when": "this quarter", "what": f"Hire {h['hires_needed']} rep{'s' if h['hires_needed'] != 1 else ''}, opening the roles at the {h['start']}"
                     + (f" (or {h2['hires_needed']} if opened at the {h2['start']})" if h2 else "")
                     + (f"; they start about {cap['hire_lead_months']:g} months after the role opens" if cap.get("hire_lead_months") else ""),
                     "why": f"capacity {money(cap['capacity'])} vs target {money(target)}: a gap of {money(cap['gap'])}",
                     "measure": "capacity vs target each quarter", "owner": "sales leader and finance", "effort": "L", "decision": True})
    bf = cap.get("attrition", {}).get("backfills", 0)
    if bf and cap.get("status") != "gap":
        recs.append({"when": "this quarter", "what": f"Plan {bf} backfill hire{'s' if bf != 1 else ''} for expected rep departures",
                     "why": f"at your attrition input of {cap['attrition']['rate']:.0%} a year, {cap['attrition']['expected_departures']:g} reps are expected to leave",
                     "measure": "open seats and days each seat stays empty", "owner": "sales leader and finance",
                     "effort": "M", "decision": True})
    off_rows = {r["company_id"]: r for r in review if r["type"] == "off-segment"}
    offs = len(off_rows)
    # a company waits when its owner's whole book is up for a decision, or while it is locked
    off_wait = {c: r["from_rep"] for c, r in off_rows.items() if r["from_rep"] in pending}
    off_locked = {c for c in off_rows if c not in off_wait and units[c]["lock_reason"]}
    off_go = offs - len(off_wait) - len(off_locked)
    offs_norep = len({r["company_id"] for r in review if r["type"] == "off-segment, no rep in group"})
    if off_go or off_locked:
        recs.append({"when": "this quarter", "what": (
                         f"Move {off_go} off-segment compan{'y' if off_go == 1 else 'ies'} listed in `moves.csv` (action review) to the "
                         f"suggested {'rep in its' if off_go == 1 else 'reps in their'} segment at the next planning cycle" if off_go else
                         f"Plan the move of {len(off_locked)} off-segment compan{'y' if len(off_locked) == 1 else 'ies'} listed in "
                         "`moves.csv` (action review) once no longer locked")
                     + (f"; {len(off_locked)} more {'waits' if len(off_locked) == 1 else 'wait'} until the open deal closes or the lock ends" if off_go and off_locked else "")
                     + (f". The other {len(off_wait)} wait for the decision on {', '.join(sorted(set(off_wait.values())))}" if off_wait else ""),
                     "why": "one rep, one segment", "measure": "reps with accounts in more than one segment", "owner": "RevOps",
                     "effort": "M"})
    low_cov = [r["dimension"] for r in explorer if r["coverage"] < cfg["min_coverage"] and r["dimension"] in ("company_type", "use_case")]
    if low_cov:
        recs.append({"when": "this quarter", "what": "Fill " + " and ".join(low_cov) + " from each company's website (labelled inferred)",
                     "why": "these dimensions can't be judged at their current coverage", "measure": "field coverage",
                     "owner": "RevOps", "effort": "M"})
    lowpipe = [r["rep"] for r in score_rows if r["pipeline_coverage"] == "low" and r["active"] == "yes"]
    if lowpipe and need["required"]:
        recs.append({"when": "this quarter", "what": f"Review pipeline generation for the {len(lowpipe)} rep{'s' if len(lowpipe) != 1 else ''} "
                     f"under {need['required']:g}x pipeline to remaining target",
                     "why": f"{', '.join(lowpipe[:6])}{'...' if len(lowpipe) > 6 else ''} hold less open pipeline than "
                            f"{need['required']:g}x what they still have to close; {need['required']:g}x is 1 / your "
                            f"{need['win_rate']:.1%} win rate over the last 12 months ({need['basis']}). Clean stale deals first, then check",
                     "measure": "pipeline / remaining target per rep", "owner": "sales leader", "effort": "M"})
    week = [r for r in recs if r["when"] == "this week"]
    for r in week[3:]:
        r["when"] = "this quarter"
    recs.sort(key=lambda r: r["when"] != "this week")

    # the applied segmentation on all accounts: tested with nothing separating is the finding; not tested is not
    sep_row = next((r for r in explorer if r["dimension"] == seg_by[0]), None)
    if sep_row is not None and applied not in DIM_NAMES:   # under min_coverage: peer groups fell back, not tested
        sep_row = {"separation_status": "not_tested", "measures_tested": None, "metrics_separating": 0,
                   "separation_note": f"{seg_by[0]} has values for {sep_row['coverage']:.0%} of companies, under the "
                                      f"{cfg['min_coverage']:.0%} minimum, so peer groups follow {applied}"}
    applied_sep = {"dimension": seg_by[0], "status": sep_row["separation_status"] if sep_row else "not_tested",
                   "measures_tested": sep_row["measures_tested"] if sep_row else None,
                   "metrics_separating": sep_row["metrics_separating"] if sep_row else 0,
                   "note": sep_row["separation_note"] if sep_row else "not a dimension the explorer tests"}
    summary = {
        "as_of": as_of.isoformat(), "config": cfg, "segment_by": seg_by, "balance_on": metric,
        "currency": cur_check["code"], "currency_check": cur_check,
        "data": {**dq, "companies": len(units), "potential_unit": unit_kind, "potential_proxy_accounts": proxy_n,
                 "potential_missing_accounts": no_pot, "coverage": coverage, "parse_failures": dict(sorted(p.fail.items())),
                 "mixed_date_formats": p.mixed_dates(), "date_check": [dates_rule.public(c) for c in p.checks], "unknown_statuses_as_open": dict(sorted(p.unknown_status.items())),
                 "history_rows_unmatched": unmatched, "closed_deals": len(deals), "churned_companies": len(churn),
                 "not_assessed": not_assessed},
        "segments": {"primary": primary["dimension"] if primary else None, "primary_basis": primary_basis,
                     "secondary": {"scope": secondary["scope"], "dimension": secondary["dimension"]} if secondary else None,
                     "named_tier_needed": need_named, "named_share": round(named_share, 3),
                     "named_tier_assessed": named_ok, "statistics": stats, "combined_peer_groups": combined,
                     "options": [{k: v for k, v in r.items() if k not in ("keys", "tests")} for r in explorer + second_rows],
                     "separation": {"applied": applied_sep}},
        "balance": {"before": gstats_before, "after": gstats_after, "stop_reasons": stop,
                    "house_owners": house, "house_owners_excluded": bool(house_out),
                    "left_out": [{"rep": k, "role": reps[k]["role"], "reason": v, "companies": before[k]["companies"],
                                  "potential": round(before[k]["potential"], 2)} for k, v in sorted(non_sellers.items())],
                    "left_out_applied": bool(non_sellers) and cfg["exclude_house_owners"],
                    "kept_owners": [{"rep": k, "reason": v} for k, v in sorted(kept_owners.items())],
                    "role_check": role_check},
        "moves": {"balance": len({m["company_id"] for m in moves if m["type"] == "balance"}),
                  "balance_accounts": sum(1 for m in moves if m["type"] == "balance"), "roll_up": len(roll), "held": len(holds),
                  "handover_notes": sum(1 for m in moves if m["handover_note"])},
        "capacity": cap, "pipeline_coverage": need, "idle_owned_accounts": idle,
        "early_stage": {"quota_reps": n_quota_reps, "territories_may_be_premature": premature,
                        "round_robin_max_reps": cfg["round_robin_max_reps"]},
        "rules_of_engagement": {"multinational_companies": multinational, "unowned_companies": len(unowned),
                                                  "leaving_reps": leavers, "split_companies": len(split_fams)},
        "recommendations": recs,
    }
    with open(os.path.join(a.out, "territories_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)

    # ---------- report ----------
    U = unit_kind
    L = ["# Territory and capacity report", "",
         f"Data as of {as_of}. {len(units)} companies ({len(accts)} accounts) across {len(active)} active reps. "
         f"Balanced on **{metric}** within peer groups set by **{', '.join(seg_by)}**"
         + ("" if a.segment_by else " (the default; confirm the segmentation below before acting on any move)") + ".",
         "", f"*Limit:* {NOT_WORKLOAD}", "", "## Data checks", "",
         *[f"- **Dates:** {c['note']}" for c in dates_rule.first(p.checks)],
         f"- Rows read: {dq['rows']}. Duplicates removed: {dq['duplicate_ids']} repeated IDs, {dq['duplicate_domains']} repeated domains"
         + (" (" + ", ".join(f"{k} merged into {v}" for k, v in list(dq["merged_ids"].items())[:6]) + "; history and locks follow the kept ID)"
            if dq["merged_ids"] else "") + ". Subsidiaries sharing a parent's domain are kept.",
         f"- Companies with subsidiaries: {len([f for f in fams.values() if len(f) > 1])}. "
         f"Parent ID not in the file: {dq['parent_not_in_file']}; parent loops: {dq['parent_loops']}.",
         f"- Potential: {len(accts) - proxy_n - no_pot} accounts supplied, {proxy_n} from a headcount proxy (labelled per account), "
         f"{no_pot} not assessed." + (" No supplied potential, so potential is an index, not money." if U == "index" else "")]
    src = CURRENCY_SOURCE_TEXT.get(cur_check["source"], cur_check["source"])
    if cur_check["mixed"]:
        L.append(f"- **Amounts in {len(cur_check['found'])} currencies** ({', '.join(cur_check['found'])}): totals mix "
                 "currencies. Amounts are added as written, not converted, so books, means, capacity and the gap mix "
                 "them and are shown with no sign. Convert to one currency, or run once per currency, before relying "
                 "on any amount.")
    elif cur_check["conflict"]:
        L.append(f"- Amounts read as {cur_check['code']} (from the {src}), but the files also state "
                 f"{', '.join(cur_check['conflict'])}: check that every amount is in {cur_check['code']}.")
    elif cur_check["code"]:
        L.append(f"- Amounts are in {cur_check['code']} (from the {src}).")
    else:
        L.append("- No currency stated (no currency column, currency sign or currency given for the run): amounts are "
                 "shown with $.")
    L.append(f"- Locks applied: {dq['locks_applied']} accounts (locks file and `locked` column)."
             + (f" Lock IDs not read because they match no account: {', '.join(dq['locks_unmatched'][:10])}"
                + (" …" if len(dq['locks_unmatched']) > 10 else "") + "." if dq["locks_unmatched"] else ""))
    for c in dq["owner_conflicts"][:5]:
        L.append(f"- Duplicate rows with different owners: {', '.join(c['ids'])} ({c['kind']}; owners "
                 f"{', '.join(c['owners'])}; kept {c['kept'] or 'none'}). Confirm the owner.")
    L += [f"- {n}" for n in p.notes]
    if p.fail:
        L.append("- Values that could not be read (left blank, not guessed): " + ", ".join(f"{k} {v}" for k, v in sorted(p.fail.items())) + ".")
    if p.unknown_status:
        L.append("- Outcomes not recognised, treated as open and left out: " + ", ".join(f'"{k}" ({v})' for k, v in sorted(p.unknown_status.items())) + ".")
    if hist_rows:
        L.append(f"- History: {len(deals)} closed deals, {len(churn)} churned companies; {unmatched} rows match no account.")
    L += rep_notes and [f"- {n}" for n in rep_notes] or []
    L.append("- Field coverage: " + ", ".join(f"{k} {pct(v)}" if v is not None else f"{k} missing" for k, v in coverage.items()) + ".")
    if not_assessed:
        L += ["- **Not assessed:** " + "; ".join(not_assessed) + "."]

    q = stats["q"]
    L += ["", "## Segment explorer", "",
          "Each dimension is tested on all accounts, then inside each group of the applied segmentation. "
          f"*Separates* means the gap clears the effect floor (win rate {frac(cfg['winrate_gap']) * 100:.0f} points, retention "
          f"{frac(cfg['retention_gap']) * 100:.0f} points, "
          f"deal size and cycle {cfg['size_ratio']}x; [pack default]) **and** survives a Benjamini-Hochberg false-discovery "
          f"correction at q = {q} [pack default] across all {stats['tests']} tests. Each p-value comes from shuffling group labels "
          "across companies (inside size bands for other dimensions), "
          f"{cfg['permutations']} shuffles first and up to {stats['permutations_refined']} for close cases [pack default]. "
          f"Groups with fewer than {cfg['min_group_deals']} closed deals ({cfg['min_group_won']} won deals for size and cycle) "
          f"are left out [pack default]. *Staffable* means at least two groups each carry a full book and together hold "
          f"{cfg['staff_share']:.0%}+ of the potential [pack default].", ""]
    if history_range:
        L.append(f"History used: {history_range[0]} to {history_range[1]} ({len(deals)} closed deals).")
        L.append("")
    L += ["| Dimension | Coverage | Groups (full books) | Staffable | Win rate | Deal size | Cycle | Retention |",
          "|---|---|---|---|---|---|---|---|"]

    def short(o, k):
        if not o:
            return "not assessed"
        v = o[k]
        return "not assessed" if v["verdict"] == "not assessed" else ("**separates**" if v["verdict"] == "separates" else "no")
    for r in explorer:
        if r["dimension"] in no_col and r["coverage"] == 0:
            L.append(f"| {r['dimension']} | not assessed ({no_col[r['dimension']]}) | - | - | - | - | - | - |")
            continue
        if r["dimension"] == "named_tier" and not named_ok:
            L.append(f"| named_tier | not assessed (fewer than {cfg['named_min_companies']} companies [pack default]) | - | - | - | - | - | - |")
            continue
        L.append(f"| {r['dimension']} | {pct(r['coverage'])} | {r['groups']} ({r['groups_with_full_book']}) | "
                 f"{'yes' if r['staffable'] else 'no'} | {short(r['outcomes'], 'win_rate')} | {short(r['outcomes'], 'deal_size')} | "
                 f"{short(r['outcomes'], 'cycle')} | {short(r['outcomes'], 'retention')} |")
    L.append("")

    def gain_cost(row):
        """Specialisation gain (effect size) vs coverage cost (extra groups, geographic spread)."""
        o = row["outcomes"] or {}
        gains = []
        for ms, label in (("win_rate", "win rate"), ("retention", "retention"), ("deal_size", "deal size"), ("cycle", "cycle")):
            v = o.get(ms)
            if v and v.get("verdict") == "separates":
                gains.append(f"{label} gap {v['effect'] * 100:.0f} points" if ms in ("win_rate", "retention")
                             else f"{label} {v['effect']:.1f}x between groups")
        extra = max(0, row["groups_with_full_book"] - 1)
        spread = ""
        if fam.get(row["dimension"]) != "geo":
            regs = defaultdict(set)
            for uid, k in row["keys"].items():
                if k != "(missing)":
                    regs[k].add(region_of(units[uid]["top"]["raw"].get("country")) or "unknown")
            if regs:
                spread = f"; each group spans up to {max(len(v) for v in regs.values())} regions"
        return (f"  - Specialisation gain vs coverage cost: gain = {', '.join(gains) or 'none measured'}; "
                f"cost = {extra} extra peer group{'s' if extra != 1 else ''}{spread}.")

    if primary and primary_basis == "outcomes":
        L.append(f"- **Recommended primary dimension: {primary['dimension']}** "
                 f"({primary['metrics_separating']} outcome measure{'s' if primary['metrics_separating'] != 1 else ''} separate).")
        L.append(gain_cost(primary))
    elif primary:
        L.append("- **Primary: size bands as a convention; no dimension separates outcomes**"
                 + (" (no history, so outcomes are not assessed)." if not hist_rows else "."))
    else:
        L.append(f"- No dimension has {cfg['min_coverage']:.0%}+ coverage [pack default] and can be staffed; fix the data first.")
    if seg_note:
        L.append(f"- {seg_note}")
    if secondary:
        wr = secondary["outcomes"]["win_rate"]
        L.append(f"- **Recommended secondary: {secondary['dimension']} within {secondary['scope']}**. Win rate by group: "
                 + ", ".join(rate_text(k, v, wr["n"][k], wr["interval_95"][k], cfg) for k, v in wr["by_group"].items())
                 + f". 95% Wilson intervals; under {cfg['small_sample']} deals is a small sample [pack default].")
        L.append(gain_cost(secondary))
    else:
        L.append("- No secondary dimension separates win rate within the applied groups"
                 + ("" if hist_rows else " (not assessed: no history)") + ".")
    if combined:
        L.append("- Combined peer groups (primary / secondary, 2+ reps each): " + ", ".join(combined)
                 + ". Reps in a combination with fewer than 2 reps stay in their primary group.")
    if named_ok:
        L.append(f"- Named tier: the top {named_n} companies hold {named_share:.0%} of potential (flag at "
                 f"{cfg['named_flag_share']:.0%} [pack default]); "
                 + ("a named-account tier is worth carving out." if need_named else "no separate named tier needed on this data."))
    else:
        L.append(f"- Named tier: not assessed (fewer than {cfg['named_min_companies']} companies [pack default]).")
    tested_none = [r["dimension"] for r in explorer if r["separation_status"] == "tested_none_separate"]
    by_why = defaultdict(list)
    for r in explorer:
        if r["separation_status"] == "not_tested":
            by_why[r["separation_note"]].append(r["dimension"])
    untested = [f"{why} ({', '.join(dims)})" for why, dims in by_why.items()]
    if tested_none:
        L.append("- Tested, none separate: " + ", ".join(tested_none) + ". These cuts were tested on all accounts "
                 "and no outcome measure differs between their groups.")
    if untested:
        L.append("- Not tested: " + "; ".join(untested) + ". A cut that was not tested is not evidence either way.")
    if applied_sep["status"] == "tested_none_separate":
        L.append(f"- The applied segmentation ({applied_sep['dimension']}) was tested on all accounts and no outcome "
                 "measure separates: its groups don't predict win rate, deal size, cycle or retention in this history.")
    L.append("- Full table, including every dimension inside each group: `segment_options.csv`.")

    L += ["", "## Balance by peer group", "", f"Main metric: {metric}. Band: {band_s} of the peer mean "
          "[research, adapted from Zoltners and Lorimer's workload band]. CV: fine at or under "
          f"{cfg['cv_ok']}, rebalance at {cfg['cv_rebalance']}+ [practitioner, Umbrex, adapted from workload per capacity]. "
          f"Largest / smallest book: {cfg['max_min']} or less [pack default]. Groups under {cfg['min_peer_reps']} reps "
          "are indicative only [practitioner].", "",
          "| Peer group | Reps | Mean | CV | Max / min | Outside band | Verdict | After moves: CV, outside band |", "|---|---|---|---|---|---|---|---|"]
    for g, s in gstats_before.items():
        s1 = gstats_after[g]
        mean_s = f"{s['mean']:.0f}" if metric == "tier_weighted" else money(s["mean"], U if metric == "potential" else "currency")
        L.append(f"| {g}{' (indicative only)' if s['indicative'] else ''} | {s['reps']} | {mean_s} | {s['cv'] if s['cv'] is not None else '-'} | "
                 f"{s['max_min'] if s['max_min'] is not None else 'n/a'} | {s['outside_band']} | {s['verdict']} | "
                 f"{s1['cv'] if s1['cv'] is not None else '-'}, {s1['outside_band']} |")
    worse = [g for g in gstats_before if (gstats_mid[g].get("cv") or 0) > (gstats_before[g].get("cv") or 0) + 1e-9]
    if worse and any(m["type"] == "roll-up" for m in moves):
        L += ["", "Roll-ups come first and can raise the spread: CV rose after roll-ups in " + ", ".join(
            f"{g} ({gstats_before[g]['cv']} to {gstats_mid[g]['cv']})" for g in worse)
              + ". Balance moves then start from the rolled-up books."]
    # The count in the table leaves excluded house owners out; so does this list (they have their own line below).
    out_reps = [r for r in score_rows if r["in_band"] == "no" and r["rep"] not in excluded]
    if out_reps:
        L += ["", "Reps outside the band: " + ", ".join(f"{r['rep']} ({r[f'{metric}_vs_peer_mean']}, {r['peer_group']})" for r in out_reps) + "."]
    if house:
        L.append("Flagged as a likely house or catch-all owner (no quota, no roster segment and the "
                 "largest book in the peer group by companies or " + metric + "): "
                 + ", ".join(f"{r['rep']} ({r['peer_group']}, {r['companies']} companies, {r[f'{metric}_vs_peer_mean'] or '-'} vs "
                             "the other reps' mean)" for r in score_rows if r["house_account"]) + ". "
                 + ("They are left out of the peer means and balance moves (the run can be set to balance them like "
                    "any rep); roll-ups and off-segment review rows still apply to their companies. "
                    if house_out else "They are balanced like any rep, as the settings for this run asked. ")
                 + "Column `house_account` in `balance_scorecard.csv`. Confirm who owns these books.")
    if non_sellers:
        L.append(("Left out of the peer means and balance moves, because by role they lead the company or work in another function, with no quota on file: " if excluded else
                  "Own accounts but don't look like reps; counted as reps, as the settings for this run asked: ")
                 + "; ".join(f"{k} ({before[k]['companies']} companies; {v})" for k, v in sorted(non_sellers.items()))
                 + ". Column `not_a_seller` in `balance_scorecard.csv`. If one of them does sell, put a quota in the roster.")
    elif not role_check.startswith("assessed"):
        L.append(f"Leaving out leaders who own accounts was {role_check}" + (
            " (the likely house owner above is flagged by its book)." if house else "."))
    if kept_owners:
        L.append("Counted as reps, to confirm: " + "; ".join(f"{k} ({v})" for k, v in sorted(kept_owners.items())) + ".")
    act_rows = [r for r in score_rows if r["active"] == "yes"]
    L.append("Customers (companies with ARR above 0) and the largest company's share of potential, per rep: "
             + ", ".join(f"{r['rep']} {r['customers']}" + (f" / {r['largest_company_share']}" if r["largest_company_share"] else "")
                         for r in act_rows) + ".")
    if concentrated:
        L.append(f"Concentrated books (one company holds more than {conc_cut:.0%} of the book's potential [pack default]): "
                 + ", ".join(f"{rid} ({co} {units[co]['name'] or ''}, {sh:.0%})".replace(" ,", ",") for rid, co, sh in concentrated)
                 + ". Consider a named-account owner or a co-owner for that company.")
    else:
        L.append(f"No book has one company above {conc_cut:.0%} of its potential [pack default].")
    ramping = [r for r in score_rows if r["active"] == "yes" and r["ramp_pct"] != "" and r["ramp_pct"] < 100]
    if ramping:
        L.append("Ramping reps (ramp-adjusted fair share in `balance_scorecard.csv`): "
                 + ", ".join(f"{r['rep']} {r['ramp_pct']}% ramped, {r['ramp_adjusted_vs_fair_share']} vs a ramp-adjusted share" for r in ramping) + ".")
    loads = {g: round(sum(before[r]["companies"] for r in mem) / len(mem)) for g, mem in sorted(peer.items()) if mem}
    L.append("Companies per rep: " + ", ".join(f"{g} {v}" for g, v in loads.items()) + ". For context only, not a test: "
             "published loads differ (Clay: 60 / 50 / 45 by size band [company]; Umbrex: SMB 150-300, mid-market 50-150, "
                 "enterprise 15-40 [practitioner, no source cited]).")
    if offs:
        L.append(f"Off-segment companies (rep owns accounts outside their peer group): {offs}, listed in `moves.csv` "
                 "as `action = review`, type `off-segment`, each with a suggested rep. One rep, one segment [practitioner]."
                 + (f" {len(off_wait)} of them belong to {', '.join(sorted(set(off_wait.values())))} and move only if you decide "
                    "that those companies change hands." if off_wait else "")
                 + (f" {len(off_locked)} more {'is' if len(off_locked) == 1 else 'are'} locked today (open pipeline or a lock in "
                    f"the file) and {'stays' if len(off_locked) == 1 else 'stay'} until that ends." if off_locked else ""))
    if offs_norep:
        L.append(f"Off-segment companies whose group has no active rep: {offs_norep}, listed in `moves.csv` as type "
                 "`off-segment, no rep in group`: staff the group or keep them where they are.")
    n_missing = sum(1 for r in review if r["type"] == "missing segment value")
    if n_missing:
        L.append(f"Accounts with no {applied} value: {n_missing}. They are kept out of balancing and listed in `moves.csv` "
                 "(`action = review`, type `missing segment value`) for a separate assignment step.")
    if need["required"]:
        L.append(f"Pipeline coverage: open pipeline ÷ what each rep still has to close this period (quota, ramp-adjusted, "
                 f"less won deals in the period: {need['period_source']}). Needed: {need['required']:g}x = 1 ÷ your "
                 f"{need['win_rate']:.1%} {need['basis']}, deals closed in the last 12 months "
                 "[practitioner: Kellogg; a floor, since it leaves out slipped deals]. Below it: "
                 + (", ".join(f"{r['rep']} {r['pipeline_x_remaining_target']}x" for r in score_rows
                              if r["active"] == "yes" and r["pipeline_coverage"] == "low") or "none")
                 + ". Open pipeline has no close date here, so deals beyond the period count too; clean stale deals first."
                 + "".join(f" Note: {n}." for n in need["notes"]))
    elif any(r["quota"] for r in score_rows):
        L.append(f"Pipeline coverage {need['status']}. No fixed multiple is applied: the multiple a team needs comes "
                 "from its own win rate [practitioner: Kellogg].")

    bal_rows = [m for m in moves if m["type"] == "balance"]
    bal = sorted({m["company_id"] for m in bal_rows})
    tot_units = len(units)
    tot_pot = sum(u["potential"] for u in units.values()) or 1
    L += ["", "## Proposed moves", "",
          f"- Balance moves: **{len(bal)}** companies ({len(bal) / tot_units:.1%} of companies, "
          f"{sum(m['potential'] for m in bal_rows) / tot_pot:.1%} of potential). Budget: {frac(cfg['disruption_accounts_pct']):.0%} of companies "
          f"or {frac(cfg['disruption_potential_pct']):.0%} of potential per peer group [pack default]. A company only moves from a rep "
          "above the peer mean to one below it, and never to a ramping rep already at or above their ramp-adjusted share.",
          f"- Roll-up moves (subsidiary to parent's rep): {len(roll)}. Held until an open deal closes: {len(holds)}.",
          f"- Locked and never moved: open pipeline, accounts locked in the file, and customers with ARR of {threshold_money(cfg['large_arr'])} or more "
          "and high engagement. Moved customers of that size get a handover note [research, adapted: Zoltners and Lorimer found "
          "large accounts lost sales after reassignment unless a handover was run]."
          + (" Balancing on pipeline: accounts with open pipeline are locked by rule, so only the rest can move, "
             "and pipeline balance can improve only by moving companies with no pipeline." if metric == "pipeline" else ""),
          "- Where each group stopped: " + "; ".join(
              f"{g}: {s}" + (f", so {gstats_after[g]['outside_band']} of {gstats_after[g]['reps']} reps are still outside the "
                             "band after these moves" if g in gstats_after and gstats_after[g].get("outside_band") else "")
              for g, s in sorted(stop.items())) + ".", ""]
    for m in (moves + holds)[:15]:
        L.append(f"- {m['action']} {m['account_id']} ({m['account_name']}) {m['from_rep']} → {m['to_rep'] or '-'}: {m['reason']}.")
    if len(moves + holds) > 15:
        L.append(f"- … {len(moves + holds) - 15} more in `moves.csv`.")
    L.append("\nPer rep before and after: `before_after.csv`. Apply moves at the start of a quarter, not mid-cycle.")

    L += ["", "## Capacity", ""]
    if cap.get("quota_shortfall"):
        L.append(f"- **Quota check: quotas cover only {cap['quota_to_target']}x of target: set or raise quotas before hiring.** "
                 f"Assigned quota is under {frac(cfg['quota_cover_min']):.0%} of the target [pack default], and capacity is "
                 "quota × attainment, so most of the gap below is quota no rep carries. The hire counts are what closes "
                 "the gap only if quotas stay as they are.")
    if "capacity" in cap:
        src = (f"your figure of {cfg['expected_attainment']} read as {cap['attainment']:.1%}" if cap["attainment_source"] == "config"
               else cap["attainment_source"])
        L.append(f"- Capacity for the next 12 months: **{money(cap['capacity'])}** = quota × attainment ({cap['attainment']:.0%}, "
                 f"{src}) × ramp ({cfg['ramp_months']}-month linear ramp [research firm: Bridge Group average; linear is a pack default]), "
                 f"for {cap['reps_with_quota']} active reps with a quota. Capacity is counted by role [practitioner: "
                 f"Kellogg]: {cap['reps_with_quota'] - len(cap['roles_unknown_counted'])} in a quota-carrying role "
                 f"({', '.join(cap['quota_roles']) or 'none set'})"
                 + (f" and {len(cap['roles_unknown_counted'])} whose role is blank or not one of those, counted because they "
                    f"carry a quota: {some(cap['roles_unknown_counted'], 8)}." if cap["roles_unknown_counted"] else ".")
                 + (f" Left out as non-quota roles: {', '.join(cap['roles_excluded'])}." if cap["roles_excluded"] else ""))
        if cap["attainment_source"] != "config":
            L.append("- Attainment counts only reps fully ramped for the whole 12-month window (start at least the ramp "
                     "period before the window opens) [practitioner: Kellogg, ramped rep equivalents]"
                     + (f"; still ramping in the window and left out: {some(cap['ramping_in_window'], 8)}." if cap.get("ramping_in_window") else "."))
        at = cap["attrition"]
        if at["rate"]:
            L.append(f"- Attrition buffer: {at['rate']:.0%} of reps a year (your input, not a benchmark) = "
                     f"{at['expected_departures']:g} expected departures spread over the year. Capacity above is net of "
                     f"{money(at['capacity_lost'])} lost to their empty months and backfill ramp (gross {money(cap['gross_capacity'])}). "
                     f"Backfills to hire: {at['backfills']}.")
        else:
            L.append("- Attrition: no attrition assumed. Supply your own trailing rep attrition rate to add backfills "
                     f"(the pack sets no default rate). For scale: each rep who leaves costs about {money(at['loss_per_departure'])} "
                     f"of capacity this year, with a {at['backfill_lead_months']:g}-month gap before the backfill starts and its ramp.")
        if target is not None:
            L.append(f"- Target {money(target)}: " + (f"**gap of {money(cap['gap'])}**." if cap["gap"] > 0 else f"covered with {money(-cap['gap'])} to spare."))
            sold = sum(v["bookings"] for v in (cap.get("trailing_12m") or {}).values())
            if sold > target:
                L.append(f"  - The target is below the {money(sold)} these reps booked in the last 12 months: confirm it is the "
                         "right target (period, scope, currency) before reading the gap.")
            short = cap.get("quota_shortfall")
            if cap.get("hires"):
                L.append(f"  - Hiring lead time: {cap['hire_lead_months']:g} months from opening a role to the start date "
                         "[practitioner: allow about three months to hire], so each line below is a role opened at that point.")
            for h in cap.get("hires", []):
                L.append(f"  - {'If quotas stay as they are, hires' if short else 'Hires'} opened at the {h['start']}: " + (
                    (f"{h['hires_needed']} ({h['hires_for_gap']} for the gap + {h['backfills']} backfills; " if h["backfills"]
                     else f"{h['hires_needed']} (") + f"each adds about {money(h['contribution_each'])} this year)."
                    if h["hires_needed"] is not None else "not assessed (a hire at this point adds nothing this year).")
                    + (f" Not a plan: more than {cfg['max_hire_multiple']}x the current team." if h.get("exceeds_team_multiple") else ""))
            grow = next((h for h in cap.get("hires", []) if h.get("shows_gap_only")), None)
            if grow:
                L.append(f"  - {grow['hires_needed']} hires would take the team from {cap['reps_active']} to {grow['team_after']}. "
                         f"Past {cfg['hire_team_multiple']:g}x today's team [pack default], a hire count shows how big the gap "
                         "is, not a plan: check the target, the quotas and the ramp first, then make the gap that is left a "
                         "hiring plan or lower the target.")
            big = [h for h in cap.get("hires", []) if h.get("exceeds_team_multiple")]
            if big:
                L.append(f"  - {len(big)} of these option(s) need more than {cfg['max_hire_multiple']}x the current team of "
                         f"{cap['reps_active']} active reps ({cap['max_plausible_hires']} hires) [pack default]: no team "
                         "absorbs that in a year, so they are shown for the arithmetic, not as options."
                         + (" Fix quotas first." if short else ""))
            if cap.get("hires"):
                L.append("  - Hires after Q2 add little this year: plan them for next year's number [practitioner].")
            if "quota_to_target" in cap:
                L.append(f"- Quota assigned vs target: {cap['quota_to_target']}x (sum of active reps' quotas ÷ target; "
                         f"under {frac(cfg['quota_cover_min'])}x it leads this section [pack default]).")
        else:
            L.append("- Gap not assessed: no bookings target was given for this run.")
        if "quota_to_ote" in cap:
            qlo, qhi = cfg["quota_ote_range"]
            slo, shi = cfg["quota_ote_range_smb"]
            out = cap.get("quota_to_ote_outside") or []
            L.append(f"- Median quota-to-OTE: {cap['quota_to_ote']}x. Bands by segment: {slo:g}-{shi:g}x for SMB and startup "
                     f"reps, {qlo:g}-{qhi:g}x otherwise [practitioner: Lemkin, about 3x SMB and 4-5x mid-market and enterprise; "
                     "Bridge Group's 2026 median is 4.6x]. Outside their band: "
                     + (", ".join(f"{o['rep']} {o['ratio']}x" + (f" ({o['segment']})" if o["segment"] else "") for o in out[:10]) or "none") + ".")
        usd = "$875K" if CURRENCY["code"] in (None, "USD") and not CURRENCY["mixed"] else "USD 875K, a US figure, not converted"
        L.append(f"- Median quota {money(cap['median_quota'])}. Reference only (Bridge Group 2026): 48% of reps reach quota; "
                 f"median SaaS quota {usd}; average ramp 6.2 months.")
    else:
        L.append(f"Not assessed: {cap['status'].replace('not assessed: ', '')}.")
    if cap.get("trailing_12m"):
        L.append("- Trailing 12-month bookings and attainment per rep (also in `balance_scorecard.csv`): "
                 + ", ".join(f"{k} {money(v['bookings'])}" + (f" ({v['attainment']:.0%})" if v["attainment"] is not None else "")
                             for k, v in cap["trailing_12m"].items()) + ".")

    if idle["status"] == "assessed":
        L.append(f"- Idle owned accounts: {idle['idle']} of {idle['owned']} owned accounts "
                 + (f"({idle['rate']:.0%}) " if idle["rate"] is not None else "")
                 + f"have no open pipeline and no activity in {idle['idle_days']} days ({'the number of days you set' if idle['idle_days_source'] == 'config' else idle['idle_days_source'] + ' [operator]'}); "
                 f"{idle['idle_without_activity_date']} of them have no activity date at all. Per rep in `territories_summary.json`.")
    if premature:
        L.append(f"- Team size: {n_quota_reps} quota-carrying reps. With {cfg['round_robin_max_reps']} or fewer [pack default], "
                 "round robin or an open pool is often enough; fixed territories can wait until ownership matters [operator].")

    L += ["", "## Rules of engagement (draft, from your data)", "",
          f"- Multinationals: {multinational} companies have accounts in more than one country. Proposed: the parent's rep owns the "
          "whole company; local reps support with split credit.",
          f"- Leaving reps: {', '.join(leavers) if leavers else 'none in the roster'}"
          + (f" with {sum(leaver_books[r]['companies'] for r in leavers)} companies. Choose: split now, hold for the backfill, "
             "or move strategic accounts now." if leavers else "."),
          f"- Unowned: {len(unowned)} companies have no owner today. Rule: no active account unowned for more than a week.",
          f"- Split companies: {len(split_fams)}. Rule: subsidiaries go to the parent's rep.",
          "- Split credit, to agree before the year starts: 80/20 (the owner 80%, the supporting rep 20%), 50/50 for "
          "genuinely shared deals, or a set share each for the rep who sourced the deal and the rep who closed it.",
          "- Escalation: reps talk first; then the manager or RevOps; then the sales leader, whose decision is final, "
          "within a set number of business days."]

    L += ["", "## Recommendation candidates", "", "Proposed actions, each with why, how to measure it and an owner. "
          "Items marked **(decision for you)** need your call before anything changes.", ""]
    for r in recs:
        dec = " **(decision for you)**" if r.get("decision") else ""
        L.append(f"- **{r['when']}:** {r['what']}{dec}. Why: {r['why']}. Measure: {r['measure']}. Owner: {r['owner']}. Effort: {r['effort']}.")
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(plain_dates("\n".join(L)) + "\n")
    print(json.dumps({"out": os.path.abspath(a.out), "companies": len(units), "reps_active": len(active),
                      "primary": summary["segments"]["primary"], "secondary": summary["segments"]["secondary"],
                      "moves": summary["moves"], "capacity_status": cap.get("status")}, indent=1))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
