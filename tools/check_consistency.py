#!/usr/bin/env python3
"""Cross-skill consistency check: do the skills report the same metric the same way on the same company?

Runs the skills' documented commands on a dataset (one of the six eval companies in evals/<company>/, or the
repo's sample data), pulls every shared metric out of their outputs, and compares them:

  OK       same definition, values agree within the shown precision
  WARNING  "differs by definition": different definitions and each value's user-facing text states its own
  ERROR    same definition with different values (both values and files are printed), or different
           definitions under text that does not say which one (the same label used for two quantities)
  N/A      "not assessed": the two skills never saw the same input, so their values are not compared

It also scans user-facing text (report.md, dashboard.json titles and section claims, pack.md, pack claims) for
phrases tied to one quantity, and fails when the number in the phrase is a different quantity.

    python3 tools/check_consistency.py --dataset tallowfin --work /tmp/cc
    python3 tools/check_consistency.py --dataset all --work /tmp/cc --report /tmp/cc/consistency.md
    python3 tools/check_consistency.py --dataset sample --work /tmp/cc --skip-run   # re-check saved outputs

Outputs go under --work (never into the repo). Exit 1 when any ERROR is found. Standard library only.
evals/wiki is never read.
"""
import argparse
import csv
import glob
import json
import math
import os
import re
import shlex
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EVAL_COMPANIES = ("quillmesh", "tallowfin", "corvaneth", "brackenfold", "pebbleward", "sorrelhaze")
SKIP_DIRS = ("wiki",)          # evals/wiki is a held-out set: never read by this tool
WIKI = "skills/revops-complete-audit/references/wiki/metrics"

# --------------------------------------------------------------------------------------------------------------
# 1. Inventory: every shared metric, the skills that report it, each skill's definition and where it lands.
#    def_key names the quantity: two rows with the same def_key must agree on the same input.
#    AXIS / TOKEN_RE below say what user-facing text must mention to tell two definitions apart.
# --------------------------------------------------------------------------------------------------------------
INVENTORY = [
    # family, skill, def_key, label shown, definition, output
    ("win rate", "pipeline-forecast", "wr.count.broad.4fq", "Win rate",
     "won / (won + lost + no-decision) by count, deals closed in the 4 full quarters before the as-of quarter; "
     "narrow (won / won + lost) when no-decisions can't be told apart", "pipeline_summary.json win_rate.used_count"),
    ("win rate", "win-loss", "wr.count.broad.4fq", "Win rate",
     "the pipeline forecast's rate rule for rule (statuses, exclusions, no-decisions, window)",
     "win_loss_summary.json win_rate.used_count"),
    ("win rate", "deal-journeys", "wr.reached1.4fq", "Win rate",
     "won among deals that reached the first stage, deals closed in the same 4-quarter window",
     "conversion_by_type.csv overall row 1 win_rate"),
    ("win rate", "territories", "wr.value.t12m", "value win rate",
     "won amount / closed amount, deals closed in the last 12 months (drives needed coverage)",
     "territories_summary.json pipeline_coverage.value_win_rate"),
    ("win rate", "territories", "wr.count.t12m", "count win rate",
     "won / closed by count, deals closed in the last 12 months", "pipeline_coverage.count_win_rate"),
    ("win rate", "icp-scoring", "wr.tier.backtest", "win rate by tier",
     "wins / (wins + lost deals) per fit tier in the backtest (customers file + lost deals file)",
     "icp_model.json backtest.tiers[].win_rate"),
    ("win rate", "marketing-performance", "wr.count.narrow.newbiz.channel", "win rate by channel",
     "won / (won + lost) by count, new business only, per channel, in the analysis period",
     "marketing_summary.json channels[].win_rate_pct"),
    ("win rate", "deal-desk", "wr.count.band", "win rate by discount band",
     "won / deals per discount band in the deal-desk deal lines", "deal_desk_summary.json discounts.win_rate_by_band"),
    ("win rate", "dashboards", "(from pipeline)", "Win rate", "KPI copied from the pipeline forecast",
     "data/kpis.csv metric=win_rate"),
    ("win rate", "claim-check", "(from pipeline)", "win rate", "claim sourced from pipeline_summary.json",
     "pack claims.json id=win_rate"),
    ("pipeline coverage", "pipeline-forecast", "cov.open.period", "coverage",
     "open pipeline closing in the period / target (won left out)", "coverage.<period>.total"),
    ("pipeline coverage", "pipeline-forecast", "cov.togo.period", "coverage of what is left to win",
     "open pipeline / (target - won)", "coverage.<period>.to_go"),
    ("pipeline coverage", "pipeline-forecast", "cov.required.week3", "target coverage",
     "1 / mean week-3 pipeline conversion of past quarters", "coverage.target_coverage"),
    ("pipeline coverage", "territories", "cov.required.valuewr.t12m", "Needed coverage",
     "1 / value win rate of deals closed in the last 12 months", "pipeline_coverage.required"),
    ("pipeline coverage", "quota-capacity", "cov.capacity", "capacity coverage",
     "bottom-up capacity / target (not pipeline)", "quota_capacity_summary.json plan.capacity_coverage"),
    ("pipeline coverage", "dashboards", "(from pipeline)", "Pipeline coverage / Needed at week 3",
     "KPI copied from the pipeline forecast", "data/kpis.csv metric=coverage"),
    ("pipeline coverage", "claim-check", "(from pipeline)", "coverage / coverage needed at own conversion",
     "claims sourced from pipeline_summary.json", "claims.json next_coverage, coverage_needed"),
    ("attainment", "territories", "att.median.ramped.t12m", "attainment",
     "median trailing-12-month attainment of reps ramped for the whole window", "capacity.attainment"),
    ("attainment", "quota-capacity", "att.median.ramped.plan", "median attainment",
     "median attainment of reps ramped for the whole plan window", "attainment.median"),
    ("NRR", "renewals", "nrr.cohort.t12m", "NRR (headline)",
     "trailing-12-month cohort NRR: accounts paying at the start, 12 months on", "renewals_summary.json retention.headline.nrr_pct"),
    ("GRR", "renewals", "grr.cohort.t12m", "GRR (headline)",
     "trailing-12-month cohort GRR, losses capped at each account's start", "renewals_summary.json retention.headline.grr_pct"),
    ("NRR", "renewals", "nrr.cohort.quarter", "NRR (quarter)",
     "(start + expansion - contraction - churn) / start, accounts held at the start, one quarter",
     "renewals_summary.json retention.latest_quarter.nrr_pct"),
    ("NRR", "claim-check", "nrr.cohort.t12m", "net revenue retention",
     "trailing-12-month cohort NRR from revenue_retention.csv (window column)", "claims.json id=nrr"),
    ("NRR", "dashboards", "nrr.cohort.t12m", "Net revenue retention",
     "trailing-12-month cohort figure from the retention file", "revenue overview KPI"),
    ("GRR", "renewals", "grr.cohort.quarter", "GRR (quarter)",
     "(start - contraction - churn) / start, accounts held at the start, one quarter",
     "retention.latest_quarter.grr_pct"),
    ("GRR", "claim-check", "grr.cohort.t12m", "gross revenue retention",
     "trailing-12-month cohort GRR from revenue_retention.csv", "claims.json id=grr"),
    ("GRR", "dashboards", "grr.cohort.t12m", "GRR", "trailing-12-month cohort GRR (ARR bridge note)",
     "revenue overview text 'GRR x%'"),
    ("ARR", "claim-check", "arr.end", "ARR", "ending ARR of the latest quarter in revenue_arr_bridge.csv",
     "claims.json id=arr_end"),
    ("ARR", "dashboards", "arr.end", "ARR", "last row of the ARR bridge (end)", "revenue overview KPI"),
    ("ARR", "renewals", "(cohort only)", "Starting / end", "ARR of accounts held at the period start, not total ARR",
     "retention.csv"),
    ("NRR", "billing-collections", "(none)", "-", "reports DSO, AR ageing and billings, no NRR or ARR", "-"),
    ("under-approved deals", "deal-desk", "appr.discount", "under-approved (discount)",
     "won deals whose discount needed a more senior recognised approver than the one recorded",
     "rule_counts.under_approved"),
    ("under-approved deals", "deal-desk", "appr.terms", "non-standard terms unapproved",
     "won deals with non-standard terms and no approval", "rule_counts.nonstandard_unapproved"),
    ("under-approved deals", "dashboards", "appr.discount+terms",
     "Discount and terms approved at the right level / lacked the approval their discount or terms needed",
     "under_approved + nonstandard_unapproved", "data/kpis.csv right_level; approval_violations.csv"),
    ("under-approved deals", "claim-check", "appr.discount", "won deals above their approval level",
     "rule_counts.under_approved", "claims.json id=under_approved"),
    ("sales cycle", "pipeline-forecast", "cycle.won.4fq", "Median won cycle",
     "median days created to close of won deals in the 4-quarter window", "median_won_cycle_days"),
    ("sales cycle", "pipeline-forecast", "cycle.km", "time to win (Kaplan-Meier)",
     "median days to win counting open deals as not yet won", "time_to_win.median"),
    ("sales cycle", "deal-journeys", "cycle.won.4fq", "Median days created to close (won)",
     "median days created to close, won deals closed in the same window", "deal_journeys.groups[outcome=won]"),
    ("sales cycle", "territories", "cycle.won.t12m", "median won cycle",
     "median days created to close of deals won in the last 12 months", "pipeline_coverage.median_won_cycle_days"),
    ("sales cycle", "data-audit", "cycle.won.all", "median won cycle",
     "median days created to close of every won deal in the file (no window)", "won_deal_age.median_days"),
    ("stage conversion", "pipeline-forecast", "stage.reached.4fq", "conversion to next stage",
     "reached next / reached, deals closed in the 4-quarter window", "stage_conversion.csv conversion_to_next"),
    ("stage conversion", "deal-journeys", "stage.reached.4fq", "conversion",
     "advanced / reached, same window and reach rule", "conversion_by_type.csv overall rows"),
    ("stage conversion", "deal-journeys", "stage.transition.share", "transition share",
     "deals moving from a stage to the next among every deal in it, open ones included", "transitions.csv share"),
    ("CAC/payback", "marketing-performance", "payback.newcust.lag1q", "CAC payback (new-customer ARR)",
     "S&M lagged one quarter / (new-customer ARR x gross margin) x 12", "cac_payback.trailing.payback_months"),
    ("CAC/payback", "dashboards", "payback.netnew.prior", "CAC payback (net new ARR)",
     "prior-period S&M / (net new ARR x gross margin) x 12", "board_metrics table"),
    ("CAC/payback", "claim-check", "payback.netnew.prior", "cac payback",
     "prior-period S&M / (net new ARR in the period x gross margin) x 12", "check_claims.py definitions"),
    ("DSO", "billing-collections", "dso.countback", "countback DSO",
     "count back months of billed sales until they cover AR at month end", "dso.latest.<cur>.dso_countback"),
    ("DSO", "billing-collections", "dso.simple", "simple DSO", "AR / billed in the month x days",
     "dso.latest.<cur>.dso_simple"),
    ("DSO", "dashboards", "(none)", "-", "no DSO widget; the revenue overview has no AR input", "-"),
]

WIKI_PAGE = {"win rate": "opportunity-win-rate.md", "pipeline coverage": "pipeline-coverage.md",
             "attainment": "quota-attainment.md", "NRR": "net-revenue-retention.md", "ARR": "arr-bridge.md",
             "GRR": "gross-revenue-retention.md",
             "under-approved deals": "non-standard-deal-share.md", "sales cycle": "sales-cycle-length.md",
             "stage conversion": "opportunity-stage-conversion.md", "CAC/payback": "cac-payback-period.md",
             "DSO": "days-sales-outstanding.md"}

# What the text next to a value must say to tell its definition apart. A definition key is a family prefix plus
# tokens; each token sits on an axis (basis, window, ...). When two definitions differ on an axis, each value's
# user-facing text must state its own token on that axis, or a reader can't tell the two quantities apart.
AXIS = {"count": "basis", "value": "basis", "broad": "no-decision", "narrow": "no-decision",
        "4fq": "window", "t12m": "window", "all": "window", "quarter": "window", "plan": "window",
        "open": "kind", "togo": "kind", "required": "kind", "capacity": "kind",
        "week3": "source", "valuewr": "source", "won": "event", "km": "event",
        "discount": "scope", "discount+terms": "scope", "newcust": "revenue term", "netnew": "revenue term",
        "countback": "method", "simple": "method"}
TOKEN_RE = {"count": r"count|deals|by number|n=\d", "value": r"value|amount",
            "broad": r"broad|no.decision|won \+ lost \+", "narrow": r"narrow|won \+ lost\)",
            "4fq": r"\bQ\d|quarters?\b|window", "t12m": r"12 months|12-month|last year|trailing",
            "all": r"\ball\b|every won|whole history|in the file|any time|all.time",
            "quarter": r"quarter|Q\d", "plan": r"plan|whole period|window",
            "open": r"\bopen\b|coverage$|^coverage", "togo": r"left to win|to.go|still to",
            "required": r"need|required|target coverage", "capacity": r"capacity",
            "week3": r"week.?3|own conversion", "valuewr": r"win rate",
            "won": r"won", "km": r"Kaplan|counting open|open ones|not yet won",
            "discount": r"discount", "discount+terms": r"terms",
            "newcust": r"new.customer", "netnew": r"net new", "countback": r"countback", "simple": r"simple"}


def tokens(def_key):
    return {t for t in def_key.split(".")[1:] if t in AXIS}


def unclear_sides(a, b):
    """The sides of a pair whose shown text does not state its own token on an axis where the two differ."""
    ta, tb = tokens(a.def_key), tokens(b.def_key)
    out = []
    for me, mine, theirs in ((a, ta, tb), (b, tb, ta)):
        if me.context is None:
            continue          # never shown to a reader
        for t in mine:
            other = {u for u in theirs if AXIS[u] == AXIS[t]}
            if other and t not in other and not re.search(TOKEN_RE[t], me.context or "", re.I | re.M):
                wrong = next((u for u in other if re.search(TOKEN_RE[u], me.context or "", re.I | re.M)), "")
                out.append((me, t, wrong))
                break
    return out


# Phrases in user-facing text that name exactly one quantity. A number shown with the phrase must be that quantity.
PHRASES = [
    (r"(\d+) won deals were signed below the approver their discount needed", "appr.discount"),
    (r"(\d+) of \d+ won deals carried a discount above their approval level", "appr.discount"),
    (r"(\d+) won deals lacked the approval their discount or terms needed", "appr.discount+terms"),
    (r"(\d+) won deals were signed below the approver their discount or terms needed", "appr.discount+terms"),
    (r"retro sign-off on the (\d+) deals missing an approval", "appr.discount+terms"),
    (r"(\d+) won deals were approved below policy", "appr.discount"),
    (r"won deals alone say (\d+(?:\.\d+)?)", "cycle.won.4fq"),
    (r"Median won cycle: (\d+(?:\.\d+)?) days", "cycle.won.4fq"),
    (r"(\d+(?:\.\d+)?)x the median won cycle", None),           # a multiple, not a cycle: ignored
    (r"the median won cycle \((\d+(?:\.\d+)?) days\) is longer", "cycle.won.t12m"),
    (r"net revenue retention over the trailing 12 months is (\d+(?:\.\d+)?)%", "nrr.cohort.t12m"),
]


# --------------------------------------------------------------------------------------------------------------
# Observations
# --------------------------------------------------------------------------------------------------------------
class Obs:
    __slots__ = ("family", "skill", "def_key", "label", "value", "dp", "unit", "scope", "group", "file", "path",
                 "context")

    def __init__(self, family, skill, def_key, label, value, unit, scope="overall", group="company", file="",
                 path="", dp=None, context=""):
        self.family, self.skill, self.def_key, self.label = family, skill, def_key, label
        self.value = float(value)
        self.dp = decimals(value) if dp is None else dp
        self.unit, self.scope, self.group, self.file, self.path = unit, scope, group, file, path
        self.context = label if context == "" else context     # None: the value is never shown to a reader

    def where(self):
        return f"{self.file}:{self.path}" if self.path else self.file

    def shown(self):
        v = self.value
        return f"{v:g}{'%' if self.unit == 'pct' else 'x' if self.unit == 'x' else ''}"


def decimals(v):
    """Decimal places a value is shown or stored with (0.27 -> 2, '28%' -> 0, 99.5 -> 1)."""
    if isinstance(v, str):
        m = re.search(r"\.(\d+)", v)
        return len(m.group(1)) if m else 0
    if isinstance(v, int) or (isinstance(v, float) and v.is_integer()):
        return 0
    s = repr(float(v))
    if "e" in s:
        return 12
    return min(len(s.split(".")[1]), 12)


def as_pct(v):
    """Fraction (0.2817) to percent (28.17), keeping the shown precision."""
    if v is None:
        return None
    d = decimals(v)
    return round(float(v) * 100, max(d - 2, 0)), max(d - 2, 0)


def agree(a, b):
    """Equal within half a unit of the coarser shown precision (and a hair for float noise)."""
    tol = 0.5 * 10 ** (-min(a.dp, b.dp)) + 1e-9
    return abs(a.value - b.value) <= tol


def parse_shown(text):
    """'$1.22M' / '28%' / '2.11x' / '355' -> (number, decimals, unit)."""
    t = str(text).strip().replace(",", "")
    m = re.match(r"^-?\$?(-?\d+(?:\.\d+)?)\s*([kKmMbB%x]?)", t.lstrip("-"))
    if not m:
        return None
    num, suf = m.group(1), m.group(2)
    mult = {"k": 1e3, "m": 1e6, "b": 1e9}.get(suf.lower(), 1)
    v = float(num) * mult * (-1 if t.startswith("-") else 1)
    unit = "pct" if suf == "%" else "x" if suf == "x" else "money" if "$" in t else "count"
    dp = decimals(num) - (3 if suf.lower() == "k" else 6 if suf.lower() == "m" else 9 if suf.lower() == "b" else 0)
    return v, dp, unit


def jget(d, path):
    cur = d
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def section_of(path, needle):
    """The markdown section (heading to heading) or CSV row holding `needle`: the text a reader sees with it."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return ""
    i = text.find(needle)
    if i < 0:
        return ""
    if path.endswith(".csv"):
        s, e = text.rfind("\n", 0, i) + 1, text.find("\n", i)
        return text[s:e if e >= 0 else None]
    s = text.rfind("\n#", 0, i)
    e = text.find("\n#", i)
    return text[s + 1 if s >= 0 else 0:e if e >= 0 else None]


def line_of(path, needle):
    """The line holding `needle` (empty when absent)."""
    try:
        with open(path, encoding="utf-8") as fh:
            return next((ln for ln in fh if needle in ln), "")
    except OSError:
        return ""


def window_note(path):
    """The report's own statement of the window its rates use, if it makes one."""
    try:
        with open(path, encoding="utf-8") as fh:
            return " ".join(ln.strip() for ln in fh if re.search(r"\d-quarter window|window \(", ln))
    except OSError:
        return ""


# --------------------------------------------------------------------------------------------------------------
# 2. Extractors: one per skill output folder. Each returns a list of Obs.
# --------------------------------------------------------------------------------------------------------------
def x_pipeline(folder, group):
    f = os.path.join(folder, "pipeline_summary.json")
    s = load_json(f)
    if not s:
        return []
    rep = os.path.join(folder, "report.md")
    out, wr = [], s.get("win_rate") or {}
    used = wr.get("used")
    if wr.get("used_count") is not None:
        v, dp = as_pct(wr["used_count"])
        out.append(Obs("win rate", "pipeline-forecast", f"wr.count.{used}.4fq", "Win rate", v, "pct", group=group,
                       file=f, path="win_rate.used_count", dp=dp,
                       context=section_of(rep, "## Win rate") + "\n" + window_note(rep)))
    cyc = s.get("median_won_cycle_days")
    if cyc is not None:
        out.append(Obs("sales cycle", "pipeline-forecast", "cycle.won.4fq", "Median won cycle", cyc, "days",
                       group=group, file=f, path="median_won_cycle_days",
                       context=line_of(rep, "Median won cycle") + "\n" + window_note(rep)))
    ttw = jget(s, "time_to_win.median")
    if ttw is not None:
        out.append(Obs("sales cycle", "pipeline-forecast", "cycle.km", "time to win (Kaplan-Meier)", ttw, "days",
                       group=group, file=f, path="time_to_win.median", context="Kaplan-Meier, counting open deals"))
    cov = s.get("coverage") or {}
    for per in ("current", "next"):
        c = cov.get(per) or {}
        if c.get("total") is not None and c.get("period"):
            out.append(Obs("pipeline coverage", "pipeline-forecast", "cov.open.period", "coverage", c["total"], "x",
                           scope=c["period"], group=group, file=f, path=f"coverage.{per}.total"))
        if c.get("to_go") is not None and c.get("period") and c.get("won"):
            out.append(Obs("pipeline coverage", "pipeline-forecast", "cov.togo.period",
                           "coverage of what is left to win", c["to_go"], "x", scope=c["period"], group=group,
                           file=f, path=f"coverage.{per}.to_go"))
    if cov.get("target_coverage") is not None:
        out.append(Obs("pipeline coverage", "pipeline-forecast", "cov.required.week3", "target coverage",
                       cov["target_coverage"], "x", group=group, file=f, path="coverage.target_coverage",
                       context=f"target coverage from {cov.get('conversion_basis', '')}"))
    sc = os.path.join(folder, "stage_conversion.csv")
    for r in read_csv(sc):
        if r.get("conversion_to_next") not in (None, ""):
            out.append(Obs("stage conversion", "pipeline-forecast", "stage.reached.4fq", "conversion to next stage",
                           r["conversion_to_next"], "share", scope=f"stage={r['stage']}", group=group, file=sc,
                           path=f"{r['stage']}.conversion_to_next", dp=decimals(float(r["conversion_to_next"]))))
    return out


def x_win_loss(folder, group):
    f = os.path.join(folder, "win_loss_summary.json")
    s = load_json(f)
    if not s or not s.get("win_rate"):
        return []
    wr = s["win_rate"]
    v, dp = as_pct(wr["used_count"])
    return [Obs("win rate", "win-loss", f"wr.count.{wr.get('used')}.4fq", "Win rate", v, "pct", group=group, file=f,
                path="win_rate.used_count", dp=dp,
                context=(wr.get("definition") or "") + " " + json.dumps(s.get("window") or {}))]


def x_deal_journeys(folder, group):
    f = os.path.join(folder, "deal_journeys_summary.json")
    s = load_json(f)
    if not s:
        return []
    out, scope_txt = [], (s.get("closed_window") or {}).get("text", "")
    for g in (jget(s, "deal_journeys.groups") or []):
        if g.get("outcome") == "won" and g.get("median_days") is not None and g.get("type") in ("(no type)", "all"):
            out.append(Obs("sales cycle", "deal-journeys", "cycle.won.4fq", "Median days created to close (won)",
                           g["median_days"], "days", group=group, file=f, path="deal_journeys.groups[outcome=won]",
                           context="won deals, median days created to close; " + scope_txt))
    cb = os.path.join(folder, "conversion_by_type.csv")
    rows = [r for r in read_csv(cb) if r.get("group_by") == "overall"]
    for r in rows:
        if r.get("conversion") not in (None, ""):
            out.append(Obs("stage conversion", "deal-journeys", "stage.reached.4fq", "conversion", r["conversion"],
                           "share", scope=f"stage={r['stage']}", group=group, file=cb,
                           path=f"{r['stage']}.conversion", dp=decimals(float(r["conversion"]))))
    first = min(rows, key=lambda r: int(r.get("order") or 99), default=None)
    if first and first.get("win_rate") not in (None, ""):
        v, dp = as_pct(float(first["win_rate"]))
        out.append(Obs("win rate", "deal-journeys", "wr.reached1.4fq", "Win rate", v, "pct", group=group, file=cb,
                       path=f"overall/{first['stage']}.win_rate", dp=decimals(float(first["win_rate"])) - 2,
                       context="won among deals that reached the first stage " + scope_txt))
    return out


def x_territories(folder, group):
    f = os.path.join(folder, "territories_summary.json")
    s = load_json(f)
    if not s:
        return []
    rep = os.path.join(folder, "report.md")
    out, pc = [], s.get("pipeline_coverage") or {}
    for key, dk, lab in (("value_win_rate", "wr.value.t12m", "value win rate"),
                         ("count_win_rate", "wr.count.t12m", "count win rate")):
        if pc.get(key) is not None:
            v, dp = as_pct(pc[key])
            out.append(Obs("win rate", "territories", dk, lab, v, "pct", group=group, file=f,
                           path=f"pipeline_coverage.{key}", dp=dp,
                           context=f"{lab}; {pc.get('basis', '')}; deals closed in the last 12 months"))
    if pc.get("required") is not None:
        out.append(Obs("pipeline coverage", "territories", "cov.required.valuewr.t12m", "Needed coverage",
                       pc["required"], "x", group=group, file=f, path="pipeline_coverage.required",
                       context=line_of(rep, "Needed:") or line_of(rep, "Pipeline coverage:")))
    if pc.get("median_won_cycle_days") is not None:
        ctx = section_of(rep, "median won cycle") or None    # only shown when it blocks the coverage check
        out.append(Obs("sales cycle", "territories", "cycle.won.t12m", "median won cycle",
                       pc["median_won_cycle_days"], "days", group=group, file=f,
                       path="pipeline_coverage.median_won_cycle_days", context=ctx))
    cap = s.get("capacity") or {}
    if cap.get("attainment") is not None:
        v, dp = as_pct(cap["attainment"])
        out.append(Obs("attainment", "territories", "att.median.ramped.t12m", "attainment", v, "pct", group=group,
                       file=f, path="capacity.attainment", dp=dp, context=cap.get("attainment_source", "")))
    return out


def x_data_audit(folder, group):
    f = os.path.join(folder, "audit_summary.json")
    s = load_json(f)
    if not s:
        return []
    wa = s.get("won_deal_age") or {}
    if wa.get("median_days") is None:
        return []
    issues = os.path.join(folder, "issues.csv")
    ctx = section_of(issues, "median won cycle (") or wa.get("basis", "")
    return [Obs("sales cycle", "data-audit", "cycle.won.all", "median won cycle", wa["median_days"], "days",
                group=group, file=f, path="won_deal_age.median_days", context=ctx + " | " + wa.get("basis", ""))]


def x_deal_desk(folder, group):
    f = os.path.join(folder, "deal_desk_summary.json")
    s = load_json(f)
    if not s:
        return []
    rc, out = s.get("rule_counts") or {}, []
    if rc.get("under_approved") is not None:
        out.append(Obs("under-approved deals", "deal-desk", "appr.discount", "under-approved (discount)",
                       rc["under_approved"], "count", group=group, file=f, path="rule_counts.under_approved",
                       context="won deals approved below the level their discount needed"))
        out.append(Obs("under-approved deals", "deal-desk", "appr.discount+terms",
                       "under-approved (discount) + non-standard terms unapproved",
                       rc["under_approved"] + (rc.get("nonstandard_unapproved") or 0), "count", group=group, file=f,
                       path="rule_counts.under_approved+nonstandard_unapproved",
                       context="discount or non-standard terms approved below policy"))
    return out


def x_renewals(folder, group):
    f = os.path.join(folder, "renewals_summary.json")
    s = load_json(f)
    out = []
    h = jget(s or {}, "retention.headline") or {}
    for fam, key in (("NRR", "nrr_pct"), ("GRR", "grr_pct")):
        if h.get(key) is not None:
            out.append(Obs(fam, "renewals", f"{fam.lower()}.cohort.t12m", fam, h[key], "pct",
                           group=group, file=f, path=f"retention.headline.{key}",
                           context=f"{fam} 12 months to {h.get('period')}"))
    for grain in ("latest_quarter",):
        r = jget(s or {}, f"retention.{grain}") or {}
        if r.get("nrr_pct") is not None:
            out.append(Obs("NRR", "renewals", "nrr.cohort.quarter", "NRR", r["nrr_pct"], "pct",
                           group=group, file=f, path=f"retention.{grain}.nrr_pct",
                           context=f"NRR {r.get('period')} quarter"))
        if r.get("grr_pct") is not None:
            out.append(Obs("GRR", "renewals", "grr.cohort.quarter", "GRR", r["grr_pct"], "pct",
                           group=group, file=f, path=f"retention.{grain}.grr_pct",
                           context=f"GRR {r.get('period')} quarter"))
    return out


def x_quota(folder, group):
    f = os.path.join(folder, "quota_capacity_summary.json")
    s = load_json(f)
    out = []
    if s and jget(s, "attainment.median") is not None:
        v, dp = as_pct(jget(s, "attainment.median"))
        out.append(Obs("attainment", "quota-capacity", "att.median.ramped.plan", "median attainment", v, "pct",
                       group=group, file=f, path="attainment.median", dp=dp,
                       context="Attainment (ramped reps, whole period) " + json.dumps(s.get("window"))))
    if s and jget(s, "plan.capacity_coverage") is not None:
        out.append(Obs("pipeline coverage", "quota-capacity", "cov.capacity", "capacity coverage",
                       jget(s, "plan.capacity_coverage"), "x", group=group, file=f, path="plan.capacity_coverage"))
    return out


def x_billing(folder, group):
    f = os.path.join(folder, "billing_summary.json")
    s = load_json(f)
    out = []
    for cur, d in (jget(s or {}, "dso.latest") or {}).items():
        if d.get("dso_countback") is not None and d.get("sample") == "ok":
            out.append(Obs("DSO", "billing-collections", "dso.countback", "countback DSO", d["dso_countback"], "days",
                           scope=cur, group=group, file=f, path=f"dso.latest.{cur}.dso_countback"))
    return out


def x_marketing(folder, group):
    f = os.path.join(folder, "marketing_summary.json")
    s = load_json(f)
    t = jget(s or {}, "cac_payback.trailing") or {}
    if t.get("payback_months") is None:
        return []
    return [Obs("CAC/payback", "marketing-performance", "payback.newcust.lag1q", "CAC payback (new-customer ARR)",
                t["payback_months"], "months", group=group, file=f, path="cac_payback.trailing.payback_months",
                context="CAC payback (new-customer ARR, months) = S&M lagged one quarter / (new-customer ARR x gross "
                        "margin) x 12")]


def x_dashboard(folder, group, kind):
    """KPIs and tables of a --from-skill dashboard, mapped to the producing skill's definition."""
    kp = os.path.join(folder, "data", "kpis.csv")
    rows = {r.get("metric"): r for r in read_csv(kp)}
    dj = load_json(os.path.join(folder, "dashboard.json")) or {}
    titles = {}
    for w in dj.get("widgets") or []:
        m = (w.get("where") or {}).get("metric")
        if w.get("type") == "kpi" and m:
            titles[m] = w
    out = []

    def kpi(metric):
        r = rows.get(metric)
        return (r, titles.get(metric) or {}) if r and r.get("value") not in (None, "") else (None, None)

    if kind == "pipeline":
        r, w = kpi("win_rate")
        if r:
            out.append(Obs("win rate", "dashboards", "@pipeline:win_rate.used_count", w.get("title", "Win rate"),
                           float(r["value"]), "pct", group=group, file=kp, path="metric=win_rate",
                           dp=decimals(r["value"]), context=f"{w.get('title')} {w.get('period', '')}"))
        r, w = kpi("coverage")
        if r:
            per = w.get("period") or ""
            out.append(Obs("pipeline coverage", "dashboards", "cov.open.period", w.get("title", "coverage"),
                           float(r["value"]), "x", scope=per, group=group, file=kp, path="metric=coverage",
                           dp=decimals(r["value"])))
            if r.get("target"):
                out.append(Obs("pipeline coverage", "dashboards", "cov.required.week3",
                               w.get("target_label", "Needed"), float(r["target"]), "x", group=group, file=kp,
                               path="metric=coverage target", dp=decimals(r["target"]),
                               context=f"{w.get('target_label')} {r.get('target_source', '')}"))
    if kind == "deal_journeys":
        r, w = kpi("win_rate")
        if r:
            out.append(Obs("win rate", "dashboards", "wr.reached1.4fq", w.get("title", "Win rate"), float(r["value"]),
                           "pct", group=group, file=kp, path="metric=win_rate", dp=decimals(r["value"]),
                           context=f"{w.get('title')} {w.get('period', '')}"))
    if kind == "deal_desk":
        won = None
        r, w = kpi("right_level")
        m = re.search(r"(\d+) won deals", (w or {}).get("period") or "")
        if r and m:
            won = int(m.group(1))
            n = round(won * (1 - float(r["value"]) / 100))
            out.append(Obs("under-approved deals", "dashboards", "appr.discount+terms",
                           (w or {}).get("title", ""), n, "count", group=group, file=kp,
                           path=f"metric=right_level ({r['value']}% of {won} won deals at the right level)",
                           context=(w or {}).get("title", "")))
        av = os.path.join(folder, "data", "approval_violations.csv")
        if os.path.exists(av):
            tw = next((w for w in dj.get("widgets") or [] if w.get("id") == "approvals-below"), {})
            out.append(Obs("under-approved deals", "dashboards", "appr.discount+terms",
                           tw.get("title", "approval violations table"), len(read_csv(av)), "count", group=group,
                           file=av, path="rows", context=tw.get("title", "")))
    return out


def x_revenue_dashboard(folder, group):
    """The revenue overview (spec mode writes only dashboard.html): KPI tiles and the board metrics table."""
    f = os.path.join(folder, "dashboard.html")
    try:
        with open(f, encoding="utf-8") as fh:
            html = fh.read()
    except OSError:
        return []
    out = []
    for title, fam, dk, unit in (("Net revenue retention", "NRR", "nrr.cohort.t12m", "pct"),
                                 ("ARR", "ARR", "arr.end", "money")):
        m = re.search(r'<h2 id="(w\d+)-t">' + re.escape(title) + r'</h2>.*?<p class="kpi-value">([^<]+)</p>', html, re.S)
        if not m:
            continue
        p = parse_shown(m.group(2))
        opts = re.search(r'"id":"' + m.group(1) + r'".*?"window":"([^"]*)"', html)
        if p:
            out.append(Obs(fam, "dashboards", dk, title, p[0], unit, group=group, file=f, path=f"kpi '{title}'",
                           dp=p[1], context=f"{title} {opts.group(1) if opts else ''}"))
    m = re.search(r"NRR [\d.]+%, GRR ([\d.]+)% \(([^)]*)\)", html)
    if m:
        out.append(Obs("GRR", "dashboards", "grr.cohort.t12m", "GRR", float(m.group(1)), "pct", group=group, file=f,
                       path="ARR bridge note 'GRR'", dp=decimals(m.group(1)), context=m.group(0)))
    m = re.search(r'<th scope="row">(CAC payback(?: \([^)<]*\))?)</th><td>([\d.]+) months</td><td class="wide">([^<]+)',
                  html)
    if m:
        out.append(Obs("CAC/payback", "dashboards", "payback.netnew.prior", m.group(1), float(m.group(2)), "months",
                       group=group, file=f, path=f"board metrics '{m.group(1)}'", dp=decimals(m.group(2)),
                       context=m.group(1) + " " + m.group(3)))
    return out


# pack claims sourced from revenue CSVs (no producing skill run): the metric names the pack uses for them
PACK_CSV_METRICS = {"net revenue retention": ("NRR", "nrr.cohort.t12m", "pct"),
                    "gross revenue retention": ("GRR", "grr.cohort.t12m", "pct"), "ARR": ("ARR", "arr.end", "money")}


def x_pack(folder, group_of, producers):
    """Pack claims: each inherits the definition of the producer value its source path points at."""
    f = os.path.join(folder, "claims.json")
    d = load_json(f) or {}
    out, seen = [], set()
    for c in d.get("claims") or []:
        src = c.get("source") or {}
        key = (src.get("json") or "", src.get("path") or "")
        if not key[0] and c.get("metric") in PACK_CSV_METRICS and src.get("file") and c.get("metric") not in seen:
            seen.add(c.get("metric"))
            fam, dk, unit = PACK_CSV_METRICS[c["metric"]]
            p = parse_shown(c.get("value"))
            if p:
                grp = "revenue" if os.path.basename(src["file"]).startswith("revenue_") else group_of
                out.append(Obs(fam, "claim-check", dk, c["metric"], p[0], unit, group=grp, file=f,
                               path=f"id={c.get('id')} ({src['file']})", dp=p[1],
                               context=c.get("metric", "") + " " + c.get("text", "")))
            continue
        if not key[0] or key in seen:
            continue
        seen.add(key)
        base = "/".join(key[0].split("/")[-2:])
        prod = producers.get((base, key[1]))
        if not prod:
            continue
        p = parse_shown(c.get("value"))
        if not p:
            continue
        v, dp, _ = p
        out.append(Obs(prod.family, "claim-check", prod.def_key, c.get("metric", ""), v, prod.unit, scope=prod.scope,
                       group=prod.group, file=f, path=f"id={c.get('id')}", dp=dp,
                       context=c.get("metric", "") + " " + c.get("text", "")))
    return out


# --------------------------------------------------------------------------------------------------------------
# 3. Runs: the documented commands for a dataset, outputs under work/
# --------------------------------------------------------------------------------------------------------------
PY = sys.executable
# Short ids (also the examples/ and sample-data/ folder names) and the skill folders they live in.
FOLDER = {"deal-journeys": "stage-conversion", "pipeline-forecast": "pipeline-health-forecast",
          "data-audit": "crm-data-audit", "call-notes": "call-notes-to-crm", "doc-extract": "contract-extract",
          "claim-check": "board-deck-check"}
SHORT = {v: k for k, v in FOLDER.items()}


class _Skills(str):
    def format(self, short, script):  # noqa: A003
        return "skills/revops-%s/scripts/%s" % (FOLDER.get(short, short), script)


S = _Skills("skills/revops-{}/scripts/{}")


def eval_plan(company, work):
    """Commands from evals/<company>/answer_key.json, plus the same-company runs of the later skills."""
    with open(os.path.join(ROOT, "evals", company, "answer_key.json"), encoding="utf-8") as fh:
        cmds = json.load(fh)["commands"]
    w = os.path.join(work, company)
    plan = []
    for name, cmd in cmds.items():
        if name.startswith("fallback:") or name in ("revops-cpq", "revops-contract-extract", "revops-dashboards"):
            continue
        argv = shlex.split(cmd.replace(f"out/evals/{company}", w))
        out = argv[argv.index("--out") + 1]
        short = name.replace("revops-", "")
        plan.append((SHORT.get(short, short), argv, out, "company"))
    e = f"evals/{company}/pipeline"
    asof = "2026-11-30"
    plan.append(("win-loss", [PY, S.format("win-loss", "win_loss.py"), "--opportunities", f"{e}/opportunities.csv",
                              "--stage-history", f"{e}/stage_history.csv", "--as-of", asof, "--out",
                              f"{w}/win-loss"], f"{w}/win-loss", "company"))
    plan.append(("deal-journeys", [PY, S.format("deal-journeys", "deal_journeys.py"), "--opportunities",
                                   f"{e}/opportunities.csv", "--stage-history", f"{e}/stage_history.csv",
                                   "--as-of", asof, "--out", f"{w}/deal-journeys"], f"{w}/deal-journeys", "company"))
    for src in ("pipeline", "deal-desk", "territories", "deal-journeys"):
        plan.append((f"dashboards:{src}", [PY, S.format("dashboards", "build_dashboard.py"), "--from-skill",
                                           f"{w}/{src}", "--out", f"{w}/dash-{src}"], f"{w}/dash-{src}", "company"))
    plan.append(("claim-check", [PY, S.format("claim-check", "build_pack.py"), "--kind", "qbr", "--pipeline",
                                 f"{w}/pipeline", "--deal-desk", f"{w}/deal-desk", "--data-audit", f"{w}/data-audit",
                                 "--icp", f"{w}/icp", "--territories", f"{w}/territories", "--root", w,
                                 "--out", f"{w}/pack"], f"{w}/pack", "company"))
    return plan


def sample_plan(work):
    """README and SKILL.md example commands. Each sample generator is its own company: the group says which."""
    w = os.path.join(work, "sample")
    sd = "sample-data"
    p = [
        ("icp-scoring", [PY, S.format("icp-scoring", "icp_score.py"), "--customers", f"{sd}/customers.csv",
                         "--prospects", f"{sd}/prospects.csv", "--lost", f"{sd}/lost_deals.csv", "--out", f"{w}/icp"],
         f"{w}/icp", "icp"),
        ("deal-desk", [PY, S.format("deal-desk", "deal_check.py"), "--deals", f"{sd}/deals.csv", "--price-book",
                       f"{sd}/price_book.csv", "--invoices", f"{sd}/invoices.csv", "--as-of", "2026-11-30",
                       "--out", f"{w}/deal-desk"], f"{w}/deal-desk", "deal-desk"),
        ("territories", [PY, S.format("territories", "territories.py"), "--accounts", f"{sd}/territory_accounts.csv",
                         "--reps", f"{sd}/territory_reps.csv", "--history", f"{sd}/territory_history.csv",
                         "--target", "30000000", "--as-of", "2026-12-01", "--out", f"{w}/territories"],
         f"{w}/territories", "territories"),
        ("pipeline-forecast", [PY, S.format("pipeline-forecast", "pipeline_forecast.py"), "--opportunities",
                               f"{sd}/pipeline_opportunities.csv", "--targets", f"{sd}/pipeline_targets.csv",
                               "--stage-history", f"{sd}/pipeline_stage_history.csv", "--snapshots",
                               f"{sd}/pipeline_snapshots.csv", "--close-date-history",
                               f"{sd}/pipeline_close_date_history.csv", "--forecast-calls",
                               f"{sd}/pipeline_forecast_calls.csv", "--call-calendar", f"{sd}/pipeline_call_calendar.csv",
                               "--field-history", f"{sd}/pipeline_field_history.csv", "--actions-log",
                               f"{sd}/pipeline_review_actions.csv", "--as-of", "2026-11-30", "--out",
                               f"{w}/pipeline"], f"{w}/pipeline", "pipeline"),
        ("data-audit", [PY, S.format("data-audit", "data_audit.py"), "--opportunities", f"{sd}/crm_opportunities.csv",
                        "--accounts", f"{sd}/crm_accounts.csv", "--contacts", f"{sd}/crm_contacts.csv", "--fields",
                        f"{sd}/crm_fields.csv", "--users", f"{sd}/crm_users.csv", "--stages", f"{sd}/crm_stages.csv",
                        "--contact-roles", f"{sd}/crm_contact_roles.csv", "--as-of", "2026-11-30", "--out",
                        f"{w}/data-audit"], f"{w}/data-audit", "crm"),
        ("renewals", [PY, S.format("renewals", "renewals.py"), "--contracts", f"{sd}/renewals/contracts.csv",
                      "--doc-extract", f"{sd}/renewals/doc_extract", "--arr-movements",
                      f"{sd}/renewals/arr_movements.csv", "--signals", f"{sd}/renewals/health_signals.csv",
                      "--contacts", f"{sd}/renewals/contacts.csv", "--usage", f"{sd}/renewals/usage.csv",
                      "--as-of", "2026-12-01", "--out", f"{w}/renewals"], f"{w}/renewals", "renewals"),
        ("deal-journeys", [PY, S.format("deal-journeys", "deal_journeys.py"), "--opportunities",
                           f"{sd}/deal-journeys/opportunities.csv", "--stage-history",
                           f"{sd}/deal-journeys/stage_history.csv", "--activities", f"{sd}/deal-journeys/activities.csv",
                           "--contact-roles", f"{sd}/deal-journeys/contact_roles.csv", "--usage",
                           f"{sd}/deal-journeys/usage.csv", "--as-of", "2026-12-01", "--out", f"{w}/deal-journeys"],
         f"{w}/deal-journeys", "journeys"),
    ]
    wl = "skills/revops-win-loss/sample-data"
    p.append(("win-loss", [PY, S.format("win-loss", "win_loss.py"), "--opportunities", f"{wl}/opportunities.csv",
                           "--stage-history", f"{wl}/stage_history.csv", "--interviews", f"{wl}/interviews.csv",
                           "--battlecards", f"{wl}/battlecards.csv", "--job-changes", f"{wl}/job_changes.csv",
                           "--config", f"{wl}/config.json", "--as-of",
                           "2026-12-15", "--out", f"{w}/win-loss"], f"{w}/win-loss", "win-loss"))
    q = "skills/revops-quota-capacity/sample-data"
    p.append(("quota-capacity", [PY, S.format("quota-capacity", "quota_capacity.py"), "--roster", f"{q}/roster.csv",
                                 "--bookings", f"{q}/bookings.csv", "--comp-plan", f"{q}/comp_plan.json",
                                 "--potential", f"{q}/potential.csv", "--config", f"{q}/config.json", "--as-of",
                                 "2026-12-31", "--out", f"{w}/quota-capacity"], f"{w}/quota-capacity", "quota"))
    b = "skills/revops-billing-collections/examples/data"
    p.append(("billing-collections", [PY, S.format("billing-collections", "billing_collections.py"), "--invoices",
                                      f"{b}/invoices.csv", "--payments", f"{b}/payments.csv", "--contracts",
                                      f"{b}/contracts.csv", "--usage", f"{b}/usage.csv", "--deals", f"{b}/deals.csv",
                                      "--chases", f"{b}/chases.csv", "--finance", f"{b}/finance.csv", "--as-of",
                                      "2026-12-01", "--out", f"{w}/billing-collections"],
              f"{w}/billing-collections", "billing"))
    m = "skills/revops-marketing-performance/examples/data"
    p.append(("marketing-performance", [PY, S.format("marketing-performance", "marketing_performance.py"),
                                        "--opportunities", f"{m}/opportunities.csv", "--history",
                                        f"{m}/source_history.csv", "--touches", f"{m}/touches.csv", "--spend",
                                        f"{m}/spend.csv", "--revenue", f"{m}/revenue.csv", "--leads", f"{m}/leads.csv",
                                        "--signups", f"{m}/signups.csv", "--config", f"{m}/config.json", "--as-of",
                                        "2026-12-01", "--out", f"{w}/marketing-performance"],
              f"{w}/marketing-performance", "marketing"))
    # the same pipeline sample through win-loss and deal-journeys: one company, three skills
    for name, script in (("win-loss", "win_loss.py"), ("deal-journeys", "deal_journeys.py")):
        p.append((f"{name}@pipeline", [PY, S.format(name, script), "--opportunities", f"{sd}/pipeline_opportunities.csv",
                                       "--stage-history", f"{sd}/pipeline_stage_history.csv", "--as-of", "2026-11-30",
                                       "--out", f"{w}/{name}@pipeline"], f"{w}/{name}@pipeline", "pipeline"))
    for src, grp in (("pipeline", "pipeline"), ("deal-desk", "deal-desk"), ("territories", "territories"),
                     ("deal-journeys", "journeys"), ("deal-journeys@pipeline", "pipeline")):
        p.append((f"dashboards:{src}", [PY, S.format("dashboards", "build_dashboard.py"), "--from-skill", f"{w}/{src}",
                                        "--out", f"{w}/dash-{src}"], f"{w}/dash-{src}", grp))
    p.append(("dashboards:revenue", [PY, S.format("dashboards", "build_dashboard.py"), "--spec",
                                     "skills/revops-dashboards/templates/revenue_overview.json", "--out",
                                     f"{w}/dash-revenue"], f"{w}/dash-revenue", "revenue"))
    p.append(("claim-check", [PY, S.format("claim-check", "build_pack.py"), "--kind", "board_pack", "--pipeline",
                              f"{w}/pipeline", "--deal-desk", f"{w}/deal-desk", "--data-audit", f"{w}/data-audit",
                              "--icp", f"{w}/icp", "--territories", f"{w}/territories", "--revenue", sd,
                              "--commentary", f"{sd}/claim-check/commentary.json", "--out", f"{w}/pack"],
              f"{w}/pack", "mixed"))
    return p


EXTRACT = {"pipeline-forecast": x_pipeline, "win-loss": x_win_loss, "deal-journeys": x_deal_journeys,
           "territories": x_territories, "data-audit": x_data_audit, "deal-desk": x_deal_desk,
           "renewals": x_renewals, "quota-capacity": x_quota, "billing-collections": x_billing,
           "marketing-performance": x_marketing}
DASH_KIND = {"pipeline": "pipeline", "deal-desk": "deal_desk", "deal-journeys": "deal_journeys"}


def run_plan(plan, skip_run):
    status = {}
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for name, argv, out, _grp in plan:
        if skip_run:
            status[name] = "saved" if os.path.isdir(out) else "missing"
            continue
        if argv and argv[0] == "python3":
            argv = [PY] + argv[1:]
        os.makedirs(os.path.dirname(out), exist_ok=True)
        p = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True)
        status[name] = "ok" if p.returncode == 0 else f"exit {p.returncode}: {(p.stderr or p.stdout).strip()[-200:]}"
    return status


def extract(plan):
    obs, text_files = [], []
    producers = {}
    for name, _argv, out, grp in plan:
        base = name.split("@")[0]
        if name.startswith("dashboards:"):
            src = name.split(":", 1)[1].split("@")[0]
            if src in DASH_KIND:
                obs += x_dashboard(out, grp, DASH_KIND[src])
            if src == "revenue":
                obs += x_revenue_dashboard(out, grp)
                text_files.append((os.path.join(out, "dashboard.html"), grp))
            text_files.append((os.path.join(out, "dashboard.json"), grp))
            continue
        if name == "claim-check":
            continue
        fn = EXTRACT.get(base)
        if fn:
            got = fn(out, grp)
            for o in got:
                if o.path and o.file.endswith(".json"):
                    rel = "/".join(o.file.split(os.sep)[-2:])
                    producers[(rel, o.path)] = o
            obs += got
        text_files.append((os.path.join(out, "report.md"), grp))
    for name, _argv, out, grp in plan:
        if name == "claim-check":
            obs += x_pack(out, grp, producers)
            text_files += [(os.path.join(out, "pack.md"), "mixed"), (os.path.join(out, "claims.json"), "mixed")]
    # the dashboard's pipeline KPI inherits the pipeline's own definition
    for o in obs:
        if o.def_key.startswith("@pipeline:"):
            p = next((q for q in obs if q.skill == "pipeline-forecast" and q.path == o.def_key.split(":", 1)[1]
                      and q.group == o.group), None)
            o.def_key = p.def_key if p else "wr.count.?.4fq"
    return obs, text_files


# --------------------------------------------------------------------------------------------------------------
# 4. Comparison
# --------------------------------------------------------------------------------------------------------------
def norm_label(s):
    s = re.sub(r",? *(\d{4}-Q\d|so far|quarter to date).*$", "", (s or "").lower())
    return re.sub(r"[^a-z ]+", " ", s).strip()


def compare(obs):
    """Pairwise results: (status, family, scope, a, b, message)."""
    res = []
    by = {}
    for o in obs:
        by.setdefault((o.family, o.scope), []).append(o)
    for (fam, scope), items in sorted(by.items()):
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                if a.skill == b.skill and a.file == b.file:
                    continue      # one output's own related figures
                if a.group != b.group:
                    res.append(("N/A", fam, scope, a, b, "not assessed: no shared input "
                                f"({a.group} vs {b.group})"))
                    continue
                same = agree(a, b)
                if a.def_key == b.def_key:
                    if same:
                        res.append(("OK", fam, scope, a, b, f"agree: {a.shown()} vs {b.shown()}"))
                    else:
                        res.append(("ERROR", fam, scope, a, b,
                                    f"same definition ({a.def_key}), different values: {a.skill} {a.shown()} "
                                    f"({a.where()}) vs {b.skill} {b.shown()} ({b.where()})"))
                    continue
                if same:
                    res.append(("OK", fam, scope, a, b, f"different definitions ({a.def_key} vs {b.def_key}) "
                                                        f"give the same value {a.shown()}"))
                    continue
                unclear = unclear_sides(a, b)
                if unclear and (a.context is None or b.context is None):
                    res.append(("WARNING", fam, scope, a, b,
                                f"differs by definition: {a.skill} {a.shown()} ({a.def_key}) vs {b.skill} {b.shown()} "
                                f"({b.def_key}); one of them is never shown to a reader, so no one can mix them up"))
                elif unclear:
                    who = "; ".join(f"{o.skill} shows {o.shown()} as '{o.label}' without stating '{t}' ({AXIS[t]})"
                                    + (f" and its text names '{w}' instead" if w else "") + f" ({o.where()})"
                                    for o, t, w in unclear)
                    res.append(("ERROR", fam, scope, a, b, f"definitions differ ({a.skill} {a.def_key} {a.shown()} vs "
                                f"{b.skill} {b.def_key} {b.shown()}) but the text doesn't say so: {who}"))
                else:
                    res.append(("WARNING", fam, scope, a, b,
                                f"differs by definition: {a.skill} '{a.label}' {a.shown()} ({a.def_key}) vs "
                                f"{b.skill} '{b.label}' {b.shown()} ({b.def_key})"))
    return res


def scan_text(text_files, obs):
    """Numbers next to a phrase that names one quantity must be that quantity."""
    res = []
    canon = {}
    producing = ("deal-desk", "pipeline-forecast", "territories", "data-audit", "deal-journeys", "renewals")
    for o in sorted(obs, key=lambda o: o.skill not in producing):    # producing skills first, copies as fallback
        canon.setdefault((o.def_key, o.group), o)
    for path, grp in text_files:
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        for pat, dk in PHRASES:
            if dk is None:
                continue
            for m in re.finditer(pat, text):
                n = float(m.group(1))
                c = canon.get((dk, grp)) or next((v for (k, g), v in canon.items() if k == dk
                                                  and grp == "mixed"), None)
                if c is None:
                    continue
                shown = Obs(c.family, "text", dk, m.group(0), n, c.unit, dp=decimals(m.group(1)))
                if not agree(shown, c):
                    res.append(("ERROR", c.family, "text", shown, c,
                                f"label used for a different quantity: '{m.group(0)}' in {path} says {n:g}, but "
                                f"{dk} is {c.shown()} ({c.where()})"))
    return res


def coverage_matrix(obs, res):
    fams = {}
    for o in obs:
        fams.setdefault(o.family, set()).add(o.skill)
    rows = []
    for fam in sorted(fams):
        rs = [r for r in res if r[1] == fam]
        cnt = {k: sum(1 for r in rs if r[0] == k) for k in ("OK", "WARNING", "ERROR", "N/A")}
        rows.append((fam, ", ".join(sorted(fams[fam])), cnt))
    return rows


def check_dataset(name, work, skip_run):
    plan = eval_plan(name, work) if name in EVAL_COMPANIES else sample_plan(work)
    status = run_plan(plan, skip_run)
    obs, text_files = extract(plan)
    res = compare(obs) + scan_text(text_files, obs)
    return {"dataset": name, "status": status, "obs": obs, "results": res, "matrix": coverage_matrix(obs, res)}


def static_definitions():
    """Inventory-level: same label in two skills with different definitions (shown whatever the data)."""
    out = []
    rows = [r for r in INVENTORY if not r[2].startswith("(")]
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if a[0] == b[0] and a[1] != b[1] and a[2] != b[2] and norm_label(a[3]) == norm_label(b[3]):
                out.append(f"{a[0]}: '{a[3]}' means {a[2]} in {a[1]} and {b[2]} in {b[1]} "
                           f"(wiki metrics/{WIKI_PAGE.get(a[0], '?')})")
    return out


def render(reports):
    L = ["# Cross-skill consistency", "",
         "Generated by `tools/check_consistency.py`. ERROR = same definition with different values, or a label "
         "that hides which definition it is; WARNING = differs by definition and the text says so; N/A = no "
         "shared input.", "", "## Inventory", "",
         "| Metric | Skill | Definition key | Label | Definition | Output |", "|---|---|---|---|---|---|"]
    for r in INVENTORY:
        L.append("| " + " | ".join(x.replace("|", "/") for x in r) + " |")
    L += ["", "## Same label, different definition in the inventory", ""]
    L += [f"- {x}" for x in static_definitions()] or ["- none"]
    for rep in reports:
        L += ["", f"## {rep['dataset']}", "", "Runs: " + ", ".join(f"{k} {v}" for k, v in rep["status"].items()), "",
              "| Metric | Skills seen | OK | WARNING | ERROR | N/A | Note |", "|---|---|---|---|---|---|---|"]
        for fam, skills, c in rep["matrix"]:
            note = ("one skill only here: nothing to compare" if "," not in skills else
                    "no pair shares an input" if not (c["OK"] + c["WARNING"] + c["ERROR"]) else "")
            L.append(f"| {fam} | {skills} | {c['OK']} | {c['WARNING']} | {c['ERROR']} | {c['N/A']} | {note} |")
        seen_f = {m[0] for m in rep["matrix"]}
        absent = sorted({r[0] for r in INVENTORY} - seen_f)
        if absent:
            L.append(f"| {', '.join(absent)} | - | | | | | no skill reporting it ran on this dataset |")
        L.append("")
        for st in ("ERROR", "WARNING"):
            seen = set()
            for r in rep["results"]:
                if r[0] == st and r[5] not in seen:
                    seen.add(r[5])
                    L.append(f"- **{st}** [{r[1]}, {r[2]}] {r[5]}")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dataset", default="all",
                    help="an eval company (" + ", ".join(EVAL_COMPANIES) + ") or its folder evals/<company>, "
                         "'sample' (or sample-data), 'evals' or 'all'")
    ap.add_argument("--work", help="folder for skill outputs (default: a new temp folder)")
    ap.add_argument("--skip-run", action="store_true", help="re-check outputs already in --work")
    ap.add_argument("--report", help="write the markdown report here")
    ap.add_argument("--json", action="store_true", help="print a JSON summary instead of markdown")
    a = ap.parse_args(argv)
    work = os.path.abspath(a.work or tempfile.mkdtemp(prefix="consistency-"))
    if os.path.commonpath([work, ROOT]) == ROOT:
        ap.error("--work must be outside the repo, so no tracked file is written")
    ds = a.dataset.rstrip("/")
    if os.path.basename(ds) in EVAL_COMPANIES or os.path.basename(ds) == "sample-data":   # a folder path works too
        ds = "sample" if os.path.basename(ds) == "sample-data" else os.path.basename(ds)
    names = {"all": list(EVAL_COMPANIES) + ["sample"], "evals": list(EVAL_COMPANIES)}.get(ds, [ds])
    for n in names:
        if n not in EVAL_COMPANIES and n != "sample" or n in SKIP_DIRS:
            ap.error(f"unknown dataset {n!r}")
    reports = [check_dataset(n, work, a.skip_run) for n in names]
    md = render(reports)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(md)
    failed_runs = [f"{r['dataset']}: {k} {v}" for r in reports for k, v in r["status"].items()
                   if v not in ("ok", "saved")]
    for f in failed_runs:  # a skill that didn't run compares nothing: never let that pass silently
        print("RUN FAILED " + f, file=sys.stderr)
    errors = sum(1 for r in reports for x in r["results"] if x[0] == "ERROR") + len(failed_runs)
    warns = sum(1 for r in reports for x in r["results"] if x[0] == "WARNING")
    if a.json:
        print(json.dumps({"ok": errors == 0, "errors": errors, "warnings": warns, "work": work,
                          "datasets": {r["dataset"]: {k: sum(1 for x in r["results"] if x[0] == k)
                                                      for k in ("OK", "WARNING", "ERROR", "N/A")} for r in reports}},
                         indent=1))
    else:
        print(md)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
